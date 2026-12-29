# Making the five-minute practice

One personal recording: settle, their picture, their next step, the hard moment, back. It lasts exactly five minutes.
The timing works out by itself, because the pauses stretch to fit the voice.

## 1. Write the words
The form to fill in is `method/templates/practice-script.md`. Write it to `me/practice/practice-script.md` with every `{{ }}` filled.
In the last stage of Session 1 it is printed for you. To change words that are already there, open `me/practice/practice-script.md` with your
file-reading tool first, and change only the lines that are different now. The old words are kept with their date.

- Use **their details and words**. The helper prints them under "For the recording". Add nothing to the picture.
- **The goal picture is the heart of it.** Use the lines of their own scene, as many as fit, not a summary of them.
- Speak to them as "you", in the present. Short sentences. One or two per line. Easy to say aloud.
- Keep the five sections and the `[pause N]` at the end of every line. You can drop a line or add one.
- Only good, coming things. Mention the obstacle softly, in half a sentence, and then their own way round it. After a slip, it is the one that led to it.
- Keep out names and details they might not want sent to a voice service, or ask.
- Write numbers and times as words ("seven o'clock"). No brackets, no headings other than the five.

**No plan?** Keep the five sections, but change two. In "Today's step", picture an ordinary moment tomorrow when they do
their cue and the goal picture comes back for a few seconds. In "The hard moment", leave out any obstacle: let them go
back to the best part of the picture and stay there. **No cue?** Use "a quiet moment tomorrow". **No picture?** Use the
questions only: where are you, what do you see, what do you hear.

For the step, use the one that **does the goal itself** (`goal_step`): cooking the dinner, not buying the food. They'll hear this
for weeks, so say it in a way that stays true ("a weeknight, and you start to cook"), even if the first time has a date. **It must be still ahead or
going on.** If they've begun, picture the next ordinary time they keep it up, not the start. The helper prints which step, and if its day has passed. If a doctor
has to be asked first, rehearse that talk, never stopping or cutting down.

`coach.py audio check` says LOOK AGAIN if their picture or that step seems to be missing. Read it over, and change it if so.

Write the file with your file-writing tool. To check the length before the end of the session: `coach.py audio check`.

## 2. Show them
Show the whole script in the chat, without the pause marks. Ask what they'd like to change. Any change after
their yes needs a new yes.

Be straight about whose words they are. Their picture, step, hard moment and cue are theirs. The rest are standard guiding lines, the same
for everyone, and usually that is more than half. `coach.py audio check` counts them. Say "your picture and your plan, with some guiding
lines around them". Never "mostly your own words".

## 3. Make it
Only after they've said yes to the words: `coach.py audio make --approved`

- With the computer's voice, it takes about a minute.
- With ElevenLabs, it first says how many credits it needs and how many are left. Tell them, ask, and only then run the
  command it gives. Finished lines are kept, so making it again after a small change costs only the changed lines.
- If it stops partway, run the same command again. It carries on from there.
- If ElevenLabs doesn't work today, offer the computer's voice: `coach.py voice use builtin`, then make it again.

## 4. Show where it is
`coach.py audio show` opens the folder with the file selected. It also plays on their page. To have it on a phone:
- iPhone from a Mac: right-click the file, Share, AirDrop. Or save it to iCloud Drive.
- Any other phone: send the file to themselves.

If they don't want it: `coach.py audio skip`.

## If the picture or the plan changes later
`coach.py save` says what is different. Offer a new recording. If they'd rather keep the one they have: `coach.py audio keep`.
Every earlier picture, its words and its recording are kept with their dates. `coach.py pictures` lists them. To go back, save
`{"picture": 1}`: the page, the words and the recording of that picture come back. If the plan has changed since that recording, offer a new one.
