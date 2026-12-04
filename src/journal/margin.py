"""Margin notes (issue #31): the companion's note on one block of his, with its thread and its state, kept as one
record in the entry file (DECISIONS.md, MARGIN-FORMAT). This module is the record's grammar: ``render`` writes the
note itself, ``notes`` reads every note of an entry back. ``entries`` owns where the margin is (the end of her
annotations section, under ``### Margin notes`` and its hidden line); ``document`` turns a note's thread into blocks.

A note as the file holds it::

    %% journal note:n4c1e9a07 at:2026-11-25T09:14:00+05:30 state:open on:block:b3f9a2c10 %%
    > [!note] Ada · 09:14 · on 09:12
    > Which part of the quiet stayed with you?

    %% journal his:web-9b21 %%
    **09:20** — The gull, mostly.

    %% journal her:n4c1e9a07-2 %%
    > [!note]- Ada · 09:21
    > The late ones always sound surprised.

* **The key line** is the engine's: the note's id, when it was written, its state (``open``, ``resolved``,
  ``dismissed``; ``closed:`` says when it stopped being open) and, last, what it is on: a block of his words
  (``block:<id>``, the key line under the block's heading), a message of his in the conversation (``his:<id>``),
  or the entry as a whole (``entry``). A field this module does not know is kept and ignored, so a later field reads here.
* **Her note** is the callout under it, every line ``> ``, as her replies in the conversation are: open notes stand
  open (``[!note]``), a resolved or dismissed one is folded (``[!note]-``) and says so at the end of its title.
* **The thread** follows, in the conversation's own grammar: a message of his under ``%% journal his:<id> %%``, her
  reply in a callout under ``%% journal her:<id> %%``. It runs to the next note's key line or the end of the margin.

The margin fails closed: only what sits under a ``his:`` key line is his (``entries.his_margin``); her notes, her
replies and any text with no key line of his above it (what he types under a note by hand, too) read as hers.
This module reads no chat, no model and no state: the faces read it through ``document``.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime

from . import entries

STATES = ("open", "resolved", "dismissed")
_KEY = re.compile(r"^%% journal note:([A-Za-z0-9][A-Za-z0-9-]*)((?: [^%\n]*)?) %%[ \t]*$", re.M)
_TITLE = re.compile(r"^> \[!note\]([-+]?) (.*)$")


@dataclass(frozen=True)
class Note:
    """One margin note as its record says: ``thread`` is the text after her note, up to the next note (``document``
    reads it as blocks)."""
    id: str
    anchor: str              # "block:<id>", "his:<id>" or "entry"
    at: str                  # ISO time with its offset, when she wrote it
    state: str = "open"      # one of STATES
    closed: str | None = None
    text: str = ""           # her words, as written
    title: str = ""          # the callout's title, as written (who, when, what it is on)
    thread: str = ""
    extra: dict = field(default_factory=dict)   # fields of the key line this version does not know


def key_line(note: Note) -> str:
    """The note's hidden key line (``on:`` last: an anchor is the rest of the line)."""
    fields = [f"note:{note.id}", f"at:{note.at}", f"state:{note.state}"]
    if note.closed and note.state != "open":
        fields.append(f"closed:{note.closed}")
    fields += [f"{k}:{v}" for k, v in note.extra.items()]
    fields.append(f"on:{note.anchor}")
    return f"%% journal {' '.join(fields)} %%"


_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*")
_FIELD = re.compile(r"[^\s%]+")   # a key-line field's name or value: one token, never ``%`` (it would end the line)


