"""Reminders: Apple Reminders on a Mac, a calendar file anywhere else. Standard library only.

Nothing is added until the person has seen the exact list and said yes: `plan` prints the list with a short code, and
`create` only works with that code. Every reminder made is remembered by its id, so stopping removes those and
nothing else.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import platform
import re
import secrets
import subprocess
import tempfile
from pathlib import Path

import fitlib as F
import schedule
import state as S

LIST_NAME = "FIT Coach"
CALENDAR = S.ROOT / "FIT Coach reminders.ics"
BATCH = 8
SCRIPT = Path(__file__).with_name("reminders.js")

NO_PERMISSION = """The Mac did not allow the app that runs the coach to use Reminders. To fix it:
1. Open System Settings, then Privacy & Security, then Automation.
2. Find the app you use for the coach (for example Claude, ChatGPT or Terminal) and switch on Reminders.
3. Ask to add the reminders again.
Or use the calendar file instead: coach.py reminders use calendar"""


PRETEND = ("TEST MODE: this list is pretend. Nothing will be added to any device, and no permission question will appear. Say that when you show it. "
           "Never ask the person to change or delete the test file.")


def is_mac() -> bool:
    return platform.system() == "Darwin"


def get(data: dict) -> dict:
    return data.setdefault("reminders", {})


def practice_time(r: dict) -> str | None:
    if "practice_time" in r:
        return r["practice_time"] or None
    v = S.latest("practice_time", "session-01/08_cue-habit.md")
    return str(v) if v else None


def set_time(kind: str, value: str) -> str:
    if value != "none" and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value):
        raise S.Problem("Give a 24-hour time like 07:30, or none.")
    if kind == "checkin" and value == "none":
        raise S.Problem("The check-in reminder needs a time, like 18:00.")
    data = S.load()
    get(data)[f"{kind}_time"] = "" if value == "none" else value
    S.save(data)
    return "Saved." + (" Run: coach.py reminders plan" if schedule.closed() else "")


def use(route: str) -> str:
    if route not in ("apple", "iphone", "calendar", "none"):
        raise S.Problem("Choose apple, iphone, calendar or none.")
    if route == "apple" and not (is_mac() or S.test_mode()):
        raise S.Problem("Adding straight to Apple Reminders needs a Mac. Choose iphone or calendar here.")
    data = S.load()
    r = get(data)
    if r.get("items") and route != "apple":
        raise S.Problem("There are reminders in the Reminders app already. Remove them first: coach.py reminders stop")
    r["route"] = route
    r.pop("stopped", None)
    S.save(data)
    return {"apple": "Reminders will go into the Reminders app, at the end of Session 1.",
            "iphone": "At the end of Session 1 there will be a message to paste into an AI app on the iPhone that can add reminders, such as the Claude app.",
            "calendar": "A calendar file will be made at the end of Session 1.",
            "none": "No reminders. This can be changed at any time."}[route]


def _wanted(now: dt.datetime, r: dict, daily: bool = True) -> list[dict]:
    return schedule.wanted(now, practice_time(r) if daily else None, r.get("checkin_time", "18:00"), step_time=r.get("step_time", schedule.STEP_TIME))


def _diff(now: dt.datetime, r: dict) -> tuple[list[dict], list[dict]]:
    """What to add, and which of our own to remove (moved, or in the past)."""
    want = {i["key"]: i for i in _wanted(now, r)}
    have = r.get("items") or {}
    same = lambda k, v: (want[k]["when"].isoformat(timespec="minutes") == v["when"]
                         and (want[k]["title"] == schedule.LAST_TITLE) == bool(v.get("last")))
    stale = [dict(v, key=k) for k, v in have.items() if k not in want or not same(k, v)]
    gone = {i["key"] for i in stale}
    add = [i for k, i in want.items() if k not in have or k in gone]
    return add, stale


def _code(add: list[dict], remove: list[dict]) -> str:
    text = json.dumps([[i["key"], i["when"].isoformat(), i["title"], i["note"]] for i in add] + [sorted(i["key"] for i in remove)])
    return hashlib.sha256(text.encode()).hexdigest()[:6]


def _day(d) -> str:
    return f"{d:%a} {d.day} {d:%b %Y}"


def _must_be_closed() -> None:
    if not schedule.closed():
        raise S.Problem("Reminders are made at the end of Session 1, when the dates and the daily cue are known.")


def plan(now: dt.datetime) -> str:
    _must_be_closed()
    data = S.load()
    r = get(data)
    route = r.get("route")
    if route in (None, "none"):
        raise S.Problem("No way of reminding has been chosen. Run: coach.py reminders use apple   (or calendar)")
    if route == "iphone":
        r.update(file="", offered=_step_days(_wanted(now, r, False)))
        r.pop("stopped", None)
        S.save(data)
        return (PRETEND + "\n\n" if S.test_mode() else "") + iphone_message(now) + "\n\nThe daily one repeats until they delete it. When they say it is done, run:  coach.py reminders imported"
    if route == "calendar":
        add, remove = _wanted(now, r), []
    else:
        add, remove = _diff(now, r)
    daily = [i for i in add if i["key"].startswith("practice-")]
    checks = [i for i in add if i["key"].startswith("checkin-")]
    steps = [i for i in add if i["key"].startswith("step-")]
    if not add and not remove:
        return "Everything is already set up. Nothing to add."
    out = ([PRETEND, ""] if S.test_mode() else []) + ["Show the person this list, exactly" + (", and say it is pretend:" if S.test_mode() else ":"), ""]
    if daily:
        t = daily[0]["when"]
        if route == "calendar":
            last = schedule.calendar_end(now.date())
            out.append(f'Every day at {t:%H:%M}, from {_day(t)} to {_day(last)}:  "{schedule.PRACTICE_TITLE}"')
        else:
            last = daily[-1]["when"]
            out.append(f'Every day at {t:%H:%M}, from {_day(t)} to {_day(last)} ({len(daily)} reminders):  '
                       f'"{schedule.PRACTICE_TITLE}"')
        out.append(f'    note: {schedule.PRACTICE_NOTE}')
        out.append(f'The last daily one, on {_day(last)}, says:  "{schedule.LAST_TITLE}"')
        out.append(f'    note: {schedule.LAST_NOTE}')
    for i in checks:
        out.append(f'{_day(i["when"])} at {i["when"]:%H:%M}:  "{i["title"]}"   ({i["label"]})')
    if checks:
        out.append(f"    note on each: {schedule.CHECKIN_NOTE}")
    for i in steps:
        out.append(f'{_day(i["when"])} at {i["when"]:%H:%M}:  "{i["title"]}"   (for: {i["label"]})')
    if steps:
        out.append(f"    note on each: {schedule.STEP_NOTE}")
    if remove:
        out.append(_removing(now, add, remove))
    if steps:
        out += ["", "The one for a day in their plan doesn't name the step: \"for\" is only said here. Another time, or none of those: coach.py reminders step-time HH:MM (or none), then plan again."]
    if daily:
        out += ["", f"Say this too, in your own words: the daily ones run out on {_day(last)}. "
                + ("A new file can be made then." if route == "calendar" else "Each check-in adds more, so they only run out if a check-in is missed.")]
    out += ["", f'They go into a list called "{LIST_NAME}" in Reminders.'
            if route == "apple" else "They go into a calendar file, which the person imports.",
            "The words say nothing about the goal, because they can appear on a locked screen.",
            *(["Tell them first that the Mac will ask if the app may control Reminders, and to choose Allow."] if route == "apple" and not r.get("items") and not S.test_mode() else []),
            f"Only after they say yes, run:  coach.py reminders create --code {_code(add, remove)}"]
    return "\n".join(out)


def _removing(now: dt.datetime, add: list[dict], remove: list[dict]) -> str:
    """Whose they are, and why they go, so that nobody has to ask."""
    new = {i["key"] for i in add}
    past = sum(i["when"] < now.isoformat(timespec="minutes") for i in remove)
    swapped = sum(i["when"] >= now.isoformat(timespec="minutes") and i["key"] in new for i in remove)
    why = [f"{n} {text}" for n, text in ((past, "whose time has passed"), (swapped, "replaced by a new one in this list"), (len(remove) - past - swapped, "no longer needed")) if n]
    return (f"Taken away: {len(remove)} older {'reminder' if len(remove) == 1 else 'reminders'} that this coach made ({', '.join(why)}). "
            "The person's own reminders are not touched.")


def _step_days(items: list[dict]) -> list[str]:
    return [i["key"][5:] for i in items if i["key"].startswith("step-")]


def covered(now: dt.datetime) -> set:
    """The days with a step in the plan that a reminder is really in place for."""
    r = get(S.load())
    if r.get("stopped"):
        return set()
    if r.get("route") == "apple":
        return {k[5:] for k, v in (r.get("items") or {}).items() if k.startswith("step-") and v["when"] >= now.date().isoformat()}
    return set(r.get("step_days") or []) if r.get("imported") else set()


def run_job(job: dict) -> dict:
    """Hand one job to the Reminders app. Tests replace this function."""
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "job.json"
        p.write_text(json.dumps(job), encoding="utf-8")
        try:
            got = subprocess.run(["osascript", "-l", "JavaScript", str(SCRIPT), str(p)], capture_output=True, text=True, timeout=240)
        except FileNotFoundError:
            raise S.Problem("This computer has no Reminders app to talk to. Use: coach.py reminders use calendar")
        except subprocess.TimeoutExpired:
            raise S.Problem("The Reminders app did not answer. Look for a permission question on the screen, then see: "
                            "coach.py reminders status")
    if got.returncode != 0:
        if "-1743" in got.stderr:
            return {"error": "-1743", "added": [], "removed": [], "missing": []}
        raise S.Problem("Reminders could not be reached: " + got.stderr.strip()[:300])
    return json.loads(got.stdout)


def _pretend(job: dict) -> dict:
    return {"added": [{"key": i["key"], "id": "test-" + i["key"]} for i in job.get("add") or []], "removed": job.get("remove") or [],
            "missing": [], "listId": "" if job.get("removeEmptyList") else "test-list", "account": "iCloud", "error": ""}


def _apply(data: dict, add: list[dict], remove: list[dict], finish: bool = False) -> None:
    """Do the work in small batches, saving ids after each, so a crash can't lose track of what was made."""
    r = get(data)
    items = r.setdefault("items", {})
    if r.get("unfinished"):
        raise S.Problem('An earlier run stopped halfway, so up to eight reminders may exist that this folder does not know '
                        f'about. Ask the person to delete the "{LIST_NAME}" list in the Reminders app if it is there, then run: '
                        "coach.py reminders forget")
    if S.test_mode() and items and not r.get("test"):
        raise S.Problem("These reminders are real, but this folder is in test mode, so nothing was changed. Don't ask the person to change that. "
                        f'To be rid of them now, they can delete the "{LIST_NAME}" list in the Reminders app by hand.')
    runner = _pretend if S.test_mode() else run_job
    jobs = [{"remove": [i["id"] for i in remove]}] if remove or finish else []
    jobs += [{"add": add[n:n + BATCH]} for n in range(0, len(add), BATCH)]
    for n, job in enumerate(jobs):
        job.update(listName=LIST_NAME, listId=r.get("list_id", ""), removeEmptyList=finish and n == len(jobs) - 1)
        if "add" in job:
            job["add"] = [{"key": i["key"], "title": i["title"], "note": i["note"], "y": i["when"].year, "mo": i["when"].month,
                           "d": i["when"].day, "h": i["when"].hour, "mi": i["when"].minute} for i in job["add"]]
        r["unfinished"] = "add" in job
        S.save(data)
        got = runner(job)
        for x in got["added"]:
            when = next(i["when"] for i in add if i["key"] == x["key"])
            items[x["key"]] = {"id": x["id"], "when": when.isoformat(timespec="minutes"),
                               **({"last": True} if any(i["key"] == x["key"] and i["title"] == schedule.LAST_TITLE for i in add) else {})}
        dropped = set(got["removed"]) | set(got["missing"])
        for k in [k for k, v in items.items() if v["id"] in dropped]:
            del items[k]
        r["list_id"] = got.get("listId") or r.get("list_id", "")
        if finish and not got.get("listId"):
            r["list_id"] = ""
        r["account"] = got.get("account") or r.get("account", "")
        r["unfinished"] = False
        r["test"] = S.test_mode()
        S.save(data)
        if got.get("error"):
            if "-1743" in got["error"]:
                raise S.Problem(NO_PERMISSION)
            raise S.Problem(f"Reminders stopped partway: {got['error'].strip()[:200]}\nWhat was added is remembered. "
                            "Run coach.py reminders plan to see what is left.")


