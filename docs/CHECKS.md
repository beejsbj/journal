# Checks

What runs before a change lands, and what each check cannot see. The suite itself is described in `AGENTS.md`,
*Workflow*, and `README.md`, *Develop*.

## What runs where

| Check | CI job (workflow) | Locally |
| --- | --- | --- |
| ruff (`ruff.toml`) | `lint` (`test.yml`) | pre-commit; `uvx ruff@0.17.6 check .` |
| Biome, web app (`web/biome.jsonc`) | `lint` (`test.yml`) | pre-commit; `npx --yes @biomejs/biome@2.6.9 lint --error-on-warnings .` in `web/` |
| The PR-gate and privacy scripts' own tests | `lint` (`test.yml`) | `node --test tools/pr-gates/pr-gates.test.mjs tools/privacy/privacy-scan.test.mjs` |
| Python suite, built-ins, MCP | `pytest (3.11)`, `pytest (3.12)` (`test.yml`) | pre-commit runs the related tests |
| Web types, tests, committed build, smoke | `build`, `smoke` (`web.yml`) | pre-commit runs types and related tests |
| The PR description has a `## Verification` section | `verification-section` (`pr-gates.yml`) | none |
| No test deleted, skipped or loosened without a reason | `test-integrity` (`pr-gates.yml`) | `PR_BODY= node tools/pr-gates/test-integrity.mjs` |
| No personal path, email or identity; a `LICENSE` | `privacy-scan` (`privacy.yml`) | pre-push; `node tools/privacy/privacy-scan.mjs tree` |
| The deployment's private terms | none (the list is outside the repo) | pre-push; `python3 tools/check_private.py` |
| Review threads resolved with evidence | `review-evidence` | none |

`web.yml` is path-filtered, so `build` and `smoke` do not report on most PRs. They cannot be required checks as they
stand: a required check that never reports blocks the PR.

## The hooks

```sh
python3 tools/install_hooks.py      # once per clone
```

It sets `core.hooksPath`, which every worktree of the clone shares. Each worktree runs the hooks of its own checkout; one
on a branch without `.githooks/` runs none.

- **pre-commit** (`tools/pre_commit.py`, whose docstring says what is chosen): nothing for docs only; otherwise ruff and
  the tests related to what is staged, and for `web/`, Biome, the type check and `vitest related`. On a shared host set
  `PRE_COMMIT_RUNNER` to the job queue's prefix. Where Node must not run, `JOURNAL_SKIP_WEB_CHECKS=1` skips the web
  checks and says so. The checks read the working tree, not the index. "Related" is a guess from imports: a change can
  break a test that never names its module, and CI's full suite is what catches that.
- **pre-push**: `tools/check_private.py` and the privacy scan over the commits being pushed.

`git commit --no-verify` and `git push --no-verify` skip them. CI is the backstop.

## The lint baselines

Both linters came to a codebase that had findings (2026-11-29: 215 from ruff; 185 errors and warnings from Biome). Each
old (file, rule) pair is exempted in the config, so no source file was edited and every rule stays on everywhere else.
The gap: **a new finding of the same rule in a listed file passes.** Shrink the lists by fixing a file and deleting its
lines; never add one to get a new finding through. Biome's info-level findings print and do not fail.

There is no Python type checker, and neither side has a formatter check.

Both tools run at a pinned version without being project dependencies (`uvx ruff@…`, `npx @biomejs/biome@…`), so the
version is pinned but not hash-locked. Biome stays out of `web/package.json` because that file and the lockfile are
inputs of the committed web build's fingerprint (`tests/test_web_build.py`).

## The PR gates

`## Verification` must say what ran and what it showed, or `Not run: <why>`.

`test-integrity` reads the diff of `tests/**/test_*.py` and of `*.test.*` / `*.spec.*` files. It fails on a deleted
test file, an added skip or focus, a removed test or assertion, and a weaker or wider assertion, unless the description
has a line `Test change: <why this is right>`. Over the 49 commits before it was added it flagged 6, each a real
removal or a new skip (a conditional skip for a missing optional dependency counts).

It is line-based and **misses**: an assertion split over lines; `assertTrue(a == b)` standing in for a lost
`assertEqual` on a different subject; a weaker check hidden in a helper; a mock that now returns what the test wants; a
raised timeout; changes to `tests/helpers.py`, `tests/serve_helpers.py`, fixtures and **`tests/golden/`** (the goldens'
rule, `AGENTS.md` *Contracts*, is still prose and review); and tests moved outside the file patterns.

## Privacy

Two checks, because they know different things.

- `tools/privacy/privacy-scan.mjs` (CI and pre-push) holds no identifier. It flags any home-directory path, machine
  mount, tailnet host name or email address in what each commit of a PR adds, in commit authors and messages, and in the
  PR description; on `main`, the whole tree. It also fails without a `LICENSE`. Names and hostnames come from the
  `PRIVACY_PATTERNS` Actions secret; without it only these shapes are caught. Real public values go in
  `.github/privacy-allow.txt`, as narrowly as possible. It misses values in images and binaries, split or encoded
  strings, and history before the PR. The PR's own copy runs with the secret in its environment, so the secret holds
  names, never credentials.
- `tools/check_private.py` (before every push) holds the deployment's own list, outside the repo. It lets exactly one
  line through, the copyright holder in the root `LICENSE`.

Neither can tell a made-up journal entry from a real one. Fixtures stay invented (`AGENTS.md`, *Code is generic*).

## The gates guard against accidents

A PR can edit any of these files. Review, and the ruleset on `main`, are the backstop.
