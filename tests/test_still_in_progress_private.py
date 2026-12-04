"""A request Hermes restates after a compaction is not a new message of his (#113, point 4).

When a compaction runs while a request of his is still unfinished, Hermes re-appends a copy of that request after the
summary, behind a fixed header (``agent/context_compressor.py`` ``_INFLIGHT_TASK_REPLAY_HEADER``, ``[STILL IN
PROGRESS — …``), with the compaction's time and ``display_metadata`` ``compaction_inflight_task_restatement``. The
transcript read it as his words, and the privacy pass answers it as any message of his. So a copy of a message that
was private only for falling inside a bare ``/x`` window, written after that window closed, read as public, and every
reader that takes his words took it: the context pack, the outage catch-up and its letter, the quote verifier, the
conversation writer (into an entry file) and the busy-path sweep (as a prompt's reply).

The transcript now marks such a row (``meta["restated"]``, and ``meta["frame"]``, so the readers that already leave
compaction frames out leave it out too), and the writer and the sweep skip it as they skip a compaction copy. The
original is still its own row, read as before, so nothing of his is lost. The privacy pass is unchanged.
"""
import json
from datetime import timedelta

import test_catchup_letter as letter
import test_recovery as catchup
from helpers import add_prompt
from test_compaction_summary_private import MERGED, SECRET, off_the_record_then_quiet

from journal import context, conversations, privacy, recovery, standing, sweep, validate

# Hermes' header, as upstream writes it (hermes-agent 3385089, 2026-11-30; unchanged since 2026-09-03)
HEADER = ("[STILL IN PROGRESS — this is the active request, restated after the compaction boundary because it was not "
          "finished yet. Continue it; do not start over.]")
FLAG = json.dumps({"compaction_inflight_task_restatement": True})
PRIVATE = f"something private: {SECRET}"  # what ``off_the_record_then_quiet`` stores inside the window (mid 911)


def parts(*texts: str) -> str:
    """Content as Hermes stores a list of parts; the header is a text part of its own, in front (prepend=True)."""
    return "\x00json:" + json.dumps([{"type": "text", "text": t} for t in texts])


# (name, content, Telegram id, display_metadata): the layouts a copy of the private message can take
COPIES = (("standalone, its id", HEADER + "\n" + PRIVATE, "911", FLAG),
          ("standalone, no id", HEADER + "\n" + PRIVATE, None, FLAG),
          ("header only, no flag", HEADER + "\n" + PRIVATE, "911", None),
          ("as parts", parts(HEADER + "\n", PRIVATE), "911", FLAG))


def none_say_it(texts) -> bool:
    return not [t for t in texts if "quartz zebra" in t]


class Story(catchup.Base):
    """A bare /x window five hours before T0 (his private message, her answer), hours of quiet, then Hermes' restated
    copy of the private message at T0 - 2h, her answer to it, and an outage at T0 (his message, a failed turn)."""

    def story(self, content, mid, meta, original=None):
        self.db.sql("delete from messages")
        if original is None:
            off_the_record_then_quiet(self.db, catchup.T0)
        else:
            self.db.add(original, catchup.T0 - timedelta(hours=5) + timedelta(minutes=1), mid=mid or "911")
            self.db.add("I hear you.", catchup.T0 - timedelta(hours=5) + timedelta(minutes=2), role="assistant")
        at = catchup.T0 - timedelta(hours=2)
        self.db.add(content, at, mid=mid, meta=meta)
        self.db.add("ok, working on it", at + timedelta(seconds=30), role="assistant")
        self.db.add("rough day, can't sleep", catchup.T0, mid="2")
        self.failed(catchup.T0 + timedelta(seconds=30))
        return catchup.T0 + timedelta(hours=1)

    def read_rows(self):
        return list(self.cfg.transcript().rows())

    def copy_row(self):
        return next(r for r in self.read_rows() if r.stored.lstrip().startswith("[STILL IN PROGRESS"))


