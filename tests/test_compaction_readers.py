"""What Hermes' context compaction left the engine's chat readers to get wrong (#113, points 1, 2, 3, 5, 6, 7, 8).

Compaction writes a summary into the chat as a row of either role, folds the summary into a carried row (a carrier),
and restates an unfinished request behind ``[STILL IN PROGRESS — …`` (#110 and #114 keep all of these out of every
reader that feeds a model). What was left:

1. The outage catch-up counted a summary of hers (any frame of hers) as her answer, so a compaction in the middle of
   an outage hid the messages it left unanswered.
2. A summary written by an older Hermes (``[CONTEXT SUMMARY]:``) was not read as a frame: hers was her reply, his was
   his message.
3. and 7. An in-place compaction archives the rows it summarises (``active = 0``), and the catch-up reads no archived
   row, so a request of his whose only live row is a carrier, or a restated copy, was lost to it. Upstream, a carrier
   is the carried row's own message with the summary added and a restated copy is a copy of the in-flight message:
   both keep the original's ``message_uid`` (and its Telegram id); a restatement merged onto a carrier is recorded
   in the carrier's ``absorbed_message_uids`` (hermes-agent ``1bd4a9154b``, 2026-12-01: ``agent/context_compressor.py``
   ``_merge_summary_into_tail_row``, ``_reappend_inflight_user_task``; ``session_rules/turns.py``
   ``record_absorbed_message``; the store writes both columns). The catch-up now counts such a row as its original,
   read from the original, once, and only when neither row is off the record.
5. The transcript's ``reply`` flag read the stored content before decoding a list of parts.
6. The conversation writer took a carrier on his side for a new message (a saved reply as ``captured``, any other as a
   platform row): her next reply was filed under the carried message's entry, or dropped.
8. A restated copy of a message private only for falling inside a bare ``/x`` window, written after it closed, read
   as public to the privacy pass, and so did her reply to it when her turn on the original had ended. The copy now
   takes its original's answer when that is private (and her turn after it is tainted, as after any private message
   of his); no other row's answer moves (``PassPinTest``).
"""
import json
from datetime import timedelta
from unittest import mock

import test_conversations as tc
import test_recovery as catchup
from helpers import CHAT, add_prompt
from test_compaction_summary_private import MERGED, SECRET, SUMMARY, off_the_record_then_quiet, parts
from test_hermes_transcript import GOLDEN
from test_still_in_progress_private import FLAG, HEADER

from journal import capture, context, conversations, privacy, recovery, standing, sweep, validate
from journal.hermes import transcript

LEGACY = f"[CONTEXT SUMMARY]: Earlier he talked about {SECRET}."  # Hermes before 2026-03-14 (#1273)
PRIOR = "[PRIOR CONTEXT — for reference only; not a new message]\n"
PRIOR_END = "\n\n[END OF PRIOR CONTEXT — COMPACTION SUMMARY BELOW]\n\n"
WORDS = "can you plan the week with me"


def with_uids(db) -> None:
    """The columns current Hermes stores (``message_uid``; ``absorbed_message_uids``, a JSON list)."""
    db.sql("alter table messages add column message_uid text")
    db.sql("alter table messages add column absorbed_message_uids text")


def last(db, uid=None, absorbed=None, active=1) -> None:
    db.sql("update messages set message_uid = ?, absorbed_message_uids = ?, active = ? "
           "where id = (select max(id) from messages)", uid, json.dumps(absorbed) if absorbed else None, active)


def archive(db) -> None:
    """An in-place compaction: every row so far is archived."""
    db.sql("update messages set active = 0")


# ── 1. a frame of hers is not her answer ─────────────────────────────────────

