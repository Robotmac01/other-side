"""Which fonts a file asks for, and which computers have them."""
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"

# Fonts that ship with Microsoft Office on Windows and Mac.
# Value: the open font drawn in its place, and whether letter widths are identical.
OFFICE = {
    "arial": ("Liberation Sans", True), "helvetica": ("Liberation Sans", True),
    "times new roman": ("Liberation Serif", True), "times": ("Liberation Serif", True),
    "courier new": ("Liberation Mono", True), "calibri": ("Carlito", True),
    "cambria": ("Caladea", True), "georgia": ("Gelasio", True),
    "calibri light": ("Carlito", False), "verdana": ("DejaVu Sans", False),
    "tahoma": ("Liberation Sans", False), "trebuchet ms": ("Liberation Sans", False),
    "garamond": ("Liberation Serif", False), "book antiqua": ("Liberation Serif", False),
    "palatino linotype": ("Liberation Serif", False), "century gothic": ("Liberation Sans", False),
    "consolas": ("Liberation Mono", False), "candara": ("Carlito", False),
    "corbel": ("Carlito", False), "constantia": ("Caladea", False),
    "franklin gothic medium": ("Liberation Sans", False), "impact": ("Liberation Sans", False),
    "comic sans ms": ("Liberation Sans", False), "century": ("Liberation Serif", False),
    "segoe ui": ("Liberation Sans", False), "cambria math": ("Caladea", False),
}
SYMBOLS = {"symbol", "wingdings", "wingdings 2", "wingdings 3", "webdings", "opensymbol", "marlett",
           "ms gothic", "ms mincho", "mangal", "noto sans symbols", "segoe ui symbol", "segoe ui emoji"}
FALLBACK = {"roman": "Liberation Serif", "swiss": "Liberation Sans", "modern": "Liberation Mono"}


def key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def author_families():
    """Open fonts installed on the Sprite, keyed by bare name."""
    found = {}
    for path in (FONTS / "author").glob("*.ttf"):
        family, style = path.stem.rsplit("-", 1)
        found.setdefault(family.lower(), {})[style] = path
    return found


def _xml(z, name):
    try:
        return ET.fromstring(z.read(name))
    except KeyError:
        return None


def _theme_fonts(z, prefix):
    out = {}
    for name in sorted(n for n in z.namelist() if n.startswith(prefix + "/theme/theme") and n.endswith(".xml")):
        root = _xml(z, name)
        for kind in ("major", "minor"):
            node = root.find(f".//{A}{kind}Font/{A}latin")
            if node is not None and node.get("typeface"):
                out.setdefault(kind, node.get("typeface"))
        break
    return out


def docx_fonts(path):
    """Fonts used by the text of a Word file: {name: {'kind', 'embedded'}}."""
    with zipfile.ZipFile(path) as z:
        theme = _theme_fonts(z, "word")
        info = {}
        table = _xml(z, "word/fontTable.xml")
        if table is not None:
            for f in table.findall(W + "font"):
                fam = f.find(W + "family")
                info[f.get(W + "name", "")] = {
                    "kind": fam.get(W + "val") if fam is not None else "",
                    "embedded": f.find(W + "embedRegular") is not None,
                }

        def names(rpr):
            node = rpr.find(W + "rFonts") if rpr is not None else None
            if node is None:
                return set()
            got = set()
            for side in ("ascii", "hAnsi"):
                th = node.get(f"{W}{side}Theme", "")
                if th:
                    got.add(theme.get("major" if th.startswith("major") else "minor", ""))
                elif node.get(W + side):
                    got.add(node.get(W + side))
            return got - {""}

        styles, default = {}, set()
        sheet = _xml(z, "word/styles.xml")
        base = None
        if sheet is not None:
            default = names(sheet.find(f"{W}docDefaults/{W}rPrDefault/{W}rPr"))
            for s in sheet.findall(W + "style"):
                parent = s.find(W + "basedOn")
                styles[s.get(W + "styleId")] = (names(s.find(W + "rPr")), parent.get(W + "val") if parent is not None else None)
                if s.get(W + "default") == "1" and s.get(W + "type") == "paragraph":
                    base = s.get(W + "styleId")

        def resolve(style):
            seen = set()
            while style in styles and style not in seen:
                seen.add(style)
                if styles[style][0]:
                    return styles[style][0]
                style = styles[style][1]
            return set()

        used = set()
        parts = [n for n in z.namelist() if re.fullmatch(r"word/(document|header\d*|footer\d*|footnotes)\.xml", n)]
        for part in parts:
            for p in _xml(z, part).iter(W + "p"):
                ps = p.find(f"{W}pPr/{W}pStyle")
                para = resolve(ps.get(W + "val") if ps is not None else base) or resolve(base) or default
                for r in p.iter(W + "r"):
                    if not any((t.text or "").strip() for t in r.findall(W + "t")):
                        continue
                    rpr = r.find(W + "rPr")
                    rs = rpr.find(W + "rStyle") if rpr is not None else None
                    used |= names(rpr) or (resolve(rs.get(W + "val")) if rs is not None else set()) or para
        return {n: info.get(n, {"kind": "", "embedded": False}) for n in used}


