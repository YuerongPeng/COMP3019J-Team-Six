# -*- coding: utf-8 -*-
"""Focused checks for real browser CSRF behaviour.

Run from the project root:  python tests/csrf_test.py
"""
import os
import re
import sys

HERE = os.path.abspath(os.path.dirname(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from app import create_app, db  # noqa: E402
from app.models import User  # noqa: E402
from app.seed import seed  # noqa: E402

DB = os.path.join(HERE, "csrf.db")
if os.path.exists(DB):
    os.remove(DB)


class TestConfig:
    SECRET_KEY = "csrf-test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + DB
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TESTING = True
    WTF_CSRF_ENABLED = True


app = create_app(TestConfig)
with app.app_context():
    db.create_all()
    seed()


def token_from(response):
    match = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        response.get_data(as_text=True),
    )
    assert match is not None, "page did not render a CSRF hidden field"
    return match.group(1)


def check(name, ok, detail=""):
    print(("PASS" if ok else "FAIL") + "  " + name + (" — " + detail if detail else ""))
    if not ok:
        raise SystemExit(1)


client = app.test_client()

login_page = client.get("/login")
check("login renders a hidden CSRF field", login_page.status_code == 200)
login_token = token_from(login_page)

rejected = client.post(
    "/login",
    data={"role": "member", "email": "alex@example.com", "password": "password"},
)
check(
    "login without a token is rejected",
    rejected.status_code == 400 and "form has expired" in rejected.get_data(as_text=True).lower(),
    str(rejected.status_code),
)

accepted = client.post(
    "/login",
    data={
        "csrf_token": login_token,
        "role": "member",
        "email": "alex@example.com",
        "password": "password",
    },
)
check("login with the page token succeeds", accepted.status_code == 303, str(accepted.status_code))

timetable = client.get("/timetable")
logout_token = token_from(timetable)
logout = client.post("/logout", data={"csrf_token": logout_token})
check("logout with the page token succeeds", logout.status_code == 303, str(logout.status_code))

new_client = app.test_client()
register_token = token_from(new_client.get("/register"))
registered = new_client.post(
    "/register",
    data={
        "csrf_token": register_token,
        "name": "CSRF Test Member",
        "email": "csrf.member@example.com",
        "password": "password123",
        "confirm": "password123",
    },
)
with app.app_context():
    created = User.query.filter_by(email="csrf.member@example.com").first() is not None
check("registration with the page token succeeds", registered.status_code == 303 and created)
with app.app_context():
    db.session.remove()
    db.engine.dispose()
    
if os.path.exists(DB):
    os.remove(DB)

print("\nAll CSRF checks passed.")
