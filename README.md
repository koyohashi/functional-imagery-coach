# Functional Imagery Training Coach

A free AI coach that helps you make a change and stick to it, like getting fit, saving money or stopping smoking.

It uses Functional Imagery Training, a coaching method developed by psychologists. You talk with it in a normal chat, one question
at a time.

## What is Functional Imagery Training?

Functional Imagery Training (FIT) uses your imagination to build motivation.

When you crave something, you picture it: how it looks, smells and tastes. That picture is a big part of what makes the craving
strong. FIT uses the same thing for a goal you care about. The clearer you can picture it, the more you want it.

**How it works:**

1. **Find your reason.** You talk about why the change matters to you.
2. **Picture it.** You imagine how life feels once you've made the change, using all your senses.
3. **Make a plan.** You picture your first step, what could get in the way, and how you'll get past it.
4. **Practise every day.** You link the picture to something you already do, like making a cup of tea. It takes a minute or so.

The goal, the picture and the plan all come from you. The coach asks questions; it doesn't tell you what to want.

**How long it takes:** about an hour for the first session, 35 minutes for the second a week later, then short check-ins for six months.

## Does it work?

In a [published trial](https://doi.org/10.1038/s41366-018-0122-1), 120 adults who wanted to lose weight were given either FIT or motivational
interviewing, a well-known kind of coaching without the imagery. Both groups had up to four hours of coaching over six months.

| Average weight lost | After 6 months, when coaching ended | After 12 months |
|---|---|---|
| **FIT** | 4.1 kg | 6.4 kg |
| **Motivational interviewing** | 0.7 kg | 0.7 kg |

That was one trial, about weight loss, with a human coach. This AI version hasn't been tested in a trial, so it may not work as well.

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
