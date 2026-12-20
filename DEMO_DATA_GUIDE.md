# Demonstration data

The demonstration dataset is self-dating: run `demo-data` without `--date` and
it starts today and back-fills a full month of ordinary classes, so every class
is in the future no matter when the marker runs it. Reset the same scenarios at
any time:

```powershell
.\.venv\Scripts\python.exe -m flask --app run demo-data
```

To pin a specific recorded day instead, pass it explicitly:

```powershell
.\.venv\Scripts\python.exe -m flask --app run demo-data --date 2026-12-19
```

The command removes and recreates only the rows marked as demonstration data.
It does not delete normal project users or classes.

## Accounts

Every account below uses the password `password`.

| Role / scenario | Email | What it demonstrates |
|---|---|---|
| Main member | `demo.member@example.com` | Active plan, booking, My Bookings, queue position, time clash and notifications |
| Offered member | `demo.offer@example.com` | A 30-minute waitlist offer and confirm / decline actions |
| No-credit member | `demo.nocredit@example.com` | “No credits” refusal |
| Off-peak member | `demo.offpeak@example.com` | Evening-class off-peak refusal |
| Expired member | `demo.expired@example.com` | Expiry notice and disabled booking action |
| Staff | `staff@example.com` | Classes, rosters, proposals and cover requests |
| Instructor Maya | `maya@example.com` | Own classes, class list and “I can’t teach” |
| Instructor Quinn | `quinn@example.com` | Receives the schedule proposal created by staff and accepts / declines it |

## Recommended live route

1. Sign in as `demo.member@example.com` and open **My plan**. The member has an
   active Monthly unlimited plan.
2. Open **Timetable**. The first-day 10:00 Yoga class has open places and can
   be booked. The 14:30 Strength class shows a time clash with the member's
   existing Pilates booking.
3. Open **My bookings**. The member already has bookings and is position 2 on a
   full-class waitlist. After booking the open Yoga class, the new card appears
   here too.
4. Sign in as `staff@example.com`, open **Manage classes**, and edit the
   second-day 14:00 Yoga class. Change the instructor to Quinn He, the room to
   Studio 1, and the time to 15:00-16:00. Saving creates a pending proposal;
   it does not overwrite the live class.
5. Open **Change requests** to compare the original and proposed arrangements.
   Then sign in as `quinn@example.com`. **My classes** shows the proposal created
   by staff. Accept it. Until this action, members see the old arrangement;
   after it, the shared class row changes.
6. Return to `demo.member@example.com` and open the bell. The member sees the
   class-change notification and can open its related class.
7. For the waitlist offer, sign in as `demo.offer@example.com`. Login opens the
   active 30-minute offer, which can be confirmed or declined.

## Additional evidence

- Sign in as `demo.nocredit@example.com`, `demo.offpeak@example.com` or
  `demo.expired@example.com` to show clear refusal reasons.
- Sign in as Maya to submit **I can’t teach** on the future class without an
  existing request. The class remains unchanged and staff receive the request.
- The command prints a direct attendance URL for a completed class. Use the URL
  printed by your own run; open it as Maya to mark Booked, Attended and No-show
  rows.
- Cancelling the main member's second-day Strength booking returns the place
  immediately and demonstrates the cancellation workflow without entering the
  two-hour cut-off.

## Backup

Before the dataset was added, the database was copied to:

`instance/northbank.before-demo-20261217.db`
