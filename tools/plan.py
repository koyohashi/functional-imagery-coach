"""The person's plan, put together from their saved answers: used by the page, me/plan.md and "start". Standard library only."""
from __future__ import annotations

import datetime as dt
import re

import fitlib as F
import pictures
import state as S

PLAN_FILE = "session-01/07_action-plan.md"
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
WEEKDAY = re.compile(r"\b(" + "|".join(DAYS) + r")(s?)\b", re.I)
RELATIVE = re.compile(r"\b(tonight|today|tomorrow|this (?:morning|afternoon|evening|week|weekend|" + "|".join(DAYS) + r")\b(?! on)"
                      r"|next (?:week|weekend|" + "|".join(DAYS) + r"))\b", re.I)
REPEATS = re.compile(r"\b(every|each|daily|weekly|most|weekdays|weekends|twice|times|(?:morning|afternoon|evening|night)s)\b", re.I)


def tidy(value) -> str:
    """Their words, as a sentence: a capital at the start, and I'm rather than i'm. Nothing else is changed."""
    s = re.sub(r"\bi(?=['\u2019](?:m|ve|ll|d)\b)", "I", F.as_text(value))
    if s[:1].islower() and not s[1:2].isupper():  # not iPhone
        s = s[0].upper() + s[1:]
    return s


def norm(s: str) -> str:
    return " ".join(re.sub(r"[^\w\s]|_", " ", s.lower()).split())


def _inside(short: str, long: str) -> bool:
    return bool(short) and f" {short} " in f" {long} "


def reasons() -> list[str]:
    """Most important first, each one once."""
    rel = "session-01/03_reasons.md"
    saved = F.as_items("reasons", S.field(rel, "reasons"))
    out: list = []
    for r in [F.as_text(x) for x in (saved if isinstance(saved, list) else []) if not F.is_empty(x)]:
        for n, old in enumerate(out):
            a, b = sorted((norm(r), norm(old)), key=len)
            if a == b or (len(a.split()) > 2 and _inside(a, b)):
                out[n] = max(r, old, key=len)  # the same reason twice: keep the fuller one
                break
        else:
            out.append(r)
    top = F.as_text(S.field(rel, "top_reason"))
    if top:
        t = norm(top)
        same = [r for r in out if norm(r) == t] or [r for r in out if _inside(t, norm(r))]
        first = same[0] if same else top
        out = [first] + [r for r in out if r != first and not _inside(norm(r), t)]
    return [tidy(r) for r in out]


def check_when(step: dict) -> str | None:
    """A step has to stay true when it is read on another day."""
    when = F.as_text(step.get("when"))
    if not F.is_empty(step.get("date")) and F.parse_date(step["date"]) is None:
        return "the date of a step must be a real date like 2026-01-31"
    if RELATIVE.search(when):
        return (f'"{when}" stops being true. For something they do once, put the real day in date, like 2026-01-31, and only the time of day in when. '
                'For something that repeats, write it like "Tuesdays at 17:30"')
    named = WEEKDAY.findall(when)
    if F.is_empty(step.get("date")) and len(named) == 1 and not named[0][1] and not REPEATS.search(when):
        return f'"{when}": is that once, or every week? Once: add its date, like 2026-01-31. Every week: write it like "Tuesdays"'
    return None


def _files() -> list[str]:
    """Where a plan can be, newest first. Nobody gets a plan they didn't choose."""
    first = [] if S.field("session-01/06_commitment.md", "commitment") in ("could", "not_ready") else [PLAN_FILE]
    return [p.relative_to(S.ME).as_posix() for p in reversed(S.later_files())] + first