def render(note: Note, who: str, at_label: str, on_label: str | None = None) -> str:
    """The note as the file holds it: its key line, then her words in a callout titled ``<who> · <at_label>``, with
    `` · on <on_label>`` (the time of the block it answers) and, once it is not open, its state. Her words go in as
    ``entries`` writes all of hers: model headings demoted, no engine line. Raises ValueError for a field that would
    not read back: ``%`` or a line break in any field of the key line or the title, an id or a field that is not one
    token; and checks the result reads back as the same note, her words hers (``entries._CALLOUT``)."""
    if note.state not in STATES:
        raise ValueError(f"not a state of a margin note: {note.state!r}")
    if not re.fullmatch(r"(?:block|his):[^\s%][^%\n\r]*|entry", note.anchor):
        raise ValueError(f"not an anchor: {note.anchor!r}")
    if not _ID.fullmatch(note.id):
        raise ValueError(f"not a note id: {note.id!r}")
    fields = {"at": note.at, **({"closed": note.closed} if note.closed else {}), **note.extra}
    for name, value in fields.items():
        if not (_FIELD.fullmatch(str(name)) and _FIELD.fullmatch(str(value)) and ":" not in str(name)
                and name not in ("note", "state", "on")):
            raise ValueError(f"not a field of a margin note's key line: {name!r}: {value!r}")
    for part in (who, at_label, on_label or ""):
        if "%" in part or "\n" in part or "\r" in part:
            raise ValueError(f"not a callout title part: {part!r}")
    title = " · ".join(x for x in (who, at_label, f"on {on_label}" if on_label else "",
                                  note.state if note.state != "open" else "") if x)
    fold = "" if note.state == "open" else "-"
    lines = [key_line(note), f"> [!note]{fold} {title}"]
    lines += [f"> {l}" if l.strip() else ">" for l in entries._hers(note.text).splitlines()]
    out = "\n".join(lines) + "\n"
    back = parse(out)
    if (len(back) != 1 or (back[0].id, back[0].anchor) != (note.id, note.anchor)
            or back[0].text != "\n".join(l if l.strip() else "" for l in entries._hers(note.text).splitlines()).strip("\n").rstrip()
            or not entries._CALLOUT.match(out)):
        raise ValueError(f"margin note {note.id!r} would not read back as written")
    return out


def new_id(body: str, at: datetime, anchor: str, text: str) -> str:
    """An id for a new note: ``n`` and eight hex digits of a hash of when, on what and what she said; ``-2`` … when
    the entry already has it."""
    base = "n" + hashlib.sha256(f"{at.isoformat()}\n{anchor}\n{text}".encode("utf-8")).hexdigest()[:8]
    taken = {m.group(1) for m in _KEY.finditer(body)}
    key, n = base, 2
    while key in taken:
        key, n = f"{base}-{n}", n + 1
    return key


def _fields(rest: str) -> tuple[dict, str]:
    """The key line's fields after the id, and its anchor (``on:``, the rest of the line)."""
    out: dict = {}
    rest = rest.strip()
    on = re.search(r"(?:^| )on:(.*)$", rest)
    anchor = on.group(1).strip() if on else ""
    if on:
        rest = rest[:on.start()]
    for token in rest.split():
        name, sep, value = token.partition(":")
        if sep and name and name not in out:
            out[name] = value
    return out, anchor


def _callout(text: str) -> tuple[str | None, list[str], int]:
    """Her note's callout at the start of ``text``: its title line, its lines without ``> ``, where it ends."""
    lines = text.split("\n")
    if not lines or not lines[0].startswith("> [!note]"):
        return None, [], 0
    n = 1
    while n < len(lines) and lines[n].startswith(">"):
        n += 1
    body = [l[2:] if l.startswith("> ") else l[1:] for l in lines[1:n]]
    return lines[0], body, min(len(text), sum(len(l) + 1 for l in lines[:n]))


def parse(text: str) -> list[Note]:
    """Every note in the margin's text (``entries.margin``), in the file's order. A key line with no callout of hers
    under it is no note (a hand edit took it apart); an unknown state reads as ``open``, so the note still shows."""
    keys = list(_KEY.finditer(text or ""))
    out = []
    for i, m in enumerate(keys):
        end = keys[i + 1].start() if i + 1 < len(keys) else len(text)
        seg = text[m.end():end].lstrip("\n")
        title, body, stop = _callout(seg)
        if title is None:
            continue
        fields, anchor = _fields(m.group(2))
        known = {"at", "state", "closed"}
        state = fields.get("state") if fields.get("state") in STATES else "open"
        t = _TITLE.match(title)
        out.append(Note(id=m.group(1), anchor=anchor or "entry", at=fields.get("at", ""), state=state,
                        closed=fields.get("closed") or None, text="\n".join(body).strip("\n").rstrip(),
                        title=t.group(2).strip() if t else "", thread=seg[stop:].strip("\n").rstrip(),
                        extra={k: v for k, v in fields.items() if k not in known}))
    return out