class HerFrameIsNoAnswerTest(catchup.Base):
    FRAMES = (("standalone", SUMMARY, None), ("merged", MERGED, None), ("as parts", parts(MERGED), None),
              ("legacy prefix", LEGACY, None), ("a typed row", "Model switched.", "status"))

    def story(self, content, display_kind):
        self.db.add("rough day, can't sleep", catchup.T0, mid="2")
        self.db.add(content, catchup.T0 + timedelta(seconds=10), role="assistant", display_kind=display_kind)
        self.failed(catchup.T0 + timedelta(seconds=30))

    def test_a_frame_between_his_message_and_the_failure_hides_nothing(self):
        for name, content, kind in self.FRAMES:
            with self.subTest(frame=name):
                self.db.sql("delete from messages")
                self.story(content, kind)
                found = recovery.scan(self.cfg, None, catchup.T0 + timedelta(hours=1))
                self.assertEqual([m["text"] for m in found["his"]], ["rough day, can't sleep"])
                self.assertTrue(recovery.unanswered(found))

    def test_the_catch_up_is_sent(self):
        self.story(SUMMARY, None)
        self.run_at(catchup.T0 + timedelta(hours=1))
        (query, _), = self.asked
        self.assertIn("rough day, can't sleep", query)
        self.assertNotIn("quartz zebra", query)

    def test_her_real_reply_still_answers(self):
        self.story(SUMMARY, None)
        self.db.add("I'm here — what happened?", catchup.T0 + timedelta(minutes=2), role="assistant")
        found = recovery.scan(self.cfg, None, catchup.T0 + timedelta(hours=1))
        self.assertEqual(found["his"], [])


# ── 3 and 7. a carrier or a restated copy stands for its archived original ───

