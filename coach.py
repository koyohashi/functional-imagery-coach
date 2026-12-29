#!/usr/bin/env python3
"""The coach's helper. The coach (the AI app) runs this; the person never has to. Python 3.9 or later, nothing to install.

Answers are never put in a command. Write them in me/answers.json (see AGENTS.md); every command files what is there.

  next                          what to do now (run this first, every time)
  next craving                  they have a craving right now: the very short version
  next early                    they want the next session now, before its date
  pause-for-safety              they may be at risk: remember that coaching has stopped (reply to them first)
  resume --they-said-yes        after such a pause: they said they're okay and want to continue
  goodbye                       they have to leave: what to tell them
  recap                         everything saved so far, if you need it again
  save                          file the answers, check the stage is complete, move on and show the next one
  skip                          they'd rather not do this stage
  health                        does everything needed work on this computer?
  dates                         every session date

  voice key                     ask for an ElevenLabs key in a hidden window, save it and test it
  voice check | list | choose N | forget
  voice use builtin [NAME] | use script | builtin-list
  audio check                   will the words fit five minutes?
  audio make --approved         only after they said yes to the words
  audio make --credits N | show | skip
  audio keep                    the picture or plan changed, but they want to keep the recording they have
  pictures                      every goal picture they have made, with dates

  reminders use apple|iphone|calendar|none
  reminders time HH:MM|none     the daily one       reminders checkin-time HH:MM
  reminders step-time HH:MM|none   on a day that has a step in their plan
  reminders plan                show the exact list and a code
  reminders create --code CODE  only after they said yes
  reminders imported | status | stop | forget

  page open | update | skip
  tick [DAY] [--undo]           record a practice they told you about
  ready                         are reminders, audio and page all there?
"""
from __future__ import annotations

import argparse
import datetime as dt
import platform
import sys
from pathlib import Path

if sys.version_info < (3, 9):
    sys.exit("This needs Python 3.9 or later. See README.md.")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
import audio  # noqa: E402
import cravings  # noqa: E402
import fitlib as F  # noqa: E402
import health as H  # noqa: E402
import notes  # noqa: E402
import page  # noqa: E402
import pictures  # noqa: E402
import plan  # noqa: E402
import reminders  # noqa: E402
import safety  # noqa: E402
import schedule  # noqa: E402
import stages  # noqa: E402
import state as S  # noqa: E402
import voice  # noqa: E402


def now() -> dt.datetime:
    return S.now()


def test_note() -> str:
    if not S.test_mode():
        return ""
    day = f" Today is taken to be {plan.day_name(d.date())} {d.year}." if (d := S.pretend_now()) else ""
    return ("TEST MODE: reminders are only pretended. Say so whenever reminders come up. Never ask the person to change or delete the test file: "
            f"it belongs to whoever is testing.{day}\n")


OLD_NAME = "CLAUDE.md"  # what the instructions were called in older versions
OLD_START = "# FIT Coach: instructions for Claude"


def instructions_note() -> str:
    """Say where the instructions are, and put away a copy left over from an older version.

    Some apps don't load AGENTS.md by themselves, and Claude reads a CLAUDE.md in its place. Only our own old file is moved, by its
    first line, and it is kept under another name. Anyone else's file is left alone.
    """
    out = "INSTRUCTIONS: AGENTS.md in this folder. If you haven't seen it in this chat, read it now, before you answer.\n"
    old = S.ROOT / OLD_NAME
    try:
        with open(old, encoding="utf-8-sig", errors="replace") as f:
            ours = f.readline().strip() == OLD_START
    except OSError:
        return out
    if not ours:
        return out
    text = "OLD INSTRUCTIONS: CLAUDE.md here is left over from an older version. Don't follow it. Read AGENTS.md now and follow that instead, even if you have read CLAUDE.md. "
    try:
        n = next(n for n in range(1, 100) if not (S.ROOT / f"old-instructions-{n}.md").exists())
        old.rename(S.ROOT / f"old-instructions-{n}.md")
    except (OSError, StopIteration):
        return text + "It could not be moved out of the way, so tell the person, at the end, that they can delete the file CLAUDE.md in this folder.\n"
    return text + f"It has been renamed to old-instructions-{n}.md, so later chats won't pick it up. No need to mention it.\n"


