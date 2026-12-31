#!/usr/bin/env python3
"""Validate the expected public artifact set without credentials or network."""
import json
import sys
from pathlib import Path
from xml.etree import ElementTree

EXPECTED = frozenset({
    "stats.svg", "streak.svg", "languages.svg", "weekday.svg", "activity.svg",
    "trophies.svg", "quote.svg", "metrics.json", "snake-dark.svg", "snake-light.svg",
})


def check(directory: Path) -> None:
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("Expected a regular artifact directory")
    files = list(directory.iterdir())
    if {file.name for file in files} != EXPECTED:
        raise ValueError("Unexpected or missing public profile artifact name")
    for file in files:
        if file.is_symlink() or not file.is_file() or file.stat().st_size == 0:
            raise ValueError("Expected non-empty regular artifact files")
        if file.suffix == ".svg":
            if ElementTree.parse(file).getroot().tag != "{http://www.w3.org/2000/svg}svg":
                raise ValueError("Expected SVG output")
    metrics = json.loads((directory / "metrics.json").read_text(encoding="utf-8"))
    if "private" in metrics["year"]:
        raise ValueError("Unexpected restricted-contribution count in public output")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
