"""MARGIN-CHAT (issue #31, DECISIONS.md): her margin notes in the chat, and his replies to them back into the note.

* Notes follow the annotation-reply switch (the owner, 2026-11-25): off, nothing is sent and nothing is owed (turned
  on later, no backlog); on, each note goes once, through ``chat.deliver``, as a reply to the chat message that
  carried its block (``captures[].block_key``), after the entry's own annotation reply.
* Held as annotation replies are: the chat's pace, staleness, the catch-up letter after an outage, no chat. Unlike
  them, a note also waits while a bare ``/x`` window is open, or the privacy pass cannot say.
* His reply to a note's message goes into that note's thread as his words, once (the hook and the sweep, keyed by
  the chat message id), never also into an entry as a prompt's answer; a ``/x`` reply is never written; her answer to
  it goes into the thread too.
"""
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from helpers import CHAT, add_prompt, make_cfg
from test_sweep import FakeSessions

from journal import (agent, capture, conversations, document, entries, inbound, ledger, margin, outage, privacy,
                     recovery, sweep, telegram, tick)
from journal.chat import notes as chat_notes

LONG = [
    "I walked to the harbour before work and the boats were still tied up in the fog.",
    "My sister called about the house again and I said I would think about it this week.",
]
DRAFT = "- He walked to the harbour; the fog stayed with him."
QUESTION = "What would thinking about the house actually look like?"
PID = "2026-10-14-morning"


class FakeBot:
    """The Bot API at the HTTP boundary: records every call, answers with a new message id."""

    def __init__(self):
        self.calls = []
        self.next_id = 900

    def __call__(self, cfg, method, payload):
        self.calls.append((method, payload))
        self.next_id += 1
        return {"message_id": self.next_id}

    def notes(self):
        return [p for m, p in self.calls if "note on" in p.get("text", "")]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.cfg = make_cfg(t)
        self.cfg.annotate_after_minutes = 0
        self.db = FakeSessions(t / "state.db")
        self.cfg.hermes["state_db"] = str(self.db.path)
        self.sent = datetime(2026, 10, 14, 0, 30, tzinfo=timezone.utc)
        add_prompt(self.cfg, sent=self.sent)
        for i, text in enumerate(LONG):
            self.info = capture.capture(self.cfg, CHAT, "100", text, self.sent + timedelta(minutes=5 + i), "text",
                                        f"42{i}")
        self.path = Path(self.info["path"])
        self.t0 = self.sent + timedelta(hours=1)
        k = entries.BLOCK_KEY.findall(self.path.read_text(encoding="utf-8"))
        self.answer = f"{DRAFT}\nNOTE {k[1]}: {QUESTION}"
        self.bot = FakeBot()
        self.patches = [mock.patch.object(agent, "ask", lambda *a, **kw: self.answer),
                        mock.patch("journal.context.companion_reply_after", lambda *a, **kw: None),
                        mock.patch.object(telegram, "_call", self.bot),
                        mock.patch.object(telegram, "token", lambda cfg: "T")]
        for p in self.patches:
            p.start()
        privacy._CACHE.clear()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def annotate(self, at=None):
        log: list[str] = []
        tick.annotate(self.cfg, at or self.t0, log)
        return log

    def send(self, at=None, reply=True):
        log: list[str] = []
        now = at or self.t0
        privacy._CACHE.clear()
        if reply:
            tick.reply_annotations(self.cfg, now, log)
        chat_notes.send_notes(self.cfg, now, log)
        return log

    def prompt(self):
        return ledger.find(ledger.snapshot(self.cfg.ledger_path), PID)

    def sends(self):
        return ledger.margin_sends(self.prompt())

    def note(self):
        (n,) = margin.notes(self.path.read_text(encoding="utf-8"))
        return n

    def thread(self):
        n = self.note()
        return document.conversation_blocks(n.thread) if n.thread else []


