import http.client
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from datetime import date, timedelta

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import serve
import write_data

TODAY = date.today().isoformat()


class PretendDay(unittest.TestCase):
    def test_ticks_follow_a_pretend_day_in_data_js(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        far = json.dumps({"date": "2099-01-02", "done": True}).encode()
        self.assertIsNone(serve.check_save(far, serve.last_day(folder)))
        with open(os.path.join(folder, "data.js"), "w") as f:
            f.write(write_data.to_js({"today": "2099-01-01"}))
        self.assertEqual(serve.last_day(folder), "2099-01-02")
        self.assertEqual(serve.check_save(far, serve.last_day(folder))[0], "2099-01-02")


class Base(unittest.TestCase):
    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.folder = os.path.join(self.root, "my-goal")
        os.mkdir(self.folder)
        for name in os.listdir(HERE):
            if name.endswith((".html", ".css", ".js", ".py")) and name != "data.js":
                shutil.copy(os.path.join(HERE, name), self.folder)
        self.practice = os.path.join(self.folder, "practice.json")

    def begin(self):
        server = serve.Server(0, self.folder)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server

    def ask(self, server, method, path, body=None, headers=None, **change):
        port = server.server_address[1]
        h = {"Host": "127.0.0.1:%d" % port, "X-Goal-Token": server.token}
        if method == "POST":
            h.update({"Origin": "http://127.0.0.1:%d" % port, "Content-Type": "application/json"})
        h.update(headers or {})
        h = {k: v for k, v in h.items() if v is not None}
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            c.request(method, path, body, h)
            r = c.getresponse()
            return r.status, r.read(), r.headers
        finally:
            c.close()

    def save(self, server, body, **headers):
        body = body if isinstance(body, (bytes, str)) else json.dumps(body)
        return self.ask(server, "POST", "/api/practice", body, {k.replace("_", "-"): v for k, v in headers.items()})

    def days(self):
        with open(self.practice, encoding="utf-8") as f:
            return json.load(f)["days"]


class Saving(Base):
    def test_tick_note_undo(self):
        s = self.begin()
        self.assertEqual(json.loads(self.ask(s, "GET", "/api/practice")[1])["practice"], {"version": 1, "days": {}})
        self.assertEqual(self.save(s, {"date": TODAY, "done": True})[0], 200)
        self.assertEqual(self.save(s, {"date": TODAY, "note": "</script> é"})[0], 200)
        self.assertEqual((self.days()[TODAY]["done"], self.days()[TODAY]["note"]), (True, "</script> é"))
        self.assertEqual(self.save(s, {"date": TODAY, "done": False})[0], 200)
        self.assertEqual((self.days()[TODAY]["done"], self.days()[TODAY]["note"]), (False, "</script> é"))

    def test_two_copies_saving_at_once_lose_nothing(self):
        servers = [self.begin(), self.begin()]
        wanted = [(date.today() - timedelta(days=i)).isoformat() for i in range(40)]
        codes = []

        def go(i, day, patch):
            codes.append(self.save(servers[i % 2], {"date": day, **patch})[0])
        threads = [threading.Thread(target=go, args=(i + j, d, p)) for i, d in enumerate(wanted) for j, p in enumerate(({"done": True}, {"note": d}))]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(set(codes), {200})
        self.assertEqual({d: (e["done"], e["note"]) for d, e in self.days().items()}, {d: (True, d) for d in wanted})
        self.assertEqual([n for n in os.listdir(self.folder) if n.endswith(".tmp")], [])

    def test_damaged_file_is_left_alone(self):
        s = self.begin()
        for bad in ("{half", "[]", '{"version": 2, "days": {}}', '{"version": 1}'):
            with open(self.practice, "w") as f:
                f.write(bad)
            self.assertEqual(self.ask(s, "GET", "/api/practice")[0], 409)
            self.assertEqual(self.save(s, {"date": TODAY, "done": True})[0], 409)
            with open(self.practice) as f:
                self.assertEqual(f.read(), bad)

    def test_things_it_does_not_know_are_kept(self):
        with open(self.practice, "w") as f:
            json.dump({"version": 1, "extra": 1, "days": {"2026-01-01": {"done": True, "mood": "ok"}}}, f)
        self.save(self.begin(), {"date": "2026-01-01", "note": "x"})
        with open(self.practice) as f:
            doc = json.load(f)
        self.assertEqual((doc["extra"], doc["days"]["2026-01-01"]["mood"]), (1, "ok"))

    def test_refuses_bad_changes(self):
        s = self.begin()
        future = (date.today() + timedelta(days=3)).isoformat()
        for bad in (b"", b"{", b"[]", b"\xff", {"date": TODAY}, {"done": True}, {"date": "2026-02-30", "done": True}, {"date": future, "done": True},
                    {"date": "../x", "done": True}, {"date": TODAY, "done": 1}, {"date": TODAY, "note": "x" * 501}, {"date": TODAY, "note": 1},
                    {"date": TODAY, "done": True, "x": 1}, '{"date":"%s","note":"\\ud800"}' % TODAY, "[" * 8000):
            with self.subTest(bad=bad):
                self.assertEqual(self.save(s, bad)[0], 400)
        self.assertEqual(self.save(s, b" " * 9000)[0], 413)
        self.assertFalse(os.path.exists(self.practice))
        self.assertEqual(self.save(s, {"date": TODAY, "note": "\U0001f600" * 500})[0], 200)


class Guarding(Base):
    def test_other_sites_cannot_write(self):
        s = self.begin()
        port = s.server_address[1]
        ok = {"date": TODAY, "done": True}
        for headers in ({"Origin": "https://evil.example"}, {"Origin": "null"}, {"Origin": None}, {"Origin": "http://127.0.0.1:%d" % (port + 1)},
                        {"X_Goal_Token": None}, {"X_Goal_Token": "wrong"}, {"X_Goal_Token": "\xe9"}, {"Sec_Fetch_Site": "cross-site"}, {"Sec_Fetch_Site": "same-site"},
                        {"Host": "evil.example:%d" % port, "Origin": "http://evil.example:%d" % port}):
            with self.subTest(headers=headers):
                self.assertEqual(self.save(s, ok, **headers)[0], 403)
        self.assertEqual(self.save(s, ok, Content_Type="text/plain")[0], 415)
        self.assertFalse(os.path.exists(self.practice))
        self.assertEqual(self.save(s, ok, Host="localhost:%d" % port, Origin="http://localhost:%d" % port)[0], 200)

    def test_other_sites_cannot_read(self):
        s = self.begin()
        for path in ("/data.js", "/audio", "/api/practice", "/data.js?k=wrong", "/data.js?k=%C3%A9"):
            status, body, _ = self.ask(s, "GET", path, headers={"X-Goal-Token": None})
            self.assertEqual((path, status), (path, 403))
            self.assertNotIn(b"GOAL_DATA", body)
        self.assertEqual(self.ask(s, "GET", "/data.js?k=" + s.token, headers={"Sec-Fetch-Site": "cross-site"})[0], 403)
        self.assertEqual(self.ask(s, "GET", "/", headers={"Host": "evil.example"})[0], 403)
        status, body, headers = self.ask(s, "GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(body.count(s.token.encode()), 2)
        self.assertIsNone(headers["Access-Control-Allow-Origin"])
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])

    def test_page_works_before_there_is_any_data(self):
        s = self.begin()
        self.assertFalse(os.path.exists(os.path.join(self.folder, "data.js")))
        self.assertEqual(self.ask(s, "GET", "/data.js?k=" + s.token)[:2], (200, write_data.EMPTY.encode()))
        self.assertEqual(self.ask(s, "GET", "/api/practice")[0], 200)

    def test_only_the_page_is_served(self):
        s = self.begin()
        self.save(s, {"date": TODAY, "done": True})
        for path in ("/practice.json", "/serve.py", "/README.md", "/../my-goal/serve.py", "/%2e%2e/x", "/tests/", "/.gitignore", "/data.sample.js", "/audio/x.mp3"):
            self.assertEqual((path, self.ask(s, "GET", path)[0]), (path, 404))
        self.assertEqual(s.server_address[0], "127.0.0.1")


