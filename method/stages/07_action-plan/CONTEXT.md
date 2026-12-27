---
stage: 07_action-plan
session: 1
writes: session-01/07_action-plan.md
requires: [three_lines, can_because, steps, goal_step, obstacles, helper, confidence_2]
optional: [cravings_buster_used]
short: [steps, goal_step, obstacles, confidence_2]
validate: {three_lines: "keys:what|why|how", steps: "list:1-5", obstacles: "list:1-5", confidence_2: "int:0-100", cravings_buster_used: "bool"}
guides: ["commitment-confidence", "imagery-prompts: Getting past"]
next: 08_cue-habit
next_if: []
source: "G pp.233, 238-239; B pp.183-184; App. D p.219"
---
# 07 A small plan (only after `will`)

1. Ask what they'll do in the next few days. Then ask when. Then ask where, if it isn't clear. Save **every** step. → `steps`
   - Something they do once, like "tonight" or "this Tuesday": put the real day in `date`, and only the time of day in
     `when`. Words like "tonight" are wrong by tomorrow, and are refused.
   - Something that repeats: `when` is like "Tuesdays, leaving work at 17:30".
   - **Check: does one step do the goal itself?** If the goal is to cook, buying food only gets ready for it, and cooking pasta on
     Monday is the goal. If every step is preparation, say so kindly and ask: "When will you first really do it?" Keep the
     preparation too. → `goal_step`, the number of that step in your list. It can be small, and the choice is theirs. If they
     don't want one yet, list it under `no_answer`. If they must see a doctor first, that talk is the step, and `goal_step` waits.
2. **One picture, about the hard moment only.** They have already pictured the step going well, so don't run that again.
   Start just before the moment that could stop them (they may have named it in stage 06), let them find their own way
   round it, and carry on to that evening, having done it. Then ask what they did to get past it. Keep it light, so it
   doesn't knock their confidence (G p.233). → `obstacles`, each with `obstacle` and `solution`
3. Ask if anything else could get in the way, and what they'd do. Talk only, no new picture. Save **every** pair.
4. If the obstacle is a craving, offer the exercise in `method/stages/11_booster/references/cravings.md` (open it with your Read tool). → `cravings_buster_used: true`
5. Ask for confidence again on the same scale. → `confidence_2`. If it changed, say both numbers and ask what made the
   difference. Don't say what caused it.
6. Goal sheet: what, why and how, one short sentence each. **`what` holds their whole goal and the first step**: "Swim
   twice a week. To start: Tuesdays." Never write only the smaller one, unless they say they've changed the goal.
   → `three_lines` (`what`, `why`, `how`)
7. Ask what makes them believe they can. → `can_because`
8. Ask who could be on their side. "Nobody" is fine; write "none". → `helper`

You already have most of 6 to 8 from what they've said. Offer one draft in their words and let them fix it, rather than
asking everything twice.

**Short route:** one step that does the goal itself (plus any preparation they name), one hard moment (picture it for a few seconds), and confidence once. Leave out the rest.