class SwitchTest(Base):
    def test_off_nothing_is_sent_and_nothing_is_owed_also_once_turned_on(self):
        self.cfg.telegram["annotation_replies"] = False
        self.annotate()
        self.assertEqual(self.note().text, QUESTION)       # the note is in the entry (the web app shows it)
        self.assertEqual(self.sends(), {})
        self.send()
        self.assertEqual(self.bot.calls, [])
        self.cfg.telegram["annotation_replies"] = True      # turned on later: no backlog of notes
        self.send(reply=False)
        self.assertEqual(self.bot.notes(), [])

    def test_any_false_switch_owes_nothing_as_annotation_replies_send_nothing(self):
        """The switch is read one way by every reader (``Config.annotation_replies``): null, 0 and "" are off for the
        notes as for the annotation replies, so turning it on later sends no backlog."""
        for value in (None, 0, ""):
            with self.subTest(value=value):
                self.cfg.telegram["annotation_replies"] = value
                self.assertFalse(chat_notes.on(self.cfg))
                rec: dict = {}
                chat_notes.owe(self.cfg, rec, ["n1"], self.t0)
                self.assertEqual(rec, {})
        self.cfg.telegram["annotation_replies"] = None
        self.annotate()
        self.assertEqual(self.note().text, QUESTION)
        self.assertEqual(self.sends(), {})
        self.send()
        self.assertEqual(self.bot.calls, [])                # no annotation reply either
        self.cfg.telegram["annotation_replies"] = True
        self.send(reply=False)
        self.assertEqual(self.bot.notes(), [])

    def test_with_no_chat_nothing_is_owed_or_attempted(self):
        self.cfg.platform = "none"
        self.annotate()
        self.assertEqual(self.note().text, QUESTION)
        self.assertEqual(self.sends(), {})
        self.send()
        self.assertEqual(self.bot.calls, [])

    def test_a_chat_removed_after_a_note_was_owed_skips_it_for_good(self):
        self.annotate()
        self.cfg.platform = "none"
        log = self.send()
        self.assertEqual(self.bot.calls, [])
        (r,) = self.sends().values()
        self.assertEqual(r["skipped"], "no chat")
        self.assertTrue(any("margin note(s) skipped" in line for line in log), log)


class DeliveryTest(Base):
    def test_on_one_send_per_note_as_a_reply_to_its_blocks_message_after_the_annotations(self):
        self.annotate()
        log = self.send()
        methods = [m for m, _ in self.bot.calls]
        self.assertEqual(methods, ["sendMessage", "sendMessage"])
        first, second = (p for _, p in self.bot.calls)
        self.assertIn("notes on your morning entry", first["text"])      # the annotation reply first
        self.assertEqual(second["reply_parameters"]["message_id"], 421)  # the message that carried the block
        self.assertEqual(second["text"], f"<i>🌻 Iris's note on 06:06</i>\n{QUESTION}")
        (nid, r), = self.sends().items()
        self.assertEqual((nid, r["message_id"], r["reply_to"], r["on"]), (self.note().id, "902", "421", "06:06"))
        self.assertTrue(any(f"sent margin note {nid}" in line for line in log), log)
        self.send(self.t0 + timedelta(minutes=5))                       # never again
        self.assertEqual(len(self.bot.notes()), 1)

    def test_it_counts_against_the_chats_pace(self):
        self.annotate()
        self.send()
        self.assertEqual(outage.chat_room(self.cfg, self.t0), 0)  # two a tick: the annotation reply and the note

    def test_a_note_he_closed_on_the_web_is_not_sent(self):
        self.annotate()
        capture.write_margin_state(self.cfg, self.path, self.note().id, "resolved", self.t0)
        self.send()
        self.assertEqual(self.bot.notes(), [])
        (r,) = self.sends().values()
        self.assertEqual(r["skipped"], "closed")

    def test_a_stale_note_is_not_sent(self):
        self.annotate()
        self.send(self.t0 + outage.stale_after(self.cfg) + timedelta(hours=1))
        self.assertEqual(self.bot.notes(), [])
        (r,) = self.sends().values()
        self.assertEqual(r["skipped"], "stale")

    def test_it_waits_while_the_chat_is_off_the_record_or_the_pass_cannot_say(self):
        self.annotate()
        with mock.patch.object(privacy, "view", lambda *a, **kw: privacy.Closed("test")):
            log = self.send()                       # (the annotation reply goes; it does not ask, as before)
        self.assertEqual(self.bot.notes(), [])
        self.assertTrue(any("off the record" in line for line in log), log)
        (r,) = self.sends().values()
        self.assertNotIn("skipped", r)                                  # waiting, not dropped
        self.send()
        self.assertEqual(len(self.bot.notes()), 1)

    def test_it_waits_for_the_catch_up_letter_and_is_skipped_when_the_letter_went(self):
        self.annotate()
        self.send(reply=True)  # (sends both; reset for the outage case below)
        with ledger.locked(self.cfg.ledger_path) as data:
            p = ledger.find(data, PID)
            for r in p["margin_sends"].values():
                for k in ("message_id", "sent_at", "chat_id", "reply_to", "on"):
                    r.pop(k, None)
        self.bot.calls.clear()
        later = self.t0 + timedelta(hours=2)
        with mock.patch.object(recovery, "held", lambda cfg, now: {PID}):
            log = self.send(later, reply=False)
        self.assertEqual(self.bot.notes(), [])
        self.assertTrue(any("wait for the catch-up message" in line for line in log), log)
        with ledger.locked(self.cfg.ledger_path) as data:
            ledger.find(data, PID)["annotation_reply"] = {"skipped": "letter"}
        self.send(later, reply=False)
        self.assertEqual(self.bot.notes(), [])
        (r,) = self.sends().values()
        self.assertEqual(r["skipped"], "letter")


