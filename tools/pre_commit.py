"""The pre-commit hook: lint, types and the tests related to what is staged (docs/CHECKS.md).

    python3 tools/pre_commit.py                # what .githooks/pre-commit runs, on the staged files
    python3 tools/pre_commit.py --plan FILE…   # print what would run for these paths; run nothing

Docs only staged: no lint and no types, only the tests that read docs (``DOC_GUARDS``, and the web-build test for
``DOC_PINNED``). Otherwise:

- **Python and everything the engine ships** (any staged file that is not docs and not under ``web/``): ``ruff check .``
  at the version ``ruff.toml`` requires, then pytest on the related test files. Related means the staged test files,
  the tests that import a staged module, and the repo-wide guard tests (``GUARDS``). When nothing maps, or a shared test
  helper or a fixture is staged, the whole suite runs. There is no Python type checker.
- **web/**: Biome at the version ``web/biome.jsonc`` names, ``npm run typecheck`` and ``vitest related``. They need
  ``web/node_modules``. Where Node must not run (the deploy host, CLAUDE.md), ``JOURNAL_SKIP_WEB_CHECKS=1`` skips them
  and says so; CI runs them. A ``web/`` change alone runs no Python, so a stale committed build
  (``tests/test_web_build.py``) shows only in CI: the new build is CI's artifact, made from the commit.
- **Check plumbing** (``PLUMBING``: workflows, hooks, lint config, the gate scripts) runs the guard and hook tests, not
  the whole suite; a staged gate or privacy script also runs the scripts' own ``node --test``.

The checks read the working tree, not the index. On a machine whose tests go through a job queue, set the queue's
command prefix once per clone, ``git config journal.preCommitRunner "<prefix>"``: it prefixes the test commands in every
worktree, for every process that commits, agents included. ``$PRE_COMMIT_RUNNER`` overrides it for one run. There is no type check to skip and no fallback that skips quietly: a check that cannot
start fails the commit. ``git commit --no-verify`` skips the hook once; CI is the backstop.

``core.hooksPath`` is relative, so each worktree runs its own copy of this file.
"""
from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Cheap tests that read the whole tree, so any staged code can break them.
GUARDS = ("tests/test_purity.py", "tests/test_serve_fence.py", "tests/test_mcp_fence.py",
          "tests/test_install_scan.py", "tests/test_no_conflict_markers.py")
DOC_DIRS = ("docs/", "design/")
# Tests that read prose: a conflict marker, or a line Hermes' install scanner blocks, can arrive in a docs-only commit.
DOC_GUARDS = ("tests/test_install_scan.py", "tests/test_no_conflict_markers.py")
# Docs whose wording tests/test_web_build.py asserts on.
DOC_PINNED, DOC_PINNED_TEST = ("AGENTS.md", "DEPLOY.md"), "tests/test_web_build.py"
# What configures the checks and ships no behaviour: no test beyond HOOK_TESTS and the guards reads it.
PLUMBING = (".github/", ".githooks/", ".gitignore", "ruff.toml", "tools/pr-gates/", "tools/privacy/")
HOOK_TESTS = "tests/test_hooks.py"
NODE_TESTS = ("tools/pr-gates/pr-gates.test.mjs", "tools/privacy/privacy-scan.test.mjs")
# Variables git sets for a hook. A test that makes its own temporary repository would act on this one with them set.
GIT_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR", "GIT_PREFIX",
            "GIT_NAMESPACE", "GIT_ALTERNATE_OBJECT_DIRECTORIES")


def is_docs(path: str) -> bool:
    """Prose nothing runs or ships. Markdown under src/, skills/, tests/ is source: practices, the skill, goldens."""
    if path == "LICENSE":
        return True
    if path.startswith(DOC_DIRS):
        return True
    if path.startswith("web/"):
        return path.endswith(".md")
    return path.endswith(".md") and ("/" not in path or path.startswith(".github/"))


def ruff_version(root: Path = ROOT) -> str:
    found = re.search(r'^required-version = "==([\d.]+)"', (root / "ruff.toml").read_text(encoding="utf-8"), re.M)
    if not found:
        raise SystemExit('pre-commit: ruff.toml has no `required-version = "==X.Y.Z"` line')
    return found.group(1)


def biome_version(root: Path = ROOT) -> str:
    found = re.search(r"biomejs\.dev/schemas/([\d.]+)/", (root / "web" / "biome.jsonc").read_text(encoding="utf-8"))
    if not found:
        raise SystemExit('pre-commit: web/biome.jsonc has no versioned "$schema" line')
    return found.group(1)


def _module_of(path: str) -> str | None:
    """src/journal/serve/push.py -> journal.serve.push; a package's __init__.py -> the package; tools/x.py -> x."""
    if re.fullmatch(r"tools/\w+\.py", path):
        return path[len("tools/"):-len(".py")]
    if not (path.startswith("src/") and path.endswith(".py")):
        return None
    parts = path[len("src/"):-len(".py")].split("/")
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _imports(text: str, module: str) -> bool:
    package, _, name = module.rpartition(".")
    if re.search(rf"\b{re.escape(module)}\b", text):
        return True
    if not package:
        return False
    # `from journal import a, b` and the parenthesised form
    for found in re.finditer(rf"^\s*from {re.escape(package)} import (\([^)]*\)|[^\n]+)", text, re.M):
        if re.search(rf"\b{re.escape(name)}\b", found.group(1)):
            return True
    return False


