"""Pure-Python serverless ML inference and Exact Path-Dependent TreeSHAP engine.

Runs with Python stdlib only (no numpy, scipy, pandas, scikit-learn, xgboost, or shap required)
so FastAPI runs cleanly within Vercel's serverless Python runtime limits.
"""
import gzip
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


RAW_FEATURE_COLUMNS: List[str] = [
    "attendance_percentage",
    "quiz_average",
    "assignment_average",
    "midterm_marks",
    "previous_semester_gpa",
    "participation_score",
]

FEATURE_LABELS: Dict[str, str] = {
    "attendance_percentage": "Attendance Percentage",
    "quiz_average": "Quiz Average",
    "assignment_average": "Assignment Average",
    "midterm_marks": "Midterm Marks",
    "previous_semester_gpa": "Previous Semester GPA",
    "participation_score": "Class Participation",
    "performance_trend": "Pre-Midterm Performance Trend",
    "current_progress_score": "Current Academic Progress Score",
}


def _clamp(val: Optional[float], lo: float, hi: float, default: float) -> float:
    if val is None:
        return default
    try:
        f = float(val)
    except (TypeError, ValueError):
        return default
    if math.isnan(f) or math.isinf(f):
        return default
    return max(lo, min(hi, f))


def _eval_tree(tree: Dict[str, Any], x: List[float]) -> List[float]:
    cl = tree["children_left"]
    cr = tree["children_right"]
    feat = tree["feature"]
    thresh = tree["threshold"]
    vals = tree["values"]
    node = 0
    while cl[node] != -1:
        if x[feat[node]] <= thresh[node]:
            node = cl[node]
        else:
            node = cr[node]
    return vals[node]


def _predict_forest_probs(trees: List[Dict[str, Any]], x: List[float]) -> List[float]:
    sums = [0.0, 0.0, 0.0]
    for t in trees:
        v = _eval_tree(t, x)
        sums[0] += v[0]
        sums[1] += v[1]
        sums[2] += v[2]
    n = float(len(trees))
    return [sums[0] / n, sums[1] / n, sums[2] / n]


def _tree_shap_class2(tree: Dict[str, Any], x: List[float], phi: List[float]) -> None:
    """Exact Path-Dependent TreeSHAP (Lundberg et al. 2018 Algorithm 1) for class 2 (HIGH risk)."""
    cl = tree["children_left"]
    cr = tree["children_right"]
    feat = tree["feature"]
    thresh = tree["threshold"]
    cover = tree["node_cover"]
    vals = tree["values"]

    def extend(
        path: List[Tuple[int, float, float, float]],
        p_z: float,
        p_o: float,
        pi: int,
    ) -> List[Tuple[int, float, float, float]]:
        d = len(path)
        m = [[item[0], item[1], item[2], item[3]] for item in path]
        m.append([pi, p_z, p_o, 1.0 if d == 0 else 0.0])
        for j in range(d - 1, -1, -1):
            w_prev = m[j][3]
            m[j + 1][3] += p_o * w_prev * (j + 1) / (d + 1)
            m[j][3] = p_z * w_prev * (d - j) / (d + 1)
        return [(item[0], item[1], item[2], item[3]) for item in m]

    def unwind(
        path: List[Tuple[int, float, float, float]],
        idx: int,
    ) -> List[Tuple[int, float, float, float]]:
        d = len(path) - 1
        pz = path[idx][1]
        po = path[idx][2]
        m = [[item[0], item[1], item[2], item[3]] for item in path]
        out_w = [0.0] * d
        if po != 0.0:
            rem = m[d][3]
            for j in range(d - 1, -1, -1):
                w_j = rem * (d + 1) / ((j + 1) * po)
                out_w[j] = w_j
                rem = m[j][3] - pz * w_j * (d - j) / (d + 1)
        else:
            for j in range(d - 1, -1, -1):
                out_w[j] = m[j][3] * (d + 1) / (pz * (d - j))

        res: List[Tuple[int, float, float, float]] = []
        for j in range(d):
            src = m[j] if j < idx else m[j + 1]
            res.append((src[0], src[1], src[2], out_w[j]))
        return res

    def recurse(
        node: int,
        path: List[Tuple[int, float, float, float]],
        p_z: float,
        p_o: float,
        pi: int,
    ) -> None:
        cur_path = extend(path, p_z, p_o, pi)
        if cl[node] == -1:
            leaf_val = vals[node][2]
            for i in range(1, len(cur_path)):
                w_sum = sum(item[3] for item in unwind(cur_path, i))
                phi[cur_path[i][0]] += w_sum * (cur_path[i][2] - cur_path[i][1]) * leaf_val
            return

        split_feat = feat[node]
        hot = cl[node] if x[split_feat] <= thresh[node] else cr[node]
        cold = cr[node] if hot == cl[node] else cl[node]
        c_node = cover[node] if cover[node] > 0 else 1.0
        iz = 1.0
        io = 1.0

        next_path = cur_path
        k_idx = next((i for i, item in enumerate(cur_path) if item[0] == split_feat), -1)
        if k_idx != -1:
            iz = cur_path[k_idx][1]
            io = cur_path[k_idx][2]
            next_path = unwind(cur_path, k_idx)

        recurse(hot, next_path, iz * (cover[hot] / c_node), io, split_feat)
        recurse(cold, next_path, iz * (cover[cold] / c_node), 0.0, split_feat)

    recurse(0, [], 1.0, 1.0, -1)