class StandInTest(catchup.Base):
    """An in-place compaction while his request is unfinished: the original archived, the live row a carrier or a
    restated copy with the original's ``message_uid``, then the turn fails."""

    def setUp(self):
        super().setUp()
        with_uids(self.db)

    def before_compaction(self, words=WORDS, mid="2"):
        self.db.add("hi, back home now", catchup.T0 - timedelta(hours=2), mid="1")
        last(self.db, "u-hi")
        self.db.add("Welcome back — how was the drive?", catchup.T0 - timedelta(hours=2, seconds=-20), role="assistant")
        last(self.db, "u-welcome")
        self.db.add(words, catchup.T0, mid=mid)
        last(self.db, "u-req")

    LIVE = (  # (name, content, Telegram id, display_metadata, uid, absorbed)
        ("carrier, summary leading", SUMMARY + "\n\n" + WORDS, "2", None, "u-req", None),
        ("carrier, prior context", PRIOR + WORDS + PRIOR_END + SUMMARY, "2", None, "u-req", None),
        ("carrier as parts", parts(SUMMARY + "\n\n" + WORDS), "2", None, "u-req", None),
        ("restated copy", HEADER + "\n" + WORDS, "2", FLAG, "u-req", None),
        ("restated as parts", "\x00json:" + json.dumps([{"type": "text", "text": HEADER + "\n"},
                                                        {"type": "text", "text": WORDS}]), "2", FLAG, "u-req", None),
        ("restated onto a carrier", SUMMARY + "\n\n" + HEADER + "\n" + WORDS, None, None, "u-carrier", ["u-req"]),
    )

    def story(self, content, mid, meta, uid, absorbed, *, archived=True):
        self.before_compaction()
        if archived:
            archive(self.db)
        self.db.add(content, catchup.T0 + timedelta(seconds=10), mid=mid, meta=meta)
        last(self.db, uid, absorbed)
        self.failed(catchup.T0 + timedelta(seconds=30))

    def scan(self):
        return recovery.scan(self.cfg, None, catchup.T0 + timedelta(hours=1))

    def test_every_layout_counts_once_as_the_original(self):
        for name, *live in self.LIVE:
            with self.subTest(layout=name):
                self.db.sql("delete from messages")
                self.story(*live)
                found = self.scan()
                self.assertEqual([(m["text"], m["message_id"], m["at"]) for m in found["his"]],
                                 [(WORDS, "2", catchup.T0)])
                self.assertTrue(recovery.unanswered(found))
                self.assertFalse([b for b in found["before"] if "quartz zebra" in b[2] or "STILL" in b[2]])

    def test_the_catch_up_answers_the_request(self):
        self.story(*self.LIVE[3][1:])
        self.run_at(catchup.T0 + timedelta(hours=1))
        (query, _), = self.asked
        self.assertIn(WORDS, query)
        self.assertNotIn("STILL IN PROGRESS", query)
        self.assertEqual(len(self.sends()), 1)

    def test_with_her_summary_too(self):
        """Points 1 and 7 together: her standalone summary, then the restated copy (Hermes' usual layout)."""
        self.before_compaction()
        archive(self.db)
        self.db.add(SUMMARY, catchup.T0 + timedelta(seconds=10), role="assistant")
        self.db.add(HEADER + "\n" + WORDS, catchup.T0 + timedelta(seconds=10), mid="2", meta=FLAG)
        last(self.db, "u-req")
        self.failed(catchup.T0 + timedelta(seconds=30))
        self.assertEqual([m["text"] for m in self.scan()["his"]], [WORDS])

    def test_an_original_still_live_is_read_once(self):
        """A rotation leaves the original live in its session: it is read there, and the copy adds nothing."""
        for name, *live in self.LIVE:
            with self.subTest(layout=name):
                self.db.sql("delete from messages")
                self.story(*live, archived=False)
                self.assertEqual([m["text"] for m in self.scan()["his"]], [WORDS])

    def test_an_answered_request_stays_answered(self):
        self.story(*self.LIVE[3][1:])
        self.db.add("Here's a plan for the week.", catchup.T0 + timedelta(minutes=1), role="assistant")
        self.assertEqual(self.scan()["his"], [])

    def test_linked_by_the_telegram_id_when_there_is_no_uid(self):
        self.before_compaction()
        self.db.sql("update messages set message_uid = null")
        archive(self.db)
        self.db.add(HEADER + "\n" + WORDS, catchup.T0 + timedelta(seconds=10), mid="2", meta=FLAG)
        self.failed(catchup.T0 + timedelta(seconds=30))
        self.assertEqual([m["text"] for m in self.scan()["his"]], [WORDS])

    def test_a_row_tied_to_nothing_read_counts_for_nothing(self):
        """No uid, no Telegram id, or an original older than the scan reads: left out, as before (fails closed)."""
        self.before_compaction()
        self.db.sql("update messages set message_uid = null")
        archive(self.db)
        self.db.add(HEADER + "\n" + WORDS, catchup.T0 + timedelta(seconds=10), meta=FLAG)
        self.failed(catchup.T0 + timedelta(seconds=30))
        self.assertEqual(self.scan()["his"], [])
        self.db.sql("delete from messages")
        self.db.add(HEADER + "\n" + WORDS, catchup.T0 + timedelta(seconds=10), mid="2", meta=FLAG)
        last(self.db, "u-gone")
        self.failed(catchup.T0 + timedelta(seconds=30))
        self.assertEqual(self.scan()["his"], [])

    def test_the_context_before_ends_at_the_earliest_message(self):
        """A message of his read before the frame, but said after the original it stands for: the conversation before
        ends where the original was said, so neither of his messages is also context (review of #118, Sonnet 2)."""
        self.before_compaction()
        archive(self.db)
        self.db.add("also, the boiler again", catchup.T0 + timedelta(seconds=5), mid="3")
        last(self.db, "u-boiler")
        self.db.add(HEADER + "\n" + WORDS, catchup.T0 + timedelta(seconds=10), mid="2", meta=FLAG)
        last(self.db, "u-req")
        self.failed(catchup.T0 + timedelta(seconds=30))
        found = self.scan()
        self.assertEqual([m["text"] for m in found["his"]], ["also, the boiler again", WORDS])
        self.assertEqual(found["before"], [])  # (the exchange before it is archived)

    def test_a_private_original_is_never_a_candidate(self):
        """The original inside a bare /x window: neither it nor the row standing for it reaches the catch-up."""
        for name, content, _mid, meta, uid, absorbed in self.LIVE:
            with self.subTest(layout=name):
                self.db.sql("delete from messages")
                x = catchup.T0 - timedelta(minutes=5)
                self.db.add("/x", x, mid="910")
                self.db.add(WORDS + " " + SECRET, x + timedelta(minutes=1), mid="911")
                last(self.db, "u-req")
                archive(self.db)
                at = catchup.T0 + timedelta(hours=2)  # (the window closed long before the compaction)
                self.db.add(content.replace(WORDS, WORDS + " " + SECRET), at, mid=_mid and "911", meta=meta)
                last(self.db, uid, absorbed)
                self.failed(at + timedelta(seconds=30))
                found = recovery.scan(self.cfg, None, at + timedelta(hours=1))
                self.assertEqual(found["his"], [])
                self.assertFalse([b for b in found["before"] if "quartz zebra" in b[2]])

    def test_a_marked_live_row_is_never_a_candidate(self):
        """The hook marked the live row's Telegram id off the record: the original's words stay out too."""
        self.story(*self.LIVE[3][1:])
        with conversations.locked(self.cfg) as st:
            st.setdefault("off", {})["2"] = catchup.T0.isoformat()
        self.assertEqual(self.scan()["his"], [])