def notes(body: str) -> list[Note]:
    """The margin notes of an entry file's text, in order ([] without a margin)."""
    return parse(entries.margin(body))


def section(notes_md: list[str]) -> str:
    """The margin as a writer appends it to her annotations section: the heading, its hidden line, the notes."""
    return f"{entries.MARGIN_HEADING}\n\n{entries.MARGIN_MARK}\n\n" + "\n".join(n.rstrip() + "\n" for n in notes_md)


# ── changing a note: his reply in its thread, its state ──────────────────────
# Two changes are made to a note after it is written, both from a face (MARGIN-WEB): a reply of his appended to its
# thread, and its state (Resolve, Dismiss, and back to open). Neither touches her words or an earlier reply of his;
# each is a splice, checked by reading the result back (``_kept``), and the caller writes it under the ledger lock
# (``capture.write_margin_reply``, ``capture.write_margin_state``).

# How a conversation message whose words would read as Markdown at the start of a line is opened: its words go under
# the time marker, not after it (``conversations._BLOCK_START``; ``tests/test_margin_web.py`` pins that they agree).
_BLOCK_START = re.compile(r"^(?:#|>|[-*+] |\d+[.)] |```|\||!\[\[)")
# A line that would end her annotations section, and with it the margin (``entries._H2``): never in a reply of his.
HEADING_LINE = re.compile(r"^## ", re.M)


class Unchanged(ValueError):
    """A change to a note that is not made: ``code`` says why (``no-such-note``, ``changed``, ``ambiguous-text``)."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _label(at: datetime, entry_date: str | None) -> str:
    """A reply's time as the conversation writes it (``conversations._label``): ``09:20``, or ``Thu 15 Oct 09:20``
    on a day other than the entry's."""
    if entry_date and at.date().isoformat() != entry_date:
        return at.strftime("%a %-d %b %H:%M")
    return at.strftime("%H:%M")


def _key_base(note_id: str, at: datetime, text: str, via: str, client_id: str | None) -> str:
    seed = client_id if client_id else f"{note_id}\n{at.isoformat()}\n{text}"
    return f"{via}-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8]


def reply_key(body: str, note_id: str, at: datetime, text: str, via: str = "web", client_id: str | None = None) -> str:
    """A key for a new reply of his: ``<via>-`` and eight hex digits of a hash of the note, when and what (of
    ``client_id`` instead, when the face sent one: the same draft sent again has the same key, ``replied``); ``-2`` …
    when the entry already has it, so a reply's key is unique in the whole entry, not only in its thread."""
    base = _key_base(note_id, at, text, via, client_id)
    taken = set(re.findall(r"^%% journal his:([^%\n]*?) %%[ \t]*$", body, re.M))
    key, n = base, 2
    while key in taken:
        key, n = f"{base}-{n}", n + 1
    return key


def replied(body: str, note_id: str, text: str, client_id: str, via: str = "web") -> str | None:
    """The key of the reply already in note ``note_id``'s thread that this send of draft ``client_id`` repeats (a
    retry after an answer that was lost): one keyed from the same ``client_id`` (``reply_key``: the base, or ``-2`` …)
    whose words are these. None when there is none, or no such note. A draft changed after a send that did save is a
    new reply, never dropped (its key takes the next suffix)."""
    from . import document
    note = next((n for n in notes(body) if n.id == note_id), None)
    if note is None or not note.thread:
        return None
    base = _key_base(note_id, datetime.min, "", via, client_id)
    same = re.compile(rf"his:({re.escape(base)}(?:-\d+)?)")
    for b in document.conversation_blocks(note.thread):
        m = same.fullmatch(b["key"]) if b["kind"] == "his" else None
        if m and b["text"].split() == document._clean(text).split():
            return m.group(1)
    return None