class TargetTest(unittest.TestCase):
    def test_a_block_written_on_a_face_goes_to_the_entrys_first_chat_message(self):
        p = {"id": "p", "captures": [{"platform_message_id": "420", "block_key": "a1"},
                                     {"via": "web", "block_key": "b2"}]}
        data = {"prompts": [p]}
        note = mock.Mock(anchor="block:b2")
        self.assertEqual(chat_notes.target(data, p, note), "420")
        self.assertEqual(chat_notes.target(data, p, mock.Mock(anchor="block:a1")), "420")
        self.assertEqual(chat_notes.target(data, p, mock.Mock(anchor="entry")), "420")
        self.assertEqual(chat_notes.target(data, p, mock.Mock(anchor="his:777")), "777")
        self.assertIsNone(chat_notes.target({"prompts": [{"id": "q"}]}, {"id": "q"}, mock.Mock(anchor="entry")))


class ReplyBase(Base):
    def setUp(self):
        super().setUp()
        self.annotate()
        self.send()
        (self.nid, r), = self.sends().items()
        self.note_mid = r["message_id"]
        self.at = self.t0 + timedelta(minutes=10)

    def hook(self, text, mid="950", **kw):
        kw.setdefault("reply_to", self.note_mid)
        return inbound.receive(self.cfg, inbound.Inbound(text=text, platform="telegram", chat_id=CHAT,
                                                         message_id=mid, at=kw.pop("at", self.at), **kw))

    def his_in_thread(self):
        return [(b["key"], b["text"]) for b in self.thread() if b["kind"] == "his"]

    def answers(self):
        return [c for c in self.prompt().get("captures") or [] if c.get("rule") != "conversation"]


class HookReplyTest(ReplyBase):
    def test_his_reply_lands_in_the_notes_thread_once_and_answers_no_prompt(self):
        before = len(self.answers())
        out = self.hook("Probably a walk past it on Saturday.")
        self.assertEqual(out.action, "rewrite")
        self.assertTrue(out.text.startswith("[Journal reply — saved verbatim"))
        self.assertIn("margin note", out.text.split("]", 1)[0])
        self.assertTrue(out.text.endswith("Probably a walk past it on Saturday."))
        self.assertEqual(self.his_in_thread(), [("his:950", "Probably a walk past it on Saturday.")])
        self.assertEqual(self.sends()[self.nid]["replies"], ["950"])
        self.assertEqual(len(self.answers()), before)                          # no prompt's answer
        self.assertNotIn("walk past it", entries.raw_entry(self.path.read_text(encoding="utf-8")))
        body = self.path.read_text(encoding="utf-8")
        self.hook("Probably a walk past it on Saturday.")                      # delivered twice: once
        self.assertEqual(self.path.read_text(encoding="utf-8"), body)

    def test_an_off_the_record_reply_is_never_written(self):
        body = self.path.read_text(encoding="utf-8")
        out = self.hook("/x not this one")
        self.assertTrue(out.text.startswith("[Off the record"))
        self.assertEqual(self.path.read_text(encoding="utf-8"), body)
        self.assertNotIn("replies", self.sends()[self.nid])
        with self.assertRaises(capture.OffRecord):  # the writer refuses it too, whoever calls it
            capture.write_margin_reply(self.cfg, self.path, self.nid, "/x not this one", self.at, via="chat",
                                       message_id="951", pid=PID)
        self.assertEqual(self.path.read_text(encoding="utf-8"), body)

    def test_a_reply_the_thread_cannot_take_goes_on_to_the_conversation(self):
        body = self.path.read_text(encoding="utf-8")
        self.assertEqual(self.hook("## a heading\nand words"), inbound.PASS)
        self.assertEqual(self.path.read_text(encoding="utf-8"), body)
        self.assertNotIn("replies", self.sends()[self.nid])

    def test_a_reply_to_the_notes_message_matches_no_prompt(self):
        data = ledger.snapshot(self.cfg.ledger_path)
        self.assertEqual(capture.match(data, self.cfg, CHAT, self.note_mid, self.at), (None, ""))


