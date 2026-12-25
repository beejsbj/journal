"""Decide whether an incoming message is a journal reply, and save it.

Rules:
1. A direct reply to a journal prompt (where the platform says what a message replies to) is always a journal
   reply, at any age. Every direct reply is appended to that entry.
2. Otherwise, the first message after a prompt while it is still visible (before it collapses)
   answers the most recent visible prompt sent in that chat. A program phase that is still the run's open phase takes every
   message while it is visible, not only the first: a correction or a second voice note inside the settle joins
   the phase (and under ``advance: next`` every reply does, until /next). That holds only while the phase is the
   newest prompt sent in the chat: a ritual sent after it is answered as it always was, and the phase goes back to
   taking direct replies only. A phase the run has moved on from (answered, skipped, paused) takes only direct
   replies.
   An interrupt sent after a prompt takes that prompt out of this rule (it answers only to a direct reply).
3. Anything else is ordinary conversation. A direct reply to one of her margin notes sent to the chat answers no
   prompt (MARGIN-CHAT): his words go into the note's thread (``write_margin_reply``, from ``inbound`` and the sweep).
"""
from __future__ import annotations

import contextlib
import re
from collections.abc import Callable, Iterable, Sequence
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import audio as jaudio
from . import channel, entries, ledger, library, margin
from .config import Config, journal_day


def _aware(ts: str) -> datetime:
    return datetime.fromisoformat(ts)


def window(cfg: Config, prompt: dict) -> timedelta:
    """How long a sent prompt stays visible (then it folds and stops taking the next message): its practice's
    ``collapse_hours``, which the tick records on a user practice's prompt, else ``windows.collapse_hours``. The
    built-ins record none, so the configured window still governs the four rituals as it always did."""
    hours = prompt.get("collapse_hours")
    if isinstance(hours, (int, float)) and not isinstance(hours, bool) and hours > 0:
        # held to a year: a window ``timedelta`` cannot hold would raise in the hook for every ritual's reply, and
        # in the fold for every prompt, not only for the practice whose file says it
        return timedelta(hours=min(hours, library.MAX_COLLAPSE_HOURS))
    return timedelta(hours=min(cfg.collapse_hours, library.MAX_COLLAPSE_HOURS))


def open_phase(prompt: dict, at: datetime | None = None) -> bool:
    """A program phase that is (``at``: was, at that moment) the open phase of its run: it takes more than one
    message. ``programs`` sets ``phase_open`` when the phase becomes current (``programs._open``; a record the chat
    already has, when it is sent again) and clears it when the run moves on or goes on a break, keeping the spans in between (``open_spans``) for the sweep, which asks about a message's own time."""
    if not prompt.get("program"):
        return False
    if at is not None and prompt.get("open_spans") is not None:  # when it was open, send to close (programs._span)
        return any(_aware(a) <= at and (b is None or at < _aware(b)) for a, b in prompt["open_spans"])
    if prompt.get("phase_open"):
        return True
    return at is not None and bool(prompt.get("advanced_at")) and at < _aware(prompt["advanced_at"])


def sent_by(prompt: dict, at: datetime | None = None) -> datetime:
    """When the prompt was last sent by ``at`` (now, without it): a prompt sent again has its earlier sends in
    ``earlier_sent_at`` (``chat.send.send_prompt``), and each kept taking replies until the next."""
    sends = [_aware(t) for t in [*(prompt.get("earlier_sent_at") or []), prompt["sent_at"]]]
    return max((t for t in sends if at is None or t <= at), default=min(sends))


def superseded(data: dict, prompt: dict, at: datetime | None = None) -> bool:
    """Whether another prompt was sent in the chat after ``prompt`` (and, with ``at``, by then): the newest prompt
    is the one his next message answers, so an open phase beneath a later prompt stops taking every message. A
    session's interrupt is not such a prompt: it takes no typed message itself (only a direct reply), so it leaves
    an open phase taking his messages as before (``interrupted`` is what keeps a ritual from taking them)."""
    sent = sent_by(prompt, at)
    return any(q is not prompt and not q.get("interrupt") and q.get("message_id") and q.get("sent_at")
               and channel.same_chats(q, prompt) and sent < _aware(q["sent_at"])
               and (at is None or _aware(q["sent_at"]) <= at) for q in data["prompts"])


def interrupted(data: dict, prompt: dict, at: datetime | None = None) -> bool:
    """Whether a session's interrupt was sent in the chat after ``prompt`` (and, with ``at``, by then). An interrupt
    is answered only by replying to it, so it takes no message itself; but it is the newest thing in the chat, and a
    typed answer to it must not be filed as the answer to an older ritual that is still visible."""
    sent = sent_by(prompt, at)
    return any(q.get("interrupt") and q.get("message_id") and q.get("sent_at") and channel.same_chats(q, prompt)
               and sent < _aware(q["sent_at"]) and (at is None or _aware(q["sent_at"]) <= at) for q in data["prompts"])


def open_prompts(data: dict, cfg: Config, now: datetime) -> list[dict]:
    """The prompts still taking a reply: sent, inside their window, and either unanswered and not folded (a practice's
    prompt) or a program phase that is the open phase and the newest prompt in the chat."""
    return [
        p for p in data["prompts"]
        if p.get("message_id") and now - _aware(p["sent_at"]) < window(cfg, p)
        and ((open_phase(p) and not superseded(data, p))
             or (not p.get("program") and not p.get("collapsed_at") and not p.get("captures")))
    ]


