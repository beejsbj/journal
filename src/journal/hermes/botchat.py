"""The journal's chat as the companion's own Bot Chat in Hermes (``channel.platform: bot_chat``; DECISIONS.md, BOT-CHAT).

A Bot Chat is one ordinary Hermes session, titled exactly ``Bot Chat``, that the Hermes apps open as the bot's
conversation. It is no gateway platform, so three things differ from every other channel, and all three live here:

* **Which rows are the chat's** (``where``). There is no chat id to match: the chat is every session on the route of
  the one titled ``Bot Chat`` (a compaction may continue it in a child session, on the same route). ``channel.chat_id``
  is a constant (``config.BOT_CHAT_ID``), so the ledger's records name the chat however often Hermes remakes it, and
  the routes it had before are remembered (``routes``) so nothing said just before is missed.
* **Whose words they are** (``foreign``). Other bots and scheduled jobs write into the same chat, as user rows. A row
  Hermes typed as a notification, or that opens with the stamp of a bot's message or of a job's output, is nobody's
  reply to the journal: it is read as a platform row, never as his words. A tool that writes there as him without a
  stamp cannot be told from him.
* **How a message gets in** (``send``) **and is seen** (``arrive``). Hermes delivers into a Bot Chat as a turn of the
  bot's, so the journal's text goes in framed as the journal's own (``mirror.PREFIX``: every reader already knows such
  a row is not his) and the companion posts it. No ``pre_gateway_dispatch`` fires here, so his message is handled when
  its turn starts, by the same ``inbound.receive``; what that would have written in front of his words reaches the
  companion as the turn's context instead. A message that hook never saw is the sweep's, as on any channel.
"""
from __future__ import annotations

import json
import logging
import time
import uuid
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

from .. import capture, conversations, inbound, mirror, privacy
from ..config import BOT_CHAT, BOT_CHAT_TITLE
from ..ports import Row
from . import runtime

log = logging.getLogger("journal.hermes")
# The stamp Hermes puts on another bot's message (tools/message_agent_tool.py) and on a job's output delivered into a
# Bot Chat (cron/scheduler_delivery.py ``bot_chat_message``); an agent's script writes the first one too.
_FOREIGN = ("Message from 🤖", '[Cronjob "')
QUEUED = timedelta(seconds=20)  # a turn that starts this soon after her last one may have waited behind it
LOOK_BACK = 1000  # first read for those turns: a long one of hers has many
SEND_SECONDS = 60  # after this long, the outcome is settled rather than asked for again
_BOT_ID = "bot:"  # the message id of a delivery Hermes admitted for a bot or a job
FRAME = (mirror.PREFIX + "this is the journal, not him. Post the message below to him in this chat exactly as it is "
         "written, whole, with nothing added before or after it. Don't answer it and don't use a tool.]")


ROUTES = "bot-chat-routes.json"  # the state file: the routes that were the Bot Chat, and the last row of each


def where(alias: str) -> str:
    """The SQL that picks the Bot Chat's sessions as it is now (``sessions`` as ``alias``); takes no arguments. Only a
    local route: a Bot Chat handed off to a platform is that platform's chat."""
    return (f"{alias}.session_key in (select t.session_key from sessions t where t.title = '{BOT_CHAT_TITLE}' "
            "and t.session_key like '%:local:%')")


TELEGRAM = "telegram:"  # a scope's entry for his Telegram chat beside this one (``channel.telegram``): this and its id


def scope(alias: str, rows: str, past) -> tuple[str, list]:
    """``where``, and what was said in the Bot Chats before it (``past``: ``routes``), up to the row each ended at
    (``rows``: ``messages``' alias): Hermes starts a new one when the old is archived or renamed, and words in the old
    one may not have been saved yet. And his Telegram chat, when it is journaled beside this one."""
    sql, args = [where(alias)], []
    for key, upto in past or ():
        if upto is None:
            sql.append(f"({alias}.source = 'telegram' and {alias}.chat_id = ?)")
            args.append(key.removeprefix(TELEGRAM))
            continue
        sql.append(f"({alias}.session_key = ? and {rows}.rowid <= ?)")
        args += [key, int(upto)]
    return f"({' or '.join(sql)})", args