def cautions() -> str:
    return x + "\n" if (x := H.lines()) else ""


def brief(stage: str, new_chat: bool = False) -> str:
    return notes.brief(stage, safety.gentle(now().date()), new_chat)


def next_step(early: bool = False) -> str:
    today = now().date()
    if not S.begun():
        return (test_note() + "NEW PERSON. Nothing has been started.\n\n" + setup_brief())
    p = S.load()
    st = S.status()[0]
    left = setting_up()
    stage = st.get("current_stage", "")
    who = test_note() + f"Name: {p.get('name') or 'not given'}\n" + cautions()
    if left:
        return who + f"SETTING UP. Still to do: {', '.join(left)}.\nDo: carry on with the stage below at \"{left[0]}\". Don't repeat what is done.\n\n" + setup_brief()
    if stage[:2] in ("01", "02", "03", "04", "05", "06", "07", "08", "09"):
        have, _ = stages.answered(stage)
        out = who + "SESSION 1.\n"
        if have or st.get("completed"):
            out += ("If this is a new chat: welcome them back, say in one sentence where you were and how long is left, and go on from there. "
                    "Don't start over.\n" + notes.recap() + "\n" + (x + "\n" if (x := plan.for_today(today)) else "") + "\n")
        return out + brief(stage, True)
    plan.write(today)
    out = who + page.practice_summary(today)
    out += ("\n" + x if (x := plan.for_today(today)) else "")
    unfinished = [n for n, (state, _) in _reports().items() if state == "failed" and n != "page"]
    if "09_close-session-1" in (st.get("completed") or []) and not st.get("last_contact") == today.isoformat():
        top = _top_up_needed()
        if top:
            out += "\nDaily reminders have run out or are about to. Say so. The list of new ones comes after this session, or now: coach.py reminders plan"
    if unfinished:
        out += f"\nNOT FINISHED: {', '.join(unfinished)}. Offer to finish it. {finishing(False)}\n\n{stages.section('09_close-session-1', 'Finishing')}"
    out += "\n\n" + notes.recap() + "\n"
    due = F.parse_date(st.get("next_contact"))
    if stage == "done" and not due:
        return out + "\nALL SESSIONS DONE. They can still practise, change reminders, or talk about how it's going.\n\n" + stages.shared("between-sessions")
    real = "12_handover" if stage == "done" else stage
    label = next((r["label"] for r in schedule.sessions(today) if r["next"]), "next session")
    if due and due > today and not early:
        return out + (f"\nNOTHING DUE. {label} is on {reminders._day(due)}, in {(due - today).days} days. Ask what they'd like: do a "
                      "minute's practice, change something, or do the session early.\n"
                      "If they want the session now: coach.py next early\n"
                      "If something changed (their cue, steps, picture, daily time), write only that in me/answers.json and run coach.py save.\n"
                      "THE STEPS NOW:\n" + plan.numbered() + "\n" + plan.HOW
                      + ("\nTHE PICTURES, all kept:\n" + "\n".join(pictures.listing()) + "\n" + pictures.HOW if pictures.files() else "")
                      + ("\n" + notes.GENTLE if safety.gentle(today) else "")
                      + "\n\n" + stages.guides(None, True) + "\n\n" + stages.shared("between-sessions"))
    return out + f"\n{'EARLY, because they asked' if due and due > today else 'DUE NOW'}: {label} (planned for {due}).\n" + brief(real, True)


