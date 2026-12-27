"""Shared helpers. Python standard library only (3.9 or later).

- A small YAML-subset reader and writer for the block at the top of each markdown file.
- The schedule of sessions, counted in days from Session 1.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------- schedule

SCHEDULE = [
    (0, "Session 1", "01_opening"),
    (7, "Session 2", "10_session-2"),
    (21, "Week 3 check-in", "11_booster"),
    (35, "Week 5 check-in", "11_booster"),
    (49, "Week 7 check-in", "11_booster"),
    (63, "Week 9 check-in", "11_booster"),
    (77, "Week 11 check-in", "11_booster"),
    (91, "Month 3 check-in", "11_booster"),
    (121, "Month 4 check-in", "11_booster"),
    (151, "Month 5 check-in", "11_booster"),
    (181, "Month 6 session", "12_handover"),
    (365, "One-year review", "12_handover"),
]
BOOSTER_DAYS = [d for d, _, s in SCHEDULE if s == "11_booster"]
HANDOVER_DAY = 181
FINAL_DAY = 365


def parse_date(s) -> dt.date | None:
    if not s:
        return None
    if isinstance(s, dt.date):
        return s
    try:
        return dt.date.fromisoformat(str(s).strip())
    except ValueError:
        return None


def day_of(status: dict, date: dt.date) -> int:
    start = parse_date(status.get("start_date"))
    if start is None:
        raise ValueError("status.md has no valid start_date")
    return (date - start).days


def next_contact_day(status: dict) -> int | None:
    """Day number of the next scheduled contact, from current_stage and last_contact."""
    stage = status.get("current_stage", "")
    last = parse_date(status.get("last_contact"))
    last_day = day_of(status, last) if last else -1
    if stage.startswith(("01", "02", "03", "04", "05", "06", "07", "08", "09")):
        return 0
    if stage == "10_session-2":
        return 7
    if stage == "11_booster":
        for d in BOOSTER_DAYS:
            if d > last_day:
                return d
        return HANDOVER_DAY
    if stage == "12_handover":
        return HANDOVER_DAY
    if stage == "done":
        return FINAL_DAY if status.get("status") != "done" else None
    return None


def date_for_day(status: dict, day: int) -> dt.date:
    return parse_date(status["start_date"]) + dt.timedelta(days=day)


# ---------------------------------------------------------------- frontmatter

def split_frontmatter(text: str) -> tuple[str, str]:
    lines = [x + "\n" for x in text.split("\n")]  # not splitlines: people's words can hold other line marks
    lines[-1] = lines[-1][:-1]
    if lines[0].strip() != "---":
        return "", text
    for i in range(1, len(lines)):
        if lines[i].rstrip() == "---":  # an indented --- is part of someone's words
            return "".join(lines[1:i]), "".join(lines[i + 1:])
    raise ValueError("frontmatter opened with --- but never closed")


def read_md(path: Path) -> tuple[dict, str]:
    fm, body = split_frontmatter(Path(path).read_text(encoding="utf-8"))
    return (parse_yaml(fm) if fm.strip() else {}), body


def write_md(path: Path, data: dict, body: str) -> None:
    Path(path).write_text("---\n" + dump_yaml(data) + "---\n" + body, encoding="utf-8")


# ---------------------------------------------------------------- YAML subset

KEY_RE = re.compile(r"^([A-Za-z0-9_\-]+):(?:\s+(.*)|\s*)$")


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _strip_comment(s: str) -> str:
    out, q, escaped = [], None, False
    for i, ch in enumerate(s):
        if escaped:
            escaped = False
        elif q == '"' and ch == "\\":
            escaped = True
        elif q:
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch == "#" and (i == 0 or s[i - 1] in " \t"):
            break
        out.append(ch)
    return "".join(out).rstrip()


def _split_top(s: str) -> list[str]:
    parts, depth, q, cur, escaped = [], 0, None, [], False
    for ch in s:
        if q:
            cur.append(ch)
            if escaped:
                escaped = False
            elif q == '"' and ch == "\\":
                escaped = True
            elif ch == q:
                q = None
            continue
        if ch in "\"'":
            q = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
            continue
        cur.append(ch)
    if "".join(cur).strip():
        parts.append("".join(cur).strip())
    return parts


def parse_scalar(raw: str):
    s = _strip_comment(raw).strip()
    if s == "" or s in ("~", "null"):
        return None
    if s[0] == '"' and s[-1] == '"' and len(s) >= 2:
        return json.loads(s)
    if s[0] == "'" and s[-1] == "'" and len(s) >= 2:
        return s[1:-1].replace("''", "'")
    if s[0] == "[" and s[-1] == "]":
        return [parse_scalar(p) for p in _split_top(s[1:-1])]
    if s[0] == "{" and s[-1] == "}":
        out = {}
        for p in _split_top(s[1:-1]):
            k, _, v = p.partition(":")
            out[k.strip().strip("\"'")] = parse_scalar(v)
        return out
    if s in ("true", "True"):
        return True
    if s in ("false", "False"):
        return False
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if re.fullmatch(r"-?\d+\.\d+", s):
        return float(s)
    return s


def parse_yaml(text: str):
    lines = [l.rstrip("\n").rstrip() for l in text.split("\n")]
    value, _ = _parse_block(lines, _next_content(lines, 0), None)
    return value if value is not None else {}


def _is_skip(line: str) -> bool:
    st = line.strip()
    return st == "" or st.startswith("#")


def _next_content(lines, i):
    while i < len(lines) and _is_skip(lines[i]):
        i += 1
    return i


def _parse_block(lines, i, indent):
    if i >= len(lines):
        return None, i
    if indent is None:
        indent = _indent(lines[i])
    if lines[i].lstrip().startswith("- ") or lines[i].strip() == "-":
        return _parse_list(lines, i, indent)
    return _parse_map(lines, i, indent)


def _parse_list(lines, i, indent):
    out = []
    while i < len(lines):
        i = _next_content(lines, i)
        if i >= len(lines) or _indent(lines[i]) != indent:
            break
        st = lines[i].strip()
        if not (st.startswith("- ") or st == "-"):
            break
        content = st[2:].strip() if st != "-" else ""
        if content == "":
            j = _next_content(lines, i + 1)
            if j < len(lines) and _indent(lines[j]) > indent:
                val, i = _parse_block(lines, j, None)
            else:
                val, i = None, i + 1
            out.append(val)
        elif KEY_RE.match(content) and not content.startswith(("\"", "'", "[", "{")):
            lines = lines[:]  # don't mutate caller's view permanently
            lines[i] = " " * (indent + 2) + content
            val, i = _parse_map(lines, i, indent + 2)
            out.append(val)
        else:
            out.append(parse_scalar(content))
            i += 1
    return out, i


def _parse_map(lines, i, indent):
    out = {}
    while i < len(lines):
        i = _next_content(lines, i)
        if i >= len(lines) or _indent(lines[i]) != indent:
            break
        m = KEY_RE.match(lines[i].strip())
        if not m:
            raise ValueError(f"cannot parse line: {lines[i]!r}")
        key, rest = m.group(1), (m.group(2) or "")
        rest_nc = _strip_comment(rest).strip()
        if rest_nc in ("|", "|-", ">", ">-"):
            block, j = [], i + 1
            while j < len(lines) and (lines[j].strip() == "" or _indent(lines[j]) > indent):
                block.append(lines[j])
                j += 1
            while block and block[-1].strip() == "":
                block.pop()
            pad = min((_indent(b) for b in block if b.strip()), default=0)
            text = [b[pad:] for b in block]
            out[key] = ("\n".join(text) if rest_nc.startswith("|") else " ".join(t.strip() for t in text)).strip("\n")
            i = j
        elif rest_nc == "":
            j = _next_content(lines, i + 1)
            if j < len(lines) and (
                _indent(lines[j]) > indent
                or (_indent(lines[j]) == indent and lines[j].lstrip().startswith("- "))
            ):
                out[key], i = _parse_block(lines, j, None)
            else:
                out[key], i = None, i + 1
        else:
            out[key] = parse_scalar(rest)
            i += 1
    return out, i


def _fmt_scalar(v) -> str:
    if v is None:
        return '""'
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v)
    if (
        s == ""
        or s != s.strip()
        or re.search(r"[:#\[\]{},\"'\x00-\x1f]|^[-?!&*|>%@`]", s)
        or s in ("true", "false", "null", "~", "True", "False")
        or re.fullmatch(r"-?\d+(\.\d+)?", s)
    ):
        return json.dumps(s, ensure_ascii=False)
    return s


def dump_yaml(data, indent: int = 0) -> str:
    pad = " " * indent
    out = []
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, dict) and v:
                out.append(f"{pad}{k}:\n" + dump_yaml(v, indent + 2))
            elif isinstance(v, list) and v and any(isinstance(x, (dict, list)) for x in v):
                out.append(f"{pad}{k}:\n" + dump_yaml(v, indent + 2))
            elif isinstance(v, list):
                out.append(f"{pad}{k}: [" + ", ".join(_fmt_scalar(x) for x in v) + "]\n")
            elif isinstance(v, dict):
                out.append(f"{pad}{k}: {{}}\n")
            elif isinstance(v, str) and "\n" in v:
                body = "\n".join((pad + "  " + l) if l else "" for l in v.split("\n"))
                out.append(f"{pad}{k}: |\n{body}\n")
            else:
                out.append(f"{pad}{k}: {_fmt_scalar(v)}\n")
    elif isinstance(data, list):
        for x in data:
            if isinstance(x, dict) and x:
                inner = dump_yaml(x, indent + 2)
                out.append(pad + "- " + inner[indent + 2:])
            else:
                out.append(f"{pad}- {_fmt_scalar(x)}\n")
    return "".join(out)


def as_text(v) -> str:
    """One line of plain text, also when an unquoted "a: b" was read as a pair."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, dict):
        return "; ".join(f"{k}: {as_text(x)}" for k, x in v.items())
    if isinstance(v, list):
        return "; ".join(as_text(x) for x in v)
    return " ".join(str(v).split())


