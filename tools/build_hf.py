"""Render the Hugging Face model repo (hf/) and dataset card (hf-dataset/) from this repo.

GitHub is the source of truth: meta.yml gives the metadata, README.md and data/README.md give the
card bodies, and the files listed in meta.yml are copied byte for byte. Relative links that point
at a file shipped to HF stay relative; every other relative link is rewritten to GitHub.

While meta.yml has `hf.publish: false` this is a preview: listed files that do not exist yet are
skipped with a note and the card has no model-index. With `hf.publish: true` a missing file or
missing results is an error.

The dataset Parquet files are built separately by tools/build_dataset.py (into hf-dataset/data/).

Run from the repo root:  uv run --no-project --with pyyaml python -I tools/build_hf.py .
"""
import posixpath, re, shutil, sys
from pathlib import Path
import yaml

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
meta = yaml.safe_load((root / "meta.yml").read_text())
GH = meta["github"]["repo"]
BRANCH = meta["github"]["branch"]
PUBLISH = bool(meta["hf"]["publish"])
LINK = re.compile(r"(!?)\[([^\]]*)\]\(([^)\s]+)\)")


def norm(s):
    return " ".join(s.split())


def first_paragraph(body):
    """First paragraph after the H1 title."""
    after_title = body.split("\n", 1)[1].strip()
    return norm(after_title.split("\n\n", 1)[0])


def rewrite_links(body, src_dir, shipped):
    """src_dir: directory of the markdown file inside the repo ('' for root).
    shipped: {repo path: HF path} of files that exist in the HF repo."""
    def sub(m):
        bang, text, target = m.groups()
        if re.match(r"^[a-z]+:|^#", target):
            return m.group(0)
        path = posixpath.normpath(posixpath.join(src_dir, target)).rstrip("/")
        if path in shipped:
            return f"{bang}[{text}]({shipped[path]})"
        if bang:
            url = f"https://raw.githubusercontent.com/{GH}/{BRANCH}/{path}"
        else:
            kind = "tree" if (root / path).is_dir() else "blob"
            url = f"https://github.com/{GH}/{kind}/{BRANCH}/{path}"
        return f"{bang}[{text}]({url})"
    return LINK.sub(sub, body)


def card(front, body):
    return "---\n" + yaml.safe_dump(front, sort_keys=False, allow_unicode=True, width=1000) + "---\n\n" + body


def reset(directory, keep=()):
    directory.mkdir(exist_ok=True)
    for p in directory.iterdir():
        if p.name in keep:
            continue
        shutil.rmtree(p) if p.is_dir() else p.unlink()


def existing(paths):
    """Keep the paths that exist; a missing one is an error when publishing, a note otherwise."""
    missing = [p for p in paths if not (root / p).is_file()]
    if missing and PUBLISH:
        sys.exit(f"missing files listed in meta.yml: {missing}")
    for p in missing:
        print(f"  (preview) skipped, not there yet: {p}")
    return [p for p in paths if p not in missing]


# ---------------------------------------------------------------- model
m = meta["model"]
body = (root / m["readme"]).read_text()
if first_paragraph(body) != norm(meta["description"]):
    sys.exit(f"{m['readme']}: first paragraph differs from meta.yml description")
files = existing(m["files"])
shipped = {f: f for f in files}
front = {
    "license": meta["license"],
    "pipeline_tag": m["pipeline_tag"],
    "tags": meta["tags"],
    "datasets": [meta["dataset"]["repo"]],
}
res = m.get("results")
if res:
    metrics = [{"type": "accuracy", "name": "Test accuracy", "value": res["accuracy"]}]
    if "f1" in res:
        metrics.append({"type": "f1", "name": "Test F1 (green)", "value": res["f1"]})
    front["metrics"] = [x["type"] for x in metrics]
    front["model-index"] = [{
        "name": m["repo"].split("/")[1],
        "results": [{
            "task": {"type": "image-classification", "name": "Traffic light colour (red / green)"},
            "dataset": {"type": meta["dataset"]["repo"], "name": meta["dataset"]["pretty_name"],
                        "split": res["split"]},
            "metrics": metrics,
        }],
    }]
elif PUBLISH:
    sys.exit("hf.publish is true but model.results is empty: add the test metric first")
out = root / "hf"
reset(out)
(out / "README.md").write_text(card(front, rewrite_links(body, "", shipped)))
for f in files:
    (out / f).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / f, out / f)
print(f"hf/: README.md + {len(files)} files" + ("" if res else ", no model-index (no results yet)"))

# ---------------------------------------------------------------- dataset
d = meta["dataset"]
src = Path(d["readme"])
body = (root / src).read_text()
front = {
    "license": d["license"],
    "license_name": d["license_name"],
    "license_link": f"https://github.com/{GH}/blob/{BRANCH}/LICENSE",
    "pretty_name": d["pretty_name"],
    "task_categories": d["task_categories"],
    "size_categories": d["size_categories"],
    "tags": meta["tags"] + d["extra_tags"],
    "configs": [{"config_name": "default", "data_files": [
        {"split": "train", "path": "data/train-*.parquet"},
        {"split": "test", "path": "data/test-*.parquet"}]}],
}
dfiles = {k: v for k, v in d["files"].items() if k in existing(list(d["files"]))}
out = root / "hf-dataset"
reset(out, keep=("data",))
(out / "README.md").write_text(card(front, rewrite_links(body, str(src.parent), dfiles)))
for repo_path, hf_path in dfiles.items():
    (out / hf_path).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / repo_path, out / hf_path)
print(f"hf-dataset/: README.md + {len(dfiles)} files (+ data/*.parquet from build_dataset.py)")
if not PUBLISH:
    print("hf.publish is false: this is a preview, tools/sync.sh will not upload it.")
