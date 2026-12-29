"""Check a stage's notes against its instructions, then move on. Standard library only."""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import cravings
import fitlib as F
import health
import plan
import state as S

STAGES = F.ROOT / "method" / "stages"
SETUP = "00_setup"


def contract(stage: str) -> dict:
    p = STAGES / stage / "CONTEXT.md"
    if not re.fullmatch(r"\d\d_[a-z0-9-]+", stage) or not p.exists():
        raise S.Problem(f"There is no stage called {stage}. The stages are: "
                        + ", ".join(sorted(d.name for d in STAGES.iterdir() if d.is_dir())))
    return F.read_md(p)[0]


def instructions(stage: str) -> str:
    return F.read_md(STAGES / stage / "CONTEXT.md")[1].strip()


def section(stage: str, title: str) -> str:
    """One "## " part of a stage's instructions."""
    return next(x for x in re.split(r"(?m)^(?=## )", instructions(stage)) if x.startswith(f"## {title}")).strip()


def reference(stage: str, name: str) -> str:
    return (STAGES / stage / "references" / f"{name}.md").read_text(encoding="utf-8").strip()


def shared(name: str) -> str:
    return f"--- GUIDE: {name} ---\n" + (F.ROOT / "method" / "shared" / f"{name}.md").read_text(encoding="utf-8").strip()


def guides(stage: str | None, new_chat: bool) -> str:
    """The guides a stage needs, printed, so nobody has to open them. A new chat also gets the style and the boundaries."""
    want = (["coaching-style", "boundaries"] if new_chat else []) + ([str(x) for x in contract(stage).get("guides") or []] if stage else ["imagery-prompts: The daily minute"])
    out = []
    for item in want:
        name, _, section = item.partition(": ")
        if name == "cravings" and not cravings.show_guide(stage):
            continue
        path = next(p for p in (F.ROOT / "method" / "shared" / f"{name}.md", F.ROOT / "method" / f"{name}.md",
                                F.ROOT / "method" / "templates" / f"{name}.md", F.ROOT / cravings.GUIDE if name == "cravings" else STAGES / (stage or "") / "references" / f"{name}.md") if p.exists())
        text = path.read_text(encoding="utf-8").split("\n**Sources, checked")[0].strip()
        if section:
            text = next(x for x in re.split(r"(?m)^(?=## )", text) if x.startswith(f"## {section}")).strip()
        out.append(f"--- GUIDE: {name} ---\n{text}")
    return "\n\n".join(["GUIDES, in full. Don't open these files."] + out) if out else ""


def short_route() -> bool:
    return S.load().get("route") == "short"


def required(c: dict) -> list[str]:
    """What must be answered before moving on. The short route needs less."""
    need = list(c["short"] if short_route() and isinstance(c.get("short"), list) else c.get("requires") or [])
    if "goal_step" in need and health.must_wait():
        need.remove("goal_step")  # talking to a doctor comes first
    return need


def fields(c: dict) -> list[str]:
    return list(c.get("requires") or []) + list(c.get("optional") or [])


def left_out(stage: str) -> bool:
    return short_route() and contract(stage).get("short") == "skip"


# Rough minutes for each stage of Session 1: the whole one, and the short route. 09 includes the audio, reminders and page.
MINUTES = {"01": (6, 3), "02": (6, 0), "03": (7, 3), "04": (10, 6), "05": (5, 0), "06": (7, 3), "07": (8, 4), "08": (5, 3), "09": (8, 8)}


def time_left(stage: str) -> str:
    if stage[:2] not in MINUTES:
        return ""
    total = lambda i, end="99": max(5, 5 * round(sum(v[i] for k, v in MINUTES.items() if stage[:2] <= k < end) / 5))
    full, short = total(0), total(1)
    if short_route():
        return (f"SHORT ROUTE. About {short} minutes left with the recording, reminders and page"
                + (f", or about {total(1, '09')} to a good place to stop before those." if stage < "09" else "."))
    return f"About {full} minutes left" + (f", or {short} on the short route." if short < full else ".")


def output_path(c: dict) -> Path:
    """The file a stage writes. For check-ins, the newest one there is, or number 1."""
    writes = c["writes"]
    if "{n}" not in writes:
        return S.ME / writes
    found = sorted((int(m.group(1)), p) for p in (S.ME / "boosters").glob("booster-*.md")
                   for m in [re.fullmatch(r"booster-(\d+)\.md", p.name)] if m)
    return found[-1][1] if found else S.ME / writes.replace("{n}", "01")


