---
stage: 08_cue-habit
session: 1
writes: session-01/08_cue-habit.md
requires: [cue_routine, rehearsed, practice_time]
optional: [pre_behaviour_imagery, homework, imagery_helpful, extra_reminders]
short: [cue_routine, rehearsed, practice_time]
validate: {rehearsed: "bool", practice_time: "time", extra_reminders: "list:1-5"}
guides: ["imagery-prompts: The daily minute"]
next: 09_close-session-1
next_if: []
source: "G pp.233, 239; B pp.184-185; Ch.4 p.86; LAP: Rhodes, May & Booth 2020 p.4"
---
# 08 A daily cue

1. Ask whether picturing things today did anything for them. If not much, say it is a skill and grows.
   → `imagery_helpful`
2. Explain: a few seconds, many times, works best, and it sticks when it rides on something they already do a lot.
   Putting the kettle on, stairs and washing hands are common ones. Ask what theirs could be. → `cue_routine`
3. Teach the LAP in one short message with their own cue, picture and step in it. Ask them to act out the cue now and
   do one. Ask how it was. → `rehearsed: true`
4. This is a separate thing from the cue, so say so: the cue is a moment in their day, the reminder is a message at a set
   time. Ask what time of day suits a daily nudge for their five-minute practice. → `practice_time`, 24-hour, like `"07:30"`
   (with the quotes). If they chose no reminders in setup, say so and ask first if they'd like them now. No nudge wanted: list `practice_time` under `no_answer`.
5. If they have a plan, suggest a quick picture just before doing it (Ch.4 p.86). → `pre_behaviour_imagery`
6. Optional: a photo that goes with their picture, or a note on the mirror. → `homework`, `extra_reminders`

**Short route:** steps 2, 3 and 4.

**No plan** (`could` or `not_ready`): the LAP is cue, picture, and one tiny thing for today if they like. Don't mention
a plan, steps or obstacles, and don't ask for commitment again. That waits for Session 2. If cravings have come up, you can still offer the picture switch
(`method/stages/11_booster/references/cravings.md`, Read tool), without its step 4. *(Our addition.)*
