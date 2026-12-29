---
stage: 10_session-2
session: 2
writes: session-02/10_session-2.md
requires: [imagery_use, progress, barriers, still_committed, new_subgoal, confidence]
optional: [six_rs_used, cue_change, cravings_buster_used, commitment, commitment_statement, steps, goal_step, obstacles, three_lines, can_because, helper, confidence_2, confidence_about, cue_routine, practice_time, importance]
validate: {still_committed: "enum:yes|no|unsure", confidence: "int:0-100", six_rs_used: "bool", cravings_buster_used: "bool", commitment: "enum:will|could|not_ready", steps: "list:1-5", obstacles: "list:1-5", three_lines: "keys:what|why|how", confidence_2: "int:0-100", importance: "int:0-100", practice_time: "time"}
guides: ["commitment-confidence", "imagery-prompts: How to guide", "imagery-prompts: The goal picture", "imagery-prompts: Getting past", "imagery-prompts: The daily minute", "cravings", "between-sessions: Daily practice", "after-a-session"]
next: 11_booster
next_if: []
source: "B pp.186-196; G pp.240-243; Ch.4 p.84"
---
# 10 Session 2 (a week later, about 35 minutes)

Their plan, last time's numbers and what they said are printed above.

1. Check they're somewhere comfortable. Ask how the picturing has gone. Then ask what surprised them. Remind them of the LAP
   steps. If it was hard, practise together or find a better cue. → `imagery_use`, `cue_routine` (the new cue),
   `cue_change` (what changed)
2. Ask how the plan has gone, or the goal if there is no plan. → `progress`
3. Ask what has got in the way. → `barriers`
   A step whose day has passed: ask how it went, with no blame.
   Each new hard moment gets its own if-then. The plan holds **five**: with more, ask which matter most, and never join or drop one without asking.
   If one led to a slip, put the day on it, as `slipped`.
   **Cravings or urges**, if the goal is to give up or cut down something they crave, or one has come up: ask how the picture switch went. Then do it once
   together, or adjust it. Not tried yet: offer it. The guide is printed below. If it isn't, open `method/stages/11_booster/references/cravings.md` with your
   file-reading tool. → `cravings_buster_used`, and its if-then in `obstacles`, the whole list
4. **Little or no progress** (the handbook's six steps, G p.240): credit the trying; treat the week as information; say
   it gets easier with more practice, starting today; look at the reasons again; change what needs changing; redo the
   parts of Session 1 that would help. → `six_rs_used: true`
5. Say their reasons back and ask if they still want this. → `still_committed`
   If they say how much it matters as a number from 0 to 100: → `importance`
   If they were `could` or `not_ready`, open by saying nothing has to be decided, then do the commitment check once.
   → `commitment`, `commitment_statement`
   - Now `will`: offer to make a small plan, one question at a time: what, when, what could stop them and what
     they'd do. → `steps`, `goal_step`, `obstacles`. Its confidence is `confidence`. Then go to step 8.
   - Still undecided: that's fine. Carry on without a plan.
6. **One more thing** (G pp.240-242; B pp.188-191): ask what they'd like to add. Then ask what it would bring. Picture a
   normal day with the new part fitted in, and picture getting past what might stop it. → `new_subgoal`, a few words
   about it ("none" is fine). It is only a note: the plan changes when you save `steps`.
   **If anything in the plan is different** (a step changed, replaced, added, dropped or finished), save `steps`: the whole list as it
   should be from now on, as in "THE STEPS NOW". Real dates, as before. `goal_step` is the number of the step that does the goal itself.
   `obstacles` is also always the whole list, without any that are over. Their whole goal stays as it is unless they change it.
   **A new picture?** If the old one no longer fits, build one with them, one sense at a time, write it down and show it. Save `scene_script`, `scene_title`
   and `senses`. The old picture, its words and its recording are kept, so you can say so. They can go back to it any time: `"picture": 1`.
7. Ask how sure they are of keeping to the whole plan for the coming week, 0 to 100. → `confidence`. Ask what is behind the number, and wait.
   Never give a reason of your own first. Compare it with last time's only if both were about the same thing: it says so above.
8. Check the cue still suits them and, separately, the time of the daily reminder. → `practice_time` if it changes.
   If they slipped or expect a hard week, say once that they can come back sooner, and ask if they'd like to pick a day. If yes, add it to `steps`
   with its `date`, so a reminder can come. If no, leave it there.
   Run `coach.py save`, then follow the after-a-session guide, printed below.
