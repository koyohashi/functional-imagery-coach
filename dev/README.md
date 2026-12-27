# For people changing this project

Not in the zip. Needs only Python 3.9 or later.

- `python3 dev/test_all.py` runs every test. No network, no real Reminders, no key, no credits.
- `python3 -m unittest discover -s my-goal/tests` and `node --test my-goal/tests/logic.test.js` test the page.
- `python3 dev/build.py` makes `dist/functional-imagery-coach.zip` and stops if it finds a name, key, email or local path.
- A file called `TEST-MODE` in the top folder makes reminders pretend, for trying a whole session safely.
- To try later sessions, set a pretend date: `FIT_COACH_TODAY=2027-01-31` (or `2027-01-31T09:00`) before each command. It only works
  beside a real `TEST-MODE` file. Sessions, reminders and the page all use it. It is for developers, so keep it out of what ships.
- Keep the method in your own words. See "Copyright" in `method/shared/sources.md`.
