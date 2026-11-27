"""
Export trained Random Forest into a compact, zero-sklearn/zero-scipy portable NPZ bundle,
copy fallback NASA weather into backend/app/data/, and copy static PNG figures into
frontend/public/artifacts/ so Vercel serves the full app cleanly under bundle limits.
"""
import shutil
from pathlib import Path
import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ML_ART = ROOT / "backend" / "ml" / "artifacts"
IRR_ART = ROOT / "backend" / "irrigation" / "artifacts"
APP_DATA = ROOT / "backend" / "app" / "data"
PUB_ML = ROOT / "frontend" / "public" / "artifacts" / "ml"
PUB_IRR = ROOT / "frontend" / "public" / "artifacts" / "irrigation"

APP_DATA.mkdir(parents=True, exist_ok=True)
PUB_ML.mkdir(parents=True, exist_ok=True)
PUB_IRR.mkdir(parents=True, exist_ok=True)


def main():
    rf = joblib.load(ML_ART / "best_crop_model.joblib")
    le = joblib.load(ML_ART / "label_encoder.joblib")

    offsets = []
    lengths = []
    cl_list, cr_list, feat_list, thresh_list, cover_list, val_list = [], [], [], [], [], []
    cur = 0
    for est in rf.estimators_:
        t = est.tree_
        n_nodes = t.node_count
        offsets.append(cur)
        lengths.append(n_nodes)
        cl_list.append(t.children_left.astype(np.int32))
        cr_list.append(t.children_right.astype(np.int32))
        feat_list.append(t.feature.astype(np.int32))
        thresh_list.append(t.threshold.astype(np.float64))
        cover_list.append(t.weighted_n_node_samples.astype(np.float64))
        val_list.append(t.value[:, 0, :].astype(np.float64))
        cur += n_nodes

    out_npz = ML_ART / "rf_portable.npz"
    np.savez_compressed(
        out_npz,
        classes=np.array([str(c) for c in le.classes_], dtype=np.str_),
        n_trees=np.int32(len(rf.estimators_)),
        n_classes=np.int32(len(le.classes_)),
        n_features=np.int32(rf.n_features_in_),
        offsets=np.array(offsets, dtype=np.int32),
        lengths=np.array(lengths, dtype=np.int32),
        children_left=np.concatenate(cl_list),
        children_right=np.concatenate(cr_list),
        feature=np.concatenate(feat_list),
        threshold=np.concatenate(thresh_list),
        node_cover=np.concatenate(cover_list),
        leaf_value=np.vstack(val_list),
    )
    print(f"[OK] Saved portable RF bundle: {out_npz} ({out_npz.stat().st_size / 1024:.1f} KB)")

    # Copy fallback weather CSV into backend/app/data
    src_weather = ROOT / "data" / "raw" / "nasa_power_greater_noida_20240101_20241231.csv"
    if src_weather.exists():
        shutil.copy2(src_weather, APP_DATA / "nasa_power_greater_noida_2024.csv")
        print(f"[OK] Copied fallback weather CSV to {APP_DATA}")

    # Copy figures to frontend/public/artifacts so Vercel CDN serves them directly
    for png in ML_ART.glob("*.png"):
        shutil.copy2(png, PUB_ML / png.name)
    for png in IRR_ART.glob("*.png"):
        shutil.copy2(png, PUB_IRR / png.name)
    print("[OK] Copied research PNG figures to frontend/public/artifacts/")


if __name__ == "__main__":
    main()