# ── 1, the mirror of 3 and 7: her reply archived by a compaction still answers ─

class ArchivedAnswerTest(catchup.Base):
    """An in-place compaction archives (``active = 0, compacted = 1``) a reply of hers to a message of his that is
    still live (kept in the head, or carried with the same uid), and replaces it with her summary. Then he writes
    again and the turn fails. Her summary is no answer (point 1), so without her archived reply the old message
    read as unanswered beside the new one (review of #118, finding 1). A rewind retires a reply (``compacted = 0``):
    that one answers nothing."""

    OLD, NEW = "hi, back home now", "rough day, can't sleep"
    ARCHIVED = "active = 0, compacted = 1"

    def setUp(self):
        super().setUp()
        with_uids(self.db)
        self.db.sql("alter table messages add column compacted integer default 0")

    def scan(self, now=catchup.T0 + timedelta(hours=1)):
        return recovery.scan(self.cfg, None, now)

    def compact(self):
        self.db.sql(f"update messages set {self.ARCHIVED} where active = 1 and id > 1")

    def story(self, *, head_copied):
        t = catchup.T0 - timedelta(hours=2)
        self.db.add(self.OLD, t, mid="1")
        last(self.db, "u-old")
        self.db.add("Welcome back — how was the drive?", t + timedelta(seconds=20), role="assistant")
        last(self.db, "u-welcome")
        self.db.add("fine, long", t + timedelta(minutes=1), mid="5")
        last(self.db, "u-mid")
        self.db.add("Glad you're in.", t + timedelta(minutes=1, seconds=20), role="assistant")
        last(self.db, "u-mid-reply")
        if head_copied:  # the compaction archived every row and wrote the head again: the same uid, Telegram id, time
            self.db.sql(f"update messages set {self.ARCHIVED}")
            self.db.add(self.OLD, t, mid="1")
            last(self.db, "u-old")
        else:  # the protected head left live (the reviewer's probe)
            self.compact()
        self.db.add(SUMMARY, catchup.T0 - timedelta(minutes=30), role="assistant")
        self.db.add(self.NEW, catchup.T0, mid="9")
        last(self.db, "u-new")
        self.failed(catchup.T0 + timedelta(seconds=30))

    def test_her_archived_reply_answers_his_live_message(self):
        for copied in (False, True):
            with self.subTest(head_copied=copied):
                self.db.sql("delete from messages")
                self.story(head_copied=copied)
                found = self.scan()
                self.assertEqual([m["text"] for m in found["his"]], [self.NEW])
                self.assertTrue(recovery.unanswered(found))
                self.assertEqual([b[2] for b in found["before"]], [self.OLD])

    def test_the_catch_up_answers_only_the_new_message(self):
        self.story(head_copied=True)
        self.run_at(catchup.T0 + timedelta(hours=1))
        (query, _), = self.asked
        self.assertIn(self.NEW, query)
        self.assertNotIn("quartz zebra", query)
        (rec,) = self.recs()
        self.assertEqual([m["message_id"] for m in rec["messages"]], ["9"])

    def test_a_message_after_her_archived_reply_stays_unanswered(self):
        """Her archived reply answers what came before it, never a message of his that came after."""
        t = catchup.T0 - timedelta(hours=2)
        self.db.add(self.OLD, t, mid="1")
        self.db.add("Welcome back — how was the drive?", t + timedelta(seconds=20), role="assistant")
        self.db.sql("update messages set active = 0, compacted = 1")
        self.db.add(self.NEW, catchup.T0, mid="9")
        last(self.db, "u-new")
        self.db.add(SUMMARY, catchup.T0 + timedelta(seconds=5), role="assistant")
        self.failed(catchup.T0 + timedelta(seconds=30))
        self.assertEqual([m["text"] for m in self.scan()["his"]], [self.NEW])

    def test_a_rewound_reply_answers_nothing(self):
        """/retry retires her reply (``active = 0, compacted = 0``) and runs the turn again; it fails."""
        self.db.add(self.NEW, catchup.T0, mid="9")
        last(self.db, "u-new")
        self.db.add("An answer he asked to retry.", catchup.T0 + timedelta(seconds=10), role="assistant")
        last(self.db, "u-retried", active=0)
        self.failed(catchup.T0 + timedelta(seconds=30))
        self.assertEqual([m["text"] for m in self.scan()["his"]], [self.NEW])

    def test_without_the_column_nothing_archived_answers(self):
        """An older store with no ``compacted`` column: an archived reply is not read (it may be a rewind)."""
        self.db.sql("alter table messages drop column compacted")
        self.ARCHIVED = "active = 0"
        self.story(head_copied=False)
        self.assertEqual([m["text"] for m in self.scan()["his"]], [self.OLD, self.NEW])


