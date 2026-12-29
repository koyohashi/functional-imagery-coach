# Functional Imagery Training Coach

**Knowing what to do is rarely the problem. Wanting it enough, in the moment, is.**

This is a free AI coach that helps you want it, whether that's getting fit, saving money or stopping smoking.

## What is Functional Imagery Training?

Most advice tells you what to do. Functional Imagery Training (FIT) works on how much you want to do it.

You picture the change as if it's already happening: what you see, hear and feel. The picture comes from you, about something
that matters to you. Then you link it to something you do every day, like making coffee, so it's there when you need it.
When a craving or an excuse turns up, you have something stronger to turn to.

**Does it work?** In a [university trial](https://doi.org/10.24382/848) on weight loss, people coached with FIT had lost 6.4 kg on average after a year.
People given another kind of motivational coaching had lost 0.7 kg. That was one trial, with a human coach. This AI version hasn't been
tested in a trial, so we can't promise you the same.

## Start

**Copy this and give it to any AI agent, in a new, empty folder:**

```
Download https://github.com/koyohashi/functional-imagery-coach directly into this folder, not a subfolder (the ZIP is fine, no git needed), then read its AGENTS.md and follow it to start the coach.
```

To come back later, open the same folder and type "start".

## What you get

- **A small plan** in your own words
- **A five-minute recording** to listen to
- **Daily reminders**
- **A page** where you tick off each day
- **Help with cravings:** type "I'm having a craving"

## What's in the folder

| Name | What it is |
|---|---|
| `AGENTS.md` | The instructions your AI follows to be the coach |
| `method` | What happens in each coaching session, and the research behind it |
| `tools` | Small programs that make your plan, recording and reminders |
| `my-goal` | The page where you tick off each day |
| `coach.py` | The program that saves your answers and remembers where you were |

Once you start, a folder called `me` holds your answers, and `my-audio` holds your recordings.

## Good to know

- Your AI agent (for example Claude, Gemini or ChatGPT) must be able to save files and run Python on your computer. Tested only with Claude, on a Mac.
- Your notes stay in this folder. What you type goes to the company that runs your AI app. Don't share your used copy.
- Reminders are new, so check that the first one arrives.
- This is coaching, not therapy or medical care. If you're having a hard time or don't feel safe, please reach out to someone you trust, a doctor or a local helpline.
- This is an independent project, not made or endorsed by the researchers. [See the research](method/shared/sources.md)

Free to use, change and share under the [MIT licence](LICENSE).
