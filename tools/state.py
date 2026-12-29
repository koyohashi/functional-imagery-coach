"""Where things are kept, and the small file that remembers setup. Standard library only.

me/                 the person's own record (never shared)
me/pictures/        goal pictures after the first one
me/between/         what they changed between sessions, one file a day
me/progress.json    setup choices, reminders made, audio made
me/status.md        which stage comes next
private/            the ElevenLabs key, if there is one (never shared, never read into the chat)
"""
from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
from pathlib import Path

import fitlib as F

ROOT = F.ROOT
ME = ROOT / "me"
PRIVATE = ROOT / "private"
AUDIO_DIR = ROOT / "my-audio"
PAGE = ROOT / "my-goal"
STATUS = ME / "status.md"
PROGRESS = ME / "progress.json"
BETWEEN = ME / "between"
SETUP = ["welcome", "name", "voice", "reminders", "check"]


class Problem(Exception):
    """Something the person or the coach can fix. The text is shown as it is."""


def test_mode() -> bool:
    """With a file called TEST-MODE in the folder, reminders are only pretended."""
    return (ROOT / "TEST-MODE").exists() or os.environ.get("FIT_COACH_TEST_MODE") == "1"


def pretend_now() -> dt.datetime | None:
    """For developers only: FIT_COACH_TODAY=2027-01-31 (or 2027-01-31T09:00) works only beside a real TEST-MODE file."""
    v = os.environ.get("FIT_COACH_TODAY")
    if not v or not (ROOT / "TEST-MODE").exists():
        return None
    try:
        return dt.datetime.fromisoformat(v) if "T" in v else dt.datetime.combine(dt.date.fromisoformat(v), dt.datetime.now().time())
    except ValueError:
        raise Problem("FIT_COACH_TODAY must be like 2027-01-31 or 2027-01-31T09:00.")


def now() -> dt.datetime:
    """The one clock. Everything about dates starts here."""
    return pretend_now() or dt.datetime.now()


def write_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def begun() -> bool:
    return STATUS.exists()


def load() -> dict:
    if not PROGRESS.exists():
        return {"version": 1, "setup": {}}
    try:
        data = json.loads(PROGRESS.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError
    except ValueError:
        raise Problem("me/progress.json can't be read. Nothing was changed. The session notes in me/ are separate files "
                      "and are still safe. Rename progress.json to progress-old.json, then go through setup again.")
    data.setdefault("setup", {})
    return data


def save(data: dict) -> None:
    write_atomic(PROGRESS, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def status() -> tuple[dict, str]:
    if not begun():
        raise Problem("Nothing has been started yet. Run: coach.py begin")
    return F.read_md(STATUS)


def save_status(data: dict, body: str) -> None:
    write_atomic(STATUS, "---\n" + F.dump_yaml(data) + "---\n" + body)


def begin(today: dt.date) -> None:
    if begun():
        raise Problem("This copy already belongs to someone and has a session in it. Run: coach.py next")
    for d in ("session-01", "session-02", "boosters", "practice"):
        (ME / d).mkdir(parents=True, exist_ok=True)
    save(dict(load(), begun=today.isoformat()))
    save_status({"start_date": today.isoformat(), "current_stage": "01_opening", "status": "active",
                 "next_contact": "", "last_contact": "", "completed": [], "skipped": []},
                "# Status\n\nWritten by coach.py. Don't edit it by hand.\n")


def field(stage_file: str, name: str):
    """One saved answer, or None."""
    p = ME / stage_file
    if not p.exists():
        return None
    try:
        v = F.read_md(p)[0].get(name)
    except (ValueError, OSError):
        return None
    return None if F.is_empty(v) else v


def later_files() -> list[Path]:
    """Session 2, the check-ins, and what they changed between sessions, oldest first."""
    s2 = ME / "session-02" / "10_session-2.md"
    sessions = ([s2] if s2.exists() else []) + (sorted((ME / "boosters").glob("booster-*.md")) if (ME / "boosters").exists() else [])
    rows, day = [], ""
    for n, p in enumerate(sessions):
        day = max(day, str(field(str(p.relative_to(ME)), "date") or ""))  # sessions stay in their own order, whatever a date says
        rows.append((day, 1, n, p))
    if BETWEEN.exists():  # on the same day, a change made before the session comes first. One made after it goes into the session's own file
        rows += [(p.stem, 0, n, p) for n, p in enumerate(sorted(BETWEEN.glob("*.md")))]
    return [r[3] for r in sorted(rows, key=lambda r: r[:3])]


def is_finished(p: Path) -> bool:
    """Was that session completed? A change between sessions always counts."""
    done = [str(x) for x in status()[0].get("completed") or []]
    return p.parent == BETWEEN or p.stem in done or f"11_booster:{p.name}" in done


def long_date(d) -> str:
    d = F.parse_date(d)
    return f"{d:%A} {d.day} {d:%B} {d.year}" if d else "an unknown day"


def latest(name: str, first_file: str):
    """The newest answer for something that can change later, like the cue."""
    for p in reversed(later_files()):
        v = field(str(p.relative_to(ME)), name)
        if v is not None:
            return v
    return field(first_file, name)


def show_path(p: Path) -> str:
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return str(p)
