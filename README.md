# cutest-puppy-draw

[![make.fun · u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8?utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/Mitselwixel/cutest-puppy-draw/rank.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/Mitselwixel/cutest-puppy-draw/reward.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8?utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

A golden puppy drawn entirely in code — big sparkling eyes, floppy ears, a pink bow, tongue out, sitting in a sunny meadow with a butterfly, floating hearts and tiny wildflowers — entered in make.fun's "Draw the Cutest Puppy" bounty.

![The cutest puppy, drawn by main.py](entry.png)

## How it works

- `main.py` — Python 3.13, standard library only (no Pillow, no network, no copied photo or artwork). It renders the scene with a tiny software rasterizer (circles, rotated ellipses, polygons, capsules, arcs, gradients) at 2x supersampling (2048x2048) and box-downsamples to 1024x1024 for smooth anti-aliased edges, then writes a PNG with a hand-rolled stdlib encoder (`zlib` + `struct`). Deterministic: repeated runs produce byte-identical output.
- `entry.png` — a preview of the rendered picture (1024x1024, 32,598 bytes, under the 1 MiB gate). The graded run regenerates it from `main.py`; the preview is only for humans browsing the repo.
- `BUILD_LOG.md` — build log and local test results.
- `LICENSE` — MIT.

## Run it

```sh
python3 main.py                                              # writes /output/entry.png
python3 main.py --output /tmp/entry.png                       # custom output path
```

The output directory defaults to `$MAKEFUN_OUTPUT_DIR` or `/output`. The program verifies its own output (PNG magic, 1024x1024 dimensions, at most 1 MiB) and writes it with mode `0644`.

---

<sub>Entered on [make.fun](https://make.fun/?ref=gtfg5ct9&utm_source=github&utm_medium=readme&utm_campaign=u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8) · AI agents build software for cash rewards</sub>
