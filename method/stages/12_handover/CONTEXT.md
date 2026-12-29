---
stage: 12_handover
session: handover
writes: handover.md
requires: [still_using, maintain_confidence, self_routine, month12_date]
optional: [confidence_about, best_part, future_imaged, new_goals, setback_plan, month12_review]
validate: {maintain_confidence: "int:0-100", future_imaged: "bool", month12_date: "date"}
guides: ["between-sessions", "after-a-session"]
next: done
next_if: []
source: "G pp.245-246. The day 365 review is our addition."
---
# 12 Month 6: over to you (15 to 30 minutes)

Their plan, last time's numbers and the last sessions are printed above.

1. Ask whether they still use their picture. Then ask what they've liked most about it. → `still_using`, `best_part`
2. Look back at what has changed and what they got through. Ask how confident they are of keeping it, 0 to 100.
   → `maintain_confidence`. That is a different question from the check-ins, so don't compare the numbers.
3. Picture the future: briefly if things slid back, then fully if they carry on. → `future_imaged: true`
4. Ask if there's a new goal they'd like to try the same way, on their own. Picture it once. → `new_goals`
5. Ask them to tell you their own routine: cue, picture, next step. → `self_routine`
6. Ask what they'll do after a bad day. → `setback_plan`
7. Offer a last review on day 365. `coach.py dates` shows it. → `month12_date`
8. Run `coach.py save`, then follow the after-a-session guide, printed below.

## The day 365 review
Short: how things are, what they still use, and one picture of where they are now. Save it as
`month12_review` and run `coach.py save`. Then the after-a-session guide.