class SweepReplyTest(ReplyBase):
    def quoted(self, text):
        return f'[Replying to: "🌻 Iris\'s note on 06:06\n{QUESTION}"]\n\n{text}'

    def sweep(self, now=None):
        log: list[str] = []
        privacy._CACHE.clear()
        n = sweep.run(self.cfg, now or self.at + timedelta(minutes=5), log)
        return n, log

    def test_the_sweep_puts_a_missed_reply_in_the_thread_once_and_the_hook_after_it_writes_nothing(self):
        self.db.add(self.quoted("A walk past it on Saturday."), self.at, "960")
        n, log = self.sweep()
        self.assertEqual(n, 1, log)
        self.assertTrue(any("(margin-reply)" in line for line in log), log)
        self.assertEqual(self.his_in_thread(), [("his:960", "A walk past it on Saturday.")])
        self.assertEqual(self.sends()[self.nid]["replies"], ["960"])
        (Path(self.tmp.name) / "state" / "sweep.json").unlink()   # even without the watermark: never twice
        self.assertEqual(self.sweep()[0], 0)
        body = self.path.read_text(encoding="utf-8")
        self.hook("A walk past it on Saturday.", mid="960")
        self.assertEqual(self.path.read_text(encoding="utf-8"), body)
        self.assertEqual(len(self.his_in_thread()), 1)

    def test_after_the_hook_the_sweep_writes_nothing(self):
        self.hook("Saturday, on foot.", mid="961")
        body = self.path.read_text(encoding="utf-8")
        self.db.add(self.quoted("Saturday, on foot."), self.at, "961")
        self.assertEqual(self.sweep()[0], 0)
        self.assertEqual(self.path.read_text(encoding="utf-8"), body)

    def test_a_private_reply_is_not_swept(self):
        self.db.add(self.quoted("/x keep this out"), self.at, "962")
        self.sweep()
        self.assertEqual(self.his_in_thread(), [])


    def test_a_reply_to_her_ordinary_message_repeating_the_question_is_not_the_notes(self):
        """She asks the note's question again in an ordinary message, and he replies to that one: the quote holds the
        note's words but is no quote of the note's message, so the reply never goes into its thread."""
        said = f"Good morning. {QUESTION} Take your time with it."
        self.db.add(said, self.at - timedelta(minutes=2), role="assistant")
        self.db.add(f'[Replying to: "{said}"]\n\nA walk past it, maybe.', self.at, "963")
        self.sweep()
        self.assertEqual(self.his_in_thread(), [])
        self.assertNotIn("replies", self.sends()[self.nid])
        data = ledger.snapshot(self.cfg.ledger_path)
        self.assertIsNone(sweep.note_by_quote(self.cfg, data, said, self.at))

    def test_a_passage_also_in_her_reflection_is_the_reflections(self):
        """A passage of the note that her reflection holds too is a reply to the reflection (the conversation
        writer's); a quote opening with the note's head is still the note's."""
        name = "2026-10-14-reflection.md"
        (self.cfg.root / name).write_text(f"---\nkind: reflection\n---\n\n_From [[x]]_\n\nA full day. {QUESTION} It can wait.\n",
                                          encoding="utf-8")
        with ledger.locked(self.cfg.ledger_path) as data:
            data["reflections"] = [{"id": "2026-10-14-reflection", "kind": "reflection", "local_date": "2026-10-14",
                                    "path": str(self.cfg.root / name),
                                    "telegram": {"message_id": "940", "sent_at": (self.at - timedelta(minutes=3))
                                                 .isoformat()}}]
        data = ledger.snapshot(self.cfg.ledger_path)
        self.assertTrue(sweep.quotes_analysis(self.cfg, data, QUESTION, self.at))
        self.db.add(f'[Replying to: "{QUESTION}"]\n\nNot this week.', self.at, "964")
        self.sweep()
        self.assertEqual(self.his_in_thread(), [])
        self.assertNotIn("replies", self.sends()[self.nid])
        self.assertIsNone(sweep.note_by_quote(self.cfg, data, QUESTION, self.at, passage=False))
        headed = f"🌻 Iris's note on 06:06 {QUESTION}"
        self.assertIsNotNone(sweep.note_by_quote(self.cfg, data, headed, self.at, passage=False))

    def test_a_note_sent_in_another_chat_is_not_matched(self):
        data = ledger.snapshot(self.cfg.ledger_path)
        quote = f"🌻 Iris's note on 06:06 {QUESTION}"
        self.assertIsNotNone(sweep.note_by_quote(self.cfg, data, quote, self.at))
        self.cfg.chat_id = "999"
        self.assertIsNone(sweep.note_by_quote(self.cfg, data, quote, self.at))


