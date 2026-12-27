#!/usr/bin/env python3
"""Make dist/functional-imagery-coach.zip. Only listed files go in, and nothing personal can.

  python3 dev/build.py              needs my-goal/ to be there
  python3 dev/build.py --no-page    for testing without the page
"""
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "functional-imagery-coach"
OUT = ROOT / "dist" / f"{NAME}.zip"
SHIP = ["README.md", "LICENSE", "CLAUDE.md", "AGENTS.md", "coach.py", ".gitignore", ".claude/settings.json", "tools/*.py", "tools/*.js",
        "method/**/*.md"]
PAGE = ["index.html", "style.css", "app.js", "logic.js", "store.js", "serve.py", "write_data.py", ".gitignore"]
BRAND = "ho" + "si"
BAD = [
    (re.compile(BRAND, re.I), "the old brand name"),
    (re.compile(r"/Users/|/home/\w|[A-Z]:\\Users"), "a path on someone's computer"),
    (re.compile(r"\bsk_[A-Za-z0-9]{16,}|\bghp_\w{20,}|-----BEGIN"), "something like a key"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}", re.I), "an email address"),
    (re.compile("\u2014"), "an em dash"),
]


def problems(name: str, data: bytes) -> list:
    text = data.decode("utf-8", "replace")
    out = [f"{name}: contains {what}" for rx, what in BAD if rx.search(text)]
    if re.search(BRAND, name, re.I):
        out.append(f"{name}: the old brand name is in the file name")
    return out


def contents(with_page: bool = True) -> dict:
    files = {}
    for pattern in SHIP:
        found = sorted(p for p in ROOT.glob(pattern) if p.is_file())
        if not found:
            raise SystemExit(f"Nothing matches {pattern}")
        for p in found:
            files[p.relative_to(ROOT).as_posix()] = p.read_bytes()
    if with_page:
        for n in PAGE:
            p = ROOT / "my-goal" / n
            if not p.is_file():
                raise SystemExit(f"my-goal/{n} is missing. Add the page first, or use --no-page for a test.")
            files[f"my-goal/{n}"] = p.read_bytes()
        # data.js and practice.json are personal. The page makes its own when it is first used.
        known = set(PAGE) | {"data.js", "practice.json", "practice.lock", "README.md", "data.sample.js"}
        extra = [p.name for p in (ROOT / "my-goal").iterdir() if p.is_file() and p.name not in known and not p.name.startswith("Open my")]
        if extra:
            print("Left out of the zip, check this is right: my-goal/" + ", my-goal/".join(sorted(extra)))
    return files


def build(with_page: bool = True, out: Path = OUT) -> Path:
    files = contents(with_page)
    bad = [x for n, d in files.items() for x in problems(n, d)]
    if bad:
        raise SystemExit("Not built:\n" + "\n".join(bad))
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in sorted(files.items()):
            info = zipfile.ZipInfo(f"{NAME}/{n}", (2026, 1, 1, 0, 0, 0))  # no local times
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o100755 if n == "coach.py" else 0o100644) << 16
            z.writestr(info, d)
    return out


if __name__ == "__main__":
    print(build("--no-page" not in sys.argv))
