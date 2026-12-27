#!/usr/bin/env python3
"""Turn JSON into data.js, safely. Python standard library only.

  python3 write_data.py goal.json     read a file
  python3 write_data.py < goal.json   read standard input
  python3 write_data.py --show        print what data.js holds now, as JSON

It checks every value, sets updatedAt itself, and replaces data.js in one move. If anything is
wrong it says what, changes nothing, and exits with status 2.
"""
import json
import math
import os
import re
import sys
import tempfile
import time
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(HERE, "data.js")
PREFIX = "window.GOAL_DATA = "
EMPTY = PREFIX + '{"version": 1};\n'  # what the page gets before data.js exists
AUDIO_TYPES = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac", ".wav": "audio/wav",
               ".ogg": "audio/ogg", ".opus": "audio/ogg", ".flac": "audio/flac"}


class BadData(ValueError):
    pass


def text(value, where):
    if not isinstance(value, str):
        raise BadData("%s must be text" % where)
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise BadData("%s has a broken character" % where)
    return value


def flag(value, where):
    if not isinstance(value, bool):
        raise BadData("%s must be true or false" % where)
    return value


def day(value, where):
    value = text(value, where)
    try:
        if not re.match(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z", value):
            raise ValueError
        date(*map(int, value.split("-")))
    except ValueError:
        raise BadData("%s must be a real date like 2026-01-31" % where)
    return value


def clock(value, where):
    if not re.match(r"([01][0-9]|2[0-3]):[0-5][0-9]\Z", text(value, where)):
        raise BadData("%s must be a 24-hour time like 07:30" % where)
    return value


def score(top):
    def check(value, where):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= top:
            raise BadData("%s must be a number from 0 to %d" % (where, top))
        return value
    return check


def audio_path(value, where):
    """A path inside this folder, or inside the folder one level up ("../audio/x.mp3")."""
    value = text(value, where)
    rest = value[3:] if value.startswith("../") else value
    if not rest or re.search(r"[\\:?#\x00-\x1f]", value) or any(p in ("", "..") for p in rest.split("/")):
        raise BadData("%s must be a relative path with forward slashes, at most one folder up" % where)
    if os.path.splitext(value)[1].lower() not in AUDIO_TYPES:
        raise BadData("%s must end in one of: %s" % (where, " ".join(AUDIO_TYPES)))
    return value


def shape(fields, required=()):
    def check(value, where):
        if not isinstance(value, dict):
            raise BadData("%s must be an object" % (where or "the data"))
        name = lambda k: "%s.%s" % (where, k) if where else k
        unknown = [k for k in value if k not in fields]
        if unknown:
            raise BadData("unknown field: %s" % name(unknown[0]))
        # null means "not known yet", the same as leaving the field out
        out = {k: check_one(value[k], name(k)) for k, check_one in fields.items() if value.get(k) is not None}
        for k in required:
            if k not in out:
                raise BadData("%s is missing" % name(k))
        return out
    return check


def many(check_one):
    def check(value, where):
        if not isinstance(value, list):
            raise BadData("%s must be a list" % where)
        return [check_one(v, "%s[%d]" % (where, i)) for i, v in enumerate(value)]
    return check


check_data = shape({
    "version": score(1),
    "updatedAt": text,
    "today": day,  # only while a developer is testing with a pretend date
    "name": text,
    "goal": text,
    "reasons": many(text),
    "goalImage": shape({"text": text, "senses": many(text)}),
    # nextStep, when, obstacle and ifThen are the older, single-step form. The lists win where both are given.
    "plan": shape({"nextStep": text, "when": text, "obstacle": text, "ifThen": text,
                   "steps": many(shape({"what": text, "when": text, "date": day}, ["what"])),
                   "obstacles": many(shape({"obstacle": text, "ifThen": text}, ["obstacle"]))}),
    "cue": shape({"text": text, "time": text}),  # time is the older place for reminder.time
    "reminder": shape({"time": clock, "until": day, "pretend": flag}, ["time"]),
    "ratings": many(shape({"date": day, "importance": score(100), "confidence": score(100), "confidenceAbout": text, "vividness": score(10)}, ["date"])),
    "checkins": many(shape({"date": day, "label": text, "done": flag}, ["date"])),
    "practice": many(shape({"date": day, "done": flag, "note": text}, ["date"])),
    "audio": shape({"file": audio_path, "title": text}),
})


def to_js(data, now=None):
    data = check_data(data, "")
    if data.get("version", 1) != 1:
        raise BadData("version must be 1")
    data["version"] = 1
    data["updatedAt"] = (now or datetime.now(timezone.utc)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    body = json.dumps(data, ensure_ascii=True, allow_nan=False, indent=2)
    # In JSON these three only ever appear inside text, where \u003c means the same as "<".
    for char in "<>&":
        body = body.replace(char, "\\u%04x" % ord(char))
    return PREFIX + body + ";\n"


def read_js(path=DATA_FILE):
    """The data in a data.js that this script wrote. No file yet means no data yet."""
    try:
        with open(path, encoding="utf-8") as f:
            source = f.read().strip()
    except FileNotFoundError:
        source = EMPTY.strip()
    if not source.startswith(PREFIX):
        raise BadData("data.js was not written by write_data.py")
    data = json.loads(source[len(PREFIX):].rstrip(";"))
    if not isinstance(data, dict):
        raise BadData("data.js does not hold an object")
    return data


def write_atomic(path, content):
    """Write beside the file, then swap it in, so a reader never sees half a file."""
    fd, temp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        for attempt in range(10):
            try:
                os.replace(temp, path)
                return
            except PermissionError:  # Windows, while another program has the file open
                if attempt == 9:
                    raise
                time.sleep(0.05)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def main(args):
    try:
        if args == ["--show"]:
            print(json.dumps(read_js(), indent=2, ensure_ascii=True))
            return 0
        if len(args) > 1 or (args and args[0].startswith("-") and args[0] != "-"):
            print(__doc__)
            return 2
        if args and args[0] != "-":
            with open(args[0], "rb") as f:
                raw = f.read()
        else:
            raw = sys.stdin.buffer.read()
        data = json.loads(raw.decode("utf-8-sig"))
        output = to_js(data)
        write_atomic(DATA_FILE, output)
    except (ValueError, OSError, RecursionError) as e:
        print("Nothing was changed. %s" % e, file=sys.stderr)
        return 2
    audio = (data.get("audio") or {}).get("file")
    if audio and not os.path.isfile(os.path.join(HERE, audio)):
        print("Saved, but the audio file is not there yet: %s" % audio, file=sys.stderr)
    print("Saved data.js")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