def related_tests(staged: list[str], root: Path = ROOT) -> list[str] | None:
    """The test files to run for these staged paths, or None for the whole suite."""
    tests = sorted((root / "tests").glob("test_*.py"))
    texts = {f"tests/{t.name}": t.read_text(encoding="utf-8") for t in tests}
    chosen: set[str] = set()
    for path in staged:
        if is_docs(path) or path.startswith("web/"):
            continue
        if re.fullmatch(r"tests/test_[^/]*\.py", path):
            if path in texts:          # a deleted test file has nothing to run
                chosen.add(path)
            continue
        if path.startswith(PLUMBING):
            if HOOK_TESTS in texts:
                chosen.add(HOOK_TESTS)
            continue
        if path.startswith("tests/"):  # helpers, fixtures and goldens: no telling which tests read them
            return None
        module = _module_of(path)
        found = {name for name, text in texts.items() if module and _imports(text, module)}
        if not found:
            return None
        chosen |= found
    return sorted(chosen | {g for g in GUARDS if g in texts})


def plan(staged: list[str], root: Path = ROOT, env: dict | None = None) -> list[tuple[str, str, list[str]]]:
    """(name, directory relative to the root, command) for each check, in order."""
    env = os.environ if env is None else env
    if not staged:
        return []
    runner = shlex.split(env.get("PRE_COMMIT_RUNNER", ""))
    pytest = [*runner, "uv", "run", "--with", "pytest", "--with", "pyyaml", "python", "-m", "pytest", "-q"]
    code = [p for p in staged if not is_docs(p)]
    if not code:
        pinned = [DOC_PINNED_TEST] if any(p in DOC_PINNED for p in staged) else []
        return [("doc tests", ".", [*pytest, *DOC_GUARDS, *pinned])]
    steps = []
    web = [p for p in code if p.startswith("web/")]
    if any(p.startswith(("tools/pr-gates/", "tools/privacy/")) for p in code):
        steps.append(("gate scripts", ".", ["node", "--test", *NODE_TESTS]))
    if any(not p.startswith("web/") for p in code):
        steps.append(("ruff", ".", ["uvx", f"ruff@{ruff_version(root)}", "check", "."]))
        if any(p.startswith("src/journal/library/") for p in code) or "tools/gen_builtins.py" in code:
            steps.append(("built-ins", ".", ["uv", "run", "python", "tools/gen_builtins.py", "--check"]))
        tests = related_tests(code, root)
        steps.append(("tests", ".", [*pytest, *(tests or [])]))
    if web and env.get("JOURNAL_SKIP_WEB_CHECKS") != "1":
        steps.append(("web lint", "web", ["npx", "--yes", f"@biomejs/biome@{biome_version(root)}", "lint",
                                           "--error-on-warnings", "."]))
        steps.append(("web types", "web", ["npm", "run", "typecheck"]))
        sources = [p[len("web/"):] for p in web if re.search(r"\.[cm]?[jt]sx?$", p) and (root / p).is_file()]
        if sources:
            steps.append(("web tests", "web", [*runner, "npx", "--no-install", "vitest", "related", "--run",
                                                "--passWithNoTests", *sources]))
    return steps


def staged_files(root: Path = ROOT) -> list[str]:
    # Deletions and both sides of a rename count: removing a module can break a test.
    done = subprocess.run(["git", "-C", str(root), "diff", "--cached", "--name-only", "--no-renames", "-z"],
                          capture_output=True, check=True)
    return [p for p in done.stdout.decode("utf-8", "replace").split("\0") if p]


def with_runner(env: dict, root: Path = ROOT) -> dict:
    """``env`` with PRE_COMMIT_RUNNER taken from the clone's ``journal.preCommitRunner`` when the run does not set it."""
    if "PRE_COMMIT_RUNNER" in env:
        return env
    done = subprocess.run(["git", "-C", str(root), "config", "--get", "journal.preCommitRunner"], capture_output=True,
                          text=True)
    return {**env, "PRE_COMMIT_RUNNER": done.stdout.strip()} if done.returncode == 0 else env


def clean_env(env: dict) -> dict:
    return {k: v for k, v in env.items() if k not in GIT_VARS}


def main(argv: list[str]) -> int:
    if argv[:1] == ["--plan"]:
        for name, where, command in plan(argv[1:], env=with_runner(dict(os.environ))):
            print(f"{name} ({where}): {shlex.join(command)}")
        return 0
    staged = staged_files()
    steps = plan(staged, env=with_runner(dict(os.environ)))
    if any(p.startswith("web/") and not is_docs(p) for p in staged):
        if os.environ.get("JOURNAL_SKIP_WEB_CHECKS") == "1":
            print("pre-commit: web checks SKIPPED (JOURNAL_SKIP_WEB_CHECKS=1). CI runs them.", file=sys.stderr)
        elif not (ROOT / "web" / "node_modules").is_dir():
            print("pre-commit: web/ is staged but web/node_modules is missing. Run `npm ci` in web/, or, where Node must "
                  "not run, commit with JOURNAL_SKIP_WEB_CHECKS=1 (CI runs the web checks).", file=sys.stderr)
            return 1
    if not steps:
        return 0
    env = clean_env(dict(os.environ))
    for name, where, command in steps:
        print(f"pre-commit: {name}", flush=True)
        if shutil.which(command[0]) is None:
            print(f"pre-commit: {name} cannot run: `{command[0]}` is not on PATH.", file=sys.stderr)
            return 1
        if subprocess.run(command, cwd=ROOT / where, env=env).returncode:
            print(f"pre-commit: {name} failed. Fix it, or skip the hook once with `git commit --no-verify`.",
                  file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