def create(now: dt.datetime, code: str) -> str:
    _must_be_closed()
    data = S.load()
    r = get(data)
    if r.get("route") == "calendar":
        items = _wanted(now, r)
        _match(code, items, [])
        r.setdefault("uid", secrets.token_hex(8))
        S.write_atomic(CALENDAR, "")
        with open(CALENDAR, "w", encoding="utf-8", newline="") as f:
            f.write(schedule.calendar(now, r["uid"], practice_time(r), r.get("checkin_time", "18:00"), r.get("step_time", schedule.STEP_TIME)))
        r.update(file=CALENDAR.name, imported=False, offered=_step_days(items), until=schedule.calendar_end(now.date()).isoformat())
        r.pop("stopped", None)
        S.save(data)
        return ("TEST RUN: this file is pretend. Say so, and don't ask them to import it.\n" if S.test_mode() else "") + CALENDAR_STEPS
    if r.get("route") != "apple":
        raise S.Problem("No way of reminding has been chosen. Run: coach.py reminders use apple   (or calendar)")
    add, remove = _diff(now, r)
    _match(code, add, remove)
    r.pop("stopped", None)
    _apply(data, add, remove)
    out = [f'Done. {len(r["items"])} reminders are in the "{LIST_NAME}" list in Reminders.']
    if r.get("test"):
        out = [f'TEST RUN: {len(r["items"])} reminders were only pretended. Nothing was added to Reminders.']
    elif "icloud" in (r.get("account") or "").lower():
        out.append("The list is in iCloud, so it will show on an iPhone that uses the same Apple Account with Reminders "
                   "switched on in iCloud. Ask them to check their phone for the list.")
    else:
        out.append("The list may be on this Mac only. To see it on an iPhone, switch on Reminders under System Settings, "
                   "their name, iCloud, on both devices.")
    until = daily_until(now)
    if until:
        out.append(("If they were real: " if r.get("test") else "Tell them: ") + f"the daily ones run out on {_day(until)}. A check-in adds more.")
    return "\n".join(out)