def match(data: dict, cfg: Config, chat_id: str, reply_to: str | None, now: datetime) -> tuple[dict | None, str]:
    platform = channel.platform_at(cfg, chat_id)
    if platform is None:
        return None, ""
    if reply_to:
        p = ledger.by_message_id(data, chat_id, reply_to, platform)
        if p:
            return p, "direct-reply"
        if ledger.analysis_by_message_id(data, reply_to):
            # a reply to her day reflection or week review answers no prompt, even one open now (the reflection
            # lands at the end of the journal day, before the morning prompt): the conversation writer files it as a
            # reply to that analysis (``conversations.analysis_answered``)
            return None, ""
        if ledger.note_by_message_id(data, reply_to, chat_id):
            # a reply to her margin note answers no prompt: its words go into the note's thread (``inbound``, the
            # sweep), and a recording or picture in reply to it goes to the conversation writer, as above
            return None, ""
    # (an open program phase keeps taking his typed messages beneath an interrupt: it is open on purpose and takes
    # every message, which an interrupt, answered only by replying to it, does not change; a prompt sent in another
    # chat, before the channel moved, takes nothing typed here)
    visible = [p for p in open_prompts(data, cfg, now)
               if channel.same_chat(cfg, p) and (p.get("program") or not interrupted(data, p))]
    if visible:
        return max(visible, key=lambda p: p["sent_at"]), "next-message"
    return None, ""


def _engine_entry_of(path, kind: str) -> bool:
    """The file is an entry the engine wrote for practice ``kind`` (its front matter says so), not his own."""
    fm = entries.front_matter_of(path)
    return fm.get("type") == entries.ENGINE_TYPE and kind in (fm.get("practice"), fm.get("kind"))


def _same_session(a: dict, b: dict) -> bool:
    return bool(a.get("run")) and a.get("run") == b.get("run") and a.get("session") == b.get("session")


def entry_stem(cfg: Config, prompt: dict, data: dict | None = None) -> str:
    """The stem of the entry a prompt's replies go into (``data``: the ledger, to see other prompts' entries).

    Once the prompt has an entry, that one. Before its first reply, its own stem (``<date>-<id>``, ``-<n>`` for a
    later slot) unless a file is already there that is not this practice's engine entry (a hand-written
    ``2026-10-14-thoughts.md`` beside a practice ``thoughts``, another practice's entry) or that another prompt
    writes to: then the first free ``<date>-<id>-<n>`` past the practice's slot numbers, so it never takes a later
    slot's name, as ``new_note_prompt`` finds the next free note. His file is never written to. A /j note's stem was
    chosen free when it was made."""
    if prompt.get("entry_path"):  # the file its replies are in, whatever a later re-send wrote into ``stem``
        return Path(prompt["entry_path"]).stem
    for q in (data or {}).get("prompts", []):  # a session's phases share the entry its first answer went into
        if q is not prompt and q.get("entry_path") and _same_session(q, prompt):
            return Path(q["entry_path"]).stem
    stem = prompt.get("stem") or entries.stem_for(prompt["local_date"], prompt["kind"])
    if prompt.get("captures") or prompt["kind"] in entries.FREEFORM_IDS:
        return stem
    others = [p for p in (data or {}).get("prompts", []) if p is not prompt and p.get("id") != prompt.get("id")
              and not _same_session(p, prompt)]  # a session's phases share its entry
    taken = {p.get("stem") for p in others} | {Path(p["entry_path"]).stem for p in others if p.get("entry_path")}
    path = entries.entry_path(cfg.root, stem)
    if stem not in taken and (not path.exists() or _engine_entry_of(path, prompt["kind"])):
        return stem
    n = max(len(library.for_prompt(cfg, prompt).schedule), 1) + 1
    while True:
        fresh = entries.stem_for(prompt["local_date"], prompt["kind"], n)
        if fresh not in taken and not entries.entry_path(cfg.root, fresh).exists():
            return fresh
        n += 1


def record(cfg: Config, prompt: dict, rule: str, text: str, now: datetime,
           source: str = "text", platform_message_id: str | None = None, audio: str | None = None,
           meta: dict | None = None, via: str | None = None, transcript: str | None = None,
           data: dict | None = None, client_id: str | None = None, images: list[str] | None = None,
           describe: bool = False, times: Sequence[str] = ()) -> dict:
    """Write the reply into the journal and note it on the ledger prompt (caller holds the lock; ``data`` is
    the ledger it holds, so a first reply's entry never takes another prompt's file: ``entry_stem``).

    ``now`` is when the message was sent (the heading's time); ``via`` marks captures made by the
    sweep; ``transcript: "pending"`` asks the tick to transcribe the kept audio file.

    ``images``: the pictures kept with the message (``images.keep``), embedded in the block above his caption (the
    ``text``); ``describe`` asks the tick for the companion's one-line description of each (``images.describe``).
    ``times``: when each paragraph was begun, already checked (``actions.paragraph_times``): words from a face only.
    """
    refuse_off_record(cfg, text)  # (before anything changes: the record, the entry, the ledger)
    local_now = now.astimezone(cfg.tz)
    prompt["stem"] = entry_stem(cfg, prompt, data)
    # the practice titles a new entry and gives it its bank; for_prompt never raises, so a broken definition can
    # cost the bank in the file, never the capture
    practice = None if prompt["kind"] in entries.FREEFORM_IDS else library.for_prompt(cfg, prompt)
    written: dict = {}
    path = write_words(cfg, prompt, text, local_now, source, audio, meta, practice, images or (), written, times)
    prompt.setdefault("captures", []).append({
        "at": now.isoformat(),
        "rule": rule,
        "source": source,
        "platform_message_id": platform_message_id,
        **({"audio": audio} if audio else {}),
        **({"images": list(images)} if images else {}),
        **({"describe": "pending"} if images and describe else {}),
        **({"meta": meta} if meta else {}),
        **({"via": via} if via else {}),
        **({"client_id": client_id} if client_id else {}),
        **({"transcript": transcript} if transcript else {}),
        # the block's own key (MARGIN-FORMAT): what a later step maps this message to, for a note on its block
        **({"block_key": written["block_key"]} if written.get("block_key") else {}),
    })
    prompt["entry_path"] = str(path)
    prompt["needs_edit"] = True
    return {"prompt": dict(prompt), "path": str(path), "rule": rule}