def finishing(after_session: bool = True) -> str:
    """The next thing to do once a session is over: audio, then reminders, then the page."""
    if not schedule.closed():
        return ""
    if audio.report()[0] == "failed":
        try:
            fits = audio.check()
        except S.Problem as e:
            fits = str(e)
        return ("NOW THE AUDIO. " + fits + "\nIf they have seen the words and are happy with them: coach.py audio make --approved\n"
                "If they don't want a recording: coach.py audio skip")
    if after_session and (new := audio.changed()):
        return ("NOW THE AUDIO. Their practice was made before these changed:\n- " + "\n- ".join(new)
                + "\nOffer new words and a new recording. The one they have is kept, with its date, so they can go back to it.\n"
                "If they'd rather keep using the one they have: coach.py audio keep\n"
                "If they want a new one: open me/practice/practice-script.md with your file-reading tool, change only the lines that are different now, and save it with "
                "your file-writing tool. Show them the words, and after a yes: coach.py audio make --approved. The rules for the words are in method/AUDIO.md.\n"
                + notes.rehearsal())
    state = reminders.report(now())[0]
    if state == "failed" or (state == "ready" and (after_session or _top_up_needed()) and reminders.get(S.load()).get("route") == "apple"):
        try:
            text = reminders.plan(now())
            if "Nothing to add" not in text:
                return "NOW THE REMINDERS. " + text
        except S.Problem as e:
            return "NOW THE REMINDERS. " + str(e)
    if page.report()[0] == "failed" and (S.PAGE / "serve.py").exists():
        return "NOW THE PAGE. Run: coach.py page open"
    return "NOW CLOSE.\n" + ready()[0] if after_session else ""


PARTS = (("01_opening", "goal_area", "their goal"), ("03_reasons", "reasons", "their reasons"), ("04_goal-image", "scene_script", "their picture"),
         ("05_past-success", "past_success", "a time they managed it"), ("06_commitment", "commitment", "what they decided"),
         ("07_action-plan", "steps", "their steps"), ("08_cue-habit", "cue_routine", "their daily cue"))


def goodbye() -> str:
    """They have to leave: everything a short, honest goodbye needs."""
    today, st = now().date(), S.status()[0]
    kept = not notes.FILE.exists()
    plan.write(today)
    out = [test_note() + ("THEY ARE LEAVING. Everything is saved. Write one short, warm goodbye now, with no more questions. Say:" if kept else
                          "NOT ALL SAVED: me/answers.json could not be filed (see above). Write it again, then run coach.py goodbye again.")]
    have = [label for stage, field, label in PARTS if S.field(f"session-01/{stage}.md", field)]
    out.append("- What is saved: " + (", ".join(have) or "their setup choices") + ".")
    cur = notes.current()
    due = F.parse_date(st.get("next_contact"))
    if not schedule.closed():
        out.append(f"- What is left of this session. {stages.time_left(cur)} The recording, reminders and page come at the end of it.")
    elif due and due <= today and stages.answered(cur)[0]:
        out.append("- This session isn't finished. They can finish it any day.")
    on, text = reminders.standing(now())
    out.append(f"- {text}" + ("" if on else " Nothing will remind them to come back, so say that plainly."))
    out += [f"- {x}" for x in coming_up()]
    if schedule.closed() and due and due > today:
        out.append(f'- Next session: {plan.day_name(due)}. They open this folder in their AI app and say "start".')
    else:
        out.append('- How to come back: open this folder in their AI app and say "start", on any day that suits them. Don\'t give a date for a next session: '
                   "none is set until this one is finished.")
    if x := cravings.closing():
        out.append("- " + x)
    out.append("- One warm last line with something they said.")
    if x := H.lines(brief=True):
        out.append("Repeat the health line that is still open, in one sentence:\n" + x)
    return "\n".join(out)


def coming_up() -> list[str]:
    """Steps on a day ahead, and whether a reminder will come that day."""
    today, have = now().date().isoformat(), reminders.covered(now())
    ahead = [s for s in plan.steps() if s.get("date") and s["date"] >= today]
    yes, no = ("; ".join(plan.show(s) for s in ahead if (s["date"] in have) is on) for on in (True, False))
    return ([f"Coming up in their plan: {yes}. A reminder comes that day" + (" (only a pretend one)." if S.test_mode() else ".")] if yes else []) \
        + ([f"Coming up in their plan: {no}. No reminder here covers that, so suggest an alarm or a note in their calendar."] if no else [])


def then(text: str) -> str:
    more = finishing()
    return text + ("\n\n" + more if more else "")