def beside(alias: str) -> str:
    """The SQL that names the chat a session is, for ``Row.meta["chat"]``: his Telegram chat, or "" for the Bot Chat."""
    return f"case when {alias}.source = 'telegram' then 'telegram' else '' end"


def _here(rows: list[Row]) -> list[Row]:
    """The Bot Chat's own rows, without his Telegram chat's."""
    return [r for r in rows if not r.meta.get("chat")]


def routes(cfg, db) -> tuple:
    """The routes that were the Bot Chat before this one, as ``(session key, last row)``: kept in the state dir, and
    brought up to date whenever the chat is read (every tick). A chat renamed or archived ends at the next read, so a
    word or two typed in it before that is still read as the Bot Chat's."""
    from . import transcript
    path = cfg.state_dir / ROUTES
    try:
        kept = [(str(k), None if n is None else int(n)) for k, n in json.loads(path.read_text(encoding="utf-8"))]
    except (OSError, ValueError, TypeError):
        kept = []
    now, top = transcript.bot_chat_route(db)
    said = [(k, top if n is None else n) for k, n in kept if k != now][-8:] + ([(now, None)] if now else [])
    if top is not None and said != kept:  # (None: the store could not be read, which says nothing of the chat)
        kept = said
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(f".{ROUTES}.{uuid.uuid4().hex}")
            tmp.write_text(json.dumps(kept), encoding="utf-8")
            tmp.replace(path)
        except OSError:
            log.exception("journal: could not keep which sessions were the Bot Chat")
    return tuple((k, n) for k, n in kept if n is not None)


def _idle(previous: Row, at) -> bool:
    """A gap after her answer too long for a message to have waited behind it."""
    return previous.role == "assistant" and at - previous.at > QUEUED


def once(rows: list[Row]) -> list[Row]:
    """Rows with a retried message read once: the app retires his last message (a rewind) and stores the same words
    again with an id of their own, a copy as a compaction's is. Keep the earliest possible arrival of a queued
    message too: the same chain of turns as ``_waited``, walked forward for the privacy pass even if the hook missed it."""
    lasts, out = {}, []
    previous = since = None
    for r in rows:
        if not r.meta.get("chat"):  # Telegram has its own arrival times and cannot break a Bot Chat turn
            if previous is None or (r.role == "user" and _idle(previous, r.at)):
                since = r.at
            elif r.role == "user" and since < r.at:
                r = replace(r, meta={**r.meta, "queued_since": since})
            previous = r
        if r.role == "user" and r.kind == "his":
            last = lasts.get(r.meta.get("chat"))
            if r.copy is None and _retried(last, r.text):
                r = replace(r, copy=last.copy or last.id)
            lasts[r.meta.get("chat")] = r
        out.append(r)
    return out


def _retried(last: Row | None, text: str) -> bool:
    """Whether ``text`` is his message ``last``, which was taken back, sent again."""
    return (last is not None and bool(text.strip()) and last.text.strip() == text.strip()
            and last.meta.get("active") is False and not last.meta.get("archived"))


def foreign(text: str | None, message_id=None) -> bool:
    """A user row or turn that is no message of his, by its id or its stamp."""
    return str(message_id or "").startswith(_BOT_ID) or (text or "").lstrip().startswith(_FOREIGN)


def place(row: Row) -> Row:
    """A row of the Bot Chat as the readers should take it: another bot's message, a job's output and any typed
    notification are platform rows (``system``, a notice, no words of his). The journal's own stays a mirror. A row of
    his Telegram chat is read as it is on Telegram: no bot or job writes there as him."""
    if row.meta.get("chat") or row.role != "user" or row.kind == "mirror" or row.meta.get("steer"):
        return row
    if not (row.meta.get("notice") or foreign(row.stored, row.platform_message_id)):
        return row
    meta = {**row.meta, "notice": True, "internal": True, "loose": "", "caption": "", "frame": True, "delivery": True}
    meta.pop("images", None)
    return replace(row, kind="system", quote=None, audio_path=None, meta=meta)


def _words(message) -> tuple[str, bool]:
    """(the text of a turn's message, whether it is only text): a message with a picture is a list of parts."""
    if isinstance(message, str):
        return message, True
    parts = [p for p in message if isinstance(p, dict)] if isinstance(message, (list, tuple)) else []
    return "\n".join(str(p.get("text") or "") for p in parts if p.get("text")), False


