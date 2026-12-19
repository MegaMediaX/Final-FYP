"""Writes refs/ (the 8 reference photos, downscaled) and bundle/ (what the server needs). No API call."""
import base64
import json
import pathlib
import shutil
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "09-demo-tuesday"))
import second_opinion as O  # noqa: E402

refs = HERE / "refs"
labels = []
for i, (row, label) in enumerate(O.reference_rows(), 1):
    name = f"ref{i}.jpg"
    (refs / name).write_bytes(base64.b64decode(O.jpeg_b64(O.demo().RAW / row["path"], O.REF_SIDE)))
    labels.append(dict(file=name, label=label, dataset=row["dataset"], split=row["split"], source=row["path"]))
(refs / "labels.json").write_text(json.dumps(labels, indent=1) + "\n", encoding="utf-8")

bundle = HERE / "bundle"
shutil.rmtree(bundle, ignore_errors=True)
shutil.copytree(refs, bundle / "refs")
for f in (HERE / "app_side.py", HERE / "requirements.txt", HERE.parent / "09-demo-tuesday" / "second_opinion.py"):
    shutil.copy(f, bundle / f.name)
print(bundle)