class RefusedReplyTest(ReplyBase):
    """A reply the note's thread refuses (a ``## `` line) is kept, once, whichever way it comes (the hook passes it
    on, or the sweep finds it) and in either capture mode: under ``arm`` the conversation writer files it in the
    note's entry's conversation; under ``everything`` (the default) it opens a chat note of its own."""
    TEXT = "## Saturday\nI will walk past the harbour gate first."
    WORDS = "walk past the harbour gate"
    quoted, sweep = SweepReplyTest.quoted, SweepReplyTest.sweep

    def run_it(self, mode, hook):
        self.cfg.capture = {"mode": mode}
        conversations.run(self.cfg, self.t0, [])    # the writer's cursor starts here
        if hook:
            self.assertEqual(self.hook(self.TEXT, mid="980"), inbound.PASS)
        self.db.add(self.quoted(self.TEXT), self.at, "980")
        self.sweep()
        self.assertEqual(self.his_in_thread(), [])
        self.assertNotIn("replies", self.sends()[self.nid])
        privacy._CACHE.clear()
        conversations.run(self.cfg, self.at + timedelta(minutes=30), [])
        conversations.run(self.cfg, self.at + timedelta(hours=3), [])
        held = {f.name: f.read_text(encoding="utf-8").count(self.WORDS) for f in self.cfg.root.glob("*.md")}
        self.assertEqual(sum(held.values()), 1, held)
        return next(name for name, n in held.items() if n)

    def test_arm_through_the_hook(self):
        self.assertEqual(self.run_it("arm", hook=True), self.path.name)

    def test_arm_through_the_sweep(self):
        self.assertEqual(self.run_it("arm", hook=False), self.path.name)

    def test_everything_through_the_hook(self):
        self.assertTrue(self.run_it("everything", hook=True).endswith("-j.md"))

    def test_everything_through_the_sweep(self):
        self.assertTrue(self.run_it("everything", hook=False).endswith("-j.md"))


class HerAnswerTest(ReplyBase):
    def test_her_answer_to_his_reply_goes_into_the_notes_thread(self):
        conversations.run(self.cfg, self.t0, [])    # the writer's cursor starts here
        out = self.hook("Saturday morning, before the market.", mid="970")
        self.db.add(f'[Replying to: "x"]\n\n{out.text}', self.at, "970")
        self.db.add("Good. Say what you notice when you stand outside it.", self.at + timedelta(minutes=1),
                    role="assistant")
        privacy._CACHE.clear()
        conversations.run(self.cfg, self.at + timedelta(minutes=30), [])
        body = self.path.read_text(encoding="utf-8")
        kinds = [(b["kind"], b["text"]) for b in self.thread()]
        self.assertEqual(kinds, [("his", "Saturday morning, before the market."),
                                 ("hers", "Good. Say what you notice when you stand outside it.")])
        self.assertNotIn("Say what you notice", entries.conversation(body) or "")
        self.assertEqual(body.count("Saturday morning, before the market."), 1)


if __name__ == "__main__":
    unittest.main()
