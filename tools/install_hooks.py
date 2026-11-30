"""Point git at the tracked hooks in .githooks (docs/CHECKS.md). Run once per clone: ``python3 tools/install_hooks.py``.

It sets ``core.hooksPath``, which lives in the repository's shared git config, so every worktree of the clone gets the
hooks (each runs its own checkout's copy; a worktree on a branch without ``.githooks`` runs none). It does nothing in
CI, outside a git checkout, or when ``core.hooksPath`` already points somewhere else.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ".githooks"


def install(root: Path = ROOT, env: dict | None = None) -> str:
    env = os.environ if env is None else env
    if env.get("CI"):
        return "skipped: CI"
    if not (root / HOOKS).is_dir():
        return "skipped: no .githooks"

    def git(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)

    if git("rev-parse", "--git-dir").returncode:
        return "skipped: not a git checkout"
    current = git("config", "--get", "core.hooksPath").stdout.strip()
    if current == HOOKS:
        return "already installed"
    if current:
        return f"skipped: core.hooksPath is already {current}"
    done = git("config", "core.hooksPath", HOOKS)
    if done.returncode:
        raise SystemExit(f"git hooks: could not install ({done.stderr.strip()})")
    return "installed"


if __name__ == "__main__":
    print(f"git hooks: {install()}")
    sys.exit(0)
