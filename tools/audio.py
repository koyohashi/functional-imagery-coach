"""Turn the practice script into one five-minute recording. Standard library only, no extra programs.

Each line is spoken on its own and kept in my-audio/lines, so changing one line only makes that line again.
The pauses are then stretched or squeezed together so the whole thing lasts five minutes.
"""
from __future__ import annotations

import array
import datetime as dt
import hashlib
import json
import math
import os
import platform
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import fitlib as F
import pictures
import plan
import state as S
import voice as V

RATE = 22050
TARGET = 300.0
LEAD = 0.5
MIN_PAUSE, MAX_PAUSE = 2.0, 15.0
SCRIPT = S.ME / "practice" / "practice-script.md"
EARLIER = S.ME / "practice" / "earlier"  # the words of every recording and picture, with dates
LINES = S.AUDIO_DIR / "lines"
LEDGER = S.AUDIO_DIR / "lines" / "spent.json"
NAME = "five-minute-practice"
SETTINGS = {"stability": 0.7, "similarity_boost": 0.5, "style": 0, "speed": 0.7}


# ---------------------------------------------------------------- the script

def parse(text: str) -> tuple[list[str], list[dict]]:
    text = re.sub(r"\A---\n.*?\n---\n", "", text.replace("\r\n", "\n"), flags=re.S)
    sections, lines, bad = [], [], []
    for n, raw in enumerate(text.split("\n"), 1):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#"):
            if s.startswith("## "):
                sections.append(re.sub(r"\s*\(\d+:\d\d\)$", "", s[3:]))
            continue
        m = re.fullmatch(r"(.+?)\s*\[pause (\d+(?:\.\d+)?)\]", s)
        if not m or not sections or "{{" in s or re.search(r"[\[\]<>]", m.group(1)):
            bad.append(f"line {n}: {s[:60]}")
            continue
        lines.append({"text": m.group(1), "pause": float(m.group(2))})
    if bad:
        raise S.Problem("Every spoken line needs a section above it, no {{ }} or other brackets, and must end like [pause 5]. "
                        "Fix:\n- " + "\n- ".join(bad))
    if not lines:
        raise S.Problem("The script has no spoken lines.")
    return sections, lines


def fit_pauses(planned: list[float], spoken: list[float], target: float) -> list[float]:
    """Scale all pauses by one amount, keeping each between 2 and 15 seconds, so everything adds up to the target."""
    room = target - sum(spoken)
    if room < MIN_PAUSE * len(planned):
        raise S.Problem("There are too many words for five minutes. Shorten a few lines and try again.")
    if room > MAX_PAUSE * len(planned):
        raise S.Problem("There are too few words for five minutes. Add a line or two and try again.")
    at = lambda k: [min(MAX_PAUSE, max(MIN_PAUSE, p * k)) for p in planned]
    low, high = 0.0, MAX_PAUSE / max(0.5, min(planned)) + 1
    for _ in range(60):
        mid = (low + high) / 2
        if sum(at(mid)) < room:
            low = mid
        else:
            high = mid
    return at(high)


def read_script() -> tuple[str, list[str], list[dict]]:
    if not SCRIPT.exists():
        raise S.Problem("There is no practice script yet. Write me/practice/practice-script.md by following method/AUDIO.md")
    text = SCRIPT.read_text(encoding="utf-8")
    return (text, *parse(text))


def fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def check() -> str:
    text, sections, lines = read_script()
    words = sum(len(x["text"].split()) for x in lines)
    if len(sections) != 5:
        raise S.Problem(f"The script needs its five sections (settle, picture, step, hard moment, back). It has {len(sections)}.")
    for wpm in (95, 190):  # a slow voice and a fast one must both fit
        fit_pauses([x["pause"] for x in lines], [len(x["text"].split()) * 60 / wpm for x in lines], TARGET - LEAD)
    chars = sum(len(x["text"]) for x in lines)
    return "\n".join([f"The script is fine: {len(lines)} lines, {words} words, {chars} characters. It will last five minutes.",
                      whose(lines), *rehearses(text)])


def whose(lines: list[dict]) -> str:
    """How much of it is really theirs, so that nobody is told more than is true."""
    try:
        usual = {plan.norm(x.split("[pause")[0]) for x in (F.ROOT / "method" / "templates" / "practice-script.md").read_text(encoding="utf-8").split("\n") if "{{" not in x}
    except OSError:
        usual = set()
    n = sum(1 for x in lines if plan.norm(x["text"]) not in usual)
    return (f"{n} of the {len(lines)} lines are about their own picture, step and cue. The other {len(lines) - n} are standard guiding lines, the same for everyone. "
            "If you say where the words come from, say it like that. Don't call it mostly their own words.")


