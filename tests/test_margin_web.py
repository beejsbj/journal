"""MARGIN-WEB (issue #31, DECISIONS.md): his reply in a margin note's thread, and a note's state, from the web app.

* A reply is his words: refused whole when it is off the record (``/x``, or a ``/x`` line), holds an engine marker
  line, or a line starting ``## `` (it would end her annotations section, and the margin with it); otherwise appended at
  the end of the note's thread under a ``his:`` key line, and nothing else in the file changes. It reads back as his:
  in the document's thread, in his words (search, quotes, reflections), never in hers.
* Resolve, Dismiss and open again change the note's key line and its title line, and nothing else: never her words,
  never his. A dismissed note's block takes no new note (``margin_notes.KEEPS``).
* The routes answer as API.md says, and write nothing when they refuse.
"""
import json
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from helpers import PERSON, make_cfg
from serve_helpers import ServeCase

from journal import actions, capture, conversations, document, entries, margin, margin_notes

IST = timezone(timedelta(hours=5, minutes=30), "IST")
AT = datetime(2026, 11, 25, 9, 12, tzinfo=IST)
HER = "ZEPHYRHERS"
HIS = "The sea was loud today, louder than I remember it being in years.\n\nThen it went quiet."
PROMPT = {"stem": "2026-11-25-evening", "kind": "evening", "local_date": "2026-11-25"}


