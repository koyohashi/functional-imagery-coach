---
stage: 06_commitment
session: 1
writes: session-01/06_commitment.md
requires: [ideas, chosen_change, confidence_1, commitment, commitment_statement]
optional: [confidence_about, idea_from_past, what_it_would_take, alternative_goal]
short: [chosen_change, commitment, commitment_statement]
validate: {ideas: "list:1-8", confidence_1: "int:0-100", commitment: "enum:will|could|not_ready"}
guides: ["commitment-confidence", "imagery-prompts: First steps"]
next: 07_action-plan
next_if: ["commitment=could -> 08_cue-habit", "commitment=not_ready -> 08_cue-habit"]
source: "G pp.232-233, 237-238; B pp.181-182, 205-206"
---
# 06 Ideas, confidence, commitment

1. Keep it a "what if" for now (G p.237). If they did change something, what are some things they might try? → `ideas`
2. Ask which one they'd like to try out in their imagination. Then ask what starting would involve. → `chosen_change`
3. Run the short film of the first steps, **once**, and have it go well. Ask how that was. If they mention a hard moment,
   note it for stage 07 (→ `notes`) and don't work on it yet.
4. Ask how sure they are they could keep that first step going for a week, 0 to 100. → `confidence_1`, and `confidence_about`: what you
   asked, like "keeping the van clear for a week"
5. Remind them what worked before (stage 05). Could any of it help here? Talk about it; don't run the film again.
   → `idea_from_past`
6. Ask what they think they'll do. Use the commitment table to record `will`, `could` or `not_ready`. → `commitment`
7. Keep their exact words. → `commitment_statement`

**Short route:** ask only what they'd most like to try first, leave out the film, then 6 and 7.

`could` and `not_ready` are good places to be. They leave with a picture and a cue, and no plan. Don't push.
