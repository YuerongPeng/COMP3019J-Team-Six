# -*- coding: utf-8 -*-
"""Repeatable data for the Milestone 3 live demonstration.

Only rows created for the demonstration are reset. Normal users and classes are
left untouched. Demo class rows use ``status='demo'`` and demo accounts use the
``demo.`` email prefix so the command can safely be run again before presenting.
"""
from datetime import date, datetime, time, timedelta

from werkzeug.security import generate_password_hash

from . import db
from .models import (Booking, ClassChangeProposal, ClassSession, ClassType,
                     Instructor, InstructorAbsenceRequest, Membership,
                     MembershipPlan, Notification, PlanChange, Room,
                     ScheduleLock, User)


PASSWORD = "password"


def _at(day, hour, minute=0):
    return datetime.combine(day, time(hour, minute))


def _required(model, **filters):
    row = model.query.filter_by(**filters).first()
    if row is None:
        label = ", ".join("%s=%r" % item for item in filters.items())
        raise RuntimeError("Required seed row is missing: %s(%s)" % (model.__name__, label))
    return row


def _user(email, name):
    email = email.lower()
    row = User.query.filter_by(email=email).first()
    if row is None:
        row = User(name=name, email=email, role="member",
                   password_hash=generate_password_hash(PASSWORD))
        db.session.add(row)
        db.session.flush()
    else:
        row.name = name
        row.role = "member"
        row.status = "active"
        row.password_hash = generate_password_hash(PASSWORD)
    return row


def _card(user, plan, start, end, credits=None, status="active"):
    row = Membership(user_id=user.id, plan_id=plan.id, start=start, end=end,
                     credits_remaining=credits, status=status)
    db.session.add(row)
    db.session.flush()
    db.session.add(PlanChange(
        membership_id=row.id,
        kind="open",
        plan_id=plan.id,
        new_end=end,
        new_credits=credits,
    ))
    return row


def _session(class_type, instructor, room, start, end, capacity):
    row = ClassSession(
        class_type_id=class_type.id,
        instructor_id=instructor.id,
        room_id=room.id,
        start=start,
        end=end,
        capacity=capacity,
        status="demo",
    )
    db.session.add(row)
    db.session.flush()
    return row


def _booking(user, card, session, status="Booked", booked_at=None, offered_at=None):
    row = Booking(
        user_id=user.id,
        class_session_id=session.id,
        membership_id=card.id,
        status=status,
        active=status not in ("Cancelled", "Passed"),
        booked_at=booked_at or datetime.utcnow(),
        offered_at=offered_at,
    )
    db.session.add(row)
    return row


def _clear_previous_demo():
    demo_users = User.query.filter(User.email.like("demo.%@example.com")).all()
    demo_user_ids = [u.id for u in demo_users]
    demo_memberships = (Membership.query
                        .filter(Membership.user_id.in_(demo_user_ids)).all()
                        if demo_user_ids else [])
    demo_membership_ids = [m.id for m in demo_memberships]
    demo_sessions = ClassSession.query.filter_by(status="demo").all()
    demo_session_ids = [s.id for s in demo_sessions]

    if demo_session_ids:
        Notification.query.filter(
            Notification.class_session_id.in_(demo_session_ids)).delete(
                synchronize_session=False)
        ClassChangeProposal.query.filter(
            ClassChangeProposal.class_session_id.in_(demo_session_ids)).delete(
                synchronize_session=False)
        InstructorAbsenceRequest.query.filter(
            InstructorAbsenceRequest.class_session_id.in_(demo_session_ids)).delete(
                synchronize_session=False)
        Booking.query.filter(
            Booking.class_session_id.in_(demo_session_ids)).delete(
                synchronize_session=False)

    if demo_user_ids:
        Notification.query.filter(Notification.user_id.in_(demo_user_ids)).delete(
            synchronize_session=False)
        Booking.query.filter(Booking.user_id.in_(demo_user_ids)).delete(
            synchronize_session=False)
    if demo_membership_ids:
        PlanChange.query.filter(
            PlanChange.membership_id.in_(demo_membership_ids)).delete(
                synchronize_session=False)
        PlanChange.query.filter(
            PlanChange.linked_id.in_(demo_membership_ids)).delete(
                synchronize_session=False)
        Membership.query.filter(Membership.id.in_(demo_membership_ids)).delete(
            synchronize_session=False)
    if demo_session_ids:
        ClassSession.query.filter(ClassSession.id.in_(demo_session_ids)).delete(
            synchronize_session=False)
    db.session.flush()