def _stems(text) -> set:
    return {w[:4] for w in plan.norm(F.as_text(text)).split() if len(w) >= 4 and w[:4] not in ("your", "with", "that", "this", "ther", "they", "from", "have")}


def rehearses(text: str) -> list[str]:
    """Does the recording use their goal picture, and the step that does the goal itself? A nudge to look, not a refusal."""
    parts = re.split(r"(?m)^## .*$", text)
    out = []
    scene = _stems(pictures.scene())
    if len(scene) >= 4 and len(scene & _stems(parts[2])) * 3 < len(scene):
        out.append("LOOK AGAIN: the picture section hardly uses their goal picture. Use their own scene, line by line.")
    step, began = plan.rehearse()
    if step and _stems(step) and not _stems(step) & _stems(parts[3]):
        out.append(f'LOOK AGAIN: the step section should rehearse the step that does the goal itself: "{step}".')
    if began and re.search(r"(?i)\b(?:start|begin|first (?:day|time)\b)", parts[3]):
        out.append(f"LOOK AGAIN: that step's first day, {plan.day_name(began)}, has passed, and the step section still talks of starting. Picture the next ordinary time they do it.")
    slip = plan.last_slip()
    if slip and not _stems(slip["obstacle"]) & _stems(parts[4]):
        out.append(f'LOOK AGAIN: the hard moment should be the one behind their latest slip: "{slip["obstacle"]}", with their way round it: "{slip.get("ifThen", "")}".')
    return out


def approve() -> str:
    check()
    data = S.load()
    data.setdefault("audio", {})["approved"] = fingerprint(SCRIPT.read_text(encoding="utf-8"))
    data["audio"].pop("skipped", None)
    S.save(data)
    return "Noted: they are happy with these words. Next: coach.py audio make --approved"


# ---------------------------------------------------------------- earlier pictures, words and recordings

def made_from() -> dict:
    """What a recording made now would be about."""
    return {"picture": pictures.current(), "scene": fingerprint(pictures.scene()), "step": plan.rehearse()[0],
            "cue": F.as_text(S.latest("cue_routine", "session-01/08_cue-habit.md"))}


def kept_words() -> list[tuple[int, str, Path]]:
    """(picture, date, file), oldest first."""
    found = [(m, p) for p in (EARLIER.glob("picture-*.md") if EARLIER.exists() else []) for m in [re.fullmatch(r"picture-(\d+)_(\d{4}-\d\d-\d\d)\.md", p.name)] if m]
    return sorted((int(m.group(1)), m.group(2), p) for m, p in found)


def keep_words(today: dt.date, sure: bool = False) -> None:
    """Keep a dated copy of the words before anything can replace them. sure: these words are for the picture in use."""
    text = SCRIPT.read_text(encoding="utf-8") if SCRIPT.exists() else ""
    if not text or "{{" in text:
        return
    n = pictures.current()
    for m, _, p in kept_words():
        if p.read_text(encoding="utf-8") == text:
            if m == n or not sure:
                return
            if p.name.endswith(f"_{today}.md"):
                p.unlink()  # written before the new picture was saved, so it was put under the wrong one
    S.write_atomic(EARLIER / f"picture-{n:02d}_{today}.md", text)


def adopt(today: dt.date) -> None:
    """A folder from before pictures were numbered: note what its recording was made from, before anything changes."""
    data = S.load()
    info = data.get("audio") or {}
    if info.get("script") and not info.get("made_from"):
        day = F.parse_date(S.status()[0].get("last_contact")) or today
        info.update(made_from=made_from(), date=day.isoformat())
        if path():
            data.setdefault("recordings", []).append({k: info.get(k) for k in ("file", "title", "seconds", "voice", "script", "date", "made_from")}
                                                     | {"picture": info["made_from"]["picture"]})
        S.save(data)
        if SCRIPT.exists() and fingerprint(SCRIPT.read_text(encoding="utf-8")) == info["script"]:
            keep_words(day)


