# Other Side

A personal agent that opens your file on another computer before you send it, shows you what changed, and repairs it.

- **Site:** https://other-side.mobin-api.workers.dev
- **Video:** [40 seconds, on X](https://x.com/metaversemavin/status/2137904932560756758)
- **For:** Fly.io Hack-mas 2026, Grand Prize and Box

![The result page](docs/images/result.png)

## Check it yourself first

| Claim | How to see it |
|---|---|
| The same file changes on another computer | Press "Try a sample". One page becomes two. |
| The repair is real | Press "Safe copy". It is the repaired file, opened again on the other computer. |
| The repair is the reason it matches | `test_safe_copy_is_the_reason_it_matches` takes the fonts back out and the second page returns. |
| It does not raise false alarms | Upload [`samples/sample-cv-arial.docx`](samples/sample-cv-arial.docx). The answer is "looks the same". |
| It is the Sprite answering | [Status, straight from the Sprite](https://mcp-other-side-carlb.sprites.app/api/status), with the count of files it has checked from Box. |

## For judges

1. Open the live link and press **Try a sample**.
2. Look at the two pictures.
3. Press **Safe copy**.
4. Upload a Word file of your own that uses a downloaded font.

## The problem

A Word file does not carry its fonts. If the other person does not have yours, their computer picks a replacement. Lines break in new places and a one page CV becomes two. Nobody tells you.

You cannot see this on your own computer, because yours has the font. You need a second computer. A Sprite is one.

## Features

| What | Where |
|---|---|
| Opens the file twice, with and without your fonts | `api/render.py`, `api/fonts.py` |
| Counts pages, moved lines, cut off text, printed greys, phone text size | `api/measure.py` |
| Puts missing fonts inside the Word file, then tests it again | `api/repair.py`, `api/check.py` |
| Watches a Box folder and files the results | `api/agent.py` |
| Web page and uploads | `api/server.py`, `web/` |

## How Fly.io and Box are used

- **Sprite as the second computer.** LibreOffice and two separate font setups live on its disk.
- **Sprites automation.** Wakes the Sprite and runs `api/agent.py` on a schedule.
- **Box connector.** `api/box.py` makes every call through the Sprites gateway with no Authorization header:
  - `GET /v1/gateway/list` to find the connector
  - `GET 2.0/folders/{id}/items` and `POST 2.0/folders`
  - `GET 2.0/files/{id}/content`
  - `POST upload/files/content` and `POST upload/files/{id}/content` for new versions

```
Box: Outbox ──> connector ──> Sprite ──> your computer   (LibreOffice + 63 open font families)
Browser ─────────────────────>   │  ──> their computer  (LibreOffice + Office lookalikes only)
                                 │  ──> compare, repair, open again
Box: Ready  <── connector <──────┘
```

## What is finished and what is not

| Part | State |
|---|---|
| Two computer check, repair, retest | Works, tested with real files |
| Web page | Works, tested in a browser at desktop and phone sizes |
| Box agent | Works on a real Box account, on a 30 minute schedule |
| Site on Cloudflare | Live. Passes every file to the Sprite. If the Sprite stops answering, only the sample CV works, from a saved result of a real check |
| Running on a Sprite | Live on Sprites 2. Sleeps when idle, wakes on a visit |
| Slides repair | PDF copy only. Fonts are not put inside slides |
| Microsoft Word itself | Not used. Files are opened with LibreOffice, so details can differ |
| Fonts we do not have | The page says so, and offers no safe copy |

There is no language model in it. Every result is a count or a picture, so it cannot make things up.

## Run it

Needs Python 3.11+, Node 20+, LibreOffice, Poppler and the four font packages in `scripts/setup_sprite.sh`.

```
pip install -r requirements.txt
python3 scripts/setup_fonts.py      # once, about 4 minutes
cd web && npm ci && npm run build && cd ..
python3 api/server.py               # http://localhost:8080
```

On a Sprite: `./scripts/setup_sprite.sh`

## Tests

`python3 -m unittest discover -s tests`

20 tests: the page count change, the repair and its reverse, false alarms, unknown fonts, zip bombs, unsafe XML, upload limits, one limit per visitor and one for everybody, deletion, and a full Box round including name clashes and unchanged originals.

## Layout

```
api/         the check, the server, the Box agent
web/         the page (React)
cloudflare/  the public site in front of the Sprite
samples/     three files about an invented person
scripts/     fonts, samples, Sprite setup
tests/       20 tests
docs/        architecture, submission, video script
```

## Credits

- Header, hero, app window and footer adapted from Superlist, found on [21st.dev](https://21st.dev/community/sites?site=www.superlist.com&section=02-section). Words, pictures and fonts are our own.
- Fonts from [Google Fonts](https://github.com/google/fonts), under their open licenses.
- LibreOffice, Poppler, fontTools, Pillow, React, Vite.
- Built with Claude.
- MIT license.