def load_demo_data(first_day=None):
    """Build a complete and repeatable demonstration.

    ``first_day`` is where the three showcase days (open/full/queue/offer etc.)
    sit, then a full month of ordinary classes is back-filled after it so the
    timetable stays populated no matter when the marker runs it. When
    ``first_day`` is omitted the whole set starts today, so the data is always
    in the future. Pass an explicit date only to pin a recorded demo.
    """
    if isinstance(first_day, str):
        first_day = date.fromisoformat(first_day)
    if first_day is None:
        first_day = date.today()

    _clear_previous_demo()

    if db.session.get(ScheduleLock, 1) is None:
        db.session.add(ScheduleLock(id=1))

    monthly = _required(MembershipPlan, name="Monthly unlimited")
    ten_visit = _required(MembershipPlan, name="Ten-visit pack")
    off_peak = _required(MembershipPlan, name="Off-peak")

    yoga = _required(ClassType, name="Yoga")
    cycling = _required(ClassType, name="Cycling")
    pilates = _required(ClassType, name="Pilates")
    strength = _required(ClassType, name="Strength")

    maya = _required(Instructor, name="Maya Lin")
    quinn = _required(Instructor, name="Quinn He")
    rob = _required(Instructor, name="Rob Diaz")
    studio1 = _required(Room, name="Studio 1")
    studio2 = _required(Room, name="Studio 2")
    hall = _required(Room, name="Hall")
    staff = _required(User, email="staff@example.com")

    people = {
        "member": _user("demo.member@example.com", "Demo Member"),
        "queue1": _user("demo.queue1@example.com", "Queue Member One"),
        "offer": _user("demo.offer@example.com", "Offer Member"),
        "no_credit": _user("demo.nocredit@example.com", "No Credit Member"),
        "off_peak": _user("demo.offpeak@example.com", "Off-peak Member"),
        "expired": _user("demo.expired@example.com", "Expired Member"),
    }
    for number in range(1, 6):
        people["filler%d" % number] = _user(
            "demo.filler%d@example.com" % number,
            "Demo Filler %d" % number,
        )
    db.session.flush()

    cards = {}
    for key in ("member", "queue1", "offer", "filler1", "filler2", "filler3", "filler4", "filler5"):
        cards[key] = _card(people[key], monthly, first_day - timedelta(days=7),
                           first_day + timedelta(days=30), credits=None)
    cards["no_credit"] = _card(people["no_credit"], ten_visit,
                                first_day - timedelta(days=7),
                                first_day + timedelta(days=30), credits=0)
    cards["off_peak"] = _card(people["off_peak"], off_peak,
                               first_day - timedelta(days=7),
                               first_day + timedelta(days=30), credits=None)
    cards["expired"] = _card(people["expired"], monthly,
                              first_day - timedelta(days=40),
                              first_day - timedelta(days=1), credits=None)

    open_class = _session(yoga, maya, studio2,
                          _at(first_day, 10), _at(first_day, 11), 6)
    full_class = _session(yoga, maya, studio2,
                          _at(first_day, 11, 30), _at(first_day, 12, 30), 3)
    booked_class = _session(pilates, maya, studio2,
                            _at(first_day, 14), _at(first_day, 15), 10)
    clash_class = _session(strength, rob, hall,
                           _at(first_day, 14, 30), _at(first_day, 15, 30), 8)
    offered_class = _session(strength, rob, hall,
                             _at(first_day, 16), _at(first_day, 17), 1)
    evening_class = _session(cycling, quinn, studio1,
                             _at(first_day, 18), _at(first_day, 18, 45), 20)

    second_day = first_day + timedelta(days=1)
    cancellable_class = _session(strength, rob, hall,
                                 _at(second_day, 10), _at(second_day, 11), 8)
    approval_class = _session(yoga, maya, studio2,
                              _at(second_day, 14), _at(second_day, 15), 10)
    absence_class = _session(pilates, maya, studio2,
                             _at(second_day, 17), _at(second_day, 18), 10)

    third_day = first_day + timedelta(days=2)
    request_class = _session(yoga, maya, studio2,
                             _at(third_day, 11), _at(third_day, 12), 10)
    changed_class = _session(yoga, quinn, studio2,
                             _at(third_day, 13), _at(third_day, 14), 10)

    ended_day = first_day - timedelta(days=2)
    ended_class = _session(yoga, maya, studio2,
                           _at(ended_day, 8), _at(ended_day, 9), 6)

    # A full month of ordinary classes back-filled after the showcase days, so
    # the timetable stays populated no matter when the marker runs the command.
    # These are plain capacity-6 classes with no bookings; they exist only to
    # keep every day of the coming month bookable. Times are fixed per weekday
    # and instructors/rooms/steps rotate, so no two classes share a slot.
    rotated = [
        (yoga, maya, studio2, 9, 10),
        (pilates, maya, studio2, 11, 12),
        (cycling, quinn, studio1, 12, 13),
        (strength, rob, hall, 18, 19),
    ]
    extra_count = 0
    for offset in range(3, 31):
        day = first_day + timedelta(days=offset)
        # Every future day also carries ordinary classes, on top of any that are
        # part of the showcase scenario on that day.
        for index, (ctype, instructor, room, start_hour, end_hour) in enumerate(rotated):
            step = (offset + index) % 4
            _session(ctype, instructor, room,
                     _at(day, start_hour + step), _at(day, end_hour + step), 6)
            extra_count += 1

    # Open class: visible capacity and a clean Book action for the main member.
    _booking(people["filler1"], cards["filler1"], open_class)
    _booking(people["filler2"], cards["filler2"], open_class)

    # Full class plus a visible queue. The main member is second in line.
    _booking(people["filler1"], cards["filler1"], full_class)
    _booking(people["filler2"], cards["filler2"], full_class)
    _booking(people["filler3"], cards["filler3"], full_class)
    queue_time = datetime.utcnow() - timedelta(minutes=10)
    _booking(people["queue1"], cards["queue1"], full_class,
             status="Waiting", booked_at=queue_time)
    _booking(people["member"], cards["member"], full_class,
             status="Waiting", booked_at=queue_time + timedelta(minutes=1))

    # The main member has two real bookings: one creates a clash on the timetable,
    # and the later one is safe to cancel during the demonstration.
    _booking(people["member"], cards["member"], booked_class)
    _booking(people["member"], cards["member"], cancellable_class)
    _booking(people["member"], cards["member"], approval_class)

    # A separate account opens directly on the 30-minute offer page.
    _booking(people["offer"], cards["offer"], offered_class,
             status="Offered", offered_at=datetime.utcnow())
    _booking(people["queue1"], cards["queue1"], offered_class,
             status="Waiting", booked_at=datetime.utcnow())

    # A completed class supports the attendance page and all three statuses.
    _booking(people["filler1"], cards["filler1"], ended_class, status="Booked")
    _booking(people["filler2"], cards["filler2"], ended_class, status="Attended")
    _booking(people["filler3"], cards["filler3"], ended_class, status="No-show")

    db.session.add(InstructorAbsenceRequest(
        class_session_id=absence_class.id,
        instructor_id=maya.id,
        requested_by_user_id=maya.user_id,
        reason="Demo request: instructor is unavailable.",
        status="Pending",
    ))

    db.session.add(Notification(
        user_id=people["member"].id,
        class_session_id=changed_class.id,
        message=("Yoga on %s changed: instructor is now Quinn He; "
                 "use View class to open the related timetable record."
                 % changed_class.start.strftime("%a %d %b %H:%M")),
        read=False,
    ))

    db.session.commit()
    return {
        "first_day": first_day,
        "sessions": 12 + extra_count,
        "main_member": people["member"].email,
        "offer_member": people["offer"].email,
        "staff": staff.email,
        "maya": maya.user.email if maya.user else None,
        "quinn": quinn.user.email if quinn.user else None,
        "open_class_id": open_class.id,
        "full_class_id": full_class.id,
        "approval_class_id": approval_class.id,
        "attendance_class_id": ended_class.id,
        "request_class_id": request_class.id,
        "clash_class_id": clash_class.id,
        "evening_class_id": evening_class.id,
    }