def note(body: str, anchor: str, text: str, minutes: int = 2) -> tuple[str, str]:
    """(id, the note as ``margin.render`` writes it), on ``anchor``."""
    at = AT + timedelta(minutes=minutes)
    n = margin.Note(id=margin.new_id(body, at, anchor, text), anchor=anchor, at=at.isoformat(), text=text)
    return n.id, margin.render(n, PERSON.companion, at.strftime("%H:%M"), "09:12")


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = make_cfg(Path(self.tmp.name), PERSON)
        self.path = entries.record_reply(self.cfg.root, PROMPT, HIS, AT, names=PERSON)
        body = self.body()
        self.anchor = "block:" + entries.BLOCK_KEY.search(body).group(1)
        self.first, one = note(body, self.anchor, f"Which part of the quiet stayed? {HER}")
        self.second, two = note(body + one, "entry", "The whole evening leans toward the sea.", minutes=3)
        body = entries.with_annotations(body, "- He comes back to the sea.", PERSON, notes=[one, two])
        self.path.write_text(body, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def body(self) -> str:
        return self.path.read_text(encoding="utf-8")

    def margin(self) -> dict:
        return {n["id"]: n for n in document.margin_of(self.body(), self.path.stem)}

    def reply(self, text: str, note_id: str | None = None, at: datetime | None = None) -> dict:
        return actions.margin_reply(self.cfg, self.path.stem, note_id or self.first, text, via="web",
                                    now=(at or AT + timedelta(minutes=8)).astimezone(timezone.utc))


class ReplyTest(Case):
    def test_a_reply_goes_at_the_end_of_its_thread_as_his_and_nothing_else_moves(self):
        before = self.body()
        done = self.reply("The gull, mostly.")
        after = self.body()
        self.assertRegex(done["key"], r"^his:web-[0-9a-f]{8}$")
        block = f"%% journal {done['key']} %%\n**09:20** — The gull, mostly.\n"
        at = after.index(block)
        # every byte before the reply and after it is as it was: the reply is the only thing added
        self.assertEqual(after[:at].rstrip("\n"), before[:at].rstrip("\n"))
        self.assertEqual(after[at + len(block):].lstrip("\n"), before[at:].lstrip("\n"))
        notes = self.margin()
        self.assertEqual([(b["kind"], b["key"], b["at"], b["text"]) for b in notes[self.first]["thread"]],
                         [("his", done["key"], "09:20", "The gull, mostly.")])
        self.assertEqual(notes[self.second]["thread"], [])       # the next note is untouched, its thread empty
        self.assertIn("The gull, mostly.", entries.his_words(after))   # journal material: search, quotes, packs
        self.assertTrue(document.matches(self.path, "gull, mostly"))
        self.assertNotIn(HER, entries.his_words(after))
        self.assertEqual(margin.notes(after)[0].text, margin.notes(before)[0].text)

    def test_replies_follow_one_another_and_a_hard_break_of_his_is_kept(self):
        self.reply("First, with a hard break  \nand more.")
        second = self.reply("Second.", at=AT + timedelta(minutes=9))
        body = self.body()
        self.assertIn("and more.\n\n%% journal " + second["key"], body)
        self.assertIn("hard break  \nand more.", body)
        self.assertEqual([b["text"] for b in self.margin()[self.first]["thread"]],
                         ["First, with a hard break\nand more.", "Second."])   # (the page trims; the file keeps)

    def test_a_reply_to_the_last_note_and_on_a_later_day(self):
        done = self.reply("Next morning, still.", self.second, at=AT + timedelta(days=1))
        self.assertIn(f"%% journal {done['key']} %%\n**Thu 26 Nov 09:12** — Next morning, still.\n", self.body())
        self.assertEqual([b["at"] for b in self.margin()[self.second]["thread"]], ["Thu 26 Nov 09:12"])
        self.assertTrue(self.body().endswith("Next morning, still.\n"))

    def test_words_that_open_like_markdown_go_under_the_marker(self):
        done = self.reply("- the gull\n- the quiet")
        self.assertIn(f"%% journal {done['key']} %%\n**09:20** —\n\n- the gull\n- the quiet\n", self.body())
        self.assertEqual(self.margin()[self.first]["thread"][0]["text"], "- the gull\n- the quiet")

    def test_the_same_words_twice_in_a_minute_get_two_keys(self):
        a, b = self.reply("Again."), self.reply("Again.")
        self.assertEqual(b["key"], a["key"] + "-2")

    def test_refused_replies_write_nothing(self):
        before = self.body()
        for text, code in (("/x not this", "off-the-record"), ("fine\n/x not this", "off-the-record"),
                           ("a line\n%% journal her:1 %%", "reserved-line"), ("## A heading of mine", "heading-line"),
                           ("first\n## then a heading", "heading-line"), ("   \n", "empty")):
            with self.subTest(text=text), self.assertRaises(actions.Refused) as e:
                self.reply(text)
            self.assertEqual(e.exception.code, code)
        with self.assertRaises(actions.Refused) as e:
            self.reply("To nothing.", "n00000000")
        self.assertEqual(e.exception.code, "no-such-note")
        self.assertEqual(self.body(), before)
        self.reply("### a smaller heading is fine")
        self.assertEqual(self.margin()[self.first]["thread"][0]["text"], "### a smaller heading is fine")

    def test_the_writer_refuses_off_the_record_itself(self):
        """The floor: called without ``actions``, as a forgetful face would."""
        before = self.body()
        for text in ("/x keep this out", "ok\n/x and this"):
            with self.subTest(text=text), self.assertRaises(capture.OffRecord):
                capture.write_margin_reply(self.cfg, self.path, self.first, text, AT)
        for text in ("## heading", "%% journal his:x %%"):
            with self.subTest(text=text), self.assertRaises(margin.Unchanged):
                capture.write_margin_reply(self.cfg, self.path, self.first, text, AT)
        self.assertEqual(self.body(), before)

    def test_a_reply_that_would_not_read_back_as_his_words_is_refused(self):
        """``with_reply``'s read-back: the block it is given must read back as a reply of his in exactly these words."""
        before = self.body()
        local = AT + timedelta(minutes=8)
        key = margin.reply_key(before, self.first, local, "The gull.")
        for block, text in ((margin.reply_block(key, local, "The gull.", "2026-11-25"), "The quiet."),
                            (margin.reply_block(key, local, "![[voice.m4a]]", "2026-11-25"), "![[voice.m4a]]")):
            with self.subTest(text=text), self.assertRaises(margin.Unchanged) as e:
                margin.with_reply(before, self.first, block, text)
            self.assertEqual(e.exception.code, "ambiguous-text")
        with self.assertRaises(actions.Refused) as e:
            self.reply("![[voice.m4a]]")
        self.assertEqual(e.exception.code, "ambiguous-text")
        self.assertEqual(self.body(), before)

    def test_a_retried_draft_is_saved_once(self):
        def send(text, client_id, note_id=None):
            return actions.margin_reply(self.cfg, self.path.stem, note_id or self.first, text, via="web",
                                        now=(AT + timedelta(minutes=8)).astimezone(timezone.utc), client_id=client_id)
        import hashlib
        a = send("The gull, mostly.", "draft-1")
        self.assertEqual(a["key"], "his:web-" + hashlib.sha256(b"draft-1").hexdigest()[:8])
        self.assertNotIn("duplicate", a)
        once = self.body()
        again = send("The gull, mostly.", "draft-1")
        self.assertEqual((again["key"], again.get("duplicate")), (a["key"], True))
        self.assertEqual(self.body(), once)                      # nothing written the second time
        b = send("The gull, mostly.", "draft-2")                 # another draft, the same words: a reply of its own
        self.assertNotEqual(b["key"], a["key"])
        self.assertEqual([x["text"] for x in self.margin()[self.first]["thread"]], ["The gull, mostly."] * 2)
        # the same draft changed after a send that saved: a new reply, never dropped; and its retry is one
        c = send("The gull, and the quiet.", "draft-1")
        self.assertEqual(c["key"], a["key"] + "-2")
        self.assertEqual(send("The gull, and the quiet.", "draft-1")["key"], c["key"])
        # the same draft id on another note is no duplicate there
        d = send("The gull, mostly.", "draft-1", self.second)
        self.assertNotIn("duplicate", d)
        self.assertEqual(len(self.margin()[self.first]["thread"]), 3)
        self.assertEqual(len(self.margin()[self.second]["thread"]), 1)

    def test_the_block_start_rule_is_the_conversations(self):
        self.assertEqual(margin._BLOCK_START.pattern, conversations._BLOCK_START.pattern)

    def test_his_replies_have_one_writer(self):
        import ast
        from helpers import ROOT
        found = set()
        for path in sorted((ROOT / "src" / "journal").rglob("*.py")):
            for fn in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for node in ast.walk(fn):
                        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "with_reply":
                            found.add(f"{path.relative_to(ROOT / 'src' / 'journal')}:{fn.name}")
        self.assertEqual(found, {"capture.py:write_margin_reply"})


class StateTest(Case):
    def state(self, state: str, was: str | None = None, note_id: str | None = None) -> dict:
        return actions.margin_state(self.cfg, self.path.stem, note_id or self.first, state,
                                    now=(AT + timedelta(minutes=30)).astimezone(timezone.utc), was=was)

    def lines_changed(self, before: str, after: str) -> list[tuple[str, str]]:
        a, b = before.split("\n"), after.split("\n")
        self.assertEqual(len(a), len(b))
        return [(x, y) for x, y in zip(a, b) if x != y]

    def test_resolve_folds_the_note_and_changes_its_two_lines_only(self):
        self.reply_first()
        before = self.body()
        done = self.state("resolved", was="open")
        self.assertEqual((done["state"], done["closed"]), ("resolved", "2026-11-25T09:42:00+05:30"))
        changed = self.lines_changed(before, self.body())
        self.assertEqual(len(changed), 2)
        self.assertRegex(changed[0][1], rf"^%% journal note:{self.first} at:\S+ state:resolved "
                                        rf"closed:2026-11-25T09:42:00\+05:30 on:{self.anchor} %%$")
        self.assertEqual(changed[1], (f"> [!note] {PERSON.companion} · 09:14 · on 09:12",
                                      f"> [!note]- {PERSON.companion} · 09:14 · on 09:12 · resolved"))
        n = self.margin()[self.first]
        self.assertEqual((n["state"], n["text"], [b["text"] for b in n["thread"]]),
                         ("resolved", f"Which part of the quiet stayed? {HER}", ["The gull, mostly."]))

    def reply_first(self):
        self.reply("The gull, mostly.")

    def test_dismiss_then_open_again_is_the_note_as_it_was(self):
        before = self.body()
        self.state("dismissed")
        self.assertIn(f"on 09:12 · dismissed", self.body())
        self.assertNotIn(self.anchor[len("block:"):], margin_notes.eligible(self.body(), self.path.stem))
        self.state("open", was="dismissed")
        self.assertEqual(self.body(), before)

    def test_a_resolved_note_leaves_its_block_open_to_a_new_one(self):
        self.state("resolved")
        self.assertIn(self.anchor[len("block:"):], margin_notes.eligible(self.body(), self.path.stem))

    def test_a_dismissed_notes_block_gets_no_new_note_from_the_notes_pass(self):
        """The real path: Dismiss from a face, then the annotation step's writer proposing a note on that block."""
        block = self.anchor[len("block:"):]
        proposal = [(block, "The sea again: what did the quiet after it sound like?")]
        self.state("dismissed", was="open")
        with_her = entries.annotations(self.body())
        got = margin_notes.write(self.cfg, self.path, with_her, proposal, AT + timedelta(hours=2))
        self.assertNotIn("written", got)
        self.assertEqual([(n.id, n.state) for n in margin.notes(self.body())],
                         [(self.first, "dismissed"), (self.second, "open")])
        # (and the same proposal after Open again then Resolve is written: the pass did run)
        self.state("open", was="dismissed")
        self.state("resolved", was="open")
        got = margin_notes.write(self.cfg, self.path, with_her, proposal, AT + timedelta(hours=3))
        self.assertEqual(got["written"], 1)
        self.assertEqual(len(margin.notes(self.body())), 3)

    def test_a_hand_edits_fold_and_title_are_kept(self):
        body = self.body()
        title = f"> [!note] {PERSON.companion} · 09:14 · on 09:12\n"
        self.assertIn(title, body)
        self.path.write_text(body.replace(title, title.replace("[!note] ", "[!note]+ ").replace("\n", " · open\n"), 1),
                             encoding="utf-8")
        before = self.body()
        self.state("resolved")
        self.assertIn(f"> [!note]- {PERSON.companion} · 09:14 · on 09:12 · open · resolved\n", self.body())
        self.state("open")
        self.assertIn(f"> [!note] {PERSON.companion} · 09:14 · on 09:12 · open\n", self.body())
        self.path.write_text(before, encoding="utf-8")
        self.assertEqual(margin.with_state(before, self.first, "open", None), before)

    def test_a_state_already_had_writes_nothing_and_drift_is_refused(self):
        before, mtime = self.body(), self.path.stat().st_mtime_ns
        self.assertEqual(self.state("open")["state"], "open")
        self.assertEqual((self.body(), self.path.stat().st_mtime_ns), (before, mtime))
        self.state("resolved")
        with self.assertRaises(actions.Refused) as e:
            self.state("dismissed", was="open")
        self.assertEqual(e.exception.code, "changed")
        for bad, code in (("deleted", "bad-state"),):
            with self.assertRaises(actions.Refused) as e:
                self.state(bad)
            self.assertEqual(e.exception.code, code)
        with self.assertRaises(actions.Refused) as e:
            self.state("resolved", note_id="n00000000")
        self.assertEqual(e.exception.code, "no-such-note")

    def test_the_other_note_and_the_analysis_stay(self):
        self.state("dismissed", note_id=self.second)
        notes = margin.notes(self.body())
        self.assertEqual([n.state for n in notes], ["open", "dismissed"])
        self.assertEqual(entries.annotations(self.body()), "- He comes back to the sea.")


# ── the routes ────────────────────────────────────────────────────────────────

def add_note(cfg, stem: str = "2026-10-14-evening") -> str:
    """A margin note on the entry as a whole, in the serve fixture's evening entry (its blocks predate keys)."""
    path = cfg.root / f"{stem}.md"
    body = path.read_text(encoding="utf-8")
    at = datetime(2026, 10, 15, 4, 0, tzinfo=IST)
    n = margin.Note(id=margin.new_id(body, at, "entry", "What did the harbour keep?"), anchor="entry",
                    at=at.isoformat(), text="What did the harbour keep?")
    path.write_text(entries.with_annotations(body, entries.annotations(body), cfg.names,
                                             notes=[margin.render(n, cfg.names.companion, "04:00")]), encoding="utf-8")
    return n.id


class RouteTest(ServeCase):
    def setUp(self):
        super().setUp()
        self.note = add_note(self.cfg)
        self.base = f"/api/v1/entries/2026-10-14-evening/notes/{self.note}"
        self.file = self.cfg.root / "2026-10-14-evening.md"

    def send(self, method, path, body):
        code, _h, raw = self.request(method, path, body, headers={"Origin": self.origin})
        return code, json.loads(raw) if raw else None

    def test_a_reply_is_written_and_the_page_gets_the_note_back(self):
        code, got = self.send("POST", self.base + "/replies", {"text": "The boats, I think."})
        self.assertEqual(code, 201, got)
        self.assertEqual([(b["kind"], b["text"]) for b in got["note"]["thread"]], [("his", "The boats, I think.")])
        doc = self.get_json("/api/v1/entries/2026-10-14-evening")
        self.assertEqual(doc["analysis"]["margin"][0]["thread"][0]["key"], got["key"])
        self.assertEqual(doc["mtime"], got["mtime"])
        hits = self.get_json("/api/v1/entries?q=boats%2C%20I%20think")["items"]
        self.assertEqual([e["stem"] for e in hits], ["2026-10-14-evening"])

    def test_a_reply_that_is_only_an_audio_embed_is_refused_as_ambiguous(self):
        before = self.file.read_bytes()
        code, got = self.send("POST", self.base + "/replies", {"text": "![[voice.m4a]]"})
        self.assertEqual((code, got["error"]), (422, "ambiguous-text"), got)
        self.assertEqual(self.file.read_bytes(), before)

    def test_a_retry_with_the_same_client_id_is_one_reply(self):
        body = {"text": "The boats, I think.", "client_id": "0b7c3f9e-2d1a-4c55-9e1f-6a2b8c4d0e11"}
        code, first = self.send("POST", self.base + "/replies", body)
        self.assertEqual(code, 201, first)
        once = self.file.read_bytes()
        code, again = self.send("POST", self.base + "/replies", body)
        self.assertEqual((code, again["key"], again["duplicate"]), (200, first["key"], True))
        self.assertEqual(len(again["note"]["thread"]), 1)
        self.assertEqual(self.file.read_bytes(), once)
        code, other = self.send("POST", self.base + "/replies", {**body, "client_id": "another-draft"})
        self.assertEqual(code, 201, other)
        self.assertEqual(len(other["note"]["thread"]), 2)
        for bad in ("", "x" * 129, "has space", 7):
            with self.subTest(client_id=bad):
                self.assertEqual(self.send("POST", self.base + "/replies", {**body, "client_id": bad})[0], 400)

    def test_refusals_answer_and_write_nothing(self):
        (self.cfg.root / "2026-10-13-evening.md").write_text("---\nkind: evening\n---\n\n## Sam\n\nmine\n",
                                                            encoding="utf-8")   # his own file, named like an entry
        before = self.file.read_bytes()
        for body, want, slug in (({"text": "/x not this"}, 422, "off-the-record"),
                                 ({"text": "ok\n/x not this"}, 422, "off-the-record"),
                                 ({"text": "## mine"}, 422, "heading-line"),
                                 ({"text": "%% journal his:1 %%"}, 422, "reserved-line"),
                                 ({"text": " "}, 400, "bad-request"), ({}, 400, "bad-request"),
                                 ({"text": "ok", "at": "09:00"}, 400, "bad-request")):
            with self.subTest(body=body):
                code, got = self.send("POST", self.base + "/replies", body)
                self.assertEqual((code, got["error"]), (want, slug), got)
        for path, want in ((f"/api/v1/entries/2026-10-14-evening/notes/n00000000/replies", 404),
                           (f"/api/v1/entries/2026-10-13-evening/notes/{self.note}/replies", 409),
                           (f"/api/v1/entries/2026-10-12-evening/notes/{self.note}/replies", 404)):
            with self.subTest(path=path):
                self.assertEqual(self.send("POST", path, {"text": "ok"})[0], want)
        self.assertEqual(self.file.read_bytes(), before)

    def test_resolve_dismiss_and_open_again(self):
        code, got = self.send("PATCH", self.base, {"state": "dismissed", "was": "open"})
        self.assertEqual(code, 200, got)
        self.assertEqual((got["state"], got["note"]["state"]), ("dismissed", "dismissed"))
        self.assertRegex(got["closed"], r"^2026-10-15T")
        code, got = self.send("PATCH", self.base, {"state": "resolved", "was": "open"})
        self.assertEqual((code, got["error"]), (409, "changed"))
        self.assertEqual(self.send("PATCH", self.base, {"state": "open", "was": "dismissed"})[1]["note"]["closed"], None)
        for body, want in (({"state": "gone"}, 400), ({}, 400), ({"state": "open", "text": "x"}, 400)):
            with self.subTest(body=body):
                self.assertEqual(self.send("PATCH", self.base, body)[0], want)
        self.assertEqual(self.send("PATCH", "/api/v1/entries/2026-10-14-evening/notes/n0", {"state": "open"})[0], 404)


if __name__ == "__main__":
    unittest.main()
