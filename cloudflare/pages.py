"""Save the sample's pages as text positions, taken from the PDFs a real check made."""
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))
import check  # noqa: E402
import fonts  # noqa: E402
import render  # noqa: E402
from xml.etree import ElementTree as ET  # noqa: E402

source = ROOT / "samples/sample-cv.docx"
out = {}
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    rows = fonts.classify(fonts.docx_fonts(source))
    for side in ("author", "reader"):
        fonts.write_config(tmp / side, side, rows, render.WORK / f"fc-{side}")
        pdf = render.to_pdf(source, side, tmp / side, tmp / ("o" + side))
        raw = re.sub(rb"<!DOCTYPE[^>]*>", b"", render._run(["pdftohtml", "-xml", "-i", "-stdout", "-zoom", "1", "-fontfullname", str(pdf)]))
        spec, pages = {}, []
        for page in ET.fromstring(raw).findall("page"):
            for f in page.findall("fontspec"):
                spec[f.get("id")] = f
            lines = []
            for t in page.findall("text"):
                words = "".join(t.itertext())
                if not words.strip():
                    continue
                f = spec[t.get("font")]
                lines.append([words, int(t.get("left")), int(t.get("top")), int(t.get("width")), int(t.get("height")),
                              float(f.get("size")), f.get("color"), int("Bold" in f.get("family"))])
            pages.append(lines)
        out["yours" if side == "author" else "theirs"] = pages
print(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
