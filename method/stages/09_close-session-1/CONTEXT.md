---
stage: 09_close-session-1
session: 1
writes: session-01/09_close-session-1.md
also_writes: [practice/practice-script.md]
requires: [practice_script]
optional: [summary]
validate: {practice_script: "bool:true"}
guides: ["AUDIO", "practice-script"]
next: 10_session-2
next_if: []
source: "G p.239; B p.186; Ch.4 p.86; App. D p.219"
---
# 09 Finish Session 1

`coach.py recap` prints everything they said, if you need it.

1. Sum up the session, worries first and hopes last. Say their whole goal, and the first step beside it. If a craving is in their
   plan, say their if-then too. Ask if it sounds right. → `summary`
2. Say what comes next and that it takes a few minutes: their recording, their reminders and their page. If they're short
   of time, offer to do any of it next time.
3. Write `me/practice/practice-script.md` by following the AUDIO guide below, show it to them, and change what they want.
   (`practice_script` is filled in for you. No recording and no written practice wanted: list it under `no_answer`.)
4. Run `coach.py save`. It checks the words, writes `me/plan.md`, and sets Session 2 for one week from today.
   Only then make the recording.
5. Follow what it prints, and "Finishing Session 1" in `AGENTS.md`.

**Short route:** after 1, stop and offer the choice: leave the rest for next time, or carry on for about 10 minutes.
If they leave, run `coach.py goodbye`. Everything here can be done next time they open the folder.
