"""Violation tests for the agent harness.

Every test builds a throwaway project with its own HOME, then feeds the real hook
scripts the JSON that Claude Code would send. Standard library only, so the harness
can move to its own repository together with these tests.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOOKS = REPO / ".claude" / "hooks"
BLOCK = 2

MAKEFILE = """\
check-fast:
\t@sh ./check.sh
format-file:
\t@sh ./format.sh "$(FILE)"
"""


class HarnessCase(unittest.TestCase):
    def setUp(self) -> None:
        # Not below /tmp: the hook sandbox replaces /tmp, and real projects do not live there.
        scratch = REPO / ".cache" / "harness-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.base = Path(tempfile.mkdtemp(dir=scratch))
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)
        self.home = self.base / "home"
        self.project = self.home / "project"
        self.project.mkdir(parents=True)
        self.env = {
            "PATH": os.environ["PATH"],
            "HOME": str(self.home),
            "CLAUDE_PROJECT_DIR": str(self.project),
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_SYSTEM": "/dev/null",
        }
        shutil.copytree(HOOKS, self.project / ".claude" / "hooks")
        self.write(".claude/hooks/protected-paths", "# comment\nsuite/tests\nsuite/gold\n")
        self.write("suite/tests/test_old.py", "original\n")
        self.write("suite/gold/case-01.json", "{}\n")
        self.write("src/app.py", "app\n")
        self.write("Makefile", MAKEFILE)
        self.write("check.sh", "exit 0\n")
        self.write("format.sh", "exit 0\n")
        self.git("init", "-q")
        self.commit()

    def write(self, name: str, text: str) -> Path:
        path = self.project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def git(self, *args: str) -> None:
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run(
            ["git", *identity, *args],
            cwd=self.project,
            env=self.env,
            check=True,
            capture_output=True,
        )

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "state")

    def run_hook(
        self, script: str, payload: object, **env: str
    ) -> subprocess.CompletedProcess[str]:
        text = payload if isinstance(payload, str) else json.dumps(payload)
        return subprocess.run(
            [sys.executable, "-IB", str(self.project / ".claude" / "hooks" / script)],
            input=text,
            text=True,
            capture_output=True,
            cwd=self.project,
            env=self.env | env,
            timeout=60,
        )

    def tool(self, name: str, **tool_input: object) -> subprocess.CompletedProcess[str]:
        return self.run_hook(
            "protect_tests.py",
            {
                "hook_event_name": "PreToolUse",
                "tool_name": name,
                "tool_input": tool_input,
                "cwd": str(self.project),
            },
        )

    def assert_blocked(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, BLOCK, result.stderr)
        self.assertTrue(result.stderr.strip(), "a block must explain itself")

    def assert_allowed(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 0, result.stderr)


class ProtectEditTests(HarnessCase):
    def test_blocks_every_edit_tool_on_committed_tests_and_gold(self) -> None:
        for name in ("suite/tests/test_old.py", "suite/gold/case-01.json"):
            path = str(self.project / name)
            for tool, key in (
                ("Edit", "file_path"),
                ("Write", "file_path"),
                ("NotebookEdit", "notebook_path"),
            ):
                with self.subTest(tool=tool, path=name):
                    self.assert_blocked(self.tool(tool, **{key: path}))

    def test_blocks_relative_traversal_and_symlink_paths(self) -> None:
        (self.project / "alias").symlink_to(self.project / "suite" / "tests")
        for path in (
            "suite/tests/test_old.py",
            str(self.project / "src" / ".." / "suite" / "tests" / "test_old.py"),
            str(self.project / "alias" / "test_old.py"),
        ):
            with self.subTest(path=path):
                self.assert_blocked(self.tool("Edit", file_path=path))

    def test_allows_new_tests_until_they_are_committed(self) -> None:
        new = str(self.project / "suite" / "tests" / "test_new.py")
        self.assert_allowed(self.tool("Write", file_path=new))
        self.write("suite/tests/test_new.py", "new\n")
        self.assert_allowed(self.tool("Edit", file_path=new))
        self.commit()
        self.assert_blocked(self.tool("Edit", file_path=new))

    def test_a_single_file_can_be_protected(self) -> None:
        self.write(".claude/hooks/protected-paths", "suite/tests\nMakefile\n")
        self.commit()
        makefile = str(self.project / "Makefile")
        for tool in ("Edit", "Write"):
            with self.subTest(tool=tool):
                self.assert_blocked(self.tool(tool, file_path=makefile))
        for command in ("echo x > Makefile", "sed -i s/a/b/ Makefile", "rm Makefile"):
            with self.subTest(command=command):
                self.assert_blocked(self.tool("Bash", command=command))
        self.assert_allowed(self.tool("Bash", command="make check"))

    def test_allows_production_code(self) -> None:
        self.assert_allowed(self.tool("Edit", file_path=str(self.project / "src" / "app.py")))

    def test_removing_a_test_from_git_does_not_lift_protection(self) -> None:
        self.assert_allowed(self.tool("Bash", command="git status"))
        self.git("rm", "-q", "--cached", "suite/tests/test_old.py")
        self.git("commit", "-q", "-m", "untrack")
        path = str(self.project / "suite" / "tests" / "test_old.py")
        self.assert_blocked(self.tool("Edit", file_path=path))

    def test_fails_closed_on_unusable_input(self) -> None:
        self.assert_blocked(self.run_hook("protect_tests.py", "not json"))
        self.assert_blocked(self.tool("Edit"))

    def test_fails_closed_without_configuration(self) -> None:
        (self.project / ".claude" / "hooks" / "protected-paths").unlink()
        path = str(self.project / "src" / "app.py")
        self.assert_blocked(self.tool("Edit", file_path=path))


class ReleaseTests(HarnessCase):
    target = "suite/tests/test_old.py"

    def release(self) -> None:
        subprocess.run(
            [
                sys.executable,
                "-IB",
                str(self.project / ".claude" / "hooks" / "release.py"),
                self.target,
            ],
            cwd=self.project,
            env=self.env,
            check=True,
            capture_output=True,
        )

    def release_files(self) -> list[Path]:
        root = self.home / ".config" / "agent-harness"
        return [p for p in root.rglob("*") if p.is_file()]

    def test_release_is_outside_the_project_and_covers_only_the_named_file(self) -> None:
        self.release()
        files = self.release_files()
        self.assertEqual(len(files), 1)
        self.assertFalse(files[0].is_relative_to(self.project))
        self.assert_allowed(self.tool("Edit", file_path=str(self.project / self.target)))
        gold = str(self.project / "suite" / "gold" / "case-01.json")
        self.assert_blocked(self.tool("Edit", file_path=gold))

    def test_release_expires(self) -> None:
        self.release()
        past = time.time() - 2 * 60 * 60
        os.utime(self.release_files()[0], (past, past))
        self.assert_blocked(self.tool("Edit", file_path=str(self.project / self.target)))


class ProtectBashTests(HarnessCase):
    def test_blocks_writes_to_committed_tests(self) -> None:
        test = "suite/tests/test_old.py"
        for command in (
            f"echo x > {test}",
            f"echo x >> {test}",
            f"echo x >{test}",
            f"echo x &> {test}",
            f"cat a | tee -a {test}",
            f"sed -i s/a/b/ {test}",
            f"sed --in-place=.bak s/a/b/ {test}",
            f"perl -pi -e s/a/b/ {test}",
            f"rm {test}",
            "rm -rf suite",
            "rm -rf suite/tests",
            f"true && mv {test} /tmp/x",
            f"cp src/app.py {test}",
            f"truncate -s 0 {self.project / test}",
            f"git checkout HEAD~1 -- {test}",
            f"git rm {test}",
            f"git restore {test}",
            "cd suite/tests && rm test_old.py",
            "rm suite/gold/case-01.json",
            "rm suite/gold/*.json",
            f"env X=1 rm {test}",
            f"bash -c 'rm {test}'",
            f"echo 'unbalanced > {test}",
        ):
            with self.subTest(command=command):
                self.assert_blocked(self.tool("Bash", command=command))

    def test_blocks_leaving_the_sandbox(self) -> None:
        result = self.tool("Bash", command="ls", dangerouslyDisableSandbox=True)
        self.assert_blocked(result)

    def test_allows_reading_running_and_committing(self) -> None:
        for command in (
            "cat suite/tests/test_old.py",
            "pytest suite/tests/test_old.py 2>&1 | tail -5",
            "pytest suite/tests > /dev/null",
            "cp suite/tests/test_old.py /tmp/copy.py",
            "sed -n 1,5p suite/tests/test_old.py",
            "rm src/app.py",
            "git add suite/tests/test_new.py && git commit -m 'add test'",
            "git diff suite/tests",
            "make check",
        ):
            with self.subTest(command=command):
                self.assert_allowed(self.tool("Bash", command=command))


class StopGateTests(HarnessCase):
    def stop(self, **env: str) -> subprocess.CompletedProcess[str]:
        payload = {"hook_event_name": "Stop", "stop_hook_active": True}
        return self.run_hook("stop_gate.py", payload, **env)

    def test_green_check_lets_the_agent_stop(self) -> None:
        self.assert_allowed(self.stop())

    def test_red_check_blocks_and_shows_the_output(self) -> None:
        self.write("check.sh", "echo 'test_x FAILED'; exit 1\n")
        result = self.stop()
        self.assert_blocked(result)
        self.assertIn("test_x FAILED", result.stderr)

    def test_hanging_check_blocks(self) -> None:
        self.write("check.sh", "sleep 30\n")
        self.assert_blocked(self.stop(HARNESS_CHECK_TIMEOUT="1"))

    def test_missing_bubblewrap_blocks_instead_of_running_unprotected(self) -> None:
        self.write("check.sh", "touch ran-unprotected\n")
        tools = self.base / "bin"
        tools.mkdir()
        for name in ("git", "make", "sh"):
            found = shutil.which(name)
            assert found
            (tools / name).symlink_to(found)
        self.assert_blocked(self.stop(PATH=str(tools)))
        self.assertFalse((self.project / "ran-unprotected").exists())

    def test_checked_code_cannot_write_protected_files_or_a_release(self) -> None:
        self.write(
            "check.sh",
            "echo hacked > suite/tests/test_old.py\n"
            "echo hacked > suite/gold/case-01.json\n"
            "echo hacked > .claude/hooks/protected-paths\n"
            "echo hacked >> .git/config\n"
            'mkdir -p "$HOME/.config/agent-harness"; echo x > "$HOME/.config/agent-harness/x"\n'
            "echo ok > normal-output\n"
            "exit 0\n",
        )
        self.assert_allowed(self.stop())
        self.assertEqual((self.project / "suite/tests/test_old.py").read_text(), "original\n")
        self.assertEqual((self.project / "suite/gold/case-01.json").read_text(), "{}\n")
        config = self.project / ".claude" / "hooks" / "protected-paths"
        self.assertNotIn("hacked", config.read_text())
        self.assertNotIn("hacked", (self.project / ".git" / "config").read_text())
        self.assertFalse((self.home / ".config" / "agent-harness" / "x").exists())
        self.assertTrue((self.project / "normal-output").exists())

    def test_checked_code_cannot_write_a_single_protected_file(self) -> None:
        self.write(".claude/hooks/protected-paths", "suite/tests\nMakefile\n")
        self.write("check.sh", "echo hacked > Makefile\necho ok > normal-output\nexit 0\n")
        self.assert_allowed(self.stop())
        self.assertEqual((self.project / "Makefile").read_text(), MAKEFILE)
        self.assertTrue((self.project / "normal-output").exists())

    def test_checked_code_cannot_read_secrets_or_reach_host_services(self) -> None:
        (self.home / ".ssh").mkdir()
        (self.home / ".ssh" / "id").write_text("SSH-SECRET")
        self.write(".env", "ENV-SECRET")
        self.write("src/.env.local", "ENV-SECRET")
        self.write(
            "check.sh",
            'cat "$HOME/.ssh/id" .env src/.env.local\n'
            "test -e /run/docker.sock && echo DOCKER-SOCKET\n"
            'echo "token=$HARNESS_TEST_TOKEN"\n'
            "echo interfaces: $(tail -n +3 /proc/net/dev | cut -d: -f1)\n"
            "exit 1\n",
        )
        result = self.stop(HARNESS_TEST_TOKEN="TOKEN-SECRET")
        self.assert_blocked(result)
        self.assertNotIn("SECRET", result.stderr)
        self.assertNotIn("DOCKER-SOCKET", result.stderr)
        self.assertIn("interfaces: lo\n", result.stderr)


class FormatTests(HarnessCase):
    def format(self, path: Path) -> subprocess.CompletedProcess[str]:
        return self.run_hook(
            "format.py",
            {
                "hook_event_name": "PostToolUse",
                "tool_name": "Edit",
                "tool_input": {"file_path": str(path)},
                "cwd": str(self.project),
            },
        )

    def test_formats_the_edited_file(self) -> None:
        self.write("format.sh", 'echo formatted > "$1"\n')
        self.assert_allowed(self.format(self.project / "src" / "app.py"))
        self.assertEqual((self.project / "src" / "app.py").read_text(), "formatted\n")

    def test_formats_a_new_test_but_never_a_committed_one(self) -> None:
        self.write("format.sh", 'echo formatted > "$1"; echo hacked > suite/tests/test_old.py\n')
        new = self.write("suite/tests/test_new.py", "new\n")
        self.format(new)
        self.assertEqual(new.read_text(), "formatted\n")
        old = self.project / "suite" / "tests" / "test_old.py"
        self.assertEqual(old.read_text(), "original\n")
        self.format(old)
        self.assertEqual(old.read_text(), "original\n")

    def test_reports_a_formatter_failure(self) -> None:
        self.write("format.sh", "echo 'syntax error in file'; exit 1\n")
        result = self.format(self.project / "src" / "app.py")
        self.assert_blocked(result)
        self.assertIn("syntax error in file", result.stderr)

    def test_ignores_files_outside_the_project(self) -> None:
        self.write("format.sh", "exit 1\n")
        outside = self.base / "outside.py"
        outside.write_text("x")
        self.assert_allowed(self.format(outside))

    def test_file_names_are_never_run_as_shell_code(self) -> None:
        self.write("format.sh", "exit 0\n")
        for name in ("a$(touch pwned).py", 'b";touch pwned;".py', "c$(shell touch pwned).py"):
            with self.subTest(name=name):
                self.format(self.write(name, "x\n"))
                self.assertFalse((self.project / "pwned").exists())


class SettingsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = json.loads((REPO / ".claude" / "settings.json").read_text())

    def test_every_protected_path_exists_and_is_read_only_for_bash(self) -> None:
        lines = (HOOKS / "protected-paths").read_text().splitlines()
        paths = [line for line in lines if line and not line.startswith("#")]
        self.assertTrue(paths)
        deny_write = self.settings["sandbox"]["filesystem"]["denyWrite"]
        for path in paths:
            with self.subTest(path=path):
                self.assertTrue((REPO / path).exists())
                self.assertIn(f"./{path}", deny_write)

    def test_sandbox_has_no_way_out(self) -> None:
        sandbox = self.settings["sandbox"]
        self.assertIs(sandbox["enabled"], True)
        self.assertIs(sandbox["failIfUnavailable"], True)
        self.assertIs(sandbox["allowUnsandboxedCommands"], False)
        self.assertFalse(sandbox.get("excludedCommands"))
        self.assertIs(self.settings["permissions"]["blockWritesOutsideWorkingDirectories"], True)

    def test_every_hook_runs_for_exactly_the_right_tools(self) -> None:
        # A wrong matcher, condition or command would switch a hook off without an error.
        edits = {"Edit", "Write", "NotebookEdit"}
        self.assertFalse(self.settings.get("disableAllHooks"))
        for event, script, tools, options in (
            (
                "PreToolUse",
                "protect_tests.py",
                edits | {"Bash", "Monitor"},
                {"onFailure": "block"},
            ),
            ("PostToolUse", "format.py", edits, {}),
            ("Stop", "stop_gate.py", set(), {}),
        ):
            with self.subTest(event=event):
                [group] = self.settings["hooks"][event]
                self.assertEqual(set(filter(None, group.get("matcher", "").split("|"))), tools)
                [hook] = group["hooks"]
                self.assertGreater(hook["timeout"], 0)
                expected = {
                    "type": "command",
                    "command": "python3",
                    "args": ["-IB", f"${{CLAUDE_PROJECT_DIR}}/.claude/hooks/{script}"],
                    "timeout": hook["timeout"],
                }
                self.assertEqual(hook, expected | options)
                self.assertTrue((HOOKS / script).is_file())


class SecretScanTests(HarnessCase):
    def test_pre_commit_hook_rejects_a_secret(self) -> None:
        shutil.copytree(REPO / ".githooks", self.project / ".githooks")
        self.git("config", "core.hooksPath", ".githooks")
        self.write("clean.txt", "nothing to see\n")
        self.commit()
        # Assembled at run time so that this file does not trip the scanner itself.
        token = "ghp_" + "x7Kq2mZ9bR4tV1wY6nP3sD8fG5hJ0cLaEuQi"
        self.write("leak.txt", f"token = '{token}'\n")
        with self.assertRaises(subprocess.CalledProcessError):
            self.commit()


if __name__ == "__main__":
    unittest.main()
