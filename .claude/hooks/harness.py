"""Shared parts of the agent hooks. Standard library only, no project-specific paths."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, NoReturn

HOOKS = Path(__file__).resolve().parent
ROOT = HOOKS.parents[1]
RELEASE_SECONDS = 60 * 60

_KEY = hashlib.sha256(str(ROOT).encode()).hexdigest()[:16]
# Both live outside the project, where neither the sandbox nor the edit tools may write.
REGISTRY = Path.home() / ".local/state/agent-harness" / _KEY / "protected-files"
RELEASE = Path.home() / ".config/agent-harness" / _KEY / "release"

# Tool installations that contained commands may read; the rest of HOME is hidden.
_TOOL_DIRS = (".local/share/mise", ".local/state/mise", ".config/mise")
_PASSED_ENV = ("PATH", "LANG", "LC_ALL", "TZ")
_SKIPPED_DIRS = {".git", ".cache", ".venv", "node_modules"}


def block(message: str) -> NoReturn:
    print(message, file=sys.stderr)
    sys.exit(2)


def run_hook(main: Callable[[dict[str, Any]], None]) -> None:
    """Run a hook and fail closed: any unexpected error blocks instead of letting it pass."""
    try:
        main(json.load(sys.stdin))
    except Exception as error:
        block(f"Harness hook failed, blocking to be safe: {type(error).__name__}: {error}")


def protected_dirs() -> list[str]:
    lines = (line.strip() for line in (HOOKS / "protected-paths").read_text().splitlines())
    dirs = [line for line in lines if line and not line.startswith("#")]
    if not dirs:
        raise ValueError("protected-paths is empty")
    return dirs


def protected_files() -> set[Path]:
    """Every file that was ever seen committed below a protected directory.

    The registry only grows, so rewriting git history does not lift the protection.
    """
    dirs = protected_dirs()
    known = set(REGISTRY.read_text().splitlines()) if REGISTRY.exists() else set()
    git = ["git", "-C", str(ROOT)]
    has_commit = subprocess.run([*git, "rev-parse", "-q", "--verify", "HEAD"], capture_output=True)
    if has_commit.returncode == 0:
        listing = subprocess.run(
            [*git, "ls-tree", "-r", "-z", "--name-only", "HEAD", "--", *dirs],
            capture_output=True,
            text=True,
            check=True,
        )
        new = sorted(set(filter(None, listing.stdout.split("\0"))) - known)
        if new:
            REGISTRY.parent.mkdir(parents=True, exist_ok=True)
            with REGISTRY.open("a") as registry:
                registry.writelines(f"{name}\n" for name in new)
            known.update(new)
    return {ROOT / name for name in known} - released_files()


def released_files() -> set[Path]:
    if not RELEASE.exists() or time.time() - RELEASE.stat().st_mtime > RELEASE_SECONDS:
        return set()
    return {ROOT / name for name in RELEASE.read_text().splitlines() if name}


def run_contained(
    command: list[str], timeout: float, writable: Path | None = None
) -> subprocess.CompletedProcess[str]:
    """Run a command that executes agent-written code.

    Hooks run outside Claude Code's sandbox, so this builds its own: no network, no host
    sockets, an empty HOME, a clean environment, and write access to the project only,
    minus protected directories, git data and the harness itself.
    """
    bwrap = shutil.which("bwrap")
    if bwrap is None:
        raise RuntimeError("bubblewrap (bwrap) is not installed")
    home = Path.home()
    args = [bwrap, "--die-with-parent", "--new-session", "--unshare-all", "--clearenv"]
    for name in _PASSED_ENV:
        if name in os.environ:
            args += ["--setenv", name, os.environ[name]]
    args += ["--setenv", "HOME", str(home)]
    args += ["--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc"]
    for hidden in ("/tmp", "/var/tmp", "/run", str(home)):
        args += ["--tmpfs", hidden]
    for tool_dir in _TOOL_DIRS:
        args += ["--ro-bind-try", str(home / tool_dir), str(home / tool_dir)]
    args += ["--bind", str(ROOT), str(ROOT)]
    for name in (".git", ".claude", ".githooks", *protected_dirs()):
        args += ["--ro-bind-try", str(ROOT / name), str(ROOT / name)]
    for folder, subdirs, files in os.walk(ROOT):
        subdirs[:] = [name for name in subdirs if name not in _SKIPPED_DIRS]
        for name in files:
            if name == ".env" or name.startswith(".env."):
                args += ["--ro-bind", "/dev/null", str(Path(folder) / name)]
    if writable is not None:
        args += ["--bind", str(writable), str(writable)]
    args += ["--chdir", str(ROOT), "--", *command]
    return subprocess.run(
        args,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        timeout=timeout,
    )
