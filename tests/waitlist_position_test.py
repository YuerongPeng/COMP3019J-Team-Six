# -*- coding: utf-8 -*-
"""Check that members see their real position in a class waitlist.

Run from the project root: python tests/waitlist_position_test.py
"""
import os
import sys
from datetime import datetime, timedelta

HERE = os.path.abspath(os.path.dirname(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from app import create_app, db  # noqa: E402
from app.models import Booking, ClassSession, Membership, User  # noqa: E402
from app.seed import seed  # noqa: E402

DB = os.path.join(HERE, "waitlist_position.db")
if os.path.exists(DB):
    os.remove(DB)


class TestConfig:
    SECRET_KEY = "test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + DB
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TESTING = True
    WTF_CSRF_ENABLED = False  # Route tests post directly; CSRF has its own test.


app = create_app(TestConfig)
checks = []


def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))


with app.app_context():
    db.create_all()
    seed()
    alex = User.query.filter_by(email="alex@example.com").first()
    mei = User.query.filter_by(email="mei@example.com").first()
    sample = ClassSession.query.first()
    card_alex = Membership.query.filter_by(user_id=alex.id, status="active").first()
    card_mei = Membership.query.filter_by(user_id=mei.id, status="active").first()
    start = datetime.now() + timedelta(days=14)
    start = start.replace(minute=0, second=0, microsecond=0)
    session = ClassSession(
        class_type_id=sample.class_type_id,
        instructor_id=sample.instructor_id,
        room_id=sample.room_id,
        start=start,
        end=start + timedelta(hours=1),
        capacity=1,
    )
    db.session.add(session)
    db.session.flush()
    now = datetime.utcnow()
    first = Booking(user_id=alex.id, class_session_id=session.id,
                    membership_id=card_alex.id, status="Waiting",
                    booked_at=now - timedelta(minutes=2))
    second = Booking(user_id=mei.id, class_session_id=session.id,
                     membership_id=card_mei.id, status="Waiting",
                     booked_at=now - timedelta(minutes=1))
    db.session.add_all([first, second])
    db.session.commit()
    session_id = session.id

client = app.test_client()
response = client.post("/login", data={
    "email": "alex@example.com", "password": "password", "role": "member",
})
check("member login succeeds", response.status_code == 303, str(response.status_code))
response = client.get("/my-bookings")
body = response.get_data(as_text=True)
check("first member sees position one of two", "Waiting 1 of 2" in body, "")
check("waitlist explanation is visible", "Offers go in order" in body, "")
check("booking form has duplicate-submit protection", "data-once" in body, "")

second_client = app.test_client()
second_client.post("/login", data={
    "email": "mei@example.com", "password": "password", "role": "member",
})
response = second_client.get("/my-bookings")
check("second member sees position two of two",
      "Waiting 2 of 2" in response.get_data(as_text=True), "")

failed = [result for result in checks if not result[1]]
for name, ok, detail in checks:
    print(("PASS  " if ok else "FAIL  ") + name +
          (("   (" + detail + ")") if detail and not ok else ""))
print("\n%d/%d passed" % (len(checks) - len(failed), len(checks)))

with app.app_context():
    db.session.remove()
    db.engine.dispose()
try:
    if os.path.exists(DB):
        os.remove(DB)
except OSError:
    pass
sys.exit(1 if failed else 0)
