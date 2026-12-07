import shutil
from datetime import datetime
from io import BytesIO

import pandas as pd
from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, send_file, url_for
from flask_login import current_user

from ml.pipeline import (DATA_DIR, DATASET_PATH, ORIGINAL_PATH, clean, load_raw, read_metrics,
                         set_active_model, validate_columns)

from ..models import AppSetting, ContactMessage, Prediction, User, db
from ..security import admin_required
from ..services import reports, training
from ..services.analytics import column_summary, get_stats
from .analytics import app_activity
from .auth import validate_password

bp = Blueprint("admin", __name__, url_prefix="/admin")


# --------------------------------------------------------------------------- users (page 11)
@bp.route("/users")
@admin_required
def users():
    q = request.args.get("q", "").strip()
    role = request.args.get("role", "")
    query = User.query
    if q:
        like = f"%{q}%"
        query = query.filter((User.name.ilike(like)) | (User.email.ilike(like)) | (User.university.ilike(like)))
    if role in ("student", "admin"):
        query = query.filter_by(role=role)
    users_ = query.order_by(User.created_at.desc()).all()
    alerts = (Prediction.query.filter(Prediction.level == "high", Prediction.user_id.isnot(None))
              .order_by(Prediction.reviewed, Prediction.created_at.desc()).limit(50).all())
    messages = ContactMessage.query.order_by(ContactMessage.is_read, ContactMessage.created_at.desc()).limit(50).all()
    tab = request.args.get("tab", "users")
    latest = {u.id: u.predictions.order_by(Prediction.created_at.desc()).first() for u in users_}
    return render_template("admin/users.html", users=users_, q=q, role=role, alerts=alerts, messages=messages,
                           tab=tab, latest=latest)


@bp.route("/users/create", methods=["POST"])
@admin_required
def create_user():
    f = request.form
    email = f.get("email", "").strip().lower()
    err = None
    if len(f.get("name", "").strip()) < 2 or "@" not in email:
        err = "Enter a name and a valid email."
    elif User.query.filter_by(email=email).first():
        err = "An account with this email already exists."
    elif validate_password(f.get("password", "")):
        err = validate_password(f.get("password", ""))
    if err:
        flash(err, "danger")
    else:
        u = User(name=f["name"].strip()[:120], email=email, role="admin" if f.get("role") == "admin" else "student",
                 university=f.get("university", "").strip()[:160] or None)
        u.set_password(f["password"])
        db.session.add(u)
        db.session.commit()
        flash("Account created.", "success")
    return redirect(url_for("admin.users"))


@bp.route("/users/<int:uid>", methods=["GET", "POST"])
@admin_required
def user_detail(uid):
    u = db.session.get(User, uid) or abort(404)
    if request.method == "POST":
        action = request.form.get("action")
        if u.id == current_user.id and action in ("toggle", "role", "delete"):
            flash("You can't change or delete your own admin account here.", "warning")
        elif action == "toggle":
            u.active = not u.active
            flash("Account enabled." if u.active else "Account disabled.", "info")
        elif action == "role":
            u.role = "admin" if u.role == "student" else "student"
            flash("Role updated.", "info")
        elif action == "reset_password":
            pw = request.form.get("password", "")
            if validate_password(pw):
                flash(validate_password(pw), "danger")
            else:
                u.set_password(pw)
                flash("Password reset.", "success")
        elif action == "delete":
            db.session.delete(u)
            db.session.commit()
            flash("Account deleted.", "info")
            return redirect(url_for("admin.users"))
        db.session.commit()
        return redirect(url_for("admin.user_detail", uid=uid))
    preds = u.predictions.order_by(Prediction.created_at.desc()).all()
    chart = [{"date": p.created_at.strftime("%d/%m"), "prob": round(p.probability * 100, 1)} for p in reversed(preds)]
    return render_template("admin/user_detail.html", u=u, preds=preds, chart=chart)


@bp.route("/alerts/<int:pid>/review", methods=["POST"])
@admin_required
def review_alert(pid):
    p = db.session.get(Prediction, pid) or abort(404)
    p.reviewed = not p.reviewed
    p.note = request.form.get("note", "").strip()[:300] or p.note
    db.session.commit()
    return redirect(url_for("admin.users", tab="alerts"))


@bp.route("/messages/<int:mid>/read", methods=["POST"])
@admin_required
def read_message(mid):
    m = db.session.get(ContactMessage, mid) or abort(404)
    m.is_read = not m.is_read
    db.session.commit()
    return redirect(url_for("admin.users", tab="messages"))


