"""The whole check: open twice, compare, repair, open again."""
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

import fonts
import measure
import render
import repair

MAX_BYTES = 10 << 20
MAX_UNPACKED = 150 << 20
KINDS = {".docx": "word", ".pptx": "slides", ".pdf": "pdf"}


class BadFile(Exception):
    pass


def inspect(path):
    kind = KINDS.get(path.suffix.lower())
    if not kind:
        raise BadFile("Send a Word file (.docx), slides (.pptx) or a PDF.")
    if path.stat().st_size > MAX_BYTES:
        raise BadFile("This file is over 10 MB.")
    if kind == "pdf":
        if path.read_bytes()[:5] != b"%PDF-":
            raise BadFile("This is not a real PDF.")
        return kind
    try:
        with zipfile.ZipFile(path) as z:
            if sum(i.file_size for i in z.infolist()) > MAX_UNPACKED or len(z.infolist()) > 3000:
                raise BadFile("This file unpacks to something far too large.")
            need = "word/document.xml" if kind == "word" else "ppt/presentation.xml"
            if need not in z.namelist():
                raise BadFile("This file is damaged or is not what its name says.")
            for part in z.namelist():
                if part.endswith((".xml", ".rels")) and b"<!DOCTYPE" in z.read(part)[:2000]:
                    raise BadFile("This file contains something unsafe.")
    except zipfile.BadZipFile:
        raise BadFile("This file is damaged, locked with a password, or is an old .doc renamed.")
    return kind


def word_page_count(path):
    """The page count Word itself saved in the file, if it did."""
    with zipfile.ZipFile(path) as z:
        if "docProps/app.xml" not in z.namelist():
            return None
        text = z.read("docProps/app.xml").decode("utf-8", "replace")
    if "Microsoft Office Word" not in text and "Microsoft Macintosh Word" not in text:
        return None
    m = re.search(r"<Pages>(\d+)</Pages>", text)
    return int(m.group(1)) if m else None


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def side_of(pdf, folder, config=None):
    text = render.read_text(pdf)
    return {"count": render.page_count(pdf), "pages": render.pictures(pdf, folder, config), "text": text}


def findings(kind, rows, yours, theirs, folder):
    out = []
    unit = "slide" if kind == "slides" else "page"
    gone = [r["name"] for r in rows if r["status"] == "missing"]
    if yours["count"] != theirs["count"]:
        out.append({"level": "bad", "title": f"{plural(yours['count'], unit).capitalize()} becomes {plural(theirs['count'], unit)}"})
        slip = measure.moved(yours["text"], theirs["text"])
        if slip:
            out[-1]["detail"] = f"\"{slip['text']}\" moves from page {slip['from']} to page {slip['to']}."
    if gone:
        new, total = measure.wrapped(yours["text"], theirs["text"])
        out.append({"level": "bad", "title": ("Font missing: " if len(gone) == 1 else "Fonts missing: ") + ", ".join(gone),
                    "detail": f"Most computers do not have {'it' if len(gone) == 1 else 'them'}. "
                              + (f"{new} of {plural(total, 'line')} break in a different place." if new else "The letters change but the lines stay put.")})
    lost = [t for t in measure.cut_off(theirs["text"]) if t not in measure.cut_off(yours["text"])]
    if lost:
        out.append({"level": "bad", "title": "Text runs off the " + unit, "detail": f"\"{lost[0]}\""})
    ink = measure.print_check(yours["text"], folder / "yours")
    if ink["faint"]:
        out.append({"level": "warn", "title": "Hard to read when printed in black and white",
                    "detail": f"{plural(len(ink['faint']), 'line')}, starting with \"{ink['faint'][0]}\"", "view": "print"})
    if ink["same"]:
        out.append({"level": "warn", "title": "Two colours print as the same grey",
                    "detail": f"\"{ink['same']['a']['text']}\" and \"{ink['same']['b']['text']}\"", "view": "print",
                    "colours": [ink["same"]["a"]["colour"], ink["same"]["b"]["colour"]]})
    small = measure.phone(yours["text"])
    if small and not small["readable"]:
        out.append({"level": "note", "title": "Needs zooming on a phone",
                    "detail": f"Most of the text is {small['px']} pixels tall when the {unit} fits the screen.", "view": "phone"})
    return out