class TranscriptTest(Story):
    """The transcript marks the copy once, for every reader; its kind (and so the privacy pass) is as before."""

    def test_every_layout_is_marked(self):
        for name, content, mid, meta in COPIES:
            with self.subTest(layout=name):
                self.story(content, mid, meta)
                row = self.copy_row()
                self.assertEqual(row.kind, "his")
                self.assertTrue(row.meta["restated"])
                self.assertTrue(row.meta["frame"])

    def test_the_flag_alone_marks_it(self):
        self.db.add(PRIVATE, catchup.T0, mid="5", meta=FLAG)
        row, = self.read_rows()
        self.assertTrue(row.meta["restated"])
        self.assertTrue(row.meta["frame"])

    def test_metadata_it_cannot_read_but_that_names_the_flag_marks_it(self):
        self.db.add(PRIVATE, catchup.T0, mid="5", meta="{compaction_inflight_task_restatement")
        row, = self.read_rows()
        self.assertTrue(row.meta["restated"])

    def test_leading_space_still_marks_it(self):
        self.db.add("\n  " + HEADER + "\n" + PRIVATE, catchup.T0, mid="5")
        row, = self.read_rows()
        self.assertTrue(row.meta["restated"])

    def test_his_own_message_is_not_marked(self):
        """Words of his that mention the header further in are his message, as before."""
        for text in (f"what does this mean? {HEADER}", "still in progress, sorry", "[STILL here] ok"):
            with self.subTest(text=text):
                self.db.sql("delete from messages")
                self.db.add(text, catchup.T0, mid="5", meta=json.dumps({"other": True}))
                row, = self.read_rows()
                self.assertEqual(row.kind, "his")
                self.assertFalse(row.meta.get("restated"))
                self.assertFalse(row.meta.get("frame"))

    def test_a_carrier_holding_the_restatement_was_already_a_frame(self):
        """The merged layout (the request after the summary's end marker, on the carrier) is a compaction frame
        already: #96 keeps it out of every model reader."""
        for role in ("user", "assistant"):
            with self.subTest(role=role):
                self.db.sql("delete from messages")
                self.db.add(MERGED + "\n\n" + HEADER + "\n" + PRIVATE, catchup.T0, role=role)
                row, = self.read_rows()
                self.assertTrue(row.kind == "frame" or row.meta.get("frame"))


class PassTest(Story):
    """Nothing here moves the pass's answer for any row."""

    def pass_answers(self, now):
        pv = privacy.covering(self.cfg, catchup.T0 - timedelta(hours=8), now)
        return {r.text if r.role == "assistant" else r.meta.get("loose"): pv.row(r.id) for r in self.read_rows()}

    def test_the_privacy_pass_answers_the_copy_as_its_original(self):
        """The copy keeps its original's Telegram id: it takes the original's answer, and her reply to it is in a
        private turn (#113 point 8; on #114 both read public). Every other row's answer is as before."""
        now = self.story(*COPIES[0][1:])
        self.assertEqual(self.pass_answers(now), {
            "/x": True, PRIVATE: True, "I hear you.": True,
            HEADER + "\n" + PRIVATE: True, "ok, working on it": True,
            "rough day, can't sleep": False, recovery.agent.FAILED_TURN_NOTICES[0]: False})

    def test_a_copy_tied_to_nothing_is_answered_as_before(self):
        """No Telegram id and no uid: nothing ties the copy to its original, and the pass reads it by its own time."""
        now = self.story(*COPIES[1][1:])
        self.assertEqual(self.pass_answers(now), {
            "/x": True, PRIVATE: True, "I hear you.": True,
            HEADER + "\n" + PRIVATE: False,  # (public to the pass; the readers leave it out)
            "ok, working on it": False, "rough day, can't sleep": False, recovery.agent.FAILED_TURN_NOTICES[0]: False})

    def test_her_reply_to_a_copy_written_mid_turn_stays_private(self):
        """The usual layout: Hermes restates a request whose turn is still running, so her reply after the copy is in
        the turn that took in the private message, and private by that, as before."""
        x = catchup.T0 - timedelta(hours=5)
        self.db.add("/x", x, mid="910")
        self.db.add(PRIVATE, x + timedelta(minutes=1), mid="911")
        self.db.sql("insert into messages (session_id, role, content, timestamp, tool_calls) values "
                    "('tg', 'assistant', 'let me look', ?, '[{\"id\": \"1\"}]')",
                    (x + timedelta(minutes=2)).timestamp())
        at = catchup.T0 - timedelta(hours=2)  # (a long tool run: the window closed meanwhile)
        self.db.add(HEADER + "\n" + PRIVATE, at, mid="911", meta=FLAG)
        self.db.add(f"Done: about {SECRET}", at + timedelta(minutes=1), role="assistant")
        answers = self.pass_answers(catchup.T0)
        self.assertTrue(answers[f"Done: about {SECRET}"])
        self.assertTrue(answers[HEADER + "\n" + PRIVATE])  # (its original's answer: #113 point 8; was public)


class PackTest(Story):
    """The context pack's chat lines (``capture.mode`` everything)."""

    def test_the_copy_is_not_a_chat_line(self):
        for name, content, mid, meta in COPIES:
            with self.subTest(layout=name):
                now = self.story(content, mid, meta)
                lines = [line for _, line in context._his_messages(self.cfg, None, now)]
                self.assertTrue(none_say_it(lines))
                self.assertEqual([line.rsplit(" — ", 1)[1] for line in lines], ["rough day, can't sleep"])


class CatchUpTest(Story):
    """The outage catch-up: the conversation before the outage, and the letter's request."""

    def test_the_copy_is_not_in_the_conversation_before(self):
        for name, content, mid, meta in COPIES:
            with self.subTest(layout=name):
                now = self.story(content, mid, meta)
                found = recovery.scan(self.cfg, None, now)
                self.assertTrue(none_say_it(text for _, _, text in found["before"]))
                # (her reply to a copy tied to its private original is private too: #113 point 8)
                (self.assertNotIn if mid else self.assertIn)("ok, working on it",
                                                             [text for _, _, text in found["before"]])
                self.assertEqual([m["text"] for m in found["his"]], ["rough day, can't sleep"])

    def test_the_request_is_asked_without_it(self):
        self.story(*COPIES[0][1:])
        self.run_at(catchup.T0 + timedelta(hours=1))
        (query, _), = self.asked
        self.assertNotIn("quartz zebra", query)
        self.assertNotIn("STILL IN PROGRESS", query)
        self.assertIn("rough day, can't sleep", query)