def daily_until(now: dt.datetime) -> dt.date | None:
    """The day of the last daily reminder that is really in place. None if there are none, or no end is known."""
    r = get(S.load())
    if r.get("stopped") or not practice_time(r):
        return None
    if r.get("route") == "apple":
        days = [k[9:] for k, v in (r.get("items") or {}).items() if k.startswith("practice-") and v["when"][:10] >= now.date().isoformat()]
        return dt.date.fromisoformat(max(days)) if days else None
    if r.get("route") == "calendar" and r.get("imported"):
        return dt.date.fromisoformat(r["until"]) if r.get("until") else None
    return None


def daily_on(now: dt.datetime) -> bool:
    """Is a daily reminder in place now?"""
    r = get(S.load())
    if r.get("stopped") or not practice_time(r):
        return False
    return daily_until(now) is not None or (r.get("route") == "iphone" and bool(r.get("imported")))


def standing(now: dt.datetime) -> tuple[bool, str]:
    """Is anything going to remind them, in one plain sentence. Changes nothing."""
    r = get(S.load())
    pretend = " (Pretend ones only: this folder is in test mode.)" if S.test_mode() else ""
    ahead = [k for k, v in (r.get("items") or {}).items() if v["when"] >= now.isoformat(timespec="minutes")]
    if r.get("stopped"):
        return False, "Reminders are off."
    if not ahead and not r.get("imported"):
        return False, "No reminders are set up."
    until = daily_until(now)
    daily = f"every day at {practice_time(r)}" + (f" until {_day(until)}" if until else "") if daily_on(now) else ""
    checks = f"on check-in days at {r.get('checkin_time', '18:00')}" if r.get("imported") or any(k.startswith("checkin-") for k in ahead) else ""
    steps = "in the morning on days with a step in their plan" if any(d >= now.date().isoformat() for d in covered(now)) else ""
    return True, "Reminders are on: " + " and ".join(x for x in (daily, checks, steps) if x) + "." + pretend


