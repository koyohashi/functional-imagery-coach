"""The voice for the practice audio, and the ElevenLabs key. Standard library only.

The key is typed into a small window with hidden letters. It goes from there straight into private/elevenlabs.key,
which only this user can read. It is never printed, never put on a command line and never typed in the chat. The coach is told
not to open that folder (AGENTS.md), but nothing here stops an AI app that can read the person's files.
"""
from __future__ import annotations

import getpass
import json
import os
import platform
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import state as S

KEY_FILE = S.PRIVATE / "elevenlabs.key"
KEY_SHAPE = re.compile(r"[A-Za-z0-9_-]{20,200}")
API = "https://api.elevenlabs.io"
MODEL = "eleven_multilingual_v2"

ASK_MAC = '''on run
  tell me to activate
  set answer to display dialog "Paste your ElevenLabs key here. It is saved only in your coach folder, not in the chat. The coach is told not to open it." ¬
    with title "FIT Coach" default answer "" with hidden answer buttons {"Cancel", "Save"} default button "Save" cancel button "Cancel"
  return text returned of answer
end run'''

ASK_WINDOWS = r'''Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$f = New-Object Windows.Forms.Form -Property @{Text='FIT Coach'; Width=460; Height=190; StartPosition='CenterScreen'; TopMost=$true; FormBorderStyle='FixedDialog'}
$l = New-Object Windows.Forms.Label -Property @{Text='Paste your ElevenLabs key here. It is saved only in your coach folder, not in the chat. The coach is told not to open it.'; Left=15; Top=15; Width=420; Height=40}
$t = New-Object Windows.Forms.TextBox -Property @{Left=15; Top=60; Width=415; UseSystemPasswordChar=$true}
$b = New-Object Windows.Forms.Button -Property @{Text='Save'; Left=350; Top=100; DialogResult='OK'}
$f.Controls.AddRange(@($l,$t,$b)); $f.AcceptButton=$b
if ($f.ShowDialog() -eq 'OK') { [Console]::Out.Write($t.Text) } else { exit 1 }'''


class NotAllowed(S.Problem):
    pass


def ask_for_key() -> str:
    """Hidden input, in a window or in a terminal. Tests replace this function."""
    system = platform.system()
    if system == "Darwin":
        cmd = ["osascript", "-e", ASK_MAC]
    elif system == "Windows":
        cmd = ["powershell", "-NoProfile", "-STA", "-Command", ASK_WINDOWS]
    elif sys.stdin.isatty():
        return getpass.getpass("Paste your ElevenLabs key (it stays hidden), then press Enter: ")
    else:
        raise S.Problem("Open a terminal window, go to the coach folder and run this there: python3 coach.py voice key")
    try:
        got = subprocess.run(cmd, capture_output=True, text=True, timeout=540)
    except (OSError, subprocess.TimeoutExpired):
        raise S.Problem("The key window didn't open or timed out. Try again: coach.py voice key")
    if got.returncode != 0:
        raise S.Problem("No key was saved, because the window was closed. That's fine: the computer's own voice works too.")
    return got.stdout


def save_key(key: str) -> None:
    key = key.strip()
    if not KEY_SHAPE.fullmatch(key):
        raise S.Problem("That doesn't look like an ElevenLabs key, so it was not saved. Copy the whole key and try again.")
    S.PRIVATE.mkdir(mode=0o700, exist_ok=True)
    if os.name != "nt":
        os.chmod(S.PRIVATE, 0o700)
    tmp = KEY_FILE.with_suffix(".tmp")
    if tmp.exists():
        tmp.unlink()
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as f:
        f.write(key + "\n")
    os.replace(tmp, KEY_FILE)
    if os.name == "nt":
        user = os.environ.get("USERNAME", "")
        done = subprocess.run(["icacls", str(KEY_FILE), "/inheritance:r", "/grant:r", f"{user}:F"], capture_output=True)
        if done.returncode != 0:
            KEY_FILE.unlink()
            raise S.Problem("Windows could not lock the key file to this user, so the key was not kept.")


def read_key() -> str:
    try:
        key = KEY_FILE.read_text(encoding="ascii").strip()
    except OSError:
        raise S.Problem("No ElevenLabs key is saved. Run: coach.py voice key")
    except ValueError:
        key = ""
    if not KEY_SHAPE.fullmatch(key):  # sending it would fail with an error that prints it
        raise S.Problem("The saved ElevenLabs key is damaged. Don't open the file. Run: coach.py voice key") from None
    return key


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None  # never carry the key to another address


