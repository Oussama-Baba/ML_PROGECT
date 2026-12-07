import json
from functools import lru_cache

from flask import (Blueprint, abort, flash, jsonify, redirect, render_template, request, send_file, session,
                   url_for)
from flask_login import current_user, login_required, logout_user

from ml.pipeline import DIET_OPTIONS, ORIGINAL_PATH, SLEEP_OPTIONS, load_raw, predict

from ..models import AppSetting, Prediction, db
from ..services.reports import prediction_report
from ..services.tips import build_tips
from .auth import validate_password

bp = Blueprint("student", __name__)

FIELDS = {  # key: (type, min, max)
    "age": (int, 16, 60),
    "cgpa": (float, 0, 10),
    "academic_pressure": (int, 1, 5),
    "study_satisfaction": (int, 1, 5),
    "study_hours": (int, 0, 12),
    "financial_stress": (int, 1, 5),
}
CHOICES = {
    "gender": ["Male", "Female"],
    "sleep_duration": SLEEP_OPTIONS,
    "dietary_habits": DIET_OPTIONS,
    "suicidal_thoughts": ["No", "Yes"],
    "family_history": ["No", "Yes"],
}


@lru_cache(maxsize=1)
def degree_options():
    return sorted(d for d in load_raw(ORIGINAL_PATH)["Degree"].astype(str).str.strip("'\" ").unique()
                  if d != "Others") + ["Others"]


def parse_answers(form):
    answers, errors = {}, []
    for key, (cast, lo, hi) in FIELDS.items():
        try:
            val = cast(str(form.get(key, "")).replace(",", "."))
            if not lo <= val <= hi:
                raise ValueError
            answers[key] = val
        except ValueError:
            errors.append(key)
    for key, options in CHOICES.items():
        val = form.get(key)
        if val not in options:
            errors.append(key)
        answers[key] = val
    deg = form.get("degree")
    if deg not in degree_options():
        errors.append("degree")
    answers["degree"] = deg
    return answers, errors


def threshold():
    try:
        return float(AppSetting.get("high_risk_threshold"))
    except (TypeError, ValueError):
        return 0.65


@bp.route("/questionnaire", methods=["GET", "POST"])
def questionnaire():
    defaults = {}
    if current_user.is_authenticated:
        last = current_user.predictions.order_by(Prediction.created_at.desc()).first()
        defaults = last.inputs if last else {}
        defaults.setdefault("gender", current_user.gender)
        defaults.setdefault("age", current_user.age)
        defaults.setdefault("degree", current_user.degree)
    errors = []
    if request.method == "POST":
        answers, errors = parse_answers(request.form)
        defaults = request.form
        if not errors:
            res = predict(answers, high_threshold=threshold())
            pred = Prediction(inputs_json=json.dumps(answers), probability=res["probability"], label=res["label"],
                              level=res["level"], model_key=res["model_key"], model_name=res["model_name"],
                              contributions_json=json.dumps(res["contributions"]))
            if current_user.is_authenticated and current_user.save_history:
                pred.user_id = current_user.id
                db.session.add(pred)
                db.session.commit()
                return redirect(url_for("student.result", pid=pred.id))
            session["guest_prediction"] = {k: getattr(pred, k) for k in (
                "inputs_json", "probability", "label", "level", "model_key", "model_name", "contributions_json")}
            return redirect(url_for("student.result", pid=0))
    return render_template("student/questionnaire.html", defaults=defaults, errors=errors,
                           degrees=degree_options(), choices=CHOICES)


def _get_prediction(pid):
    if pid == 0:
        data = session.get("guest_prediction")
        if not data:
            abort(404)
        from datetime import datetime
        p = Prediction(**data)
        p.id, p.created_at = 0, datetime.now()
        return p
    p = db.session.get(Prediction, pid)
    if not p:
        abort(404)
    if not current_user.is_authenticated or (p.user_id != current_user.id and not current_user.is_admin):
        abort(403)
    return p


@bp.route("/result/<int:pid>")
def result(pid):
    p = _get_prediction(pid)
    tips = build_tips(p.contributions, p.inputs)
    history = []
    if p.user_id:
        history = [{"date": h.created_at.strftime("%d/%m"), "prob": round(h.probability * 100, 1)}
                   for h in p.user.predictions.order_by(Prediction.created_at).limit(20)]
    return render_template("student/result.html", p=p, tips=tips, helpline=AppSetting.get("helpline"),
                           history=history, choices=CHOICES, threshold=threshold())


