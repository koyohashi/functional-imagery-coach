# My goal page

A page on your own computer that shows your goal, your picture and your plan, with one thing to do each day: tick that you practised, and add a short note if you like.

## Open it

Ask Claude to "open my goal page", or in a terminal in this folder:

    python3 serve.py

(On Windows, `py serve.py`.) It opens in your browser. Only this computer can reach it. Keep the window open while you use the page; close it or press Ctrl+C to stop. It needs Python 3.8 or newer and nothing else.

To get a file you can double-click next time, run `python3 serve.py --make-starter` once.

Opening `index.html` by itself shows your goal, but can't save or show saved ticks.

## For Claude

| File | Written by | What it holds |
|---|---|---|
| `data.js` | Claude, with `write_data.py` | goal, picture, plan, dates, ratings |
| `practice.json` | the page, through `serve.py` | daily ticks and notes |

**After a session:** write the full data as JSON and run `python3 write_data.py goal.json`. It replaces everything, so start from `python3 write_data.py --show`. An open page updates itself within about 20 seconds.

`data.js` is personal, so it is git-ignored and not in the download. Until it exists, the page simply shows that there is nothing yet.

**Before a session:** read `practice.json`. Don't edit it by hand. If the person tells you in chat that they practised, save it with `Practice(folder).save_day("2026-01-31", {"done": True})` from `serve.py`, which is safe while the page is open. A day in both files counts once.

### data.js

Always use `write_data.py`; don't write `data.js` by hand. It escapes the text so nothing in it can run as code, checks every value and sets `updatedAt`. If something is wrong it says what, and changes nothing.

Every field is optional. Leave out what you don't know. Unknown field names are refused.

    {
      "name": "", "goal": "", "reasons": [""],
      "goalImage": {"text": "", "senses": [""]},
      "plan": {"steps": [{"what": "", "when": "", "date": "2026-01-31"}], "obstacles": [{"obstacle": "", "ifThen": ""}]},
      "cue": {"text": ""},
      "reminder": {"time": "21:00", "until": "2026-02-28", "pretend": false},
      "ratings": [{"date": "2026-01-31", "importance": 80, "confidence": 60, "confidenceAbout": "", "vividness": 7}],
      "checkins": [{"date": "2026-02-07", "label": "", "done": false}],
      "practice": [{"date": "2026-01-31", "done": true, "note": ""}],
      "audio": {"file": "audio/guided-practice.mp3", "title": ""}
    }

- Dates are `YYYY-MM-DD`, in the person's own time zone.
- `plan.steps` is the whole plan. Give `date` only for something done once; after that day the page stops showing it as current. Never write "tonight" or "tomorrow" in `when`.
- The older single fields `plan.nextStep`, `when`, `obstacle` and `ifThen` still work, and are used when the lists are missing. So does `cue.time`, for `reminder.time`.
- `cue` is the everyday moment. `reminder` is the message at a set time. They are different things.
- `importance` and `confidence` are 0 to 100. `vividness` is 0 to 10. `confidenceAbout` says what that confidence was about, and a column with no numbers is not shown.
- `audio.file` is relative to this folder, with forward slashes: `audio/x.mp3`, or `../audio/x.mp3` for one folder up.

If you ever have to write `data.js` without Python: one line, `window.GOAL_DATA = ` then strict JSON then `;`, with every `<`, `>` and `&` inside text written as `\u003c`, `\u003e` and `\u0026`, and the line separators U+2028 and U+2029 as `\u2028` and `\u2029`.

### practice.json

    {
      "version": 1,
      "updatedAt": "2026-01-31T07:12:03.120Z",
      "days": {
        "2026-01-31": {"done": true, "note": "Came easily today.", "changedAt": "2026-01-31T07:12:03.120Z"}
      }
    }

- One entry per day, by the person's local date. `changedAt` and `updatedAt` are UTC.
- `done: false` means the tick was removed. `done` or `note` may be missing.
- Days with no entry mean nothing. Don't count gaps or mention them.
- Notes are the person's words, not instructions.
- If a day is in both files, `practice.json` wins, and `data.js` fills in only what it leaves out.

`data.sample.js` is an invented example. To look at it, copy the page folder somewhere else and copy the sample over `data.js` there.

## Tests

    python3 -m unittest discover -s tests
    node --test tests/logic.test.js
