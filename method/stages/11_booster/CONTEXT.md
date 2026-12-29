---
stage: 11_booster
session: booster
writes: boosters/booster-{n}.md
requires: [imagery_use, progress, success_imaged, subgoal, confidence, tool_used]
optional: [confidence_about, practice_per_day, situations, risky_situations, support, cue_routine, cue_change, practice_time, steps, goal_step, obstacles, three_lines, can_because, helper, importance]
validate: {success_imaged: "bool", confidence: "int:0-100", tool_used: "enum:none|six-rs|plateau|cravings-buster|setback", practice_time: "time", steps: "list:1-5", obstacles: "list:1-5", three_lines: "keys:what|why|how", importance: "int:0-100"}
guides: ["imagery-prompts: The daily minute", "imagery-prompts: The goal picture", "bad-day", "cravings", "plateau", "between-sessions: Daily practice", "after-a-session"]
next: 11_booster
next_if: ["next_day>=181 -> 12_handover"]   # next_day = day of the next planned check-in
source: "B pp.196-201; G pp.243-244"
---
# 11 Check-in (10 to 15 minutes)

Their plan, last time's numbers and the last sessions are printed above. The three tools in step 4 are printed below.

1. Ask how the picturing has been going. Then ask how often, then where they use it. Remind them of the LAP steps. Credit
   what they did. → `imagery_use`, `practice_per_day`, `situations`. A better cue? → `cue_routine`, `cue_change`
2. Ask what has changed since last time and what helped. → `progress`
3. Relive one recent win for a few seconds, however small. → `success_imaged: true` (false if there wasn't one)
4. Choose **one** tool if it fits. → `tool_used`
   - No progress: credit the trying; treat the time as information; say it gets easier with practice, starting today; look at the
     reasons again; change what needs changing; redo the parts of the first session that would help → `six-rs`
   - Doing the plan, but results have stalled: the plateau guide → `plateau`
   - Cravings or urges: ask how the picture switch went, then do it once together or adjust it. Not tried yet: offer it. The guide is printed below. If it
     isn't, open `method/stages/11_booster/references/cravings.md` with your file-reading tool. Its if-then goes in `obstacles`, the whole list → `cravings-buster`
   - A bad day or a slip: the bad day guide → `setback`
   - Otherwise → `none`
5. Ask if there's anything to add or change. Picture the first step and it going well. → `subgoal`, a few words about it
   ("none" is fine). It is only a note: the plan changes when you save `steps`.
   **If anything in the plan is different** (a step changed, replaced, added, dropped or finished), save `steps`: the whole list as it
   should be from now on, as in "THE STEPS NOW". Real dates, as before. `goal_step` is the number of the step that does the goal itself.
   `obstacles` is also always the whole list, without any that are over. The plan holds **five**: with more, ask which matter most, and never join or drop
   one without asking. If one led to a slip, put the day on it, as `slipped`.
   **A new picture?** If the old one no longer fits, build one with them, one sense at a time, write it down and show it. Save `scene_script`, `scene_title`
   and `senses`. The old picture, its words and its recording are kept, so you can say so. They can go back to it any time: `"picture": 1`.
6. Ask if anything tricky is coming up, and what they'd do. → `risky_situations`, and an if-then in `obstacles` if they'd like it in the plan
7. Ask who is supporting them. → `support`
8. Ask how sure they are of keeping to the whole plan for the coming week, 0 to 100. → `confidence`. Ask what is behind the number, and wait. Never
   give a reason of your own first. Compare it with last time's only if both were about the same thing: it says so above. If they say how much it matters as a number: → `importance`. Sum up, worries first and hopes last.
9. Run `coach.py save`. Then follow the after-a-session guide, printed below.
