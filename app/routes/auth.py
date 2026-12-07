from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..i18n import translate
from ..models import AppSetting, User, db
from ..security import is_safe_next

bp = Blueprint("auth", __name__)


def _t(text):
    return translate(text, session.get("lang", "en"))


def validate_password(pw):
    if len(pw) < 8 or not any(c.isdigit() for c in pw) or not any(c.isalpha() for c in pw):
        return "Password needs at least 8 characters, with letters and numbers."
    return None


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(request.form.get("password", "")):
            flash(_t("Wrong email or password."), "danger")
        elif not user.active:
            flash(_t("Your account is disabled. Contact the support team."), "danger")
        else:
            login_user(user, remember=bool(request.form.get("remember")))
            user.last_login = datetime.now()
            db.session.commit()
            session["lang"] = user.language
            nxt = request.args.get("next")
            if is_safe_next(nxt):
                return redirect(nxt)
            return redirect(url_for("analytics.dashboard") if user.is_admin else url_for("student.questionnaire"))
    return render_template("auth/login.html", mode="login")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    if AppSetting.get("allow_registration") != "1":
        flash(_t("Registration is closed for now."), "warning")
        return redirect(url_for("auth.login"))
    form = request.form
    if request.method == "POST":
        name = form.get("name", "").strip()
        email = form.get("email", "").strip().lower()
        pw = form.get("password", "")
        error = None
        if len(name) < 2:
            error = "Enter your full name."
        elif "@" not in email or "." not in email.split("@")[-1]:
            error = "Enter a valid email address."
        elif User.query.filter_by(email=email).first():
            error = "An account with this email already exists."
        elif validate_password(pw):
            error = validate_password(pw)
        elif pw != form.get("confirm", ""):
            error = "The two passwords don't match."
        elif not form.get("consent"):
            error = "Accept the privacy notice to continue."
        if error:
            flash(_t(error), "danger")
        else:
            user = User(name=name[:120], email=email[:160], role="student", language=session.get("lang", "en"),
                        university=form.get("university", "").strip()[:160] or None)
            user.set_password(pw)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash(_t("Welcome! Your account is ready."), "success")
            return redirect(url_for("student.questionnaire"))
    return render_template("auth/login.html", mode="register", form=form)


@bp.route("/logout")
@login_required
def logout():
    lang = current_user.language
    logout_user()
    session["lang"] = lang
    flash(_t("You're logged out."), "info")
    return redirect(url_for("main.home"))
