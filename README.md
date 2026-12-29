# Functional Imagery Training Coach

A free AI coach that helps you make a change and stick to it, like getting fit, saving money or stopping smoking. It runs in a
folder on your own computer, and you talk with it in a normal chat.

<img src="my-goal/example.png" alt="An example goal page, with a daily tick, a calendar, the person's picture in words and their plan" width="640">

*The page you get after your first session. Marcus is a made-up person we tested with.*

## Start

**Copy this and give it to any AI agent, in a new, empty folder:**

```
Download https://github.com/koyohashi/functional-imagery-coach directly into this folder, not a subfolder (the ZIP is fine, no git needed), then read its AGENTS.md and follow it to start the coach.
```

To come back later, open the same folder and type "start".

**You need** a Mac or Windows computer with Python, and an AI agent that can save files and run programs on it (for example Claude, Gemini or ChatGPT).
Tested only with Claude, on a Mac.

## What you get

- **A small plan** in your own words
- **A five-minute recording** to listen to. We recommend a free [ElevenLabs](https://elevenlabs.io/pricing) voice, or use your computer's own
- **Daily reminders**
- **A page** where you tick off each day
- **Help with cravings:** type "I'm having a craving"

## What is Functional Imagery Training?

Functional Imagery Training (FIT) is a coaching method, developed by psychologists, that uses your imagination to build motivation.

When you crave something, you picture it: how it looks, smells and tastes. That picture is a big part of what makes the craving
strong. FIT uses the same thing for a goal you care about, so you want it more.

1. **Find your reason.** You talk about why the change matters to you.
2. **Picture it.** You imagine how life feels once you've made the change, using all your senses.
3. **Make a plan.** You picture your first step, what could get in the way, and how you'll get past it.
4. **Practise every day.** You link the picture to something you already do, like making a cup of tea. It takes a minute or so.

The goal, the picture and the plan all come from you.

**How long it takes:** about an hour for the first session, 35 minutes for the second a week later, then short check-ins for six months.

## An example

Marcus is stopping smoking. In his first session he pictured playing football in the park with his daughter. This is from a later test chat, shortened:

> **Marcus:** I'm having a craving
>
> **Coach:** Good that you came here, Marcus. Where are you right now?
>
> **Marcus:** Home. Just made my first coffee.
>
> **Coach:** You've got a plan for this one: stay in the kitchen with it, not out the back. Now jump to the park. Jumpers down for goals, wet
> grass. You've just picked her up, and she's hanging on.
>
> **Coach:** What's happened to the craving?
>
> **Marcus:** Gone, mostly. Coffee's going cold.

Marcus is made up, so this shows how the coach talks, not proof that it works.

## Does it work?

In a [published trial](https://doi.org/10.1038/s41366-018-0122-1), 120 adults who wanted to lose weight were given either FIT or motivational
interviewing, a well-known kind of coaching without the imagery. Both groups had up to four hours of coaching over six months.

| Average weight lost | After 6 months, when coaching ended | After 12 months |
|---|---|---|
| **FIT** | 4.1 kg | 6.4 kg |
| **Motivational interviewing** | 0.7 kg | 0.7 kg |

That was one trial, about weight loss, with a human coach. This AI version hasn't been tested in a trial, so it may not work as well.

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

- **Privacy:** your notes stay in this folder. What you type goes to the company that runs your AI app. With ElevenLabs, the words of your recording go to them. Don't share your used copy.
- **Safety:** this is coaching, not therapy or medical care. If you're having a hard time or don't feel safe, please reach out to someone you
  trust, a doctor or a local helpline.
- **Reminders are new,** so check that the first one arrives.
- **If the coach doesn't start,** type "Read AGENTS.md in this folder and follow it".
- **Found a problem?** [Open an issue](https://github.com/koyohashi/functional-imagery-coach/issues). Issues are public, so leave out anything private.

This is an independent project, not made or endorsed by the researchers. [See the research behind it](method/shared/sources.md).

Free to use, change and share under the [MIT licence](LICENSE).
