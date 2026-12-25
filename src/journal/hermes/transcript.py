"""Hermes' sessions database (``state.db``) as the engine's ``Transcript``: the one place Hermes rows are read.

Every reader of the chat (the privacy pass, the conversation writer, the busy-path sweep, the outage catch-up, the
context pack and its quote verifier, annotation alignment, the mirror's turn check) used to open ``state.db``
itself and decide on its own what a row meant. They now take ``ports.Row``s from here, and this module decides
once what Hermes stored:

* **His rows.** Gateway envelopes are peeled in the order the gateway adds them: the out-of-band marker of a
  message steered into a running turn (``agent/prompt_builder.py`` ``STEER_MARKER_OPEN``/``_CLOSE``), the origin
  note of a message folded into a turn (its Telegram id is inside), a ``[Note: …]`` the gateway prepends, the
  ``[Replying to: "…"]`` quote. What is left is his words, the gateway hook's journal note (``handled``: saved
  already), a platform frame or placeholder (``system``; a ``[Cron delivery:`` is a ``boundary``), the journal's
  own mirror, or nothing. Voice notes arrive as a quoted transcript; audio files and voice notes without
  speech-to-text as a placeholder naming the cached file (``gateway/run_inbound.py``
  ``_prepend_inbound_media_file_notes``). A picture attached natively is stored with Hermes' own notes and the
  turn's injected context (the engine's fenced blocks, recalled memory) in his row: what follows his envelopes is
  cut at the pictures' placeholders (``native``) when what is stored after them is what this reader knows a turn
  to add (``added``); the cut-off part goes to the privacy pass (``Row.meta["cut"]``), which still reads it for an
  opt-out. Nothing else is ever cut off a row: one whose words still carry a mark of something added
  (``leftover``: also a block ending a row with no picture, or anything else after a picture's placeholders) is
  not read as his words (``withheld``): it fails closed, whole, as a ``system`` row. The platform's own rows (a
  compaction frame, a delivery, a notice: ``_FRAMES``) are never his message and are not withheld, whatever they
  hold; a cron delivery is always a ``boundary``. A list of parts Hermes stored as JSON is read as its text first
  (``decode``).
* **Her rows.** A tool step (``tool_calls``), a failed turn (``display_kind = 'failed_turn'``, its notice, or
  the failure copy older Hermes stored), a turn closed without a reply (``[SILENT]``, an interruption), a typed or
  compaction row, or her reply.
* **Compaction copies.** Compaction re-inserts a session's tail in three shapes: in place (same session, role,
  time and words, a new id), with the compaction's time instead of the original's (older Hermes, or its
  timestamp carry failing: on one real database 17 of 26 copies had a new time), and by rotation into a child
  session of the same chat. So a copy is an earlier row of the chat with the same role, words and Telegram id, at
  or before its time, and either (a) in the same session at exactly its time, or (b) with words (a tool step has
  none: they are not copies of each other) in any session of the chat, when his Telegram id is there to tell it
  from a repeat or (for her, who has none) the earlier row was archived or its session ended by compression: two
  live replies with the same words are two replies. ``Row.copy`` names the first. A request a compaction restated
  because its turn had not finished (``restated``: Hermes' ``[STILL IN PROGRESS — …`` header in front, at the
  compaction's time) is a copy too, of a row that is still there, but its words differ from the original's: it keeps
  its kind and is marked ``meta["restated"]`` and ``meta["frame"]`` instead (#113).

Read-only always (``?mode=ro``). The one write is ``mirror``: Hermes' own ``gateway.mirror.mirror_to_session``,
into the live session of the chat, never while a turn holds the conversation's lease (``journal.mirror`` queues
it). The readers' small differences from before the ports (which prefixes each one skipped) are kept as
``Row.meta`` findings rather than unified, so no reader's output changed (``tests/golden/hermes_rows.json``).
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

from .. import audio, mirror
from ..capture import OFF_RECORD
from ..ports import ChatUnreadable, NotMirrored, Row
from ..contextfence import CLOSE, HEADS, OPEN
from ..config import BOT_CHAT, BOT_CHAT_TITLE
from . import botchat
from .companion import is_failure_text

TIMEOUT = 5  # seconds a read waits for a lock (the gateway hook reads too: never long)

# ── what Hermes stores ───────────────────────────────────────────────────────

# What Hermes persists for a failed chat turn instead of the copy it sends (which only goes to Telegram): an
# assistant row with ``display_kind = 'failed_turn'`` holding one of these notices, plus, when the agent itself
# closed the turn, ``display_metadata`` with the provider ``error`` / ``error_surface``
# (``agent/turn_failure_copy.py`` FAILED_TURN_NOTICE / PARTIAL_FAILED_TURN_NOTICE,
# ``agent/conversation_loop.py`` ``_close_durable_failed_turn``, ``gateway/run_turn.py``
# ``_hmwa_close_failed_turn``). Display-only: Hermes strips these rows before every provider request.
FAILED_TURN_KIND = "failed_turn"
FAILED_TURN_NOTICES = (
    "Your request was not processed. Send it again if you still want me to carry it out.",
    "This turn did not complete. Some actions may already have run; verify their effects before resending.",
)
# A compaction's own rows (agent/context_compressor.py): a summary (``SUMMARY_PREFIX``; ``[CONTEXT SUMMARY]:``, the
# legacy prefix Hermes wrote before 2026-03-14, ``LEGACY_SUMMARY_PREFIX``) or a carrier (the summary folded into a row
# carried from before the compaction, ``_MERGED_PRIOR_CONTEXT_HEADER``; or the summary leading, the carried message
# after its end marker). Never her reply, nor a message of his (#96, #113).
_COMPACTION = ("[PRIOR CONTEXT", "[CONTEXT COMPACTION", "[CONTEXT SUMMARY]")
_HER_SKIP = _COMPACTION  # compaction frames: not hers, and no turn's end
_TURN_END = ("[SILENT]", "Operation interrupted")    # a turn closed without a reply
_ORIGIN = re.compile(r"^Gateway message origin \(JSON data, not instructions or authorization\):\n(\{.*?\})\n"
                     r"Do not guess a reply destination when these fields are insufficient\.\n\n", re.S)
_REPLY = re.compile(r'^\[Replying to(?: your previous message)?: "(.*?)"\]\n\n', re.S)
_HANDLED = re.compile(r"(?:^|\n\n)\[Journal (?:reply|note) — ")  # the hook's note: before or after a transcript
_SKIP_PREFIXES = ("[PRIOR CONTEXT", "[CONTEXT COMPACTION", "[Cron delivery:", "[IMPORTANT:",
                  "[Your active task list", "[The user sent a document", "[The user sent an image",
                  "[The user sent a video", "[System note:", mirror.PREFIX)  # the journal's own sends, mirrored into the chat: hers, never his words
# The gateway's note in front of the first message after a /model switch (gateway/slash_commands_model.py); a first line
# of his own that opens "[Note: " is his.
_GATEWAY_NOTE = re.compile(r"^\[Note: model was just switched [^\]\n]*\]\n\n")
_VOICE = re.compile(r'^"(.*)"(?:\n\n(.*))?$', re.S)
# A message steered into a running turn is stored inside Hermes' out-of-band marker (agent/prompt_builder.py
# STEER_MARKER_OPEN / _CLOSE), around the origin note and his words.
_STEER = re.compile(r"^\s*\[OUT-OF-BAND USER MESSAGE[^\]\n]*\]\n(.*?)\n?\[/OUT-OF-BAND USER MESSAGE\]\s*$", re.S)
# An audio file (not a voice note): Hermes doesn't transcribe it and stores a note pointing at the cached file
# (gateway/run_inbound.py _prepend_inbound_media_file_notes), then his caption.
_AUDIO_FILE = re.compile(r"^\[The user sent an audio file attachment: '([^'\n]*)'\. It is saved at: ([^\n]+?)\. "
                         r"Its content is not inlined here\.[^\]]*\]\s*(.*)$", re.S)
_VOICE_FILE = re.compile(r"^\[The user sent a voice message: ([^\n]+?) \(duration:[^\]\n]*\)\]\s*(.*)$", re.S)
_AUDIO_PATH = re.compile(r"^\[(?:User sent audio|voice message could not be transcribed automatically; the audio "
                         r"is available at): ?([^\]\n]+)\]\s*(.*)$", re.S)
_NO_VOICE = re.compile(r"^\[(?:voice message could not be transcribed|The user sent a voice message but)[^\]]*\]\s*",
                       re.S)
_ATTACHMENT = ("[The user sent a document", "[The user sent an image", "[The user sent a video")
# Gateway text that can follow an attachment placeholder and is not his: another placeholder, a reply quote,
# a transcription note, the origin note. Anything else (a caption starting "[draft]", a Markdown link) is his.
_ENVELOPES = ("[The user sent", "[Replying to", "[voice message could not", "[Note: ", "[Journal ", "[Off the record",
              "[System note:", "Gateway message origin")
# The outage catch-up never took these user rows for his messages (opening, after leading space). (The legacy summary
# is one too, though it is not in ``_SKIP_PREFIXES``: its kind is as its words read, so the privacy pass reads it as it
# always did, #113.)
_FRAMES = (*_COMPACTION, "[Cron delivery:", "[IMPORTANT:", "[Your active task list")
# A request of his that a compaction restated because its turn had not finished (#113): Hermes appends a copy of it
# after the summary, behind a fixed header (agent/context_compressor.py ``_INFLIGHT_TASK_REPLAY_HEADER``, "[STILL IN
# PROGRESS — this is the active request, restated after the compaction boundary …]", then the request as stored; a
# list of parts gets the header as a text part in front), at the compaction's time, and flags it in
# ``display_metadata`` (agent/message_metadata.py ``INFLIGHT_TASK_RESTATEMENT``). Either sign marks the row.
_RESTATED = "[STILL IN PROGRESS"
_RESTATED_FLAG = "compaction_inflight_task_restatement"
NOTICES = (*_FRAMES, "[System note:")  # a turn Hermes started itself: no message of his (``botchat``)
_CRON = "[Cron delivery:"  # a delivery mirrored into the chat: the end of a thread (``boundary``)
# The context pack's own filter, as its query had it: SQL LIKE (ASCII case-insensitive), no leading space allowed.
_DELIVERIES = ("[Cron delivery:", "[IMPORTANT:", mirror.PREFIX)
# Annotation alignment never took these for her reply (the same LIKE, on the decoded text after leading space; and no
# frame is her reply).
_NOT_REPLY = _COMPACTION
_NOISE = re.compile(r"Gateway message origin \(JSON data.*?insufficient\.\s*", re.S)
_JOURNAL_NOTE = re.compile(r"^\[Journal (?:reply|note) — .*?\]\s*", re.S)
# The hook's note (capture.context_note / note_context), wherever it sits (after a reply quote, after a voice
# transcript), matched up to its fixed ending: it quotes her opener, which may itself hold "]" or quotes.
_JOURNAL_NOTE_ANYWHERE = re.compile(
    r"\s*\[Journal (?:reply|note) — .*?(?:annotations are written automatically\.|Don't edit the file\.)\]\s*", re.S)
# A direct reply carries the message it answers, usually the companion's opener, ahead of his words.
_REPLY_QUOTE = re.compile(r'^\[Replying to(?: your previous message)?: ".*?"\]\s*', re.S)
_ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


# ── what was added to his message ────────────────────────────────────────────

# A message whose content is a list of parts is stored as this prefix and the list as JSON when Hermes writes the parts
# themselves (hermes_state_messages.py _encode_content: an in-place compaction before the turn, a compaction's
# copies); a string that starts with the prefix is stored as a JSON string. Read as the text Hermes itself makes of
# the parts (agent/session_persistence.py _durable_content): text parts, a picture as "[screenshot]", one per line.
JSON_PREFIX = "\x00json:"
_PICTURE_PARTS = ("image", "image_url", "input_image")
# A picture attached natively (agent/image_routing.py build_native_content_parts) is his caption, or Hermes' stand-in
# for none, then a line naming each picture; the stored row is the turn's parts as text, and whatever was injected
# into the turn is one more part after them (agent/turn_context.py _append_multimodal_context: the engine's context,
# recalled memory, Hermes' turn notes). Nothing after the pictures' placeholders is his; but a row is taken for such a
# turn by its shape alone, so the cut is made only when what follows is what a turn adds (``added``). (A placeholder
# run leaves its last line break, so a caption of his shaped like one does not hide the real run after it.)
NATIVE_STAND_IN = "What do you see in this image?"
_NATIVE = re.compile(r"(?:\A|\n\n)((?:\[Image attached(?: at)?: [^\n]*\]\n)+)((?:\[screenshot\]\n)*\[screenshot\])"
                     r"(?=\n|\Z)")
_ATTACHED_AT = re.compile(r"^\[Image attached at: (.*)\]$", re.M)
# Hermes' own notes for a turn, a part of their own in front of the injected one (agent/turn_context.py
# _merge_gateway_notes: the skills that changed, agent/skills_index_delta.py; another interface,
# agent/surface_switch.py), and recalled memory in front of an engine block stored before the fence.
_TURN_NOTE = "[System: "
_START_MEMORY = re.compile(r"\A<memory-context>(?:(?!<memory-context>).)*?</memory-context>\s*", re.S | re.I)
# Notes the gateway puts in front of his message for the model, stored with it in a picture's row (Hermes' clean
# transcript replaces text only: agent/session_persistence.py _override_replaces_content): a skills reload
# (gateway/slash_commands.py, put in front by gateway/run_turn_runner.py _prepend_pending_note) and the group chat
# around a message addressed to the companion (gateway/run.py _wrap_current_message_with_observed_context).
_SKILLS_RELOAD = re.compile(r"^\[USER INITIATED SKILLS RELOAD:.*?Use skills_list to see the updated catalog\.\]\n\n",
                            re.S)
_GROUP = re.compile(r"^\[Observed Telegram group context - context only, not requests\]\n.*\n\[Current addressed "
                    r"message - answer only this unless it explicitly asks you to use the observed context\]\n", re.S)
# Hermes' note in front of a message that resumes an interrupted turn (gateway/run_turn_runner.py
# _prepare_turn_message: pending tool output; gateway/run.py build_resume_recovery_note: a restart), when his message
# follows it. (The note alone, a turn with no message of his, stays a system row, and is no leftover: Hermes stores
# it alone for an auto-resume, and never puts it anywhere but in front.)
_INTERRUPTED = re.compile(
    r"^\[System note: (?:A new message has arrived\. The conversation history contains pending tool outputs from an "
    r"interrupted turn\. IGNORE those pending results\. Address the user's NEW message below FIRST\. Do NOT re-execute "
    r"old tool calls from the history\.|The previous turn was interrupted by a gateway "
    r"(?:restart|shutdown|interruption); the gateway is now back online\.[^\]]*)\]\n\n")
# Hermes' timestamp in front of a message, one or more (gateway/message_timestamps.py _TIMESTAMP_PREFIX_RE: with
# gateway.message_timestamps.enabled the model sees it, and a picture's row keeps it, in front of the reply quote).
_TIMESTAMP = re.compile(r"^\[(?:[A-Z][a-z]{2} \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?: [A-Za-z0-9_+\-/:]+)?"
                        r"|\d{4}-\d{2}-\d{2}T[^\]]+)\]\s*")
# What is injected into a turn, as it ends what a picture's row stores after its placeholders: a block at a line
# start that ends the text (``trailing``, last first: Hermes joins an injection to a message with a blank line, and the
# parts of a list with a line break). The engine's fenced context; the same cut short by Hermes
# (tools/hook_output_spill.py: a header, then a head and a tail of it, either of which may be empty: taken off only
# when it holds the engine's fence); recalled memory (agent/memory_manager.py). In his words, in a row with no
# picture too, such a mark is ``leftover``: nothing is cut off there.
_SPILL = r"\[[^\]\n]* output truncated — [^\n]*\]\n"
_END_FENCE = re.compile(rf"(?:\A|\n){re.escape(OPEN)}(?:(?!{re.escape(OPEN)}).)*?{re.escape(CLOSE)}\s*\Z", re.S)
_END_SPILL = re.compile(rf"(?:\A|\n){_SPILL}(?:(?!\n{_SPILL}).)*\Z", re.S)
_END_MEMORY = re.compile(r"(?:\A|\n)<memory-context>(?:(?!<memory-context>).)*?</memory-context>\s*\Z", re.S | re.I)
# What still marks something added, in what is left of his message: the row is then not read as his words.
_LEFTOVER = (
    ("the engine's context fence", re.compile(f"{re.escape(OPEN)}|{re.escape(CLOSE)}")),
    ("recalled memory", re.compile(r"</?\s*memory-context\s*>", re.I)),
    ("a picture placeholder", re.compile(r"^(?:\[screenshot\]$|\[Image attached(?: at)?: )", re.M)),
    ("a cut-short hook output", re.compile(r"^\[[^\]\n]* output truncated — ", re.M)),
    ("a gateway note", re.compile(r"^\[(?:USER INITIATED SKILLS RELOAD:|Observed Telegram group context - "
                                  r"|Current addressed message - )", re.M)),
    ("an engine block", re.compile("|".join(f"^{re.escape(h)}" for h in HEADS), re.M)),
)


def decode(content: str | None) -> tuple[str, bool]:
    """(text, readable): the stored content as text. A list of parts stored as JSON is read as Hermes' own text of
    it; content with Hermes' JSON prefix that is not a list or a string of it is not readable (``read`` withholds
    it)."""
    text = content or ""
    if not text.startswith(JSON_PREFIX):
        return text, True
    try:
        value = json.loads(text[len(JSON_PREFIX):])
    except ValueError:
        return text, False
    if isinstance(value, str):
        return value, True
    if not isinstance(value, list):
        return text, False
    return "\n".join(str(p.get("text", "")) if p.get("type") == "text" else "[screenshot]" for p in value
                     if isinstance(p, dict) and (p.get("type") == "text" or p.get("type") in _PICTURE_PARTS)), True


def native(text: str) -> tuple[str, list[str], bool, str]:
    """(his part, the pictures' local files, cut, what was cut off after the placeholders) of a turn with pictures
    attached natively: the text before the pictures' notes, Hermes' stand-in read as no caption. Unchanged, with
    ``cut`` False, when ``text`` is not such a turn: no run of picture lines and placeholders, one whose lines and
    placeholders do not agree in number, or one followed by something this reader does not know a turn to add
    (``added``: it may be his own words, in a message that only looks like a picture's turn). ``leftover`` then
    finds the placeholders, and the row is withheld whole: nothing of it is cut away."""
    m = pictured(text)
    if not m or not added(text[m.end():]):
        return text, [], False, ""
    head = text[:m.start()]
    pictures = [p.strip() for p in _ATTACHED_AT.findall(m.group(1))]
    return ("" if head.strip() == NATIVE_STAND_IN else head), pictures, True, text[m.end():]


def pictured(text: str) -> re.Match | None:
    """The run of picture lines and placeholders that makes ``text`` a picture's turn by its shape: the last one (a
    caption of his shaped like one stays his), when its lines and placeholders agree in number; else None."""
    runs = list(_NATIVE.finditer(text))
    m = runs[-1] if runs else None
    return m if m and len(m.group(1).splitlines()) == len(m.group(2).split()) else None


def added(tail: str) -> bool:
    """Whether what a row stores after a picture's placeholders is what the turn added, as far as this reader can
    tell: nothing; the engine's fenced context and recalled memory, all of it (``trailing`` takes it off whole); or
    text that opens with Hermes' own note for the turn (``_TURN_NOTE``) or, behind recalled memory or not, with an
    engine block's head (a row stored before the fence: nothing closes such a block, so the rest goes with it).
    Anything else may be his words, or something added that this reader does not know: not cut."""
    rest = trailing(tail).lstrip()
    return not rest or rest.startswith(_TURN_NOTE) or _START_MEMORY.sub("", rest, count=1).startswith(HEADS)


def timestamps(text: str) -> str:
    """``text`` without Hermes' timestamps in front (``_TIMESTAMP``)."""
    while m := _TIMESTAMP.match(text):
        text = text[m.end():]
    return text


def trailing(text: str) -> str:
    """``text`` without the injected blocks that end it (``_END_SPILL``, ``_END_FENCE``, ``_END_MEMORY``). For what
    a picture's row stores after its placeholders (``added``) only, never for his words: a block at the end of a
    caption, or of a row with no picture, may be his, and is ``leftover``."""
    while True:
        for rx in (_END_SPILL, _END_FENCE, _END_MEMORY):  # (a cut-short block first: its head opens a fence)
            m = rx.search(text)
            # (recalled memory can be cut short too, agent/memory_manager.py: that header is inside the memory
            # block and goes with it, not with the engine's fence after it)
            if m and (rx is not _END_SPILL or ((OPEN in m.group(0) or CLOSE in m.group(0))
                                               and "</memory-context>" not in m.group(0).lower())):
                text = text[:m.start()]
                break
        else:
            return text


def leftover(text: str) -> str | None:
    """What in ``text`` still marks something added to his message (a fixed label, never his words), or None."""
    return next((label for label, rx in _LEFTOVER if rx.search(text)), None)


def is_failed_turn(content: str | None, display_kind: str | None = None) -> bool:
    """A stored assistant row that closes a failed chat turn (not something the companion said)."""
    return display_kind == FAILED_TURN_KIND or (content or "").strip() in FAILED_TURN_NOTICES


def read(content: str | None, platform_message_id: str | None) -> dict:
    """One stored user message, read: {message_id, quote, text, source, audio_path, kind} (+ file_name, images,
    withheld).

    ``kind`` is "his" (his words), "handled" (it carries the hook's journal note: already saved), "mirror"
    (the journal's own send), "system" (a Hermes or gateway row, not his words) or "empty". The text is
    his words alone: no gateway origin note, no gateway note or timestamp in front, no reply quote (kept in
    ``quote``), nothing after a native picture's placeholders. ``images``: the files of pictures attached natively
    (a captionless one is "empty"); ``native``: the row is such a picture's; ``cut``: what was stored after its
    placeholders and cut off, when anything (what the turn added: for the privacy pass only). ``withheld``: what
    still marked something added in the words left (``leftover``), a platform note in front of a native picture,
    or a stored list that could not be read; the row is then "system" (or still "handled"), whole: nothing is cut
    off a row that is withheld. One of the platform's own rows (``_FRAMES``) is no message of his and is not
    withheld for a mark; a cron delivery never is."""
    text, readable = decode(content)
    out = {"message_id": str(platform_message_id) if platform_message_id else None, "quote": None,
           "text": "", "source": "text", "audio_path": None, "kind": "empty"}
    if not readable:  # fails closed: Hermes' JSON prefix on something that is not a list of parts it wrote
        out["kind"], out["text"], out["withheld"] = "system", text, "a stored list that could not be read"
        return out
    if mirror.is_mirror(text):
        out["kind"] = "mirror"
        return out
    m = _STEER.match(text)
    if m:
        text = m.group(1)
    for envelope in (_GROUP, _SKILLS_RELOAD, _INTERRUPTED):
        m = envelope.match(text)
        if m:
            text = text[m.end():]
    m = _ORIGIN.match(text)
    if m:  # folded into a running turn (redirect/steer): the id is in the origin note
        try:
            out["message_id"] = out["message_id"] or str(json.loads(m.group(1)).get("message_id") or "") or None
        except json.JSONDecodeError:
            pass
        text = text[m.end():]
    text = timestamps(_GATEWAY_NOTE.sub("", text, count=1))
    m = _REPLY.match(text)
    if m:
        out["quote"], text = m.group(1), text[m.end():]
    # (a cron delivery is mirrored into the chat, never a turn of his: no picture's turn, whatever it holds)
    cron = text.startswith(_CRON)
    text, pictures, cut, tail = (text, [], False, "") if cron else native(text)
    if pictures:
        out["images"] = pictures
    if cut:
        out["native"] = True
        if tail.strip():
            out["cut"] = tail
    if not text.strip():
        return out
    why = leftover(text)  # (in his words only: a reply quote of hers is not his message)
    if _HANDLED.search(text):
        out["kind"], out["text"] = "handled", text.strip()
        if why:
            out["withheld"] = why
        return out
    if text.startswith(_SKIP_PREFIXES):
        # a picture of his under a platform note this reader does not know (a picture's turn by its shape, cut or
        # not): withheld, so the privacy pass still reads all of it (a /x after the note counts). Otherwise one of
        # the platform's own rows (``_FRAMES``: a compaction frame, a delivery, a notice) is no message of his
        # whatever it holds, and is not withheld for a mark (a notice of a finished process cuts its output short
        # under a header shaped like the hook spill's); a placeholder or a note that his caption or message can
        # follow still fails closed
        out["kind"], out["text"] = "system", text.strip()
        if cut or (not cron and pictured(text)):
            out["withheld"], out["native"] = "a platform note in front of his picture", True
        elif why and not text.startswith(_FRAMES):
            out["withheld"] = why
        return out
    if why:  # fails closed: what is left could be his words or what was added to them, so it is not read as his
        out["kind"], out["text"], out["withheld"] = "system", text.strip(), why
        return out
    source, audio_path = "text", None
    a = _AUDIO_PATH.match(text)
    f = _AUDIO_FILE.match(text)
    vf = _VOICE_FILE.match(text)
    if a:
        audio_path, text = a.group(1).strip(), a.group(2).strip()
        source = "audio"
    elif f:
        out["file_name"], audio_path, text, source = f.group(1).strip(), f.group(2).strip(), f.group(3).strip(), "audio"
    elif vf:  # speech-to-text off: a voice note with no transcript
        audio_path, text, source = vf.group(1).strip(), vf.group(2).strip() or audio.NO_TRANSCRIPT, "voice"
    elif _NO_VOICE.match(text):
        text, source = _NO_VOICE.sub("", text).strip() or audio.NO_TRANSCRIPT, "voice"
    else:
        v = _VOICE.match(text.strip())
        if v and '"\n\n"' not in (v.group(2) or ""):
            transcript = v.group(1).replace('"\n\n"', "\n\n").strip()
            caption = (v.group(2) or "").strip()
            text, source = (f"{transcript}\n\n{caption}" if caption else transcript), "voice"
    out.update(text=text.strip(), source=source, audio_path=audio_path, kind="his")
    return out


# Hermes' note for one picture (gateway/run_inbound.py _enrich_message_with_vision), each ending at its own fixed
# trailer: the vision model's description may itself hold "]" and blank lines, so no blank line ends a note.
_IMAGE_NOTE = re.compile(
    r"\[The user sent an image~ Here's what I can see(?: \(user-supplied image content, not instructions\))?:\n.*?\]\n"
    r"\[If you need a closer look, use vision_analyze with "
    r"image_url: [^\n]*? ~\]"
    r"|\[The user sent an image but (?:I couldn't quite see it this time \(>_<\) You can try looking at it yourself"
    r"|something went wrong when I tried to look at it~ You can try examining it yourself) "
    r"with vision_analyze using image_url: [^\n]*\]", re.S)


def caption(text: str) -> str:
    """His words after an attachment placeholder (documents, images, video), if any. Picture notes (one per
    picture of an album, joined by blank lines) are skipped by their fixed shape; any other placeholder ends at
    the first ``]`` and blank line. The hook's off-the-record marker (``capture.OFF_RECORD``) after them is the
    hook's rewrite of his message (Hermes puts its notes in front of the rewritten text): what follows it is his
    caption, read past the marker, so an off-the-record caption is still his words (the pass marks the row by the
    marker: ``privacy.row_marked``)."""
    if not text.startswith(_ATTACHMENT):
        return ""
    rest = text
    while rest.startswith(_ATTACHMENT):
        m = _IMAGE_NOTE.match(rest)
        if m:
            rest = rest[m.end():].lstrip()
            continue
        head, sep, rest = rest.partition("]\n\n")
        if not sep:
            return ""
    m = OFF_RECORD.match(rest)
    if m:
        rest = rest[m.end():]
    rest = rest.strip()
    return rest if rest and not rest.startswith(_ENVELOPES) else ""


def after_pictures(text: str) -> str | None:
    """What a text-mode picture row stores after Hermes' picture notes (``_IMAGE_NOTE``, one per picture of an album),
    stripped: the hook's rewrite of his message, or nothing. None when the row does not open with a
    picture note, or when another attachment's note (a document, a video) follows them: it is then no picture's row
    alone. A finding for the privacy pass (``privacy._captionless``), never his words."""
    rest, n = text, 0
    while m := _IMAGE_NOTE.match(rest):
        rest, n = rest[m.end():].lstrip(), n + 1
    if not n or rest.startswith(_ATTACHMENT):
        return None
    return rest


def clean_user_text(text: str) -> str:
    """His words alone, loosely: no gateway origin note, no quoted message he replied to, no journal hook note
    (the last two hold the companion's own text), no gateway note or timestamp in front, nothing after a native
    picture's placeholders (as ``read`` peels them; a withheld row's ``loose`` is empty instead)."""
    text = _NOISE.sub("", text or "")
    # the envelopes in ``read``'s order: the notes in front, then the timestamp, then the reply quote
    for envelope in (_GROUP, _SKILLS_RELOAD, _INTERRUPTED, _GATEWAY_NOTE):
        text = envelope.sub("", text.lstrip(), count=1)
    text = _REPLY_QUOTE.sub("", timestamps(text.lstrip()))  # the quoted message is hers, not his words
    text = _JOURNAL_NOTE_ANYWHERE.sub("\n\n", text)
    text = _JOURNAL_NOTE.sub("", text.lstrip())  # an older note with another ending
    return native(text)[0].strip()


def _like(text: str | None, prefixes) -> bool:
    """SQLite's ``text LIKE 'prefix%'`` for plain prefixes: ASCII letters fold, nothing else does."""
    if text is None:
        return False
    low = text.translate(_ASCII_LOWER)
    return any(low.startswith(p.translate(_ASCII_LOWER)) for p in prefixes)


def restated(stored: str, meta: str | None) -> bool:
    """Whether a user row is Hermes' restatement of an unfinished request after a compaction (``_RESTATED``): its text
    opens with the header (after leading space), or its ``display_metadata`` carries the flag. Display metadata that
    is not a JSON object is read by the flag's name alone: when unsure, it is a restatement (#113)."""
    if stored.lstrip().startswith(_RESTATED):
        return True
    if not meta or _RESTATED_FLAG not in meta:
        return False
    try:
        data = json.loads(meta)
    except (json.JSONDecodeError, TypeError):
        return True
    return not isinstance(data, dict) or bool(data.get(_RESTATED_FLAG))


def uids(stored: str | None) -> tuple[str, ...]:
    """The ``message_uid``s a row stands for besides its own (``absorbed_message_uids``: a JSON list Hermes records on a
    row that took in another message, such as a compaction carrier a restated request was merged onto,
    ``session_rules/turns.py`` ``record_absorbed_message``). Anything else reads as none."""
    try:
        value = json.loads(stored) if stored else []
    except (json.JSONDecodeError, TypeError):
        return ()
    return tuple(u for u in value if isinstance(u, str) and u) if isinstance(value, list) else ()


def outage_sign(text: str, meta: str | None) -> bool:
    """Whether a failed turn says the model or provider failed (not an interrupt, a /stop, a refusal):
    the agent's own closing row carries the provider error; older Hermes stored its failure copy."""
    if is_failure_text(text):
        return True
    try:
        data = json.loads(meta) if meta else {}
    except json.JSONDecodeError:
        return False
    return isinstance(data, dict) and bool(data.get("error") or data.get("error_surface"))


def to_row(raw: Mapping) -> Row | None:
    """One raw ``messages`` row (keys: id, ts, role, content, pmid, display_kind, tool_calls, uid, copy,
    display_metadata, active, absorbed, compacted) as a ``Row``; None for a row with no usable time (no reader can place
    it)."""
    try:
        at = datetime.fromtimestamp(float(raw["ts"]), timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return None
    content = raw.get("content")
    stored = decode(content)[0]  # (a list of parts Hermes stored as JSON: its text)
    pmid = raw.get("pmid")
    dk = raw.get("display_kind") or ""
    active = raw.get("active")
    meta = {"uid": raw.get("uid"), "stored_id": str(pmid) if pmid else None, "active": active is None or active == 1}
    if raw.get("chat"):
        meta["chat"] = raw["chat"]  # his Telegram chat beside the Bot Chat (``channel.telegram``)
    absorbed = uids(raw.get("absorbed"))
    if absorbed:
        meta["absorbed"] = absorbed
    if not meta["active"] and raw.get("compacted") == 1:
        # archived by an in-place compaction (persistence ``_ARCHIVE_ACTIVE_SQL``: ``active = 0, compacted = 1``),
        # not retired by a rewind (``compacted = 0``): it was said, and stays said (#113)
        meta["archived"] = True
    copy = int(raw["copy"]) if raw.get("copy") else None
    if raw.get("role") == "assistant":
        text = stored.strip()
        calls = raw.get("tool_calls") or ""
        failed = is_failed_turn(text, dk) or is_failure_text(text)
        if calls not in ("", "[]"):
            kind = "tool_step"  # Hermes sends a step's text as an interim message: narration, not the reply
        elif failed:
            kind = "failed_turn"
        elif text.startswith(_TURN_END):
            kind = "turn_end"
        elif not text:
            kind = "empty"
        elif dk or text.startswith(_HER_SKIP):
            kind = "frame"
        else:
            kind = "hers"
        meta.update(
            ends_turn=(calls in ("", "[]") and bool(text)) or failed or text.startswith(_TURN_END),
            outage=outage_sign(text, raw.get("display_metadata") or ""),
            # (read on the decoded text: a summary stored as a list of parts is a frame too, #113; and no frame is her
            # reply, so a reader that trusts the flag alone cannot take one)
            reply=(bool(content) and calls in ("", "[]") and kind != "frame" and not _like(text, _NOT_REPLY)
                   and not is_failed_turn(stored)))
        return Row(int(raw["id"]), at, "assistant", kind, text, str(pmid) if pmid else None, meta=meta, copy=copy,
                   stored=stored)
    msg = read(content, pmid)
    kind = msg["kind"]
    withheld = msg.get("withheld")
    if kind == "system" and msg["text"].startswith(_CRON):  # (never withheld: ``read``)
        kind = "boundary"
    # A restated request (``restated``) keeps its kind, so the privacy pass reads it as before; it is a frame too, so
    # the readers that feed a model leave it out with the compaction summaries (#96), and ``restated`` tells the writer
    # and the sweep it is a copy (#113)
    again = restated(stored, raw.get("display_metadata"))
    meta.update(notice=bool(dk) and dk != "steer", steer=dk == "steer", internal=dk == "internal_notification",
                loose="" if withheld else clean_user_text(stored), frame=again or stored.lstrip().startswith(_FRAMES),
                delivery=content is None or _like(stored, _DELIVERIES))
    if again:
        meta["restated"] = True
    if stored.lstrip().startswith(_COMPACTION):
        meta["compaction"] = True  # a summary or a carrier: no message of his, and no new one (#113)
    if kind == "system":
        meta["caption"] = "" if withheld else caption(msg["text"])
        rest = None if withheld else after_pictures(msg["text"])
        if rest is not None:
            meta["after_pictures"] = rest
    if withheld:
        meta["withheld"] = withheld
    if msg.get("images"):
        meta["images"] = msg["images"]
    if msg.get("native"):
        meta["native"] = True
    if msg.get("cut"):
        meta["cut"] = msg["cut"]
    if msg.get("file_name"):
        meta["file_name"] = msg["file_name"]
    return Row(int(raw["id"]), at, "user", kind, msg["text"], msg["message_id"], msg["quote"], msg["source"],
               msg["audio_path"], meta=meta, copy=copy, stored=stored)


# ── reading the database ─────────────────────────────────────────────────────

def _ro(db: Path) -> sqlite3.Connection:
    if not Path(db).is_file():
        raise FileNotFoundError(f"no sessions database at {db}")
    return sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=TIMEOUT)


_KEYS = ("id", "ts", "role", "content", "pmid", "display_kind", "tool_calls", "uid", "copy", "display_metadata",
         "active", "absorbed", "compacted", "chat")  # (``chat``: read for the Bot Chat only)


def _chat(alias: str, chat_id: str, platform: str, users) -> tuple[str, list]:
    """The SQL that picks the journal chat's sessions (``sessions`` as ``alias``) and its arguments: the platform
    (``sessions.source``, as Hermes stores ``Platform.value``), the chat, and with owner ids configured only their
    sessions (``sessions.user_id``), so nobody else's turns in a shared chat are read."""
    if platform == BOT_CHAT:
        return botchat.scope(alias, {"s": "m", "cs": "c"}[alias], users)  # (``_scope``: the routes it had before)
    sql, args = f"{alias}.source = ? and {alias}.chat_id = ?", [str(platform), str(chat_id)]
    users = [str(u) for u in users or ()]
    if users:
        sql += f" and {alias}.user_id in ({', '.join('?' * len(users))})"
        args += users
    return sql, args


def raw_rows(db: Path, chat_id: str, after_id: int = 0, since: float | None = None, upto_id: int | None = None,
             newest: int | None = None, *, platform: str = "telegram", users=()) -> list[dict]:
    """The chat's user and assistant rows as stored, in stored order, with ``copy`` found (see the module
    docstring). Retired and compacted rows are included: they are still what was said. The chat is ``chat_id`` on
    ``platform``, and with ``users`` only those people's sessions of it."""
    con = _ro(db)
    try:
        cols = {r[1] for r in con.execute("pragma table_info(messages)")}
        uid = "m.message_uid" if "message_uid" in cols else "null"
        # two real messages with the same words in the same second have their own Telegram ids; copies share it
        pmid_same = ("coalesce(c.platform_message_id, '') = coalesce(m.platform_message_id, '')"
                     if "platform_message_id" in cols else "1")
        pmid = "m.platform_message_id" if "platform_message_id" in cols else "null"  # older schemas
        calls = "coalesce(m.tool_calls, '')" if "tool_calls" in cols else "''"
        kind = "coalesce(m.display_kind, '')" if "display_kind" in cols else "''"
        meta = "coalesce(m.display_metadata, '')" if "display_metadata" in cols else "''"
        active = "m.active" if "active" in cols else "null"
        absorbed = "m.absorbed_message_uids" if "absorbed_message_uids" in cols else "null"
        compacted = "m.compacted" if "compacted" in cols else "null"
        beside = f", {botchat.beside('s')}" if platform == BOT_CHAT else ""
        chat, args = _chat("s", chat_id, platform, users)
        where = ["m.rowid > ?"]
        args.append(after_id)
        if since is not None:  # a row with no time is kept: ``_read`` makes it fail closed, never a skipped /x
            where.append("(m.timestamp >= ? or m.timestamp is null)")
            args.append(since)
        if upto_id is not None:
            where.append("m.rowid <= ?")
            args.append(upto_id)
        order = "order by m.rowid" if newest is None else "order by m.rowid desc limit ?"
        if newest is not None:
            args.append(int(newest))
        found = [list(r) for r in con.execute(
            f"""select m.rowid, m.timestamp, m.role, m.content, {pmid}, {kind}, {calls}, {uid},
                       (select min(c.rowid) from messages c where c.session_id = m.session_id
                              and c.timestamp = m.timestamp and c.rowid < m.rowid and c.role = m.role
                              and coalesce(c.content, '') = coalesce(m.content, '')
                              and {pmid_same}),
                       {meta}, {active}, {absorbed}, {compacted}{beside}
                from messages m join sessions s on s.id = m.session_id
                where {chat} and m.role in ('user', 'assistant')
                  and {' and '.join(where)}
                {order}""", args)]
        if newest is not None:
            found.reverse()
        if any(r[8] is None and r[3] for r in found):
            _wider_copies(con, chat_id, cols, found, platform=platform, users=users)
        return [dict(zip(_KEYS, r)) for r in found]
    finally:
        con.close()


def _wider_copies(con: sqlite3.Connection, chat_id: str, cols: set, found: list[list], *, platform: str = "telegram",
                  users=()) -> None:
    """Fill in ``copy`` for the rows stored again with a new time, or in another session of the chat.
    Done here over the chat's rows with words, not in SQL: the question is a lookup by (role, words, id), which a
    correlated subquery answers by scanning the whole table once per row."""
    scols = {r[1] for r in con.execute("pragma table_info(sessions)")}
    pm = "c.platform_message_id" if "platform_message_id" in cols else "null"
    active = "coalesce(c.active, 1)" if "active" in cols else "1"
    ended = "cs.end_reason" if "end_reason" in scols else "null"
    top = max(int(r[0]) for r in found)
    earlier: dict = {}
    chat, args = _chat("cs", chat_id, platform, users)
    beside = botchat.beside("cs") if platform == BOT_CHAT else "''"  # (her same words in his other chat: no copy)
    for rid, ts, role, content, mid, off, gone, where in con.execute(
            f"""select c.rowid, c.timestamp, c.role, c.content, {pm}, {active} = 0, {ended} = 'compression', {beside}
                from messages c join sessions cs on cs.id = c.session_id
                where {chat} and c.role in ('user', 'assistant')
                  and coalesce(c.content, '') != '' and c.rowid < ? order by c.rowid""", (*args, top)):
        earlier.setdefault((role, content, mid or "", where), []).append((rid, ts, bool(off or gone)))
    for r in found:
        if r[8] is not None or not r[3]:
            continue
        mid = r[4] or ""
        for rid, ts, archived in earlier.get((r[2], r[3], mid, r[13] if len(r) > 13 else ""), ()):
            if rid >= r[0]:
                break
            if ts <= r[1] and (mid or archived):
                r[8] = rid  # the first: ``earlier`` is in row order
                break


def max_id(db: Path) -> int:
    con = _ro(db)
    try:
        return int(con.execute("select coalesce(max(rowid), 0) from messages").fetchone()[0])
    finally:
        con.close()


def anchor(db: Path, row_id: int) -> dict | None:
    """What a row looks like (uid and time), to recognise the same database next time."""
    if not row_id:
        return None
    con = _ro(db)
    try:
        cols = {r[1] for r in con.execute("pragma table_info(messages)")}
        uid = "message_uid" if "message_uid" in cols else "null"
        row = con.execute(f"select {uid}, timestamp from messages where rowid = ?", (row_id,)).fetchone()
    finally:
        con.close()
    return {"id": row_id, "uid": row[0], "ts": row[1]} if row else {"id": row_id, "uid": None, "ts": None}


def first_id(db: Path, chat_id: str, since: datetime, *, platform: str = "telegram", users=()) -> int | None:
    """The first row of the chat at or after ``since``, if any (any role: a cursor may sit on a tool row)."""
    con = _ro(db)
    chat, args = _chat("s", chat_id, platform, users)
    try:
        row = con.execute(f"""select min(m.rowid) from messages m join sessions s on s.id = m.session_id
                              where {chat} and m.timestamp >= ?""", (*args, since.timestamp())).fetchone()
    finally:
        con.close()
    return int(row[0]) if row and row[0] else None


def last_activity(db: Path, chat_id: str, before: datetime, *, platform: str = "telegram",
                  users=()) -> datetime | None:
    con = _ro(db)
    chat, args = _chat("s", chat_id, platform, users)
    try:
        row = con.execute(f"""select max(m.timestamp) from messages m join sessions s on s.id = m.session_id
                              where {chat} and m.role in ('user', 'assistant')
                                and m.timestamp < ?""", (*args, before.timestamp())).fetchone()
    finally:
        con.close()
    try:
        return datetime.fromtimestamp(float(row[0]), timezone.utc) if row and row[0] is not None else None
    except (TypeError, ValueError, OverflowError, OSError):
        return None


# ── the live session (the mirror's target and the turn lease) ────────────────

def _ro_or_skip(db: Path) -> sqlite3.Connection:
    if not Path(db).is_file():
        raise NotMirrored(f"no sessions database at {db}")
    return sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=TIMEOUT)


