"""Stop: the agent may only finish while `make check-fast` is green."""

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import block, run_contained, run_hook

# Must stay below the hook timeout in settings.json: a hook that times out does not block.
TIMEOUT = float(os.environ.get("HARNESS_CHECK_TIMEOUT", "540"))
SHOWN_CHARACTERS = 6000


def main(_payload: dict[str, Any]) -> None:
    try:
        result = run_contained(["make", "--no-print-directory", "check-fast"], TIMEOUT)
    except subprocess.TimeoutExpired:
        block(f"`make check-fast` did not finish within {TIMEOUT:.0f} seconds.")
    if result.returncode != 0:
        block(f"`make check-fast` is red. Fix it first.\n\n{result.stdout[-SHOWN_CHARACTERS:]}")


run_hook(main)
