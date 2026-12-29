#!/usr/bin/env bash
# Writes cloudflare/dist. Needs: npm i --no-save preact@11.3.0 esbuild in web/
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p cloudflare/dist
cat > web/src/cf.jsx <<'J'
import { render } from "preact";
import App from "./App.jsx";
render(<App />, document.getElementById("root"));
J
(cd web && npx esbuild src/cf.jsx --bundle --format=esm --minify --charset=utf8 --supported:template-literal=false --jsx=automatic --jsx-import-source=preact --external:preact --external:preact/* --alias:react=preact/compat --loader:.json=json --outfile=../cloudflare/dist/app.txt --log-level=warning)
rm web/src/cf.jsx
cat web/src/sections/*/style.css | (cd web && npx esbuild --loader=css --minify --charset=utf8) > cloudflare/dist/css.txt
python3 cloudflare/pages.py > cloudflare/dist/pages.json
python3 - <<'P'
import json
r = json.load(open("web/src/sample.json")); r["copies"] = []
json.dump({"pages": json.load(open("cloudflare/dist/pages.json")), "report": r}, open("cloudflare/dist/data.txt", "w"), ensure_ascii=False, separators=(",", ":"))
P
rm cloudflare/dist/pages.json
(cd web && npx esbuild ../cloudflare/worker.js --minify --charset=utf8 --format=esm) > cloudflare/dist/worker.js
