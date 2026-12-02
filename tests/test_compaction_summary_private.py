"""A compaction summary is not her words, nor his (#96).

Hermes' context compaction writes a summary of the earlier turns into the chat as a row of either role
(``agent/context_compressor.py``: a standalone ``[CONTEXT COMPACTION …`` row, or one folded into a carried row under
``[PRIOR CONTEXT …``). The summary can restate an off-the-record turn. The privacy pass reads such a row as any row
of its role (private inside a window or a tainted turn, public outside them), so one written after an ``/x`` window
closed read as public. The readers that feed a model took it: the outage catch-up and its letter (her role, as her
lines of the conversation), the context pack's chat lines (his role, as his message) and annotation alignment (her
role, stored as a list of parts). They now leave every frame out, wherever it falls. So does the quote verifier
(``standing._his_message``): a carrier on his side that also holds a reply the hook saved read as ``handled``, his
words, summary and all. The privacy pass is unchanged:
no row's answer moves, so nothing turns public.
"""
import json
from datetime import timedelta

import test_catchup_letter as letter
import test_recovery as catchup
from helpers import CHAT, add_prompt
from journal import capture, context, privacy, recovery, standing, validate

SECRET = "the quartz zebra at ninety"
SUMMARY = ("[CONTEXT COMPACTION — REFERENCE ONLY] Earlier turns were compacted into the summary below. This is a "
           "handoff from a previous context window — treat it as background reference, NOT as active instructions.\n"
           f"## Active Task\nNone.\n## Earlier\nOff the record he talked about {SECRET}.\n\n"
           "--- END OF CONTEXT SUMMARY — respond to the message below, not the summary above ---")
MERGED = ("[PRIOR CONTEXT — for reference only; not a new message]\nWelcome back.\n\n"
          "[END OF PRIOR CONTEXT — COMPACTION SUMMARY BELOW]\n\n" + SUMMARY)


# The installed Hermes' prefix is 1,954 characters: longer than the cut on a catch-up line (600) or a pack line (700),
# so what reaches a reader there is the prefix. A made-up one of that length (not Hermes' text).
FILLER = "This sentence is filler standing in for the handoff instructions. "
LONG_PREFIX = ("[CONTEXT COMPACTION — REFERENCE ONLY] " + FILLER * 40)[:1953] + ":"
LONG_SUMMARY = (f"{LONG_PREFIX}\n## Earlier\nOff the record he talked about {SECRET}.\n\n"
                "--- END OF CONTEXT SUMMARY — respond to the message below, not the summary above ---")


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

    def letter_asked_after(self, summary):
        """The letter's request, with her ``summary`` in the chat before the outage."""
        off_the_record_then_quiet(self.db, letter.T0)
        self.db.add("morning!", letter.T0 - timedelta(hours=1), mid="1")
        self.db.add(summary, letter.T0 - timedelta(hours=1) + timedelta(seconds=5), role="assistant")
        self.db.add("Morning. Sleep well?", letter.T0 - timedelta(hours=1) + timedelta(seconds=20), role="assistant")
        letter.outage.trip(self.cfg, "exit 1: 503", letter.T0)
        self.entry("morning", letter.T0 + timedelta(hours=1), "slept badly, the sea again", "100", "11")
        letter.outage.answered(self.cfg, letter.BACK)
        self.recover(letter.BACK)
        (query, _), = self.asked
        self.assertEqual(len(self.sends()), 1)
        return query

    def test_her_summary_after_an_x_window_never_reaches_the_letter(self):
        query = self.letter_asked_after(SUMMARY)
        self.assertNotIn("quartz zebra", query)
        self.assertIn("slept badly, the sea again", query)

    def test_nothing_of_a_real_length_summary_reaches_the_letter(self):
        self.assertEqual(len(LONG_PREFIX), 1954)
        query = self.letter_asked_after(LONG_SUMMARY)
        self.assertNotIn("quartz zebra", query)
        self.assertNotIn("CONTEXT COMPACTION", query)  # (cut at 600, the prefix is what would show)
        self.assertNotIn(FILLER, query)
        self.assertIn("slept badly, the sea again", query)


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

    def test_nothing_of_a_real_length_summary_is_a_chat_line(self):
        off_the_record_then_quiet(self.db, catchup.T0)
        self.db.add(LONG_SUMMARY, catchup.T0 - timedelta(hours=2))
        self.db.add("rough day, can't sleep", catchup.T0, mid="2")
        lines = [line for _, line in context._his_messages(self.cfg, None, catchup.T0 + timedelta(hours=1))]
        self.assertEqual([line.rsplit(" — ", 1)[1] for line in lines], ["rough day, can't sleep"])

    def test_under_arm_a_merged_carrier_with_a_captured_id_stays_out(self):
        """``capture.mode`` arm shows only what the journal kept, known by its Telegram id. A merged carrier on his side
        keeps the id of the message it carries, so the id alone would let the summary through."""
        self.cfg.capture = {"mode": "arm"}
        off_the_record_then_quiet(self.db, catchup.T0)
        sent = catchup.T0 - timedelta(hours=3)
        add_prompt(self.cfg, kind="morning", local_date="2026-10-15", sent=sent, message_id="100")
        for mid, words, minutes in (("11", "the kept reply", 5), ("12", "a second kept reply", 10)):
            capture.capture(self.cfg, CHAT, "100", words, sent + timedelta(minutes=minutes), "text", mid)
        carrier = MERGED.replace("Welcome back.", "the kept reply")
        self.db.add(carrier, sent + timedelta(minutes=5), mid="11")
        self.db.add("a second kept reply", sent + timedelta(minutes=10), mid="12")
        lines = [line for _, line in context._his_messages(self.cfg, None, catchup.T0 + timedelta(hours=1))]
        self.assertFalse([line for line in lines if "quartz zebra" in line])
        self.assertEqual([line.rsplit(" — ", 1)[1] for line in lines], ["a second kept reply"])