@bp.route("/result/<int:pid>/pdf")
def result_pdf(pid):
    p = _get_prediction(pid)
    buf = prediction_report(p, p.user if p.user_id else None, build_tips(p.contributions, p.inputs),
                            AppSetting.get("helpline"))
    return send_file(buf, mimetype="application/pdf", as_attachment=True,
                     download_name=f"mindscope_result_{pid or 'guest'}.pdf")


@bp.route("/api/what-if", methods=["POST"])
def what_if():
    answers, errors = parse_answers(request.get_json(silent=True) or {})
    if errors:
        return jsonify(error="invalid", fields=errors), 400
    res = predict(answers, high_threshold=threshold(), explain=False)
    return jsonify(probability=res["probability"], level=res["level"])


@bp.route("/history")
@login_required
def history():
    preds = current_user.predictions.order_by(Prediction.created_at.desc()).all()
    chart = [{"date": p.created_at.strftime("%d/%m %H:%M"), "prob": round(p.probability * 100, 1)}
             for p in reversed(preds)]
    return render_template("student/history.html", preds=preds, chart=chart)


@bp.route("/history/<int:pid>/delete", methods=["POST"])
@login_required
def delete_prediction(pid):
    p = db.session.get(Prediction, pid)
    if not p or p.user_id != current_user.id:
        abort(404)
    db.session.delete(p)
    db.session.commit()
    flash("Result deleted.", "info")
    return redirect(url_for("student.history"))


@bp.route("/history/clear", methods=["POST"])
@login_required
def clear_history():
    current_user.predictions.delete()
    db.session.commit()
    flash("Your history is cleared.", "info")
    return redirect(url_for("student.history"))


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    u = current_user
    if request.method == "POST":
        action = request.form.get("action")
        if action == "info":
            name = request.form.get("name", "").strip()
            if len(name) < 2:
                flash("Enter your full name.", "danger")
            else:
                u.name = name[:120]
                u.gender = request.form.get("gender") if request.form.get("gender") in CHOICES["gender"] else None
                try:
                    age = int(request.form.get("age") or 0)
                    u.age = age if 16 <= age <= 60 else None
                except ValueError:
                    u.age = None
                u.university = request.form.get("university", "").strip()[:160] or None
                deg = request.form.get("degree")
                u.degree = deg if deg in degree_options() else None
                u.phone = request.form.get("phone", "").strip()[:30] or None
                db.session.commit()
                flash("Profile saved.", "success")
        elif action == "password":
            new = request.form.get("new_password", "")
            if not u.check_password(request.form.get("current_password", "")):
                flash("Your current password is wrong.", "danger")
            elif validate_password(new):
                flash(validate_password(new), "danger")
            elif new != request.form.get("confirm", ""):
                flash("The two passwords don't match.", "danger")
            else:
                u.set_password(new)
                db.session.commit()
                flash("Password changed.", "success")
        elif action == "delete":
            if u.is_admin:
                flash("Admin accounts can't be deleted from here.", "warning")
            elif not u.check_password(request.form.get("confirm_password", "")):
                flash("Your current password is wrong.", "danger")
            else:
                db.session.delete(u)
                db.session.commit()
                logout_user()
                flash("Your account and all your data are deleted.", "info")
                return redirect(url_for("main.home"))
        return redirect(url_for("student.profile"))
    stats = {
        "count": u.predictions.count(),
        "last": u.predictions.order_by(Prediction.created_at.desc()).first(),
    }
    return render_template("student/profile.html", degrees=degree_options(), stats=stats)


@bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    u = current_user
    if request.method == "POST" and request.form.get("action") == "user":
        if request.form.get("language") in ("en", "fr"):
            u.language = request.form["language"]
            session["lang"] = u.language
        u.theme = "dark" if request.form.get("theme") == "dark" else "light"
        u.save_history = bool(request.form.get("save_history"))
        u.share_anonymous = bool(request.form.get("share_anonymous"))
        db.session.commit()
        flash("Settings saved.", "success")
        return redirect(url_for("student.settings"))
    app_settings = {k: AppSetting.get(k) for k in AppSetting.DEFAULTS} if u.is_admin else None
    return render_template("settings.html", app_settings=app_settings)
