from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user

from ml.pipeline import read_metrics

from ..i18n import LANGUAGES, translate
from ..models import AppSetting, ContactMessage, db
from ..security import is_safe_next
from ..services.analytics import get_stats

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    stats = get_stats()["overview"]
    meta = read_metrics()
    accuracy = meta["models"][meta["active"]]["metrics"]["accuracy"] if meta else None
    return render_template("home.html", stats=stats, accuracy=accuracy)


@bp.route("/about")
def about():
    meta = read_metrics()
    return render_template("about.html", meta=meta)


FAQ = [
    ("Is this a medical diagnosis?",
     "No. MindScope is a screening and awareness tool based on a machine-learning model. Only a health "
     "professional can make a diagnosis."),
    ("How does the prediction work?",
     "Your answers are sent to a model trained on about 28,000 student records. It estimates the probability "
     "that your profile matches students who reported depression, and shows which answers influenced it most."),
    ("Who can see my results?",
     "If you are logged in and history is turned on, your results are saved to your account. The support team "
     "(administrators) can see high-risk results so they can offer help. You can turn history off or delete it "
     "at any time in Settings."),
    ("Can I use it without an account?",
     "Yes. As a guest you get a full result, but nothing is saved."),
    ("How accurate is the model?",
     "The Model performance page shows accuracy, precision, recall, F1-score and the confusion matrix on data "
     "the model never saw during training."),
    ("What should I do if my result is high?",
     "Don't panic: it's an estimate, not a verdict. Talk to someone you trust and contact your university "
     "counseling service. If you are in danger, call your local emergency number."),
]


@bp.route("/help", methods=["GET", "POST"])
def help_page():
    lang = current_user.language if current_user.is_authenticated else session.get("lang", "en")
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()
        if not (name and "@" in email and subject and len(message) >= 10):
            flash(translate("Fill in every field. The message needs at least 10 characters.", lang), "danger")
        else:
            db.session.add(ContactMessage(name=name[:120], email=email[:160], subject=subject[:160],
                                          message=message[:5000],
                                          user_id=current_user.id if current_user.is_authenticated else None))
            db.session.commit()
            flash(translate("Message sent. The support team will reply by email.", lang), "success")
            return redirect(url_for("main.help_page"))
    return render_template("help.html", faq=FAQ, support_email=AppSetting.get("support_email"),
                           helpline=AppSetting.get("helpline"))


@bp.route("/lang/<code>")
def set_lang(code):
    if code in LANGUAGES:
        session["lang"] = code
        if current_user.is_authenticated:
            current_user.language = code
            db.session.commit()
    nxt = request.args.get("next")
    return redirect(nxt if is_safe_next(nxt) else url_for("main.home"))


@bp.route("/theme", methods=["POST"])
def set_theme():
    theme = (request.get_json(silent=True) or {}).get("theme")
    if theme in ("light", "dark"):
        session["theme"] = theme
        if current_user.is_authenticated:
            current_user.theme = theme
            db.session.commit()
    return jsonify(ok=True)