# ── 2 and 5. the transcript ──────────────────────────────────────────────────

def raw(role, content, rid=1, display_kind=None):
    return {"id": rid, "ts": catchup.T0.timestamp(), "role": role, "content": content, "pmid": None,
            "display_kind": display_kind, "tool_calls": None, "uid": None, "copy": None, "display_metadata": None,
            "active": 1}


class TranscriptTest(catchup.Base):
    def test_a_legacy_summary_of_hers_is_a_frame(self):
        for content in (LEGACY, parts(LEGACY), "  " + LEGACY):
            with self.subTest(content=content[:20]):
                row = transcript.to_row(raw("assistant", content))
                self.assertEqual(row.kind, "frame")
                self.assertFalse(row.meta["reply"])

    def test_a_legacy_summary_of_his_is_a_frame_and_keeps_its_kind(self):
        """Marked a frame, as a restated copy is: the privacy pass reads it as before (a his row), and no reader of
        his words takes it."""
        row = transcript.to_row(raw("user", LEGACY))
        self.assertEqual(row.kind, "his")
        self.assertTrue(row.meta["frame"])

    def test_her_reply_flag_reads_the_decoded_text(self):
        for content in (parts(SUMMARY), parts(MERGED), parts("  " + SUMMARY), parts(catchup.NOTICE)):
            with self.subTest(content=content[:40]):
                self.assertFalse(transcript.to_row(raw("assistant", content)).meta["reply"])
        self.assertTrue(transcript.to_row(raw("assistant", parts("Here's a plan."))).meta["reply"])

    def test_no_frame_of_hers_is_her_reply(self):
        """A typed row (a ``display_kind``) is a frame: never her reply, as alignment already read it (#110)."""
        row = transcript.to_row(raw("assistant", "Model switched.", display_kind="status"))
        self.assertEqual(row.kind, "frame")
        self.assertFalse(row.meta["reply"])

    def test_the_readers_leave_his_legacy_summary_out(self):
        self.db.add(LEGACY, catchup.T0 - timedelta(minutes=5), mid="7")
        self.db.add("rough day, can't sleep", catchup.T0, mid="2")
        self.failed(catchup.T0 + timedelta(seconds=30))
        now = catchup.T0 + timedelta(hours=1)
        lines = [line for _, line in context._his_messages(self.cfg, None, now)]
        self.assertFalse([line for line in lines if "quartz zebra" in line])
        self.assertFalse(context.make_verifier(self.cfg)("telegram:x", validate.norm(SECRET)))
        found = recovery.scan(self.cfg, None, now)
        self.assertEqual([m["text"] for m in found["his"]], ["rough day, can't sleep"])
        row = next(r for r in self.cfg.transcript().rows() if r.stored.startswith("[CONTEXT SUMMARY]"))
        self.assertIsNone(sweep.message(row))
        self.assertFalse(standing._his_message(row))


class LegacyWriterTest(tc.Base):
    def test_his_legacy_summary_is_never_written(self):
        self.his("thinking about the bank call", tc.m(0), "500")
        self.his(LEGACY, tc.m(0.1), "501")
        self.hers("What time is it booked for?", tc.m(1))
        self.tick(tc.m(10))
        body = self.note().read_text()
        self.assertNotIn("quartz zebra", body)
        self.assertNotIn("CONTEXT SUMMARY", body)
        self.assertIn("What time is it booked for?", body)


