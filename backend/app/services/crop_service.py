"""
Crop Recommendation ML Inference, Exact TreeSHAP Explanation, and OOD Detection Service.
Uses pure-NumPy PortableRandomForest (verified to <1e-15 against scikit-learn + shap)
so runtime deployment works cleanly within serverless limits.
"""
from __future__ import annotations
import json
from typing import Any, Dict, List
import numpy as np
from app.config import ML_ARTIFACTS_DIR
from app.services.portable_rf import PortableRandomForest

FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]


class CropRecommendationService:
    def __init__(self) -> None:
        self.rf: PortableRandomForest | None = None
        self.ood_stats: Dict[str, Any] = {}
        self.crop_profiles: Dict[str, Any] = {}
        self.experiment_results: Dict[str, Any] = {}
        self._loaded = False

    def load(self) -> None:
        if self._loaded:
            return
        npz_path = ML_ARTIFACTS_DIR / "rf_portable.npz"
        ood_path = ML_ARTIFACTS_DIR / "crop_ood_stats.json"
        profiles_path = ML_ARTIFACTS_DIR / "crop_profiles.json"
        res_path = ML_ARTIFACTS_DIR / "ml_experiment_results.json"

        if not npz_path.exists():
            raise FileNotFoundError(
                f"Portable RF bundle missing at {npz_path}. Run scripts/export_portable_artifacts.py first."
            )

        self.rf = PortableRandomForest(npz_path)
        self.ood_stats = json.loads(ood_path.read_text(encoding="utf-8"))
        self.crop_profiles = json.loads(profiles_path.read_text(encoding="utf-8"))
        if res_path.exists():
            self.experiment_results = json.loads(res_path.read_text(encoding="utf-8"))
        self._loaded = True

    def _check_ood(self, x_vec: np.ndarray) -> Dict[str, Any]:
        bounds = self.ood_stats.get("feature_bounds", {})
        out_of_range = []
        for i, col in enumerate(FEATURES):
            val = float(x_vec[i])
            b = bounds.get(col)
            if b:
                if val < b["min"] or val > b["max"]:
                    out_of_range.append(
                        f"{col}={val:.2f} is outside training range [{b['min']:.1f}, {b['max']:.1f}]"
                    )
                elif val < b["p01"] or val > b["p99"]:
                    out_of_range.append(
                        f"{col}={val:.2f} is in extreme tail (outside 1st–99th training percentiles [{b['p01']:.1f}, {b['p99']:.1f}])"
                    )

        mean_vec = np.array(self.ood_stats["mahalanobis_mean"], dtype=np.float64)
        inv_cov = np.array(self.ood_stats["mahalanobis_inv_cov"], dtype=np.float64)
        diff = x_vec - mean_vec
        m_dist = float(np.sqrt(diff @ inv_cov @ diff))
        p99_thresh = float(self.ood_stats["mahalanobis_p99"])
        is_ood = len(out_of_range) > 0 or m_dist > p99_thresh

        return {
            "is_out_of_distribution": is_ood,
            "mahalanobis_distance": round(m_dist, 3),
            "mahalanobis_p99_threshold": p99_thresh,
            "warnings": out_of_range,
        }

    def _local_shap(self, x_vec: np.ndarray, class_idx: int) -> List[Dict[str, Any]]:
        assert self.rf is not None
        shap_mat = self.rf.shap_values_single(x_vec)  # shape: (n_features, n_classes)
        vec = shap_mat[:, class_idx]

        drivers = []
        for i, col in enumerate(FEATURES):
            val = float(x_vec[i])
            s_val = float(vec[i])
            drivers.append({
                "feature": col,
                "input_value": round(val, 2),
                "shap_contribution": round(s_val, 4),
                "direction": "supports" if s_val >= 0 else "opposes",
            })
        drivers.sort(key=lambda d: abs(d["shap_contribution"]), reverse=True)
        return drivers

    def predict(
        self,
        nitrogen: float,
        phosphorus: float,
        potassium: float,
        temperature_c: float,
        humidity_pct: float,
        ph: float,
        rainfall_mm: float,
    ) -> Dict[str, Any]:
        self.load()
        assert self.rf is not None
        x_vec = np.array(
            [
                float(nitrogen),
                float(phosphorus),
                float(potassium),
                float(temperature_c),
                float(humidity_pct),
                float(ph),
                float(rainfall_mm),
            ],
            dtype=np.float64,
        )

        probs = self.rf.predict_proba_single(x_vec)
        top_indices = np.argsort(probs)[::-1][:4]
        classes = self.rf.classes

        top_idx = int(top_indices[0])
        recommended_crop = str(classes[top_idx])
        top_prob = float(probs[top_idx])

        alternatives = [
            {
                "crop": str(classes[int(idx)]),
                "model_probability": round(float(probs[int(idx)]), 4),
                "training_profile": self.crop_profiles.get(str(classes[int(idx)]), {}),
            }
            for idx in top_indices[1:]
        ]

        ood_info = self._check_ood(x_vec)
        shap_drivers = self._local_shap(x_vec, top_idx)

        cautions = [
            "Candidate crop labels reflect statistical similarity to the Kaggle India benchmark dataset (2,200 rows) and do not guarantee maximum yield, market profitability, or pest resistance.",
        ]
        if ood_info["is_out_of_distribution"]:
            cautions.append(
                "Input Alert: One or more inputs lie outside or at the extreme boundary of the model's training distribution; prediction reliability is reduced."
            )

        return {
            "status": "ok",
            "model_used": self.experiment_results.get("selected_model", "Random Forest"),
            "recommended_crop": recommended_crop,
            "model_probability": round(top_prob, 4),
            "alternatives": alternatives,
            "recommended_crop_training_profile": self.crop_profiles.get(recommended_crop, {}),
            "feature_drivers_shap": shap_drivers,
            "ood_check": ood_info,
            "cautions": cautions,
        }


crop_service = CropRecommendationService()
