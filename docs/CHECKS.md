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

**On a host whose tests go through a job queue, set the queue's prefix before installing**, once per clone:
`git config journal.preCommitRunner "<the queue's command prefix>"`. Every worktree and every process that commits picks
it up; `PRE_COMMIT_RUNNER` overrides it for one run. Without it a commit can run the whole suite outside the queue.

- **pre-commit** (`tools/pre_commit.py`, whose docstring says what is chosen): for docs only, just the tests that read
  docs; otherwise ruff and the tests related to what is staged, and for `web/`, Biome, the type check and
  `vitest related`. Where Node must not run, `JOURNAL_SKIP_WEB_CHECKS=1` skips the web checks and says so. The checks
  read the working tree, not the index. "Related" is a guess from imports: a change can break a test that never names its
  module, and CI's full suite is what catches that. A `web/` change alone runs no Python, so a stale committed build
  (`tests/test_web_build.py`) shows only in CI.
- **pre-push**: `tools/check_private.py` and the privacy scan over each commit new to the remote being pushed to (so
  merging the default branch does not rescan what it already published; of a merge, only what it adds to every parent),
  and an annotated tag's own message and tagger. Pushing to a bare URL has no tracking branches, so it scans all of
  history, old author addresses included. The privacy scan needs Node: without it the term check still runs and the push
  fails.

`git commit --no-verify` and `git push --no-verify` skip them. CI is the backstop.

## The lint baselines

Both linters came to a codebase that had findings (2026-11-29: 220 from ruff; 185 errors and warnings from Biome). Each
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
test file, an added skip or focus, a removed test or assertion, and the loosenings it knows (a weaker matcher or wider
bound or tolerance on the same subject; a truth check (`assertTrue`, `assertFalse`, `assert not x`, `toBeTruthy`,
`toBeFalsy`) becoming a presence check (`assertIsNotNone`, `assertIsNot(x, None)`, `assert x is not None`,
`toBeDefined`, `not.toBeNull`), which every value but a missing one passes; a broader expected error or a lost message
check; a mock assertion that stops checking arguments), unless the description has a line `Test change: <why this is right>`. A Python rename passes only
when the new name keeps every old word and adds no negation, because many names here differ by one word that reverses
them; any other rename needs the line. Over 50 commits of `main` before it was added it flagged 8, each a removed or
reworded test or a new skip (a conditional skip for a missing optional dependency counts).

It is line-based and **misses**: an assertion split over lines; `assertTrue(a == b)` standing in for a lost
`assertEqual` on a different subject; a rename that only adds words but changes the meaning; other ways of switching a
test off (an early `return`, an `if False:` guard, dropping the `unittest.TestCase` base, shrinking the cases a
`subTest` loop runs over, a decorator imported from a helper); a changed expected value (`assertTrue` becoming `assertFalse`
included); a weaker check hidden in a
helper; a mock that now returns what the test wants; a
raised timeout; changes to `tests/helpers.py`, `tests/serve_helpers.py`, fixtures and **`tests/golden/`** (the goldens'
rule, `AGENTS.md` *Contracts*, is still prose and review); and tests moved outside the file patterns.

## Privacy

Two checks, because they know different things.

- `tools/privacy/privacy-scan.mjs` (CI and pre-push) holds no identifier. It flags any home-directory path, machine
  mount, tailnet host name or email address in what each commit of a PR adds, in commit authors and messages, and in the
  PR description; on `main`, the whole tree. It also fails without a `LICENSE`. Names and hostnames come from the
  `PRIVACY_PATTERNS` Actions secret; without it only these shapes are caught. Real public values go in
  `.github/privacy-allow.txt`, as narrowly as possible. Licence texts (`LICENSE`, `NOTICE`, `COPYING`, bare or
  `.md`/`.txt`), `vendor/` and lockfiles are not scanned. It misses values in images and binaries, split or encoded
  strings, and history before the PR. A merge commit is read by its remerge diff (the recorded result against git's own
  re-merge of its parents), so a value typed into a conflict resolution is caught even when a later commit removes it,
  and merging the base rescans none of the base's lines; this needs git 2.36 or later when the range holds a merge, and
  on an older one the diff mode fails (exit 2) rather than skip the merges. An octopus merge (three or more parents),
  which git shows no remerge diff for, fails the scan too. The PR's own
  copy of the scanner runs with the secret in its environment, so the secret holds names, never credentials.
- `tools/check_private.py` (before every push) holds the deployment's own list, outside the repo. It lets exactly one
  line through, the copyright holder in the root `LICENSE`.

Neither can tell a made-up journal entry from a real one. Fixtures stay invented (`AGENTS.md`, *Code is generic*).

## The gates guard against accidents

A PR can edit any of these files. Review, and the ruleset on `main`, are the backstop.
