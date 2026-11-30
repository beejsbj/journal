"""The git hooks (docs/CHECKS.md): what pre-commit runs for a set of staged files, and when the installer acts."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import ROOT

sys.path.insert(0, str(ROOT / "tools"))
import check_private  # noqa: E402
import install_hooks  # noqa: E402
import pre_commit  # noqa: E402


def names(staged, env=None):
    return [name for name, _, _ in pre_commit.plan(staged, ROOT, env or {})]


class PlanTest(unittest.TestCase):
    def test_docs_only_runs_only_the_tests_that_read_docs(self):
        for staged in (["README.md"], ["docs/DECISIONS.md", "design/DESIGN.md", "LICENSE"], ["web/README.md"],
                       [".github/pull_request_template.md"]):
            ((name, _, command),) = pre_commit.plan(staged, ROOT, {})
            self.assertEqual((name, command[command.index("-q") + 1:]), ("doc tests", list(pre_commit.DOC_GUARDS)), staged)
        for pinned in pre_commit.DOC_PINNED:
            ((_, _, command),) = pre_commit.plan([pinned], ROOT, {})
            self.assertEqual(command[-1], pre_commit.DOC_PINNED_TEST, pinned)
        self.assertEqual(pre_commit.plan([], ROOT, {}), [])

    def test_markdown_the_engine_ships_is_not_docs(self):
        for path in ("src/journal/library/practices/morning.md", "src/journal/skills/journal-system/SKILL.md",
                     "tests/golden/morning.entry.md"):
            self.assertFalse(pre_commit.is_docs(path), path)

    def test_python_runs_ruff_and_the_tests_that_import_the_module_plus_the_guards(self):
        self.assertEqual(names(["src/journal/slots.py"]), ["ruff", "tests"])
        tests = pre_commit.related_tests(["src/journal/slots.py"], ROOT)
        self.assertIn("tests/test_open_slots.py", tests)
        for guard in pre_commit.GUARDS:
            self.assertIn(guard, tests)

    def test_a_staged_test_runs_itself(self):
        self.assertIn("tests/test_hooks.py", pre_commit.related_tests(["tests/test_hooks.py"], ROOT))

    def test_the_whole_suite_runs_when_nothing_maps(self):
        for staged in (["tests/helpers.py"], ["tests/golden/morning.entry.md"], ["plugin.yaml"],
                       ["src/journal/library/practices/morning.md"], ["src/journal/no_such_module_anywhere.py"],
                       ["tests/test_hooks.py", "tests/serve_helpers.py"]):
            self.assertIsNone(pre_commit.related_tests(staged, ROOT), staged)

    def test_the_builtins_check_follows_the_library(self):
        self.assertIn("built-ins", names(["src/journal/library/practices/morning.md"]))
        self.assertNotIn("built-ins", names(["src/journal/slots.py"]))

    def test_imports_are_found_in_each_form(self):
        for text in ("from journal import config, slots\n", "from journal import (config,\n    slots)\n",
                     "import journal.slots\n", "mock.patch('journal.slots.resolve')\n", "from journal.slots import resolve\n"):
            self.assertTrue(pre_commit._imports(text, "journal.slots"), text)
        self.assertFalse(pre_commit._imports("from journal import config\nslots = 3\n", "journal.slots"))

    def test_check_plumbing_runs_the_hook_and_guard_tests_not_the_suite(self):
        staged = [".github/workflows/test.yml", "ruff.toml", "tools/pr-gates/lib.mjs"]
        self.assertEqual(pre_commit.related_tests(staged, ROOT), sorted([pre_commit.HOOK_TESTS, *pre_commit.GUARDS]))
        self.assertEqual(names(staged), ["gate scripts", "ruff", "tests"])

    def test_a_tool_runs_the_tests_that_import_it(self):
        self.assertIn(pre_commit.HOOK_TESTS, pre_commit.related_tests(["tools/pre_commit.py"], ROOT))

    def test_biome_runs_at_the_version_ci_uses(self):
        workflow = (ROOT / ".github" / "workflows" / "test.yml").read_text(encoding="utf-8")
        self.assertIn(f"npx --yes @biomejs/biome@{pre_commit.biome_version(ROOT)} lint --error-on-warnings .", workflow)

    def test_web_runs_its_own_checks_and_no_python(self):
        self.assertEqual(names(["web/src/format.ts"]), ["web lint", "web types", "web tests"])
        self.assertEqual(names(["web/src/tokens.css"]), ["web lint", "web types"])

    def test_the_web_skip_is_explicit(self):
        self.assertEqual(names(["web/src/format.ts"], {"JOURNAL_SKIP_WEB_CHECKS": "1"}), [])
        self.assertEqual(names(["web/src/format.ts"], {"JOURNAL_SKIP_WEB_CHECKS": ""})[0], "web lint")

    def test_the_runner_prefixes_the_test_commands_only(self):
        steps = pre_commit.plan(["src/journal/slots.py", "web/src/format.ts"], ROOT, {"PRE_COMMIT_RUNNER": "queue run --"})
        prefixed = {name for name, _, command in steps if command[:3] == ["queue", "run", "--"]}
        self.assertEqual(prefixed, {"tests", "web tests"})

    def test_ruff_runs_at_the_version_ci_uses(self):
        workflow = (ROOT / ".github" / "workflows" / "test.yml").read_text(encoding="utf-8")
        self.assertIn(f"uvx ruff@{pre_commit.ruff_version(ROOT)} check .", workflow)

    def test_gits_hook_variables_do_not_reach_the_checks(self):
        env = pre_commit.clean_env({"GIT_DIR": ".git", "GIT_INDEX_FILE": "x", "PATH": "/bin"})
        self.assertEqual(env, {"PATH": "/bin"})


class InstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / ".githooks").mkdir()
        self.env = pre_commit.clean_env({})

    def init(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)

    def hooks_path(self):
        done = subprocess.run(["git", "-C", str(self.root), "config", "--local", "--get", "core.hooksPath"],
                              capture_output=True, text=True)
        return done.stdout.strip()

    def test_installs_once(self):
        self.init()
        self.assertEqual(install_hooks.install(self.root, {}), "installed")
        self.assertEqual(self.hooks_path(), ".githooks")
        self.assertEqual(install_hooks.install(self.root, {}), "already installed")

    def test_leaves_ci_and_another_hooks_path_alone(self):
        self.init()
        self.assertEqual(install_hooks.install(self.root, {"CI": "true"}), "skipped: CI")
        self.assertEqual(self.hooks_path(), "")
        subprocess.run(["git", "-C", str(self.root), "config", "core.hooksPath", "elsewhere"], check=True)
        self.assertEqual(install_hooks.install(self.root, {}), "skipped: core.hooksPath is already elsewhere")
        self.assertEqual(self.hooks_path(), "elsewhere")

    def test_the_queue_prefix_comes_from_the_clone_unless_the_run_sets_one(self):
        self.init()
        self.assertEqual(pre_commit.with_runner({}, self.root), {})
        subprocess.run(["git", "-C", str(self.root), "config", "journal.preCommitRunner", "queue run --"], check=True)
        self.assertEqual(pre_commit.with_runner({}, self.root), {"PRE_COMMIT_RUNNER": "queue run --"})
        for own in ("other --", ""):
            self.assertEqual(pre_commit.with_runner({"PRE_COMMIT_RUNNER": own}, self.root), {"PRE_COMMIT_RUNNER": own})

    def test_does_nothing_outside_a_checkout(self):
        self.assertEqual(install_hooks.install(self.root, {}), "skipped: not a git checkout")

    def test_the_tracked_hooks_are_executable(self):
        for hook in ("pre-commit", "pre-push"):
            self.assertTrue((ROOT / ".githooks" / hook).stat().st_mode & 0o111, hook)


class PrePushTest(unittest.TestCase):
    """.githooks/pre-push run as git runs it, in a throwaway repository, with made-up values and no private lists."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "repo"
        for rel in (".githooks/pre-push", "tools/check_private.py", "tools/privacy/privacy-scan.mjs"):
            target = self.repo / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, target)
        (self.repo / "LICENSE").write_text("A licence, long enough to count as one.\n", encoding="utf-8")
        # An empty HOME: no private term list and no private patterns of whoever runs the suite.
        self.env = {"PATH": os.environ["PATH"], "HOME": tmp.name, "CI": "1", "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_AUTHOR_NAME": "A", "GIT_AUTHOR_EMAIL": "a@example.com",
                    "GIT_COMMITTER_NAME": "A", "GIT_COMMITTER_EMAIL": "a@example.com"}
        self.git("init", "-q", ".")
        self.commit("start", {})
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        # A made-up address, in two pieces so the scanners do not flag this file.
        self.address = "zeb.quill" + "@" + "made-up-mail.net"

    def git(self, *args):
        done = subprocess.run(["git", *args], cwd=self.repo, env=self.env, capture_output=True, text=True, check=True)
        return done.stdout.strip()

    def commit(self, message, files):
        for name, text in files.items():
            (self.repo / name).write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)

    def push(self, sha, ref="refs/heads/topic"):
        line = f"{ref} {sha} {ref} {'0' * 40}\n"
        return subprocess.run(["sh", ".githooks/pre-push", "origin", "unused-url"], cwd=self.repo, env=self.env,
                              input=line, capture_output=True, text=True)

    def test_a_clean_commit_goes_and_a_leak_does_not(self):
        self.commit("fine", {"notes.txt": "nothing private\n"})
        done = self.push(self.git("rev-parse", "HEAD"))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.commit("leak", {"notes.txt": f"write to {self.address}\n"})
        self.assertEqual(self.push(self.git("rev-parse", "HEAD")).returncode, 1)

    def test_a_commit_another_remote_has_is_still_scanned(self):
        self.commit("leak", {"notes.txt": f"write to {self.address}\n"})
        self.git("update-ref", "refs/remotes/backup/topic", "HEAD")
        done = self.push(self.git("rev-parse", "HEAD"))
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)

    def merged_main(self, topic_files):
        """A pushed topic branch that then merges a main holding an old, already published address."""
        self.git("switch", "-qc", "topic")
        self.commit("topic work", topic_files)
        pushed = self.git("rev-parse", "HEAD")
        self.git("update-ref", "refs/remotes/origin/topic", pushed)
        self.git("switch", "-q", "--detach", "refs/remotes/origin/main")
        self.commit("published on main", {"published.txt": f"old contact {self.address}\n"})
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("switch", "-q", "topic")
        return pushed

    def push_branch(self, remote_sha):
        line = f"refs/heads/topic {self.git('rev-parse', 'HEAD')} refs/heads/topic {remote_sha}\n"
        return subprocess.run(["sh", ".githooks/pre-push", "origin", "unused-url"], cwd=self.repo, env=self.env,
                              input=line, capture_output=True, text=True)

    def test_merging_main_does_not_rescan_what_main_already_published(self):
        pushed = self.merged_main({"mine.txt": "nothing private\n"})
        self.git("merge", "-q", "--no-edit", "refs/remotes/origin/main")
        done = self.push_branch(pushed)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_a_leak_typed_into_a_merge_resolution_is_caught(self):
        pushed = self.merged_main({"published.txt": "my side\n"})
        subprocess.run(["git", "merge", "-q", "refs/remotes/origin/main"], cwd=self.repo, env=self.env,
                       capture_output=True)   # conflicts
        other = "ana.quill" + "@" + "made-up-mail.net"
        (self.repo / "published.txt").write_text(f"resolved: write to {other}\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "--no-edit")
        done = self.push_branch(pushed)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)

    def test_a_private_name_on_a_file_added_in_a_merge_is_caught(self):
        pushed = self.merged_main({"mine.txt": "nothing private\n"})
        self.git("merge", "-q", "--no-commit", "--no-ff", "refs/remotes/origin/main")
        (self.repo / f"{self.address}.txt").write_text("nothing private\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "--no-edit")
        done = self.push_branch(pushed)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)

    def test_a_leak_removed_again_before_the_push_is_still_caught(self):
        self.commit("leak", {"notes.txt": f"write to {self.address}\n"})
        self.commit("tidy", {"notes.txt": "gone\n"})
        self.assertEqual(self.push(self.git("rev-parse", "HEAD")).returncode, 1)

    def test_a_branch_that_is_not_checked_out_is_scanned_by_its_own_commits(self):
        self.git("switch", "-qc", "other")
        self.commit("leak", {"notes.txt": f"write to {self.address}\n"})
        leaked = self.git("rev-parse", "HEAD")
        self.git("switch", "-q", "--detach", "refs/remotes/origin/main")
        done = self.push(leaked, "refs/heads/other")
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("notes.txt", done.stdout)   # found in the file's added line, not only elsewhere

    def test_without_node_the_private_terms_are_still_checked_and_the_push_fails(self):
        bin_dir = self.repo.parent / "bin"
        bin_dir.mkdir()
        for tool in ("sh", "git", "sed", "grep", "cut"):
            (bin_dir / tool).symlink_to(shutil.which(tool))
        (bin_dir / "python3").symlink_to(sys.executable)
        terms = self.repo.parent / "terms.txt"
        terms.write_text("madeupcodeword\n", encoding="utf-8")
        self.env = {**self.env, "PATH": str(bin_dir), "JOURNAL_PRIVATE_TERMS": str(terms)}
        self.commit("a private word", {"notes.txt": "the madeupcodeword\n"})
        done = self.push(self.git("rev-parse", "HEAD"))
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("node is not on PATH", done.stderr)
        self.assertIn("notes.txt:1: [madeupcodeword]", done.stdout)

    def test_an_annotated_tags_message_is_scanned_even_on_a_published_commit(self):
        self.git("tag", "-a", "v0", "-m", f"cut by {self.address}")
        done = self.push(self.git("rev-parse", "v0"), "refs/tags/v0")
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)