def _match(code: str, add: list[dict], remove: list[dict]) -> None:
    if not add and not remove:
        raise S.Problem("Everything is already set up. Nothing to add.")
    if code != _code(add, remove):
        raise S.Problem("That code doesn't match the list as it is now, so nothing was added. Run coach.py reminders plan, "
                        "show the list again, and ask.")


CALENDAR_STEPS = f"""Made "{CALENDAR.name}" in the coach folder. It still has to be imported. Give the steps for their device:

Google Calendar (on a computer, at calendar.google.com):
1. On the left, next to "Other calendars", press +, then "Create new calendar". Call it {LIST_NAME}.
2. Press + again, then "Import". Choose the file, choose the {LIST_NAME} calendar, and press Import.
3. Open that calendar's settings and add an event notification of 0 minutes, because Google may leave out the file's own.
Apple Calendar on a Mac: double-click the file, then choose "New Calendar" when asked.
iPhone: send the file to yourself, open it, press "Add All", and choose a new calendar if it offers one.
Outlook: Add calendar, then "Upload from file".

A separate calendar matters: to stop everything later, they delete that one calendar.
When they say it is in, run:  coach.py reminders imported"""


def imported() -> str:
    data = S.load()
    r = get(data)
    if "file" not in r:
        raise S.Problem("There is nothing to import yet. Run: coach.py reminders plan")
    r["imported"] = True
    r["step_days"] = r.pop("offered", r.get("step_days") or [])
    S.save(data)
    return "Noted."