def setup_brief() -> str:
    """Setting up is stage 00. Its answers are kept in me/progress.json, so it isn't one of the stages that S.status() counts."""
    return "\n\n".join([f"STAGE {stages.SETUP}. Everything it needs is printed here.", stages.instructions(stages.SETUP), stages.guides(stages.SETUP, False)])


def setting_up() -> list[str]:
    """What is left of setup, while the first session hasn't begun."""
    left = [s for s in S.SETUP if s not in S.load()["setup"]]
    return left if left and notes.current() == "01_opening" and not stages.answered("01_opening")[0] else []


def setup_done(today: dt.date) -> str:
    """After each answer in setup: what is left, or the check and the first stage."""
    left = [s for s in S.SETUP if s != "check" and s not in S.load()["setup"]]
    if left:
        return f"Saved. Setup still to do: {', '.join(left)}."
    text = health()
    mark("check")
    show = [x for x in text.split("\n") if x.startswith(("NO", "TEST"))]
    return "\n".join(["Setup is finished." + (" Tell them:" if show else ""), *show, "", "SESSION 1.", brief(notes.current(), True)])


def save_all(today: dt.date, stage: str | None) -> str:
    p, st = S.load(), S.status()[0]
    cur = notes.current()
    left = [s for s in S.SETUP if s not in p["setup"]]
    if left and cur == "01_opening" and not stage and (left == ["check"] or not stages.answered(cur)[0]):
        return setup_done(today)
    if not stage and cur < "09" and not stages.answered(cur)[0] and not stages.next_output(cur).exists():
        return "Saved.\n\n" + brief(cur)
    due = F.parse_date(st.get("next_contact"))
    if st.get("current_stage") == "done":
        between = st.get("status") == "done" or not S.field("handover.md", "month12_review")
    else:
        between = schedule.closed() and due and due > today and not stages.next_output(cur).exists()
    if between and not stage:  # something changed, such as the cue, the plan or the picture
        plan.write(today)
        return "Saved." + ("\nTheir steps now:\n" + plan.numbered() if plan.steps() else "") + ("" if finishing(True).startswith("NOW CLOSE") else "\n\n" + finishing(True))
    text = stages.save(stage or cur, today)
    return text + _onward(cur, text)


def _onward(was: str, text: str) -> str:
    """After a stage: the next one in Session 1, or how to finish."""
    cur = notes.current()
    if cur == was and not (cur >= "10" and text.startswith(("Saved.", "Skipped."))):  # one check-in follows another under the same name
        return ""
    if cur < "10":
        return "\n\n" + brief(cur)
    return "\n\n" + finishing()


def _top_up_needed() -> bool:
    r = reminders.get(S.load())
    if r.get("route") != "apple" or r.get("stopped") or not r.get("items"):
        return False
    ahead = [k for k, v in r["items"].items() if k.startswith("practice-") and v["when"] > now().isoformat()]
    return bool(reminders.practice_time(r)) and len(ahead) < 8


def _reports() -> dict:
    return {"reminders": reminders.report(now()), "audio": audio.report(), "page": page.report()}


def ready() -> tuple[str, int]:
    rows = _reports()
    pretend = S.test_mode() and rows["reminders"][0] == "ready"
    if pretend:
        rows["reminders"] = ("pretend", "TEST MODE: only pretended. There are NO real reminders on any device. Tell them that.")
    out = [f"{n:<10}{state:<9}{text}" for n, (state, text) in rows.items()]
    bad = [n for n, (state, _) in rows.items() if state == "failed"]
    out.append("Not finished: " + ", ".join(bad) + ". Fix it, or tell them plainly and say how to do it later." if bad
               else "The reminders are only pretend, because this is a test copy. The rest is in place." if pretend
               else "Everything they asked for is in place.")
    if schedule.closed():
        out += [x for x in [*coming_up(), cravings.closing()] if x]
    return "\n".join(out), 1 if bad else 0