LISTS = {"steps": "what", "obstacles": "obstacle", "reasons": "", "ideas": "", "senses": "", "quotes": "", "extra_reminders": ""}
NOTHING = ("none", "no", "nope", "nothing", "nothing new", "none for now", "nothing for now", "no change", "no changes", "no thanks", "not now", "same",
           "the same", "same as before")


def is_nothing(v) -> bool:
    return isinstance(v, str) and " ".join(re.sub(r"[^\w\s]", " ", v.lower()).split()) in NOTHING


def as_items(field: str, v):
    """A list for a field that needs one, whatever shape it was saved in, so that plain words never disappear. An empty value stays empty."""
    if is_empty(v) or v == "none":
        return v
    if isinstance(v, str):
        v = [re.sub(r"^\s*(?:[-*\u2022]|\d+[.)])\s+", "", x) for x in v.split("\n")]
        if field == "senses":
            v = [y for x in v for y in re.split(r"\s*(?:,|;|\band\b)\s*", x)]
    elif not isinstance(v, list):
        v = [v]
    key = LISTS.get(field)
    out = []
    for x in v:
        if is_empty(x):
            continue
        if key:
            out.append(x if isinstance(x, dict) else {key: as_text(x)})
        else:
            out.append(as_text(x) if isinstance(x, (dict, list)) else x)
    return out


def is_empty(v) -> bool:
    if v is None:
        return True
    if isinstance(v, str):
        s = v.strip()
        return s in ("", "TODO") or bool(re.fullmatch(r"\{\{.*\}\}", s, re.S))  # a blank from a template, not someone's words
    if isinstance(v, (list, dict)):
        return len(v) == 0
    return False
