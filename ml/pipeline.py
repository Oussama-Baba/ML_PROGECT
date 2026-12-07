"""Machine-learning pipeline: cleaning, feature engineering, training, prediction, explanation."""
from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ARTIFACTS = BASE_DIR / "ml" / "artifacts"
DATASET_PATH = DATA_DIR / "dataset.csv"
ORIGINAL_PATH = DATA_DIR / "original_dataset.csv"
METRICS_PATH = ARTIFACTS / "metrics.json"

# Raw CSV column -> internal key
RAW_TO_KEY = {
    "Gender": "gender",
    "Age": "age",
    "Academic Pressure": "academic_pressure",
    "CGPA": "cgpa",
    "Study Satisfaction": "study_satisfaction",
    "Sleep Duration": "sleep_duration",
    "Dietary Habits": "dietary_habits",
    "Degree": "degree",
    "Have you ever had suicidal thoughts ?": "suicidal_thoughts",
    "Work/Study Hours": "study_hours",
    "Financial Stress": "financial_stress",
    "Family History of Mental Illness": "family_history",
    "Depression": "depression",
}
REQUIRED_COLUMNS = list(RAW_TO_KEY)

SLEEP_OPTIONS = ["Less than 5 hours", "5-6 hours", "7-8 hours", "More than 8 hours"]
SLEEP_MAP = {"Less than 5 hours": 4.5, "5-6 hours": 5.5, "7-8 hours": 7.5, "More than 8 hours": 8.5}
DIET_OPTIONS = ["Unhealthy", "Moderate", "Healthy"]
DIET_MAP = {"Unhealthy": 0, "Moderate": 1, "Healthy": 2}

NUMERIC = ["age", "academic_pressure", "cgpa", "study_satisfaction", "sleep_hours",
           "diet_score", "study_hours", "financial_stress",
           "gender_male", "suicidal_thoughts", "family_history"]
CATEGORICAL = ["degree_level"]

# Human-readable factor names (shown in explanations / charts)
FACTOR_LABELS = {
    "age": "Age",
    "academic_pressure": "Academic pressure",
    "cgpa": "CGPA",
    "study_satisfaction": "Study satisfaction",
    "sleep_hours": "Sleep duration",
    "diet_score": "Dietary habits",
    "study_hours": "Study hours per day",
    "financial_stress": "Financial stress",
    "gender_male": "Gender",
    "suicidal_thoughts": "Suicidal thoughts",
    "family_history": "Family history of mental illness",
    "degree_level": "Degree level",
}
# Factors a student can act on (used for tips and the what-if simulator)
MODIFIABLE = ["academic_pressure", "study_satisfaction", "sleep_hours", "diet_score",
              "study_hours", "financial_stress"]

MODEL_SPECS = {
    "logreg": ("Logistic Regression", lambda: LogisticRegression(max_iter=2000)),
    "tree": ("Decision Tree", lambda: DecisionTreeClassifier(max_depth=8, min_samples_leaf=20, random_state=42)),
    "forest": ("Random Forest", lambda: RandomForestClassifier(n_estimators=250, max_depth=14, min_samples_leaf=5,
                                                               n_jobs=-1, random_state=42)),
    "gboost": ("Gradient Boosting", lambda: HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05,
                                                                           random_state=42)),
    "knn": ("K-Nearest Neighbors", lambda: KNeighborsClassifier(n_neighbors=25)),
}


# --------------------------------------------------------------------------- cleaning
def degree_level(degree: str) -> str:
    d = str(degree).strip()
    if d == "Class 12":
        return "High school"
    if d == "PhD":
        return "Doctorate"
    if d in ("MBBS", "LLB") or d.startswith("B"):
        return "Bachelor"
    if d in ("MD", "LLM") or d.startswith("M"):
        return "Master"
    return "Other"


def load_raw(path: Path | str = DATASET_PATH) -> pd.DataFrame:
    return pd.read_csv(path)


