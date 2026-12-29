"""Put the missing fonts inside a Word file so they travel with it."""
import re
import uuid
import zipfile
from xml.sax.saxutils import escape, quoteattr

from fontTools.ttLib import TTFont

REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
TAGS = [("Regular", "embedRegular"), ("Bold", "embedBold"), ("Italic", "embedItalic"), ("BoldItalic", "embedBoldItalic")]
EMPTY_TABLE = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:fonts '
               'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="%s"></w:fonts>' % REL)


def may_embed(path):
    """Fonts carry their own permission flag. 0 and 8 allow use in editable files."""
    font = TTFont(path, lazy=True)
    flag = font["OS/2"].fsType & 0xF
    font.close()
    return flag in (0, 8)


def scramble(data, guid):
    """The masking Word expects: the first 32 bytes are XORed with the file's id."""
    k = bytes.fromhex(guid.replace("-", ""))[::-1]
    head = bytes(b ^ k[i % 16] for i, b in enumerate(data[:32]))
    return head + data[32:]


def carry_fonts(source, target, fonts):
    """fonts: {name in the file: {style: path}}. Returns the names now carried."""
    with zipfile.ZipFile(source) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    table = parts.get("word/fontTable.xml", EMPTY_TABLE.encode()).decode("utf-8")
    if "xmlns:r=" not in table.split(">", 2)[1] + table.split(">", 2)[0]:
        table = re.sub(r"<w:fonts\b", f'<w:fonts xmlns:r="{REL}"', table, count=1)
    rels_name = "word/_rels/fontTable.xml.rels"
    rels = parts.get(rels_name, b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships '
                                b'xmlns="http://schemas.openxmlformats.org/package/2006/relationships"></Relationships>').decode()
    done, count = [], 0
    for name, files in fonts.items():
        files = {s: p for s, p in files.items() if may_embed(p)}
        if "Regular" not in files:
            continue
        tags = ""
        for style, tag in TAGS:
            if style not in files:
                continue
            count += 1
            guid, rid, part = str(uuid.uuid4()).upper(), f"rIdOtherSide{count}", f"fonts/otherside{count}.odttf"
            with open(files[style], "rb") as f:
                parts["word/" + part] = scramble(f.read(), guid)
            tags += f'<w:{tag} r:id="{rid}" w:fontKey="{{{guid}}}"/>'
            rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="{REL}/font" Target="{part}"/></Relationships>')
        entry = re.search(r"<w:font [^>]*w:name=%s[^>]*?(/>|>.*?</w:font>)" % re.escape(quoteattr(name)), table, re.S)
        if entry:
            old = entry.group(0)
            new = old[:-2] + ">" + tags + "</w:font>" if old.endswith("/>") else old.replace("</w:font>", tags + "</w:font>")
            table = table.replace(old, new, 1)
        else:
            table = table.replace("</w:fonts>", f'<w:font w:name="{escape(name)}">{tags}</w:font></w:fonts>')
        done.append(name)
    if not done:
        return []
    parts["word/fontTable.xml"], parts[rels_name] = table.encode(), rels.encode()

    types = parts["[Content_Types].xml"].decode()
    if 'Extension="odttf"' not in types:
        types = re.sub(r"(<Types\b[^>]*>)", r'\1<Default Extension="odttf" ContentType="application/vnd.openxmlformats-officedocument.obfuscatedFont"/>', types, count=1)
    if "/word/fontTable.xml" not in types:
        types = types.replace("</Types>", '<Override PartName="/word/fontTable.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.fontTable+xml"/></Types>')
        doc = parts["word/_rels/document.xml.rels"].decode()
        parts["word/_rels/document.xml.rels"] = doc.replace("</Relationships>", f'<Relationship Id="rIdOtherSideTable" Type="{REL}/fontTable" Target="fontTable.xml"/></Relationships>').encode()
    parts["[Content_Types].xml"] = types.encode()

    settings = parts.get("word/settings.xml", b"").decode()
    if settings and "embedTrueTypeFonts" not in settings:
        # The schema wants this right after view, zoom and the two "remove" flags.
        anchor = list(re.finditer(r"<w:(?:writeProtection|view|zoom|removePersonalInformation|removeDateAndTime|doNotDisplayPageBoundaries|displayBackgroundShape|printPostScriptOverText|printFractionalCharacterWidth|printFormsData)\b[^>]*/>", settings))
        at = anchor[-1].end() if anchor else re.search(r"<w:settings\b[^>]*>", settings).end()
        settings = settings[:at] + "<w:embedTrueTypeFonts/>" + settings[at:]
        parts["word/settings.xml"] = settings.encode()

    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in parts.items():
            z.writestr(n, data)
    return done