def run(source, folder, name=None, step=lambda s: None):
    """Check one file. Writes pictures and safe copies into folder and returns the report."""
    source, folder = Path(source), Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    kind = inspect(source)
    shown = name or source.name
    report = {"name": shown, "kind": kind, "copies": [], "notes": []}

    if kind == "pdf":
        step("Opening it on both computers")
        listed = render.pdf_fonts(source)
        rows = [{"name": f["name"], "status": "inside" if f["inside"] else "missing", "have": False, "kind": "", "embedded": f["inside"]}
                for f in listed if f["inside"] or f["name"].split("-")[0].split(",")[0].lower() not in
                {"helvetica", "arial", "times", "courier", "symbol", "zapfdingbats", "timesnewroman", "arialmt", "timesnewromanpsmt"}]
        fonts.write_config(folder / "reader.conf", "reader", [], folder / "fc")
        yours = side_of(source, folder / "yours")
        theirs = side_of(source, folder / "theirs", folder / "reader.conf")
        found = [f for f in findings(kind, [], yours, theirs, folder)]
        loose = [r["name"] for r in rows if r["status"] == "missing"]
        if loose:
            found.insert(0, {"level": "bad", "title": "Fonts not saved inside the PDF: " + ", ".join(loose[:3]),
                             "detail": "Each computer will pick its own replacement. Export the PDF again with fonts embedded."})
    else:
        used = fonts.docx_fonts(source) if kind == "word" else fonts.pptx_fonts(source)
        rows = fonts.classify(used)
        for side in ("author", "reader"):
            fonts.write_config(folder / f"{side}.conf", side, rows, render.WORK / f"fc-{side}")
        safe_name = folder / ("file" + source.suffix.lower())
        shutil.copy(source, safe_name)
        step("Opening it on your computer")
        pdf_a = render.to_pdf(safe_name, "author", folder / "author.conf", folder / "a")
        step("Opening it on theirs")
        pdf_b = render.to_pdf(safe_name, "reader", folder / "reader.conf", folder / "b")
        step("Comparing the two")
        yours, theirs = side_of(pdf_a, folder / "yours"), side_of(pdf_b, folder / "theirs")
        found = findings(kind, rows, yours, theirs, folder)

        unknown = [r["name"] for r in rows if r["status"] == "missing" and not r["have"]]
        close = [r["name"] for r in rows if r["status"] == "common" and not r["exact"]]
        if unknown:
            report["notes"].append(f"We do not have {', '.join(unknown)} either, so your side is drawn with a stand-in.")
            counted = word_page_count(source) if kind == "word" else None
            if counted and counted != theirs["count"]:
                report["notes"].append(f"Word last counted {plural(counted, 'page')} on your computer.")
        if close:
            report["notes"].append(f"{', '.join(close)} is drawn with a close match on both sides.")

        stem = Path(shown).stem
        fixable = {r["name"]: r["files"] for r in rows if r["status"] == "missing" and r["have"]}
        if kind == "word" and fixable:
            step("Making a safe copy and testing it")
            fixed = folder / "safe.docx"
            carried = repair.carry_fonts(source, fixed, fixable)
            if carried:
                again = render.to_pdf(fixed, "reader", folder / "reader.conf", folder / "c")
                result = side_of(again, folder / "fixed")
                broke, _ = measure.wrapped(yours["text"], result["text"])
                same = result["count"] == yours["count"] and broke == 0
                if same:
                    report["fixed"] = {"count": result["count"], "pages": result["pages"]}
                    report["copies"].append({"file": "safe.docx", "label": "Word file with fonts inside",
                                             "name": f"{stem} (safe).docx", "tested": True})
        if not unknown:
            shutil.copy(pdf_a, folder / "safe.pdf")
            report["copies"].append({"file": "safe.pdf", "label": "PDF", "name": f"{stem}.pdf", "tested": False})

    bad = [f for f in found if f["level"] == "bad"]
    report.update(verdict="different" if bad else "same", findings=found, fonts=[{k: r.get(k) for k in ("name", "status")} for r in rows],
                  yours={k: yours[k] for k in ("count", "pages")}, theirs={k: theirs[k] for k in ("count", "pages")})
    for scrap in ("a", "b", "c", "fc"):
        shutil.rmtree(folder / scrap, ignore_errors=True)
    for scrap in list(folder.glob("*.conf")) + list(folder.glob("file.*")):
        scrap.unlink()
    (folder / "report.json").write_text(json.dumps(report))
    return report


if __name__ == "__main__":
    result = run(sys.argv[1], sys.argv[2], step=lambda s: print(s, file=sys.stderr))
    print(json.dumps(result, indent=1))
