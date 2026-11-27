# Traffic Light Detection

Real-time traffic light colour detection for a fixed street camera: logistic regression written from scratch in Octave/MATLAB, gradient descent by hand, no ML framework.

[![Proof of concept](doc/img/poc.gif)](https://youtu.be/UsOpVFIdO-A)

Written in 2017, right after Andrew Ng's *Machine Learning* course, and refreshed in 2026. Every
part is visible: the sigmoid, the cost, the gradient step, the weight vector. The model looks at a
small crop of one traffic light and says *green* or *red*, once per second, from a live stream.

- **Code:** [github.com/tomekceszke/traffic-light-detection](https://github.com/tomekceszke/traffic-light-detection)
- **Model:** huggingface.co/tomekceszke/traffic-light-detection (coming with Stage 1)
- **Dataset:** huggingface.co/datasets/tomekceszke/traffic-light-frames (coming with Stage 1)

## Status

The 2017 samples and learned parameters were never committed and are lost, and the camera stream
they came from no longer exists. This repository holds the complete code and its documentation;
the model has to be trained again on newly collected samples (Stage 1) before it is published on
Hugging Face. See [`notes/refresh-2026.md`](notes/refresh-2026.md).

## What this is, and what it is not

**It is** a binary image classifier (*green* / *red*) where the whole model is one weight per
pixel plus a bias: a linear score squeezed through a sigmoid, trained by batch gradient descent
written by hand.

**It is not** a traffic light detector in the object-detection sense. It does not find the light
in the picture: the camera crop is fixed, and the model only decides the colour of the light that
is always in the same place. A small CNN would do better; the point is the path from raw pixels to
a working decision with the framework removed.

## How it works

```
camera stream ──► fixed crop around one traffic light (VLC) ──► PNG frame, once per second
                                                                   │
                                                                   ▼
   grey ──► all pixels as one row ──► z-score per pixel (mu, sigma from training)
                                                                   │
                                                                   ▼
                          h = sigmoid(θ₀ + θᵀx)   ──►   h ≥ 0.5 → GREEN,  h < 0.5 → RED
```

Training samples: the upper row is *green*, the lower row *red*. Two kinds of signal head, both
seen by the same model.

![Training samples: green (top) and red (bottom)](doc/img/training_samples.jpg)

## Model

| Part | What |
|---|---|
| Input | one crop of the light, grey, about 100×130 px (≈ 13,000 pixels) |
| Normalisation | per-pixel mean and standard deviation of the training set (`mu`, `sigma`) |
| Model | logistic regression: one weight per pixel + bias (≈ 13,000 parameters) |
| Cost | cross-entropy with L2 regularisation (`λ = 0.1`) |
| Optimiser | batch gradient descent by hand, `α = 0.01`, 10 iterations |
| Labels | `1 = green`, `0 = red` |

Code: [`src/learn.m`](src/learn.m) (training), [`src/lib/log_reg.m`](src/lib/log_reg.m) (sigmoid,
cost, gradient descent), [`src/lib/features.m`](src/lib/features.m) (loading, features,
normalisation), [`src/config/settings.m`](src/config/settings.m) (hyperparameters).

The 2017 training run (cost over 10 iterations):

![Training cost](doc/img/min.jpg)

## Progress log

Each row is a closed stage.

| Stage | Date | Model | Test accuracy |
|---|---|---|---|
| 0 | 2017-07-04 | logistic regression, raw grey pixels, z-score, gradient descent by hand | — (samples and weights not preserved) |

## Use it

```bash
git clone https://github.com/tomekceszke/traffic-light-detection.git
cd traffic-light-detection/src
octave-cli --eval 'pkg install -forge image'     # once
```

1. Put PNG crops of the light into `data/train/green/`, `data/train/red/`, `data/test/green/`,
   `data/test/red/` (one size for all).
2. `octave --eval 'learn'` trains and writes `theta.mat`, `mu.mat`, `sigma.mat` into `src/`.
3. `octave-cli --eval 'check'` prints the accuracy on the test samples.
4. [`src/detect.m`](src/detect.m) classifies `data/live/scene.png` once per second, in a loop.

The 2017 capture scripts for VLC on Windows are in [`tools/legacy/`](tools/legacy/): set
`STREAM_URL` to the camera's stream and adjust the crop to where the light is.

## Limitations

- One camera, one fixed crop, one viewing angle, daylight. A different street needs new samples
  and a new crop.
- Two classes only: amber, red-and-amber and a dark (broken) light are not modelled.
- No learned parameters are published until Stage 1.

## Repository layout

```
src/                  Octave code (run from here): learn.m, check.m, detect.m, lib/, config/
data/{train,test}/    samples by class (green / red), empty until Stage 1
data/collected/       raw capture output, data/live/ the current frame (both ignored by git)
doc/                  images and the proof-of-concept animation used by this README
tools/                Hugging Face build and sync, legacy capture scripts
notes/                refresh log and publishing ritual
```

## License

Code: MIT, see [LICENSE](LICENSE). The camera images in `doc/` (and `data/`) are an exception,
listed in [NOTICE.md](NOTICE.md): third-party stream, research and education use only.