def message_id(history) -> str | None:
    """The id his message's row will carry: Hermes gives the hook the turn's messages, his own last, before that row is
    written. (The session's ``MESSAGE_ID`` is bound for a platform's message only.)"""
    last = history[-1] if isinstance(history, (list, tuple)) and history else None
    if isinstance(last, dict) and last.get("role") == "user" and last.get("platform_message_id"):
        return str(last["platform_message_id"])
    return runtime.session_value("MESSAGE_ID")


def begin(cfg, step: bool, history, spawn, turn):
    """The ``pre_llm_call`` hook's call, for every turn: a one-shot's (``step``) and any other channel's as it is. A
    failure costs the capture (the sweep has the row), never privacy: the turn is then marked off the record."""
    last = history[-1] if isinstance(history, (list, tuple)) and history else None
    kind = last.get("display_kind") if isinstance(last, dict) else None
    if step or cfg.platform != BOT_CHAT or kind not in (None, "", "steer"):  # (typed: another bot's, a job's, a notice)
        return turn
    try:
        return arrive(cfg, turn, message_id(history), spawn=spawn)
    except Exception:
        log.exception("journal: a Bot Chat message was not handled as its turn started; the turn is marked private")
        note = capture.off_record_note(cfg)
        return replace(turn, platform=BOT_CHAT, chat_id=cfg.chat_id, user_id=None, note=note.strip(),
                       user_message=note + _words(turn.user_message)[0])


def arrive(cfg, turn, mid: str | None, *, spawn=None):
    """His message, as its turn starts. The turn comes back on the journal's channel, its text as the
    dispatch hook would have rewritten it (so the pack, the program block and the off-the-record mark are found as
    ever); its ``note`` is what was put in front of his words, for the turn's context. A turn that is not his, or not in
    the Bot Chat, comes back as it was, and is not the journal's.

    Only a plain message is saved here: one Hermes added anything to (a picture, a file's note, a quote) is left to the
    sweep, which reads the stored row with the transcript's reader. Privacy never waits for it: any message of his that
    is off the record, or that cannot be told not to be, marks its turn now."""
    from . import transcript
    text, plain = _words(turn.user_message)
    if not transcript.in_bot_chat(cfg.state_db, turn.session_id) or foreign(text, mid) or mirror.is_mirror(text):
        return turn
    if text.lstrip().startswith(transcript.NOTICES) or (plain and not text.strip()):
        return turn  # Hermes' own words (a finished process, a resumed turn): nobody's message
    said = transcript.read(text, mid)
    turn = replace(turn, platform=BOT_CHAT, chat_id=cfg.chat_id, user_id=None, user_message=text)
    private = _private(cfg, text, turn.at)
    if private is None:
        # it cannot be told now: she is told not to keep it, and what is saved is left to the sweep, which waits until
        # the privacy pass can say; one that waited behind her turns stays private, as the pass goes by its turn's start
        try:
            if mid and _waited(cfg, turn.at):
                conversations.note_off(cfg, mid, turn.at)
        except Exception:
            log.exception("journal: could not record a Bot Chat message as held off the record")
        note = capture.off_record_note(cfg)
        return replace(turn, user_message=note + text, note=note.strip())
    if text.lstrip().startswith("/") and not private and capture.strip_command(text) is None:
        return turn  # a command: Hermes ran it, or it means nothing here
    if private:  # (never handed to capture: whatever could not be told, nothing of it is saved)
        rest = capture.opt_out(cfg, text)
        try:
            bare = rest is not None and not rest.strip() and plain
            conversations.note_off(cfg, mid, turn.at, thread_start=bare)
        except Exception:  # its turn is marked all the same, and the row's own marks or the window still hold it
            log.exception("journal: could not record an off-the-record Bot Chat message")
        note = capture.off_record_note(cfg, thread=rest is None)
        return replace(turn, user_message=note + text, note=note.strip())
    if not (mid and plain and said["kind"] == "his" and said["text"].strip() == text.strip()):
        return turn
    if retold(cfg, text, mid):
        return turn  # (the sweep reads a retry once)
    out = inbound.receive(cfg, inbound.Inbound(platform=BOT_CHAT, chat_id=cfg.chat_id, at=turn.at,
                                               message_id=mid, text=text), spawn=spawn)
    if out.action != "rewrite":
        return turn
    words = next((w for w in (text, capture.strip_command(text)) if w and out.text.endswith(w)), "")
    return replace(turn, user_message=out.text, note=out.text[:len(out.text) - len(words)].strip())


