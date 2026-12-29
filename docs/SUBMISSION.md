# Submission

Deadline: before midnight PST, Friday January 1, 2027. That is 9:00am Saturday January 2 in Lagos.

## Requirements
| Rule | Proof | State |
|---|---|---|
| Runs on a Sprite | Live link | To do |
| Uses a Sprites connector | `api/box.py`, Ready folder | To do on a real account |
| Built during Hack-mas | Commit dates from December 29 | Done |
| Post tagging @flydotio with a demo | Post link | To do |
| Form with code, demo and description | Google form | To do |

## Steps for the owner
1. Create a Fly.io account and install the CLI. Create a free Box account.
2. `fly sprites create other-side`
3. Copy this project onto the Sprite and run `./scripts/setup_sprite.sh`
4. Fly dashboard: Sprites, Connectors, Add connector, Box. Turn off "Allow all sprites" and set the name prefix to `other-side`.
5. In the Sprite, run `.venv/bin/python api/agent.py`. The Box folders appear.
6. Set the schedule:
   `fly sprites automations create other-side outbox --cron '*/30 * * * *' --timezone UTC --exec -- <project>/.venv/bin/python <project>/api/agent.py`
7. Make the link public: `fly sprites url update --auth public`
8. Open the link in a private window and on a phone.
9. Record the video, post it, make the repository public, send the form.

Judges look from January 4 to 7. Check that the Fly credit lasts until then.

## Description for the form
Other Side opens your Word file or slides on a second computer before you send them, shows you what the other person will see, and gives you a repaired copy that it has tested. Save files to a Box folder and a sleeping Sprite wakes up and does it for you.
