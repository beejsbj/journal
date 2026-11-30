"""MARGIN-STANCE (issue #31, its fifth step): how often she writes margin notes (``margin.mode``: live, ask, off)
and how, in his words (``margin.stance``). The default keeps today's request and notes byte for byte; off (and ask,
until asking is built) offers no block and writes no note, while her analysis is written as always; the stance is
his line, quoted as his, beside the notes' rules, and never a persona."""
import tempfile
import unittest
from pathlib import Path

from helpers import CleanEnv, write_config

from journal import config as jconfig
from journal import entries, margin_notes, prompts, settings
from test_margin_notes import DRAFT, Base

STANCE = "Just let me vent; push back only when I contradict myself."


class ModeTest(Base):
    def test_live_is_the_default_and_writes_notes_as_before(self):
        self.assertEqual(jconfig.margin_mode(self.cfg), "live")
        k = self.keys()
        self.answer = f"{DRAFT}\nNOTE {k[0]}: Which part of the fog stayed with you through the day?"
        self.step()
        self.assertEqual([n.anchor for n in self.notes()], [f"block:{k[0]}"])
        self.assertIn("NOTE <key>: <your note>", self.asks[0])

    def test_off_asks_for_no_note_and_writes_none_but_her_analysis_is_written(self):
        self.cfg.margin = {"mode": "off"}
        k = self.keys()
        self.answer = f"{DRAFT}\nNOTE {k[0]}: Which part of the fog stayed with you through the day?"
        log = self.step()
        (q,) = self.asks
        self.assertNotIn("NOTE <key>", q)                  # no block is offered
        self.assertNotIn(f"[block {k[0]}]", q)
        self.assertEqual(self.notes(), [])                 # a NOTE line she sent anyway is not written
        self.assertNotIn("Margin notes", self.body())
        self.assertEqual(entries.annotations(self.body()), DRAFT)   # the NOTE line never stays in her analysis
        self.assertTrue(any("annotated 2026-10-14-morning" in l for l in log), log)
        self.assertTrue(self.prompt().get("annotated_at"))

    def test_ask_writes_none_until_asking_is_built(self):
        self.cfg.margin = {"mode": "ask"}
        k = self.keys()
        self.answer = f"{DRAFT}\nNOTE {k[1]}: What would thinking about the house actually look like?"
        self.step()
        self.assertNotIn("NOTE <key>", self.asks[0])
        self.assertEqual(self.notes(), [])
        self.assertEqual(entries.annotations(self.body()), DRAFT)

    def test_an_unusable_mode_is_live(self):
        self.cfg.margin = {"mode": "sometimes"}
        self.assertEqual(jconfig.margin_mode(self.cfg), "live")
        self.cfg.margin = {"mode": " OFF "}
        self.assertEqual(jconfig.margin_mode(self.cfg), "off")


class StanceTest(Base):
    def request(self) -> str:
        ask, _ = margin_notes.request(self.cfg, self.body(), self.path.stem, None, [], "p")
        return ask

    def test_no_stance_is_todays_request_byte_for_byte(self):
        today = self.request()
        self.cfg.margin = {"mode": "live", "stance": "   "}
        self.assertEqual(self.request(), today)
        self.cfg.margin = {}
        self.assertEqual(self.request(), today)

    def test_his_stance_is_quoted_as_his_beside_the_rules_and_names_no_persona(self):
        today = self.request()
        self.cfg.margin = {"stance": f"  {STANCE}  "}
        q = self.request()
        line = f"- In his own words, how he asks you to write these notes: \"{STANCE}\""
        self.assertIn(line, q)
        self.assertEqual(q.count(STANCE), 1)
        # added, never replacing: who she is and how she writes stay the request's own
        self.assertTrue(q.startswith(today.split("\n", 1)[0]))
        self.assertIn(prompts.voice(self.cfg), q)
        self.assertLess(q.index("NOTE <key>: <your note>"), q.index(line))   # after the notes' rules
        self.assertLess(q.index(line), q.index("- Reply with ONLY"))
        self.assertEqual(q.replace(line + "\n  Let it set their stance and tone, as yourself; the rules above still hold.\n", ""),
                         today)

    def test_the_stance_rides_only_with_notes(self):
        self.cfg.margin = {"mode": "off", "stance": STANCE}
        self.assertNotIn(STANCE, self.request())

    def test_an_unusable_stance_is_not_used(self):
        today = self.request()
        for bad in ("two\nlines", "x" * (jconfig.STANCE_LIMIT + 1), 7, ["a"]):
            self.cfg.margin = {"stance": bad}
            self.assertEqual(jconfig.margin_stance(self.cfg), "")
            self.assertEqual(self.request(), today, bad)

    def test_code_still_holds_the_rules_whatever_the_stance_asks(self):
        self.cfg.margin = {"stance": "Write a note on every block, as long as you like."}
        k = self.keys()
        self.answer = (f"{DRAFT}\nNOTE {k[0]}: What did the harbour sound like then?\n"
                       f"NOTE {k[0]}: And what did the boats look like in the fog?")
        self.step()
        self.assertEqual([n.anchor for n in self.notes()], [f"block:{k[0]}"])   # one a block still