def follow_picture(today: dt.date) -> list[str]:
    """After going back to an earlier picture: its words and its recording come back too."""
    n = pictures.current()
    data = S.load()
    info = data.get("audio") or {}
    if (info.get("made_from") or {}).get("picture") == n:
        return []
    made = [r for r in data.get("recordings") or [] if r.get("picture") == n and (S.AUDIO_DIR / str(r.get("file"))).exists()]
    words = [p for m, _, p in kept_words() if m == n]
    if made:
        words = [p for p in words if fingerprint(p.read_text(encoding="utf-8")) == made[-1]["script"]] or words
    if not words:
        return []
    keep_words(today)
    S.write_atomic(SCRIPT, words[-1].read_text(encoding="utf-8"))
    if not made or (data.get("voice") or {}).get("engine") == "script":
        return ["The practice words made for that picture are back in place."]
    last = made[-1]
    info.update({k: last.get(k) for k in ("file", "title", "seconds", "voice", "script", "date", "made_from")}, approved=last["script"])
    info.pop("skipped", None)
    info.pop("kept", None)
    data["audio"] = info
    S.save(data)
    return [f"Its recording, from {S.long_date(last['date'])}, is back on their page, with its words."]


def changed() -> list[str]:
    """What is different now from when the recording, or the written practice, was made."""
    info = S.load().get("audio") or {}
    was, now = info.get("made_from"), made_from()
    if not was or info.get("skipped") == "yes" or info.get("kept") == now:
        return []
    out = []
    if was.get("picture") != now["picture"]:
        out.append(f'the picture: it has number {was.get("picture")}, and "{pictures.name(now["picture"])}" is in use now')
    elif was.get("scene") != now["scene"]:
        out.append("the picture: its words were changed")
    if now["step"] and plan.norm(now["step"]) != plan.norm(was.get("step") or ""):
        out.append(f'the step: it is "{now["step"]}" now' + (f', and was "{was["step"]}"' if was.get("step") else ""))
    if now["cue"] and plan.norm(now["cue"]) != plan.norm(was.get("cue") or ""):
        out.append(f'the cue: it is "{now["cue"]}" now')
    return out


def keep() -> str:
    """They'd rather keep the recording they have."""
    data = S.load()
    info = data.get("audio") or {}
    if not info.get("made_from"):
        raise S.Problem("There is nothing to keep yet. If they don't want a recording: coach.py audio skip")
    info["kept"] = made_from()
    S.save(data)
    if SCRIPT.exists() and fingerprint(SCRIPT.read_text(encoding="utf-8")) != info.get("script"):
        for _, _, p in kept_words():
            if fingerprint(p.read_text(encoding="utf-8")) == info.get("script"):
                S.write_atomic(SCRIPT, p.read_text(encoding="utf-8"))
    return "They keep the one they have. A new one can be made at any time."


# ---------------------------------------------------------------- one line at a time

def cache_file(v: dict, text: str) -> Path:
    key = [v["engine"], v.get("id") or v.get("name"), V.MODEL if v["engine"] == "elevenlabs" else "", SETTINGS, text]
    return LINES / (hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()[:20] + ".wav")


def ledger() -> dict:
    try:
        return json.loads(LEDGER.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"spent": 0, "unsure": {}}


def save_wav(path: Path, pcm: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm)
    os.replace(tmp, path)