class LetterTest(letter.Base):
    """The catch-up letter (entries written in the outage): the chat before it."""

    def test_the_copy_never_reaches_the_letter(self):
        off_the_record_then_quiet(self.db, letter.T0)
        self.db.add("morning!", letter.T0 - timedelta(hours=1), mid="1")
        self.db.add(HEADER + "\n" + PRIVATE, letter.T0 - timedelta(minutes=50), mid="911", meta=FLAG)
        self.db.add("Morning. Sleep well?", letter.T0 - timedelta(minutes=49), role="assistant")
        letter.outage.trip(self.cfg, "exit 1: 503", letter.T0)
        self.entry("morning", letter.T0 + timedelta(hours=1), "slept badly, the sea again", "100", "11")
        letter.outage.answered(self.cfg, letter.BACK)
        self.recover(letter.BACK)
        (query, _), = self.asked
        self.assertNotIn("quartz zebra", query)
        self.assertIn("slept badly, the sea again", query)


class VerifierTest(Story):
    """The quote verifier (``telegram:``) reads his public chat: the copy is not his words there."""

    def test_the_copy_does_not_verify(self):
        for name, content, mid, meta in COPIES:
            with self.subTest(layout=name):
                self.story(content, mid, meta)
                self.assertFalse(standing._his_message(self.copy_row()))
                verify = context.make_verifier(self.cfg)
                self.assertFalse(verify("telegram:x", validate.norm(SECRET)))
                self.assertTrue(verify("telegram:x", validate.norm("rough day, can't sleep")))


def each_layout(cls):
    """One test per layout in ``COPIES`` (``check(i)``): the writer and the sweep keep state between runs."""
    for i, (name, *_rest) in enumerate(COPIES):
        slug = name.split(" (")[0].replace(",", "").replace(" ", "_")
        setattr(cls, f"test_{slug}", lambda self, i=i: self.check(*COPIES[i][1:]))
    return cls


def written(cfg) -> str:
    return "".join(p.read_text() for p in cfg.root.rglob("*.md")) if cfg.root.exists() else ""


@each_layout
class WriterTest(Story):
    """The conversation writer: the copy is never written into an entry."""

    def check(self, content, mid, meta):
        conversations.run(self.cfg, catchup.T0 - timedelta(hours=6), [])  # (the cursor starts here)
        now = self.story(content, mid, meta)
        conversations.run(self.cfg, now, [])
        text = written(self.cfg)
        self.assertTrue(none_say_it([text]))
        self.assertNotIn("STILL IN PROGRESS", text)
        self.assertIn("rough day, can't sleep", text)


@each_layout
class SweepTest(Story):
    """The busy-path sweep: a copy written while a prompt is open is not taken for its reply."""

    def check(self, content, mid, meta):
        off_the_record_then_quiet(self.db, catchup.T0)
        sent = catchup.T0 - timedelta(hours=2, minutes=10)  # (after the window closed)
        add_prompt(self.cfg, kind="evening", local_date="2026-10-15", sent=sent, message_id="100")
        self.db.add(content, catchup.T0 - timedelta(hours=2), mid=mid, meta=meta)
        log = []
        self.assertEqual(sweep.run(self.cfg, catchup.T0 - timedelta(hours=1), log), 0, log)
        self.assertTrue(none_say_it([written(self.cfg)]))


class OriginalStillReadTest(Story):
    """A public request and its restated copy: the original is still read by every reader, once."""

    WORDS = "can you plan the week for me"

    def test_the_original_is_read_once(self):
        now = self.story(HEADER + "\n" + self.WORDS, "911", FLAG, original=self.WORDS)
        lines = [line.rsplit(" — ", 1)[1] for _, line in context._his_messages(self.cfg, None, now)]
        self.assertEqual(lines, [self.WORDS, "rough day, can't sleep"])
        said = [text for _, _, text in recovery.scan(self.cfg, None, now)["before"]]
        self.assertEqual(said.count(self.WORDS), 1)
        self.assertNotIn(HEADER + "\n" + self.WORDS, said)
        self.assertTrue(context.make_verifier(self.cfg)("telegram:x", validate.norm(self.WORDS)))

    def test_the_writer_writes_the_original_once(self):
        conversations.run(self.cfg, catchup.T0 - timedelta(hours=6), [])
        now = self.story(HEADER + "\n" + self.WORDS, "911", FLAG, original=self.WORDS)
        conversations.run(self.cfg, now, [])
        text = written(self.cfg)
        self.assertEqual(text.count(self.WORDS), 1)
        self.assertNotIn("STILL IN PROGRESS", text)