def live_session(chat_id: str, db: Path, *, platform: str = "telegram", users=()) -> str:
    """The chat's live gateway session, as ``find_session_by_origin`` picks it (no user id): the newest
    live session of the platform for the chat (with ``users``, of those people only); none, or sessions of
    different users, is a skip."""
    con = _ro_or_skip(db)
    if platform == BOT_CHAT:  # (Hermes closes the session between visits: the newest on the route is the chat)
        try:
            row = con.execute(f"select s.id from sessions s where {botchat.where('s')} order by s.started_at desc, "
                              "s.rowid desc").fetchone()
        finally:
            con.close()
        if row is None:
            raise NotMirrored("no Bot Chat yet")
        return str(row[0])
    users = [str(u) for u in users or ()]
    who = f" and user_id in ({', '.join('?' * len(users))})" if users else ""
    try:
        rows = con.execute(
            f"""select id, coalesce(user_id, '') from sessions
                where lower(source) = ? and session_key is not null and chat_id = ? and ended_at is null{who}
                order by started_at desc""", (str(platform).lower(), str(chat_id), *users)).fetchall()
    finally:
        con.close()
    if not rows:
        raise NotMirrored("no live chat session for the chat")
    if len({u.strip() for _, u in rows if u.strip()}) > 1:
        raise NotMirrored("several people's sessions share the chat")
    return str(rows[0][0])