def speak_elevenlabs(v: dict, text: str, out: Path) -> None:
    book = ledger()
    book["unsure"][out.stem] = len(text)  # until the sound is saved, this line may have been charged
    S.write_atomic(LEDGER, json.dumps(book))
    try:
        pcm, headers = V.send("POST", f"/v1/text-to-speech/{v['id']}?output_format=pcm_{RATE}",
                              {"text": text, "model_id": V.MODEL, "voice_settings": SETTINGS}, timeout=120)
    except S.Problem as e:
        if "could not be reached" not in str(e):  # a clear refusal is not charged
            book["unsure"].pop(out.stem, None)
            S.write_atomic(LEDGER, json.dumps(book))
        raise
    if len(pcm) < RATE // 5:
        raise S.Problem("ElevenLabs sent back an empty recording. Nothing was repeated.")
    save_wav(out, pcm[: len(pcm) // 2 * 2])
    cost = headers.get("character-cost") or headers.get("x-character-count") or ""
    book["unsure"].pop(out.stem, None)
    book["spent"] += int(cost) if str(cost).isdigit() else len(text)
    S.write_atomic(LEDGER, json.dumps(book))


SPEAK_WINDOWS = r'''Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.Rate = -4
$f = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(22050, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$s.SetOutputToWaveFile($env:FIT_OUT, $f)
$s.Speak([IO.File]::ReadAllText($env:FIT_TEXT, [Text.Encoding]::UTF8))
$s.Dispose()'''


def speak_builtin(v: dict, text: str, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        words, sound = Path(tmp) / "line.txt", Path(tmp) / "line.wav"
        if platform.system() == "Darwin":
            words.write_text(re.sub(r"([.?!]) ", r"\1 [[slnc 500]] ", text), encoding="utf-8")
            cmd = ["say", "-r", "120", "-f", str(words), "-o", str(sound), f"--data-format=LEI16@{RATE}"]
            if v.get("name"):
                cmd[1:1] = ["-v", v["name"]]
            env = None
        elif platform.system() == "Windows":
            words.write_text(text, encoding="utf-8")
            cmd = ["powershell", "-NoProfile", "-Command", SPEAK_WINDOWS]
            env = dict(os.environ, FIT_OUT=str(sound), FIT_TEXT=str(words))
        else:
            raise S.Problem("There is no built-in voice this can use here. Choose: coach.py voice use script")
        got = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=120)
        if got.returncode != 0 or not sound.exists():
            raise S.Problem("The computer's voice didn't work: " + got.stderr.strip()[:200])
        with wave.open(str(sound), "rb") as w:
            if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, RATE):
                raise S.Problem("The computer's voice made a kind of sound file this can't use.")
            save_wav(out, w.readframes(w.getnframes()))


# ---------------------------------------------------------------- putting it together

def samples(path: Path) -> array.array:
    with wave.open(str(path), "rb") as w:
        a = array.array("h", w.readframes(w.getnframes()))
    if sys.byteorder == "big":
        a.byteswap()
    return a


def tidy(a: array.array) -> array.array:
    """Cut silence from both ends and soften the edges, so the joins don't click."""
    peak = max((abs(x) for x in a), default=0)
    if peak < 200:
        raise S.Problem("One of the lines came out silent. Choose another voice and try again.")
    floor = max(60, peak * 0.01)
    first = next(i for i, x in enumerate(a) if abs(x) > floor)
    last = len(a) - next(i for i, x in enumerate(reversed(a)) if abs(x) > floor)
    a = a[max(0, first - RATE // 25): min(len(a), last + RATE // 12)]
    edge = min(RATE // 100, len(a) // 2)
    for i in range(edge):
        a[i] = int(a[i] * i / edge)
        a[-1 - i] = int(a[-1 - i] * i / edge)
    return a


def even_out(parts: list[array.array]) -> None:
    """One volume for the whole recording, without clipping."""
    n = sum(len(p) for p in parts)
    rms = math.sqrt(sum(x * x for p in parts for x in p) / n)
    peak = max(abs(x) for p in parts for x in p)
    gain = min(3300 / rms, 29000 / peak)
    for p in parts:
        for i, x in enumerate(p):
            p[i] = int(x * gain)


def cost_now(v: dict, lines: list[dict]) -> tuple[int, int]:
    """Credits still needed, and how many lines may already have been charged once without arriving."""
    todo = {cache_file(v, x["text"]): len(x["text"]) for x in lines}
    todo = {p: n for p, n in todo.items() if not p.exists()}
    return sum(todo.values()), sum(1 for p in todo if p.stem in ledger()["unsure"])


def make(credits_ok: int | None = None, approved: bool = False, today: dt.date | None = None) -> str:
    """approved: they have just said they are happy with the words. Earlier recordings are kept, each under its own name."""
    today = today or S.now().date()
    if approved:
        approve()
    text, _, lines = read_script()
    data = S.load()
    info = data.setdefault("audio", {})
    v = data.get("voice") or {}
    if info.get("approved") != fingerprint(text):
        raise S.Problem("Show them the script and ask if they're happy with the words. Then run: coach.py audio make --approved")
    if v.get("engine") == "script":
        keep_words(today, sure=True)
        info.update(skipped="script", script=fingerprint(text), made_from=made_from(), date=today.isoformat())
        info.pop("kept", None)
        S.save(data)
        return f"No recording, as they chose. The written practice is in {S.show_path(SCRIPT)}."
    if not v.get("engine"):
        raise S.Problem("No voice has been chosen. Run: coach.py voice use builtin")
    if v["engine"] == "elevenlabs":
        need, unsure = cost_now(v, lines)
        if need and credits_ok != need:
            left = V.credits()["left"]
            more = f" {unsure} of the lines may have been charged once already without arriving." if unsure else ""
            if left < need:
                raise S.Problem(f"This needs about {need} credits and there are {left} left this month. Use the computer's own voice "
                                "(coach.py voice use builtin), or wait for next month's credits." + more)
            raise S.Problem(f"This will use about {need} of the {left} credits left.{more} Ask first. If they say yes, run: "
                            f"coach.py audio make --credits {need}")
    speak = speak_elevenlabs if v["engine"] == "elevenlabs" else speak_builtin
    parts = []
    for x in lines:
        f = cache_file(v, x["text"])
        if not f.exists():
            speak(v, x["text"], f)
        parts.append(tidy(samples(f)))
    pauses = fit_pauses([x["pause"] for x in lines], [len(p) / RATE for p in parts], TARGET - LEAD)
    even_out(parts)
    whole = array.array("h", bytes(2 * int(LEAD * RATE)))
    due = LEAD
    for p, gap in zip(parts, pauses):
        whole.extend(p)
        due += len(p) / RATE + gap
        whole.extend(array.array("h", bytes(2 * max(0, round(due * RATE) - len(whole)))))
    if sys.byteorder == "big":
        whole.byteswap()
    n = pictures.current()
    old = data.setdefault("recordings", [])
    name, extra = f"{NAME}-{n}_{today}", 1
    while any(S.AUDIO_DIR.glob(f"{name if extra == 1 else f'{name}_{extra}'}.*")):
        extra += 1
    wav = S.AUDIO_DIR / f"{name if extra == 1 else f'{name}_{extra}'}.wav"
    save_wav(wav, whole.tobytes())
    final = shrink(wav)
    title = "Your five-minute practice" + (" (voice by elevenlabs.io)" if v["engine"] == "elevenlabs" else "")
    info.update(file=final.name, title=title, script=fingerprint(text), seconds=round(len(whole) / RATE, 1), voice=v["engine"],
                date=today.isoformat(), made_from=made_from())
    info.pop("skipped", None)
    info.pop("kept", None)
    again = [r for r in old if r.get("picture") == n and r.get("date") == today.isoformat()]  # made again on the same day: only the last one counts
    data["recordings"] = [r for r in old if r not in again] + [{**{k: info[k] for k in ("file", "title", "seconds", "voice", "script", "date", "made_from")}, "picture": n}]
    S.save(data)
    for r in again:
        (S.AUDIO_DIR / str(r["file"])).unlink(missing_ok=True)
    keep_words(today, sure=True)
    return f"Made {S.show_path(final)}, {int(info['seconds'] // 60)}:{int(info['seconds'] % 60):02d} long. It also plays on their page. To show the file: coach.py audio show"


def shrink(wav: Path) -> Path:
    """On a Mac, make a small file that phones play well. Elsewhere, keep the WAV."""
    out = wav.with_suffix(".m4a")
    if platform.system() == "Darwin":
        got = subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "64000", str(wav), str(out)], capture_output=True)
        if got.returncode == 0 and out.exists() and out.stat().st_size > 10000:
            wav.unlink()
            return out
    if out.exists():
        out.unlink()
    return wav


def skip() -> str:
    data = S.load()
    data.setdefault("audio", {})["skipped"] = "yes"
    S.save(data)
    return "Skipped the audio. It can be made at any time: say \"make my audio\"."


def path() -> Path | None:
    f = (S.load().get("audio") or {}).get("file")
    p = S.AUDIO_DIR / f if f else None
    return p if p and p.exists() else None


def show() -> str:
    p = path()
    if not p:
        raise S.Problem("There is no recording yet.")
    if platform.system() == "Darwin":
        subprocess.run(["open", "-R", str(p)], capture_output=True)
    elif platform.system() == "Windows":
        subprocess.run(["explorer", f"/select,{p}"], capture_output=True)
    return f"It is here: {p}"


def report() -> tuple[str, str]:
    a = S.load().get("audio") or {}
    p = path()
    if a.get("skipped"):
        return "skipped", ("They chose the written practice: me/practice/practice-script.md. " if a["skipped"] == "script" else "")             + 'To make a recording later, say "make my audio".'
    if not p:
        return "failed", "No recording yet. Follow method/AUDIO.md, then run: coach.py audio make --approved"
    if SCRIPT.exists() and fingerprint(SCRIPT.read_text(encoding="utf-8")) != a.get("script"):
        return "failed", "The words changed after the recording was made. Show them, then run: coach.py audio make --approved"
    if abs(float(a.get("seconds", 0)) - TARGET) > 5:
        return "failed", "The recording is not five minutes long. Run: coach.py audio make"
    more = " It was made before these changed: " + "; ".join(changed()) + "." if changed() else ""
    return "ready", f"{S.show_path(p)}, five minutes. It also plays on their page.{more}"
