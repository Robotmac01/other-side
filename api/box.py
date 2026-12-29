"""Box, through the Sprites connector. No key is ever on this machine.

The gateway recognises the Sprite and adds the Box credential itself, so no
request here carries an Authorization header.
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

GATEWAY = os.environ.get("SPRITE_GATEWAY", "http://sprite.internal/v1/gateway")
STATE = Path(os.environ.get("OTHER_SIDE_DATA", Path(__file__).resolve().parent.parent / "data")) / "box.json"


class BoxError(Exception):
    def __init__(self, code, text):
        super().__init__(f"Box answered {code}: {text[:200]}")
        self.code, self.text = code, text


def load():
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {"seen": {}, "checked": 0, "repaired": 0, "last_run": None, "connected": False}


def save(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    part = STATE.with_suffix(".part")
    part.write_text(json.dumps(state))
    part.replace(STATE)


def status():
    """Safe to show in public: counts only, never file names."""
    s = load()
    return {k: s.get(k) for k in ("connected", "checked", "repaired", "last_run")}


def _find_base(node):
    """Pick the Box address out of the gateway's list, whatever its shape."""
    if isinstance(node, str):
        return node.rstrip("/") if "/gateway/box/" in node and node.startswith("http") and " " not in node else None
    for child in node.values() if isinstance(node, dict) else node if isinstance(node, list) else []:
        found = _find_base(child)
        if found:
            return found
    return None


class Box:
    def __init__(self, base=None):
        self.base = (base or os.environ.get("BOX_GATEWAY_URL") or self.discover()).rstrip("/")

    @staticmethod
    def discover():
        with urllib.request.urlopen(f"{GATEWAY}/list?provider=box", timeout=15) as r:
            base = _find_base(json.load(r))
        if not base:
            raise BoxError(404, "The Box connector is not connected to this Sprite.")
        return base

    def call(self, method, path, body=None, kind="application/json", raw=False):
        data = json.dumps(body).encode() if isinstance(body, dict) else body
        req = urllib.request.Request(f"{self.base}/{path}", data=data, method=method)
        if data is not None:
            req.add_header("Content-Type", kind)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                got = r.read()
        except urllib.error.HTTPError as e:
            raise BoxError(e.code, e.read().decode("utf-8", "replace")) from None
        return got if raw else json.loads(got or b"{}")

    def items(self, folder):
        out, offset = [], 0
        while True:
            page = self.call("GET", f"2.0/folders/{folder}/items?limit=200&offset={offset}&fields=id,type,name,sha1,size")
            out += page["entries"]
            offset += 200
            if offset >= page.get("total_count", 0):
                return out

    def folder(self, parent, name):
        for item in self.items(parent):
            if item["type"] == "folder" and item["name"] == name:
                return item["id"]
        return self.call("POST", "2.0/folders", {"name": name, "parent": {"id": parent}})["id"]

    def download(self, file_id):
        return self.call("GET", f"2.0/files/{file_id}/content", raw=True)

    def upload(self, folder, name, data):
        """Add a file. If the name is taken, add a new version of that file."""
        try:
            return self._send("upload/files/content", {"name": name, "parent": {"id": folder}}, name, data)
        except BoxError as e:
            if e.code != 409:
                raise
        old = next(i for i in self.items(folder) if i["name"] == name)
        return self._send(f"upload/files/{old['id']}/content", {"name": name}, name, data)

    def _send(self, path, attributes, name, data):
        edge = uuid.uuid4().hex
        safe = urllib.parse.quote(name)
        body = (f'--{edge}\r\nContent-Disposition: form-data; name="attributes"\r\n\r\n{json.dumps(attributes)}\r\n'
                f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="{safe}"\r\n'
                f"Content-Type: application/octet-stream\r\n\r\n").encode() + data + f"\r\n--{edge}--\r\n".encode()
        return self.call("POST", path, body, f"multipart/form-data; boundary={edge}")