def steps() -> list[dict]:
    """The plan as it is now: the newest whole list. What they'd like to add (subgoal) is only words about it, never a step of its own,
    apart from in folders made before that rule, where it had no list beside it."""
    base, added = [], []
    for rel in _files():
        saved = _list(rel)
        if saved is not None:
            base = [_step(x) for x in saved if not x.get("done")]
            break
        extra = wish(S.field(rel, "subgoal") or S.field(rel, "new_subgoal"))
        if extra and S.is_finished(S.ME / rel):
            added.insert(0, {"what": tidy(extra)})
    have = {norm(x["what"]) for x in base}
    return base + [x for n, x in enumerate(added) if norm(x["what"]) not in have | {norm(y["what"]) for y in added[:n]}]


def wish(value) -> str:
    """What they'd like to add, or nothing."""
    return "" if F.is_nothing(F.as_text(value)) else F.as_text(value)


def _list(rel: str) -> list[dict] | None:
    """The whole list saved in one file. An empty list means they have no steps now. None: this file has no list."""
    saved = F.as_items("steps", S.field(rel, "steps"))
    if saved == "none":
        return []
    good = [x for x in saved or [] if isinstance(x, dict) and not F.is_empty(x.get("what"))]
    return good or None


def _step(x: dict) -> dict:
    day = F.parse_date(x.get("date"))
    return {"what": tidy(x["what"]), **({"when": tidy(x["when"])} if F.as_text(x.get("when")) else {}), **({"date": day.isoformat()} if day else {})}


def finished() -> list[str]:
    """Steps they marked as done, oldest first."""
    out: list = []
    for rel in reversed(_files()):
        out += [tidy(x["what"]) for x in _list(rel) or [] if x.get("done")]
    return [x for n, x in enumerate(out) if norm(x) not in {norm(y) for y in out[:n]}]


def numbered(these: list[dict] | None = None) -> str:
    these = steps() if these is None else these
    return "\n".join(f"  {n}. {show(x)}" for n, x in enumerate(these, 1)) or "  (none)"


HOW = ("To change anything, there is one way: save steps, the WHOLE list as it should be from now on.\n"
       "  change or replace a step: write it the new way. Add one: put it in the list. Drop one: leave it out. Keep one: copy it.\n"
       '  They finished one: keep it in the list with "done": true. No steps left at all: "steps": "none".\n'
       "  goal_step: the number, in the list you write, of the step that does the goal itself. The words don't have to match anything.\n"
       "  obstacles works the same way: always the whole list. If the goal sheet names an old step, save three_lines too.")


def match(name, these) -> dict | None:
    """The step that is meant, by its words: the same words, or the only one that holds them."""
    want = norm(F.as_text(name))
    these = [x for x in these if isinstance(x, dict) and not x.get("done")]
    same = [x for x in these if norm(F.as_text(x.get("what"))) == want]
    near = [x for x in these if _inside(want, norm(F.as_text(x.get("what")))) or _inside(norm(F.as_text(x.get("what"))), want)]
    return same[0] if same else near[0] if len(near) == 1 else None


def by_number(value, these: list[dict]) -> str:
    """goal_step given as a number -> its words."""
    n = int(value)
    if not 1 <= n <= len(these) or these[n - 1].get("done"):
        raise S.Problem(f"me/answers.json was not filed, and it is still there. goal_step is {n}, but the steps still to do are:\n{numbered([x for x in these if not x.get('done')])}\n"
                        "Use the number of one that is in the list and not done, then run the same command again.")
    return F.as_text(these[n - 1].get("what"))


