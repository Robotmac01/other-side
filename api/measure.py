"""Compare two versions of a file. Everything here is counted, nothing is guessed."""
import colorsys

from PIL import Image

PHONE = 390          # width of a common phone screen, in CSS pixels
READABLE = 9         # below this, phone text needs zooming
FAINT = 3.0          # contrast ratio below which printed text is hard to read


def rows(page):
    """Group pieces of text that sit on the same line."""
    out = []
    for item in sorted(page["lines"], key=lambda t: (t["y"], t["x"])):
        middle = item["y"] + item["h"] / 2
        if out and abs(out[-1]["m"] - middle) < item["h"] * 0.4:
            out[-1]["text"] += " " + item["text"]
        else:
            out.append({"m": middle, "text": item["text"]})
    return [r["text"] for r in out]


def moved(yours, theirs):
    """The first line that has slipped to a later page."""
    where = {}
    for n, page in enumerate(yours, 1):
        for line in rows(page):
            where.setdefault(" ".join(line.split()[:3]), n)
    for n, page in enumerate(theirs, 1):
        for line in rows(page):
            start = " ".join(line.split()[:3])
            if len(start) > 5 and start in where and where[start] < n:
                return {"text": line[:60], "from": where[start], "to": n}
    return None


def wrapped(yours, theirs):
    """How many lines now break in a different place."""
    a = {r for p in yours for r in rows(p)}
    b = [r for p in theirs for r in rows(p)]
    return sum(1 for r in b if r not in a), len(b)


def cut_off(pages):
    """Lines that run past the edge of the page."""
    return [t["text"][:60] for p in pages for t in p["lines"]
            if t["x"] + t["w"] > p["w"] + 2 or t["y"] + t["h"] > p["h"] + 2 or t["x"] < -2]


def phone(pages):
    """Height of ordinary text when a page is fitted to a phone screen."""
    weight = {}
    for p in pages:
        for t in p["lines"]:
            px = round(t["size"] * PHONE / p["w"], 1)
            weight[px] = weight.get(px, 0) + len(t["text"])
    if not weight:
        return None
    half, run = sum(weight.values()) / 2, 0
    for px in sorted(weight):
        run += weight[px]
        if run >= half:
            return {"px": px, "readable": px >= READABLE}


def _lum(v):
    v /= 255
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def _rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def _grey(rgb):
    return round(0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2])


def print_check(pages, folder):
    """Text that fades, and colours that turn into the same grey, on a black and white printer."""
    faint, used = [], {}
    for n, p in enumerate(pages, 1):
        file = folder / f"{n}-print.webp"
        if not file.exists():
            break
        img = Image.open(file).convert("L")
        k = img.width / p["w"]
        for t in p["lines"]:
            box = [max(0, int(v * k)) for v in (t["x"], t["y"], t["x"] + t["w"], t["y"] + t["h"])]
            box[2], box[3] = min(box[2], img.width), min(box[3], img.height)
            if box[2] <= box[0] or box[3] <= box[1]:
                continue
            hist = img.crop(box).histogram()
            paper = hist.index(max(hist))
            rgb = _rgb(t["colour"])
            hi, lo = sorted((_lum(paper), _lum(_grey(rgb))), reverse=True)
            if (hi + 0.05) / (lo + 0.05) < FAINT:
                faint.append(t["text"][:60])
            h, _, s = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
            if s > 0.35 and 25 < _grey(rgb) < 225:
                used.setdefault(t["colour"], (h, _grey(rgb), t["text"][:40]))
    same = None
    items = list(used.items())
    for i, (ca, a) in enumerate(items):
        for cb, b in items[i + 1:]:
            apart = min(abs(a[0] - b[0]), 1 - abs(a[0] - b[0]))
            if apart > 0.14 and abs(a[1] - b[1]) < 18:
                same = {"a": {"colour": ca, "text": a[2]}, "b": {"colour": cb, "text": b[2]}}
                break
        if same:
            break
    return {"faint": faint, "same": same}
