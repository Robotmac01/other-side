"""Write the sample files. All names and details are invented."""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from pptx import Presentation
from pptx.dml.color import RGBColor as PRGB
from pptx.util import Inches, Pt as PPt

OUT = Path(__file__).resolve().parent.parent / "samples"
FONT, SLIDE_FONT = "Josefin Sans", "Oswald"
TEAL, GREEN, RED, GREY = RGBColor(0x0B, 0x6E, 0x6E), RGBColor(0x2E, 0x8B, 0x57), RGBColor(0xD6, 0x45, 0x45), RGBColor(0x55, 0x55, 0x5E)


def cv(font, path):
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = Cm(2)
    s.top_margin = s.bottom_margin = Cm(1.7)
    st = d.styles["Normal"]
    st.font.name, st.font.size = font, Pt(12.5)
    for side in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        st.element.rPr.rFonts.set(qn(side), font)
    st.paragraph_format.space_after = Pt(4)
    st.paragraph_format.line_spacing = 1.2

    def line(text, size=None, bold=False, colour=None, after=None, before=None, bullet=False):
        p = d.add_paragraph(style=None)
        r = p.add_run(("\u2022  " if bullet else "") + text)
        r.bold = bold
        if size:
            r.font.size = Pt(size)
        if colour is not None:
            r.font.color.rgb = colour
        if after is not None:
            p.paragraph_format.space_after = Pt(after)
        if before is not None:
            p.paragraph_format.space_before = Pt(before)
        if bullet:
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.first_line_indent = Cm(-0.4)
        return p

    def head(text):
        line(text.upper(), 11.5, True, TEAL, 3, 11)

    def job(role, place, years):
        p = line(role, 11, True, after=1, before=5)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(17), WD_TAB_ALIGNMENT.RIGHT)
        r = p.add_run(f"\t{years}")
        r.font.color.rgb = GREY
        line(place, colour=GREY, after=2)

    line("Amara Cole", 30, True, TEAL, 0)
    line("Operations manager, Lagos", 13, colour=GREY, after=3)
    line("amara.cole@example.com   |   +234 000 000 0000   |   example.com/amara", colour=GREY, after=5)
    head("Profile")
    line("Operations manager with nine years in food delivery and retail. I build simple systems that busy teams will actually use, and I leave places calmer than I found them. Looking for a role that puts me close to the shop floor.")
    head("Experience")
    job("Head of Operations", "Kitchen Row, Lagos", "2022 to now")
    line("Run daily operations for eleven kitchens and a team of sixty-four across the mainland and the island.", bullet=True)
    line("Cut average order time from forty-one minutes to twenty-six by moving prep work to the quiet hours.", bullet=True)
    line("Wrote the opening checklist now used in every kitchen, which halved late openings in one quarter.", bullet=True)
    job("Operations Lead", "Basket and Co, Lagos", "2019 to 2022")
    line("Opened four stores on time, from the lease to the first sale, with one shared plan and a weekly call.", bullet=True)
    line("Replaced three spreadsheets with a single stock count that shop staff finish in fifteen minutes.", bullet=True)
    line("Trained nine shift leads, six of whom now run stores of their own in Lagos and Ibadan.", bullet=True)
    job("Store Supervisor", "Basket and Co, Benin City", "2017 to 2019")
    line("Managed a shop of twelve people and closed the year with the lowest waste in the group.", bullet=True)
    line("Set up a returns desk that settled most complaints the same day, without calling head office.", bullet=True)
    head("Education")
    job("BSc Business Administration", "University of Benin", "2013 to 2017")
    head("Skills")
    line("Rota planning, stock control, supplier contracts, hiring and training, Excel, clear writing under pressure.")
    head("Languages")
    p = line("English: ", after=2)
    for text, colour in (("fluent", GREEN), ("     Edo: ", None), ("fluent", GREEN), ("     French: ", None), ("needs work", RED)):
        r = p.add_run(text)
        if colour is not None:
            r.font.color.rgb = colour
            r.bold = True
    head("References")
    line("Two former managers are happy to talk. Please ask and I will introduce you.")
    d.core_properties.author, d.core_properties.title = "Other Side sample", "Sample CV"
    d.save(path)


def slides(path):
    p = Presentation()
    p.slide_width, p.slide_height = Inches(13.333), Inches(7.5)
    for title, body in (("Opening a second kitchen", ["Rent agreed for two years in Yaba", "Kitchen fitted by the last week of March", "Twelve new staff, trained at the first site"]),
                        ("What it costs", ["Fit out and equipment paid over six months", "Break even after month nine at current orders"])):
        s = p.slides.add_slide(p.slide_layouts[6])
        for i, (text, size, y, colour) in enumerate([(title, 54, 0.8, PRGB(0x0B, 0x6E, 0x6E))] + [(b, 28, 2.6 + n, PRGB(0x22, 0x22, 0x2A)) for n, b in enumerate(body)]):
            box = s.shapes.add_textbox(Inches(0.9), Inches(y), Inches(8.6 if i == 0 else 6.2), Inches(0.8))
            box.text_frame.word_wrap = True
            r = box.text_frame.paragraphs[0].add_run()
            r.text, r.font.size, r.font.name, r.font.bold, r.font.color.rgb = text, PPt(size), SLIDE_FONT, i == 0, colour
    p.save(path)


OUT.mkdir(exist_ok=True)
cv(FONT, OUT / "sample-cv.docx")
cv("Arial", OUT / "sample-cv-arial.docx")
slides(OUT / "sample-slides.pptx")