def write_words(cfg: Config, prompt: dict, text: str, at: datetime, source: str, audio: str | None = None,
                meta: dict | None = None, practice=None, images: Sequence[str] = (),
                written: dict | None = None, times: Sequence[str] = ()) -> Path:
    """The one caller of ``entries.record_reply``, the function that writes his words into an entry
    (``test_off_record_floor`` holds that): ``refuse_off_record`` first, so the floor holds for ``record`` and for
    ``add_web_block``'s block into an entry with no ledger prompt alike. ``at`` is local time; ``written`` is filled
    with the new block's key (``entries.record_reply``); ``times``, already checked (``actions.paragraph_times``), go
    on the line under that key in the same write."""
    refuse_off_record(cfg, text)
    return entries.record_reply(cfg.root, prompt, text, at, source, audio, cfg.names, meta, practice, images,
                                written, times)


def write_meta(cfg: Config, path: Path, changes: dict[str, str | None]) -> None:
    """The one caller of ``entries.set_meta``, which writes his front-matter fields (``mood``, ``people``: labels he
    types on a face; ``starred``) and takes no config: ``refuse_off_record`` first, on each value and on each item of
    a ``[a, b]`` list (an item holds no comma: ``writes.MOOD_ITEM``), so a label that starts with the opt-out command
    is never written (review of #78)."""
    import json
    for value in changes.values():
        if value is None:
            continue
        refuse_off_record(cfg, value)
        if value.startswith("[") and value.endswith("]"):
            for item in value[1:-1].split(","):
                item = item.strip()
                if item.startswith('"'):
                    try:
                        item = json.loads(item)
                    except ValueError:
                        pass
                refuse_off_record(cfg, str(item))
    entries.set_meta(path, changes)


def write_margin_reply(cfg: Config, path: Path, note_id: str, text: str, at: datetime, *, via: str = "web",
                       client_id: str | None = None, message_id: str | None = None, pid: str | None = None,
                       data: dict | None = None) -> dict:
    """The one writer of his replies in a margin note's thread (MARGIN-WEB, MARGIN-CHAT): his words appended at the
    end of note ``note_id``'s thread in the entry at ``path``, under a ``his:`` key line (the only text the margin
    reads as his), in one write under the ledger lock. Nothing else in the file changes (``margin.with_reply`` reads
    the result back and refuses otherwise). The floor, as under every writer of his words: ``refuse_off_record``
    first; then the margin's own refusals (``margin.Unchanged``): an engine marker line, and a line starting ``## ``
    (it would end her annotations section, and with it the margin; refused, not rewritten, since his words are written
    as he wrote them). ``at``: when he wrote it. ``client_id``: the face's id for this draft, the same on a retry: the
    reply's key is made from it, and a reply of these words already keyed from it in this thread is the one returned,
    with ``duplicate: True``, and nothing is written (``margin.replied``). Returns ``{key, mtime}`` (``key`` the
    thread block's, ``his:<via>-…``).

    ``message_id`` (MARGIN-CHAT): his chat message replying to the note's message. The block is keyed by it
    (``his:<message id>``, as the conversation keys his messages), so the hook and the sweep never write it twice: a
    file that already holds that key line anywhere is left as it is (``duplicate: True``). The message is noted on
    prompt ``pid``'s record of the note (``ledger.margin_sends``: ``replies``), in the same lock, so the conversation
    writer files it (and her answer to it) with the note. ``data``: the ledger, when the caller holds its lock (the
    sweep); otherwise it is taken here."""
    refuse_off_record(cfg, text)
    text = (text or "").strip("\n").rstrip()
    if not text.strip():
        raise margin.Unchanged("empty", "a reply needs words: nothing was saved")
    if entries.ENGINE_MARK.search(text):
        raise margin.Unchanged("reserved-line", "a line shaped like `%% journal … %%` is the engine's own marker: "
                                                "nothing was saved")
    if margin.HEADING_LINE.search(text):
        raise margin.Unchanged("heading-line", "a line starting `## ` would end the annotations section in the file "
                                               "(write it as `### `, or without the hashes): nothing was saved")
    if message_id is not None and not CHAT_KEY.fullmatch(str(message_id)):
        raise margin.Unchanged("ambiguous-text", "a chat message id that cannot key a block: nothing was saved")
    with (contextlib.nullcontext(data) if data is not None else ledger.locked(cfg.ledger_path)) as held:
        body = path.read_text(encoding="utf-8")
        if message_id is not None:
            key = str(message_id)
            mark = entries.block_mark("his", key)
            if re.search(rf"^{re.escape(mark)}[ \t]*$", body, re.M):   # written already (the hook, then the sweep)
                if margin.in_thread(body, note_id, f"his:{key}"):
                    _note_reply_filed(held, pid, note_id, key)
                return {"key": f"his:{key}", "mtime": path.stat().st_mtime, "duplicate": True}
        elif client_id:
            again = margin.replied(body, note_id, text, client_id, via)
            if again is not None:
                return {"key": f"his:{again}", "mtime": path.stat().st_mtime, "duplicate": True}
        local = at.astimezone(cfg.tz)
        if message_id is None:
            key = margin.reply_key(body, note_id, local, text, via, client_id)
        new = margin.with_reply(body, note_id, margin.reply_block(key, local, text, path.stem[:10]), text)
        entries.write_file(path, new)
        if message_id is not None:
            _note_reply_filed(held, pid, note_id, key)
        return {"key": f"his:{key}", "mtime": path.stat().st_mtime}