class LightweightPredictor:
    """Loads compressed JSON model bundle and runs calibrated RF + exact TreeSHAP."""

    def __init__(self, gz_path: Path) -> None:
        with gzip.open(gz_path, "rt", encoding="utf-8") as f:
            self.bundle: Dict[str, Any] = json.load(f)

    def _preprocess(self, features: Dict[str, Optional[float]]) -> Tuple[List[float], Dict[str, float]]:
        med = self.bundle["imputer_medians"]
        att = _clamp(features.get("attendance_percentage"), 0.0, 100.0, med[0])
        quiz = _clamp(features.get("quiz_average"), 0.0, 100.0, med[1])
        assign = _clamp(features.get("assignment_average"), 0.0, 100.0, med[2])
        mid = _clamp(features.get("midterm_marks"), 0.0, 100.0, med[3])
        prev_gpa = _clamp(features.get("previous_semester_gpa"), 0.0, 4.0, med[4])
        part = _clamp(features.get("participation_score"), 0.0, 100.0, med[5])

        trend = round(mid - (0.5 * quiz + 0.5 * assign), 4)
        progress = round(0.20 * quiz + 0.25 * assign + 0.35 * mid + 0.20 * part, 4)
        vec = [att, quiz, assign, mid, prev_gpa, part, trend, progress]
        fdict = {name: float(vec[i]) for i, name in enumerate(self.bundle["feature_names"])}
        return vec, fdict

    def predict_student_risk(
        self,
        features: Dict[str, Optional[float]],
        high_risk_threshold: Optional[float] = None,
        medium_risk_threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        x_vec, feat_values = self._preprocess(features)

        # Average sigmoid-calibrated probabilities across the 3 CV folds
        fold_probs = [0.0, 0.0, 0.0]
        folds = self.bundle["calibrated_folds"]
        for fold in folds:
            raw_p = _predict_forest_probs(fold["trees"], x_vec)
            cal_p = []
            for cls_idx in range(3):
                a, b = fold["calibrators"][cls_idx]
                z = a * raw_p[cls_idx] + b
                # Stable sigmoid 1 / (1 + exp(z)) matching sklearn _SigmoidCalibration
                if z >= 0:
                    ez = math.exp(-z)
                    sig = ez / (1.0 + ez)
                else:
                    sig = 1.0 / (1.0 + math.exp(z))
                cal_p.append(sig)
            s = sum(cal_p) or 1.0
            for cls_idx in range(3):
                fold_probs[cls_idx] += cal_p[cls_idx] / s

        p_low = fold_probs[0] / len(folds)
        p_med = fold_probs[1] / len(folds)
        p_high = fold_probs[2] / len(folds)

        hi_thresh = high_risk_threshold if high_risk_threshold is not None else float(self.bundle["high_risk_threshold"])
        med_thresh = medium_risk_threshold if medium_risk_threshold is not None else float(self.bundle["medium_risk_threshold"])

        elevated_risk_score = round(p_high + 0.45 * p_med, 4)
        if p_high >= hi_thresh or elevated_risk_score >= (hi_thresh + 0.12):
            risk_category = "HIGH"
            confidence = p_high
        elif (p_high + p_med) >= med_thresh:
            risk_category = "MEDIUM"
            confidence = max(p_med, p_high + p_med * 0.5)
        else:
            risk_category = "LOW"
            confidence = p_low

        # Exact TreeSHAP across base_trees
        n_feat = len(self.bundle["feature_names"])
        phi_sum = [0.0] * n_feat
        base_trees = self.bundle["base_trees"]
        for t in base_trees:
            _tree_shap_class2(t, x_vec, phi_sum)
        shap_vec = [v / len(base_trees) for v in phi_sum]

        abs_total = sum(abs(v) for v in shap_vec)
        if abs_total <= 1e-9:
            abs_total = 1.0

        explanations: List[Dict[str, Any]] = []
        for idx, fname in enumerate(self.bundle["feature_names"]):
            s_val = float(shap_vec[idx])
            f_val = float(feat_values[fname])
            rel_pct = round((abs(s_val) / abs_total) * 100.0, 2)
            direction = "INCREASES_RISK" if s_val > 0 else "DECREASES_RISK"
            label = FEATURE_LABELS.get(fname, fname)
            phrase = (
                f"{label} ({f_val:.1f}) is associated with "
                f"{'higher' if direction == 'INCREASES_RISK' else 'lower'} predicted academic risk "
                f"({rel_pct:.1f}% relative contribution)."
            )
            explanations.append(
                {
                    "feature_name": fname,
                    "feature_label": label,
                    "feature_value": round(f_val, 2),
                    "shap_value": round(s_val, 5),
                    "direction": direction,
                    "relative_importance_pct": rel_pct,
                    "human_explanation": phrase,
                }
            )
        explanations.sort(key=lambda item: abs(item["shap_value"]), reverse=True)

        # Teacher-facing non-causal summary & recommendations
        is_synthetic = bool(self.bundle.get("is_synthetic_demo", True))
        risk_drivers = [e for e in explanations if e["direction"] == "INCREASES_RISK"]
        top_drivers = risk_drivers[:2] if risk_drivers else explanations[:2]
        driver_names = " and ".join(e["feature_label"].lower() for e in top_drivers)

        if risk_category == "HIGH":
            summary = (
                f"Indicators such as {driver_names} are among the primary factors contributing to this elevated "
                f"risk estimate. This indicator is provided for teacher review and early academic support, not as a final judgment."
            )
        elif risk_category == "MEDIUM":
            summary = (
                f"Moderate risk indicators were observed, particularly around {driver_names}. "
                f"Periodic check-ins and targeted reinforcement are recommended."
            )
        else:
            summary = (
                f"Current academic indicators reflect steady progress, with {explanations[0]['feature_label'].lower()} "
                f"supporting low predicted risk. Continue standard academic monitoring."
            )
        if is_synthetic:
            summary += " (Demonstration model trained on synthetic data.)"

        recommendations: List[str] = []
        if feat_values.get("attendance_percentage", 100.0) < 75.0:
            recommendations.append("Schedule an attendance follow-up meeting to identify any barriers to class participation.")
        if feat_values.get("quiz_average", 100.0) < 65.0 or feat_values.get("assignment_average", 100.0) < 65.0:
            recommendations.append("Provide assignment support and structured practice resources for core coursework.")
        if feat_values.get("midterm_marks", 100.0) < 60.0:
            recommendations.append("Arrange extra tutoring or peer-assisted study sessions ahead of final examinations.")
        if feat_values.get("performance_trend", 0.0) < -6.0:
            recommendations.append("Conduct a teacher consultation to review recent midterm performance declines.")
        if feat_values.get("previous_semester_gpa", 4.0) < 2.5:
            recommendations.append("Initiate academic counseling to align study load and foundational prerequisites.")
        if not recommendations:
            recommendations.append("Maintain regular feedback check-ins and share enrichment learning resources.")

        return {
            "version_tag": self.bundle["version_tag"],
            "algorithm_name": self.bundle["algorithm_name"],
            "is_synthetic_demo": is_synthetic,
            "risk_category": risk_category,
            "risk_probability": round(p_high, 4),
            "calibrated_confidence": round(min(max(confidence, 0.0), 1.0), 4),
            "probabilities": {
                "LOW": round(p_low, 4),
                "MEDIUM": round(p_med, 4),
                "HIGH": round(p_high, 4),
            },
            "engineered_features": feat_values,
            "explanations": explanations,
            "summary_explanation": summary,
            "recommended_actions": recommendations,
        }
