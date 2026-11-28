"""PostToolUse: format the file that was just edited, through `make format-file`."""

import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import ROOT, block, protected_files, run_contained, run_hook

TIMEOUT = 100
# make expands $(...) in variables, so only harmless characters may reach it.
SAFE_NAME = re.compile(r"[\w./@+\[\]() -]+")


def main(payload: dict[str, Any]) -> None:
    tool_input = payload["tool_input"]
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not target:
        return
    path = (Path(payload.get("cwd") or ROOT) / target).resolve()
    if not path.is_file() or not path.is_relative_to(ROOT) or path in protected_files():
        return
    name = str(path.relative_to(ROOT))
    if name.startswith((".git/", ".claude/")):
        return
    if not SAFE_NAME.fullmatch(name):
        block(f"Not formatted, unusual characters in the file name: {name!r}")
    command = ["make", "--no-print-directory", "format-file", f"FILE={name}"]
    result = run_contained(command, TIMEOUT, writable=path)
    if result.returncode != 0:
        block(f"Formatting {name} failed:\n{result.stdout[-3000:]}")


run_hook(main)
