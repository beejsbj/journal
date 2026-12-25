"""The journal's chat as the companion's own Bot Chat in Hermes (``channel.platform: bot_chat``; DECISIONS.md, BOT-CHAT).

A Bot Chat is one ordinary Hermes session, titled exactly ``Bot Chat``, that the Hermes apps open as the bot's
conversation. It is no gateway platform, so three things differ from every other channel, and all three live here:

* **Which rows are the chat's** (``where``). There is no chat id to match: the chat is every session on the route of
  the one titled ``Bot Chat`` (a compaction may continue it in a child session, on the same route). ``channel.chat_id``
  is a constant (``config.BOT_CHAT_ID``), so the ledger's records name the chat however often Hermes remakes it.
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

import logging
import time
import uuid
from dataclasses import replace
from pathlib import Path

from .. import capture, conversations, inbound, mirror, privacy
from ..config import BOT_CHAT, BOT_CHAT_TITLE
from ..ports import Row
from . import runtime

log = logging.getLogger("journal.hermes")
# The stamp Hermes puts on another bot's message (tools/message_agent_tool.py) and on a job's output delivered into a
# Bot Chat (cron/scheduler_delivery.py ``bot_chat_message``); an agent's script writes the first one too.
_FOREIGN = ("Message from 🤖", '[Cronjob "')
_BOT_ID = "bot:"  # the message id of a delivery Hermes admitted for a bot or a job
FRAME = (mirror.PREFIX + "this is the journal, not him. Post the message below to him in this chat exactly as it is "
         "written, whole, with nothing added before or after it. Don't answer it and don't use a tool.]")


def where(alias: str) -> str:
    """The SQL that picks the Bot Chat's sessions (``sessions`` as ``alias``); takes no arguments."""
    return (f"{alias}.session_key in (select t.session_key from sessions t where t.title = '{BOT_CHAT_TITLE}' "
            "and t.session_key is not null)")


def foreign(text: str | None, message_id=None) -> bool:
    """A user row or turn that is no message of his, by its id or its stamp."""
    return str(message_id or "").startswith(_BOT_ID) or (text or "").lstrip().startswith(_FOREIGN)


def place(row: Row) -> Row:
    """A row of the Bot Chat as the readers should take it: another bot's message, a job's output and any typed
    notification are platform rows (``system``, a notice, no words of his). The journal's own stays a mirror."""
    if row.role != "user" or row.kind == "mirror" or row.meta.get("steer"):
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
    out = inbound.receive(cfg, inbound.Inbound(platform=BOT_CHAT, chat_id=cfg.chat_id, at=turn.at,
                                               message_id=mid, text=text), spawn=spawn)
    if out.action != "rewrite":
        return turn
    words = next((w for w in (text, capture.strip_command(text)) if w and out.text.endswith(w)), "")
    return replace(turn, user_message=out.text, note=out.text[:len(out.text) - len(words)].strip())


def _private(cfg, text: str, at) -> bool:
    """The message is off the record (its own ``/x``, or an open window); True when that cannot be told."""
    try:
        if capture.opt_out(cfg, text) is not None or capture.opt_out_inside(cfg, text):
            return True
        return capture.strip_command(text) is None and bool(privacy.window_open(cfg, at))
    except Exception:
        log.exception("journal: could not tell whether a Bot Chat message is off the record; it is taken as private")
        return True


class SendError(RuntimeError):
    pass


def send(text: str) -> str:
    """Deliver ``text`` into this profile's Bot Chat through its running gateway, for the companion to post; the
    delivery's id. Runs inside Hermes (``hermes journal deliver``). Admission is what is waited for, not her turn: once
    Hermes holds the message it runs it, after whatever she is doing."""
    try:
        from hermes_constants import get_hermes_home
        from bots.live_delivery import PreDialError, deliver_to_live_owner, find_canonical_live_owner
    except ImportError as e:
        raise SendError(f"this Hermes has no Bot Chat delivery the journal can use ({e})") from None
    home, key, body = Path(get_hermes_home()).resolve(), uuid.uuid4().hex, f"{FRAME}\n\n{text}"
    why = "no answer"
    for attempt in range(3):  # (the same id and words each time: Hermes answers with the one delivery it holds)
        if attempt:
            time.sleep(2)
        try:
            owner = find_canonical_live_owner(home)
            if owner is None:
                raise SendError("the profile has no sessions database, so no Bot Chat")
            receipt = deliver_to_live_owner(home, owner, body, delivery_id=key)
        except SendError:
            raise
        except PreDialError as e:
            why = f"the gateway could not be reached ({type(e).__name__})"
            continue
        except Exception as e:  # noqa: BLE001 - it may hold the message or not: asking again with its id says
            why = f"{type(e).__name__}: {e}"
            continue
        status = str((receipt or {}).get("status") or "")
        if status in ("failed", "cancelled", "refused"):
            raise SendError(f"Hermes did not take the message ({status}: "
                            f"{receipt.get('error') or receipt.get('reason') or 'no reason'})")
        return key
    raise SendError(why)
