import http.client
import json
import sys
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))
import server  # noqa: E402


class Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        threading.Thread(target=server.worker, daemon=True).start()
        cls.web = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=cls.web.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.web.shutdown()
        cls.web.server_close()

    def setUp(self):
        server.recent.clear()

    def call(self, method, path, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.web.server_port, timeout=60)
        c.request(method, path, body, headers or {})
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, data

    def finish(self, job):
        for _ in range(200):
            data = json.loads(self.call("GET", f"/api/check/{job}")[1])
            if data["state"] != "working":
                return data
            time.sleep(0.1)

    def test_upload_to_download(self):
        cv = (ROOT / "samples/sample-cv.docx").read_bytes()
        code, data = self.call("POST", "/api/check", cv, {"X-File-Name": "My%20CV.docx"})
        self.assertEqual(code, 202)
        job = json.loads(data)["id"]
        done = self.finish(job)
        self.assertEqual(done["report"]["theirs"]["count"], 2)
        self.assertEqual(self.call("GET", f"/api/check/{job}/theirs/2.webp")[0], 200)
        self.assertEqual(self.call("GET", f"/api/check/{job}/safe.docx")[1][:2], b"PK")
        self.assertEqual(self.call("GET", f"/api/check/{job}/report.json")[0], 404)
        self.assertEqual(self.call("GET", f"/api/check/{job}/../../etc/passwd")[0], 404)
        self.assertEqual(server.sweep(time.time() + server.KEEP + 1), len([job]))
        self.assertFalse((server.STORE / job).exists(), "files are deleted")
        self.assertEqual(self.call("GET", f"/api/check/{job}")[0], 404)

    def test_bad_requests(self):
        self.assertEqual(self.call("POST", "/api/check", b"x", {"X-File-Name": "a.exe"})[0], 415)
        self.assertEqual(self.call("POST", "/api/check", b"", {"X-File-Name": "a.pdf"})[0], 413)
        self.assertEqual(self.call("GET", "/api/check/" + "a" * 16)[0], 404)
        self.assertEqual(self.call("GET", "/../api/server.py")[0], 404)

    def test_hourly_limit(self):
        server.recent["127.0.0.1"] = [time.time()] * server.PER_HOUR
        self.assertEqual(self.call("POST", "/api/sample/cv")[0], 429)


if __name__ == "__main__":
    unittest.main()