# --------------------------------------------------------------------------- dataset (page 12)
@bp.route("/dataset")
@admin_required
def dataset():
    raw = load_raw()
    page = max(1, request.args.get("page", 1, type=int))
    per = 25
    q = request.args.get("q", "").strip()
    target = request.args.get("target", "")
    view = raw
    if q:
        mask = view.astype(str).apply(lambda col: col.str.contains(q, case=False, regex=False)).any(axis=1)
        view = view[mask]
    if target in ("0", "1"):
        view = view[view["Depression"] == int(target)]
    pages = max(1, (len(view) + per - 1) // per)
    page = min(page, pages)
    rows = view.iloc[(page - 1) * per: page * per]
    _, cleaning = clean(raw)
    info = {
        "rows": len(raw), "cols": raw.shape[1], "missing": int(raw.isna().sum().sum()),
        "duplicates": int(raw.duplicated().sum()), "size_kb": round(DATASET_PATH.stat().st_size / 1024),
        "modified": datetime.fromtimestamp(DATASET_PATH.stat().st_mtime),
        "is_original": DATASET_PATH.read_bytes() == ORIGINAL_PATH.read_bytes(),
    }
    return render_template("admin/dataset.html", columns=list(raw.columns), rows=rows.to_dict("records"),
                           page=page, pages=pages, total=len(view), q=q, target=target, info=info,
                           summary=column_summary(raw), cleaning=cleaning)


@bp.route("/dataset/upload", methods=["POST"])
@admin_required
def upload_dataset():
    f = request.files.get("file")
    if not f or not f.filename.lower().endswith(".csv"):
        flash("Choose a .csv file.", "danger")
        return redirect(url_for("admin.dataset"))
    try:
        df = pd.read_csv(f)
    except Exception:  # noqa: BLE001
        flash("This file couldn't be read as CSV.", "danger")
        return redirect(url_for("admin.dataset"))
    missing = validate_columns(df)
    if missing:
        flash("Missing columns: " + ", ".join(missing), "danger")
        return redirect(url_for("admin.dataset"))
    cleaned, _ = clean(df)
    if len(cleaned) < 200 or cleaned["depression"].nunique() < 2:
        flash("The file needs at least 200 valid rows with both classes (0 and 1).", "danger")
        return redirect(url_for("admin.dataset"))
    mode = request.form.get("mode", "replace")
    if mode == "append":
        df = pd.concat([load_raw(), df[load_raw().columns.intersection(df.columns)]], ignore_index=True)
    backup = DATA_DIR / f"backup_{datetime.now():%Y%m%d_%H%M%S}.csv"
    shutil.copy(DATASET_PATH, backup)
    df.to_csv(DATASET_PATH, index=False)
    flash(f"Dataset updated ({len(df):,} rows). Retrain the models to use the new data.", "success")
    return redirect(url_for("admin.dataset"))


@bp.route("/dataset/restore", methods=["POST"])
@admin_required
def restore_dataset():
    shutil.copy(ORIGINAL_PATH, DATASET_PATH)
    flash("Original dataset restored. Retrain the models to use it.", "info")
    return redirect(url_for("admin.dataset"))


@bp.route("/dataset/download")
@admin_required
def download_dataset():
    which = request.args.get("which", "raw")
    if which == "clean":
        df, _ = clean(load_raw())
        buf = BytesIO(df.to_csv(index=False).encode())
        return send_file(buf, mimetype="text/csv", as_attachment=True, download_name="dataset_clean.csv")
    return send_file(DATASET_PATH, mimetype="text/csv", as_attachment=True, download_name="dataset.csv")


# --------------------------------------------------------------------------- models (page 13)
@bp.route("/models")
@admin_required
def models():
    return render_template("admin/models.html", meta=read_metrics(), status=training.status)


@bp.route("/models/train", methods=["POST"])
@admin_required
def train():
    if training.start_training():
        flash("Training started. It takes about a minute.", "info")
    else:
        flash("Training is already running.", "warning")
    return redirect(url_for("admin.models"))


@bp.route("/models/status")
@admin_required
def train_status():
    return jsonify(training.status)


@bp.route("/models/activate/<key>", methods=["POST"])
@admin_required
def activate(key):
    try:
        set_active_model(key)
        flash("Active model changed. New predictions use it now.", "success")
    except ValueError:
        abort(404)
    return redirect(url_for("admin.models"))


# --------------------------------------------------------------------------- reports (page 14)
@bp.route("/reports")
@admin_required
def reports_page():
    return render_template("admin/reports.html", meta=read_metrics(), activity=app_activity(),
                           overview=get_stats()["overview"])


@bp.route("/reports/<kind>.pdf")
@admin_required
def report_pdf(kind):
    if kind == "dataset":
        buf = reports.dataset_report(get_stats())
    elif kind == "models":
        buf = reports.model_report(read_metrics())
    elif kind == "activity":
        buf = reports.activity_report(app_activity())
    elif kind == "full":
        buf = reports.full_report(get_stats(), read_metrics(), app_activity())
    else:
        abort(404)
    return send_file(buf, mimetype="application/pdf", as_attachment=request.args.get("view") != "1",
                     download_name=f"mindscope_{kind}_report_{datetime.now():%Y%m%d}.pdf")


@bp.route("/reports/predictions.csv")
@admin_required
def predictions_csv():
    rows = []
    for p in Prediction.query.order_by(Prediction.created_at).all():
        r = {"id": p.id, "date": p.created_at, "user": p.user.email if p.user else "", "probability": p.probability,
             "level": p.level, "model": p.model_name, "reviewed": p.reviewed}
        r.update(p.inputs)
        rows.append(r)
    buf = BytesIO(pd.DataFrame(rows).to_csv(index=False).encode())
    return send_file(buf, mimetype="text/csv", as_attachment=True, download_name="predictions.csv")


# --------------------------------------------------------------------------- app settings (page 15)
@bp.route("/settings", methods=["POST"])
@admin_required
def app_settings():
    f = request.form
    try:
        th = float(f.get("high_risk_threshold", "0.65"))
        if not 0.4 <= th <= 0.95:
            raise ValueError
    except ValueError:
        flash("The threshold must be between 0.40 and 0.95.", "danger")
        return redirect(url_for("student.settings"))
    AppSetting.put("high_risk_threshold", f"{th:.2f}")
    AppSetting.put("allow_registration", "1" if f.get("allow_registration") else "0")
    AppSetting.put("helpline", f.get("helpline", "").strip()[:500] or AppSetting.DEFAULTS["helpline"])
    AppSetting.put("support_email", f.get("support_email", "").strip()[:160] or AppSetting.DEFAULTS["support_email"])
    db.session.commit()
    flash("Application settings saved.", "success")
    return redirect(url_for("student.settings"))
