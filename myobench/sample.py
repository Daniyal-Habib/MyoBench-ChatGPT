"""Reproducible, non-biological software example. No source data in the scientific catalog."""

import math
from functools import cache

from .catalog import ROOT


@cache
def grid_counts() -> bytes:
    """Count cell centres in each closed disk and compare with rounded continuous area."""
    lines = ["observed,predicted,group,unit"]
    for r in range(1, 13):
        axis = range(-r, r + 1)
        count = sum(x * x + y * y <= r * r for x in axis for y in axis)
        lines.append(f"{count},{round(math.pi * r * r)},radius-{r},cells")
    return ("\n".join(lines) + "\n").encode("ascii")


@cache
def sample_bytes() -> bytes:
    data = (ROOT / "examples/grid-counts.csv").read_bytes()
    if data != grid_counts():
        raise ValueError("Bundled sample failed its grid count check")
    return data


def is_sample(raw: bytes) -> bool:
    return len(raw) < 1024 and raw.replace(b"\r\n", b"\n") == grid_counts()
