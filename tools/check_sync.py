"""Verify that GitHub, Hugging Face and meta.yml agree. Exit 1 on any difference.

Checks
  GitHub repo   description, homepage, topics, license  == meta.yml
  GitHub files  every tracked source of an HF file == local file (git blob sha)
  HF model      card metadata (license, tags, pipeline_tag) == meta.yml,
                file list and every file == hf/ (git blob sha or LFS sha256)
  HF dataset    same against hf-dataset/
While meta.yml has `hf.publish: false` the HF checks are skipped, the homepage must be empty and
listed files that do not exist yet are skipped.

Run from the repo root (after tools/build_hf.py and tools/build_dataset.py when publishing):
  uv run --no-project --with pyyaml,huggingface_hub python -I tools/check_sync.py .
"""
import hashlib, json, subprocess, sys
from pathlib import Path
import yaml

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
meta = yaml.safe_load((root / "meta.yml").read_text())
GH, BRANCH = meta["github"]["repo"], meta["github"]["branch"]
PUBLISH = bool(meta["hf"]["publish"])
problems = []


def check(ok, what):
    print(("  ok    " if ok else "  DIFF  ") + what)
    if not ok:
        problems.append(what)


def git_blob_sha(path):
    return subprocess.run(["git", "hash-object", str(path)], capture_output=True, text=True,
                          check=True).stdout.strip()


def gh(endpoint):
    r = subprocess.run(["gh", "api", endpoint], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else None


print(f"GitHub {GH} ({BRANCH})")
repo = gh(f"repos/{GH}")
check(repo["description"] == " ".join(meta["description"].split()), "description")
want_home = f"https://huggingface.co/{meta['model']['repo']}" if PUBLISH else ""
check((repo["homepage"] or "") == want_home, f"homepage == {want_home!r}")
check(sorted(repo["topics"]) == sorted(meta["tags"]), f"topics {sorted(set(repo['topics']) ^ set(meta['tags'])) or ''}")
check(((repo.get("license") or {}).get("spdx_id") or "").lower() == meta["license"], "license")

sources = ["README.md", "meta.yml", "LICENSE", "NOTICE.md", meta["dataset"]["readme"], *meta["model"]["files"],
           *meta["dataset"]["files"]]
for f in dict.fromkeys(sources):
    if not PUBLISH and not (root / f).is_file():
        print(f"  skip  GitHub file {f} (not there yet)")
        continue
    remote = gh(f"repos/{GH}/contents/{f}?ref={BRANCH}")
    check(remote is not None and remote["sha"] == git_blob_sha(root / f), f"GitHub file {f}")


def check_hf(repo_id, repo_type, local_dir, expect_card):
    from huggingface_hub import HfApi
    print(f"Hugging Face {repo_type} {repo_id}")
    api = HfApi()
    try:
        info = (api.model_info if repo_type == "model" else api.dataset_info)(repo_id, files_metadata=True)
    except Exception as e:  # repo missing or not reachable
        check(False, f"repo reachable ({type(e).__name__})")
        return
    card = info.card_data.to_dict() if info.card_data else {}
    for key, value in expect_card.items():
        check(card.get(key) == value, f"card {key}")
    remote = {s.rfilename: s for s in info.siblings if s.rfilename != ".gitattributes"}
    local = {p.relative_to(local_dir).as_posix(): p for p in local_dir.rglob("*") if p.is_file()}
    check(set(remote) == set(local), f"file list {sorted(set(remote) ^ set(local)) or ''}")
    for name in sorted(set(remote) & set(local)):
        s, p = remote[name], local[name]
        if s.lfs:
            same = s.lfs.sha256 == hashlib.sha256(p.read_bytes()).hexdigest()
        else:
            same = s.blob_id == git_blob_sha(p)
        check(same, f"HF file {name}")


if PUBLISH:
    m, d = meta["model"], meta["dataset"]
    check_hf(m["repo"], "model", root / "hf",
             {"license": meta["license"], "tags": meta["tags"], "pipeline_tag": m["pipeline_tag"]})
    check_hf(d["repo"], "dataset", root / "hf-dataset",
             {"license": d["license"], "tags": meta["tags"] + d["extra_tags"]})
else:
    print("Hugging Face: skipped (meta.yml hf.publish is false)")

print(f"\n{len(problems)} difference(s)" if problems else "\nIn sync.")
sys.exit(1 if problems else 0)
