# -*- coding: utf-8 -*-
"""Northbank Fitness Centre - application factory.

Three blueprints match the three modules in the design report:
  access      - role checks and every rendered page      (Yang)
  booking     - the only writer of Booked rows/credits    (Ma)
  scheduling  - class create/edit and roster              (Peng)
"""
import os

import click

from flask import Flask, render_template
from flask_login import LoginManager
from flask_wtf.csrf import CSRFError, CSRFProtect
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()


def _ensure_booking_columns(app):
    """Add columns to a database created before waitlist offers."""
    statements = {
        "late_change_cancel": "ALTER TABLE booking ADD COLUMN late_change_cancel BOOLEAN NOT NULL DEFAULT 0",
        "offered_at": "ALTER TABLE booking ADD COLUMN offered_at DATETIME",
        "skip_seen": "ALTER TABLE booking ADD COLUMN skip_seen BOOLEAN NOT NULL DEFAULT 0",
    }
    with app.app_context():
        try:
            insp = inspect(db.engine)
        except Exception:
            return
        if not insp.has_table("booking"):
            return
        names = {col["name"] for col in insp.get_columns("booking")}
        changed = False
        for name, sql in statements.items():
            if name not in names:
                db.session.execute(text(sql))
                changed = True
        if changed:
            db.session.commit()


def _ensure_notification_table(app):
    """Create the notification table on databases created before the feature."""
    with app.app_context():
        try:
            insp = inspect(db.engine)
        except Exception:
            return
        if not insp.has_table("notification"):
            db.create_all()
            db.session.commit()


def _ensure_instructor_account(app):
    """Migrate instructor links and create new workflow tables if needed."""
    with app.app_context():
        try:
            insp = inspect(db.engine)
        except Exception:
            return
        if not insp.has_table("instructor"):
            return
        names = {col["name"] for col in insp.get_columns("instructor")}
        if "user_id" not in names:
            db.session.execute(text("ALTER TABLE instructor ADD COLUMN user_id INTEGER"))
            db.session.commit()
        from werkzeug.security import generate_password_hash
        from .models import Instructor, ScheduleLock, User
        db.create_all()
        if db.session.get(ScheduleLock, 1) is None:
            db.session.add(ScheduleLock(id=1))
            db.session.commit()
        insp = inspect(db.engine)
        unique_user_link = any(
            set(item.get("column_names") or []) == {"user_id"}
            for item in insp.get_unique_constraints("instructor")
        ) or any(
            item.get("unique") and set(item.get("column_names") or []) == {"user_id"}
            for item in insp.get_indexes("instructor")
        )
        if not unique_user_link:
            duplicate = db.session.execute(text(
                "SELECT user_id FROM instructor WHERE user_id IS NOT NULL "
                "GROUP BY user_id HAVING COUNT(*) > 1 LIMIT 1"
            )).first()
            if duplicate is None:
                db.session.execute(text(
                    "CREATE UNIQUE INDEX uq_instructor_user_id ON instructor (user_id)"
                ))
                db.session.commit()
        maya = Instructor.query.filter_by(name="Maya Lin").first()
        if maya is None or maya.user_id is not None:
            return
        user = User.query.filter_by(email="maya@example.com").first()
        if user is None:
            user = User(name="Maya Lin", email="maya@example.com", role="instructor",
                        password_hash=generate_password_hash("password"))
            db.session.add(user)
            db.session.flush()
        maya.user_id = user.id
        db.session.commit()


def _ensure_maya_pilates_skill(app):
    """The seeded Pilates class is taught by Maya, so she needs that skill.

    Older databases inserted the class without the skill. Saving it was then
    refused. New databases get the skill from seed(); this repairs the old ones.
    """
    with app.app_context():
        try:
            insp = inspect(db.engine)
        except Exception:
            return
        if not insp.has_table("instructor_skill") or not insp.has_table("class_type"):
            return
        from .models import ClassType, Instructor, InstructorSkill
        maya = Instructor.query.filter_by(name="Maya Lin").first()
        pilates = ClassType.query.filter_by(name="Pilates").first()
        if maya is None or pilates is None:
            return
        exists = InstructorSkill.query.filter_by(
            instructor_id=maya.id, class_type_id=pilates.id).first()
        if exists is not None:
            return
        db.session.add(InstructorSkill(instructor_id=maya.id, class_type_id=pilates.id))
        db.session.commit()


