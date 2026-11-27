# traffic-light-detection

Traffic light colour detector (red / green) for a fixed street camera, written in 2017 in pure
Octave/MATLAB (logistic regression, gradient descent by hand), refreshed in 2026 and prepared for
Hugging Face.

## Ground rule: the algorithm code is the owner's handwork
Do **not** write or change algorithm code: `src/lib/*.m`, `src/learn.m`, `src/check.m`,
`src/detect.m`, the data split, preprocessing, normalisation, optimiser, metrics, hyperparameter
values. Work Socratically: point at a symptom (a number, a plot, a file, a line), ask a leading
question, review and run the owner's code. One question per message. Paths, config plumbing, docs,
cards, export/sync tooling are fine.

## State (2026-11-27)
The 2017 samples and weights (`theta.mat`, `mu.mat`, `sigma.mat`) were never committed and are
lost; the 2017 camera stream is gone. Stage 0 is code only. Stage 1 = the owner collects new
samples and retrains. Until then `meta.yml: hf.publish` is `false` and nothing goes to Hugging Face.

## Layout
- `src/` — Octave code; run everything from inside `src/` (paths are relative to it)
- `src/config/settings.m` — hyperparameters and paths
- `data/{train,test}/{green,red}/` — PNG crops of the traffic light (empty for now)
- `data/collected/`, `data/live/` — capture output (ignored by git)
- `learn.m` writes `theta.mat`, `mu.mat`, `sigma.mat` into the current directory (`src/`)
- `tools/` — `build_dataset.py`, `build_hf.py`, `sync.sh`, `check_sync.py` (see notes/hugging-face.md)
- `tools/legacy/` — 2017 Windows/VLC capture scripts (stream URL is a placeholder)
- `meta.yml` — single source of metadata for GitHub and Hugging Face
- `notes/` — refresh log and the Hugging Face ritual
- `doc/` — images used by the README

## Run
```bash
octave-cli --eval 'pkg install -forge image'   # once; rgb2gray
cd src
octave --eval 'learn'                          # training (opens figures, waits for keys)
octave-cli --eval 'check'                      # test-set accuracy
```

## Publishing
GitHub is the single source of truth; Hugging Face is generated from this repo and kept in sync
in files and metadata (licence, README, description, tags). Never edit on the HF side by hand;
publish with `tools/sync.sh` (see `notes/hugging-face.md`). `git push`, `gh repo edit` and
`hf upload` all count as remote actions: not on weekdays 09:00-17:00 unless the owner asks for it
at that moment. Commit messages: clean, no attribution lines.