def in_root_path(cfg: Config, path: str | None) -> Path | None:
    """The entry a recorded path names, read in the journal root (entries are flat there: a moved journal or a
    copied ledger names the same file), when it is there; else None."""
    if not path:
        return None
    found = Path(cfg.root) / Path(path).name
    return found if found.is_file() else None


# a chat message id that can key a block (``his:<id>``): one token, never ``%`` (it would end the key line)
CHAT_KEY = re.compile(r"[^\s%]+")


def _note_reply_filed(data: dict, pid: str | None, note_id: str, message_id: str) -> None:
    """Note his chat message ``message_id`` on prompt ``pid``'s record of note ``note_id`` (``replies``)."""
    q = ledger.find(data, pid) if pid else None
    rec = ((q or {}).get("margin_sends") or {}).get(note_id)
    if isinstance(rec, dict):
        replies = rec.setdefault("replies", [])
        if message_id not in [str(x) for x in replies]:
            replies.append(message_id)


def write_margin_state(cfg: Config, path: Path, note_id: str, state: str, now: datetime,
                       was: str | None = None) -> dict:
    """Resolve, Dismiss or open again note ``note_id`` of the entry at ``path``: only its key line and its callout's
    title line change (``margin.with_state``), never her words or his, in one write under the ledger lock. ``was``:
    the state he was looking at; a note in another state now is ``margin.Unchanged("changed")``, nothing written. A
    note already in ``state`` is left as it is. Returns ``{state, closed, mtime}``."""
    with ledger.locked(cfg.ledger_path):
        body = path.read_text(encoding="utf-8")
        note = next((n for n in margin.notes(body) if n.id == note_id), None)
        if note is None:
            raise margin.Unchanged("no-such-note", "no margin note of that name in this entry (reload the entry)")
        if was is not None and note.state != was:
            raise margin.Unchanged("changed", f"this note is {note.state} now; reload the entry")
        if note.state != state:
            closed = now.astimezone(cfg.tz).isoformat(timespec="seconds") if state != "open" else None
            body = margin.with_state(body, note_id, state, closed)
            entries.write_file(path, body)
            note = next(n for n in margin.notes(body) if n.id == note_id)
        return {"state": note.state, "closed": note.closed, "mtime": path.stat().st_mtime}


def capture(cfg: Config, chat_id: str, reply_to: str | None, text: str, now: datetime,
            source: str = "text", platform_message_id: str | None = None) -> dict | None:
    """Save the message if it is a journal reply. Returns capture info or None."""
    if not text or not text.strip() or text.lstrip().startswith("/"):
        return None
    with ledger.locked(cfg.ledger_path) as data:
        done = ledger.capture_of(data, platform_message_id)
        if done:  # already captured (by the sweep, or a redelivered update): never twice
            return {**planned_info(cfg, done[0]), "rule": done[1].get("rule", ""), "duplicate": True}
        prompt, rule = match(data, cfg, chat_id, reply_to, now)
        if not prompt:
            return None
        return record(cfg, prompt, rule, text, now, source, platform_message_id, data=data)


def capture_to(cfg: Config, pid: str, rule: str, text: str, now: datetime,
               source: str, platform_message_id: str | None = None, audio: str | None = None,
               meta: dict | None = None, transcript: str | None = None, images: list[str] | None = None,
               describe: bool = False) -> dict | None:
    """Save into a known prompt (voice notes: matched at arrival, written after transcription; photos: matched
    and written at arrival, with the pictures kept beside the entry)."""
    with ledger.locked(cfg.ledger_path) as data:
        prompt = ledger.find(data, pid)
        if not prompt or ledger.capture_of(data, platform_message_id):
            return None
        info = record(cfg, prompt, rule, text, now, source, platform_message_id, audio, meta,
                      transcript=transcript, data=data, images=images, describe=describe)
        if prompt.get("kind") == "j":
            prompt["needs_edit"] = False  # nothing to fold in Telegram
        return info


# ── the web app's writes (``journal serve``): the same entries, the same ledger lock ─────────────────────────────

WEB_RULE = "web"   # the capture rule of a reply written from the web app to a practice's open prompt
def by_face(c: dict | None) -> bool:
    """A capture of words saved on a face (the web app, the CLI, MCP: its ``via``), not of a chat message. Rules 9 and
    10 of OPEN-PROMPTS set these apart; a chat capture without a platform message id, or one the sweep or the
    conversation writer made, is not one."""
    via = c.get("via") if isinstance(c, dict) else None
    return isinstance(via, str) and via in entries.FACES  # (a damaged record never raises)


WEB_VIA = "web"    # ``captures[].via``: where the web app's captures came from, whatever their source
MCP_VIA = "mcp"    # the same for ``journal mcp`` (an MCP client): rule, source and via all say ``mcp``


def block_key(key_of: Callable[[Path], str | None] | None, path: Path) -> str | None:
    """The key ``key_of`` gives the block just written to ``path`` (None without one, or when it cannot say: the
    words are already in the file, and a key only labels them)."""
    if key_of is None:
        return None
    try:
        return key_of(path)
    except Exception:  # noqa: BLE001
        return None


