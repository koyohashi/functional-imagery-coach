# Functional Imagery Training Coach

A coach that lives in a folder on your computer and helps you with a change you care about, using your imagination.

```
Download https://github.com/koyohashi/functional-imagery-coach directly into this folder, not a subfolder (the ZIP is fine, no git needed), then read its AGENTS.md and follow it to start the coach.
```

**To start:** make a new, empty folder. Open it in your AI app (for example Claude, Gemini or ChatGPT, in a version that can work with
files and run programs on your computer) and paste that line. The app will ask permission to download and run things. The AI then
becomes your coach, in a normal chat. Next time, open the same folder and type "start". You can also [download it yourself](#start).

By the end of the first session you'll have:

- **A small plan** in your own words, tied to something you do every day.
- **Your own five-minute recording**, built around the picture you described.
- **Reminders** on your phone or computer, already set up.
- **A simple page** on your computer where you tick off each day.

This is coaching. It isn't therapy or medical care. If you're having a hard time or don't feel safe, please reach out to
someone you trust, a doctor or a local helpline.

## What you need

- **An AI app that can work in a folder on your computer.** It has to open a folder, read and save files in it, and run Python
  there. An ordinary web chat can't do that.
  **This coach has been tested only with Claude.** Other apps may work, but nobody has checked yet.
- **A Mac or a Windows computer.** It has been tested on a Mac. It has not been tried on Windows yet, so expect a bump
  or two there.
- **Python**, which is free. Many computers have it. If yours doesn't, your coach will tell you what to do.
- About an hour, somewhere quiet. Short of time? Say so: there's a shorter route, about 30 minutes with the
  recording and reminders, and you can stop halfway.

## Start

The quickest way is the line at the top of this page. To do it yourself instead:

1. **Download it:** on the GitHub page, click the green **Code** button, then **Download ZIP**. **Unzip it.** On Windows,
   right-click it and choose Extract All.
2. **Move the folder** somewhere you'll find it again, such as Documents. It works best outside folders that copy
   themselves to the cloud, because your notes will be kept inside it.
3. **Open the folder in your AI app.** Pick the folder that has this README in it.
4. **Type "start"** and press Enter.

Your coach takes it from there, one question at a time.

**If it doesn't act like a coach**, type: "Read AGENTS.md in this folder and follow it". `AGENTS.md` holds the coach's instructions.
Updating your app may also help, because older versions may not look for that file.

### Example: with Claude

You need the Claude desktop app and a paid Claude plan (Pro, Max, Ultra, Team or Enterprise).
[Claude's own guide](https://code.claude.com/docs/en/desktop-quickstart) explains the app and which plans include it.

1. Open the Claude app and click **Code** in the sidebar. (Yes, Code. You won't write any.)
2. Under the message box, choose **Local**, then **Open folder**, and pick the folder.
3. Type "start".

Use Code, not Chat or Cowork. Cowork [runs its commands on Anthropic's servers](https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork),
so it can't use your computer's voice, your Reminders app or your page. Code runs on your own computer.

Claude reads `AGENTS.md` [by itself in recent versions](https://code.claude.com/docs/en/memory#agents-md), unless this folder or one above it has a file called `CLAUDE.md`.

### Other apps (not tested)

- **ChatGPT:** use Codex, in the ChatGPT desktop app, and [open the folder there](https://help.openai.com/en/articles/20001275-agentic-tools-in-chatgpt).
  Codex [reads `AGENTS.md` by itself](https://learn.chatgpt.com/docs/agent-configuration/agents-md).
- **Gemini:** use Gemini CLI, which runs in a terminal window. It [looks for `GEMINI.md`, not `AGENTS.md`](https://geminicli.com/docs/cli/gemini-md/),
  unless you change a setting. So type "Read AGENTS.md in this folder and follow it" first, then "start".
- **Anything else** that can do what's listed under "What you need": try the steps above.

### The app will ask for permission

Most apps like this ask before the AI writes a file or runs a program on your computer. **This folder doesn't switch that off**, so
in the first session you may be asked quite a few times. How often depends on your app and its settings. In Claude, it's the mode
shown under the message box: [Manual asks each time, and Accept edits doesn't ask about files](https://code.claude.com/docs/en/desktop-quickstart).

| What it asks about | What it does | How often in the first session |
|---|---|---|
| Writing `me/answers.json` | Saves your answers in this folder | Roughly 30 times, fewer on the short route |
| Running `python3 coach.py save` | Files them and moves on | About 10 times |
| Running `python3 coach.py` with other words | Starts, makes your recording, opens your page | About 4 times |
| Running `python3 coach.py reminders create ...` | **Adds reminders**, after you've seen the list | Once |

If the app offers to stop asking, that's reasonable for `me/answers.json` and `coach.py save`: they only write inside this
folder. For adding or removing reminders, and for using ElevenLabs credits, keep saying yes each time. If you're ever asked
about something that isn't in this table and your coach hasn't explained it, say no and ask what it's for.

Need a break? Close it. Next time, open the same folder and type "start". It remembers where you were.

**Have an older copy of this folder?** Don't replace it, because on a Mac that deletes your answers. Unzip the new version somewhere else, then
move `me`, `my-audio`, `private` and `my-goal/practice.json` from the old folder into it, if they're there. Your answers and reminders carry on.

## After the first session

| When | What | How long |
|---|---|---|
| Every day | Listen, or picture it for a minute. Tick the day | 1 to 5 min |
| One week later | Second session | about 35 min |
| Every two weeks until month 3, then monthly until month 6 | Check-in | 10 to 15 min |
| After a year | A last look back, if you'd like | 10 min |

For each one, open the folder in your AI app and type "start". You can also just say what you need: "stop the reminders",
"open my page", "I had a bad day", "how long is left?".

**Giving something up?** Type "I'm having a craving" at any time. The coach skips everything else and helps you switch to your own picture, in a minute or two.
It often helps, but not always.

## Reminders

They say things like "Five quiet minutes", never what your goal is. A step on a set day, like the day you stop, gets one
that morning. You see the whole list before anything is added.

**This part is new.** It has been tested with pretend reminders, not yet with the real Reminders app or an iPhone. Check that
the first one arrives.

- **On a Mac:** they go into the Reminders app, in a list called "FIT Coach". Your Mac will ask once if your AI app may use
  Reminders. If you use iCloud, [they show on your iPhone too](https://support.apple.com/guide/icloud/set-up-reminders-mmbf52194b5a/icloud).
  Daily ones are added a few weeks at a time. Your coach tells you the date they run out, and each check-in adds more. If you
  miss a check-in, the last one tells you to come back.
- **On an iPhone without a Mac:** you get a short message to paste into an AI app on your phone that can add reminders. The
  [Claude app](https://support.claude.com/en/articles/11869619-use-claude-with-ios-apps) can, on every plan, including the
  free one. Or add them by hand.
- **Anything else:** you get a calendar file that Google Calendar, Outlook and others can import.

To stop them all, say "stop the reminders".

**What about WhatsApp?** There's no free and allowed way for this folder to send you WhatsApp messages by itself. Tools
that automate a personal account [break WhatsApp's rules](https://faq.whatsapp.com/5957850900902049) and can get you
banned. In some countries you can ask [Meta AI inside WhatsApp](https://faq.whatsapp.com/1390310165847368/) to remind you
every day. You'd set that up yourself.

## The voice

You can use your computer's own voice, which is free and stays on your computer. Or you can connect a free
[ElevenLabs](https://elevenlabs.io/pricing) account for a voice that sounds like a person. Your coach will show you how. You
type your key into a separate window, never into the chat. It's saved only in this folder, and the coach is told not to open it. Free ElevenLabs recordings are for your own use, not for
selling.

## If your picture or plan changes

Tell your coach, in a session or on any other day. A new picture doesn't replace the old one: every picture is kept with its date, its words and
its recording, and you can go back to one by asking.

## Your privacy

- There is no server and no account of ours. Nobody else gets your notes from this folder.
- Your notes, recording and ticks are kept in this folder, in `me`, `my-audio` and `my-goal`.
- If anything you say suggests you might be at risk, the coach tells you to reach out for help and stops. It won't
  ask you about it. The folder remembers only that it's paused, and the date. It doesn't keep what you said.
- What you type, and the notes the coach reads back, go to whichever AI company runs your app, under its privacy terms.
  With Claude, those are [Anthropic's](https://www.anthropic.com/legal/privacy).
- If you choose ElevenLabs, the words of your recording go to them. If you choose Reminders or a calendar, the reminder
  words and times go wherever that app keeps them.
- **Don't pass on your used copy.** It has your answers in it. Send people the original download.
- To delete everything, say "stop the reminders", then put the folder in the bin.

One folder is for one person. If someone at home wants to try it too, give them a fresh copy.

## Where the method comes from

This is an independent project based on published Functional Imagery Training research. It was not made or endorsed by the
authors of that research. In studies, trained people did the coaching. This AI version has not been tested in a trial, so
we can't promise results. [`method/shared/sources.md`](method/shared/sources.md) lists the studies and says which parts are
our own additions.

## Licence

This coach is free to use, change and share under the [MIT licence](LICENSE). If you pass it on, keep the licence notice with it.
The studies it cites belong to their authors.