# ── 6. the writer: a carrier on his side is no new message ──────────────────

class WriterCarrierTest(tc.Base):
    def setUp(self):
        super().setUp()
        add_prompt(self.cfg, kind="evening", local_date="2026-10-15", sent=tc.m(3), message_id="600")
        capture.capture(self.cfg, CHAT, "600", "the day was long", tc.m(5), "text", "531")  # the hook saved it
        self.saved = "[Journal reply — saved …]\n\nthe day was long"
        self.his(self.saved, tc.m(5), "531")
        self.hers("Long how?", tc.m(6))

    def evening(self):
        return (self.cfg.root / "2026-10-15-evening.md").read_text()

    def test_her_reply_after_a_carrier_holding_a_saved_reply_goes_with_his_new_message(self):
        self.his("the boiler is broken again", tc.m(120), "540")  # (a new thread: hours later)
        self.his(SUMMARY + "\n\n" + self.saved, tc.m(120.1), "531")  # (the carried message: his saved reply)
        self.hers("Call a plumber?", tc.m(121))
        self.tick(tc.m(130))
        self.assertNotIn("Call a plumber?", self.evening())
        note = self.note().read_text()
        self.assertIn("the boiler is broken again", note)
        self.assertIn("Call a plumber?", note)
        self.assertNotIn("quartz zebra", note + self.evening())

    def test_prior_context_layout(self):
        self.his("the boiler is broken again", tc.m(120), "540")
        self.his(PRIOR + self.saved + PRIOR_END + SUMMARY, tc.m(120.1), "531")
        self.hers("Call a plumber?", tc.m(121))
        self.tick(tc.m(130))
        self.assertNotIn("Call a plumber?", self.evening())
        self.assertIn("Call a plumber?", self.note().read_text())

    def his_frame_then_her_reply(self, frame):
        """A summary or carrier on his side between his message and her reply is no message of his: her reply to
        his message is written with it."""
        self.his("the boiler is broken again", tc.m(120), "540")
        self.his(frame, tc.m(120.1), "540")
        self.hers("Call a plumber?", tc.m(121))
        self.tick(tc.m(130))
        note = self.note().read_text()
        self.assertEqual(note.count("the boiler is broken again"), 1)
        self.assertIn("Call a plumber?", note)
        self.assertNotIn("quartz zebra", note)

    def test_her_reply_after_his_standalone_summary_is_written(self):
        self.his_frame_then_her_reply(SUMMARY)

    def test_her_reply_after_a_carrier_of_his_message_is_written(self):
        self.his_frame_then_her_reply(SUMMARY + "\n\nthe boiler is broken again")


# ── 8. the privacy pass: a restated copy takes its private original's answer ─

def answers(cfg, rows, link=True):
    """The pass's answer for each row; ``link=False``: with nothing tied to an original (the pass before #113 point 8)."""
    if link:
        v = privacy.compute(cfg, rows, [], [], set())
    else:
        with mock.patch.object(privacy, "_carries_private", lambda *a: False, create=True):
            v = privacy.compute(cfg, rows, [], [], set())
    return {r.id: r.id in v.private for r in rows}