class PublishedLineTest(unittest.TestCase):
    """The private-term check lets one line through: the licence's copyright holder, in the root LICENSE only."""

    def test_only_that_line_in_that_file_in_the_tree_and_in_commits(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root, ((_, line),) = Path(tmp.name), check_private.PUBLISHED
        holder = line.split()[-1]
        (root / "LICENSE").write_text(f"{line}\nContact {holder}\n", encoding="utf-8")
        (root / "NOTES").write_text(f"{line}\n", encoding="utf-8")
        env = {**pre_commit.clean_env(dict(os.environ)), "GIT_AUTHOR_NAME": "A", "GIT_AUTHOR_EMAIL": "a@example.com",
               "GIT_COMMITTER_NAME": "A", "GIT_COMMITTER_EMAIL": "a@example.com"}
        for args in (["init", "-q"], ["add", "-A"], ["-c", "commit.gpgsign=false", "commit", "-qm", "one"]):
            subprocess.run(["git", "-C", str(root), *args], check=True, env=env)
        patterns = [re.compile(holder)]
        self.assertEqual([(path, n) for path, n, _, _ in check_private.scan(root, patterns)], [("LICENSE", 2), ("NOTES", 1)])
        found = {(where.partition(":")[2], n) for where, n, _, _ in check_private.scan_commits(root, "HEAD", patterns)}
        self.assertEqual(found, {("LICENSE", 2), ("NOTES", 1)})
        # Another file with the very same content (one blob in git) does not ride on the licence's exemption.
        (root / "COPY").write_bytes((root / "LICENSE").read_bytes())
        for args in (["add", "-A"], ["-c", "commit.gpgsign=false", "commit", "-qm", "two"]):
            subprocess.run(["git", "-C", str(root), *args], check=True, env=env)
        (root / "COPY2").write_text(f"{line}\n", encoding="utf-8")
        (root / "LICENSE").write_text(f"{line}\n", encoding="utf-8")
        for args in (["add", "-A"], ["-c", "commit.gpgsign=false", "commit", "-qm", "three"]):
            subprocess.run(["git", "-C", str(root), *args], check=True, env=env)
        last = check_private.scan_commits(root, "HEAD~1..HEAD", patterns)
        self.assertEqual(len([h for h in last if h[1] == 1]), 1, last)


if __name__ == "__main__":
    unittest.main()