def stop() -> str:
    """Remove every reminder this coach made, and nothing else."""
    data = S.load()
    r = get(data)
    lines = []
    if r.get("items"):
        n, pretended = len(r["items"]), bool(r.get("test"))
        if r.get("test") and not S.test_mode():
            r["items"] = {}
        else:
            _apply(data, [], [dict(v, key=k) for k, v in r["items"].items()], finish=True)
        left = len(r["items"])
        if pretended:
            lines.append(f"TEST RUN: pretended to remove {n - left} reminders. None were ever really in the Reminders app.")
        else:
            lines.append(f"Removed {n - left} reminders." + (f" {left} could not be removed." if left else ""))
        if r.get("list_id"):
            lines.append(f'The "{LIST_NAME}" list still holds something, such as ticked-off reminders, so it was left. '
                         "It can be deleted by hand in the Reminders app.")
    if "file" in r:
        if CALENDAR.exists():
            CALENDAR.unlink()
        if r.get("route") == "iphone":
            lines.append(f'On their iPhone, they need to delete the "{LIST_NAME}" list in Reminders. This folder can\'t reach it.')
        elif r.get("imported"):
            lines.append(f'If they imported the calendar file, they need to delete the "{LIST_NAME}" calendar in their '
                         "calendar app. This folder can't reach it.")
        r.pop("file", None)
        r.pop("imported", None)
        r.pop("step_days", None)
    r["stopped"] = True
    S.save(data)
    if not lines and S.test_mode():
        lines = ["TEST RUN: there were no reminders, not even pretended ones."]
    return "\n".join(lines or ["There were no reminders to remove."]) + "\nReminders are off."


