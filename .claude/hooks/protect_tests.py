"""PreToolUse: keep the agent from changing committed tests and gold data.

Edit tools are checked exactly, by resolved path. The shell check is a first line of
defence with a clear message; text matching cannot catch every way to write a file. The
actual boundary for the shell is sandbox.filesystem.denyWrite in ../settings.json.
"""

import itertools
import re
import shlex
import sys
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import ROOT, block, protected_dirs, protected_files, run_hook

SHELLS = {"sh", "bash", "zsh", "dash"}
WRAPPERS = {"env", "sudo", "command", "exec", "nice", "nohup", "time", "timeout", "xargs"}
CHANGES_ALL_ARGS = {"rm", "unlink", "shred", "truncate", "tee", "patch"}
CHANGES_LAST_ARG = {"cp", "install", "ln", "rsync"}
CHANGES_IN_PLACE = {"sed", "perl"}
GIT_CHANGES = {"checkout", "restore", "rm", "mv", "clean", "apply"}


def explain(target: str) -> str:
    return (
        f"Blocked: {target} is a committed test or gold file, or contains one.\n"
        "Fix the production code instead. New test files are allowed (use the Write tool).\n"
        "If the file itself is wrong, stop and ask the user, who can release it from their "
        "own terminal:\n"
        "  python3 .claude/hooks/release.py <file>"
    )


class ShellCheck:
    def __init__(self, files: set[Path], cwd: Path) -> None:
        self.files = files
        self.cwd = cwd

    def touches(self, argument: str) -> bool:
        """Whether the argument names a protected file or a directory that contains one."""
        path = (self.cwd / Path(argument).expanduser()).resolve()
        if any(char in argument for char in "*?["):
            pattern = str(path)
            return any(
                fnmatch(str(candidate), pattern)
                for file in self.files
                for candidate in (file, *file.parents)
            )
        return any(file == path or path in file.parents for file in self.files)

    def destination(self, args: list[str]) -> list[str]:
        *sources, target = args
        if (self.cwd / target).is_dir():
            return [f"{target}/{Path(source).name}" for source in sources]
        return [target]

    def changed_by(self, argv: list[str]) -> list[str]:
        """The arguments of one simple command that it would write to."""
        wrapped = False
        while argv and (
            re.match(r"\w+=", argv[0])
            or argv[0] in WRAPPERS
            or (wrapped and re.match(r"-|\d", argv[0]))
        ):
            wrapped = wrapped or argv[0] in WRAPPERS
            argv = argv[1:]
        if not argv:
            return []
        name, raw = Path(argv[0]).name, argv[1:]
        args = [arg for arg in raw if not arg.startswith("-")]

        if name == "cd" and args:
            self.cwd = (self.cwd / Path(args[0]).expanduser()).resolve()
        elif name in SHELLS:
            for flag, script in itertools.pairwise(raw):
                if re.fullmatch(r"-\w*c", flag):
                    self.check(script)
        elif name in CHANGES_ALL_ARGS:
            return args
        elif name in CHANGES_LAST_ARG and len(args) > 1:
            return self.destination(args)
        elif name == "mv" and len(args) > 1:
            return args[:-1] + self.destination(args)
        elif name in CHANGES_IN_PLACE:
            if any(re.match(r"--in-place|-[a-zA-Z]*i", arg) for arg in raw):
                return args
        elif name == "dd":
            return [arg.removeprefix("of=") for arg in args if arg.startswith("of=")]
        elif name == "find" and "-delete" in raw:
            return args[:1]
        elif name == "git":
            while raw and raw[0].startswith("-"):
                raw = raw[2:] if raw[0] in ("-C", "-c") else raw[1:]
            if raw and raw[0] in GIT_CHANGES:
                return [arg for arg in raw[1:] if not arg.startswith("-")]
        return []

    def check(self, command: str) -> None:
        lexer = shlex.shlex(
            command.replace("\\\n", " ").replace("\n", " ; "), posix=True, punctuation_chars=True
        )
        lexer.whitespace_split = True
        lexer.commenters = ""
        try:
            tokens = list(lexer)
        except ValueError:
            # Unparsable, for example unbalanced quotes: be strict about any mention.
            for name in protected_dirs():
                if name in command:
                    block(explain(name))
            return

        argv: list[str] = []
        redirect = ""
        for token in [*tokens, ";"]:
            if redirect:
                if ">" in redirect and self.touches(token):
                    block(explain(token))
                redirect = ""
            elif re.fullmatch(r"[();<>|&]+", token):
                if "<" in token or ">" in token:
                    redirect = token
                    continue
                for target in self.changed_by(argv):
                    if self.touches(target):
                        block(explain(target))
                argv = []
            else:
                argv.append(token)


def main(payload: dict[str, Any]) -> None:
    tool_input = payload["tool_input"]
    files = protected_files()
    cwd = Path(payload.get("cwd") or ROOT)
    if "command" in tool_input:
        if tool_input.get("dangerouslyDisableSandbox"):
            block("Blocked: commands must stay inside the sandbox.")
        ShellCheck(files, cwd).check(tool_input["command"])
        return
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not target:
        block("Blocked: the edit names no file, so it cannot be checked.")
    if (cwd / target).resolve() in files:
        block(explain(target))


run_hook(main)
