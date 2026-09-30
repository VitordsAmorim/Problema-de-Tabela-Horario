"""Target comum; o stdout contém apenas custo e tempo."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from timetable.experiments.comparacao.sintonia import target  # noqa: E402

if __name__ == "__main__":
    target(sys.argv[1:])