def reply_block(key: str, at: datetime, text: str, entry_date: str | None) -> str:
    """His reply in a note's thread, in the conversation's grammar: his key line, ``**09:20** — words`` (the words
    under the marker when they open like Markdown). ``at`` is local time. His words go in as he wrote them."""
    body = (text or "").strip("\n").rstrip()
    head = f"**{_label(at, entry_date)}**"
    line = f"{head} —\n\n{body}" if _BLOCK_START.match(body) else f"{head} — {body}"
    return f"{entries.block_mark('his', key)}\n{line}\n"


def _find(body: str, note_id: str) -> tuple[re.Match, int, int]:
    """The note's key line in the margin, and where its record ends (the next note's key line, or the margin's end)."""
    span = entries.margin_span(body)
    if span is None:
        raise Unchanged("no-such-note", "this entry has no margin notes")
    keys = list(_KEY.finditer(body, span[0], span[1]))
    for i, m in enumerate(keys):
        if m.group(1) == note_id:
            end = keys[i + 1].start() if i + 1 < len(keys) else span[1]
            if not any(n.id == note_id for n in notes(body)):
                break   # a key line with no callout of hers under it is no note (``parse``)
            return m, m.start(), end
    raise Unchanged("no-such-note", "no margin note of that name in this entry (reload the entry)")


def _facts(body: str) -> tuple:
    """What a change to one note must leave as it was: his words, the conversation, her analysis and notes section,
    the front matter."""
    from . import document   # (document reads this module: imported where it is used)
    notes_span = entries.notes_span(body)
    return (entries.front_matter(body), document.blocks_of(body), entries.annotations(body), entries.raw_entry(body),
            entries.his_conversation(body), body[notes_span[0]:notes_span[1]] if notes_span else None)


def _kept(old: str, new: str, note_id: str, want) -> None:
    """Raise ``Unchanged`` unless ``new`` reads as ``old`` with only note ``note_id`` changed, and that note as
    ``want(old_note, new_note)`` says."""
    before, after = notes(old), notes(new)
    ok = len(before) == len(after) and _facts(old) == _facts(new)
    for a, b in zip(before, after) if ok else ():
        ok = ok and (want(a, b) if a.id == note_id else a == b)
    if not ok:
        raise Unchanged("ambiguous-text", "written like that, the change would read as more than this note, so "
                                          "nothing was saved")


def with_reply(body: str, note_id: str, block: str, text: str | None = None) -> str:
    """``body`` with ``block`` (``reply_block``) appended at the end of note ``note_id``'s thread: after its last
    reply, before the next note. Every byte before it and after it stays (his last reply may end in two spaces, a
    Markdown hard break: only the newlines after it are the writer's). ``text``: his words as he sent them, which the
    reply must read back as (a reply of his, keyed, those words; the document trims a marker line's trailing spaces,
    the file keeps them)."""
    _m, _start, end = _find(body, note_id)
    head = body[:end].rstrip("\n")
    rest = body[end:].lstrip("\n")
    new = head + "\n\n" + block.rstrip("\n") + "\n" + ("\n" + rest if rest else "")
    from . import document
    added = document.conversation_blocks(block)

    def grew(a: Note, b: Note) -> bool:
        old = document.conversation_blocks(a.thread) if a.thread else []
        got = document.conversation_blocks(b.thread) if b.thread else []
        return (a.id, a.anchor, a.at, a.state, a.closed, a.text, a.title) == \
            (b.id, b.anchor, b.at, b.state, b.closed, b.text, b.title) and got == old + added
    if len(added) != 1 or added[0]["kind"] != "his" or not added[0]["key"].startswith("his:") \
            or (text is not None and added[0]["text"].split() != document._clean(text).split()):
        raise Unchanged("ambiguous-text", "written like that, the reply would not read back as your words, so "
                                          "nothing was saved")
    _kept(body, new, note_id, grew)
    return new


