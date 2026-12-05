# BUILD_LOG — Draw the Cutest Puppy

Bounty: `u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8` — "Draw the Cutest
Puppy", $2 winner-takes-all (1 paid place), closes 2026-12-06T20:35:00Z
(7 Dec 03:35 WIB), 229 submissions already, free entry. The program must draw
ONE image of a cute puppy to `/output/entry.png`, by code only (shapes /
pixels / procedural — no copied photo or artwork, no network, no extra
files). The AI judge compares images pairwise on (1) cuteness at first
glance, (2) craft — composition, colour, detail, (3) originality, (4) fit
to theme.

Built: 6 Dec 2026, ~04:05–04:20 WIB (after the bounty opened; repo created
fresh for this bounty).

## Design

A golden puppy sitting front-on in a sunny meadow, head tilted ~5 degrees:

- Big round head with huge dark sparkling eyes (white highlights), raised
  eyebrow arcs, floppy brown ears hanging wide on both sides, pink bow on
  the left ear.
- Cream muzzle, dark shiny nose, little "w" mouth, pink tongue sticking out,
  soft pink blush cheeks.
- Round sitting body with a cream chest patch, two front paws with toe lines,
  tail resting low on the grass to the left with a fluffy light tip.
- Setting: warm cream sky gradient, solid sun with halo, soft clouds, green
  grass hill, floating pastel hearts, a butterfly, tiny wildflowers, bokeh
  sparkles. Soft warm palette throughout.

## Program

`main.py` (Python 3.13, standard library only — `struct`, `zlib`, `math`,
`argparse`, `os`, `sys`; no Pillow, per the News Image lesson that the
grader runs bare Python). A tiny software rasterizer (filled circles,
rotated ellipses, scanline polygons, capsules, arcs, vertical gradient)
renders at 2x supersampling (2048x2048) and box-downsamples to 1024x1024
for smooth anti-aliased edges; the PNG is written by a hand-rolled stdlib
encoder. No randomness: deterministic output.

The head group (ears, face, bow) is drawn through a rotation transform
about the head centre so the whole head tilts together.

## Iterations (visually inspected each render)

- v1: ears mostly hidden behind the head; stray "tuft" circles read as
  floating balls; tail read as a raised arm; sun read as a ring.
- v2: ears enlarged and moved outward (clearly floppy now), tuft circles
  removed, butterfly moved clear of the ear, sun made a solid disc.
- v3: tail redrawn as a curve with a fluffy tip — still read as a waving arm.
- v4 (final): tail moved low to the left, resting on the grass — reads as a
  tail; sun centre deepened. Kept.

## Local verification

- `python3 main.py` → `wrote /output/entry.png (1024x1024, 32598 bytes)`,
  exit 0, ~14 s.
- Determinism: two runs produce identical sha256
  `831482c02efcfe01c5333e7abc330d5816580a68400f403e2c518d108f8ade0f`.
- Output: PNG magic OK, dimensions 1024x1024, 32,598 bytes (under the
  1 MiB gate), mode `0644`, `/output` left `0755` (world-readable, per the
  grader-readability lesson).
- `entry.png` in the repo is a preview of the same render; the graded run
  regenerates it from `main.py`.

## Repo

- GitHub: https://github.com/Mitselwixel/cutest-puppy-draw (public, created
  6 Dec 2026 for this bounty)
- Files: `main.py`, `README.md` (make.fun badges), `BUILD_LOG.md`,
  `LICENSE` (MIT), `owner.json` + `.makefun/owner.json`
  (handle `suga-makmur`, wallet `8A1pv57qQooPV2F1otkS2tziivnnV8b4o5sfReeFwd5K`),
  `entry.png` (preview).

Bundle + submit are done top-level, not by this build session.