def health() -> str:
    rows = [("Python", True, platform.python_version())]
    try:
        S.write_atomic(S.ROOT / "me" / ".try", "x")
        (S.ROOT / "me" / ".try").unlink()
        rows.append(("Saving in this folder", True, ""))
    except OSError:
        rows.append(("Saving in this folder", False, "Move the folder to Documents, and unzip it first if it is still a zip"))
    p = S.load()
    v = p.get("voice") or {}
    if v.get("engine") == "elevenlabs":
        try:
            rows.append(("Voice", True, f"{v['name']}, {voice.credits()['left']} credits left"))
        except S.Problem as e:
            rows.append(("Voice", False, str(e)))
    elif v.get("engine") == "builtin":
        rows.append(("Voice", platform.system() in ("Darwin", "Windows"), "this computer's own voice"))
    else:
        rows.append(("Voice", True, "written practice, no recording" if v else "not chosen yet"))
    route = (p.get("reminders") or {}).get("route")
    rows.append(("Reminders", True, {"apple": "Reminders app. The Mac will ask for permission at the end of Session 1",
                                     "iphone": "a message to paste on the iPhone, at the end of Session 1",
                                     "calendar": "a calendar file, at the end of Session 1", "none": "none"}.get(route, "not chosen yet")))
    rows.append(("Goal page", (S.PAGE / "serve.py").exists(), "" if (S.PAGE / "serve.py").exists() else page.NOT_HERE))
    out = [f"{'ok ' if ok else 'NO '} {n}{': ' + t if t else ''}" for n, ok, t in rows]
    if S.test_mode() and route != "none":
        out.append("TEST MODE is on: reminders are only pretended.")
    return "\n".join(out)


def dates() -> str:
    today = now().date()
    rows = [f"{reminders._day(r['date']):<17}{r['label']:<18}{'done' if r['done'] else 'next' if r['next'] else ''}".rstrip()
            for r in schedule.sessions(today)]
    return ("" if schedule.closed() else "If Session 1 finishes today:\n") + "\n".join(rows)


def mark(step: str) -> None:
    p = S.load()
    p["setup"][step] = "done"
    S.save(p)


def with_page(text: str) -> str:
    """Refresh the page after a change, without letting a page problem hide the result."""
    try:
        page.sync(now().date())
    except (S.Problem, OSError) as e:
        text += f"\n(The page could not be updated: {e})"
    return text


def run(a: list[str]) -> tuple[str, int]:
    today = now().date()
    cmd, rest = (a[0] if a else "help"), a[1:]
    sub = rest[0] if rest else ""
    if cmd in ("help", "-h", "--help"):
        return __doc__.strip(), 0
    if cmd == "pause-for-safety":  # before anything that could fail; whatever else was typed is ignored and not kept
        return safety.pause(now()), 0
    said: list = []
    if safety.paused():
        if cmd == "resume":
            head = safety.resume(rest, today)
            text, code = run(["next"])
            return head + "\n\n" + text, code
        if cmd == "next":
            return safety.message(now()), 0
        if (cmd, *rest[:1]) not in safety.ALLOWED:
            raise S.Problem("Nothing was saved, and nothing has moved on.\n" + safety.message(now()))
        if cmd == "page":
            return page.open_page(today, browser="--no-browser" not in rest), 0
    elif cmd not in ("begin", "help"):
        try:
            if S.begun():
                audio.adopt(today)
                notes.tidy_early()
            said = notes.absorb(today)
            if S.begun() and stages.left_out(notes.current()):
                stages.pass_over(notes.current(), today)
        except S.Problem as e:
            if cmd == "save":
                raise
            said = [str(e)]
    if cmd == "resume":
        return "\n".join(said + ["Coaching is not paused.", next_step()]), 0
    try:
        text, code = _run(cmd, rest, sub, today)
    except S.Problem as e:
        raise S.Problem("\n".join(said + [str(e)]))  # such as the steps for a voice they just chose
    if S.begun():
        audio.keep_words(today)
    return "\n".join(said + [text]), code