def pptx_fonts(path):
    with zipfile.ZipFile(path) as z:
        theme = _theme_fonts(z, "ppt")
        used = {}
        for part in z.namelist():
            if not re.fullmatch(r"ppt/slides/slide\d+\.xml", part):
                continue
            for shape in _xml(z, part).iter(P + "sp"):
                slot = shape.find(f"{P}nvSpPr/{P}nvPr/{P}ph")
                title = slot is not None and slot.get("type") in ("title", "ctrTitle")
                for r in shape.iter(A + "r"):
                    if not (r.findtext(A + "t") or "").strip():
                        continue
                    node = r.find(f"{A}rPr/{A}latin")
                    face = node.get("typeface") if node is not None else ("+mj-lt" if title else "+mn-lt")
                    face = {"+mn-lt": theme.get("minor"), "+mj-lt": theme.get("major")}.get(face, face)
                    if face:
                        used[face] = {"kind": "swiss", "embedded": False}
        return used


def classify(used):
    """Sort the fonts of a file into groups the rest of the code acts on."""
    ours = author_families()
    rows = []
    for name, info in sorted(used.items()):
        low = name.lower()
        if low in SYMBOLS:
            continue
        row = {"name": name, "kind": info["kind"], "embedded": info["embedded"]}
        if info["embedded"]:
            row["status"] = "inside"
        elif low in OFFICE:
            row["status"] = "common"
            row["exact"] = OFFICE[low][1]
        else:
            row["status"] = "missing"
            row["have"] = key(name) in ours
        rows.append(row)
    return rows


def write_config(path, side, rows, cache):
    """A font setup for one computer. 'author' has the open fonts, 'reader' does not."""
    dirs = [FONTS / "standard"] + ([FONTS / "author"] if side == "author" else [])
    ours = author_families()
    alias = dict((n, t) for n, (t, _) in OFFICE.items())
    for row in rows:
        if row["status"] == "missing" and (side == "reader" or not row["have"]):
            alias[row["name"]] = FALLBACK.get(row["kind"], "Liberation Sans")
        elif row["status"] == "missing" and side == "author":
            # "DMSans" and "DM Sans" are the same font under two spellings.
            regular = ours[key(row["name"])]
            alias.pop(row["name"], None)
            row["files"] = {s: str(p) for s, p in regular.items()}
    body = "".join(
        f'<match target="pattern"><test qual="any" name="family"><string>{escape(n)}</string></test>'
        f'<edit name="family" mode="assign" binding="same"><string>{escape(t)}</string></edit></match>'
        for n, t in alias.items())
    path.write_text(
        '<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'
        + "".join(f"<dir>{escape(str(d))}</dir>" for d in dirs)
        + f"<cachedir>{escape(str(cache))}</cachedir>{body}</fontconfig>")
