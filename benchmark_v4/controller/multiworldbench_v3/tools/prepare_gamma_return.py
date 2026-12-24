"""Convert recorded persistence/revisit camera deltas to GammaWorld inputs."""

import argparse
import json
import math
import shutil
from pathlib import Path


def convert(data, rows, persistence):
    """Keep keyboard actions and idle padding from the original GammaWorld input."""
    camera = data["camera"]
    if len(camera) != len(data["keyboard"]) or len(camera) < 189:
        raise ValueError("expected aligned camera and keyboard inputs for 189 frames")
    if len(rows) != (181 if persistence else 180):
        raise ValueError("unexpected number of recorded frames")
    if any(pair != [0, 0] for pair in camera[len(rows):]):
        raise ValueError("nonzero camera padding")
    fixed = []
    for index, row in enumerate(rows):
        radians = row["action"]["camera"]
        degrees = [math.degrees(x) for x in radians]
        expected = radians if persistence else degrees
        if len(expected) != 2 or len(camera[index]) != 2 or not all(
            math.isclose(x, y, abs_tol=1e-3) for x, y in zip(camera[index], expected)
        ):
            raise ValueError(f"unexpected legacy camera units or alignment at frame {index}")
        fixed.append([x / 15 for x in degrees])
    return {**data, "camera": fixed + camera[len(rows):]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path, required=True)
    parser.add_argument("--by-task", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases = sorted(p for p in args.original.glob("MWB*") if p.is_dir())
    if not cases:
        parser.error("no case directories found")
    args.output.mkdir(parents=True, exist_ok=False)
    for src in cases:
        if "-S-SP" in src.name:
            suite = "persistence"
        elif "-R-H" in src.name:
            suite = "revisit"
        else:
            parser.error(f"unsupported case {src.name}")
        raw = args.by_task / suite / src.name
        dst = args.output / src.name
        dst.mkdir()
        for side, role in (("left", "alpha"), ("right", "bravo")):
            name = f"action_{side}.json"
            data = json.loads((src / name).read_text())
            rows = json.loads((raw / f"{role}_actions.json").read_text())
            fixed = convert(data, rows, suite == "persistence")
            (dst / name).write_text(json.dumps(fixed, allow_nan=False))
        for name in ("first_frame.png", "prompt.txt"):
            shutil.copyfile(src / name, dst / name)


if __name__ == "__main__":
    main()
