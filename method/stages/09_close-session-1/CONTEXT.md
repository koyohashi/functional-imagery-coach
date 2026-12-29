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
5. Follow what it prints, and "Finishing" below.

**Short route:** after 1, stop and offer the choice: leave the rest for next time, or carry on for about 10 minutes.
If they leave, run `coach.py goodbye`. Everything here can be done next time they open the folder.

## Finishing
`coach.py save` on this stage, and each command after it, prints the next thing to do. Ask before each thing they need to
agree to. The order is:

1. **Audio.** They've seen the words and said yes: `coach.py audio make --approved`. More in the AUDIO guide (`method/AUDIO.md`).
2. **Reminders.** The list is printed for you. Show it to them as it is. If it says TEST MODE, say it's a pretend list. **Tell them the date the daily ones run out, and that
   each check-in adds more.** Ask if you should add these. **Only after a clear yes**, run the `create` command it gives. On
   a Mac, tell them first that a permission question will appear and to choose Allow. For `iphone` and `calendar`, give the
   printed steps, one at a time, and wait until it's done.
3. **Page.** `coach.py page open`. It opens a page on their own computer with their goal, picture, plan and audio, and a box
   to tick each day. Show them where to tick. It also checks that all three things are there. Fix anything that says
   `failed`. If it can't be fixed, move on and say so.
4. **Close.** One short message with these parts:
   - Reminders, audio and page: for each, whether it's ready and exactly where to find it. If something was skipped or
     didn't work, say so plainly and how to do it later.
   - The last day of the daily reminders, if they have them.
   - If their plan has lines for cravings: the newest, any other they'll soon need, and that they can type "I'm having a craving" here any time.
   - The date of the next session, and that they can come sooner, on any day, such as after a slip. They open this folder in their AI app and say "start".
   - One warm last line using something they said today.

Don't say the session is finished before you've seen that check. `coach.py ready` shows it again.
