"""Make the pictures on the landing page by running a real check on the sample."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))
import check  # noqa: E402

out = ROOT / "web/public/preview"
out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    report = check.run(ROOT / "samples/sample-cv.docx", tmp)
    assert (report["yours"]["count"], report["theirs"]["count"]) == (1, 2)
    shutil.rmtree(out)
    for side in ("yours", "theirs", "fixed"):
        shutil.copytree(Path(tmp) / side, out / side)
    (ROOT / "web/src/sample.json").write_text(json.dumps(report, indent=1) + "\n")
