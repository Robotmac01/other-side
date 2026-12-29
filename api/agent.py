"""The agent. A Sprites automation wakes it on a schedule.

It looks in the Box folder "Other Side/Outbox", checks every new or changed
file, repairs what it can, tests the repair, and puts the results in
"Other Side/Ready". Originals are never changed or deleted.
"""
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import box
import check
import render

TRIES = 3


def picture(report, folder):
    """Yours and theirs side by side, first two pages."""
    sides = []
    for side in ("yours", "theirs"):
        files = [folder / side / f"{n}.webp" for n in (1, 2)]
        sides.append([Image.open(f).convert("RGB") for f in files if f.exists()])
    gap, top, w, h = 24, 70, sides[0][0].width, sides[0][0].height
    cols = [len(s) for s in sides]
    out = Image.new("RGB", (sum(cols) * (w + gap) + gap * 3, h + top + gap), "#232427")
    draw = ImageDraw.Draw(out)
    font = ImageFont.truetype(str(check.fonts.FONTS / "standard/liberation/LiberationSans-Bold.ttf"), 28)
    x = gap
    for label, pages, colour in (("Your computer", sides[0], "#8f89fa"), ("Their computer", sides[1], "#f84f39")):
        draw.text((x, 20), label, fill=colour, font=font)
        for page in pages:
            out.paste(page.resize((w, h)), (x, top))
            x += w + gap
        x += gap
    target = folder / "compare.png"
    out.save(target)
    return target.read_bytes()


def summary(report):
    lines = [report["name"], ""]
    lines.append("This looks different on another computer." if report["verdict"] == "different" else "This looks the same on another computer.")
    for f in report["findings"]:
        lines.append(f"- {f['title']}. {f.get('detail', '')}".rstrip())
    lines += [f"- {n}" for n in report["notes"]]
    if report.get("fixed"):
        lines += ["", "The safe Word copy was opened again on the other computer and matched yours."]
    return "\n".join(lines) + "\n"


def handle(store, ready, item):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        source = tmp / ("source" + Path(item["name"]).suffix.lower())
        source.write_bytes(store.download(item["id"]))
        stem = Path(item["name"]).stem
        try:
            report = check.run(source, tmp / "out", item["name"])
        except (check.BadFile, render.RenderError) as e:
            store.upload(ready, f"{stem} (could not check).txt", f"{item['name']}\n\n{e}\n".encode())
            return False
        store.upload(ready, f"{stem} (what they see).png", picture(report, tmp / "out"))
        store.upload(ready, f"{stem} (report).txt", summary(report).encode())
        for copy in report["copies"]:
            store.upload(ready, copy["name"], (tmp / "out" / copy["file"]).read_bytes())
        return bool(report.get("fixed"))


def run(store=None):
    state = box.load()
    try:
        store = store or box.Box()
        home = store.folder("0", "Other Side")
        outbox, ready = store.folder(home, "Outbox"), store.folder(home, "Ready")
        state["connected"] = True
    except (box.BoxError, OSError) as e:
        state["connected"] = False
        box.save(state)
        print(f"Box is not reachable: {e}", file=sys.stderr)
        return 1
    worked = 0
    for item in store.items(outbox):
        if item["type"] != "file" or Path(item["name"]).suffix.lower() not in check.KINDS:
            continue
        mark = state["seen"].get(item["id"], {})
        if mark.get("sha1") == item["sha1"] and (mark.get("done") or mark.get("tries", 0) >= TRIES):
            continue
        tries = mark.get("tries", 0) + 1 if mark.get("sha1") == item["sha1"] else 1
        try:
            repaired = handle(store, ready, item)
            state["seen"][item["id"]] = {"sha1": item["sha1"], "done": True}
            state["checked"] += 1
            state["repaired"] += int(repaired)
            worked += 1
        except Exception as e:  # one bad file must not stop the rest
            state["seen"][item["id"]] = {"sha1": item["sha1"], "tries": tries}
            print(f"{item['name']}: {e}", file=sys.stderr)
        box.save(state)
    state["last_run"] = int(time.time())
    box.save(state)
    print(f"Checked {worked} new file(s).")
    return 0


if __name__ == "__main__":
    sys.exit(run())
