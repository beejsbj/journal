"""The chat face's margin notes (issue #31, MARGIN-CHAT): each margin note the tick writes goes to the chat once, as a
reply to the chat message that carried the block it is on, when the annotation-reply switch is on.

**Owed only while the chat takes them.** The annotate step (``tick.annotate``) asks ``owe`` for the notes it has just
written: with a chat and ``telegram.annotation_replies`` on (``on``), each gets a record on the prompt
(``ledger.margin_sends``, ``{note id: {owed_at}}``); otherwise nothing is recorded, so turning the switch on later
sends no backlog. The notes are in the entry either way (the web app shows them).

**Sent like an annotation reply** (``send_notes``, the tick's ``notes`` step, after ``reply``): oldest first; after
the entry's own annotation reply (a note waits while that is still owed); within the chat's pace (``outage.chat_room``,
shared with every message the engine sends of its own, and counted there: ``outage._sent_times``); not later than
``recovery.stale_hours`` after his newest words (``skipped: stale``); held for the catch-up letter after an outage
(``recovery.held``), and skipped once the letter went in place of the entry's reply (``skipped: letter``); with no
chat, skipped (``no chat``). A note no longer open when its turn comes (he resolved or dismissed it on the web) or gone
from the entry is not sent (``closed``, ``gone``). Unlike an annotation reply, a note waits while a bare ``/x`` window
is open or the privacy pass cannot say (fail closed): a question in his off-the-record time would invite an answer
there. Through ``chat.deliver``, mirrored into her chat session.

**Where it goes** (``target``): a reply to the chat message that carried its block (``captures[].block_key`` → the
capture's ``platform_message_id``, a chat message's, not a face's); a note on a message of his in the conversation
(``his:<id>``) to that message; otherwise (a block written on a face, a note on the entry, a block that is gone) a
reply to the entry's first captured chat message, as the annotations go (``replies._reply_target``), or a message of
its own when there is none. Its head names the block's time, so it reads on its own.

His reply to it comes back through the hook (``inbound``) or the sweep (by its quote, ``sweep.note_by_quote``) into the
note's thread (``capture.write_margin_reply``), and her answer to that through the conversation writer
(``conversations``).
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .. import channel, compose, ledger, margin, mirror, outage, recovery
from ..config import Config
from ..ports import ChannelError
from .deliver import Delivery, Mirror, deliver
from .replies import REPLY_ATTEMPTS, _newest_words, _reply_owed, _reply_target


def on(cfg: Config) -> bool:
    """Whether margin notes go to the chat: there is one, and the annotation-reply switch is on (the owner,
    2026-11-25: notes follow it)."""
    return cfg.has_channel and cfg.annotation_replies


def owe(cfg: Config, prompt: dict, note_ids, now: datetime) -> None:
    """Record notes ``note_ids`` just written into ``prompt``'s entry as owed to the chat (the caller holds the ledger
    lock; ``prompt`` is its record). Nothing when the chat does not take them (``on``)."""
    if not on(cfg):
        return
    sends = prompt.get("margin_sends")
    if not isinstance(sends, dict):
        sends = prompt["margin_sends"] = {}
    for nid in note_ids:
        sends.setdefault(nid, {"owed_at": now.isoformat()})


def _owed(r: dict) -> bool:
    return not r.get("message_id") and not r.get("skipped") and r.get("attempts", 0) < REPLY_ATTEMPTS


def _skip(cfg: Config, items: list[tuple[dict, str]], why: str, now: datetime) -> None:
    with ledger.locked(cfg.ledger_path) as data:
        for p, nid in items:
            r = ledger.margin_sends(ledger.find(data, p["id"])).get(nid)
            if r is not None and _owed(r):
                r.update(skipped=why, skipped_at=now.isoformat())


def _off_record(cfg: Config, now: datetime) -> bool:
    """A bare ``/x`` window is open, or the privacy pass cannot say (fail closed)."""
    from .. import privacy
    pv = privacy.view(cfg, now)
    return pv.closed or pv.open_at(now)


def _entry_prompts(data: dict, p: dict) -> list[dict]:
    path = p.get("entry_path")
    return [q for q in data.get("prompts") or [] if q is p or q.get("id") == p.get("id")
            or (path and q.get("entry_path") == path)]


def target(data: dict, p: dict, note: margin.Note) -> str | None:
    """The chat message a note answers (the module's docstring): its block's message, a conversation message of
    his it is on, else the entry's first captured message; None for a message of its own."""
    from .. import capture
    anchor = note.anchor or ""
    if anchor.startswith("block:"):
        key = anchor[len("block:"):]
        for q in _entry_prompts(data, p):
            for c in q.get("captures") or []:
                mid = str(c.get("platform_message_id") or "")
                if c.get("block_key") == key and mid.isdigit() and not capture.by_face(c):
                    return mid
    elif anchor.startswith("his:") and anchor[len("his:"):].isdigit():
        return anchor[len("his:"):]
    return _reply_target(p)


def on_label(body: str, note: margin.Note) -> str | None:
    """The time of the block the note is on, as its heading says it (``09:12``), or None."""
    from .. import document, margin_notes
    for b in document.blocks_of(body):
        if b.get("anchor") == note.anchor:
            return margin_notes._clock(b)
    return None


def _account(cfg: Config, p: dict, nid: str, now: datetime, text: str, to, reply_to, on: str | None, d: Delivery,
             log: list[str]) -> Mirror | None:
    """One note's send, accounted (``deliver``'s ``record``): sent, its record gets the message; not, an attempt and
    the error. What the companion is told when it was sent; nothing when the record is gone."""
    mid, error = d.message_id, None if d.error is None else str(d.error)
    with ledger.locked(cfg.ledger_path) as data:
        r = ledger.margin_sends(ledger.find(data, p["id"])).get(nid)
        if r is None:
            return None
        if mid:
            r.update(message_id=str(mid), sent_at=now.isoformat(), chat_id=str(to), reply_to=reply_to,
                     **({"on": on} if on else {}))
            channel.stamp(cfg, r)  # (its platform, off Telegram: the sweep matches a quote only in this chat)
            r.pop("error", None)
        else:
            r["attempts"] = r.get("attempts", 0) + 1
            r["error"] = (error or "")[:300]
    if not mid:
        log.append(f"{p['id']}: margin note {nid} not sent ({error})")
        return None
    log.append(f"sent margin note {nid} of {p['id']}" + (" as a reply" if reply_to else ""))
    what = (f"{cfg.names.companion}'s margin note on {Path(p.get('entry_path') or p['id']).stem}, sent at "
            f"{mirror.stamp(cfg, now)} "
            + (f"as a reply to {cfg.names.possessive} message" if reply_to else "as a message of its own"))
    return Mirror(what, text)


def send_notes(cfg: Config, now: datetime, log: list[str]) -> None:
    """Send each owed margin note to the chat (the module's docstring), oldest first, within the chat's pace."""
    data = ledger.snapshot(cfg.ledger_path)
    owed = [(p, nid) for p in data["prompts"] for nid, r in ledger.margin_sends(p).items() if _owed(r)]
    if not owed:
        return
    if not cfg.has_channel:   # (a chat removed since they were owed: never sent, also once one comes back)
        _skip(cfg, owed, "no chat", now)
        log.append(f"no chat: {len(owed)} margin note(s) skipped (in the entries)")
        return
    if not on(cfg):
        return
    letter = [(p, nid) for p, nid in owed if (p.get("annotation_reply") or {}).get("skipped") == "letter"]
    if letter:  # the catch-up letter went in place of the entry's reply: its notes are not sent one by one either
        _skip(cfg, letter, "letter", now)
        log.append(f"{len(letter)} margin note(s) not sent: the catch-up message after the outage went in their place")
    owed = [x for x in owed if x not in letter]
    held = recovery.held(cfg, now) if owed else set()
    if held & {p["id"] for p, _ in owed}:
        n = sum(1 for p, _ in owed if p["id"] in held)
        log.append(f"{n} margin note(s) wait for the catch-up message after the outage")
        owed = [(p, nid) for p, nid in owed if p["id"] not in held]
    owed = [(p, nid) for p, nid in owed if not _reply_owed(p)]   # the entry's annotations go first
    if not owed:
        return
    if _off_record(cfg, now):
        log.append(f"{len(owed)} margin note(s) wait: the chat is off the record (a bare /x window is open) or the "
                   "privacy pass cannot say")
        return
    sends = {(p["id"], nid): ledger.margin_sends(p)[nid] for p, nid in owed}
    owed.sort(key=lambda x: (_newest_words(x[0]) or now, sends[(x[0]["id"], x[1])].get("owed_at") or ""))
    room, waiting, chat = outage.chat_room(cfg, now), 0, None
    for p, nid in owed:
        newest = _newest_words(p)
        if newest is not None and now - newest > outage.stale_after(cfg):
            _skip(cfg, [(p, nid)], "stale", now)
            log.append(f"{p['id']}: margin note {nid} not sent: stale (the note is in the entry)")
            continue
        if room <= 0:
            waiting += 1
            continue
        path = Path(p.get("entry_path") or "")
        body = path.read_text(encoding="utf-8") if path.is_file() else ""
        note = next((n for n in margin.notes(body) if n.id == nid), None)
        if note is None or note.state != "open":
            why = "gone" if note is None else "closed"
            _skip(cfg, [(p, nid)], why, now)
            log.append(f"{p['id']}: margin note {nid} not sent: {why}")
            continue
        here = channel.same_chat(cfg, p)  # (a prompt made before the channel moved: no reply into the old chat)
        to = (p.get("chat_id") or cfg.chat_id) if here else cfg.chat_id
        reply_to = target(data, p, note) if here else None
        label = on_label(body, note)
        html = compose.note_html(note.text, cfg.names, label)
        d = deliver(cfg, html, log, chat=chat, to=to, reply_to=reply_to,
                    catch=(ChannelError, ValueError),  # one note's bad send never stops the others'
                    record=lambda d, p=p, nid=nid, text=note.text, to=to, reply_to=reply_to, label=label:
                    _account(cfg, p, nid, now, text, to, reply_to, label, d, log))
        chat = d.chat if d.chat is not None else chat
        if d.told is not None:
            room -= 1
    if waiting:
        log.append(outage.pace_note(cfg, waiting, "margin note" + ("" if waiting == 1 else "s")))
