"""``journal config diff --overlay FILE`` (issue #112): where the live config file and a deployment's overlay
disagree, behaviour switches first, secrets never printed, neither file ever written."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import tempfile
from pathlib import Path

from helpers import CleanEnv, write_config

from journal import cli, configdiff


def run_cli(*argv) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = cli.main(list(argv))
        except SystemExit as e:  # argparse
            code = e.code
    return code, out.getvalue(), err.getvalue()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ConfigDiffTest(CleanEnv):
    def setUp(self):
        super().setUp()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.t = Path(self.tmp.name)
        (self.t / "Journal").mkdir()
        self.base = {"root": str(self.t / "Journal"), "state_dir": str(self.t / "state"), "timezone": "UTC"}

    def files(self, live: dict, overlay: dict) -> tuple[Path, Path]:
        live_file = write_config(self.t / "conf" / "live.json", {**self.base, **live})
        overlay_file = write_config(self.t / "private" / "overlay.json", overlay)
        return live_file, overlay_file

    def diff(self, live_file: Path, *argv):
        return run_cli("--config", str(live_file), "config", "diff", *argv)

    def test_a_hand_edited_switch_is_reported_with_both_values_and_neither_file_is_written(self):
        live, overlay = self.files({"telegram": {"annotation_replies": False}},
                                   {**self.base, "telegram": {"annotation_replies": True}})
        before = (digest(live), digest(overlay))
        code, out, err = self.diff(live, "--overlay", str(overlay))
        self.assertEqual((code, err), (1, ""), out)
        self.assertIn("telegram.annotation_replies", out)
        line = next(ln for ln in out.splitlines() if "telegram.annotation_replies" in ln)
        self.assertIn("live: false", line)
        self.assertIn("overlay: true", line)
        self.assertEqual((digest(live), digest(overlay)), before)

    def test_files_that_agree_exit_0(self):
        live, overlay = self.files({"capture": {"mode": "arm"}}, {**self.base, "capture": {"mode": "arm"}})
        code, out, err = self.diff(live, "--overlay", str(overlay))
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("no differences", out)

    def test_a_setting_left_out_of_one_file_compares_as_its_default(self):
        # The live file says the default out loud; the overlay leaves it out: the engine does the same either way.
        live, overlay = self.files({"capture": {"mode": "everything"}}, dict(self.base))
        self.assertEqual(self.diff(live, "--overlay", str(overlay))[0], 0)
        # The overlay sets a switch the live file leaves at its default: a rebuild would change behaviour.
        live, overlay = self.files({}, {**self.base, "margin": {"mode": "off"}})
        code, out, _ = self.diff(live, "--overlay", str(overlay))
        self.assertEqual(code, 1, out)
        line = next(ln for ln in out.splitlines() if "margin.mode" in ln)
        self.assertIn("live: live (default)", line)
        self.assertIn("overlay: off", line)

    def test_a_setting_only_the_live_file_sets_is_listed_apart_and_fails_only_for_a_switch(self):
        # A partial overlay leaves root and the like to what it is merged over: listed, not a difference.
        live, overlay = self.files({"companion": {"name": "B"}}, {"timezone": "UTC"})
        code, out, _ = self.diff(live, "--overlay", str(overlay), "--json")
        self.assertEqual(code, 0, out)
        data = json.loads(out)
        self.assertEqual(data["differences"], [])
        self.assertEqual([r["key"] for r in data["only_in_live"]], ["companion.name", "root", "state_dir"])
        # A switch set by hand in the live file only: a rebuild from the overlay would lose it.
        live, overlay = self.files({"margin": {"mode": "off"}}, {"companion": {"name": "A"}})
        code, out, _ = self.diff(live, "--overlay", str(overlay))
        self.assertEqual(code, 1, out)
        self.assertIn("margin.mode", out)

    def test_behaviour_switches_come_first(self):
        live, overlay = self.files(
            {"companion": {"name": "B"}, "ops": {"repo": "owner/a"}, "channel": {"platform": "none"},
             "capture": {"mode": "arm"}, "telegram": {"annotation_replies": False}, "margin": {"mode": "off"}},
            {**self.base, "companion": {"name": "A"}, "ops": {"repo": "owner/b"}, "channel": {"platform": "telegram"},
             "capture": {"mode": "everything"}, "telegram": {"annotation_replies": True}, "margin": {"mode": "live"}})
        code, out, _ = self.diff(live, "--overlay", str(overlay), "--json")
        self.assertEqual(code, 1, out)
        keys = [row["key"] for row in json.loads(out)["differences"]]
        self.assertEqual(keys[:5], ["telegram.annotation_replies", "channel.platform", "capture.mode", "ops.repo",
                                    "margin.mode"])
        self.assertEqual(keys[5:], ["companion.name"])
        self.assertTrue(all(row["switch"] for row in json.loads(out)["differences"][:5]))

    def test_secret_values_are_never_printed(self):
        live, overlay = self.files(
            {"telegram": {"token_command": ["helper", "live-secret-aaa"], "token_key": "LIVE_KEY_bbb"},
             "serve": {"token": "live-token-ccc"}, "sources": {"x": {"api_key": "live-key-ddd"}}},
            {**self.base, "telegram": {"token_command": ["helper", "overlay-secret-eee"], "token_key": "OVL_KEY_fff"},
             "serve": {"token": "overlay-token-ggg"}, "sources": {"x": {"api_key": "overlay-key-hhh", "password": "p-iii"}}})
        for extra in ((), ("--json",)):
            code, out, err = self.diff(live, "--overlay", str(overlay), *extra)
            self.assertEqual(code, 1, out)
            for key in ("telegram.token_command", "telegram.token_key", "serve.token", "sources.x.api_key",
                        "sources.x.password"):
                self.assertIn(key, out)
            for secret in ("aaa", "bbb", "ccc", "ddd", "eee", "fff", "ggg", "hhh", "iii"):
                self.assertNotIn(secret, out + err)
            self.assertIn("differs", out)

    def test_a_credential_under_an_ordinary_key_is_not_printed(self):
        # review of #116: a secret named by its value, not its key (a bearer header in a command's argv, a URL with a
        # password in it), shows only as differing
        live, overlay = self.files(
            {"ops": {"command": ["notify", "--auth", "Bearer live-bearer-jjj"]},
             "sources": {"x": {"url": "https://user:live-pass-kkk@example.test/feed"}}},
            {**self.base, "ops": {"command": ["notify", "--auth", "Bearer overlay-bearer-lll"]},
             "sources": {"x": {"url": "https://user:overlay-pass-mmm@example.test/feed"}}})
        for extra in ((), ("--json",)):
            code, out, err = self.diff(live, "--overlay", str(overlay), *extra)
            self.assertEqual(code, 1, out)
            self.assertIn("ops.command", out)
            for secret in ("jjj", "kkk", "lll", "mmm"):
                self.assertNotIn(secret, out + err)

    def test_header_and_assignment_shaped_credentials_are_hidden_and_plain_strings_print(self):
        hidden = ("X-Api-Key: live-hdr-nnn", "TOKEN=live-env-ooo", "--access-token", "password: live-pw-ppp")
        for value in hidden:
            self.assertTrue(configdiff._holds_secret(value), value)
        for value in ("07:00", "Asia/Kolkata", "owner/repo", "live", "https://example.test/feed", "a plain line"):
            self.assertFalse(configdiff._holds_secret(value), value)

    def test_a_token_count_is_an_ordinary_number(self):
        live, overlay = self.files({"agent": {"max_tokens": 1000}}, {**self.base, "agent": {"max_tokens": 2000}})
        code, out, _ = self.diff(live, "--overlay", str(overlay), "--json")
        (row,) = [r for r in json.loads(out)["differences"] if r["key"] == "agent.max_tokens"]
        self.assertFalse(row["secret"])
        self.assertIn("2000", out)

    def test_a_legacy_schedule_block_is_no_difference(self):
        # migrate-config drops `schedule` from a rebuilt config, so an overlay that still holds one never differs by it
        live, overlay = self.files({}, {**self.base, "schedule": {"morning": {"time": "07:00"}}})
        code, out, _ = self.diff(live, "--overlay", str(overlay), "--json")
        self.assertEqual(code, 0, out)
        self.assertNotIn("schedule", out)

    def test_an_unreadable_overlay_or_no_live_file_is_exit_2(self):
        live, overlay = self.files({}, {})
        self.assertEqual(self.diff(live, "--overlay", str(self.t / "missing.json"))[0], 2)
        overlay.write_text("[1, 2]", encoding="utf-8")
        self.assertEqual(self.diff(live, "--overlay", str(overlay))[0], 2)
        code, _, err = run_cli("config", "diff")   # no --overlay
        self.assertEqual(code, 2, err)

    def test_the_comparison_is_pure_and_takes_nested_groups_and_whole_values(self):
        rows = configdiff.compare({"coordinates": {"lat": 1, "lon": 2}, "sources": {"weather": {"enabled": False}}},
                                  {"coordinates": None, "sources": {"weather": {"enabled": False}}})
        self.assertEqual([r["key"] for r in rows], ["coordinates"])
        self.assertTrue(configdiff.is_secret("serve.token_command"))
        self.assertTrue(configdiff.is_secret("sources.x.API_KEY"))
        self.assertFalse(configdiff.is_secret("telegram.annotation_replies"))