def next_output(stage: str) -> Path:
    """Where to write now: for check-ins, a new number once the last one is saved."""
    c = contract(stage)
    p = output_path(c)
    if "{n}" in c["writes"] and p.exists() and f"{stage}:{p.name}" in (S.status()[0].get("completed") or []):
        n = int(re.search(r"(\d+)", p.name).group(1)) + 1
        return p.with_name(f"booster-{n:02d}.md")
    return p


def validate(field: str, value, rule: str, later: bool = False) -> str | None:
    """later: in Session 2 and after, when a plan can also become empty."""
    kind, _, arg = rule.partition(":")
    if kind == "int":
        lo, hi = (int(x) for x in arg.split("-"))
        if not isinstance(value, int) or isinstance(value, bool):
            return f"{field} must be a whole number from {lo} to {hi}"
        if not lo <= value <= hi:
            return f"{field} is {value}, but must be from {lo} to {hi}"
    elif kind == "enum" and str(value) not in arg.split("|"):
        return f"{field} is {value!r}, but must be one of {arg.replace('|', ', ')}"
    elif kind == "list":
        value = F.as_items(field, value)
        if value == "none":
            return None if later else f"{field} is none. If they have none, list {field} under no_answer instead"
        lo, hi = (int(x) for x in arg.split("-"))
        n = len([x for x in value if not (isinstance(x, dict) and x.get("done"))]) if field == "steps" and later else len(value)
        if n > hi or len(value) < lo:
            return f"{field} has {n} items, but needs {lo} to {hi}. Ask them which ones matter most. Never join two or leave one out without asking"
        want = {"steps": ("what", "when"), "obstacles": ("obstacle", "solution")}.get(field)
        for n, x in enumerate(value, 1):
            if not want:
                continue
            where = f'{field}, item {n} ("{F.as_text(x.get(want[0])) or F.as_text(x)}")'
            if "done" in x and not isinstance(x["done"], bool):
                return f"{where}: done must be true or false"
            also = ("date", "done") if field == "steps" else ("date", "craving", "slipped")
            extra = [k for k in x if k not in want + also]
            if extra:
                return f"{where} has {', '.join(extra)}, which would not be shown. Put those words in {want[0]}{' or when' if field == 'steps' else ''}, and use only {', '.join(want + also)}"
            if F.is_empty(x.get(want[0])):
                return f'{where} has no {want[0]}. Write it like {{"{want[0]}": "...", "{want[1]}": "..."}}'
            if field == "obstacles" and F.is_empty(x.get("solution")):
                return f"{where} has no solution. Ask what they'd do if it happens, and add it as solution"
            if field == "obstacles" and not isinstance(x.get("craving", False), bool):
                return f"{where}: craving must be true or false"
            for k in ("date", "slipped") if field == "obstacles" else ():
                if not F.is_empty(x.get(k)) and F.parse_date(x[k]) is None:
                    return f"{where}: {k} must be a real date like 2026-01-31"
            if field == "steps" and not x.get("done"):
                if F.is_empty(x.get("when")) and F.is_empty(x.get("date")):
                    return (f'{where} has no when. Ask when, and add when for something that repeats, like "Tuesdays at 17:30", or date for something they do once, '
                            "like 2026-01-31")
                wrong = plan.check_when(x)
                if wrong:
                    return f"{where}: {wrong}"
    elif kind == "keys":
        if not isinstance(value, dict):
            return f"{field} must have the parts {arg.replace('|', ', ')}"
        gone = [k for k in arg.split("|") if F.is_empty(value.get(k))]
        if gone:
            return f"{field} is missing {', '.join(gone)}"
    elif kind == "bool":
        if not isinstance(value, bool):
            return f"{field} must be true or false"
        if arg == "true" and value is not True:
            return f"{field} must be true"
    elif kind == "date" and F.parse_date(value) is None:
        return f"{field} must be a date like 2026-01-31"
    elif kind == "time" and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(value)):
        return f'{field} must be a 24-hour time in quotes, like "07:30"'
    return None