def validate_columns(df: pd.DataFrame) -> list[str]:
    """Return the list of required columns missing from an uploaded dataset."""
    return [c for c in REQUIRED_COLUMNS if c not in df.columns]


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Rename, drop invalid rows and return (clean_df, cleaning_report)."""
    report = {"rows_before": int(len(df))}
    df = df[REQUIRED_COLUMNS].rename(columns=RAW_TO_KEY).copy()
    for col in ["gender", "sleep_duration", "dietary_habits", "degree", "suicidal_thoughts", "family_history"]:
        df[col] = df[col].astype(str).str.strip().str.strip("'\"")
    n = len(df)
    df = df[df["sleep_duration"].isin(SLEEP_MAP) & df["dietary_habits"].isin(DIET_MAP)]
    report["removed_others"] = int(n - len(df))
    n = len(df)
    for col in ["age", "academic_pressure", "cgpa", "study_satisfaction", "study_hours", "financial_stress", "depression"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna()
    report["removed_missing"] = int(n - len(df))
    n = len(df)
    df = df.drop_duplicates()
    report["removed_duplicates"] = int(n - len(df))
    df["depression"] = df["depression"].astype(int)
    report["rows_after"] = int(len(df))
    return df.reset_index(drop=True), report


def to_features(df: pd.DataFrame) -> pd.DataFrame:
    """Turn clean/keyed rows (or questionnaire answers) into model features."""
    out = pd.DataFrame(index=df.index)
    out["age"] = df["age"].astype(float)
    out["academic_pressure"] = df["academic_pressure"].astype(float)
    out["cgpa"] = df["cgpa"].astype(float)
    out["study_satisfaction"] = df["study_satisfaction"].astype(float)
    out["sleep_hours"] = df["sleep_duration"].map(SLEEP_MAP).astype(float)
    out["diet_score"] = df["dietary_habits"].map(DIET_MAP).astype(float)
    out["study_hours"] = df["study_hours"].astype(float)
    out["financial_stress"] = df["financial_stress"].astype(float)
    out["gender_male"] = (df["gender"] == "Male").astype(float)
    out["suicidal_thoughts"] = (df["suicidal_thoughts"] == "Yes").astype(float)
    out["family_history"] = (df["family_history"] == "Yes").astype(float)
    out["degree_level"] = df["degree"].map(degree_level)
    return out


def build_pipeline(estimator) -> Pipeline:
    pre = ColumnTransformer([
        ("num", StandardScaler(), NUMERIC),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
    ])
    return Pipeline([("prep", pre), ("model", estimator)])


# --------------------------------------------------------------------------- training
def train_all(dataset_path: Path | str = DATASET_PATH, progress=None) -> dict:
    """Train every model, evaluate it on a held-out test set and save artifacts."""
    def step(msg):
        if progress:
            progress(msg)

    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    step("Loading and cleaning data")
    df, cleaning = clean(load_raw(dataset_path))
    X, y = to_features(df), df["depression"]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
    rng = np.random.RandomState(0)
    imp_idx = rng.choice(len(X_te), size=min(1500, len(X_te)), replace=False)

    results = {}
    for key, (name, factory) in MODEL_SPECS.items():
        step(f"Training {name}")
        t0 = time.time()
        pipe = build_pipeline(factory())
        pipe.fit(X_tr, y_tr)
        train_time = time.time() - t0
        proba = pipe.predict_proba(X_te)[:, 1]
        pred = (proba >= 0.5).astype(int)
        fpr, tpr, _ = roc_curve(y_te, proba)
        pts = np.linspace(0, len(fpr) - 1, num=min(60, len(fpr))).astype(int)
        imp = permutation_importance(pipe, X_te.iloc[imp_idx], y_te.iloc[imp_idx], n_repeats=3,
                                     random_state=42, scoring="roc_auc")
        importance = sorted(
            [{"feature": FACTOR_LABELS[c], "key": c, "value": round(float(v), 4)}
             for c, v in zip(X.columns, imp.importances_mean)],
            key=lambda r: r["value"], reverse=True)
        results[key] = {
            "name": name,
            "metrics": {
                "accuracy": round(accuracy_score(y_te, pred), 4),
                "precision": round(precision_score(y_te, pred), 4),
                "recall": round(recall_score(y_te, pred), 4),
                "f1": round(f1_score(y_te, pred), 4),
                "roc_auc": round(roc_auc_score(y_te, proba), 4),
            },
            "confusion_matrix": confusion_matrix(y_te, pred).tolist(),
            "roc": {"fpr": [round(float(fpr[i]), 4) for i in pts], "tpr": [round(float(tpr[i]), 4) for i in pts]},
            "importance": importance,
            "train_time": round(train_time, 2),
        }
        joblib.dump(pipe, ARTIFACTS / f"{key}.joblib")

    best = max(results, key=lambda k: (results[k]["metrics"]["f1"], results[k]["metrics"]["roc_auc"]))
    baseline = {c: (float(X[c].median()) if c in NUMERIC else X[c].mode()[0]) for c in X.columns}
    previous = read_metrics() or {}
    active = previous.get("active") if previous.get("active") in results else best
    meta = {
        "trained_at": datetime.now().isoformat(timespec="seconds"),
        "train_rows": int(len(X_tr)),
        "test_rows": int(len(X_te)),
        "cleaning": cleaning,
        "models": results,
        "best": best,
        "active": active,
        "baseline": baseline,
    }
    METRICS_PATH.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    _MODEL_CACHE.clear()
    step("Done")
    return meta


# --------------------------------------------------------------------------- inference
_MODEL_CACHE: dict = {}


def read_metrics() -> dict | None:
    if METRICS_PATH.exists():
        return json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    return None


def set_active_model(key: str) -> None:
    meta = read_metrics()
    if not meta or key not in meta["models"]:
        raise ValueError("Unknown model")
    meta["active"] = key
    METRICS_PATH.write_text(json.dumps(meta, indent=2), encoding="utf-8")


def load_model(key: str | None = None):
    meta = read_metrics()
    if meta is None:
        raise RuntimeError("No trained model. Run: python -m ml.train")
    key = key or meta["active"]
    if key not in _MODEL_CACHE:
        _MODEL_CACHE[key] = joblib.load(ARTIFACTS / f"{key}.joblib")
    return key, _MODEL_CACHE[key], meta


def risk_level(prob: float, high_threshold: float = 0.65) -> str:
    if prob >= high_threshold:
        return "high"
    if prob >= 0.35:
        return "moderate"
    return "low"


def predict(answers: dict, high_threshold: float = 0.65, explain: bool = True) -> dict:
    """Predict for one questionnaire. `answers` uses internal keys (see RAW_TO_KEY values)."""
    key, model, meta = load_model()
    row = to_features(pd.DataFrame([answers]))
    prob = float(model.predict_proba(row)[0, 1])
    result = {
        "probability": round(prob, 4),
        "label": int(prob >= 0.5),
        "level": risk_level(prob, high_threshold),
        "model_key": key,
        "model_name": meta["models"][key]["name"],
    }
    if explain:
        result["contributions"] = explain_row(model, row, meta["baseline"], prob)
    return result


def _logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def explain_row(model, row: pd.DataFrame, baseline: dict, prob: float) -> list[dict]:
    """Local, model-agnostic explanation. Each factor is reset to the value of a typical student
    (dataset median / mode); the change is measured in log-odds so it stays meaningful even when
    the probability is close to 0 or 1.
    impact = log-odds change (positive = raises risk); share = signed share of total influence."""
    variants = []
    for col in row.columns:
        v = row.copy()
        v[col] = baseline[col]
        variants.append(v)
    probs = model.predict_proba(pd.concat(variants, ignore_index=True))[:, 1]
    deltas = _logit(prob) - _logit(probs)
    total = float(np.abs(deltas).sum()) or 1.0
    contribs = []
    for col, d in zip(row.columns, deltas):
        share = float(d) / total
        if abs(share) < 0.02:
            continue
        contribs.append({"key": col, "label": FACTOR_LABELS[col], "impact": round(float(d), 4),
                         "share": round(share, 4), "modifiable": col in MODIFIABLE})
    return sorted(contribs, key=lambda c: abs(c["impact"]), reverse=True)
