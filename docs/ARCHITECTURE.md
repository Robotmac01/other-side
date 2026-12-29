# Architecture

One Sprite runs one Python server and one scheduled agent. Both use the same check.

## The check (`api/check.py`)
1. Refuse anything that is not a safe Word file, slides or PDF.
2. Read which fonts the text really uses (`api/fonts.py`).
3. Write two font setups. "Yours" has 63 open font families. "Theirs" has only fonts with the same letter widths as the Office ones.
4. Open the file once with each and save a PDF.
5. Compare: page count, line breaks, text off the page, greys in print, text size on a phone.
6. If a font is missing and its license allows it, put it inside a copy of the Word file.
7. Open that copy on "their" computer. It is offered only if pages and lines match yours.

A missing font is replaced by Arial's lookalike, or Times' lookalike when the file says the font has serifs. Real computers may choose differently.

## The web page
1. The browser sends the file. The server answers with a random id.
2. One worker runs the checks in order. The page asks for progress twice a second.
3. A sweeper deletes everything older than 30 minutes.

## The Box agent (`api/agent.py`)
1. An automation wakes the Sprite.
2. It finds the Box connector and the folders Other Side, Outbox and Ready, and makes any that are missing.
3. New or changed files are checked. A failing file is tried three times.
4. The safe copy, a picture and a report go to Ready. A repeated name becomes a new version.

## Who can see what
| | File | Box key |
|---|---|---|
| Browser with the link | its own, 30 minutes | no |
| Sprite | while checking | no |
| Sprites gateway | passes through | yes |
