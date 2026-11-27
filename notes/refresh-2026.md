# Refresh 2026 — log

## Stage 0 — the 2017 code, without its data (2026-11-27)

What survived on GitHub: the Octave code, the VLC capture scripts and the README images. What did
not: the training and test samples (`datasource/train|test/green|red/*.png`) and the learned
parameters (`theta.mat`, `mu.mat`, `sigma.mat`). The 2017 `.gitignore` excluded all of them.

Searched without result:
- this Mac;
- the backup disk (partitions HGST1 and BACKUP2), 6 of 9 top-level folders. Not searched:
  `BACKUP2/Backup`, `BACKUP2/Backup_nowy`, `HGST1/Backup`. The only `datasource` folders found
  belong to the 2019 `plates` project.

The 2017 camera stream returns 404, so the same samples cannot be collected again.

Consequence: no reproducible metric for Stage 0. The README images (`doc/img/min.jpg`, the cost
over 10 iterations) are the only record of the 2017 training.

### What the model is
- Input: one crop of the traffic light, read as grey. The crop in `tools/legacy/*.bat` is
  100×130 px if the stream was 1920×1080; the sample grid in `doc/img/training_samples.jpg`
  shows tiles of about 90×128. So roughly 12–13 thousand pixel features.
- Per-pixel z-score normalisation (`mu`, `sigma` saved by `learn.m`).
- Logistic regression: one weight per pixel plus a bias, sigmoid output.
- Labels: green = 1, red = 0 (`learn.m`).
- Training: hand-written batch gradient descent, `alpha = 0.01`, `lambda = 0.1`, 10 iterations
  (`src/config/settings.m`).
- The samples show two kinds of signal head (two-lamp and three-lamp), both in the same classes.

### Observations (questions for Stage 1, not decisions)
- `src/lib/log_reg.m:46` — compare the λ term of the update with the gradient of the regularised
  cost: its sign, and what it is multiplied by.
- `src/lib/log_reg.m:21,25` — where does `regularization` get its value?
- `src/learn.m:55` — on which samples is the printed accuracy measured?
- `src/config/settings.m:2` — 10 iterations: what does the cost curve say about stopping there?
- `src/learn.m:47`, `src/lib/features.m:59-60` — `theta.mat`, `mu.mat`, `sigma.mat` land in the
  current directory; where should the published weights live (vehicles-counter uses
  `data/processed/`)?

### Decision
Prepare the repository now (layout, licence, README, metadata, sync tooling) with
`hf.publish: false`. Hugging Face model and dataset come with Stage 1: new samples collected by
the owner, a retrained model and a test-set metric.
