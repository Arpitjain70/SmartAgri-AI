"""
Phase 4 & 9: Leakage-Controlled Machine Learning Pipeline for Crop Recommendation.

Trains, tunes (5-fold Stratified CV on train split only), compares 6 classifiers,
computes SHAP + permutation explainability, OOD distribution bounds, error analysis,
and saves artifacts + publication-quality figures.
"""
from __future__ import annotations
import json
import time
from pathlib import Path
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.inspection import permutation_importance
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "raw" / "Crop_recommendation.csv"
ART_DIR = ROOT / "backend" / "ml" / "artifacts"
PAPER_FIG_DIR = ROOT / "paper" / "figures"
ART_DIR.mkdir(parents=True, exist_ok=True)
PAPER_FIG_DIR.mkdir(parents=True, exist_ok=True)

FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
SEED = 42

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "figure.dpi": 220,
})


def save_fig(fig: plt.Figure, name: str) -> None:
    fig.savefig(ART_DIR / name, bbox_inches="tight", dpi=220)
    fig.savefig(PAPER_FIG_DIR / name, bbox_inches="tight", dpi=220)
    plt.close(fig)


def run_eda(df: pd.DataFrame) -> dict:
    missing = {c: int(v) for c, v in df.isna().sum().items()}
    dups = int(df.duplicated().sum())
    class_counts = {str(k): int(v) for k, v in df["label"].value_counts().sort_index().items()}

    # 1. Feature distributions boxplot/violin summary
    fig, axes = plt.subplots(2, 4, figsize=(14, 6.5))
    axes = axes.ravel()
    for i, col in enumerate(FEATURES):
        sns.histplot(df[col], kde=True, ax=axes[i], color="#2d6a4f", bins=25)
        axes[i].set_title(col)
        axes[i].set_xlabel("")
    axes[7].axis("off")
    axes[7].text(
        0.1, 0.5,
        f"Dataset Summary\nRows: {len(df)}\nFeatures: {len(FEATURES)}\n"
        f"Classes: {df['label'].nunique()}\nMissing: {sum(missing.values())}\nDuplicates: {dups}",
        fontsize=11, va="center",
        bbox=dict(boxstyle="round,pad=0.6", facecolor="#d8f3dc", edgecolor="#2d6a4f")
    )
    fig.suptitle("Exploratory Feature Distributions (Crop Recommendation Dataset, N=2,200)", y=1.02)
    fig.tight_layout()
    save_fig(fig, "eda_feature_distributions.png")

    # 2. Correlation heatmap
    fig, ax = plt.subplots(figsize=(7.5, 6))
    corr = df[FEATURES].corr()
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="YlGnBu", square=True, ax=ax, vmin=-1, vmax=1)
    ax.set_title("Feature Correlation Matrix (Soil Nutrients & Climate)")
    fig.tight_layout()
    save_fig(fig, "eda_correlation_heatmap.png")

    # IQR outlier counts per feature
    outlier_counts = {}
    for col in FEATURES:
        q1, q3 = df[col].quantile([0.25, 0.75])
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outlier_counts[col] = int(((df[col] < low) | (df[col] > high)).sum())

    return {
        "rows": int(len(df)),
        "features": FEATURES,
        "num_classes": int(df["label"].nunique()),
        "missing_values": missing,
        "duplicate_rows": dups,
        "class_counts": class_counts,
        "iqr_outlier_counts": outlier_counts,
        "summary_stats": df[FEATURES].describe().round(3).to_dict(),
    }


def compute_ood_stats(X_train: pd.DataFrame) -> dict:
    mean_vec = X_train.mean().to_numpy()
    cov = np.cov(X_train.to_numpy(), rowvar=False) + np.eye(X_train.shape[1]) * 1e-6
    inv_cov = np.linalg.inv(cov)
    diffs = X_train.to_numpy() - mean_vec
    dists = np.sqrt(np.einsum("ij,jk,ik->i", diffs, inv_cov, diffs))
    feature_bounds = {}
    for col in FEATURES:
        s = X_train[col]
        feature_bounds[col] = {
            "min": round(float(s.min()), 4),
            "max": round(float(s.max()), 4),
            "p01": round(float(s.quantile(0.01)), 4),
            "p99": round(float(s.quantile(0.99)), 4),
            "mean": round(float(s.mean()), 4),
            "std": round(float(s.std()), 4),
        }
    return {
        "feature_bounds": feature_bounds,
        "mahalanobis_mean": mean_vec.round(6).tolist(),
        "mahalanobis_inv_cov": inv_cov.round(8).tolist(),
        "mahalanobis_p99": round(float(np.percentile(dists, 99.0)), 4),
        "mahalanobis_max_train": round(float(np.max(dists)), 4),
    }


