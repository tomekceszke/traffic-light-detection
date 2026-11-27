#!/usr/bin/env bash
# Publish this repo's state to GitHub metadata and Hugging Face, then verify the sync.
#
#   tools/sync.sh            from the repo root, after `git push` of the commit to publish
#   NOW=1 tools/sync.sh      skip the 09:00-17:00 weekday guard (only when the owner asks)
#
# Order: guards → GitHub description/homepage/topics → (if meta.yml hf.publish is true:)
# build hf/ and hf-dataset/ → create HF repos if missing → upload (stale files deleted) →
# tools/check_sync.py. With hf.publish false only the GitHub metadata is set and checked.
set -euo pipefail
cd "$(dirname "$0")/.."

meta() { uv run -q --no-project --with pyyaml python -I -c "import yaml,sys; m=yaml.safe_load(open('meta.yml')); print(eval(sys.argv[1]))" "$1"; }
GH_REPO=$(meta 'm["github"]["repo"]')
BRANCH=$(meta 'm["github"]["branch"]')
MODEL=$(meta 'm["model"]["repo"]')
DATASET=$(meta 'm["dataset"]["repo"]')
PUBLISH=$(meta 'str(bool(m["hf"]["publish"])).lower()')

# --- guards ---------------------------------------------------------------------------
dow=$(date +%u); hour=$(date +%H)
if [[ -z "${NOW:-}" && $dow -le 5 && 10#$hour -ge 9 && 10#$hour -lt 17 ]]; then
  echo "Weekday 09:00-17:00: publishing waits (NOW=1 only if the owner asked for it now)." >&2; exit 1
fi
if [[ -n "$(git status --porcelain)" ]]; then
  echo "Working tree not clean: commit first, GitHub is the source of truth." >&2; exit 1
fi
git fetch -q origin "$BRANCH"
if [[ "$(git rev-parse HEAD)" != "$(git rev-parse "origin/$BRANCH")" ]]; then
  echo "HEAD is not origin/$BRANCH: push (and merge) first, then sync." >&2; exit 1
fi
MESSAGE=$(git log -1 --format=%s)

# --- build ----------------------------------------------------------------------------
if [[ $PUBLISH == true ]]; then
  uv run -q --no-project --with pyarrow python -I tools/build_dataset.py .
  uv run -q --no-project --with pyyaml python -I tools/build_hf.py .
  if [[ -n "$(git status --porcelain)" ]]; then
    echo "Build changed tracked files (data/splits.csv?): commit and push them, then rerun." >&2; exit 1
  fi
  HOMEPAGE="https://huggingface.co/$MODEL"
else
  echo "meta.yml hf.publish is false: GitHub metadata only, nothing goes to Hugging Face."
  HOMEPAGE=""
fi

# --- GitHub metadata ------------------------------------------------------------------
DESCRIPTION=$(meta '" ".join(m["description"].split())')
gh repo edit "$GH_REPO" --description "$DESCRIPTION" --homepage "$HOMEPAGE"
WANT=$(meta '"\n".join(m["tags"])')
HAVE=$(gh api "repos/$GH_REPO" --jq '.topics[]')
for t in $(comm -13 <(sort <<<"$WANT") <(sort <<<"$HAVE")); do gh repo edit "$GH_REPO" --remove-topic "$t"; done
for t in $(comm -23 <(sort <<<"$WANT") <(sort <<<"$HAVE")); do gh repo edit "$GH_REPO" --add-topic "$t"; done

# --- Hugging Face ---------------------------------------------------------------------
if [[ $PUBLISH == true ]]; then
  hf repos create "$MODEL" --repo-type model --no-private --exist-ok
  hf repos create "$DATASET" --repo-type dataset --no-private --exist-ok
  hf upload "$MODEL" hf . --repo-type model --delete "*" --commit-message "$MESSAGE"
  hf upload "$DATASET" hf-dataset . --repo-type dataset --delete "*" --commit-message "$MESSAGE"
fi

# --- verify ---------------------------------------------------------------------------
uv run -q --no-project --with pyyaml,huggingface_hub python -I tools/check_sync.py .
