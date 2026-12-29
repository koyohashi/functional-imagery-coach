---
stage: 00_setup
session: setup
writes: progress.json
requires: [name, voice, reminders]
optional: [checkin_time, setup, route]
guides: ["coaching-style: Time"]
next: 01_opening
next_if: []
source: "Ours. Not part of the method."
---
# 00 Setting up (about five minutes)

One thing at a time. Say for each: what it's for, what leaves the computer, what it costs. Every step can be skipped.
Wait for each answer. If they want none of it, save `{"setup": "skip"}` and go straight on.

1. **Welcome.** In a few short sentences: this is coaching that uses imagination to help with a change they care about.
   It isn't therapy or medical care. It takes about five minutes to set up and an hour for the first session, or about 30
   minutes on a short route, and they can stop at any point and pick it up later. Their notes are kept in this folder. What
   they type goes to the company that runs their AI app, as in any chat there. The app may ask before you save a note or run the helper; that's normal. Ask if
   they're ready.
2. **Name.** Ask what to call them. → `"name"`
3. **Voice.** After the session they get a five-minute recording built around their own picture and plan. Two choices, both free:
   - **An ElevenLabs voice (recommended).** Sounds like a person. Needs a free account, about five minutes, and the words of their
     recording are sent to ElevenLabs. → `"voice": "elevenlabs"`, then run `coach.py save`. It prints the steps.
   - **This computer's voice.** Nothing to set up and nothing leaves the computer. It sounds a bit like a robot.
     → `"voice": "builtin"`
   They can also have just the written words: `"voice": "script"`. Recommend ElevenLabs, once. If they'd rather not, or a step gets annoying, use the computer's voice now;
   they can change later.
4. **Reminders.** A short daily nudge and a note when a check-in is due. The words never mention their goal. Nothing is
   added until the end of the session, after they've seen the list. Ask what they use:
   - A Mac, with or without an iPhone: the Reminders app. → `"reminders": "apple"`. Free. It syncs through their
     own iCloud. Say the Mac will ask once if their AI app may control Reminders, and that you only touch a list you make.
   - An iPhone but no Mac: → `"reminders": "iphone"`
   - Anything else: a calendar file for Google, Outlook or any calendar. → `"reminders": "calendar"`
   - None: → `"reminders": "none"`
   In the same message, say check-in reminders come at 18:00 unless they'd like another time. → `"checkin_time": "19:00"`
   The daily time is chosen later, in the session.
5. **Check.** Run `coach.py save`. It files all of the above, checks the computer, and prints the first stage. Mention only
   what needs fixing. Then go straight into Session 1 in this chat, without asking "ready?" a second time.
