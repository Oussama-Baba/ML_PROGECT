import json
from datetime import datetime

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default="student", nullable=False)  # student | admin
    active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    last_login = db.Column(db.DateTime)

    # profile
    gender = db.Column(db.String(10))
    age = db.Column(db.Integer)
    university = db.Column(db.String(160))
    degree = db.Column(db.String(40))
    phone = db.Column(db.String(30))

    # settings
    language = db.Column(db.String(5), default="en")
    theme = db.Column(db.String(10), default="light")
    save_history = db.Column(db.Boolean, default=True)
    share_anonymous = db.Column(db.Boolean, default=False)

    predictions = db.relationship("Prediction", backref="user", lazy="dynamic", cascade="all, delete-orphan")

    @property
    def is_active(self):
        return self.active

    @property
    def is_admin(self):
        return self.role == "admin"

    @property
    def initials(self):
        parts = self.name.split()
        return "".join(p[0] for p in parts[:2]).upper() or "?"

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)


class Prediction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), index=True)
    created_at = db.Column(db.DateTime, default=datetime.now, index=True)
    inputs_json = db.Column(db.Text, nullable=False)
    probability = db.Column(db.Float, nullable=False)
    label = db.Column(db.Integer, nullable=False)
    level = db.Column(db.String(10), nullable=False)
    model_key = db.Column(db.String(20))
    model_name = db.Column(db.String(60))
    contributions_json = db.Column(db.Text)
    reviewed = db.Column(db.Boolean, default=False)  # admin follow-up on high-risk cases
    note = db.Column(db.String(300))

    @property
    def inputs(self):
        return json.loads(self.inputs_json)

    @property
    def contributions(self):
        return json.loads(self.contributions_json or "[]")

    @property
    def needs_attention(self):
        return self.level == "high" or self.inputs.get("suicidal_thoughts") == "Yes"


class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    subject = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    is_read = db.Column(db.Boolean, default=False)


class AppSetting(db.Model):
    key = db.Column(db.String(60), primary_key=True)
    value = db.Column(db.Text)

    DEFAULTS = {
        "high_risk_threshold": "0.65",
        "allow_registration": "1",
        "helpline": "If you are in danger or thinking about suicide, call your local emergency number now, "
                    "or contact your university counseling service.",
        "support_email": "support@mindscope.local",
    }

    @classmethod
    def get(cls, key):
        row = db.session.get(cls, key)
        return row.value if row else cls.DEFAULTS.get(key)

    @classmethod
    def put(cls, key, value):
        row = db.session.get(cls, key)
        if row:
            row.value = str(value)
        else:
            db.session.add(cls(key=key, value=str(value)))
