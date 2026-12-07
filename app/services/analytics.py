"""Dataset statistics for the dashboard, visualization page and reports (cached per file version)."""
import numpy as np
import pandas as pd

from ml.pipeline import (DATASET_PATH, DIET_OPTIONS, SLEEP_OPTIONS, clean, degree_level, load_raw,
                         to_features)

_cache = {"mtime": None, "stats": None}


def _rate_table(df, col, order=None):
    g = df.groupby(col, observed=True)["depression"].agg(["mean", "count"])
    if order is not None:
        g = g.reindex([o for o in order if o in g.index])
    return {"labels": [str(i) for i in g.index], "rate": [round(float(v) * 100, 1) for v in g["mean"]],
            "count": [int(v) for v in g["count"]]}


def _hist(series_dep, series_ok, bins):
    a, edges = np.histogram(series_dep, bins=bins)
    b, _ = np.histogram(series_ok, bins=edges)
    labels = [f"{edges[i]:.0f}-{edges[i + 1]:.0f}" if edges[1] - edges[0] >= 1 else f"{edges[i]:.1f}"
              for i in range(len(edges) - 1)]
    return {"labels": labels, "depressed": a.tolist(), "not_depressed": b.tolist()}


def get_stats():
    mtime = DATASET_PATH.stat().st_mtime
    if _cache["mtime"] == mtime:
        return _cache["stats"]

    raw = load_raw()
    df, cleaning = clean(raw)
    df["degree_level"] = df["degree"].map(degree_level)
    df["age_group"] = pd.cut(df["age"], [0, 20, 24, 28, 32, 100], labels=["18-20", "21-24", "25-28", "29-32", "33+"])
    df["cgpa_group"] = pd.cut(df["cgpa"], [-0.1, 6, 7, 8, 9, 10], labels=["<6", "6-7", "7-8", "8-9", "9-10"])
    df["hours_group"] = pd.cut(df["study_hours"], [-1, 3, 6, 9, 12], labels=["0-3", "4-6", "7-9", "10-12"])

    total = len(df)
    dep = df[df["depression"] == 1]
    ok = df[df["depression"] == 0]
    sleep_hours = df["sleep_duration"].map({"Less than 5 hours": 4.5, "5-6 hours": 5.5, "7-8 hours": 7.5,
                                            "More than 8 hours": 8.5})
    overview = {
        "total": total,
        "depressed": int(len(dep)),
        "rate": round(len(dep) / total * 100, 1),
        "avg_age": round(float(df["age"].mean()), 1),
        "avg_cgpa": round(float(df["cgpa"].mean()), 2),
        "avg_sleep": round(float(sleep_hours.mean()), 1),
        "avg_study_hours": round(float(df["study_hours"].mean()), 1),
        "pct_suicidal": round(float((df["suicidal_thoughts"] == "Yes").mean() * 100), 1),
        "pct_family": round(float((df["family_history"] == "Yes").mean() * 100), 1),
        "pct_female": round(float((df["gender"] == "Female").mean() * 100), 1),
        "raw_rows": int(len(raw)),
        "columns": int(raw.shape[1]),
    }

    rate_by = {
        "gender": _rate_table(df, "gender"),
        "sleep_duration": _rate_table(df, "sleep_duration", SLEEP_OPTIONS),
        "dietary_habits": _rate_table(df, "dietary_habits", DIET_OPTIONS),
        "academic_pressure": _rate_table(df, "academic_pressure", sorted(df["academic_pressure"].unique())),
        "financial_stress": _rate_table(df, "financial_stress", sorted(df["financial_stress"].unique())),
        "study_satisfaction": _rate_table(df, "study_satisfaction", sorted(df["study_satisfaction"].unique())),
        "degree_level": _rate_table(df, "degree_level", ["High school", "Bachelor", "Master", "Doctorate", "Other"]),
        "suicidal_thoughts": _rate_table(df, "suicidal_thoughts", ["No", "Yes"]),
        "family_history": _rate_table(df, "family_history", ["No", "Yes"]),
        "age_group": _rate_table(df, "age_group"),
        "cgpa_group": _rate_table(df, "cgpa_group"),
        "hours_group": _rate_table(df, "hours_group"),
    }
    # Fix float labels like "5.0" -> "5"
    for k in ("academic_pressure", "financial_stress", "study_satisfaction"):
        rate_by[k]["labels"] = [str(int(float(x))) for x in rate_by[k]["labels"]]

    city = raw.copy()
    city = city[city["City"].map(city["City"].value_counts()) >= 50]
    city_rates = city.groupby("City")["Depression"].agg(["mean", "count"]).sort_values("mean", ascending=False).head(15)

    feats = to_features(df).drop(columns=["degree_level"])
    feats["depression"] = df["depression"].values
    corr = feats.corr().round(2)
    from ml.pipeline import FACTOR_LABELS
    corr_labels = [FACTOR_LABELS.get(c, "Depression") for c in corr.columns]

    stats = {
        "overview": overview,
        "cleaning": cleaning,
        "rate_by": rate_by,
        "city": {"labels": list(city_rates.index), "rate": [round(float(v) * 100, 1) for v in city_rates["mean"]]},
        "hist": {
            "age": _hist(dep["age"], ok["age"], bins=[18, 20, 22, 24, 26, 28, 30, 32, 34, 40, 60]),
            "cgpa": _hist(dep["cgpa"], ok["cgpa"], bins=np.arange(5, 10.5, 0.5)),
        },
        "class_balance": {"labels": ["Depressed", "Not depressed"], "values": [int(len(dep)), int(len(ok))]},
        "correlation": {"labels": corr_labels, "matrix": corr.values.tolist(),
                        "target": [{"label": l, "value": float(v)} for l, v in
                                   sorted(zip(corr_labels[:-1], corr["depression"].values[:-1]),
                                          key=lambda x: abs(x[1]), reverse=True)]},
    }
    _cache.update(mtime=mtime, stats=stats)
    return stats


def column_summary(raw: pd.DataFrame):
    """Per-column summary for the dataset management page."""
    rows = []
    for c in raw.columns:
        s = raw[c]
        numeric = pd.api.types.is_numeric_dtype(s)
        rows.append({
            "name": c,
            "type": "numeric" if numeric else "text",
            "missing": int(s.isna().sum()),
            "unique": int(s.nunique()),
            "sample": ", ".join(map(str, s.dropna().unique()[:4])),
            "min": round(float(s.min()), 2) if numeric else None,
            "max": round(float(s.max()), 2) if numeric else None,
            "mean": round(float(s.mean()), 2) if numeric else None,
        })
    return rows
