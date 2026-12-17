# -*- coding: utf-8 -*-
"""Focused check: the change-request todo view and the edit-form affected
member reminder.

Run from the project root:  python tests/change_request_view_test.py
"""
import os
import sys

HERE = os.path.abspath(os.path.dirname(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from datetime import date, datetime, timedelta  # noqa: E402

from app import create_app, db  # noqa: E402
from app.models import (ClassChangeProposal, ClassSession,  # noqa: E402
                        Instructor, Room)  # noqa: E402
from app.seed import seed  # noqa: E402

DB = os.path.join(HERE, "change_request_view.db")
if os.path.exists(DB):
    os.remove(DB)


class TestConfig:
    SECRET_KEY = "test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + DB
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TESTING = True
    WTF_CSRF_ENABLED = False  # Route test posts directly; CSRF has its own test.


app = create_app(TestConfig)
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))


client = app.test_client()

with app.app_context():
    db.create_all()
    seed()
    # The Monday 18:00 Yoga with Alex booked on it.
    monday = date.today() + timedelta(days=1)
    yoga = ClassSession.query.filter_by(
        start=datetime(monday.year, monday.month, monday.day, 18, 0)).one()
    yoga_id = yoga.id
    quinn = Instructor.query.filter_by(name="Quinn He").first()
    quinn_id = quinn.id
    original_room_id = yoga.room_id
    other_room = Room.query.filter(Room.id != original_room_id).first()
    other_room_id = other_room.id

# staff submits a change to yoga that needs approval (moves the room)
client.post("/login", data={"email": "staff@example.com", "password": "password", "role": "staff"})
with app.app_context():
    row = db.session.get(ClassSession, yoga_id)
    payload = {
        "class_type_id": str(row.class_type_id),
        "instructor_id": str(row.instructor_id),
        "room_id": str(other_room_id),
        "start": row.start.strftime("%Y-%m-%dT%H:%M"),
        "end": row.end.strftime("%Y-%m-%dT%H:%M"),
        "capacity": str(row.capacity),
        "base_class_type_id": str(row.class_type_id),
        "base_instructor_id": str(row.instructor_id),
        "base_room_id": str(row.room_id),
        "base_start": row.start.strftime("%Y-%m-%dT%H:%M"),
        "base_end": row.end.strftime("%Y-%m-%dT%H:%M"),
        "base_capacity": str(row.capacity),
    }
r = client.post("/admin/classes/%d/edit" % yoga_id, data=payload)
check("staff edit creates a pending proposal", r.status_code == 303, str(r.status_code))

with app.app_context():
    proposal = ClassChangeProposal.query.filter_by(
        class_session_id=yoga_id, status="Pending").first()
    proposal_id = proposal.id if proposal else None
    check("proposal exists and is pending", proposal is not None, "no proposal")

r = client.get("/admin/change-requests")
body = r.get_data(as_text=True)
check("change-requests page is a card todo view", "todo-card" in body, "missing cards")
check("todo view names the original arrangement",
      "Original arrangement" in body, "original label missing")
check("todo view names the proposed arrangement",
      "Proposed arrangement" in body, "proposed label missing")
check("todo view names the target coach",
      "Awaiting" in body and "confirmation" in body, "coach line missing")
check("todo view marks the original still in effect",
      "still in effect" in body, "in-effect label missing")
check("todo view shows affected member Alex Chen", "Alex Chen" in body, "member missing")
check("changed room is highlighted, unchanged fields are not",
      'class="changed">Room:' in body and 'class="changed">Coach:' not in body
      and 'class="changed">Class:' not in body and 'class="changed">Time:' not in body,
      "highlight missing or wrong")
with app.app_context():
    proposal = db.session.get(ClassChangeProposal, proposal_id)
    check("changed_fields reports room only",
          proposal.changed_fields == {"room"}, repr(sorted(proposal.changed_fields)))

# edit form shows the affected-member reminder too
client.post("/logout")
client.post("/login", data={"email": "staff@example.com", "password": "password", "role": "staff"})
r = client.get("/admin/classes/%d/edit" % yoga_id)
body = r.get_data(as_text=True)
check("edit form shows the affected-member reminder",
      "Members who would be affected" in body and "Alex Chen" in body,
      "reminder missing")

# instructor sees original vs proposed side by side before confirming
client.post("/logout")
client.post("/login", data={"email": "maya@example.com", "password": "password", "role": "instructor"})
r = client.get("/instructor/classes")
body = r.get_data(as_text=True)
check("instructor sees current arrangement labelled still in effect",
      "Current arrangement" in body and "still in effect" in body, "current label missing")
check("instructor sees proposed arrangement labelled only after confirm",
      "Proposed arrangement" in body and "only after you confirm" in body, "proposed label missing")

with app.app_context():
    db.session.remove()
    db.engine.dispose()

failed = [x for x in results if not x[1]]
for name, ok, detail in results:
    print(("PASS  " if ok else "FAIL  ") + name + (("   (" + detail + ")") if detail and not ok else ""))
print("\n%d/%d passed" % (len(results) - len(failed), len(results)))
try:
    if os.path.exists(DB):
        os.remove(DB)
except OSError:
    pass
sys.exit(1 if failed else 0)