def forget() -> str:
    data = S.load()
    r = get(data)
    r.update(items={}, unfinished=False, list_id="")
    S.save(data)
    return "Forgotten. Run coach.py reminders plan to start again."


def iphone_message(now: dt.datetime) -> str:
    """For someone with an iPhone and no Mac: a message for an AI app on the phone."""
    _must_be_closed()
    r = get(S.load())
    t = practice_time(r)
    lines = [f'Please add these to my "{LIST_NAME}" list in Apple Reminders. Show me the list before you add them.']
    if t:
        lines.append(f'- "{schedule.PRACTICE_TITLE}", repeating every day at {t}, starting tomorrow')
    for i in _wanted(now, r, False):
        lines.append(f'- "{i["title"]}", once, on {_day(i["when"])} at {i["when"]:%H:%M}')
    return (f'On the iPhone: 1. In Reminders, make a list called "{LIST_NAME}" (the AI app may not be able to).\n'
            "2. Open an AI app that can add reminders (for example the Claude app) and paste this. Or add them by hand:\n\n" + "\n".join(lines))


def report(now: dt.datetime) -> tuple[str, str]:
    r = get(S.load())
    if r.get("stopped"):
        return "skipped", "Reminders are off. To turn them on: coach.py reminders use apple (or calendar), then plan."
    if r.get("route") == "none":
        return "skipped", "Chosen not to have reminders. To add them later, say \"set up my reminders\"."
    if r.get("unfinished"):
        return "failed", "Adding reminders stopped halfway. Run: coach.py reminders plan"
    if r.get("route") == "apple":
        n = len([1 for v in (r.get("items") or {}).values() if v["when"] >= now.isoformat(timespec="minutes")])
        if not n:
            return "failed", "No reminders have been added yet. Run: coach.py reminders plan"
        if r.get("test"):
            return "ready", f"TEST RUN: {n} reminders pretended, none really added."
        missing = _diff(now, r)[0]
        if missing and any(i["key"].startswith("checkin-") for i in missing):
            return "failed", f"{len(missing)} reminders are still missing. Run: coach.py reminders plan"
        return "ready", f'{n} reminders in the "{LIST_NAME}" list in the Reminders app.'
    if r.get("route") == "iphone":
        if not r.get("imported"):
            return "failed", "Not on the iPhone yet, or not confirmed. Run: coach.py reminders plan"
        return "ready", f'In the "{LIST_NAME}" list on their iPhone (they told us it is done).'
    if r.get("route") == "calendar":
        if not r.get("file"):
            return "failed", "The calendar file has not been made yet. Run: coach.py reminders plan"
        if not r.get("imported"):
            return "failed", f'"{r["file"]}" is made, but not imported yet. When it is: coach.py reminders imported'
        return "ready", f'In their own calendar, from "{r["file"]}" (they told us it is imported).'
    return "failed", "Not set up yet. Run: coach.py reminders use apple (or calendar)"


def show_status(now: dt.datetime) -> str:
    r = get(S.load())
    state, text = report(now)
    lines = [f"{state}: {text}", f"Way: {r.get('route', 'not chosen')}. Daily: {practice_time(r) or 'none'}. "
             f"Check-ins: {r.get('checkin_time', '18:00')}."]
    ahead = sorted(v["when"] for v in (r.get("items") or {}).values() if v["when"] >= now.isoformat(timespec="minutes"))
    if ahead:
        lines.append(f"Next one: {ahead[0].replace('T', ' at ')}")
    return "\n".join(lines)
