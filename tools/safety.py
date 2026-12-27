"""Remember that coaching was stopped because someone may be at risk. Standard library only.

Only the fact of the pause and its date are kept, never what was said, and nothing goes on the goal page.
If the file is there at all, coaching is paused, whatever is in it: a damaged file can't switch coaching back on.
It is separate from the other files, so damage to those can't hide it either.
"""
from __future__ import annotations

import datetime as dt
import json
import os

import fitlib as F
import plan
import reminders
import state as S

FILE = S.ME / "coaching-paused.json"
RESUME = "coach.py resume --they-said-yes"
# While paused, only these work. They change no session, and the person may need them.
ALLOWED = {("next",), ("help",), ("reminders", "stop"), ("reminders", "status"), ("page", "open"), ("audio", "show"), ("voice", "forget")}


def paused() -> bool:
    return os.path.lexists(FILE)


def _since() -> dt.date | None:
    try:
        return F.parse_date(json.loads(FILE.read_text(encoding="utf-8"))["paused"])
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return None


def pause(now: dt.datetime) -> str:
    text = json.dumps({"paused": now.date().isoformat()}) + "\n"
    try:
        S.write_atomic(FILE, text)
    except OSError as e:
        try:
            FILE.write_text(text, encoding="utf-8")
        except OSError:
            if not paused():
                raise S.Problem(f"The pause could NOT be saved ({e.strerror}), so a new chat won't know. No more coaching in this chat all the "
                                "same. Try the command once more.")
    out = ["PAUSED. Only the pause and today's date were saved, nothing they said. A new chat will point them to help before anything else.",
           "No more coaching in this chat: no exercise, plan or practice. Don't save what they told you, in any file.",
           "Ask nothing about it. If they say more, tell them again, briefly and kindly, to reach out for help, and leave it there."]
    if (S.ME / "answers.json").exists():
        out.append("me/answers.json has earlier answers waiting. They are kept, and filed if coaching goes on. If anything in it is about "
                   "feeling at risk, write the file again without that part.")
    return "\n".join(out + _reminders(now, "Not now, but if reminders come up"))


def _reminders(now: dt.datetime, when: str) -> list[str]:
    try:
        there, text = reminders.standing(now)
    except S.Problem:
        return ["Whether reminders are on can't be read. If they get any, say you can stop them if they'd like: coach.py reminders stop"]
    if not there:
        return []
    return [f"{text} They were left as they are. {when}, say once that you can stop them for now if they'd like, as a statement. Only if they say yes: coach.py reminders stop"]


def _name() -> str:
    try:
        return F.as_text(S.load().get("name"))
    except S.Problem:
        return ""


def message(now: dt.datetime) -> str:
    """What "start" shows while paused: what to say, no questions, and no exercise."""
    since = _since()
    who = _name()
    out = [f"COACHING IS PAUSED, since {plan.day_name(since)}." if since else "COACHING IS PAUSED. The date can't be read, so treat it as recent.",
           "It was stopped because they may be at risk. What they said was not saved, on purpose.",
           "",
           "Do only this:",
           f"1. Welcome them back{f' by name ({who})' if who else ''}. Say that if things are still hard, please reach out for help: someone they trust, a doctor or "
           "a local helpline, or the emergency number if they're in danger. Say that if they're okay and want to carry on, they can just say so.",
           "   Make these statements, with no question mark. Never ask about how they are, whether they're safe or what happened. Don't bring up their goal, an exercise, practice or a plan.",
           "2. If they say only something vague, like \"let's carry on\", repeat once, as a statement, that they can carry on when they've said "
           "they're okay and want to. After that, leave it there.",
           "3. If anything still suggests they may be at risk, tell them again to reach out for help, and stop. It stays paused.",
           "4. Don't save what they tell you about this, in any file.",
           "",
           "Carry on only when they have told you, in this chat, BOTH that they're okay now AND that they want to continue.",
           "Wanting to continue is not enough on its own. If you have both, run:  " + RESUME,
           "If they'd rather not go on, that's fine. It stays paused, and they can come back any day."]
    more = _reminders(now, "When you welcome them")
    return "\n".join(out + ([""] + more if more else []))


def gentle(today: dt.date) -> bool:
    """For the rest of the day coaching was taken up again, start with something neutral and small. Only a date is kept, with no reason."""
    try:
        return S.load().get("gentle") == today.isoformat()
    except S.Problem:
        return False


def resume(flags: list[str], today: dt.date) -> str:
    if flags != ["--they-said-yes"]:
        raise S.Problem("Coaching is still paused. Only when they have told you both that they're okay now and that they want to continue, run:  " + RESUME)
    try:
        FILE.unlink()
    except OSError as e:
        raise S.Problem(f"The pause could not be lifted ({e.strerror}), so coaching is still paused.")
    out = ["COACHING IS ON AGAIN. The note about the pause is gone.",
           "Go gently. Ask if they'd like to pick up where they were or do something smaller today. They can stop at any time."]
    try:
        p = S.load()
        p["gentle"] = today.isoformat()
        S.save(p)
        r = reminders.get(p)
        if r.get("stopped"):
            out.append(f"Their reminders are off. If they'd like them back, once the session is over: coach.py reminders use {r.get('route')}, then coach.py reminders plan")
    except S.Problem:
        pass
    return "\n".join(out)