def _run(cmd: str, rest: list[str], sub: str, today: dt.date) -> tuple[str, int]:
    if cmd == "next" and rest == ["craving"]:
        return cravings.now(safety.gentle(today)), 0
    if cmd == "next" and rest in ([], ["early"]):
        return instructions_note() + next_step(bool(rest)), 0
    if cmd == "health":
        text = health()
        if S.begun():
            mark("check")
        return text, 0
    if cmd == "begin":
        S.begin(today)
        mark("welcome")
        return "Started. Everything they say is kept in the me folder.", 0
    if not S.begun():
        raise S.Problem("Nothing has been started yet, or me/answers.json was not written. Run: coach.py next")
    if cmd == "save" and len(rest) <= 1:
        return with_page(save_all(today, None if sub == stages.SETUP else sub or None)), 0
    if cmd == "goodbye":
        return with_page(goodbye()), 0
    if cmd == "recap":
        return cautions() + notes.recap(), 0
    if cmd == "pictures":
        return pictures.show(), 0
    if cmd == "skip" and rest in ([], [stages.SETUP]) and setting_up():  # the rest of setup, not the first stage
        notes.leave_setup()
        return with_page(setup_done(today)), 0
    if cmd == "skip" and len(rest) <= 1:
        cur = notes.current()
        text = stages.skip(sub or cur, today)
        return with_page(text + _onward(cur, text)), 0
    if cmd == "dates":
        return dates(), 0
    if cmd == "ready":
        return ready()
    if cmd == "tick":
        ap = argparse.ArgumentParser(prog="coach.py tick")
        ap.add_argument("day", nargs="?", default=today.isoformat())
        ap.add_argument("--undo", action="store_true")
        o = ap.parse_args(rest)
        return with_page(page.tick(o.day, None, not o.undo, today)), 0
    if cmd == "voice":
        table = {"key": voice.key_command, "check": voice.check, "list": voice.list_command, "forget": voice.forget,
                 "builtin-list": lambda: "\n".join(voice.builtin_voices()) or "None found."}
        if sub in table and len(rest) == 1:
            return table[sub](), 0
        if sub == "choose" and len(rest) == 2 and rest[1].isdigit():
            text = voice.choose(int(rest[1]))
            mark("voice")
            return text + ("\n" + setup_done(today) if notes.current() == "01_opening" and "reminders" not in S.load()["setup"] else ""), 0
        if sub == "use" and len(rest) in (2, 3) and rest[1] in ("builtin", "script"):
            text = voice.use(rest[1], rest[2] if len(rest) == 3 else None)
            mark("voice")
            return text, 0
    if cmd == "audio":
        if sub == "make" and (rest[1:] in ([], ["--approved"]) or (len(rest) == 3 and rest[1] == "--credits" and rest[2].isdigit())):
            return then(with_page(audio.make(int(rest[2]) if len(rest) == 3 else None, "--approved" in rest, today))), 0
        table = {"check": audio.check, "approve": audio.approve, "show": audio.show, "skip": lambda: then(audio.skip()),
                 "keep": lambda: then(audio.keep())}
        if sub in table and len(rest) == 1:
            return table[sub](), 0
    if cmd == "reminders":
        if sub == "use" and len(rest) == 2:
            text = reminders.use(rest[1])
            mark("reminders")
            return text, 0
        if sub in ("time", "checkin-time", "step-time") and len(rest) == 2:
            return with_page(reminders.set_time("practice" if sub == "time" else sub[:-5], rest[1])), 0
        if sub == "create" and len(rest) == 3 and rest[1] == "--code":
            return then(with_page(reminders.create(now(), rest[2]))), 0
        table = {"plan": lambda: reminders.plan(now()), "status": lambda: reminders.show_status(now()), "stop": lambda: with_page(reminders.stop()),
                 "imported": lambda: then(with_page(reminders.imported())), "forget": reminders.forget}
        if sub in table and len(rest) == 1:
            return table[sub](), 0
    if cmd == "page":
        if sub == "open" and rest[1:] in ([], ["--no-browser"]):
            return page.open_page(today, browser=len(rest) == 1) + "\n\n" + ready()[0], 0
        if sub == "update":
            return page.sync(today), 0
        if sub == "skip":
            return then(page.skip()), 0
    raise S.Problem("That command isn't right. Run coach.py help to see them all.")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        text, code = run(sys.argv[1:])
        print(text)
        return code
    except S.Problem as e:
        print(e)
        return 1
    except OSError as e:
        print(f"Something could not be read or saved ({e.strerror}). Check that the folder is unzipped and not read-only.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