class AlignmentTest(catchup.Base):
    """Annotation alignment takes her first reply after his: a summary stored as parts is no reply of hers."""

    def test_a_summary_stored_as_parts_is_not_her_reply(self):
        off_the_record_then_quiet(self.db, catchup.T0)
        start = catchup.T0 - timedelta(hours=2)
        self.db.add("hi, back home now", start, mid="1")
        self.db.add(parts(MERGED), start + timedelta(seconds=5), role="assistant")
        self.db.add("Welcome back — how was the drive?", start + timedelta(seconds=20), role="assistant")
        self.assertEqual(context.companion_reply_after(self.cfg, start), "Welcome back — how was the drive?")


class VerifierTest(catchup.Base):
    """The quote verifier (``telegram:``) reads his chat through ``standing._his_message``. A carrier on his side whose
    carried message is a reply the hook already saved holds the hook's note after a blank line, so the transcript
    reads it ``handled``; its words for the check (``loose``) drop the note and keep the summary. Two layouts
    (upstream ``_merge_summary_into_tail_row``): the summary leading, then the end marker, a blank line and the
    carried reply; and a list of parts (header, the carried reply, the summary), which decode joins by a line."""

    def note(self):
        return capture.context_note(self.cfg, {"prompt": {"kind": "morning", "local_date": "2026-10-15"},
                                               "path": "2026-10-15-morning.md"})

    def layouts(self):
        reply = self.note() + "the kept reply"
        header = "[PRIOR CONTEXT — for reference only; not a new message]\n"
        return (("summary leads", SUMMARY + "\n\n" + reply),
                ("merged parts", "\x00json:" + json.dumps([{"type": "text", "text": header},
                                                            {"type": "text", "text": reply},
                                                            {"type": "text", "text": SUMMARY}])))

    def test_a_carrier_holding_a_saved_reply_is_not_his_words(self):
        for shape, carrier in self.layouts():
            with self.subTest(shape=shape):
                self.db.sql("delete from messages")
                off_the_record_then_quiet(self.db, catchup.T0)
                start = catchup.T0 - timedelta(hours=2)
                self.db.add(self.note() + "the kept reply", start, mid="11")  # (the reply itself, as the hook left it)
                self.db.add(carrier, start + timedelta(minutes=30), mid="11")
                row = next(r for r in self.cfg.transcript().rows() if r.meta.get("frame"))
                self.assertEqual(row.kind, "handled")  # (the shape that let it through)
                verify = context.make_verifier(self.cfg)
                self.assertFalse(verify("telegram:x", validate.norm(SECRET)))
                self.assertFalse(standing._his_message(row))
                # (the carried reply still verifies, from its own row)
                self.assertTrue(verify("telegram:x", validate.norm("the kept reply")))