def check(stage: str) -> tuple[list[str], dict, Path]:
    c = contract(stage)
    p = next_output(stage)
    later = stage >= "10"
    if not p.exists():
        return ["nothing from this stage has been saved yet. It needs: " + ", ".join(required(c))], {}, p
    try:
        out = F.read_md(p)[0]
    except ValueError as e:
        return [f"the block at the top of {S.show_path(p)} can't be read ({e}). Text with a colon needs quotes"], {}, p
    errors = []
    if out.get("stage") not in (None, "", stage):
        errors.append(f"the file says stage {out.get('stage')}, but this is {stage}")
    if not F.is_empty(out.get("date")) and F.parse_date(out.get("date")) is None:
        errors.append("date must look like 2026-01-31")
    left = out.get("no_answer") or []  # things they skipped: left out, never made up
    left = {str(x) for x in left} if isinstance(left, list) else {str(left)}
    for f in required(c):
        if F.is_empty(out.get(f)) and f not in left:
            errors.append(f"missing {f}")
    for f, rule in (c.get("validate") or {}).items():
        if not F.is_empty(out.get(f)):
            e = validate(f, out[f], str(rule), later)
            if e:
                errors.append(e)
    if "obstacles" in fields(c) and not F.is_empty(out.get("obstacles")) and (unsure := cravings.unmarked()):
        errors.append('obstacles: which ones are for a craving or an urge? Write the list again with "craving": true or false on each. Not clear yet for: ' + "; ".join(unsure))
    if out.get("top_reason") and isinstance(out.get("reasons"), list):
        top = plan.norm(F.as_text(out["top_reason"]))
        said = [plan.norm(F.as_text(x)) for x in out["reasons"]]
        if not any(top == x or f" {top} " in f" {x} " or f" {x} " in f" {top} " for x in said):
            errors.append("top_reason must be one of the reasons, word for word, so it isn't listed twice")
    if out.get("goal_step") and "steps" in fields(c):
        items = F.as_items("steps", out.get("steps"))
        items = [] if items == "none" else items or plan.steps()
        if not plan.match(out["goal_step"], items):
            errors.append(f'goal_step is "{F.as_text(out["goal_step"])}", but it must be one of the steps: the one that does the goal itself. Save goal_step as its number:\n'
                          + plan.numbered([plan._step(x) for x in items if isinstance(x, dict) and not F.is_empty(x.get("what")) and not x.get("done")]))
    if "steps" in fields(c) and later:
        errors += plan.unclear(out, p.relative_to(S.ME).as_posix(), left)
    for extra in c.get("also_writes") or []:
        q = S.ME / extra
        if "practice_script" in left and extra.startswith("practice/"):
            continue
        if not q.exists():
            errors.append(f"missing me/{extra}")
        elif "{{" in q.read_text(encoding="utf-8"):
            errors.append(f"me/{extra} still has unfilled {{{{ }}}} parts")
    return errors, out, p


def answered(stage: str) -> tuple[list[str], list[str]]:
    """What is already saved for this stage and what is still missing, to pick up mid-stage."""
    c = contract(stage)
    p = next_output(stage)
    if not p.exists():
        return [], required(c)
    try:
        out = F.read_md(p)[0]
    except ValueError:
        return [], required(c)
    names = list(c.get("requires") or []) + list(c.get("optional") or [])
    left = out.get("no_answer") if isinstance(out.get("no_answer"), list) else []
    return ([f for f in names if not F.is_empty(out.get(f))],
            [f for f in required(c) if F.is_empty(out.get(f)) and f not in left])


def _condition(cond: str, out: dict, env: dict) -> bool:
    m = re.fullmatch(r"\s*([A-Za-z_]+)\s*(>=|=)\s*(\S+)\s*", cond)
    if not m:
        raise ValueError(f"bad next_if: {cond!r}")
    name, op, want = m.groups()
    have = env.get(name, out.get(name))
    if op == "=":
        return str(have) == want
    return have is not None and int(have) >= int(want)


