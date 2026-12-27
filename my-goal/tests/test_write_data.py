import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import write_data as w

NASTY = "</script><script>alert(1)</script> \"'`\\ \u2028\u2029 ${x} <!-- & \U0001f600 \u00e9"


def parsed(js):
    assert js.startswith(w.PREFIX) and js.endswith(";\n")
    return json.loads(js[len(w.PREFIX):-2])


class ToJs(unittest.TestCase):
    def test_pretend_day_must_be_a_real_day(self):
        self.assertEqual(parsed(w.to_js({"today": "2027-01-02"}))["today"], "2027-01-02")
        with self.assertRaises(w.BadData):
            w.to_js({"today": "soon"})

    def test_hostile_text_is_escaped_and_survives(self):
        js = w.to_js({"goal": NASTY, "reasons": [NASTY]})
        self.assertTrue(js.isascii())
        for bad in "<>&":
            self.assertNotIn(bad, js)
        self.assertEqual(parsed(js)["goal"], NASTY)
        self.assertEqual(parsed(js)["reasons"], [NASTY])

    def test_empty_and_null_are_fine_and_time_is_set_here(self):
        out = parsed(w.to_js({"goal": None, "plan": {"when": None}, "updatedAt": "1999"}))
        self.assertEqual(out["plan"], {})
        self.assertNotIn("goal", out)
        self.assertEqual(out["version"], 1)
        self.assertRegex(out["updatedAt"], r"^20\d\d-.*Z$")

    def test_refuses(self):
        for bad in ([], "x", {"goal": 5}, {"gaol": "x"}, {"__proto__": {}}, {"plan": {"constructor": "x"}}, {"reasons": "one"},
                    {"practice": [{"done": True}]}, {"practice": [{"date": "2026-02-30"}]}, {"practice": [{"date": "2026-01-01\n"}]},
                    {"practice": [{"date": "2026-01-01", "done": 1}]}, {"ratings": [{"date": "2026-01-01", "vividness": 11}]},
                    {"ratings": [{"date": "2026-01-01", "importance": True}]}, {"ratings": [{"date": "2026-01-01", "confidence": float("nan")}]},
                    {"plan": {"steps": [{"when": "x"}]}}, {"plan": {"steps": [{"what": "x", "date": "tonight"}]}}, {"plan": {"steps": {}}},
                    {"plan": {"obstacles": [{"ifThen": "x"}]}}, {"reminder": {"time": "9pm"}}, {"reminder": {"until": "2026-01-01"}},
                    {"version": 2}, {"version": 0}, {"goal": "\ud800"}):
            with self.subTest(bad=bad), self.assertRaises(w.BadData):
                w.to_js(bad)

    def test_whole_plan_and_the_older_single_step(self):
        new = {"plan": {"steps": [{"what": "a", "date": "2026-01-31"}, {"what": "b", "when": "Tuesdays"}],
                        "obstacles": [{"obstacle": "x", "ifThen": "y"}, {"obstacle": "z"}]}, "reminder": {"time": "21:00", "until": "2026-02-28"}}
        old = {"plan": {"nextStep": "a", "when": "b", "obstacle": "c", "ifThen": "d"}, "cue": {"text": "tea", "time": "7:10"}}
        for d in (new, old):
            got = parsed(w.to_js(d))
            self.assertEqual({k: got[k] for k in d}, d)

    def test_audio_paths(self):
        for ok in ("a.mp3", "audio/my file.m4a", "../audio/a.mp3"):
            w.to_js({"audio": {"file": ok}})
        for bad in ("", "/etc/a.mp3", "../../a.mp3", "a/../../b.mp3", "http://x/a.mp3", "..\\a.mp3", "C:/a.mp3", "../practice.json", "a.mp3\n"):
            with self.subTest(bad=bad), self.assertRaises(w.BadData):
                w.to_js({"audio": {"file": bad}})

    def test_shipped_files(self):
        self.assertEqual(w.read_js(os.path.join(HERE, "no-such-data.js")), {"version": 1})
        sample = w.read_js(os.path.join(HERE, "data.sample.js"))
        w.check_data(sample, "")
        self.assertIn("sample", sample["name"])


class Command(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.target = os.path.join(self.dir.name, "data.js")
        with open(self.target, "w") as f:
            f.write("before")
        with open(os.path.join(HERE, "write_data.py")) as f, open(os.path.join(self.dir.name, "write_data.py"), "w") as g:
            g.write(f.read())

    def run_it(self, stdin, *args):
        return subprocess.run([sys.executable, os.path.join(self.dir.name, "write_data.py"), *args], input=stdin, capture_output=True)

    def test_round_trip(self):
        r = self.run_it(json.dumps({"goal": NASTY}).encode())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(self.run_it(b"", "--show").stdout)["goal"], NASTY)

    def test_bad_input_changes_nothing(self):
        for bad in (b"", b"{", b"\xff", b'{"goal": 1}', b"[" * 200000):
            self.assertEqual(self.run_it(bad).returncode, 2)
        with open(self.target) as f:
            self.assertEqual(f.read(), "before")

    def test_failed_swap_leaves_no_litter(self):
        with mock.patch.object(w.os, "replace", side_effect=OSError), self.assertRaises(OSError):
            w.write_atomic(self.target, "after")
        self.assertEqual(sorted(os.listdir(self.dir.name)), ["data.js", "write_data.py"])


if __name__ == "__main__":
    unittest.main()