class Audio(Base):
    def put(self, name, file=None, content=b"0123456789"):
        path = os.path.join(self.folder, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
        with open(os.path.join(self.folder, "data.js"), "w") as f:
            f.write(write_data.PREFIX + json.dumps({"audio": {"file": file or name}}) + ";\n")

    def test_plays_whole_and_in_parts(self):
        s = self.begin()
        self.put("../audio/it's mine.mp3")
        path = "/audio?k=" + s.token
        status, body, headers = self.ask(s, "GET", path)
        self.assertEqual((status, body, headers["Content-Type"]), (200, b"0123456789", "audio/mpeg"))
        for asked, status, body in (("bytes=0-1", 206, b"01"), ("bytes=4-", 206, b"456789"), ("bytes=-3", 206, b"789"), ("bytes=8-99", 206, b"89"),
                                    ("bytes=10-", 416, b""), ("bytes=5-2", 416, b""), ("bytes=x", 200, b"0123456789"), ("bytes=-", 200, b"0123456789")):
            self.assertEqual((asked, self.ask(s, "GET", path, headers={"Range": asked})[:2]), (asked, (status, body)))
        self.assertEqual(self.ask(s, "HEAD", path)[1], b"")

    def test_nothing_outside(self):
        s = self.begin()
        path = "/audio?k=" + s.token
        self.assertEqual(self.ask(s, "GET", path)[0], 404)
        outside = tempfile.NamedTemporaryFile(suffix=".mp3")
        self.addCleanup(outside.close)
        self.put("a.mp3", file=outside.name)
        self.assertEqual(self.ask(s, "GET", path)[0], 404)
        self.put("a.mp3", file="serve.py")
        self.assertEqual(self.ask(s, "GET", path)[0], 404)
        os.symlink(outside.name, os.path.join(self.folder, "link.mp3"))
        self.put("a.mp3", file="link.mp3")
        self.assertEqual(self.ask(s, "GET", path)[0], 404)


class Running(Base):
    def run_it(self, *args):
        p = subprocess.Popen([sys.executable, os.path.join(self.folder, "serve.py"), "--no-browser", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.addCleanup(lambda: (p.poll() is None and p.kill(), p.wait(), p.stdout.close(), p.stderr.close()))
        return p, p.stdout.readline()

    def test_busy_port_second_start_and_stop(self):
        with socket.socket() as taken:
            taken.bind(("127.0.0.1", 0))
            taken.listen()
            port = str(taken.getsockname()[1])
            p, line = self.run_it("--port", port)
            self.assertIn("http://127.0.0.1:", line)
            self.assertNotIn(":%s/" % port, line)
        port = line.rsplit(":", 1)[1].strip().strip("/")
        again, said = self.run_it("--port", port)
        self.assertIn("already open", said)
        self.assertEqual(again.wait(5), 0)
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            if p is None:
                p, _ = self.run_it("--port", "0")
            time.sleep(0.2)
            p.send_signal(sig)
            self.assertEqual((sig, p.wait(5), p.stderr.read()), (sig, 0, ""))
            p = None

    def test_starter(self):
        path = serve.make_starter(self.folder)
        self.assertTrue(os.access(path, os.X_OK))


if __name__ == "__main__":
    unittest.main()
