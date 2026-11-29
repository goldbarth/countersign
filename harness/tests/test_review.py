"""Tests for the review step.

Every test runs the real script in a throwaway repository. A fake `codex` records what it
was given, so nothing is sent anywhere. Standard library only, like the hook tests.
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
USAGE_ERROR = 2

FAKE_CODEX = """\
#!/bin/sh
if [ "$1" = --version ]; then echo "codex-cli 9.9.9"; exit 0; fi
printf '%s\\n' "$@" >"$FAKE_LOG/args"
cat >"$FAKE_LOG/input"
while [ $# -gt 0 ]; do
    case "$1" in
    --cd) dir=$2 ;;
    --output-last-message) out=$2 ;;
    esac
    shift
done
(cd "$dir" && find . -type f | sort) >"$FAKE_LOG/files"
env | grep '^GIT_[IOA]' >"$FAKE_LOG/git-env"
[ -z "$FAKE_FAIL" ] || exit 3
printf '%s' "$FAKE_REPORT" >"$out"
"""


class ReviewTests(unittest.TestCase):
    def setUp(self) -> None:
        scratch = REPO / ".cache" / "harness-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.base = Path(tempfile.mkdtemp(dir=scratch))
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)
        self.project = self.base / "project"
        self.log = self.base / "log"
        tools = self.base / "bin"
        for directory in (self.project, self.log, tools):
            directory.mkdir()
        codex = tools / "codex"
        codex.write_text(FAKE_CODEX)
        codex.chmod(0o755)
        self.env = {
            "PATH": f"{tools}:{os.environ['PATH']}",
            "HOME": str(self.base),
            "TMPDIR": str(self.base),
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_SYSTEM": "/dev/null",
            "FAKE_LOG": str(self.log),
            "FAKE_REPORT": "FINDING: something is wrong",
            "FAKE_FAIL": "",
            "REVIEW_PRIVATE": "docs/private.md docs/tracked-private.md",
            "REVIEW_NOT_IN_DIFF": "big.lock",
        }
        self.write("review/reviewer-prompt.md", "PROMPT TEXT\n")
        shutil.copy(REPO / "review" / "review.sh", self.project / "review" / "review.sh")
        self.write(".gitignore", "ignored.txt\n")
        self.write("old.txt", "FIRST COMMIT\n")
        self.git("init", "-q")
        self.commit()
        self.first = self.git("rev-parse", "HEAD")
        self.write("committed.txt", "SECOND COMMIT\n")
        self.write("docs/tracked-private.md", "TRACKED SECRET\n")
        self.write("review/reports/phase-0.md", "OLD REPORT\n")
        self.commit()
        self.write("committed.txt", "SECOND COMMIT\nUNCOMMITTED CHANGE\n")
        self.write("new/untracked.txt", "UNTRACKED FILE\n")
        self.write("docs/private.md", "UNTRACKED SECRET\n")
        self.write("ignored.txt", "IGNORED SECRET\n")
        self.write("big.lock", "GENERATED\n")

    def write(self, name: str, text: str) -> None:
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def git(self, *args: str) -> str:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        command = ["git", *identity, *args]
        result = subprocess.run(
            command, cwd=self.project, env=self.env, check=True, capture_output=True, text=True
        )
        return result.stdout.strip()

    def commit(self) -> None:
        self.git("add", "--all")
        self.git("commit", "-q", "-m", "commit")

    def review(self, *args: str, **env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", "review/review.sh", *args],
            cwd=self.project,
            env=self.env | env,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def logged(self, name: str) -> str:
        path = self.log / name
        self.assertTrue(path.exists(), "codex was not called")
        return path.read_text()

    def report(self, phase: str = "phase-1") -> Path:
        return self.project / "review" / "reports" / f"{phase}.md"

    def assert_codex_was_not_called(self) -> None:
        self.assertFalse((self.log / "args").exists())

    def test_codex_runs_read_only_and_never_asks_for_more(self) -> None:
        self.review("phase-1", self.first)

        args = self.logged("args").splitlines()
        self.assertEqual(args[0], "exec")
        self.assertEqual(args[args.index("--sandbox") + 1], "read-only")
        self.assertEqual(args[-1], "-")
        for expected in (
            'approval_policy="never"',
            'web_search="disabled"',
            "--ephemeral",
            "--ignore-user-config",
            "--ignore-rules",
        ):
            self.assertIn(expected, args)
        for forbidden in ("danger", "bypass", "workspace-write", "approve-for-me", "add-dir"):
            self.assertNotIn(forbidden, " ".join(args))

    def test_input_is_the_prompt_and_everything_since_the_base(self) -> None:
        self.review("phase-1", self.first)

        text = self.logged("input")
        self.assertTrue(text.startswith("PROMPT TEXT\n"))
        for expected in ("phase-1", "+SECOND COMMIT", "+UNCOMMITTED CHANGE", "+UNTRACKED FILE"):
            self.assertIn(expected, text)
        self.assertNotIn("FIRST COMMIT", text)

    def test_root_reviews_the_whole_history(self) -> None:
        self.review("phase-0-1", "root")

        self.assertIn("+FIRST COMMIT", self.logged("input"))
        self.assertIn("+UNTRACKED FILE", self.logged("input"))

    def test_private_ignored_and_old_report_files_are_not_handed_over(self) -> None:
        self.review("phase-1", "root")

        text, files = self.logged("input"), self.logged("files")
        self.assertNotIn("SECRET", text)
        self.assertNotIn("OLD REPORT", text)
        for name in ("private.md", "ignored.txt", "phase-0.md"):
            self.assertNotIn(name, files)

    def test_generated_files_are_readable_but_not_in_the_diff(self) -> None:
        self.review("phase-1", self.first)

        self.assertNotIn("+GENERATED", self.logged("input"))
        self.assertIn("big.lock", self.logged("input"))
        files = self.logged("files").splitlines()
        self.assertIn("./big.lock", files)
        self.assertIn("./new/untracked.txt", files)

    def test_the_repository_stays_unchanged(self) -> None:
        def state() -> tuple[str, str, str]:
            status = self.git("status", "--porcelain", "--untracked-files=all")
            return status, self.git("diff", "--cached"), self.git("count-objects")

        before = state()
        self.review("phase-1", self.first)
        self.logged("args")
        self.report().unlink()

        self.assertEqual(state(), before)
        self.assertEqual(self.logged("git-env"), "")
        leftovers = {path.name for path in self.base.iterdir()}
        self.assertEqual(leftovers, {"project", "log", "bin"})

    def test_report_names_the_reviewer_and_the_base(self) -> None:
        result = self.review("phase-1", self.first, REVIEW_MODEL="some-model")

        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.report().read_text()
        for expected in ("some-model", "codex-cli 9.9.9", self.first, "FINDING: something"):
            self.assertIn(expected, text)
        args = self.logged("args").splitlines()
        self.assertEqual(args[args.index("--model") + 1], "some-model")

    def test_failed_or_empty_review_leaves_no_report(self) -> None:
        for env in ({"FAKE_FAIL": "1"}, {"FAKE_REPORT": ""}, {"FAKE_REPORT": " \n"}):
            with self.subTest(env=env):
                result = self.review("phase-1", self.first, **env)

                self.logged("args")
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.report().exists())

    def test_existing_report_is_not_overwritten(self) -> None:
        self.write("review/reports/phase-1.md", "EARLIER FINDINGS\n")

        result = self.review("phase-1", self.first)

        self.assertEqual(result.returncode, USAGE_ERROR)
        self.assertEqual(self.report().read_text(), "EARLIER FINDINGS\n")
        self.assert_codex_was_not_called()

    def test_wrong_arguments_are_rejected(self) -> None:
        for args in (
            (),
            ("phase-1",),
            ("phase-1", ""),
            ("", self.first),
            ("../phase-1", self.first),
            ("phase-1", "no-such-commit"),
            ("phase-1", "--all"),
        ):
            with self.subTest(args=args):
                self.assertEqual(self.review(*args).returncode, USAGE_ERROR)
                self.assert_codex_was_not_called()

    def test_empty_diff_is_rejected(self) -> None:
        self.commit()

        result = self.review("phase-1", "HEAD")

        self.assertEqual(result.returncode, USAGE_ERROR)
        self.assert_codex_was_not_called()


class ProtectionTests(unittest.TestCase):
    def test_the_review_and_the_makefile_are_protected(self) -> None:
        # Otherwise the agent could weaken the checks or the instructions for its reviewer.
        protected = (REPO / ".claude" / "hooks" / "protected-paths").read_text().splitlines()
        settings = json.loads((REPO / ".claude" / "settings.json").read_text())
        for path in ("Makefile", "review"):
            with self.subTest(path=path):
                self.assertIn(path, protected)
                self.assertIn(f"./{path}", settings["sandbox"]["filesystem"]["denyWrite"])


if __name__ == "__main__":
    unittest.main()
