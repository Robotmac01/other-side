#!/usr/bin/env bash
# Run inside the Sprite, from the project folder. Safe to run again.
set -euo pipefail
cd "$(dirname "$0")/.."

sudo apt-get update -qq
sudo apt-get install -y -qq --no-install-recommends libreoffice-writer libreoffice-impress poppler-utils git python3-venv \
  fonts-liberation fonts-crosextra-carlito fonts-crosextra-caladea fonts-dejavu-core
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
[ -d fonts/author ] || .venv/bin/python scripts/setup_fonts.py
(cd web && npm ci --silent && npm run build)
.venv/bin/python -m unittest discover -s tests

sprite-env services create http --cmd "$PWD/.venv/bin/python" --args "$PWD/api/server.py" --dir "$PWD" --http-port 8080
sprite-env services restart http
echo "Done. Now connect Box and set the schedule. See docs/SUBMISSION.md"