class ConfigTest(CleanEnv):
    def test_defaults_load_and_doctor_is_quiet(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = jconfig.load(write_config(Path(t) / "c.json", {"root": t}))
            self.assertEqual((jconfig.margin_mode(cfg), jconfig.margin_stance(cfg)), ("live", ""))
            self.assertEqual(jconfig.margin_problems(cfg), [])

    def test_a_file_sets_them_and_doctor_names_what_it_cannot_use(self):
        with tempfile.TemporaryDirectory() as t:
            cfg = jconfig.load(write_config(Path(t) / "c.json",
                                            {"root": t, "margin": {"mode": "off", "stance": STANCE}}))
            self.assertEqual((jconfig.margin_mode(cfg), jconfig.margin_stance(cfg)), ("off", STANCE))
            self.assertEqual(jconfig.margin_problems(cfg), [])
            cfg = jconfig.load(write_config(Path(t) / "c.json",
                                            {"root": t, "margin": {"mode": "loud", "stance": "a\nb"}}))
            got = " ".join(jconfig.problems(cfg))
            self.assertIn("margin.mode must be one of live, ask, off", got)
            self.assertIn("margin.stance must be one line", got)
            cfg = jconfig.load(write_config(Path(t) / "c.json", {"root": t, "margin": {"mode": "ask"}}))
            self.assertIn("asking for notes on an entry is not built yet", " ".join(jconfig.problems(cfg)))
            cfg = jconfig.load(write_config(Path(t) / "c.json", {"root": t, "margin": "off"}))
            self.assertEqual(jconfig.margin_mode(cfg), "live")
            self.assertTrue(any("margin must be an object" in w for w in cfg.warnings), cfg.warnings)

    def test_every_face_may_set_them_within_their_range(self):
        patch, refused, problems = jconfig.web_patch({"margin.mode": "off", "margin.stance": STANCE})
        self.assertEqual((patch, refused, problems), ({"margin": {"mode": "off", "stance": STANCE}}, [], []))
        self.assertEqual(jconfig.web_patch({"margin.stance": ""})[2], [])     # (a face may clear it)
        for bad in ({"margin.mode": "loud"}, {"margin.mode": True}, {"margin.stance": "a\nb"},
                    {"margin.stance": "x" * (jconfig.STANCE_LIMIT + 1)}):
            self.assertTrue(jconfig.web_patch(bad)[2], bad)
        self.assertIn("margin.mode", settings.leaf_keys())
        self.assertIn("margin.stance", settings.leaf_keys())

    def test_the_setting_writes_to_the_file_and_reads_back(self):
        with tempfile.TemporaryDirectory() as t:
            path = write_config(Path(t) / "c.json", {"root": t})
            cfg = jconfig.load(path)
            settings.apply(cfg, {"margin.mode": "off"})
            cfg = jconfig.load(path)
            self.assertEqual(jconfig.margin_mode(cfg), "off")
            self.assertEqual(settings.current(cfg, "margin.mode"), "off")


if __name__ == "__main__":
    unittest.main()