def _web_record(cfg: Config, data: dict, prompt: dict, rule: str, text: str, now: datetime, client_id: str | None,
                media: str | None, ext: str, meta: dict | None,
                key_of: Callable[[Path], str | None] | None = None, via: str = WEB_VIA,
                times: Sequence[str] = ()) -> dict:
    """Write one web reply into ``prompt``'s entry (caller holds the ledger lock). An audio file is kept beside
    the entry exactly as the Telegram path keeps one, and waits for the tick's transcript when a backend exists; the
    caption, if any, stays as he wrote it. ``via`` names the face that wrote it (``web``, or ``mcp``): it is the
    capture's ``via`` and, for typed words, its ``source`` (the entry's heading says ``text`` for both)."""
    kept = None
    if media:
        kept = jaudio.keep(cfg, media, str(entries.entry_path(cfg.root, entry_stem(cfg, prompt, data))), ext)
    pending = bool(kept) and jaudio.transcription_enabled(cfg)
    words = text.strip() or ((jaudio.TRANSCRIBING if pending else jaudio.NOT_TRANSCRIBED) if kept else "")
    try:
        # the client id is its own field, never ``platform_message_id``: that is a Telegram message id, and the
        # tick's annotation reply threads under it
        info = record(cfg, prompt, rule, words, now, "audio" if kept else via, None, kept, meta, via=via,
                      transcript="pending" if pending else None, data=data, client_id=client_id,
                      times=() if kept else times)
    except BaseException:
        if kept:  # nothing references the copy
            Path(cfg.root, kept).unlink(missing_ok=True)
        raise
    if prompt.get("kind") in entries.FREEFORM_IDS or not prompt.get("message_id"):
        prompt["needs_edit"] = False  # no Telegram message to fold
    if key_of is not None:   # still under the lock: the key of the block written now, kept for a retry to return
        key = block_key(key_of, Path(info["path"]))
        if key:
            prompt["captures"][-1]["block"] = info["block"] = key
    return info


def capture_web(cfg: Config, practice: str | None, text: str, now: datetime, *, media: str | None = None,
                ext: str = ".ogg", meta: dict | None = None, client_id: str | None = None,
                at: datetime | None = None, via: str = WEB_VIA) -> dict:
    """A reply written in the web app: into the open prompt of ``practice`` when it has one (rule ``web``; the
    Telegram prompt then folds to "answered"), else a /j note of its own (rule ``/j``). ``client_id`` makes a retry
    harmless: a second request with the same id returns the first one's result (``duplicate``). Returns what
    ``record`` does: ``{prompt, path, rule}``.

    ``now`` is the server's clock: it decides which prompt is open. ``at`` (default ``now``) is only the time the
    heading carries, so a note he backdates cannot answer a prompt that was sent after the moment he gives: that
    is a /j note of its own, stamped ``at``.

    ``via``: the face writing (``web``; ``mcp`` for ``journal mcp``). A reply to an open prompt then has that rule
    (``web`` / ``mcp``), and the capture that source and via; nothing else differs."""
    at = at or now
    with ledger.locked(cfg.ledger_path) as data:
        done = ledger.capture_of_client(data, client_id)
        if done:
            return {**planned_info(cfg, done[0]), "rule": done[1].get("rule", ""), "duplicate": True}
        found = [p for p in open_prompts(data, cfg, now) if p.get("kind") == practice and at >= _aware(p["sent_at"])
                 ] if practice else []
        if found:
            prompt, rule = max(found, key=lambda p: p["sent_at"]), via   # WEB_RULE for the web app
        else:
            prompt, rule = new_note_prompt(data, cfg, at), "/j"
        return _web_record(cfg, data, prompt, rule, text, at, client_id, media, ext, meta, via=via)


def prompt_of_entry(data: dict, stem: str) -> dict | None:
    """The ledger prompt whose replies are in entry ``stem`` (None once the ledger has pruned it, or when the
    companion started the entry)."""
    for p in data["prompts"]:
        if p.get("captures") and (Path(p["entry_path"]).stem if p.get("entry_path") else p.get("stem")) == stem:
            return p
    return None


WEB_BLOCK_KEEP = timedelta(days=3)   # how long a retried block on an entry with no ledger prompt is remembered


class PhaseClosed(Exception):
    """The program phase a web block was meant for is not the run's open phase (any more)."""


