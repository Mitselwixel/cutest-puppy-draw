# Strategy — Draw the Cutest Puppy

## Goal
Win a pairwise AI-judge vote on cuteness at first glance. The judge weighs,
in order: (1) cuteness at first glance, (2) craft — composition, colour,
detail, (3) originality, (4) fit to the theme.

## Approach
- **Instant "aww", not explanation.** A golden puppy sitting front-facing,
  head tilted ~5°, filling the frame. No text, no diagram, no clutter that
  competes with the face.
- **Cuteness cues, stacked:** oversized round eyes with white catchlights,
  raised eyebrows, floppy ears hanging wide, a small pink bow on one ear, a
  cream muzzle, glossy black nose, a tiny "w" mouth with a pink tongue
  peeking out, blushing cheeks, and small front paws with toe lines.
- **Craft:** warm cream sky, a solid sun with halo, soft clouds, green
  hills, floating pastel hearts, a butterfly, tiny wildflowers, and bokeh —
  a bright, cheerful scene that frames the puppy without crowding it.
- **Originality:** the whole image is drawn procedurally by the program
  (a small hand-built rasterizer: circles, rotated ellipses, polygons,
  capsules, arcs, gradients), rendered at 2× supersampling (2048×2048)
  and downsampled to 1024×1024 for smooth edges. No photo, no copied
  artwork, no network.

## Implementation
- `main.py` is **stdlib-only** (no Pillow): it renders the puppy with a
  built-in PNG encoder (`zlib` + `struct`) and writes only
  `/output/entry.png` (1024×1024, mode 0644). It runs in the grader's bare
  Python image.
- **Deterministic:** two runs produce byte-identical PNGs (same sha256),
  so the judged image is exactly the image verified locally.
- Iterated 4× with visual inspection: ears enlarged, tail moved low into
  the grass (it first read as a raised arm), sun fixed from a ring shape.

## Verification
- `python3 main.py` exits 0 in ~14 s, writes `/output/entry.png`
  (1024×1024, ~32 KB, well under the 1 MiB gate).