def _ensure_class_type_description(app):
    """Add the class introduction and fill the four seeded types on older databases."""
    blurbs = {
        "Yoga": "A mat class for mobility. You move at your own pace.",
        "Cycling": "A bike session. The studio provides the bikes.",
        "Pilates": "A mat class for control and posture.",
        "Strength": "A weights class. The room provides the weights.",
    }
    with app.app_context():
        try:
            insp = inspect(db.engine)
        except Exception:
            return
        if not insp.has_table("class_type"):
            return
        names = {col["name"] for col in insp.get_columns("class_type")}
        if "description" not in names:
            db.session.execute(text("ALTER TABLE class_type ADD COLUMN description TEXT"))
            db.session.commit()
        from .models import ClassType
        changed = False
        for name, blurb in blurbs.items():
            row = ClassType.query.filter_by(name=name).first()
            if row is not None and not row.description:
                row.description = blurb
                changed = True
        if changed:
            db.session.commit()


def create_app(config_object="config.Config"):
    app = Flask(__name__, instance_relative_config=True,
                template_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates"),
                static_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), "static"))
    app.config.from_object(config_object)

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)
    _ensure_booking_columns(app)
    _ensure_instructor_account(app)
    _ensure_class_type_description(app)
    _ensure_notification_table(app)
    _ensure_maya_pilates_skill(app)
    login_manager.init_app(app)
    login_manager.login_view = "access.login"
    login_manager.login_message = "Please sign in to continue."

    from . import access, booking, membership, scheduling
    app.register_blueprint(access.bp)
    app.register_blueprint(booking.bp)
    app.register_blueprint(membership.bp)
    app.register_blueprint(scheduling.bp)

    @app.context_processor
    def inject_notification_count():
        from flask_login import current_user
        from .models import Notification
        unread = 0
        if (current_user.is_authenticated
                and getattr(current_user, "role", None) in ("member", "staff", "instructor")):
            unread = (Notification.query
                      .filter_by(user_id=current_user.id, read=False)
                      .count())
        return {"unread_notifications": unread}

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("403.html"), 403

    @app.errorhandler(404)
    def missing(_):
        return render_template("404.html"), 404

    @app.errorhandler(CSRFError)
    def csrf_failure(error):
        """Explain rejected form submissions without exposing token details."""
        return render_template("400_csrf.html", reason=error.description), 400

    @app.cli.command("seed")
    def seed_command():
        """Load the starting rows: plans, users, instructors, rooms, classes."""
        from .seed import seed
        with app.app_context():
            db.create_all()
            seed()
        print("seeded")

    @app.cli.command("demo-data")
    @click.option(
        "--date",
        "first_day",
        type=click.DateTime(formats=["%Y-%m-%d"]),
        required=False,
        default=None,
        help="Optional start day; when omitted the month of demo classes starts today.",
    )
    def demo_data_command(first_day):
        """Reset the repeatable demonstration rows across a full month."""
        from .demo_data import load_demo_data
        with app.app_context():
            db.create_all()
            result = load_demo_data(first_day.date() if first_day else None)
        print("Demo data ready from %s." % result["first_day"])
        print("Password for every listed account: password")
        print("Member: %s" % result["main_member"])
        print("Offer member: %s" % result["offer_member"])
        print("Staff: %s" % result["staff"])
        print("Instructors: %s, %s" % (result["maya"], result["quinn"]))
        print("Attendance URL: /classes/%s/attendance" % result["attendance_class_id"])

    return app
