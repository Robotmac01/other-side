"""The rule at the heart of it: same file, two computers, counted differences."""
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))
import check  # noqa: E402
import fonts  # noqa: E402
import measure  # noqa: E402
import render  # noqa: E402
import repair  # noqa: E402

SAMPLES = ROOT / "samples"


def rezip(source, target, change):
    with zipfile.ZipFile(source) as a, zipfile.ZipFile(target, "w") as b:
        parts = {n: a.read(n) for n in a.namelist()}
        change(parts)
        for n, d in parts.items():
            b.writestr(n, d)


class Real(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        cls.cv = check.run(SAMPLES / "sample-cv.docx", cls.dir / "cv")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_missing_font_changes_the_page_count(self):
        self.assertEqual((self.cv["yours"]["count"], self.cv["theirs"]["count"]), (1, 2))
        self.assertEqual(self.cv["verdict"], "different")

    def test_safe_copy_matches_on_the_other_computer(self):
        self.assertEqual(self.cv["fixed"]["count"], 1)
        self.assertTrue(self.cv["copies"][0]["tested"])

    def test_safe_copy_is_the_reason_it_matches(self):
        """Take the fonts back out and the problem must return."""
        plain = self.dir / "stripped.docx"

        def strip(parts):
            for n in [n for n in parts if n.endswith(".odttf")]:
                parts[n] = b"\0" * 64
        rezip(self.dir / "cv/safe.docx", plain, strip)
        rows = fonts.classify({"Josefin Sans": {"kind": "", "embedded": False}})
        conf = self.dir / "r.conf"
        fonts.write_config(conf, "reader", rows, render.WORK / "fc-reader")
        self.assertEqual(render.page_count(render.to_pdf(plain, "reader", conf, self.dir / "s")), 2)

    def test_common_font_gives_no_false_alarm(self):
        r = check.run(SAMPLES / "sample-cv-arial.docx", self.dir / "arial")
        self.assertEqual(r["verdict"], "same")
        self.assertNotIn("fixed", r)

    def test_slides(self):
        r = check.run(SAMPLES / "sample-slides.pptx", self.dir / "slides")
        self.assertEqual([f["name"] for f in r["fonts"]], ["Oswald"])
        self.assertEqual(r["verdict"], "different")

    def test_pdf_with_fonts_inside_is_the_same(self):
        r = check.run(self.dir / "cv/safe.pdf", self.dir / "pdf")
        self.assertEqual(r["verdict"], "same")

    def test_unknown_font_is_admitted(self):
        odd = self.dir / "odd.docx"

        def swap(parts):
            for n in parts:
                if n.endswith(".xml"):
                    parts[n] = parts[n].replace(b"Josefin Sans", b"Nobody Has This")
        rezip(SAMPLES / "sample-cv.docx", odd, swap)
        r = check.run(odd, self.dir / "odd")
        self.assertIn("We do not have Nobody Has This either", r["notes"][0])
        self.assertEqual(r["copies"], [])

    def test_office_program_has_no_network(self):
        if not render.offline_prefix():
            self.skipTest("this system does not allow it")
        out = render._run(render.offline_prefix() + ["cat", "/proc/net/dev"]).decode()
        self.assertNotIn("eth0", out)


class Abuse(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def refuse(self, name, data):
        p = self.dir / name
        p.write_bytes(data)
        with self.assertRaises(check.BadFile):
            check.inspect(p)

    def test_wrong_types(self):
        self.refuse("a.exe", b"MZ")
        self.refuse("a.docx", b"not a zip")
        self.refuse("a.pdf", b"<html>")

    def test_too_big(self):
        self.refuse("a.pdf", b"%PDF-" + b"0" * check.MAX_BYTES)

    def test_zip_bomb(self):
        p = self.dir / "bomb.docx"
        with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("word/document.xml", b"0" * (check.MAX_UNPACKED + 1))
        with self.assertRaises(check.BadFile):
            check.inspect(p)

    def test_xml_entities(self):
        p = self.dir / "x.docx"
        rezip(SAMPLES / "sample-cv.docx", p, lambda parts: parts.update({"word/document.xml": b'<!DOCTYPE a [<!ENTITY b "c">]><a/>'}))
        with self.assertRaises(check.BadFile):
            check.inspect(p)


class Rules(unittest.TestCase):
    def test_scramble_undoes_itself(self):
        guid = "0F1E2D3C-4B5A-6978-8796-A5B4C3D2E1F0"
        data = bytes(range(64))
        self.assertNotEqual(repair.scramble(data, guid)[:32], data[:32])
        self.assertEqual(repair.scramble(repair.scramble(data, guid), guid), data)

    def test_phone_size(self):
        page = {"w": 595, "h": 842, "lines": [{"text": "a" * 50, "size": 11}]}
        self.assertEqual(measure.phone([page]), {"px": 7.2, "readable": False})


if __name__ == "__main__":
    unittest.main()
