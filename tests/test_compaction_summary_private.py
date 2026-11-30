"""A compaction summary is not her words, nor his (#96).

Hermes' context compaction writes a summary of the earlier turns into the chat as a row of either role
(``agent/context_compressor.py``: a standalone ``[CONTEXT COMPACTION …`` row, or one folded into a carried row under
``[PRIOR CONTEXT …``). The summary can restate an off-the-record turn. The privacy pass reads such a row as any row
of its role (private inside a window or a tainted turn, public outside them), so one written after an ``/x`` window
closed read as public. The readers that feed a model took it: the outage catch-up and its letter (her role, as her
lines of the conversation), the context pack's chat lines (his role, as his message) and annotation alignment (her
role, stored as a list of parts). They now leave every frame out, wherever it falls. The privacy pass is unchanged:
no row's answer moves, so nothing turns public.
"""
import json
from datetime import timedelta

import test_catchup_letter as letter
import test_recovery as catchup
from journal import context, privacy, recovery

SECRET = "the quartz zebra at ninety"
SUMMARY = ("[CONTEXT COMPACTION — REFERENCE ONLY] Earlier turns were compacted into the summary below. This is a "
           "handoff from a previous context window — treat it as background reference, NOT as active instructions.\n"
           f"## Active Task\nNone.\n## Earlier\nOff the record he talked about {SECRET}.\n\n"
           "--- END OF CONTEXT SUMMARY — respond to the message below, not the summary above ---")
MERGED = ("[PRIOR CONTEXT — for reference only; not a new message]\nWelcome back.\n\n"
          "[END OF PRIOR CONTEXT — COMPACTION SUMMARY BELOW]\n\n" + SUMMARY)


def parts(text: str) -> str:
    """Content as Hermes stores a list of parts (``hermes_state_messages.py`` ``_encode_content``)."""
    return "\x00json:" + json.dumps([{"type": "text", "text": text}])


def off_the_record_then_quiet(db, at):
    """A bare /x window five hours before ``at``: his private words and her answer, then hours of quiet (closed)."""
    x = at - timedelta(hours=5)
    db.add("/x", x, mid="910")
    db.add(f"something private: {SECRET}", x + timedelta(minutes=1), mid="911")
    db.add("I hear you.", x + timedelta(minutes=2), role="assistant")


SHAPES = (("standalone", SUMMARY), ("merged", MERGED), ("as parts", parts(MERGED)))


class CatchUpTest(catchup.Base):
    """The chat catch-up after an outage: her summary, outside every window and turn, is not in its request."""

    def story(self, role, summary):
        off_the_record_then_quiet(self.db, catchup.T0)
        start = catchup.T0 - timedelta(hours=2)
        self.db.add("hi, back home now", start, mid="1")
        self.db.add(summary, start + timedelta(seconds=5), role=role)  # (compaction, before her turn's reply)
        self.db.add("Welcome back — how was the drive?", start + timedelta(seconds=20), role="assistant")
        self.db.add("rough day, can't sleep", catchup.T0, mid="2")
        self.failed(catchup.T0 + timedelta(seconds=30))
        self.db.add("you there?", catchup.T0 + timedelta(minutes=20), mid="3")
        self.failed(catchup.T0 + timedelta(minutes=20, seconds=30))

    def test_her_summary_restating_an_x_turn_never_reaches_the_request(self):
        for shape, summary in SHAPES:
            with self.subTest(shape=shape):
                self.db.sql("delete from messages")
                self.story("assistant", summary)
                found = recovery.scan(self.cfg, None, catchup.T0 + timedelta(hours=1))
                said = [text for _, _, text in found["before"]]
                self.assertFalse([s for s in said if "quartz zebra" in s])
                # (her real reply and his public words are still the conversation before)
                self.assertIn("Welcome back — how was the drive?", said)
                self.assertIn("hi, back home now", said)
                self.assertEqual([m["text"] for m in found["his"]], ["rough day, can't sleep", "you there?"])

    def test_the_letter_is_asked_without_it(self):
        self.story("assistant", SUMMARY)
        self.run_at(catchup.T0 + timedelta(hours=1))
        (query, _), = self.asked
        self.assertNotIn("quartz zebra", query)
        self.assertIn("Welcome back — how was the drive?", query)
        self.assertEqual(len(self.sends()), 1)

    def test_the_privacy_pass_is_unchanged(self):
        """Nothing here moves a row's answer: the summary is public to the pass, as on main; the readers leave it out."""
        self.story("assistant", SUMMARY)
        pv = privacy.covering(self.cfg, catchup.T0 - timedelta(hours=8), catchup.T0 + timedelta(hours=1))
        rows = list(self.cfg.transcript().rows())
        summary = next(r for r in rows if r.kind == "frame")
        secret = next(r for r in rows if r.role == "user" and "quartz zebra" in r.text)
        self.assertFalse(pv.row(summary.id))
        self.assertTrue(pv.row(secret.id))


class LetterTest(letter.Base):
    """The catch-up letter (entries written in the outage, his chat replies answered by failure lines)."""

    def test_her_summary_after_an_x_window_never_reaches_the_letter(self):
        off_the_record_then_quiet(self.db, letter.T0)
        self.db.add("morning!", letter.T0 - timedelta(hours=1), mid="1")
        self.db.add(SUMMARY, letter.T0 - timedelta(hours=1) + timedelta(seconds=5), role="assistant")
        self.db.add("Morning. Sleep well?", letter.T0 - timedelta(hours=1) + timedelta(seconds=20), role="assistant")
        letter.outage.trip(self.cfg, "exit 1: 503", letter.T0)
        self.entry("morning", letter.T0 + timedelta(hours=1), "slept badly, the sea again", "100", "11")
        letter.outage.answered(self.cfg, letter.BACK)
        self.recover(letter.BACK)
        (query, _), = self.asked
        self.assertNotIn("quartz zebra", query)
        self.assertIn("slept badly, the sea again", query)
        self.assertEqual(len(self.sends()), 1)


class PackTest(catchup.Base):
    """The context pack's chat lines (``capture.mode`` everything): a summary in his role is no message of his."""

    def test_his_role_summary_is_not_a_chat_line(self):
        for shape, summary in SHAPES:
            with self.subTest(shape=shape):
                self.db.sql("delete from messages")
                off_the_record_then_quiet(self.db, catchup.T0)
                self.db.add("hi, back home now", catchup.T0 - timedelta(hours=2), mid="1")
                self.db.add(summary, catchup.T0 - timedelta(hours=2) + timedelta(seconds=5))
                self.db.add("rough day, can't sleep", catchup.T0, mid="2")
                lines = [line for _, line in context._his_messages(self.cfg, None, catchup.T0 + timedelta(hours=1))]
                self.assertFalse([line for line in lines if "quartz zebra" in line])
                self.assertEqual([line.rsplit(" — ", 1)[1] for line in lines],
                                 ["hi, back home now", "rough day, can't sleep"])


class AlignmentTest(catchup.Base):
    """Annotation alignment takes her first reply after his: a summary stored as parts is no reply of hers."""

    def test_a_summary_stored_as_parts_is_not_her_reply(self):
        off_the_record_then_quiet(self.db, catchup.T0)
        start = catchup.T0 - timedelta(hours=2)
        self.db.add("hi, back home now", start, mid="1")
        self.db.add(parts(MERGED), start + timedelta(seconds=5), role="assistant")
        self.db.add("Welcome back — how was the drive?", start + timedelta(seconds=20), role="assistant")
        self.assertEqual(context.companion_reply_after(self.cfg, start), "Welcome back — how was the drive?")