def in_thread(body: str, note_id: str, key: str) -> bool:
    """Whether note ``note_id``'s thread holds a block keyed ``key`` (``his:<id>``, ``her:<id>``)."""
    from . import document
    note = next((n for n in notes(body) if n.id == note_id), None)
    return note is not None and bool(note.thread) and any(
        b["key"] == key for b in document.conversation_blocks(note.thread))


def with_her_reply(body: str, note_id: str, block: str) -> str:
    """``body`` with her chat reply ``block`` (``conversations.her_block``, keyed ``her:<key>``) appended at the end of
    note ``note_id``'s thread (MARGIN-CHAT: her answer to his chat reply to the note). Checked as ``with_reply`` is:
    the thread grows by exactly one block, hers and keyed, and nothing else in the file reads differently, else
    ``Unchanged`` and nothing is written. Her words only: never a block of his."""
    _m, _start, end = _find(body, note_id)
    head = body[:end].rstrip("\n")
    rest = body[end:].lstrip("\n")
    new = head + "\n\n" + block.rstrip("\n") + "\n" + ("\n" + rest if rest else "")
    from . import document
    added = document.conversation_blocks(block)

    def grew(a: Note, b: Note) -> bool:
        old = document.conversation_blocks(a.thread) if a.thread else []
        got = document.conversation_blocks(b.thread) if b.thread else []
        return (a.id, a.anchor, a.at, a.state, a.closed, a.text, a.title) == \
            (b.id, b.anchor, b.at, b.state, b.closed, b.text, b.title) and got == old + added
    if len(added) != 1 or added[0]["kind"] != "hers" or not added[0]["key"].startswith("her:"):
        raise Unchanged("ambiguous-text", "written like that, her reply would not read back as hers")
    _kept(body, new, note_id, grew)
    return new


def with_state(body: str, note_id: str, state: str, closed: str | None) -> str:
    """``body`` with note ``note_id`` in ``state``: its key line written again (``state:``, and ``closed:`` when it
    stopped being open) and its callout's title line (folded once not open, the state at the end of the title).
    Those two lines are the engine's; her words and the thread stay byte for byte."""
    if state not in STATES:
        raise ValueError(f"not a state of a margin note: {state!r}")
    m, start, end = _find(body, note_id)
    note = next(n for n in notes(body) if n.id == note_id)
    changed = Note(id=note.id, anchor=note.anchor, at=note.at, state=state, closed=closed if state != "open" else None,
                   text=note.text, title=note.title, thread=note.thread, extra=note.extra)
    line_end = body.index("\n", m.start()) if "\n" in body[m.start():] else len(body)
    after = body[line_end:]
    lead = re.match(r"\n(?:[ \t]*\n)*", after)
    title_at = line_end + (lead.end() if lead else 0)
    title_end = body.find("\n", title_at)
    title_end = len(body) if title_end < 0 else title_end
    t = _TITLE.match(body[title_at:title_end])
    if t is None:
        raise Unchanged("ambiguous-text", "this note's title line is not the engine's, so its state was not changed")
    words = t.group(2).rstrip()
    for s in STATES[1:]:   # (the engine never writes `· open`: a title that ends so is hers, kept)
        if words.endswith(f" · {s}"):
            words = words[: -len(f" · {s}")]
            break
    # folded once not open; open again, unfolded, or as a hand edit had it (`+`, expanded and foldable)
    fold = "-" if state != "open" else ("+" if t.group(1) == "+" else "")
    title = f"> [!note]{fold} {words}" + (f" · {state}" if state != "open" else "")
    new = body[:m.start()] + key_line(changed) + body[line_end:title_at] + title + body[title_end:]

    def moved(a: Note, b: Note) -> bool:
        return b == Note(id=a.id, anchor=a.anchor, at=a.at, state=state, closed=changed.closed, text=a.text,
                         title=words.strip() + (f" · {state}" if state != "open" else ""), thread=a.thread, extra=a.extra)
    _kept(body, new, note_id, moved)
    return new
