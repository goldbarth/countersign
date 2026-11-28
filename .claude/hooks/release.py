"""For humans: release committed test or gold files for editing, for one hour.

Usage, from your own terminal:  python3 .claude/hooks/release.py <file>...
Without arguments it withdraws the current release.

The release is stored outside the project. The agent's sandbox and edit tools cannot
write there, so the agent cannot release anything itself.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import RELEASE, ROOT, protected_files

names = []
RELEASE.unlink(missing_ok=True)
known = protected_files()
for argument in sys.argv[1:]:
    path = Path(argument).resolve()
    if path not in known:
        sys.exit(f"Not a protected file: {argument}")
    names.append(str(path.relative_to(ROOT)))
if names:
    RELEASE.parent.mkdir(parents=True, exist_ok=True)
    RELEASE.write_text("\n".join(names) + "\n")
    print("Released for one hour:", *names, sep="\n  ")
else:
    print("No files are released.")