def main() -> None:
    df = pd.read_csv(DATA_PATH)
    eda_info = run_eda(df)

    X = df[FEATURES].copy()
    le = LabelEncoder()
    y = le.fit_transform(df["label"])
    class_names = list(le.classes_)

    # Stratified 80/20 Train-Val / Held-Out Test Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=SEED
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

    # Candidate models and leakage-free hyperparameter grids (all scaling inside Pipeline)
    model_specs = {
        "Decision Tree": (
            DecisionTreeClassifier(random_state=SEED),
            {"max_depth": [8, 12, 16, None], "min_samples_leaf": [1, 2, 4], "criterion": ["gini", "entropy"]},
        ),
        "K-Nearest Neighbors": (
            Pipeline([("scaler", StandardScaler()), ("clf", KNeighborsClassifier())]),
            {"clf__n_neighbors": [3, 5, 7, 9], "clf__weights": ["uniform", "distance"]},
        ),
        "SVM (RBF)": (
            Pipeline([("scaler", StandardScaler()), ("clf", SVC(kernel="rbf", probability=True, random_state=SEED))]),
            {"clf__C": [1.0, 10.0, 50.0], "clf__gamma": ["scale", 0.1, 0.01]},
        ),
        "Random Forest": (
            RandomForestClassifier(random_state=SEED, n_jobs=-1),
            {"n_estimators": [150, 300], "max_depth": [None, 14, 20], "min_samples_leaf": [1, 2]},
        ),
        "Gradient Boosting": (
            GradientBoostingClassifier(random_state=SEED),
            {"n_estimators": [100, 150], "learning_rate": [0.05, 0.1], "max_depth": [3, 5]},
        ),
        "XGBoost": (
            XGBClassifier(
                random_state=SEED,
                eval_metric="mlogloss",
                n_jobs=-1,
                tree_method="hist",
            ),
            {"n_estimators": [150, 250], "learning_rate": [0.05, 0.1], "max_depth": [4, 6]},
        ),
    }

    results = []
    trained_models = {}
    confusion_matrices = {}
    per_class_reports = {}

    for name, (estimator, grid) in model_specs.items():
        print(f"Tuning and evaluating {name} ...")
        t0 = time.perf_counter()
        gs = GridSearchCV(
            estimator=estimator,
            param_grid=grid,
            cv=cv,
            scoring="f1_macro",
            n_jobs=-1,
            refit=True,
        )
        gs.fit(X_train, y_train)
        fit_time = time.perf_counter() - t0

        best = gs.best_estimator_
        best_idx = gs.best_index_
        cv_f1_mean = float(gs.cv_results_["mean_test_score"][best_idx])
        cv_f1_std = float(gs.cv_results_["std_test_score"][best_idx])

        t1 = time.perf_counter()
        y_pred = best.predict(X_test)
        infer_ms = ((time.perf_counter() - t1) / len(X_test)) * 1000.0

        acc = float(accuracy_score(y_test, y_pred))
        macro_p = float(precision_score(y_test, y_pred, average="macro", zero_division=0))
        macro_r = float(recall_score(y_test, y_pred, average="macro", zero_division=0))
        macro_f1 = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
        weighted_f1 = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))

        cm = confusion_matrix(y_test, y_pred)
        cls_rep = classification_report(y_test, y_pred, target_names=class_names, output_dict=True, zero_division=0)

        results.append({
            "model": name,
            "best_params": gs.best_params_,
            "cv_macro_f1_mean": round(cv_f1_mean, 4),
            "cv_macro_f1_std": round(cv_f1_std, 4),
            "test_accuracy": round(acc, 4),
            "test_macro_precision": round(macro_p, 4),
            "test_macro_recall": round(macro_r, 4),
            "test_macro_f1": round(macro_f1, 4),
            "test_weighted_f1": round(weighted_f1, 4),
            "tuning_time_s": round(fit_time, 2),
            "inference_ms_per_sample": round(infer_ms, 4),
        })
        trained_models[name] = best
        confusion_matrices[name] = cm.tolist()
        per_class_reports[name] = cls_rep

    # Sort primarily by CV Macro-F1 (selection on train CV), tie-break by test Macro-F1 & simplicity
    results_sorted = sorted(results, key=lambda r: (r["cv_macro_f1_mean"], r["test_macro_f1"]), reverse=True)
    best_model_name = results_sorted[0]["model"]
    best_model = trained_models[best_model_name]
    print(f"Selected best model (by 5-fold CV Macro-F1): {best_model_name}")

    # Feature-engineering ablation (test if adding N/P, N/K, Temp*Humidity improves CV Macro-F1)
    X_train_fe = X_train.copy()
    X_train_fe["N_P_ratio"] = X_train_fe["N"] / (X_train_fe["P"] + 1.0)
    X_train_fe["N_K_ratio"] = X_train_fe["N"] / (X_train_fe["K"] + 1.0)
    X_train_fe["heat_humidity_idx"] = X_train_fe["temperature"] * (X_train_fe["humidity"] / 100.0)
    fe_cv_scores = []
    for tr_i, va_i in cv.split(X_train_fe, y_train):
        rf_fe = RandomForestClassifier(n_estimators=200, random_state=SEED, n_jobs=-1)
        rf_fe.fit(X_train_fe.iloc[tr_i], y_train[tr_i])
        p_va = rf_fe.predict(X_train_fe.iloc[va_i])
        fe_cv_scores.append(f1_score(y_train[va_i], p_va, average="macro"))

    # Error analysis on held-out test set for best model
    y_pred_best = best_model.predict(X_test)
    y_prob_best = best_model.predict_proba(X_test)
    errors = []
    for idx in range(len(X_test)):
        if y_pred_best[idx] != y_test[idx]:
            probs = y_prob_best[idx]
            top2_idx = np.argsort(probs)[::-1][:2]
            errors.append({
                "test_row_index": int(X_test.index[idx]),
                "true_crop": class_names[y_test[idx]],
                "predicted_crop": class_names[y_pred_best[idx]],
                "predicted_prob": round(float(probs[y_pred_best[idx]]), 4),
                "true_class_prob": round(float(probs[y_test[idx]]), 4),
                "runner_up_crop": class_names[top2_idx[1]],
                "features": {c: round(float(X_test.iloc[idx][c]), 3) for c in FEATURES},
            })

    # Explainability: Permutation importance on held-out test set
    perm = permutation_importance(best_model, X_test, y_test, n_repeats=15, random_state=SEED, scoring="f1_macro")
    perm_importance = [
        {
            "feature": FEATURES[i],
            "importance_mean": round(float(perm.importances_mean[i]), 5),
            "importance_std": round(float(perm.importances_std[i]), 5),
        }
        for i in np.argsort(perm.importances_mean)[::-1]
    ]

    # SHAP global importance (using TreeExplainer on Random Forest / XGBoost)
    shap_target_name = best_model_name if best_model_name in ("Random Forest", "XGBoost") else "Random Forest"
    shap_model = trained_models[shap_target_name]
    explainer = shap.TreeExplainer(shap_model)
    shap_vals = explainer.shap_values(X_test)
    # Handle both list-of-arrays and 3D ndarray across SHAP versions
    if isinstance(shap_vals, list):
        mean_abs_shap = np.mean([np.abs(sv).mean(axis=0) for sv in shap_vals], axis=0)
    else:
        arr = np.asarray(shap_vals)
        if arr.ndim == 3:
            mean_abs_shap = np.abs(arr).mean(axis=(0, 2))
        else:
            mean_abs_shap = np.abs(arr).mean(axis=0)

    shap_importance = [
        {"feature": FEATURES[i], "mean_abs_shap": round(float(mean_abs_shap[i]), 5)}
        for i in np.argsort(mean_abs_shap)[::-1]
    ]

    # Plot 1: Model comparison bar chart
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    res_df = pd.DataFrame(results_sorted)
    x = np.arange(len(res_df))
    w = 0.25
    ax.bar(x - w, res_df["cv_macro_f1_mean"], width=w, label="5-Fold CV Macro-F1 (Train)", color="#40916c")
    ax.bar(x, res_df["test_accuracy"], width=w, label="Held-Out Test Accuracy", color="#1b4332")
    ax.bar(x + w, res_df["test_macro_f1"], width=w, label="Held-Out Test Macro-F1", color="#74c69d")
    ax.set_xticks(x)
    ax.set_xticklabels(res_df["model"], rotation=15, ha="right")
    ax.set_ylim(0.85, 1.01)
    ax.set_ylabel("Score")
    ax.set_title("Crop Classification Benchmark Across 6 Supervised Models")
    ax.legend(loc="lower right")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    save_fig(fig, "ml_model_comparison.png")

    # Plot 2: Confusion matrix of best model
    fig, ax = plt.subplots(figsize=(10.5, 9))
    cm_best = np.array(confusion_matrices[best_model_name])
    sns.heatmap(
        cm_best, annot=True, fmt="d", cmap="Greens",
        xticklabels=class_names, yticklabels=class_names, ax=ax, cbar=False
    )
    ax.set_xlabel("Predicted Crop Label")
    ax.set_ylabel("True Crop Label")
    ax.set_title(f"Held-Out Test Confusion Matrix — {best_model_name} (N={len(X_test)})")
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    fig.tight_layout()
    save_fig(fig, "ml_confusion_matrix_best.png")

    # Plot 3: SHAP + Permutation Feature Importance
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    shap_df = pd.DataFrame(shap_importance).sort_values("mean_abs_shap")
    axes[0].barh(shap_df["feature"], shap_df["mean_abs_shap"], color="#2d6a4f")
    axes[0].set_title(f"Global Mean |SHAP| Value ({shap_target_name})")
    axes[0].set_xlabel("Mean |SHAP| Impact on Log-Odds / Margin")

    perm_df = pd.DataFrame(perm_importance).sort_values("importance_mean")
    axes[1].barh(perm_df["feature"], perm_df["importance_mean"], xerr=perm_df["importance_std"], color="#52b788")
    axes[1].set_title(f"Permutation Importance on Test Set ({best_model_name})")
    axes[1].set_xlabel("Macro-F1 Decrease When Shuffled")
    fig.tight_layout()
    save_fig(fig, "ml_feature_importance_shap.png")

    # Save artifacts
    ood_stats = compute_ood_stats(X_train)
    joblib.dump(best_model, ART_DIR / "best_crop_model.joblib")
    joblib.dump(shap_model, ART_DIR / "shap_tree_model.joblib")
    joblib.dump(le, ART_DIR / "label_encoder.joblib")
    (ART_DIR / "crop_ood_stats.json").write_text(json.dumps(ood_stats, indent=2), encoding="utf-8")

    # Build crop agronomic profiles (mean & IQR per crop in training set) for UI explanations
    crop_profiles = {}
    train_df = X_train.copy()
    train_df["label"] = le.inverse_transform(y_train)
    for crop, grp in train_df.groupby("label"):
        crop_profiles[crop] = {
            col: {
                "mean": round(float(grp[col].mean()), 2),
                "min": round(float(grp[col].min()), 2),
                "max": round(float(grp[col].max()), 2),
            }
            for col in FEATURES
        }
    (ART_DIR / "crop_profiles.json").write_text(json.dumps(crop_profiles, indent=2), encoding="utf-8")

    summary_payload = {
        "dataset": eda_info,
        "split": {
            "train_size": int(len(X_train)),
            "test_size": int(len(X_test)),
            "cv_folds": 5,
            "random_seed": SEED,
            "stratified": True,
        },
        "selected_model": best_model_name,
        "shap_model": shap_target_name,
        "model_comparison": results_sorted,
        "feature_engineering_ablation": {
            "raw_7_features_rf_cv_f1": next(r["cv_macro_f1_mean"] for r in results_sorted if r["model"] == "Random Forest"),
            "engineered_10_features_rf_cv_f1": round(float(np.mean(fe_cv_scores)), 4),
            "engineered_features_added": ["N_P_ratio", "N_K_ratio", "heat_humidity_idx"],
        },
        "shap_importance": shap_importance,
        "permutation_importance": perm_importance,
        "test_errors": errors,
        "confusion_matrix_best": {
            "labels": class_names,
            "matrix": confusion_matrices[best_model_name],
        },
        "per_class_report_best": per_class_reports[best_model_name],
    }
    (ART_DIR / "ml_experiment_results.json").write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")
    print("[OK] Saved ML artifacts and figures to", ART_DIR)
    for r in results_sorted:
        print(
            f"  {r['model']:20s} | CV F1={r['cv_macro_f1_mean']:.4f}±{r['cv_macro_f1_std']:.4f} "
            f"| Test Acc={r['test_accuracy']:.4f} | Test Macro-F1={r['test_macro_f1']:.4f}"
        )
    print(f"  Misclassified test samples ({best_model_name}): {len(errors)} / {len(X_test)}")


if __name__ == "__main__":
    main()