def send(method: str, path: str, body: dict | None = None, timeout: int = 60) -> tuple[bytes, dict]:
    """One request to ElevenLabs, never repeated by itself. Tests replace this function."""
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"xi-api-key": read_key(), "Content-Type": "application/json", "User-Agent": "fit-coach"})
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=timeout) as r:
            return r.read(), {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e:
        raise _explain(e.code, e.read(4000).decode("utf-8", "replace"))
    except urllib.error.URLError as e:
        if "CERTIFICATE" in str(e.reason).upper():
            raise S.Problem("Python on this computer can't check secure connections yet. On a Mac with Python from python.org, "
                            "open Applications, Python, and double-click Install Certificates.command. Then try again.")
        raise S.Problem("ElevenLabs could not be reached. Check the internet connection and try again.")


def _explain(code: int, text: str) -> S.Problem:
    low = text.lower()
    if "missing_permissions" in low or "insufficient_permissions" in low:
        return NotAllowed("The key is missing a permission. On ElevenLabs, edit the key: Text to Speech needs Access, and Voices "
                          "and User need Read.")
    if "quota" in low or "credit" in low:
        return S.Problem("ElevenLabs says there are not enough credits, or the key's own limit is reached. Nothing more was sent.")
    if code == 401:
        return S.Problem("ElevenLabs did not accept the key. Make a new one and run: coach.py voice key")
    if "voice" in low and code in (400, 402, 403, 404):
        return S.Problem("ElevenLabs won't let this account use that voice here. Free accounts can't use Voice Library voices from "
                         "outside the website. Make one with Voice Design, then run: coach.py voice list")
    if code == 429:
        return S.Problem("ElevenLabs is busy. Wait a minute, then run the same thing again. Finished lines are kept.")
    return S.Problem(f"ElevenLabs answered with an error ({code}). Nothing was repeated.")


def credits() -> dict:
    d = json.loads(send("GET", "/v1/user/subscription")[0])
    return {"plan": str(d.get("tier", "?")), "left": max(0, int(d.get("character_limit", 0)) - int(d.get("character_count", 0))),
            "limit": int(d.get("character_limit", 0))}


def voices() -> list[dict]:
    d = json.loads(send("GET", "/v2/voices?page_size=100")[0])
    return [{"id": v["voice_id"], "name": " ".join(str(v.get("name", "?")).split())[:60], "kind": v.get("category", "?")}
            for v in d.get("voices") or [] if re.fullmatch(r"[A-Za-z0-9]{10,40}", str(v.get("voice_id", "")))]


def usable(vs: list[dict], plan: str) -> list[dict]:
    """On a free account, only voices the person made, or older default ones, can be used from outside the website."""
    own = [v for v in vs if v["kind"] in ("generated", "cloned", "premade")]
    return own if plan == "free" else vs


NO_VOICE = """The key works, but this account has no voice that a free account can use here yet. Free accounts can't use the
Voice Library from outside the website, so they make their own once:
1. On elevenlabs.io open Voices, then "Create or clone a voice", then "Voice Design".
2. Paste a description, for example: A calm, warm adult narrator. Soft, low and unhurried, close to the microphone. Studio quality.
3. Listen to the three samples, pick one and save it. This uses some free credits.
4. Come back and run: coach.py voice list"""


def key_command() -> str:
    save_key(ask_for_key())
    try:
        return "The key is saved only in this folder, and it was not shown here. Never open that file.\n" + check()
    except NotAllowed as e:
        return f"The key is saved, but: {e}"


def check() -> str:
    c = credits()
    vs = usable(voices(), c["plan"])
    head = f"It works. Plan: {c['plan']}. Credits left this month: {c['left']} of {c['limit']}. One practice uses roughly 1,700."
    return head + ("\n" + _list(vs) if vs else "\n" + NO_VOICE)


def _list(vs: list[dict]) -> str:
    return "Voices this account can use:\n" + "\n".join(f"  {n}. {v['name']} ({v['kind']})" for n, v in enumerate(vs, 1)) \
        + "\nAsk which they'd like, then run: coach.py voice choose NUMBER"


def list_command() -> str:
    c = credits()
    vs = usable(voices(), c["plan"])
    return _list(vs) if vs else NO_VOICE


def choose(number: int) -> str:
    vs = usable(voices(), credits()["plan"])
    if not 1 <= number <= len(vs):
        raise S.Problem(f"Choose a number from 1 to {len(vs)}.")
    v = vs[number - 1]
    data = S.load()
    data["voice"] = {"engine": "elevenlabs", "id": v["id"], "name": v["name"]}
    S.save(data)
    return f"The practice will use {v['name']}."


def use(engine: str, name: str | None = None) -> str:
    data = S.load()
    if engine == "script":
        data["voice"] = {"engine": "script"}
        S.save(data)
        return "No audio. They'll get a written script to read or record."
    vs = builtin_voices()
    if platform.system() not in ("Darwin", "Windows"):
        raise S.Problem("There is no built-in voice this can use here. Choose: coach.py voice use script")
    if name and name not in vs:
        raise S.Problem("There is no voice with exactly that name. Run: coach.py voice builtin-list")
    data["voice"] = {"engine": "builtin", "name": name or best_builtin(vs)}
    S.save(data)
    return f"The practice will use this computer's own voice ({data['voice']['name'] or 'the usual one'}). Free, and nothing leaves the computer."


def builtin_voices() -> list[str]:
    if platform.system() != "Darwin":
        return []
    got = subprocess.run(["say", "-v", "?"], capture_output=True, text=True)
    return [m.group(1) for m in (re.match(r"(.+?)\s+[a-z]{2,3}[_-]\S+\s+#", line) for line in got.stdout.splitlines()) if m]


def best_builtin(vs: list[str]) -> str:
    """Prefer the nicer downloaded English voices, if the person has any."""
    for want in ("(Premium)", "(Enhanced)"):
        for base in ("Ava", "Zoe", "Serena", "Samantha", "Kate", "Allison", "Jamie", "Evan", "Daniel"):
            if f"{base} {want}" in vs:
                return f"{base} {want}"
    return "Samantha" if "Samantha" in vs else ""


def forget() -> str:
    if KEY_FILE.exists():
        KEY_FILE.unlink()
    data = S.load()
    if (data.get("voice") or {}).get("engine") == "elevenlabs":
        data.pop("voice")
        S.save(data)
    return "The key is deleted from this folder. Also delete it on ElevenLabs, under API Keys, so it stops working everywhere."