def _advance(stage: str, out: dict, entry: str, day: dt.date, skipped: bool) -> str:
    st, body = S.status()
    if stage == "09_close-session-1":  # Session 1 may have taken several days: day 0 is the day it ended
        st["start_date"] = day.isoformat()
    st["last_contact"] = day.isoformat()
    done = list(st.get("completed") or [])
    if entry not in done:
        done.append(entry)
    st["completed"] = done
    if skipped:
        st["skipped"] = list(st.get("skipped") or []) + [stage]
    c = contract(stage)
    nxt = c.get("next")
    env = {"next_day": F.next_contact_day(dict(st, current_stage=stage))}
    for rule in c.get("next_if") or []:
        cond, _, target = rule.partition("->")
        if _condition(cond, out, env):
            nxt = target.strip()
            break
    if skipped and stage == "06_commitment":
        nxt = "08_cue-habit"  # nobody gets a plan they didn't choose
    st["current_stage"] = nxt
    if nxt == "done":
        st["status"] = "done" if not F.is_empty(out.get("month12_review")) else "on their own"
    nd = F.next_contact_day(st)
    st["next_contact"] = F.date_for_day(st, nd).isoformat() if nd else ""  # no date until Session 1 is finished
    S.save_status(st, body)
    return nxt


def save(stage: str, today: dt.date) -> str:
    """Check a stage and move on. Returns a line to show."""
    st, body = S.status()
    if stage == st.get("current_stage") and left_out(stage):
        return pass_over(stage, today)
    if stage == "09_close-session-1":
        _close_notes(today)
    errors, out, p = check(stage)
    if errors:
        raise S.Problem(f"What they said is kept. {stage} isn't finished:\n- " + "\n- ".join(errors)
                        + "\nWhat to do: ask for what is missing, write only that in me/answers.json (or list it under no_answer if they'd rather not say), "
                          "then run coach.py save again. This message says all there is to know: no need to look in any file.")
    day = F.parse_date(out.get("date")) or today
    if day > today:
        raise S.Problem(f"The date in {S.show_path(p)} is in the future ({day}). Today is {today}.")
    if stage == "12_handover" and st.get("current_stage") == "done":
        if F.is_empty(out.get("month12_review")):
            return "Saved. Add month12_review after the one-year review."
        st.update(status="done", next_contact="", last_contact=today.isoformat())
        S.save_status(st, body)
        return "Saved. The one-year review is done, and that was the last session."
    if st.get("current_stage") != stage:
        return f"The notes are fine. The next stage is still {st.get('current_stage')}."
    entry = stage if "{n}" not in contract(stage)["writes"] else f"{stage}:{p.name}"
    nxt = _advance(stage, out, entry, day, False)
    plan.write(today)
    return pass_over(nxt, today) if nxt != "done" and left_out(nxt) else f"Saved. Next: {nxt}"


def pass_over(stage: str, today: dt.date) -> str:
    """The short route leaves this stage out."""
    nxt = _advance(stage, {}, stage, today, True)
    return f"Saved. Next: {nxt}"


def _close_notes(today: dt.date) -> None:
    """The last stage of Session 1 only wraps up, so its notes write themselves."""
    p = output_path(contract("09_close-session-1"))
    out, body = F.read_md(p) if p.exists() else ({"stage": "09_close-session-1"}, "# Notes\n")
    out["date"] = today.isoformat()  # day 0 is the day it ends
    if (S.ME / "practice" / "practice-script.md").exists():
        out["practice_script"] = True
    out["next_contact"] = (today + dt.timedelta(days=7)).isoformat()
    S.write_atomic(p, "---\n" + F.dump_yaml(out) + "---\n" + body)


def skip(stage: str, today: dt.date) -> str:
    """The person would rather not do this stage. Keep what they said and move on."""
    st, _ = S.status()
    if st.get("current_stage") != stage:
        raise S.Problem(f"The current stage is {st.get('current_stage')}, not {stage}.")
    if stage == "09_close-session-1":
        raise S.Problem("The last stage only wraps up, so save it with what you have and list the rest under no_answer.")
    c = contract(stage)
    p = next_output(stage)
    if not p.exists():
        S.write_atomic(p, f"---\nstage: {stage}\ndate: {today.isoformat()}\nskipped: true\n---\n")
    entry = stage if "{n}" not in c["writes"] else f"{stage}:{p.name}"
    nxt = _advance(stage, {}, entry, today, True)
    if nxt != "done" and left_out(nxt):
        nxt = pass_over(nxt, today).rsplit(" ", 1)[1]
    return f"Skipped. Next: {nxt}"