def add_web_block(cfg: Config, stem: str, text: str, now: datetime, *, media: str | None = None, ext: str = ".ogg",
                  meta: dict | None = None, client_id: str | None = None, phase_prompt: str | None = None,
                  interrupt_prompt: str | None = None, key_of: Callable[[Path], str | None] | None = None,
                  via: str = WEB_VIA, times: Sequence[str] = ()) -> dict:
    """Append a block of his words to the engine entry ``stem`` (the caller has checked it is the engine's own
    file). Through the entry's ledger prompt when it still has one, so the tick sees the reply (annotations wait on
    the first one); otherwise straight into the file. Nothing already in the file is touched. A repeated
    ``client_id`` returns the first result on either path (an entry with no prompt remembers it for a few days in
    the ledger's ``web_blocks``). Returns ``{path, rule, key?}``.

    ``phase_prompt``: the ledger id of a program phase prompt. The block is that phase's answer, keyed like a
    Telegram answer (``%% journal phase:N %%``), and is written only while the phase is still the run's open phase
    (checked here under the ledger lock, where ``programs`` closes it; the caller has checked ``stem`` is the run's
    session entry, and the answer goes where ``entry_stem`` says); otherwise
    ``PhaseClosed`` and nothing is written. Moving the run on is the caller's: the settle or ``/next``.

    ``interrupt_prompt``: the ledger id of a session's interrupt that has opened (``programs._open_interrupts``, at
    its time, delivered to the chat or not). The block is his answer to it, keyed ``%% journal interrupt:N %%`` as a
    reply to it in the chat is; it moves nothing. ``PhaseClosed`` when it has not opened.

    ``key_of(path)`` names the block just written (the web document's key for it); it is called under the lock and
    its answer kept with the capture, so a retry returns the first block's key even after others were added.

    ``via``: the face writing (``web``; ``cli`` for ``journal write --entry``), the block's rule, source and via.

    ``times``: when each paragraph was begun (``actions.paragraph_times``), kept with the block; an answer to a
    program's phase or interrupt keeps none (``entries.record_reply``)."""
    with ledger.locked(cfg.ledger_path) as data:
        done = ledger.capture_of_client(data, client_id)
        if done:
            return {**planned_info(cfg, done[0]), "rule": done[1].get("rule", ""), "duplicate": True,
                    "block": done[1].get("block")}
        seen = data.setdefault("web_blocks", {})
        for cid in [k for k, v in seen.items() if _stale(v)]:
            del seen[cid]
        if client_id and client_id in seen:
            return {"path": str(entries.entry_path(cfg.root, seen[client_id]["stem"])), "rule": via,
                    "untracked": True, "duplicate": True, "block": seen[client_id].get("block")}
        if phase_prompt is not None:
            prompt = ledger.find(data, phase_prompt)
            # (open: in the chat, or current on the faces while its message waits to be sent again, ``face_open``)
            if prompt is None or not (open_phase(prompt) or prompt.get("face_open")):
                raise PhaseClosed(phase_prompt)
            return _web_record(cfg, data, prompt, via, text, now, client_id, media, ext, meta, key_of, via=via)
        if interrupt_prompt is not None:
            prompt = ledger.find(data, interrupt_prompt)
            if prompt is None or not prompt.get("interrupt"):
                raise PhaseClosed(interrupt_prompt)
            return _web_record(cfg, data, prompt, via, text, now, client_id, media, ext, meta, key_of, via=via)
        prompt = prompt_of_entry(data, stem)
        if prompt is not None:
            return _web_record(cfg, data, prompt, via, text, now, client_id, media, ext, meta, key_of, via=via,
                               times=times)
        path = entries.entry_path(cfg.root, stem)
        refuse_off_record(cfg, text)  # (before the recording is kept)
        kept = jaudio.keep(cfg, media, str(path), ext) if media else None
        # no ledger prompt, so no capture for the tick to find: an audio file here is kept but not transcribed
        words = text.strip() or (jaudio.NOT_TRANSCRIBED if kept else "")
        try:
            write_words(cfg, {"stem": stem}, words, now.astimezone(cfg.tz), "audio" if kept else via, kept, meta,
                        times=() if kept else times)
        except BaseException:
            if kept:
                Path(cfg.root, kept).unlink(missing_ok=True)
            raise
        key = block_key(key_of, path)
        if client_id:
            seen[client_id] = {"stem": stem, "at": datetime.now(timezone.utc).isoformat(), **({"block": key} if key else {})}
        return {"path": str(path), "rule": via, "untracked": True, **({"block": key} if key else {})}


def client_seen(data: dict, client_id: str, blocks: bool = True) -> bool:
    """Whether a web request with this ``client_id`` is already written and still remembered: a capture, or (with
    ``blocks``, for the route that dedupes against it) a block on an entry with no ledger prompt that
    ``web_blocks`` has not yet let go of (``WEB_BLOCK_KEEP``)."""
    if ledger.capture_of_client(data, client_id):
        return True
    if not blocks:
        return False
    rec = (data.get("web_blocks") or {}).get(client_id)
    return rec is not None and not _stale(rec)


def _stale(entry: dict) -> bool:
    try:
        return datetime.now(timezone.utc) - _aware(entry["at"]) > WEB_BLOCK_KEEP
    except (KeyError, TypeError, ValueError):
        return True


JOURNAL_COMMAND = re.compile(r"^\s*/(?:j|journal)(?:@\w+)?(?:\s+|$)", re.I)


def strip_command(text: str) -> str | None:
    """Return the text after a /j or /journal command, or None if it isn't one."""
    m = JOURNAL_COMMAND.match(text or "")
    return text[m.end():] if m else None


def new_note_prompt(data: dict, cfg: Config, now: datetime) -> dict:
    """A fresh record for one /j note: each note is its own entry file (…-j.md, …-j-2.md), dated by the journal day
    (``config.journal_day``: a note put down at 00:30 is last night's, as a prompt answered then is; issue #82)."""
    local_date = journal_day(cfg, now).isoformat()
    taken = {p.get("stem") for p in data["prompts"]}
    n, stem = 1, entries.stem_for(local_date, "j")
    while stem in taken or entries.entry_path(cfg.root, stem).exists():
        n += 1
        stem = entries.stem_for(local_date, "j", n)
    p = channel.stamp(cfg, {"id": stem, "stem": stem, "kind": "j", "local_date": local_date, "chat_id": cfg.chat_id,
                            "message_id": None, "sent_at": now.isoformat(), "opener": "", "opener_source": "/j"})
    data["prompts"].append(p)
    return p


def capture_note(cfg: Config, text: str, now: datetime, source: str = "text",
                 platform_message_id: str | None = None, audio: str | None = None) -> dict:
    with ledger.locked(cfg.ledger_path) as data:
        done = ledger.capture_of(data, platform_message_id)
        if done:
            return {**planned_info(cfg, done[0]), "rule": "/j", "duplicate": True}
        p = new_note_prompt(data, cfg, now)
        info = record(cfg, p, "/j", text, now, source, platform_message_id, audio)
        p["needs_edit"] = False  # nothing to fold in Telegram
        return info


