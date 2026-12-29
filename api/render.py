"""Open a file as a chosen computer and turn it into a PDF and page pictures."""
import os
import re
import resource
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image

MAX_PAGES = 12
DPI = 110
LOCKS = {"author": threading.Lock(), "reader": threading.Lock()}
WORK = Path(os.environ.get("OTHER_SIDE_WORK", tempfile.gettempdir())) / "other-side-office"
OFFLINE = None

# No macros, no linked content, no updates.
SETTINGS = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop></item>
<item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="DisableMacrosExecution" oor:op="fuse"><value>true</value></prop></item>
<item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="BlockUntrustedRefererLinks" oor:op="fuse"><value>true</value></prop></item>
<item oor:path="/org.openoffice.Office.Writer/Content/Update"><prop oor:name="Link" oor:op="fuse"><value>0</value></prop></item>
</oor:items>"""


class RenderError(Exception):
    pass


def offline_prefix():
    """Run the office program without a network when the system allows it."""
    global OFFLINE
    if OFFLINE is None:
        probe = ["unshare", "-rn", "true"]
        works = shutil.which("unshare") and subprocess.run(probe, capture_output=True).returncode == 0
        OFFLINE = ["unshare", "-rn"] if works else []
    return OFFLINE


def _limits():
    os.setsid()
    resource.setrlimit(resource.RLIMIT_FSIZE, (200 << 20, 200 << 20))


def _run(cmd, env=None, timeout=60):
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, preexec_fn=_limits)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, 9)
        proc.communicate()
        raise RenderError("This file took too long to open.")
    if proc.returncode:
        raise RenderError("This file could not be opened.")
    return out


def to_pdf(source, side, config, out):
    """side is 'author' or 'reader'. config is the font setup for that computer."""
    out.mkdir(parents=True, exist_ok=True)
    profile = WORK / side
    user = profile / "user"
    if not user.exists():
        user.mkdir(parents=True)
        (user / "registrymodifications.xcu").write_text(SETTINGS)
    env = {"HOME": str(profile), "PATH": os.environ["PATH"], "FONTCONFIG_FILE": str(config), "LANG": "C.UTF-8"}
    with LOCKS[side]:
        _run(offline_prefix() + ["soffice", f"-env:UserInstallation=file://{profile}", "--headless", "--norestore",
                                 "--convert-to", "pdf", "--outdir", str(out), str(source)], env)
    pdf = out / (source.stem + ".pdf")
    if not pdf.exists():
        raise RenderError("This file could not be opened.")
    return pdf


def pictures(pdf, folder, config=None):
    folder.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, **({"FONTCONFIG_FILE": str(config)} if config else {}))
    _run(["pdftoppm", "-r", str(DPI), "-l", str(MAX_PAGES), "-png", str(pdf), str(folder / "p")], env)
    pages = []
    for i, raw in enumerate(sorted(folder.glob("p-*.png")), 1):
        img = Image.open(raw).convert("RGB")
        img.save(folder / f"{i}.webp", quality=84)
        img.convert("L").save(folder / f"{i}-print.webp", quality=84)
        raw.unlink()
        pages.append({"w": img.width, "h": img.height})
    return pages


def page_count(pdf):
    text = _run(["pdfinfo", str(pdf)]).decode("utf-8", "replace")
    return int(re.search(r"^Pages:\s+(\d+)", text, re.M).group(1))


def read_text(pdf):
    """Every line of text with its place, size and colour. Units are points."""
    raw = _run(["pdftohtml", "-xml", "-i", "-stdout", "-zoom", "1", "-l", str(MAX_PAGES), str(pdf)])
    raw = re.sub(rb"<!DOCTYPE[^>]*>", b"", raw)
    raw = re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", raw)
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        return []
    fonts, pages = {}, []
    for page in root.findall("page"):
        for f in page.findall("fontspec"):
            fonts[f.get("id")] = (float(f.get("size")), f.get("color", "#000000"))
        lines = []
        for t in page.findall("text"):
            words = "".join(t.itertext()).strip()
            if words:
                size, colour = fonts.get(t.get("font"), (0, "#000000"))
                lines.append({"text": words, "x": float(t.get("left")), "y": float(t.get("top")),
                              "w": float(t.get("width")), "h": float(t.get("height")), "size": size, "colour": colour})
        pages.append({"w": float(page.get("width")), "h": float(page.get("height")), "lines": lines})
    return pages


def pdf_fonts(pdf):
    out = _run(["pdffonts", str(pdf)]).decode("utf-8", "replace").splitlines()[2:]
    rows = []
    for line in out:
        m = re.match(r"(.{36}) (.{17}) (.{16}) (yes|no)", line)
        if m:
            rows.append({"name": re.sub(r"^[A-Z]{6}\+", "", m.group(1).strip()), "inside": m.group(4) == "yes"})
    return rows
