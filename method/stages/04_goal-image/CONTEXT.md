---
stage: 04_goal-image
session: 1
writes: session-01/04_goal-image.md
requires: [scene_title, scene_script, senses, vividness, enjoyed_most]
optional: [success_image_feeling, layering_used]
short: [scene_script, senses]
validate: {vividness: "int:0-10", senses: "list:1-7"}
guides: ["imagery-prompts: How to guide", "imagery-prompts: Getting settled", "imagery-prompts: The goal picture", "imagery-prompts: How clear was it", "imagery-prompts: If pictures stay", "examples"]
next: 05_past-success
next_if: []
source: "B pp.179-181; G pp.232, 236"
---
# 04 The goal picture

1. Sum up what they'd leave behind and what would be better. Check you have it right.
2. Ask if they're ready to picture it. Help them settle.
3. **It has worked.** Ask how that feels and where they are. → `success_image_feeling`
4. **One real moment** some months ahead. Ask what moment comes to mind; use an occasion they mentioned if there is one.
   Then one prompt per message: where they are, then the sense that comes easiest to them, then others: sound, smell, touch,
   how their body feels, what they see, who is there, what they feel. Four or five prompts is plenty. **Add nothing of your own.**
5. Ask how clear it was, 0 to 10. → `vividness`
6. Ask which part they liked best. Then ask what made it good. Say the feeling back. → `enjoyed_most`
7. Write the scene as four to eight short lines, "you", present tense, **only their details**. Show it. Ask what to
   change. In the next message, ask what they'd call it. → `scene_script`, `scene_title`, `senses` (from sight, sound, smell, taste, touch,
   body, emotion)

**Short route:** steps 2, 4 (three prompts) and 7.

**A good place to pause.** If they're short of time, this is the natural halfway point: they have their reasons and their
picture. Say so, and let them choose.

If it stayed at 3 or below twice and they'd like to, try layering. → `layering_used: true`