def _private(cfg, text: str, at) -> bool | None:
    """Whether the message is off the record: its own ``/x``, or a window open now or, for one that waited behind her
    last turn, at any time it may have been sent (Hermes keeps no time of arrival). None when that cannot be told."""
    try:
        if capture.opt_out(cfg, text) is not None or capture.opt_out_inside(cfg, text):
            return True
        if capture.strip_command(text) is not None:
            return False
        since = min(_waited(cfg, at), default=at)
        v = privacy.covering(cfg, since, at)
        return None if v.closed else v.overlaps(since, at)
    except Exception:
        log.exception("journal: could not tell whether a Bot Chat message is off the record")
        return None


def _waited(cfg, at) -> list:
    """The times of the rows a message that starts its turn at ``at`` may have been sent between: her last turn's, when
    that ended only just now (his message then waited in the queue behind it), and those of every turn before it that
    itself followed on at once (several may have waited); none when the chat was idle."""
    chat, limit = cfg.transcript(), LOOK_BACK
    while True:
        rows = chat.tail(limit)
        until, out = at, []
        for r in reversed(_here(rows)):
            if r.at > at:
                continue
            if until is not None and _idle(r, until):
                return out
            until = r.at if r.role == "user" else None
            out.append(r.at)
        if len(rows) < limit:
            return out
        # A long turn or the other chat filled this read. Its oldest row is no proof the queue began there.
        limit *= 2


def retold(cfg, text: str, mid: str) -> bool:
    """The message is his last one, taken back and sent again: its words are in the chat already."""
    his = [r for r in _here(cfg.transcript().tail(60))
           if r.role == "user" and r.kind == "his" and r.platform_message_id != mid]
    return bool(his) and _retried(his[-1], text)


class SendError(RuntimeError):
    pass


def send(text: str) -> str:
    """Deliver ``text`` into this profile's Bot Chat through its running gateway, for the companion to post; the
    delivery's id. Runs inside Hermes (``hermes journal deliver``). Admission is what is waited for, not her turn: once
    Hermes holds the message it runs it, after whatever she is doing."""
    try:
        from hermes_constants import get_hermes_home
        from bots.live_delivery import (PreDialError, deliver_to_live_owner, find_canonical_live_owner,
                                        read_delivery_result, settle_held_delivery)
    except ImportError as e:
        raise SendError(f"this Hermes has no Bot Chat delivery the journal can use ({e})") from None
    home, key, body = Path(get_hermes_home()).resolve(), uuid.uuid4().hex, f"{FRAME}\n\n{text}"
    why, owner, receipt = "no answer", None, None
    until = time.monotonic() + SEND_SECONDS
    # The same id and words each time, so Hermes answers with the one delivery it holds; then, when no answer came
    # through, ``settle``: it either finds that delivery or writes the id off as never sent, so a second send of the
    # prompt cannot arrive beside a first one.
    for n, ask in enumerate((deliver_to_live_owner, deliver_to_live_owner, settle_held_delivery, settle_held_delivery)):
        if n:
            time.sleep(2)
        if n == 1 and time.monotonic() > until:
            continue
        try:
            owner = owner or find_canonical_live_owner(home)
            if owner is None:
                raise SendError("the profile has no sessions database, so no Bot Chat")
            receipt = ask(home, owner, body, delivery_id=key)
            break
        except SendError:
            raise
        except PreDialError as e:
            why = f"the gateway could not be reached ({type(e).__name__})"
        except Exception as e:  # noqa: BLE001 - it may hold the message or not
            why = f"{type(e).__name__}: {e}"
    if receipt is None:  # no gateway to ask: it notes a delivery on disk before it takes it
        try:
            receipt = read_delivery_result(home, key)
        except Exception as e:  # noqa: BLE001
            why = f"{type(e).__name__}: {e}"
    if receipt is None:
        raise SendError(why)
    if receipt.get("refused"):
        raise SendError(f"Hermes did not take the message ({receipt.get('error') or receipt.get('reason') or 'no reason'})")
    return key  # (any other state is a message it holds: queued, answered, or a turn of hers that failed)