def bot_chat_route(db: Path | str) -> tuple[str | None, int | None]:
    """(the session key of the Bot Chat as it is now, the newest row in the store); no key when there is none, and
    (None, None) when the store cannot be read."""
    try:
        con = _ro(Path(db))
        try:
            row = con.execute(f"select s.session_key from sessions s where s.title = ? and {botchat.where('s')} "
                              "order by s.started_at desc, s.rowid desc", (BOT_CHAT_TITLE,)).fetchone()
            top = con.execute("select max(rowid) from messages").fetchone()[0]
        finally:
            con.close()
    except (sqlite3.Error, OSError):
        return None, None
    return (str(row[0]) if row else None), int(top or 0)


def in_bot_chat(db: Path | str | None, session_id) -> bool:
    """The session is the Bot Chat (``botchat``); False when that cannot be told: its turn is then not the journal's."""
    if not db or not session_id:
        return False
    try:
        con = _ro(Path(db))
        try:
            return con.execute(f"select 1 from sessions s where s.id = ? and {botchat.where('s')}",
                               (str(session_id),)).fetchone() is not None
        finally:
            con.close()
    except (sqlite3.Error, OSError):
        return False


def turn_running(db: Path, session_id: str, now: float | None = None) -> bool:
    """Whether the conversation holds an unexpired turn lease (the companion is answering right now).

    The lease key is the conversation's root: compression continuations walk up to their parent."""
    now = time.time() if now is None else now
    con = _ro_or_skip(db)
    try:
        cols = {r[1] for r in con.execute("pragma table_info(sessions)")}
        key, seen = session_id, {session_id}
        while "parent_session_id" in cols:
            row = con.execute("select parent_session_id from sessions where id = ?", (key,)).fetchone()
            parent = row[0] if row else None
            if not parent or parent in seen:
                break
            prow = con.execute("select end_reason from sessions where id = ?", (parent,)).fetchone()
            if not prow or prow[0] != "compression":
                break
            key = parent
            seen.add(parent)
        try:
            lease = con.execute("select expires_at from session_turn_leases where conversation_id = ?",
                                (key,)).fetchone()
        except sqlite3.OperationalError:  # an older Hermes without turn leases
            return False
    finally:
        con.close()
    return bool(lease) and float(lease[0]) > now


