# Hugging Face — publishing and sync

| Where | What |
|---|---|
| [github.com/tomekceszke/traffic-light-detection](https://github.com/tomekceszke/traffic-light-detection) | source of truth: code, samples, weights, cards, metadata |
| huggingface.co/tomekceszke/traffic-light-detection | model: learned parameters, inference code, card (from Stage 1) |
| huggingface.co/datasets/tomekceszke/traffic-light-frames | dataset: samples as Parquet, `splits.csv`, card (from Stage 1) |

Nothing is edited on the HF side by hand. Everything there is generated from this repo:

| Source here | Becomes |
|---|---|
| `meta.yml` | GitHub description, homepage, topics; HF front-matter (license, tags, model-index, configs) |
| `README.md` | HF model card body (links to files not shipped to HF are rewritten to GitHub) |
| `data/README.md` | HF dataset card body |
| files listed in `meta.yml` | copied byte for byte, same paths |
| `data/{train,test}/{green,red}/*.png` | `hf-dataset/data/*.parquet` via `tools/build_dataset.py` (also writes `data/splits.csv`) |

Rules enforced by `tools/build_hf.py`: the first paragraph of `README.md` must equal
`meta.yml: description` (it is the GitHub description too); with `hf.publish: true` every listed
file must exist and `model.results` must be filled. Results in `meta.yml` must match the Progress
log in `README.md` (checked by eye).

## Now (Stage 0): GitHub only

`meta.yml` has `hf.publish: false`. `tools/sync.sh` then sets only the GitHub description, topics
and an empty homepage, and `tools/check_sync.py` checks only GitHub.

## Stage 1: first publication

1. New samples into `data/{train,test}/{green,red}/` (PNG, one size), committed.
2. `cd src && octave --eval 'learn'`, then `octave-cli --eval 'check'` (owner's work).
3. Commit the learned parameters (`theta`, `mu`, `sigma`) at a place of the owner's choosing and
   list them in `meta.yml: model.files`.
4. `README.md`: Progress log row, Results, links to HF without "(coming with Stage 1)";
   `data/README.md`: counts, collection, draft note removed; `meta.yml`: `model.results`,
   `hf.publish: true`.
5. Ritual below.

## Ritual after a closed stage

```bash
git commit -am "Stage N: <what changed>, test acc <value>"   # the message becomes the HF commit
git push                                               # not on weekdays 09:00-17:00
tools/sync.sh                                          # GitHub metadata → build → HF upload → check
```

`tools/sync.sh` refuses to run with a dirty tree or when `HEAD` is not `origin/master`, so HF
always mirrors a commit that exists on GitHub. To verify without publishing:

```bash
uv run --no-project --with pyarrow python -I tools/build_dataset.py .
uv run --no-project --with pyyaml python -I tools/build_hf.py .
uv run --no-project --with pyyaml,huggingface_hub python -I tools/check_sync.py .
```

## One-time setup
`brew install hf uv gh`, `hf auth login` (write token), `gh auth login`. The HF repos are created
by `sync.sh` on the first run with `hf.publish: true` (public).