def unclear(out: dict, rel: str, left: set) -> list[str]:
    """In Session 2 and later: anything about the steps that would leave the plan wrong. Each line says what to do."""
    errors = []
    extra = wish(out.get("subgoal") or out.get("new_subgoal"))
    has = not F.is_empty(out.get("steps"))
    if extra and not has:
        errors.append(f'they want "{extra}", but steps is missing, so the plan would not change. The steps now:\n{numbered()}\n'
                      "  Save steps as the whole list from now on, with this in it as a new step or in place of an old one, each with its when or date. "
                      'If it isn\'t a step for the plan, save it in notes and set this to "none"')
    items = F.as_items("steps", out.get("steps"))
    if has and items != "none" and F.is_empty(out.get("goal_step")) and "goal_step" not in left:
        before = [g for f in _files() if f != rel for g in [S.field(f, "goal_step")] if g]
        if before and not match(before[0], items):
            errors.append(f'the step that did the goal itself, "{tidy(before[0])}", is not in the new list. Save goal_step: the number of the step that does it now. '
                          "If none does, list goal_step under no_answer. The new list:\n" + numbered([_step(x) for x in items if not F.is_empty(x.get("what"))]))
    return errors


def goal_step() -> str:
    """The step that does the goal itself, if the plan as it is now has one."""
    now = steps()
    for rel in _files():
        name = S.field(rel, "goal_step")
        if name and (x := match(name, now)):
            return x["what"]
    return ""


def rehearse() -> tuple[str, str]:
    """(the step for the recording, the day its goal began). Always a step that is still ahead or goes on: the one that does the goal itself, if it does.
    The day is empty until one has passed. Whether they did it then is not known."""
    today, name = S.now().date(), goal_step()
    ahead = [s for s in steps() if not is_past(s, today)]
    if not name:
        return "", ""
    x = next((s for s in ahead if s["what"] == name), None) or next((s for s in ahead if not s.get("date")), None) or next(iter(ahead), {})
    days = []
    for rel in _files():
        g = S.field(rel, "goal_step")
        if g and (s := match(g, _list(rel) or [])):
            days.append(_step(s).get("date") or F.as_text(S.field(rel, "date")))
    return x.get("what", ""), min((d for d in days if d and d < today.isoformat()), default="")


def snags_in(rel: str) -> list[dict] | None:
    """The whole list of if-thens saved in one file. None: this file has no list."""
    saved = F.as_items("obstacles", S.field(rel, "obstacles"))
    if saved == "none":
        return []
    out = []
    for x in saved if isinstance(saved, list) else []:
        if isinstance(x, dict) and not F.is_empty(x.get("obstacle")):
            day = F.parse_date(x.get("date"))
            slip = F.parse_date(x.get("slipped"))
            row = {"obstacle": tidy(x["obstacle"]), "ifThen": tidy(x.get("solution")), "date": day.isoformat() if day else "", "slipped": slip.isoformat() if slip else ""}
            out.append({**{k: v for k, v in row.items() if v}, **({"craving": x["craving"]} if isinstance(x.get("craving"), bool) else {})})
    return out or None


def snags() -> list[dict]:
    """Every "if this happens, I'll do that", as it is now. One that was for a single day goes once that day has passed."""
    now = next((x for rel in _files() if (x := snags_in(rel)) is not None), [])
    return [x for x in now if not is_past(x, S.now().date())]


def last_slip() -> dict | None:
    """The if-then for what led to their latest slip, if the plan still has it. The day is kept when a line is copied without it."""
    days: dict = {}
    for rel in _files():
        for x in snags_in(rel) or []:
            if x.get("slipped"):
                days[norm(x["obstacle"])] = max(x["slipped"], days.get(norm(x["obstacle"]), ""))
    these = [x for x in snags() if norm(x["obstacle"]) in days]
    return max(these, key=lambda x: days[norm(x["obstacle"])], default=None)


def is_past(step: dict, today: dt.date) -> bool:
    return bool(step.get("date")) and step["date"] < today.isoformat()


def due(step: dict, today: dt.date) -> bool:
    if step.get("date"):
        return step["date"] == today.isoformat()
    when = step.get("when", "")
    named = [d.lower() for d, _ in WEEKDAY.findall(when)] or [d.lower() for d, many in WEEKDAY.findall(step["what"]) if many and not when]
    if named:
        return DAYS[today.weekday()] in named
    if re.search(r"\bweekdays\b", when, re.I):
        return today.weekday() < 5
    return bool(re.search(r"\b(every ?day|each day|daily|every (morning|afternoon|evening|night))\b", when, re.I))