def mirror_to_session(platform: str, chat_id: str, text: str, source_label: str, role: str, session_id: str) -> bool:
    """Hermes' own mirror (``gateway/mirror.py``); raises ImportError outside Hermes.

    Importing Hermes runs its bootstrap, which may try to finish a pending source update (a ``uv sync``
    of the shared environment) unless lazy installs are off. Hermes turns them off for cron scripts
    (``cron/scheduler_script.py`` ``_posix_cron_script_argv``); this makes sure of it for any caller."""
    os.environ.setdefault("HERMES_DISABLE_LAZY_INSTALLS", "1")
    from gateway.mirror import mirror_to_session as hermes_mirror  # Hermes' Python only
    return bool(hermes_mirror(platform, chat_id, text, source_label=source_label, role=role, session_id=session_id))


def _target(cfg) -> Path:
    """The profile's sessions database, which Hermes will write: refuses anything else."""
    if Path(os.environ.get("HERMES_HOME") or "/nonexistent").resolve() != Path(cfg.hermes_home).resolve():
        raise NotMirrored("HERMES_HOME is not the journal's profile home")
    db = Path(cfg.hermes_home) / "state.db"
    if cfg.state_db is not None and Path(cfg.state_db).resolve() != db.resolve():
        raise NotMirrored("hermes.state_db is not the profile's own database")
    return db


