"""Health cautions given earlier, so a new chat repeats them without having to look in old notes. Standard library only.

Kept as one word each (such as "alcohol") in me/progress.json, never on the goal page and never with what was said.
"""
from __future__ import annotations

import re

import fitlib as F
import state as S

KINDS = ("alcohol", "smoking", "medicines", "drugs")
WAIT = ("alcohol", "medicines", "drugs")  # no plan for the change itself until they have talked to a doctor
TEXT = {
    "alcohol": "stopping or cutting down alcohol suddenly can be dangerous, so how to do it is something to plan with a doctor or an alcohol service",
    "medicines": "a medicine shouldn't be stopped or cut down suddenly, so that is something to plan with a doctor or pharmacist",
    "drugs": "stopping suddenly can be risky, so that is something to plan with a doctor or a drug service",
    "smoking": "a pharmacist, doctor or stop smoking service can make it easier, and it's worth asking one first",
}
ABOUT = {
    "alcohol": r"alcohol\w*|wine|beers?|vodka|whiske?y|cider|booze|sober|my drinking|drink(?:ing)? (?:heavily|too much|less(?! (?:coffee|tea|soda|cola|sugar)))"
               r"|(?:stop|stopping|quit|quitting|give up|giving up|less|cut down|cutting down|cut back)(?: on)? drinking",
    "smoking": r"smok(?:e|er|ing)|vap(?:e|es|ing)|cigarettes?|nicotine",
    "medicines": r"antidepressants?|sleeping (?:pills?|tablets?)|painkillers?|diazepam|valium|my (?:medication|medicines?|meds)",
    "drugs": r"cannabis|cocaine|heroin|ketamine|my drug use",
}


def saved() -> dict:
    d = S.load().get("cautions")
    return {k: v for k, v in d.items() if k in KINDS} if isinstance(d, dict) else {}


def note(given, advised) -> list[str]:
    """From me/answers.json. given: which cautions were said. advised: which ones they have now talked to someone about."""
    p = S.load()
    have, bad = saved(), []
    if given == "none":
        have = {}
        p["cautions_checked"] = True
    else:
        for value, state in ((given, "open"), (advised, "advised")):
            for k in value if isinstance(value, list) else [value] if value else []:
                if k in KINDS:
                    if state == "advised" or have.get(k) != "advised":
                        have[k] = state
                else:
                    bad.append(str(k))
    p["cautions"] = have
    S.save(p)
    return [f"caution and caution_talked must be from: {', '.join(KINDS)}, or caution can be none."] if bad else []


def must_wait() -> bool:
    return any(v == "open" and k in WAIT for k, v in saved().items())


def lines(brief: bool = False) -> str:
    """brief: only what to repeat at a goodbye."""
    out = []
    have = saved()
    for k, v in have.items():
        if v == "advised" and brief:
            continue
        if v == "advised":
            out.append(f"HEALTH ({k}): they have talked to a professional about this. Keep to what they were advised, and don't add advice of your own.")
        else:
            out.append(f"HEALTH ({k}), said earlier and still true: {TEXT[k]}.")
            if k in WAIT and not brief:
                out.append(f"  Before anything about the plan, ask gently if they've had that talk. If yes, save {{\"caution_talked\": [\"{k}\"]}}. "
                           "If not, that talk is the step. Don't plan the change itself, and see \"Stopping or cutting down\" in method/shared/boundaries.md.")
    if not have and not brief and not S.load().get("cautions_checked"):
        goal = F.as_text(S.field("session-01/01_opening.md", "goal_area"))
        for k, words in ABOUT.items():
            if re.search(rf"\b(?:{words})\b", goal, re.I):
                out.append(f"HEALTH ({k}): their goal seems to be about this, and no caution is on record. Say the line for it in method/shared/boundaries.md if it "
                           f"hasn't been said. If it applies to them, save {{\"caution\": [\"{k}\"]}}. If it doesn't, save {{\"caution\": \"none\"}}.")
    return "\n".join(out)
