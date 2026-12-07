import secrets

from flask import Flask, abort, render_template, request, session
from flask_login import LoginManager, current_user

from config import Config

from .i18n import LANGUAGES, translate
from .models import AppSetting, ContactMessage, Prediction, User, db

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Log in to access this page."
login_manager.login_message_category = "warning"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# Data values shown on chart axes, translated in the browser
CHART_LABELS = ["Unhealthy", "Moderate", "Healthy", "Male", "Female", "Yes", "No", "High school", "Bachelor",
                "Master", "Doctorate", "Other", "Academic pressure", "CGPA", "Study satisfaction", "Sleep duration",
                "Dietary habits", "Study hours per day", "Financial stress", "Gender", "Suicidal thoughts",
                "Family history of mental illness", "Degree level", "Age", "Depression"]


def current_lang():
    if current_user.is_authenticated and current_user.language:
        return current_user.language
    return session.get("lang", "en")


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    db.init_app(app)
    login_manager.init_app(app)

    from .routes.admin import bp as admin_bp
    from .routes.analytics import bp as analytics_bp
    from .routes.auth import bp as auth_bp
    from .routes.main import bp as main_bp
    from .routes.student import bp as student_bp
    for bp in (main_bp, auth_bp, student_bp, analytics_bp, admin_bp):
        app.register_blueprint(bp)

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
            if not sent or sent != session.get("_csrf"):
                abort(400, description="Invalid or missing security token. Reload the page and try again.")

    @app.context_processor
    def inject_globals():
        lang = current_lang()
        ctx = {
            "t": lambda text, **kw: translate(text, lang, **kw),
            "lang": lang,
            "languages": LANGUAGES,
            "csrf_token": csrf_token,
            "theme": (current_user.theme if current_user.is_authenticated else session.get("theme", "light")),
            "chart_labels": {k: translate(k, lang) for k in CHART_LABELS},
        }
        if current_user.is_authenticated and current_user.is_admin:
            ctx["alert_count"] = Prediction.query.filter_by(level="high", reviewed=False).count()
            ctx["unread_messages"] = ContactMessage.query.filter_by(is_read=False).count()
        return ctx

    @app.template_filter("pct")
    def pct(value, digits=0):
        return f"{float(value) * 100:.{digits}f}%"

    @app.template_filter("dt")
    def dt(value):
        return value.strftime("%Y-%m-%d %H:%M") if value else "—"

    for code in (400, 403, 404, 500):
        app.register_error_handler(code, lambda e, c=code: (render_template("errors/error.html", code=c, error=e), c))

    with app.app_context():
        db.create_all()
        if not User.query.filter_by(role="admin").first():
            admin = User(name="Administrator", email=app.config["ADMIN_EMAIL"], role="admin")
            admin.set_password(app.config["ADMIN_PASSWORD"])
            db.session.add(admin)
            db.session.commit()
        for k, v in AppSetting.DEFAULTS.items():
            if db.session.get(AppSetting, k) is None:
                db.session.add(AppSetting(key=k, value=v))
        db.session.commit()

    return app
