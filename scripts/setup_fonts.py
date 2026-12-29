"""Build the two font sets.

fonts/author    open fonts people put in CVs and slides, as static files
fonts/standard  only fonts that match what Office computers already have

Run once: python3 scripts/setup_fonts.py
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "fonts"
SYSTEM = Path("/usr/share/fonts/truetype")
STYLES = [("Regular", 400, False), ("Bold", 700, False), ("Italic", 400, True), ("BoldItalic", 700, True)]


def set_names(font, family, style):
    pretty = {"BoldItalic": "Bold Italic"}.get(style, style)
    names = font["name"]
    names.names = [n for n in names.names if n.nameID not in (1, 2, 3, 4, 6, 16, 17, 21, 22, 25)]
    ps = re.sub(r"[^A-Za-z0-9]", "", family) + "-" + style
    for nid, value in ((1, family), (2, pretty), (3, ps), (4, f"{family} {pretty}"), (6, ps)):
        names.setName(value, nid, 3, 1, 0x409)
        names.setName(value, nid, 1, 0, 0)
    bold, italic = "Bold" in style, "Italic" in style
    font["OS/2"].usWeightClass = 700 if bold else 400
    sel = font["OS/2"].fsSelection & ~0b1100001
    font["OS/2"].fsSelection = sel | (0x20 if bold else 0) | (1 if italic else 0) | (0 if bold or italic else 0x40)
    font["head"].macStyle = (1 if bold else 0) | (2 if italic else 0)


def build_family(folder, dest):
    files = sorted(folder.glob("*.ttf"))
    if not files:
        return 0
    meta = (folder / "METADATA.pb").read_text()
    family = re.search(r'^name: "([^"]+)"', meta, re.M).group(1)
    made = 0
    for style, weight, italic in STYLES:
        variable = [f for f in files if "[" in f.name and ("-Italic" in f.name) == italic]
        if variable:
            font = TTFont(variable[0])
            axes = {a.axisTag: a for a in font["fvar"].axes}
            if style.startswith("Bold") and "wght" not in axes:
                continue
            where = {t: a.defaultValue for t, a in axes.items()}
            if "wght" in axes:
                where["wght"] = max(axes["wght"].minValue, min(weight, axes["wght"].maxValue))
            font = instancer.instantiateVariableFont(font, where)
        else:
            static = [f for f in files if f.stem.endswith("-" + style)]
            if not static:
                continue
            font = TTFont(static[0])
        set_names(font, family, style)
        font.save(dest / f"{re.sub(r'[^A-Za-z0-9]', '', family)}-{style}.ttf")
        made += 1
    return made


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "author").mkdir(parents=True)
    (OUT / "standard").mkdir()
    for name in ("liberation", "crosextra", "dejavu"):
        source = SYSTEM / name
        if not source.is_dir():
            sys.exit(f"Missing {source}. Install fonts-liberation fonts-crosextra-carlito fonts-crosextra-caladea fonts-dejavu-core")
        shutil.copytree(source, OUT / "standard" / name)
    wanted = (ROOT / "scripts/fonts.txt").read_text().split()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse",
                        "https://github.com/google/fonts.git", tmp], check=True)
        paths = [f"/{lic}/{n}/" for n in wanted for lic in ("ofl", "apache", "ufl")]
        subprocess.run(["git", "-C", tmp, "sparse-checkout", "set", "--no-cone", *paths], check=True)
        for name in wanted:
            folder = next((Path(tmp) / lic / name for lic in ("ofl", "apache", "ufl")
                           if (Path(tmp) / lic / name).is_dir()), None)
            count = build_family(folder, OUT / "author") if folder else 0
            print(f"{name}: {count or 'not found'}")
    # Gelasio has the same letter widths as Georgia, so both sides may use it for Georgia.
    for f in (OUT / "author").glob("Gelasio-*.ttf"):
        shutil.copy(f, OUT / "standard" / f.name)


if __name__ == "__main__":
    main()