def day_name(d) -> str:
    d = F.parse_date(d)
    return f"{d:%A} {d.day} {d:%B}"


def show(step: dict) -> str:
    """One line. A real date is always said in full."""
    parts = [day_name(step["date"])] if step.get("date") else []
    if step.get("when"):
        parts.append(step["when"] if not parts else step["when"][0].lower() + step["when"][1:])
    return step["what"].rstrip(".") + (f" ({', '.join(parts)})" if parts else "")


def for_today(today: dt.date) -> str:
    """What "start" should mention."""
    out = []
    now = [show(s) for s in steps() if due(s, today)]
    if now:
        out.append("IN THEIR PLAN FOR TODAY: " + "; ".join(now) + ". Mention it warmly, once. Don't check up on them.")
    week = (today - dt.timedelta(days=7)).isoformat()
    gone = [show(s) for s in steps() if is_past(s, today) and s["date"] >= week]
    if gone:
        out.append("The day has passed for: " + "; ".join(gone) + ". It is not known if they did it. You could ask how it went, with no blame.")
    return "\n".join(out)


def goal() -> str:
    return tidy(S.field("session-01/01_opening.md", "goal_area"))


def write(today: dt.date) -> None:
    """me/plan.md, made again from the saved answers each time."""
    one = lambda name, rel: S.latest(name, rel)
    out = ["# My plan", "", "Written by coach.py from the saved answers. Changes made here are lost.", ""]

    def part(title, lines):
        lines = [x for x in lines if x]
        if lines:
            out.extend([f"## {title}", *lines, ""])
    part("What I'm working towards", [goal()])
    part("Why it matters to me", [f"- {r}" for r in reasons()])
    title = tidy(pictures.field("scene_title"))
    part("My picture" + (f": {title}" if title else ""), pictures.scene().split("\n"))
    part("My steps", [f"- {show(s)}" for s in steps() if not is_past(s, today)])
    part("Steps whose day has passed", [f"- {show(s)}" for s in steps() if is_past(s, today)])
    part("Steps I have finished", [f"- {x}" for x in finished()])
    part("If something gets in the way", [f"- {x['obstacle'].rstrip('.')}: {x.get('ifThen', '')}" for x in snags()])
    if _files()[-1:] == [PLAN_FILE] or steps():
        sheet = one("three_lines", PLAN_FILE)
        sheet = sheet if isinstance(sheet, dict) else {}
        part("My goal sheet", [f"- **{label}:** {tidy(sheet[k])}" for k, label in (("what", "What"), ("why", "Why"), ("how", "How")) if sheet.get(k)]
             + [f"- **Why I believe I can:** {tidy(x)}" for x in [one("can_because", PLAN_FILE)] if x])
        part("On my side", [tidy(one("helper", PLAN_FILE))])
    cue = F.as_text(one("cue_routine", "session-01/08_cue-habit.md"))
    part("My cue", [tidy(cue) + ". Then I bring up my picture and my next step." if cue else ""])
    others = [n for n in pictures.files() if n != pictures.current()]
    part("My other pictures, which I can go back to", [f"- {n}. {pictures.name(n)}" + (f" ({S.long_date(pictures.date(n))})" if pictures.date(n) else "") for n in others])
    st = S.status()[0]
    due_ = F.parse_date(st.get("next_contact"))
    if "09_close-session-1" not in (st.get("completed") or []):
        part("Next session", ['Session 1 isn\'t finished yet. Carry on any day: open this folder in your AI app and say "start".'])
    elif due_:
        part("Next session", [day_name(due_) if due_ >= today else f"Whenever you're ready. It was planned for {day_name(due_)}."])
    S.write_atomic(S.ME / "plan.md", "\n".join(out))
