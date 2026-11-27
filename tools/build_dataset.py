"""Build the Hugging Face dataset from data/{train,test}/{green,red}/*.png.

Writes data/splits.csv (tracked in git) and hf-dataset/data/{split}-00000-of-00001.parquet
(generated, git-ignored). With no samples in data/ yet it says so and writes nothing.

Run from the repo root:  uv run --no-project --with pyarrow python -I tools/build_dataset.py .
"""
import csv, json, sys
from pathlib import Path
import pyarrow as pa, pyarrow.parquet as pq

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
CLASSES = {"red": 0, "green": 1}               # same convention as src/learn.m: green = 1
NAMES = ["red", "green"]
SPLITS = ("train", "test")

rows = []
for split in SPLITS:
    for folder, label in CLASSES.items():
        for p in sorted((root / "data" / split / folder).glob("*.png")):
            rows.append(dict(split=split, label=label, filename=f"{split}/{folder}/{p.name}", path=p))

if not rows:
    print("No samples in data/{train,test}/{green,red}/*.png: nothing to build.")
    sys.exit(0)

with open(root / "data" / "splits.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["filename", "split", "label", "label_name"])
    for r in rows:
        w.writerow([r["filename"], r["split"], r["label"], NAMES[r["label"]]])

features = {"image": {"_type": "Image"},
            "label": {"names": NAMES, "_type": "ClassLabel"},
            "filename": {"dtype": "string", "_type": "Value"}}
schema = pa.schema([("image", pa.struct([("bytes", pa.binary()), ("path", pa.string())])),
                    ("label", pa.int64()), ("filename", pa.string())],
                   metadata={"huggingface": json.dumps({"info": {"features": features}})})

out = root / "hf-dataset" / "data"
out.mkdir(parents=True, exist_ok=True)
for split in SPLITS:
    part = [r for r in rows if r["split"] == split]
    table = pa.table({"image": [{"bytes": r["path"].read_bytes(), "path": r["path"].name} for r in part],
                      "label": [r["label"] for r in part], "filename": [r["filename"] for r in part]},
                     schema=schema)
    pq.write_table(table, out / f"{split}-00000-of-00001.parquet")
    print(f"{split}: {len(part)} frames, " +
          ", ".join(f"{NAMES[l]} {sum(r['label'] == l for r in part)}" for l in (1, 0)))