def reserve_note(cfg: Config, now: datetime) -> dict:
    """For a /j voice note: create its record now; the transcript is written after STT."""
    with ledger.locked(cfg.ledger_path) as data:
        return dict(new_note_prompt(data, cfg, now))


def release_note(cfg: Config, pid: str) -> None:
    """Take back a note ``reserve_note`` made that nothing was written into (a captureless prompt only)."""
    with ledger.locked(cfg.ledger_path) as data:
        p = ledger.find(data, pid)
        if p is not None and not p.get("captures"):
            data["prompts"].remove(p)


def note_context(cfg: Config, info: dict) -> str:
    n = cfg.names
    who = n.user or "The user"
    # Keep the fixed ending ("Don't edit the file.]"): readers strip this note by it (context.clean_user_text).
    return (
        f"[Journal note — {who} used /j; the journal system saved this verbatim to {info['path']}. "
        f"{n.subject.capitalize()} chose to keep it, so it matters to {n.object}: read around it before you answer "
        f"(older entries, your notebook, whatever it touches), following the journal:journal-system skill, then "
        f"respond to what {n.subject} actually wrote; a short answer is fine when that's what fits. Your chat replies "
        f"are saved into the entry too. Don't edit the file.]\n\n"
    )


def opt_out(cfg: Config, text: str) -> str | None:
    """The text after the opt-out command (``conversations.opt_out_prefix``, default ``/x``), "" for the bare
    command, or None when the message doesn't start with it. Any ``/j`` in front of it changes nothing (one or several): ``/j /x …`` is
    off the record as ``/x …`` is, and a bare ``/j /x`` is a bare ``/x`` (review of #78: read after ``/j`` was
    stripped, the command was kept as the words of a note). Every reader asks this, so they all agree: the hook, the
    privacy pass, the conversation writer, the sweep, the faces and the floor (``refuse_off_record``)."""
    from .config import opt_out_prefix
    command = re.compile(rf"^\s*{re.escape(opt_out_prefix(cfg))}(?:@\w+)?(?:\s+|$)", re.I)
    text = text or ""
    m = command.match(text)
    if m:
        return text[m.end():]
    after_j = strip_command(text)
    while after_j is not None:  # every leading /j (``/j /j /x …``): the floor strips as deep as this does
        m = command.match(after_j)
        if m:
            return after_j[m.end():]
        after_j = strip_command(after_j)
    return None


def opt_out_inside(cfg: Config, text: str) -> bool:
    """Whether a later line of the message starts with the opt-out command while the message itself does not.

    Hermes merges an album's captions and a burst of messages sent within a moment into one event, joined by
    line breaks, so a ``/x`` he put on the second picture or message sits mid-text. The command is only ever read at
    the start, so the whole event is taken as off the record instead (fail closed: nothing is kept or written)."""
    if opt_out(cfg, text) is not None:
        return False
    return any(opt_out(cfg, line) is not None for line in (text or "").splitlines()[1:])


class OffRecord(ValueError):
    """Off-the-record words reached a function that writes his words; nothing was written. Every caller refuses
    them first and decides what to answer (``actions.refuse`` on the faces, ``inbound`` and the privacy pass in the
    chat); this is the floor under them, so a caller that forgot cannot write them (issue #46)."""


def refuse_off_record(cfg: Config, text: str | None) -> None:
    """Raise ``OffRecord`` when ``text`` starts with the opt-out command or has a line that does (``opt_out``,
    ``opt_out_inside``). Only the command in the text itself: whether a message falls in a ``/x`` window is the
    privacy pass's (``privacy.py``), decided by the callers."""
    if opt_out(cfg, text or "") is not None or opt_out_inside(cfg, text or ""):
        raise OffRecord("these words start with the off-the-record command, or have a line that does: "
                        "nothing was written")


OFF_RECORD_END = "it stays out of the journal.]"
OFF_RECORD = re.compile(r"\[Off the record — .*?" + re.escape(OFF_RECORD_END) + r"\s*", re.S)


def sent_opener(record: dict | None) -> str | None:
    """The opener the chat message says: ``sent_opener`` when a delivery attached to a record his words on a face
    made (the record keeps its own ``opener``, OPEN-PROMPTS rule 3), else the record's ``opener``."""
    rec = record or {}
    return rec.get("sent_opener") if "sent_opener" in rec else rec.get("opener")


def stored_opener(cfg: Config, record: dict | None, sent: bool = False) -> str | None:
    """The opener a send record holds, for a reader that shows it again (the web app, a Telegram fold), or None.
    It is her text, written by the tick's model call. The check is narrow, and is not a privacy pass: it catches a
    literal echo, an opener with a line that starts with the opt-out command or that holds the engine's
    off-the-record notice, and then withholds the whole opener. It cannot tell whether the model drew on something
    said off the record and put it in other words; what keeps that out is what the tick gives the model.
    ``sent``: the opener of the chat message (``sent_opener``), for a reader of the message (the fold)."""
    text = sent_opener(record) if sent else (record or {}).get("opener")
    if not isinstance(text, str) or not text.strip():
        return None
    if opt_out(cfg, text) is not None or opt_out_inside(cfg, text) or OFF_RECORD.search(text):
        return None
    return text


def off_record_note(cfg: Config, thread: bool = False) -> str:
    """Prefix the agent sees on an off-the-record message (``/x``); the stored row keeps it, so every reader
    can tell the message apart even without the plugin's state."""
    n = cfg.names
    who = n.user or "The user"
    what = ("this conversation is off the record until it goes quiet" if thread else
            f"{who} marked this message /x")
    return (f"[Off the record — {what}: the journal will not save it or your reply. Answer as you normally would, "
            f"but don't add any of it to the journal (no journal_add_note); {OFF_RECORD_END}\n\n")


