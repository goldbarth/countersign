@AGENTS.md

# Claude Code

- Hooks and sandbox are configured in `.claude/settings.json`; you cannot edit `.claude/` or `.githooks/`.
- The stop gate runs `make check-fast` whenever you finish and blocks while it is red.
- If the test protection blocks you, do not look for a way around it: fix the code or ask Felix for a release.
- Bash cannot write to the protected test directories. Create new test files with the Write tool.
