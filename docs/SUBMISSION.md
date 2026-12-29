# Submission

Deadline: before midnight PST, Friday January 1, 2027. That is 9:00am Saturday January 2 in Lagos.

## Requirements
| Rule | Proof | State |
|---|---|---|
| Runs on a Sprite | https://other-side.mobin-api.workers.dev, checked on https://mcp-other-side-carlb.sprites.app | Done |
| Uses a Sprites connector | `api/box.py`, Ready folder | Done on a real Box account, December 29 |
| Built during Hack-mas | Commit dates from December 29 | Done |
| Post tagging @flydotio with a demo | https://x.com/metaversemavin/status/2137904932560756758 | Done |
| Form with code, demo and description | Google form | Sent December 29 |

## Steps for the owner
1. Done: Sprite `mcp-other-side` set up with `./scripts/setup_sprite.sh`, made public with `fly sprites config update mcp-other-side --url-auth public`.
2. Done: free Box **Developer** account. The Individual plan may not connect to other apps.
3. Done: Fly dashboard, Sprites, Connectors, Add connector, Box. Limit it to names starting with `mcp-other-side`.
4. Done: in the Sprite, run `.venv/bin/python api/agent.py`. The Box folders appear.
5. Done: in the Sprite, set the schedule:
   `sprite-env automation create outbox --cron '*/30 * * * *' --exec --after sleep_if_woken -- $PWD/.venv/bin/python $PWD/api/agent.py`
6. Done: video recorded and posted.
7. Done: form sent December 29.

Winners are announced from January 4 to 7. The Fly welcome credit expires on January 5, so the Sprite may stop that day unless a card is added. The site then shows only the sample.

## Description for the form
Other Side opens your Word file or slides on a second computer before you send them and shows you what the other person will see. For Word files, it also makes a repaired copy and tests it. Save a file to a Box folder and a sleeping Sprite wakes up and does it for you.
