import os
import joblib
import numpy as np
import pandas as pd

try:
    from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
    from sklearn.linear_model import LinearRegression
    from sklearn.metrics import mean_absolute_error, r2_score
    from sklearn.model_selection import train_test_split
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

try:
    from backend.attendance import get_attendance_summary
    from backend.marks import get_marks_summary
    from backend.student import get_student
except ImportError:
    from attendance import get_attendance_summary
    from marks import get_marks_summary
    from student import get_student

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, "models", "performance_model.pkl")


def _generate_synthetic_data(n_samples=300, seed=42):
    """Generate synthetic academic dataset for demonstration model training."""
    rng = np.random.default_rng(seed)
    attendance_pct = rng.uniform(45, 100, n_samples)
    previous_exam = rng.uniform(35, 98, n_samples)
    internal_mark = rng.uniform(30, 98, n_samples)
    assignment_score = rng.uniform(40, 100, n_samples)

    noise = rng.normal(0, 3.5, n_samples)
    future_score = (
        0.25 * attendance_pct
        + 0.30 * previous_exam
        + 0.30 * internal_mark
        + 0.15 * assignment_score
        + noise
    )
    future_score = np.clip(future_score, 0, 100)

    return pd.DataFrame({
        "attendance_pct": attendance_pct,
        "previous_exam_mark": previous_exam,
        "internal_mark": internal_mark,
        "assignment_score": assignment_score,
        "future_score": future_score,
    })


class _NumpyLinearRegressor:
    """Pure-NumPy OLS regression fallback when sklearn DLLs are blocked by OS policy."""
    def __init__(self):
        self.coef_ = None
        self.intercept_ = 0.0

    def fit(self, X, y):
        X_arr = np.asarray(X, dtype=float)
        y_arr = np.asarray(y, dtype=float)
        ones = np.ones((X_arr.shape[0], 1))
        X_b = np.hstack([ones, X_arr])
        theta, _, _, _ = np.linalg.lstsq(X_b, y_arr, rcond=None)
        self.intercept_ = float(theta[0])
        self.coef_ = theta[1:]
        return self

    def predict(self, X):
        X_arr = np.asarray(X, dtype=float)
        return self.intercept_ + X_arr @ self.coef_


def train_and_compare_models():
    """Train and compare regression models on synthetic demonstration data."""
    df = _generate_synthetic_data()
    features = ["attendance_pct", "previous_exam_mark", "internal_mark", "assignment_score"]
    X = df[features]
    y = df["future_score"]

    if SKLEARN_AVAILABLE:
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        candidates = {
            "LinearRegression": LinearRegression(),
            "RandomForestRegressor": RandomForestRegressor(n_estimators=100, random_state=42),
            "GradientBoostingRegressor": GradientBoostingRegressor(random_state=42),
        }
    else:
        split = int(0.8 * len(df))
        X_train, X_test = X.iloc[:split], X.iloc[split:]
        y_train, y_test = y.iloc[:split], y.iloc[split:]
        candidates = {
            "NumpyLinearRegression": _NumpyLinearRegressor(),
        }

    results = {}
    best_name = None
    best_mae = float("inf")
    best_model = None

    for name, model in candidates.items():
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        if SKLEARN_AVAILABLE:
            mae = round(float(mean_absolute_error(y_test, preds)), 3)
            r2 = round(float(r2_score(y_test, preds)), 3)
        else:
            y_true = np.asarray(y_test, dtype=float)
            mae = round(float(np.mean(np.abs(y_true - preds))), 3)
            ss_res = float(np.sum((y_true - preds) ** 2))
            ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
            r2 = round(1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0, 3)
        results[name] = {"mae": mae, "r2": r2}
        if mae < best_mae:
            best_mae = mae
            best_name = name
            best_model = model

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    payload = {
        "model": best_model,
        "best_model_name": best_name,
        "metrics": results,
        "is_synthetic": True,
    }
    joblib.dump(payload, MODEL_PATH)
    return payload


def _load_or_train():
    if os.path.exists(MODEL_PATH):
        return joblib.load(MODEL_PATH)
    return train_and_compare_models()


def predict_student_performance(register_number):
    """Predict future academic performance for a student."""
    student = get_student(register_number)
    if not student:
        return {"success": False, "error": f"Student '{register_number}' not found."}

    att_summary = get_attendance_summary(register_number)
    marks_summary = get_marks_summary(register_number)

    overall_att = att_summary["overall"]["percentage"]
    records = marks_summary["records"]

    if not records:
        return {
            "success": False,
            "error": "No internal marks records found for this student to generate a prediction.",
        }

    bundle = _load_or_train()
    model = bundle["model"]

    subject_predictions = []
    support_subjects = []
    for r in records:
        att_for_subj = next(
            (s["percentage"] for s in att_summary["subjects"] if s["subject"] == r["subject"]),
            overall_att,
        )
        prev_exam = r.get("previous_exam_mark") or r["internal_mark"]
        assign = r.get("assignment_score") or r["internal_mark"]

        X_input = pd.DataFrame([{
            "attendance_pct": att_for_subj,
            "previous_exam_mark": prev_exam,
            "internal_mark": r["internal_mark"],
            "assignment_score": assign,
        }])
        pred_score = round(float(np.clip(model.predict(X_input)[0], 0, 100)), 2)
        needs_support = pred_score < 60.0
        if needs_support:
            support_subjects.append(r["subject"])

        subject_predictions.append({
            "subject": r["subject"],
            "current_internal": r["internal_mark"],
            "attendance_pct": att_for_subj,
            "predicted_score": pred_score,
            "needs_support": needs_support,
        })

    avg_predicted = round(
        sum(p["predicted_score"] for p in subject_predictions) / len(subject_predictions), 2
    )

    recommendations = []
    if support_subjects:
        recommendations.append(
            f"Prioritize {', '.join(support_subjects)} with targeted practice and faculty office hours."
        )
    if overall_att < 75.0:
        recommendations.append(
            f"Improve overall attendance (currently {overall_att}%) to boost exam readiness."
        )
    if not recommendations:
        recommendations.append("On track for strong performance. Continue consistent revision.")

    return {
        "success": True,
        "register_number": register_number,
        "student_name": student["name"],
        "estimated_overall_score": avg_predicted,
        "subject_predictions": subject_predictions,
        "subjects_requiring_support": support_subjects,
        "recommendations": recommendations,
        "model_info": {
            "model_used": bundle["best_model_name"],
            "metrics": bundle["metrics"],
            "prediction_type": "Demonstration (trained on synthetic data)",
            "disclaimer": "This is a demonstration ML estimate based on synthetic training data and is not a guaranteed academic outcome.",
        },
    }
