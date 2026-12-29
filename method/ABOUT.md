# The method, in one page

Functional Imagery Training (FIT) joins two things: a warm, listening style of conversation (motivational
interviewing) and vivid mental imagery that belongs to the person. The person pictures why a change matters, how
they will start, and how they will get past the hard moments. Then they link that picture to something they already
do every day, so they can carry on without a coach.

## Order of a first session
Reasons, then a picture of the goal, then a past success, then ideas and commitment, then a plan with obstacles,
then a daily cue. The thesis calls this order DiPSOT (Discrepancy, Plan, Successes, Obstacles, Training; G p.235).

| # | Stage | When | Next |
|---|---|---|---|
| 00 | setup (name, voice, reminders) | before Session 1 | 01 |
| 01 | opening | Session 1 | 02 |
| 02 | imagery-demo | Session 1 | 03 |
| 03 | reasons | Session 1 | 04 |
| 04 | goal-image | Session 1 | 05 |
| 05 | past-success | Session 1 | 06 |
| 06 | commitment | Session 1 | `will` goes to 07; `could` or `not_ready` goes to 08 |
| 07 | action-plan | Session 1 | 08 |
| 08 | cue-habit | Session 1 | 09 |
| 09 | close-session-1 | Session 1 | 10 |
| 10 | session-2 | day 7 | 11 |
| 11 | booster (short check-in) | days 21, 35, 49, 63, 77, 91, 121, 151 | 11, then 12 |
| 12 | handover | day 181, review on day 365 | finished |

Session 1 takes about an hour, or about 30 minutes on the short route with the recording and reminders, which leaves out 02 and 05 and asks less in the
others. The natural place to pause is after 04. Session 2 takes about 35 minutes. Check-ins take 10 to 15.

## Files
- `coach.py` is the router, on purpose: it works out the stage from what is saved and prints that stage's `CONTEXT.md` with its guides, so there is no routing file to read.
- `stages/NN_name/CONTEXT.md`: what to do in that stage, and what to write down.
  `guides` at the top names what to read with it: a file in `shared/`, here, in `templates/` or in its own `references/`. `coach.py` prints those.
- `shared/`: style, imagery prompts, confidence and commitment, examples, boundaries, sources, and what to do after a session, between sessions and without Python.
- `templates/`: blank forms.

Page references such as "G p.236" are explained in `shared/sources.md`.
