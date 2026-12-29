"""Make the pictures on the landing page by running a real check on the sample."""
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
    for source, name in (("yours/1", "yours"), ("theirs/1", "theirs-1"), ("theirs/2", "theirs-2")):
        shutil.copy(Path(tmp) / f"{source}.webp", out / f"{name}.webp")
