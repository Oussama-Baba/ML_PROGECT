from datetime import datetime, timedelta

from flask import Blueprint, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import func

from ml.pipeline import read_metrics

from ..models import Prediction, User, db
from ..services.analytics import get_stats

bp = Blueprint("analytics", __name__)


def app_activity():
    since = datetime.now() - timedelta(days=13)
    per_day = dict(db.session.query(func.date(Prediction.created_at), func.count())
                   .filter(Prediction.created_at >= since.replace(hour=0, minute=0))
                   .group_by(func.date(Prediction.created_at)).all())
    days = [(since + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(14)]
    levels = dict(db.session.query(Prediction.level, func.count()).group_by(Prediction.level).all())
    avg = db.session.query(func.avg(Prediction.probability)).scalar()
    return {
        "students": User.query.filter_by(role="student").count(),
        "predictions": Prediction.query.count(),
        "high": levels.get("high", 0),
        "unreviewed": Prediction.query.filter_by(level="high", reviewed=False).count(),
        "avg_prob": round((avg or 0) * 100, 1),
        "levels": {"labels": ["Low", "Moderate", "High"],
                   "values": [levels.get("low", 0), levels.get("moderate", 0), levels.get("high", 0)]},
        "per_day": {"labels": [d[5:] for d in days], "values": [per_day.get(d, 0) for d in days]},
        "recent": Prediction.query.order_by(Prediction.created_at.desc()).limit(6).all(),
    }


@bp.route("/dashboard")
@login_required
def dashboard():
    stats = get_stats()
    meta = read_metrics()
    activity = app_activity() if current_user.is_admin else None
    mine = None
    if not current_user.is_admin:
        last = current_user.predictions.order_by(Prediction.created_at.desc()).first()
        mine = {"count": current_user.predictions.count(), "last": last}
    return render_template("analytics/dashboard.html", stats=stats, meta=meta, activity=activity, mine=mine)


@bp.route("/visualization")
@login_required
def visualization():
    return render_template("analytics/visualization.html", stats=get_stats())


@bp.route("/model-performance")
@login_required
def performance():
    meta = read_metrics()
    sel = None
    if meta:
        sel = request.args.get("m") if request.args.get("m") in meta["models"] else meta["active"]
    return render_template("analytics/performance.html", meta=meta, sel=sel)
