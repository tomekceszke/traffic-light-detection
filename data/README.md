# Traffic Light Frames

Small crops of one traffic light from a fixed street camera, labelled *green* / *red*, used to train the hand-written logistic regression in tomekceszke/traffic-light-detection.

> **Draft.** The 2017 samples are lost; this card describes the layout the Stage 1 samples will
> follow. Counts, collection details and the grouping of near-duplicate frames are filled in when
> the samples exist.

```python
from datasets import load_dataset
ds = load_dataset("tomekceszke/traffic-light-frames")
ds["train"][0]   # {'image': <PIL RGB>, 'label': 1, 'filename': ...}
```

- **Model:** huggingface.co/tomekceszke/traffic-light-detection
- **Code and the original PNG files:** [github.com/tomekceszke/traffic-light-detection](https://github.com/tomekceszke/traffic-light-detection)

## Layout in the GitHub repo

```
data/train/green/*.png    data/train/red/*.png
data/test/green/*.png     data/test/red/*.png
```

All crops have one size (the model takes every pixel as a feature).

## Columns

| Column | Type | Meaning |
|---|---|---|
| `image` | image | the PNG crop, as captured |
| `label` | class | `0 = red`, `1 = green` (same convention as `learn.m`) |
| `filename` | string | Path of the original file under `data/` in the GitHub repo |

[`splits.csv`](splits.csv) lists every frame with its split and label.

## How it is collected

VLC records a live street-camera stream, crops the frame to one traffic light and saves a snapshot
at a fixed rate (scripts in the GitHub repo, `tools/legacy/`). The snapshots are sorted by hand
into `green` and `red`.

Consecutive snapshots of one light phase are near duplicates: keep whole phases on one side of
any train / test split.

## License

The frames come from a third-party camera stream. The author claims no rights over the
underlying footage and shares the crops for research and education only. If you are the owner of
the stream and want them removed, open an issue in the GitHub repo.