ENTRY_ID = re.compile(r"^[a-z][a-z0-9-]*$")


def add_companion_note(cfg: Config, text: str, now: datetime, local_date: str | None = None,
                       kind: str | None = None, known_ids: Callable[[], Iterable[str]] | None = None,
                       check: Callable[[Path], None] | None = None) -> str:
    """The companion's own addition, appended under its notes heading; never touches the user's words.

    ``kind`` is any id the engine knows (``known_ids``, by default ``entries.known_ids``: the rituals plus ``j``
    and ``note``) or the id of an engine entry that already exists that day (a user practice the library has
    since lost still has its history); anything else is refused, so a misspelling never lands a note on the wrong
    day. The same ids decide which files of the day are the engine's, so an id the caller's library knows finds
    its entry even without front matter, and a hand-written file never receives her note (``entries.entry_key``).

    ``check(path)``, when given, runs under the ledger lock on the file the note is about to land in, and may
    raise ``ValueError`` to turn the note away (a face that refuses files it does not write to uses it).
    """
    if not text or not text.strip():
        raise ValueError("note text is empty")
    local_now = now.astimezone(cfg.tz)
    # (no date given: the journal day, as his notes are filed: her note at 00:30 joins last night's, issue #82)
    local_date = local_date or journal_day(cfg, now).isoformat()
    datetime.strptime(local_date, "%Y-%m-%d")  # validate
    kind = kind.strip().lower() if kind else None
    ids = tuple(dict.fromkeys((*(known_ids() if known_ids else entries.known_ids()), *entries.FREEFORM_IDS)))
    day = entries.entries_on(cfg.root, local_date, ids)
    if kind:
        if not ENTRY_ID.match(kind) or (kind not in ids and not any(entries.kind_of(p, ids) == kind for p in day)):
            raise ValueError(f"unknown kind {kind!r}")
        # "note" (the tool's word for a freeform entry) means a /j note or a companion-started one
        wanted = set(entries.FREEFORM_IDS) if kind in entries.FREEFORM_IDS else {kind}
        day = [p for p in day if entries.kind_of(p, ids) in wanted]
    # A ritual's name alone makes a file an entry, so his own 2026-10-14-evening.md can sit beside the engine's
    # -evening-2.md (where entry_stem put his reply): her note goes to the one the engine wrote.
    day = [p for p in day if entries.front_matter_of(p).get("type") == entries.ENGINE_TYPE] or day
    if day:
        path = day[-1]
    else:  # nothing that day: a companion-started note entry
        stem = entries.next_stem(cfg.root, local_date, "note")
        path = entries.entry_path(cfg.root, stem)
    with ledger.locked(cfg.ledger_path):  # every writer of entry files takes this lock (hook, tick, tools)
        if check:
            check(path)
        entries.add_companion_note(path, text, local_now, {"kind": "note", "local_date": local_date}, cfg.names)
    return str(path)


def planned_info(cfg: Config, prompt: dict, data: dict | None = None) -> dict:
    """Where a reply to ``prompt`` is (or will be) written, before it is: what a voice note is told and kept beside
    while it waits for its transcript (``data``: the ledger the prompt was matched in; see ``entry_stem``)."""
    return {"prompt": prompt, "path": str(entries.entry_path(cfg.root, entry_stem(cfg, prompt, data)))}


def note_reply_context(cfg: Config, info: dict) -> str:
    """Prefix the agent sees on his chat reply to her margin note (MARGIN-CHAT): saved, and where. Shaped like the
    reply note (``[Journal reply — …``, the path in brackets, the same ending), so the transcript reads the row as
    handled and the conversation writer finds its entry.

    His stance on her margin notes (``margin.stance``, MARGIN-STANCE) rides with it when notes are ``live`` and he has
    set one: quoted, after who she is and the skill she follows, never in their place, and inside the bracket before
    its fixed ending (``annotations are written automatically.]``), so the readers that strip the note
    (``hermes/transcript.py``) strip it too; ``config.quoted_stance`` turns a bracket of his into a round one, so his
    line cannot end the note early. With none, the note is the same byte for byte."""
    from .config import quoted_stance
    n = cfg.names
    stance = quoted_stance(cfg)
    stance = (f"{stance} Let it set your reply's stance and tone, as yourself; the skill still holds. "
              if stance else "")
    return (
        f"[Journal reply — saved verbatim by the journal system as {n.user_possessive} reply to your margin note on "
        f"an entry ({info['path']}); it is in that note's thread. Respond as {n.companion} following the "
        f"journal:journal-system skill. {stance}Do not edit the journal file; your reply to this message is saved into "
        f"the note's thread too, and annotations are written automatically.]\n\n"
    )


def context_note(cfg: Config, info: dict) -> str:
    """Prefix the agent sees, so the companion knows which prompt this answers."""
    p = info["prompt"]
    n = cfg.names
    opener = (p.get("opener") or "").strip()
    asked = f" {n.companion}'s opener for that prompt was: “{opener}”" if opener else ""
    return (
        f"[Journal reply — saved verbatim by the journal system as {n.user_possessive} answer to the "
        f"{p['kind']} journal of {p['local_date']} ({info['path']}).{asked} "
        f"Respond as {n.companion} following the journal:journal-system skill. Do not edit the journal file; "
        f"the rest of this conversation (your replies too) is saved into the entry, and "
        f"annotations are written automatically.]\n\n"
    )
