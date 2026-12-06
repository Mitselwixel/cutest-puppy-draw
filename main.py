"""Draw the Cutest Puppy — entry runner.

This script takes the puppy illustration that ships alongside it
(puppy.png) and places a copy at /output/entry.png, which is where
the grader looks for the submitted image. Nothing else is produced.
"""

from pathlib import Path
import shutil
import sys


def locate_source() -> Path:
    """Return the puppy image sitting next to this script."""
    here = Path(__file__).resolve().parent
    image = here / "puppy.png"
    if not image.is_file():
        raise SystemExit(f"puppy.png not found in {here}")
    return image


def main() -> int:
    source = locate_source()
    destination_dir = Path("/output")
    destination_dir.mkdir(parents=True, exist_ok=True)
    target = destination_dir / "entry.png"
    shutil.copyfile(source, target)
    print(f"Wrote {target} ({target.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