class PassTest(catchup.Base):
    def setUp(self):
        super().setUp()
        with_uids(self.db)

    def rows(self):
        return list(self.cfg.transcript().rows())

    def private_then_copy(self, copy_mid="911", uid="u-911"):
        """A bare /x window: his private message and her answer (her turn ends); hours later Hermes' restated copy
        of it (a failed turn on the original, then a compaction), and her reply to the copy."""
        off_the_record_then_quiet(self.db, catchup.T0)  # /x 910, private 911, "I hear you."
        self.db.sql("update messages set message_uid = 'u-' || platform_message_id where role = 'user'")
        at = catchup.T0 - timedelta(hours=2)
        self.db.add(HEADER + "\nsomething private: " + SECRET, at, mid=copy_mid, meta=FLAG)
        last(self.db, uid)
        self.db.add(f"Done: about {SECRET}", at + timedelta(minutes=1), role="assistant")

    def test_her_reply_to_the_copy_is_private_when_her_turn_on_the_original_had_ended(self):
        self.private_then_copy()
        got = answers(self.cfg, self.rows())
        texts = {r.id: (r.text if r.role == "assistant" else r.stored) for r in self.rows()}
        self.assertEqual({texts[i] for i, p in got.items() if not p}, set())

    def test_a_restatement_merged_onto_a_carrier(self):
        """The merged layout: the carrier records the request's uid in ``absorbed_message_uids``."""
        off_the_record_then_quiet(self.db, catchup.T0)
        self.db.sql("update messages set message_uid = 'u-' || platform_message_id where role = 'user'")
        at = catchup.T0 - timedelta(hours=2)
        self.db.add(SUMMARY + "\n\n" + HEADER + "\nsomething private: " + SECRET, at)
        last(self.db, "u-carrier", ["u-911"])
        self.db.add(f"Done: about {SECRET}", at + timedelta(minutes=1), role="assistant")
        self.assertTrue(all(answers(self.cfg, self.rows()).values()))

    def test_linked_by_the_telegram_id_alone(self):
        self.private_then_copy(uid=None)
        self.db.sql("update messages set message_uid = null")
        self.assertTrue(all(answers(self.cfg, self.rows()).values()))

    def test_a_copy_tied_to_nothing_is_as_before(self):
        self.private_then_copy(copy_mid=None, uid="u-other")
        got = answers(self.cfg, self.rows())
        self.assertEqual(got, answers(self.cfg, self.rows(), link=False))

    def test_the_catch_up_and_the_pack_never_see_her_reply(self):
        self.private_then_copy()
        self.db.add("rough day, can't sleep", catchup.T0, mid="2")
        self.failed(catchup.T0 + timedelta(seconds=30))
        found = recovery.scan(self.cfg, None, catchup.T0 + timedelta(hours=1))
        self.assertFalse([b for b in found["before"] if "quartz zebra" in b[2]])
        self.assertEqual([m["text"] for m in found["his"]], ["rough day, can't sleep"])


class PassPinTest(PassTest):  # (PassTest's cases run here too, with the pin below)
    """With the link and without it (main's pass), the answers differ only for the restated copy and her rows after it
    up to his next message: no other row's answer moves, and none turns public."""

    def assert_only_the_copys_turn_moves(self):
        rows = self.rows()
        before, after = answers(self.cfg, rows, link=False), answers(self.cfg, rows)
        moved = {rid for rid in before if before[rid] != after[rid]}
        self.assertFalse([rid for rid in moved if before[rid] and not after[rid]], "a row turned public")
        allowed, inside = set(), False
        for r in rows:
            if r.role == "user" and (r.meta.get("restated") or r.meta.get("absorbed")):
                inside = True
                allowed.add(r.id)
            elif r.role == "user":
                inside = False
            elif inside:
                allowed.add(r.id)
        self.assertLessEqual(moved, allowed)
        return moved

    def test_the_story_of_point_8(self):
        self.private_then_copy()
        self.db.add("unrelated: the boiler", catchup.T0, mid="3")
        self.db.add("Call a plumber?", catchup.T0 + timedelta(minutes=1), role="assistant")
        moved = self.assert_only_the_copys_turn_moves()
        self.assertEqual(len(moved), 2)  # the copy and her reply to it

    def test_a_public_original(self):
        self.db.add(WORDS, catchup.T0 - timedelta(hours=5), mid="5")
        last(self.db, "u-5")
        self.db.add("Sure.", catchup.T0 - timedelta(hours=5, minutes=-1), role="assistant")
        self.db.add(HEADER + "\n" + WORDS, catchup.T0 - timedelta(hours=2), mid="5", meta=FLAG)
        last(self.db, "u-5")
        self.db.add("Here's the plan.", catchup.T0 - timedelta(hours=2, minutes=-1), role="assistant")
        self.assertEqual(self.assert_only_the_copys_turn_moves(), set())

    def test_a_copy_written_mid_turn(self):
        x = catchup.T0 - timedelta(hours=5)
        self.db.add("/x", x, mid="910")
        self.db.add("something private: " + SECRET, x + timedelta(minutes=1), mid="911")
        last(self.db, "u-911")
        self.db.sql("insert into messages (session_id, role, content, timestamp, tool_calls) values "
                    "('tg', 'assistant', 'let me look', ?, '[{\"id\": \"1\"}]')", (x + timedelta(minutes=2)).timestamp())
        self.db.add(HEADER + "\nsomething private: " + SECRET, catchup.T0 - timedelta(hours=2), mid="911", meta=FLAG)
        last(self.db, "u-911")
        self.db.add(f"Done: about {SECRET}", catchup.T0 - timedelta(hours=2, minutes=-1), role="assistant")
        self.db.add("thanks", catchup.T0, mid="912")
        self.db.add("Any time.", catchup.T0 + timedelta(minutes=1), role="assistant")
        self.assert_only_the_copys_turn_moves()

    def test_the_golden_corpus(self):
        rows = [transcript.to_row(case["raw"]) for case in GOLDEN["rows"]]
        self.assertEqual(answers(self.cfg, rows, link=False), answers(self.cfg, rows))


