"""Dates of the sessions, and what should be reminded when. Standard library only.

All times are "wall clock" times with no time zone, so 07:30 stays 07:30 when the clocks change.
"""
from __future__ import annotations

import datetime as dt
import re

import fitlib as F
import plan
import state as S

PRACTICE_TITLE = "Five quiet minutes"
CHECKIN_TITLE = "Time to check in"
LAST_TITLE = "Last one for now: open your coach folder"
PRACTICE_NOTE = "Your daily practice."
LAST_NOTE = "The daily ones stop here. Open your coach folder in your AI app and say start, to add more."
CHECKIN_NOTE = "Open your coach folder in your AI app and say start."
STEP_TITLE = "Something in your plan today"
STEP_NOTE = "Open your coach folder in your AI app and say start, to see what it is."
STEP_TIME = "08:00"


def closed() -> bool:
    return "09_close-session-1" in (S.status()[0].get("completed") or [])


def sessions(today: dt.date) -> list[dict]:
    """Every session with its date and whether it is done or missed."""
    st = S.status()[0]
    start = F.parse_date(st.get("start_date")) if closed() else today
    last = F.parse_date(st.get("last_contact"))
    last_day = (last - start).days if last and closed() else -1
    done_names = [str(x) for x in st.get("completed") or []]
    nd = F.next_contact_day(st)
    rows = []
    for day, label, stage in F.SCHEDULE:
        if day == 0:
            done = closed()
        elif day == F.FINAL_DAY:
            done = st.get("status") == "done"
        elif stage == "11_booster":
            done = any(n.startswith("11_") for n in done_names) and day <= last_day
        else:
            done = stage in done_names
        rows.append({"day": day, "date": start + dt.timedelta(days=day), "label": label, "done": done,
                     "next": closed() and day == nd})
    return rows


def practice_horizon(today: dt.date) -> dt.date:
    """Daily reminders run to a week past the check-in after next, and are topped up at each check-in."""
    ahead = [r["date"] for r in sessions(today) if r["day"] > 0 and r["date"] > today and not r["done"]]
    if not ahead:
        return today
    end = ahead[min(1, len(ahead) - 1)] + dt.timedelta(days=7)
    return min(end, today + dt.timedelta(days=45))


def wanted(now: dt.datetime, practice_time: str | None, checkin_time: str, practice_until: dt.date | None = None, step_time: str = STEP_TIME) -> list[dict]:
    """The full list of reminders that should exist from now on."""
    today = now.date()
    out = []
    if practice_time:
        t = dt.time(*map(int, practice_time.split(":")))
        day = today if dt.datetime.combine(today, t) > now + dt.timedelta(hours=1) and not closed_today(today) else today + dt.timedelta(days=1)
        end = practice_until or practice_horizon(today)
        while day <= end:
            last = day == end and practice_until is None
            out.append({"key": f"practice-{day}", "when": dt.datetime.combine(day, t), "title": LAST_TITLE if last else PRACTICE_TITLE,
                        "note": LAST_NOTE if last else PRACTICE_NOTE})
            day += dt.timedelta(days=1)
    ct = dt.time(*map(int, checkin_time.split(":")))
    for r in sessions(today):
        when = dt.datetime.combine(r["date"], ct)
        if r["day"] > 0 and not r["done"] and when > now:
            out.append({"key": f"checkin-{r['day']}", "when": when, "title": CHECKIN_TITLE, "note": CHECKIN_NOTE, "label": r["label"]})
    return out + step_days(now, step_time)


def step_days(now: dt.datetime, step_time: str) -> list[dict]:
    """One reminder for each day ahead that has a step on it, like the day they stop or start. No step_time: none."""
    days: dict = {}
    for s in plan.steps() if step_time else []:
        if s.get("date"):
            days.setdefault(s["date"], []).append(s)
    out = []
    for day, these in sorted(days.items()):
        clocks = [m.group(0) for s in these if (m := re.search(r"\b([01]\d|2[0-3]):[0-5]\d\b", s.get("when", "")))]
        when = dt.datetime.fromisoformat(f"{day}T{min([step_time, *clocks])}")  # never after the step itself
        if when > now:
            out.append({"key": f"step-{day}", "when": when, "title": STEP_TITLE, "note": STEP_NOTE, "label": "; ".join(s["what"] for s in these)})
    return out


def closed_today(today: dt.date) -> bool:
    """On the day of Session 1 they have practised already, so reminders start tomorrow."""
    return F.parse_date(S.status()[0].get("start_date")) == today


# ---------------------------------------------------------------- calendar file

def calendar_end(today: dt.date) -> dt.date:
    """In a calendar file the daily one runs until the one-year review."""
    return max(sessions(today)[-1]["date"], today + dt.timedelta(days=1))


def _escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line: str) -> str:
    out, b = [], line.encode("utf-8")
    while len(b) > 74:
        cut = 74
        while (b[cut] & 0xC0) == 0x80:
            cut -= 1
        out.append(b[:cut].decode("utf-8"))
        b = b[cut:]
    out.append(b.decode("utf-8"))
    return "\r\n ".join(out)


def calendar(now: dt.datetime, uid: str, practice_time: str | None, checkin_time: str, step_time: str = STEP_TIME) -> str:
    """A calendar file any phone or computer calendar can import."""
    stamp = f"{now.astimezone(dt.timezone.utc):%Y%m%dT%H%M%S}Z"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//FIT Coach//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             "X-WR-CALNAME:FIT Coach"]

    def event(key, when, minutes, title, note, rule=None):
        lines.extend(["BEGIN:VEVENT", f"UID:{uid}-{key}", f"DTSTAMP:{stamp}", f"DTSTART:{when:%Y%m%dT%H%M%S}",
                      f"DTEND:{when + dt.timedelta(minutes=minutes):%Y%m%dT%H%M%S}"])
        if rule:
            lines.append(rule)
        lines.extend([f"SUMMARY:{_escape(title)}", f"DESCRIPTION:{_escape(note)}", "TRANSP:TRANSPARENT",
                      "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:PT0M", f"DESCRIPTION:{_escape(title)}", "END:VALARM",
                      "END:VEVENT"])

    items = wanted(now, practice_time, checkin_time, practice_until=now.date() + dt.timedelta(days=1), step_time=step_time)
    first = next((i for i in items if i["key"].startswith("practice-")), None)
    if first:
        end = calendar_end(now.date())
        before = end - dt.timedelta(days=1)
        if first["when"].date() <= before:
            event("practice", first["when"], 5, first["title"], first["note"], f"RRULE:FREQ=DAILY;UNTIL={before:%Y%m%d}T235959")
        event("practice-last", dt.datetime.combine(end, first["when"].time()), 5, LAST_TITLE, LAST_NOTE)
    for i in items:
        if not i["key"].startswith("practice-"):
            event(i["key"], i["when"], 35 if i["key"] == "checkin-7" else 15, i["title"], i["note"])
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(x) for x in lines) + "\r\n"
