"""The agent against a stand-in for the Sprites gateway that speaks Box's API."""
import json
import os
import re
import sys
import tempfile
import threading
import unittest
from email import message_from_bytes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))
import agent  # noqa: E402
import box  # noqa: E402


class Gateway(BaseHTTPRequestHandler):
    items, headers_seen, number = {}, [], 100

    def log_message(self, *a):
        pass

    def reply(self, code, body):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def add(self, kind, name, parent, data=b""):
        Gateway.number += 1
        i = str(Gateway.number)
        self.items[i] = {"id": i, "type": kind, "name": name, "parent": parent, "data": data, "sha1": str(hash(data))}
        return self.items[i]

    def do_GET(self):
        self.headers_seen.append(dict(self.headers))
        if self.path.startswith("/gw/list"):
            base = f"http://127.0.0.1:{self.server.server_port}/gateway/box/conn_1"
            return self.reply(200, {"connected": [{"provider": "box", "gateway_base_url": base}]})
        m = re.search(r"/2.0/folders/(\d+)/items", self.path)
        if m:
            got = [{k: i[k] for k in ("id", "type", "name", "sha1")} for i in self.items.values() if i["parent"] == m.group(1)]
            return self.reply(200, {"entries": got, "total_count": len(got)})
        m = re.search(r"/2.0/files/(\d+)/content", self.path)
        self.reply(200, self.items[m.group(1)]["data"]) if m else self.reply(404, {})

    def do_POST(self):
        self.headers_seen.append(dict(self.headers))
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path.endswith("/2.0/folders"):
            want = json.loads(body)
            return self.reply(201, {"id": self.add("folder", want["name"], want["parent"]["id"])["id"]})
        parts = message_from_bytes(b"Content-Type: " + self.headers["Content-Type"].encode() + b"\r\n\r\n" + body).get_payload()
        want, data = json.loads(parts[0].get_payload()), parts[1].get_payload(decode=True)
        m = re.search(r"/upload/files/(\d+)/content", self.path)
        if m:
            self.items[m.group(1)].update(data=data)
            return self.reply(201, {})
        if any(i["name"] == want["name"] and i["parent"] == want["parent"]["id"] for i in self.items.values()):
            return self.reply(409, {"code": "item_name_in_use"})
        self.add("file", want["name"], want["parent"]["id"], data)
        self.reply(201, {})


class Agent(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        box.STATE = Path(self.tmp.name) / "box.json"
        Gateway.items, Gateway.headers_seen = {}, []
        self.web = ThreadingHTTPServer(("127.0.0.1", 0), Gateway)
        threading.Thread(target=self.web.serve_forever, daemon=True).start()
        box.GATEWAY = f"http://127.0.0.1:{self.web.server_port}/gw"

    def tearDown(self):
        self.web.shutdown()
        self.web.server_close()
        self.tmp.cleanup()

    def names(self, folder):
        ids = [i["id"] for i in Gateway.items.values() if i["name"] == folder]
        return sorted(i["name"] for i in Gateway.items.values() if i["parent"] in ids)

    def put(self, name, data):
        outbox = next(i["id"] for i in Gateway.items.values() if i["name"] == "Outbox")
        Gateway.number += 1
        i = str(Gateway.number)
        Gateway.items[i] = {"id": i, "type": "file", "name": name, "parent": outbox, "data": data, "sha1": str(hash(data))}
        return i

    def test_full_round(self):
        self.assertEqual(agent.run(), 0)
        self.assertEqual(self.names("Other Side"), ["Outbox", "Ready"])
        cv = (ROOT / "samples/sample-cv.docx").read_bytes()
        mine = self.put("My CV.docx", cv)
        self.put("broken.docx", b"nope")
        agent.run()
        self.assertEqual(self.names("Ready"), ["My CV (report).txt", "My CV (safe).docx", "My CV (what they see).png",
                                               "My CV.pdf", "broken (could not check).txt"])
        self.assertEqual(Gateway.items[mine]["data"], cv, "the original must not change")
        self.assertEqual((box.status()["checked"], box.status()["repaired"]), (2, 1))
        agent.run()
        self.assertEqual(box.status()["checked"], 2, "a file is checked once")
        Gateway.items[mine]["sha1"] = "changed"
        agent.run()
        self.assertEqual(len(self.names("Ready")), 5, "a changed file updates its results")
        self.assertFalse([h for h in Gateway.headers_seen if "Authorization" in h], "no key is ever sent")

    def test_no_connector(self):
        box.GATEWAY = "http://127.0.0.1:1/gw"
        self.assertEqual(agent.run(), 1)
        self.assertFalse(box.status()["connected"])


if __name__ == "__main__":
    unittest.main()