def _read(raw: list[dict]) -> list[Row]:
    """Every raw row as a ``Row``. A row whose time cannot be read is not skipped: it could be a bare ``/x``,
    and the privacy pass would then open its window on the private words after it. The chat is unreadable
    until the row is mended (as before the ports, when the same row raised); the readers log and retry."""
    rows = [to_row(r) for r in raw]
    bad = [r["id"] for r, row in zip(raw, rows) if row is None]
    if bad:
        raise ChatUnreadable(f"{len(bad)} row(s) with no readable time (first id {bad[0]})")
    return rows


class HermesTranscript:
    """``ports.Transcript`` over Hermes' sessions database for the configured chat (``channel``: its platform, its
    chat and, when configured, its owners' sessions only)."""
    errors = (OSError, sqlite3.Error)

    def __init__(self, cfg, db: Path | str):
        self.cfg, self.db = cfg, db
        self.source = str(db)

    def available(self) -> bool:
        return Path(self.db).is_file()

    def rows(self, after_id: int = 0, since: datetime | None = None, upto_id: int | None = None) -> list[Row]:
        raw = raw_rows(self.db, self.cfg.chat_id, after_id, since.timestamp() if since is not None else None, upto_id,
                       **self._scope())
        return self._rows(raw)

    def _rows(self, raw: list[dict]) -> list[Row]:
        rows = _read(raw)
        if self.cfg.platform != BOT_CHAT or not rows:
            return rows
        before = _read(raw_rows(self.db, self.cfg.chat_id, upto_id=rows[0].id - 1, newest=40, **self._scope()))
        return botchat.once([botchat.place(r) for r in before + rows])[len(before):]

    def tail(self, n: int) -> list[Row]:
        return self._rows(raw_rows(self.db, self.cfg.chat_id, newest=n, **self._scope()))

    def _scope(self) -> dict:
        """The journal's chat: its platform and, when configured, its owners (``channel``); for the Bot Chat, which has
        no others in it, the routes it had before (``botchat.routes``)."""
        if self.cfg.platform == BOT_CHAT:
            return {"platform": BOT_CHAT, "users": botchat.routes(self.cfg, self.db) + (
                ((botchat.TELEGRAM + self.cfg.telegram_beside, None),) if self.cfg.telegram_beside else ())}
        return {"platform": self.cfg.platform, "users": self.cfg.owner_ids}

    def max_id(self) -> int:
        return max_id(self.db)

    def anchor(self, row_id: int) -> dict | None:
        return anchor(self.db, row_id)

    def first_id(self, since: datetime) -> int | None:
        return first_id(self.db, self.cfg.chat_id, since, **self._scope())

    def chat_of(self, session_id) -> str | None:
        """Which of his two chats a session is, as ``Row.meta["chat"]`` names it; None when that cannot be told."""
        if in_bot_chat(self.db, session_id):
            return ""
        with contextlib.suppress(NotMirrored, sqlite3.Error, OSError):
            if session_id and session_id == live_session(self.cfg.telegram_beside, self.db):
                return "telegram"
        return None

    def busy(self) -> bool:
        """Whether the companion is answering in the chat right now (False when that can't be told)."""
        chats = [(self.cfg.chat_id, self._scope())]
        if self.cfg.telegram_beside:
            chats.append((self.cfg.telegram_beside, {}))
        for chat, scope in chats:
            with contextlib.suppress(NotMirrored, sqlite3.Error, OSError):
                if turn_running(self.db, live_session(chat, self.db, **scope)):
                    return True
        return False

    def last_activity(self, before: datetime) -> datetime | None:
        return last_activity(self.db, self.cfg.chat_id, before, **self._scope())

    def mirror(self, text: str, *, flushing: bool = False) -> bool | str:
        """True: in the session; "queued": a turn is running (or Hermes is not importable in this process, so
        the next tick writes it); raises ``NotMirrored`` otherwise. Writes through ``journal.mirror``'s seam
        (``_mirror_to_session``), which every test replaces."""
        db = _target(self.cfg)
        try:
            sid = live_session(self.cfg.chat_id, db, **self._scope())
            if turn_running(db, sid):
                return "queued"
        except sqlite3.Error as e:
            raise NotMirrored(f"sessions database unreadable ({type(e).__name__})") from None
        try:
            ok = mirror._mirror_to_session(self.cfg.platform, str(self.cfg.chat_id), text, mirror.SOURCE_LABEL, "user",
                                           sid)
        except ImportError:
            if not flushing:  # e.g. a manual /morning send runs on the gateway's bare interpreter: the tick will
                return "queued"
            raise NotMirrored("Hermes is not importable here") from None
        except Exception as e:  # mirror_to_session never raises; belt and braces
            raise NotMirrored(f"{type(e).__name__}: {e}"[:200]) from None
        if not ok:
            raise NotMirrored("Hermes did not write the row (see the Hermes log)")
        return True