class EditAfterArchivedReplyTest(catchup.Base):
    """Review of #118: Hermes stores an edit of a message as a new input under the same Telegram id with its own uid.
    After her reply to the original was archived by a compaction, a failed turn on the edit must still be caught up."""

    def setUp(self):
        super().setUp()
        with_uids(self.db)
        self.db.sql("alter table messages add column compacted integer default 0")

    def story(self, *, compact):
        t = catchup.T0 - timedelta(hours=2)
        self.db.add("helo, rough day", t, mid="7")
        last(self.db, "u-orig")
        self.db.add("Sorry to hear that.", t + timedelta(seconds=20), role="assistant")
        last(self.db, "u-reply")
        if compact:
            self.db.sql("update messages set active = 0, compacted = 1")
            self.db.add(SUMMARY, catchup.T0 - timedelta(minutes=30), role="assistant")
        self.db.add("hello, rough day, and now the boiler broke", catchup.T0, mid="7")
        last(self.db, "u-edit")
        self.failed(catchup.T0 + timedelta(seconds=30))
        return recovery.scan(self.cfg, None, catchup.T0 + timedelta(hours=1))

    def check(self, found):
        self.assertEqual([m["text"] for m in found["his"]], ["hello, rough day, and now the boiler broke"])
        self.assertTrue(recovery.unanswered(found))

    def test_the_edit_is_caught_up(self):
        self.check(self.story(compact=False))

    def test_the_edit_is_caught_up_after_a_compaction_archived_her_reply_to_the_original(self):
        self.check(self.story(compact=True))


class RestatedEditTest(catchup.Base):
    """Re-review of #118: a compaction restates an edited message (same Telegram id as the original, the edit's own
    uid). The catch-up must read the edit, not drop it or answer the pre-edit words she already answered."""
    EDIT = "hello, rough day, and now the boiler broke"
    archived_column = True

    def setUp(self):
        super().setUp()
        with_uids(self.db)
        if self.archived_column:
            self.db.sql("alter table messages add column compacted integer default 0")

    def story(self, *, her_summary):
        t = catchup.T0 - timedelta(hours=2)
        self.db.add("helo, rough day", t, mid="7")
        last(self.db, "u-orig")
        self.db.add("Sorry to hear that.", t + timedelta(seconds=20), role="assistant")
        last(self.db, "u-reply")
        self.db.add(self.EDIT, catchup.T0, mid="7")
        last(self.db, "u-edit")
        # the edit's own turn compacts first: everything archived, the in-flight edit restated
        self.db.sql("update messages set active = 0" + (", compacted = 1" if self.archived_column else ""))
        if her_summary:
            self.db.add(SUMMARY, catchup.T0 + timedelta(seconds=10), role="assistant")
        self.db.add(HEADER + "\n" + self.EDIT, catchup.T0 + timedelta(seconds=10), mid="7", meta=FLAG)
        last(self.db, "u-edit")
        self.failed(catchup.T0 + timedelta(seconds=30))
        return recovery.scan(self.cfg, None, catchup.T0 + timedelta(hours=1))

    def test_the_restated_edit_is_caught_up(self):
        self.assertEqual([m["text"] for m in self.story(her_summary=False)["his"]], [self.EDIT])

    def test_the_restated_edit_is_caught_up_with_her_summary(self):
        self.assertEqual([m["text"] for m in self.story(her_summary=True)["his"]], [self.EDIT])


class RestatedEditNoColumnTest(RestatedEditTest):
    """The same on a store without the ``compacted`` column (an older Hermes)."""
    archived_column = False
