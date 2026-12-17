"""Export trained calibrated Random Forest / Logistic Regression bundle to compact pure-JSON (.json.gz)
for zero-dependency serverless inference & exact TreeSHAP on Vercel Python runtime.
"""
import gzip
import json
from pathlib import Path
from typing import Any, Dict, List

import joblib


def _serialize_tree(dt_estimator: Any) -> Dict[str, Any]:
    tree = dt_estimator.tree_
    n_nodes = int(tree.node_count)
    children_left = [int(x) for x in tree.children_left]
    children_right = [int(x) for x in tree.children_right]
    feature = [int(x) for x in tree.feature]
    threshold = [round(float(x), 6) for x in tree.threshold]
    node_cover = [round(float(x), 6) for x in tree.weighted_n_node_samples]

    # Store normalized class probabilities for leaves (and internal nodes)
    values = []
    for idx in range(n_nodes):
        counts = tree.value[idx][0]
        total = float(counts.sum())
        if total > 0:
            values.append([round(float(c / total), 6) for c in counts])
        else:
            values.append([0.333333, 0.333333, 0.333334])

    return {
        "children_left": children_left,
        "children_right": children_right,
        "feature": feature,
        "threshold": threshold,
        "node_cover": node_cover,
        "values": values,
    }


def export_bundle_to_lightweight_json(bundle_path: Path, output_gz_path: Path) -> Path:
    """Convert active_model_bundle.joblib into a compact gzipped JSON artifact."""
    bundle = joblib.load(bundle_path)
    preprocessor = bundle["preprocessor"]
    cal_model = bundle["calibrated_model"]
    base_est = bundle["base_estimator"]
    algo = bundle["algorithm_name"]

    if algo != "Random Forest":
        raise ValueError(f"Lightweight exporter currently supports Random Forest bundles (got {algo}).")

    folds: List[Dict[str, Any]] = []
    for cc in cal_model.calibrated_classifiers_:
        trees = [_serialize_tree(t) for t in cc.estimator.estimators_]
        cals = [[float(c.a_), float(c.b_)] for c in cc.calibrators]
        folds.append({"trees": trees, "calibrators": cals})

    base_trees = [_serialize_tree(t) for t in base_est.estimators_]

    payload = {
        "version_tag": bundle["version_tag"],
        "algorithm_name": algo,
        "is_synthetic_demo": bool(bundle.get("is_synthetic_demo", True)),
        "dataset_label": bundle.get("dataset_label", "Synthetic Demonstration Dataset"),
        "training_samples": int(bundle.get("training_samples", 1200)),
        "feature_names": list(bundle["feature_names"]),
        "imputer_medians": [round(float(v), 6) for v in preprocessor.imputer.statistics_],
        "high_risk_threshold": float(bundle.get("high_risk_threshold", 0.55)),
        "medium_risk_threshold": float(bundle.get("medium_risk_threshold", 0.30)),
        "test_metrics": bundle["test_metrics"],
        "all_models_comparison": bundle.get("all_models_comparison", []),
        "trained_at": bundle.get("trained_at"),
        "calibrated_folds": folds,
        "base_trees": base_trees,
    }

    output_gz_path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(output_gz_path, "wt", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))

    return output_gz_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1] / "saved_models"
    out = export_bundle_to_lightweight_json(
        root / "active_model_bundle.joblib",
        root / "lightweight_model.json.gz",
    )
    print(f"Exported lightweight bundle to {out} ({out.stat().st_size / 1024:.1f} KB)")
