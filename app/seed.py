# -*- coding: utf-8 -*-
"""Seed data.

Inserts the starting rows on first setup: four membership plans, three members of
staff-level data (users), instructors with their skills, rooms, class types and an
initial timetable, so no manual data entry is required and every demonstration runs
from the same known rows.
"""
from datetime import date, datetime, timedelta

from werkzeug.security import generate_password_hash

from . import db
from .models import (Booking, ClassSession, ClassType, Instructor, InstructorSkill,
                     Membership, MembershipPlan, Room, ScheduleLock, User)


def soon(days, hour):
    day = date.today() + timedelta(days=days)
    return datetime(day.year, day.month, day.day, hour, 0)


def from_now(minutes):
    """A class start measured from the moment the database is seeded."""
    return (datetime.now() + timedelta(minutes=minutes)).replace(second=0, microsecond=0)


def seed():
    """Populate the database. Safe to call once per database."""
    if User.query.first() is not None:
        return 0

    db.session.add(ScheduleLock(id=1))

    plans = [
        MembershipPlan(name="Monthly unlimited", duration_days=30, credit_limit=None, off_peak=False),
        MembershipPlan(name="Ten-visit pack", duration_days=90, credit_limit=10, off_peak=False),
        MembershipPlan(name="Seven-day trial", duration_days=7, credit_limit=3, off_peak=False),
        MembershipPlan(name="Off-peak", duration_days=30, credit_limit=None, off_peak=True),
    ]
    db.session.add_all(plans)

    staff = User(name="Sam Staff", email="staff@example.com", role="staff",
                 password_hash=generate_password_hash("password"))
    alex = User(name="Alex Chen", email="alex@example.com", role="member",
                password_hash=generate_password_hash("password"))
    mei = User(name="Mei Lin", email="mei@example.com", role="member",
               password_hash=generate_password_hash("password"))
    maya_user = User(name="Maya Lin", email="maya@example.com", role="instructor",
                     password_hash=generate_password_hash("password"))
    quinn_user = User(name="Quinn He", email="quinn@example.com", role="instructor",
                      password_hash=generate_password_hash("password"))
    rob_user = User(name="Rob Diaz", email="rob@example.com", role="instructor",
                    password_hash=generate_password_hash("password"))
    db.session.add_all([staff, alex, mei, maya_user, quinn_user, rob_user])
    db.session.flush()

    db.session.add_all([
        Membership(user_id=alex.id, plan_id=plans[0].id, start=date.today(),
                   end=date.today() + timedelta(days=30), credits_remaining=None),
        Membership(user_id=mei.id, plan_id=plans[1].id, start=date.today(),
                   end=date.today() + timedelta(days=90), credits_remaining=6),
    ])

    maya = Instructor(name="Maya Lin", profile="Yoga and mobility", user_id=maya_user.id)
    quinn = Instructor(name="Quinn He", profile="Yoga and cycling", user_id=quinn_user.id)
    rob = Instructor(name="Rob Diaz", profile="Strength", user_id=rob_user.id)
    db.session.add_all([maya, quinn, rob])
    db.session.flush()

    yoga = ClassType(name="Yoga", required_equipment="mats", duration_min=60,
                     description="A mat class for mobility. You move at your own pace.")
    spin = ClassType(name="Cycling", required_equipment="bikes", duration_min=45,
                     description="A bike session. The studio provides the bikes.")
    pilates = ClassType(name="Pilates", required_equipment="mats", duration_min=60,
                        description="A mat class for control and posture.")
    strength = ClassType(name="Strength", required_equipment="weights", duration_min=60,
                         description="A weights class. The room provides the weights.")
    db.session.add_all([yoga, spin, pilates, strength])
    db.session.flush()

    db.session.add_all([
        InstructorSkill(instructor_id=maya.id, class_type_id=yoga.id),
        InstructorSkill(instructor_id=maya.id, class_type_id=pilates.id),
        InstructorSkill(instructor_id=quinn.id, class_type_id=yoga.id),
        InstructorSkill(instructor_id=quinn.id, class_type_id=spin.id),
        InstructorSkill(instructor_id=rob.id, class_type_id=strength.id),
    ])

    studio1 = Room(name="Studio 1", capacity=20, equipment="bikes, mats")
    studio2 = Room(name="Studio 2", capacity=14, equipment="mats")
    hall = Room(name="Hall", capacity=30, equipment="weights, mats")
    db.session.add_all([studio1, studio2, hall])
    db.session.flush()

    sessions = [
        ClassSession(class_type_id=yoga.id, instructor_id=maya.id, room_id=studio2.id,
                     start=soon(1, 18), end=soon(1, 19), capacity=14),
        ClassSession(class_type_id=spin.id, instructor_id=quinn.id, room_id=studio1.id,
                     start=soon(1, 19), end=soon(1, 20), capacity=20),
        ClassSession(class_type_id=pilates.id, instructor_id=maya.id, room_id=studio2.id,
                     start=soon(2, 9), end=soon(2, 10), capacity=10),
        ClassSession(class_type_id=strength.id, instructor_id=rob.id, room_id=hall.id,
                     start=soon(2, 18), end=soon(2, 19), capacity=8),
        ClassSession(class_type_id=yoga.id, instructor_id=quinn.id, room_id=studio2.id,
                     start=soon(3, 18), end=soon(3, 19), capacity=2),
        ClassSession(class_type_id=spin.id, instructor_id=quinn.id, room_id=studio1.id,
                     start=soon(3, 20), end=soon(3, 21), capacity=20),
    ]
    db.session.add_all(sessions)
    db.session.flush()

    mei_card = Membership.query.filter_by(user_id=mei.id).first()
    alex_card = Membership.query.filter_by(user_id=alex.id).first()

    def add_member(name, email, plan, days, credits):
        user = User(name=name, email=email, role="member",
                    password_hash=generate_password_hash("password"))
        db.session.add(user)
        db.session.flush()
        card = Membership(user_id=user.id, plan_id=plan.id, start=date.today(),
                          end=date.today() + timedelta(days=days),
                          credits_remaining=credits)
        db.session.add(card)
        db.session.flush()
        return user, card

    unlimited, ten_visit, _trial, off_peak = plans
    jordan, jordan_card = add_member("Jordan Hale", "jordan@example.com", unlimited, 30, None)
    rae, rae_card = add_member("Rae Cole", "rae@example.com", unlimited, 30, None)
    owen, owen_card = add_member("Owen Blake", "owen@example.com", unlimited, 30, None)
    noa, noa_card = add_member("Noa Berg", "noa@example.com", unlimited, 30, None)
    samira, samira_card = add_member("Samira Shah", "samira@example.com", unlimited, 30, None)
    eli, eli_card = add_member("Eli Walsh", "eli@example.com", unlimited, 30, None)
    add_member("Chris Adeyemi", "chris@example.com", off_peak, 30, None)
    add_member("Pat Nguyen", "pat@example.com", ten_visit, 90, 0)

    # One real seat left, so the last-place booking can be demonstrated.
    one_left = ClassSession(class_type_id=spin.id, instructor_id=quinn.id, room_id=studio1.id,
                            start=soon(2, 12), end=soon(2, 13), capacity=3)
    # Overlaps Alex's Monday 18:00 Yoga, so his button says Time clash.
    clash = ClassSession(class_type_id=strength.id, instructor_id=rob.id, room_id=hall.id,
                         start=soon(1, 18).replace(minute=30),
                         end=soon(1, 19).replace(minute=30), capacity=8)
    # Alex's monthly card ends in 30 days, so this button says Plan expired.
    too_late = ClassSession(class_type_id=spin.id, instructor_id=quinn.id, room_id=studio1.id,
                            start=soon(31, 10), end=soon(31, 11), capacity=20)
    # Both starts are inside two hours only when the database was just seeded.
    blocked = ClassSession(class_type_id=yoga.id, instructor_id=maya.id, room_id=studio2.id,
                           start=from_now(55), end=from_now(85), capacity=10)
    moved = ClassSession(class_type_id=pilates.id, instructor_id=maya.id, room_id=studio2.id,
                         start=from_now(95), end=from_now(125), capacity=10)
    past = ClassSession(class_type_id=yoga.id, instructor_id=maya.id, room_id=studio2.id,
                        start=soon(-1, 18), end=soon(-1, 19), capacity=14)
    db.session.add_all([one_left, clash, too_late, blocked, moved, past])
    db.session.flush()

    db.session.add(Booking(user_id=alex.id, class_session_id=sessions[0].id,
                           membership_id=alex_card.id, status="Booked"))
    db.session.add(Booking(user_id=mei.id, class_session_id=sessions[5].id,
                           membership_id=mei_card.id, status="Cancelled", active=False))
    db.session.add(Booking(user_id=mei.id, class_session_id=one_left.id,
                           membership_id=mei_card.id, status="Booked"))
    db.session.add(Booking(user_id=jordan.id, class_session_id=one_left.id,
                           membership_id=jordan_card.id, status="Booked"))
    full = sessions[4]
    db.session.add(Booking(user_id=rae.id, class_session_id=full.id,
                           membership_id=rae_card.id, status="Booked"))
    db.session.add(Booking(user_id=owen.id, class_session_id=full.id,
                           membership_id=owen_card.id, status="Booked"))
    queued_at = datetime.utcnow() - timedelta(minutes=30)
    for index, (person, card) in enumerate(((noa, noa_card), (samira, samira_card), (eli, eli_card))):
        db.session.add(Booking(user_id=person.id, class_session_id=full.id,
                               membership_id=card.id, status="Waiting",
                               booked_at=queued_at + timedelta(minutes=index)))
    db.session.add(Booking(user_id=alex.id, class_session_id=blocked.id,
                           membership_id=alex_card.id, status="Booked"))
    db.session.add(Booking(user_id=alex.id, class_session_id=moved.id,
                           membership_id=alex_card.id, status="Booked",
                           late_change_cancel=True))
    db.session.add(Booking(user_id=alex.id, class_session_id=past.id,
                           membership_id=alex_card.id, status="Attended"))

    db.session.commit()
    return 15
