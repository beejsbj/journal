"""The tick's margin notes (issue #31, MARGIN-NOTES): the annotation step grown up. When an entry's annotation is
due (``tick.annotate``: quiet for ``annotate_after_minutes`` after his newest words, paced, deferred while the
model is unreachable), the one request that asks for her analysis may also ask for a few margin notes, each on one
block of his words. The model only writes words; this module owns everything that must not fail:

* **What she is shown** (``annotation_input``, ``margin_digest``): the entry with each keyed block labelled ``[block
  <key>]`` (the engine's own key, ``entries.BLOCK_KEY``; ``· no new note`` on one that takes none), and the margin she has written so far
  set apart from it, every note with its state, every reply of his labelled as his (DECISIONS.md, MARGIN-FORMAT,
  "his replies reach the annotation model unlabelled") and everything else there labelled as hers.
* **What she may answer** (``split``): one line per note, ``NOTE <key>: <her note>``, after the bullets, in the
  dress a model may give it (a list marker, a blockquote, backticks, bold). A NOTE line that is not that shape, wraps
  onto more lines or was cut off is dropped, and never left in her analysis, nor are the lines that carry it on.
* **What is kept** (``choose``): a note on a block that exists in the entry, has its own key, is not very short
  (``MIN_WORDS``) and has no open or dismissed note already; at most one per block and ``MAX_NOTES`` per entry per
  pass; one line, within ``NOTE_LIMIT`` characters; not the agent's failure copy; every quote of his in it his,
  word for word (``validate.unfound`` against his words in this entry; single quotes of three words or more too); and ``margin.render`` must write it so it
  reads back as hers. Anything else is dropped; silence is a fine answer.
* **How it is written** (``write``): her analysis and the notes in one write, under the caller's ledger lock, and
  only when every byte outside her analysis and the new notes is unchanged (``_sound``); otherwise her analysis alone
  (the floor: no note, never a broken file).

Notes go to the file only: nothing here sends (MARGIN-CHAT does, behind the annotation-reply switch). Log lines
and reasons say counts and reasons, never her words or his.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from pathlib import Path

from . import document, entries, margin, validate
from .agent import is_failure_text
from .config import Config

MAX_NOTES = 3        # notes on one entry in one pass (the owner, 2026-11-25: sparing)
MIN_WORDS = 10       # a block with fewer words gets none
NOTE_LIMIT = 300     # characters in one note
NOTE_MIN = 8         # characters: shorter is no note
KEEPS = ("open", "dismissed")   # a block with a note in one of these states gets no new one

# A NOTE line as the model may dress it: list markers, a blockquote, backticks or bold before it
# (``1. NOTE``, ``> NOTE``, `` `NOTE``, ``**NOTE**``), then the word itself, and then, for a note, its key
# (``b1``, ``[b1]``, ``[block b1]``) and a colon. ``NOTE`` in capitals is a NOTE line when a space, colon or mark
# follows it (never ``NOTEWORTHY``); any other case only when a key the request offered follows (``Note b1:``),
# so "Note how the fog returns" stays her analysis.
_LEAD = re.compile(r"(?:[ \t>]+|\*\*|__|`+|[-*+\u2022](?=[ \t])|\d+[.)](?=[ \t]))*")
_WORDMARK = re.compile(r"(note)(?:\*\*|__)?", re.I)
_KEY = r"[A-Za-z0-9][A-Za-z0-9-]*"
_REST = re.compile(r"[ \t]*(?::[ \t]*)?(?:\*\*|__|`)?[ \t]*(?:\[block[ \t]+(" + _KEY + r")\]|\[(" + _KEY + r")\]|("
                   + _KEY + r"))(?:\*\*|__|`)?[ \t]*:(?:\*\*|__)?[ \t]+(\S.*)")
_GLUED = re.compile(r"(" + _KEY + r")[ \t]*:")       # ``NOTEb1:`` (a key run into the word)
_BULLET = re.compile(r"(?:[-*+\u2022]|\d+[.)])[ \t]")
_FOLLOW_UP = re.compile(r"(?i)follow-up:")
_ENDS = ".?!\u2026\"'\u201d\u2019)]*_"   # how a note that was not cut off ends
_SINGLE = re.compile(r"(?:(?<=^)|(?<=[\s(\[]))['\u2018](\S(?:.*?\S)?)['\u2019](?=$|[\s.,;:!?)\]\u2014-])")
_WORD = re.compile(r"\w+")


# ── what she is shown ────────────────────────────────────────────────────────

def eligible(body: str, stem: str | None = None) -> dict[str, dict]:
    """The blocks of his words section that may take a new note, by key: keyed (a block written before keys has no
    anchor, and a copied key names only the first block that has it), at least ``MIN_WORDS`` words, and no open or
    dismissed note on it already. A message of his in the conversation takes none here."""
    taken = {n.anchor for n in margin.notes(body) if n.state in KEEPS}
    out = {}
    for b in document.blocks_of(body, stem):
        anchor = b.get("anchor") or ""
        if b.get("kind") != "his" or not anchor.startswith("block:") or anchor in taken:
            continue
        if len(_WORD.findall(b.get("text") or "")) >= MIN_WORDS:
            out[anchor[len("block:"):]] = b
    return out


NO_NEW_NOTE = "no new note"   # the label's mark on a keyed block that takes no note (``annotation_input``)


def annotation_input(body: str, keys) -> str:
    """The entry as the annotation request shows it: ``entries.without_companion_replies`` (her folded replies out,
    the engine's lines out), with the margin left out (``margin_digest`` shows it, labelled) and every keyed block
    labelled where its key line stands, so the margin's ``[block <key>]`` names a block she can see: ``[block
    <key>]`` when its key is in ``keys`` (it may take a note), else ``[block <key> · no new note]``. A copied key
    labels only the first block that has it (the one it anchors)."""
    ann, analysis = entries.annotations_span(body), entries._analysis_span(body)
    if ann and analysis and analysis[1] < ann[1]:   # (the margin: from its heading to the end of her section)
        body = body[:analysis[1]] + body[ann[1]:]
    keys, seen = set(keys), set()

    def label(m: re.Match) -> str:
        k = m.group(1)
        if k in seen:
            return m.group(0)
        seen.add(k)
        return f"[block {k}]" if k in keys else f"[block {k} · {NO_NEW_NOTE}]"
    return entries.without_companion_replies(entries.BLOCK_KEY.sub(label, body))


def _indent(label: str, text: str) -> str:
    lines = (text or "").strip().splitlines() or [""]
    return f"  - {label}: {lines[0]}" + "".join(f"\n    {l}" for l in lines[1:])


def _callout_words(text: str) -> str:
    """Her words in a callout at the start of ``text`` (its title line left out), else ``text`` as it is."""
    title, lines, stop = margin._callout(text.lstrip("\n"))
    if title is None:
        return text.strip()
    rest = text.lstrip("\n")[stop:].strip()
    return "\n".join(lines).strip() + (f"\n{rest}" if rest else "")


def margin_digest(body: str, names) -> str:
    """Her margin so far, as the annotation request shows it: each note with what it is on and its state, her words
    as hers, and under it the thread, each reply of his labelled as his and everything else as hers (the margin
    fails closed, ``entries.his_margin``). "" when the entry has no notes."""
    out = []
    lead = entries.margin_parts(entries.margin(body))
    if lead and lead[0][0] is None:
        out.append(_indent(f"In the margin, not marked as {names.possessive}", lead[0][2]))
    for note in margin.notes(body):
        on = f"[block {note.anchor[len('block:'):]}]" if note.anchor.startswith("block:") else (
            "a message in the conversation" if note.anchor.startswith("his:") else "the entry as a whole")
        out.append(f"- Your note on {on} ({note.state}): " + " ".join(note.text.split()))
        for kind, line, text in entries.margin_parts(note.thread):
            if kind == "his":
                words = entries.strip_callouts(line + text)
                if words:
                    out.append(_indent(f"{names.possessive.capitalize()} reply ({names.possessive} own words)", words))
            elif text.strip():
                out.append(_indent("Your reply", _callout_words(text)))
    return "\n".join(out)


def request(cfg: Config, body: str, stem: str, reply: str | None, log: list[str], pid: str) -> tuple[str, dict]:
    """The annotation request for the entry ``body`` and the blocks it offers for notes. When the margin cannot be
    read (an entry hand-edited out of shape), the request is the analysis alone, as before notes: a note is never
    worth her analysis."""
    from . import prompts
    from .config import margin_mode
    try:   # (``margin.mode`` off, or ask while asking is not built: no block is offered, so none is written)
        keys = eligible(body, stem) if margin_mode(cfg) == "live" else {}
        return prompts.annotation_request(cfg, annotation_input(body, keys), reply,
                                          margin=margin_digest(body, cfg.names), notes=bool(keys)), keys
    except Exception as e:  # noqa: BLE001
        log.append(f"{pid}: margin notes not offered ({type(e).__name__})")
        return prompts.annotation_request(cfg, entries.without_companion_replies(body), reply), {}


# ── what she may answer ──────────────────────────────────────────────────────

def _note_line(line: str, offered: set[str]) -> tuple[bool, tuple[str, str] | None]:
    """(whether ``line`` is a NOTE line, the note it holds as (key, her words) when it is well formed)."""
    lead = _LEAD.match(line)
    w = _WORDMARK.match(line, lead.end())
    if not w:
        return False, None
    after = line[w.end():]
    if after[:1].isalnum() or after[:1] in "-_":             # the word runs on: ``NOTEWORTHY``, ``Notebook``
        g = _GLUED.match(after)
        return bool(w.group(1) == "NOTE" and g and g.group(1) in offered), None
    m = _REST.fullmatch(after.rstrip())
    key = m and (m.group(1) or m.group(2) or m.group(3))
    if w.group(1) != "NOTE" and key not in offered:          # "Note how …": her analysis
        return False, None
    if not m:
        return True, None
    words = m.group(4).strip()
    for mark in ("`", "**", "__"):                           # a mark opened before the word closes after the note
        if words.endswith(mark) and words.count(mark) % 2:
            words = words[:-len(mark)].rstrip()
    return True, (key, words)


def _continues(line: str, offered: set[str]) -> bool:
    """Whether ``line``, right after a NOTE line (or its continuation), carries it on: not blank, and indented or
    not a line of its own kind (a bullet, a heading, a FOLLOW-UP line, another NOTE line)."""
    if not line.strip():
        return False
    if line[:1] in " \t":
        return True
    bare = line[_LEAD.match(line).end():]
    return not (_BULLET.match(line) or line.startswith(("#", ">")) or _FOLLOW_UP.match(bare)
                or _note_line(line, offered)[0])


def split(text: str, offered=()) -> tuple[str, list[tuple[str, str]], Counter]:
    """(her answer without its NOTE lines, the notes as (block key, her words) in order, the NOTE lines dropped here
    by reason). A NOTE line (``_note_line``; ``offered``: the keys the request labelled) leaves her analysis, well
    formed or not, and so do the lines that carry it on (``_continues``): a note that wraps is not one line, and is
    dropped whole rather than written cut in half. A note on the answer's last line that ends mid-sentence (not in
    ``_ENDS``) was cut off, and is dropped too."""
    offered = set(offered)
    keep, notes, dropped = [], [], Counter()
    lines = (text or "").splitlines()
    last = max((i for i, l in enumerate(lines) if l.strip()), default=-1)
    i = 0
    while i < len(lines):
        is_note, note = _note_line(lines[i], offered)
        if not is_note:
            keep.append(lines[i])
            i += 1
            continue
        j = i + 1
        while j < len(lines) and _continues(lines[j], offered):
            j += 1
        if note is None:
            dropped["not the shape of a note"] += 1
        elif j > i + 1:
            dropped["not one line"] += 1
        elif i == last and not note[1].endswith(tuple(_ENDS)):
            dropped["cut off"] += 1
        else:
            notes.append(note)
        i = j
    return "\n".join(keep).strip(), notes, dropped


def _misquoted(words: str, his: str) -> bool:
    """Whether ``words`` quotes him in single quotes (three words or more: shorter is a phrase, not a quote) with
    words that are not his, by the check ``validate.unfound`` makes of double quotes."""
    return any(len(_WORD.findall(q)) >= 3 and validate.unfound(f'"{q}"', [his]) for q in _SINGLE.findall(words))


def _clock(block: dict) -> str | None:
    """The block's time as its heading says it (``09:12``), for the note's title."""
    at = (block.get("at") or "").split(" ")[0]
    return at if re.fullmatch(r"\d{1,2}:\d{2}", at) else None


def choose(cfg: Config, body: str, proposed: list[tuple[str, str]], at: datetime,
           stem: str | None = None) -> tuple[list[str], Counter]:
    """The notes to write, as ``margin.render`` wrote them, and why the others were dropped (a reason → a count).
    ``at`` is when she wrote them (aware); ``body`` the entry as it is now."""
    dropped: Counter = Counter()
    blocks = eligible(body, stem)
    his = entries.his_words(body)
    keyed = {m.group(1) for m in entries.BLOCK_KEY.finditer(body)}
    seen: set[str] = set()
    out: list[str] = []
    text_so_far = body
    for key, words in proposed:
        words = " ".join(words.split())
        if key in seen:
            dropped["a second note on one block"] += 1
            continue
        seen.add(key)
        if key not in blocks:
            dropped["no such block" if key not in keyed else "a block that takes no note"] += 1
            continue
        if len(out) >= MAX_NOTES:
            dropped[f"over {MAX_NOTES} on the entry"] += 1
            continue
        if not (NOTE_MIN <= len(words) <= NOTE_LIMIT) or words.startswith(("{", "#", ">", "```", "%")) \
                or "%%" in words or is_failure_text(words):
            dropped["not a note"] += 1
            continue
        if validate.unfound(words, [his]) or _misquoted(words, his):
            dropped["a quote not in his words"] += 1
            continue
        anchor = f"block:{key}"
        nid = margin.new_id(text_so_far, at, anchor, words)
        note = margin.Note(id=nid, anchor=anchor, at=at.isoformat(timespec="seconds"), text=words)
        try:
            md = margin.render(note, cfg.names.companion, at.strftime("%H:%M"), _clock(blocks[key]))
        except ValueError:
            dropped["would not read back"] += 1
            continue
        out.append(md)
        text_so_far += "\n" + md
    return out, dropped


# ── how it is written ────────────────────────────────────────────────────────

def _sound(before: str, after: str, added: list[str]) -> bool:
    """Whether ``after`` (``before`` with her analysis and ``added`` written) keeps everything else as it was, byte
    for byte: all before her analysis (his words, his blocks), the margin already there (its notes and his replies
    in them, up to its closing newlines) as the start of the new margin, and all after her section; and, read back,
    the notes already there unchanged and in order, and the new ones after them."""
    a, b = entries._analysis_span(before), entries._analysis_span(after)
    sa, sb = entries.annotations_span(before), entries.annotations_span(after)
    mb = entries.margin_span(after)
    if not (a and b and sa and sb and mb):
        return False
    if after[:b[0]] != before[:a[0]] or after[sb[1]:] != before[sa[1]:]:
        return False
    ma = entries.margin_span(before)
    if ma and not after[mb[0]:mb[1]].startswith(before[ma[0]:ma[1]].rstrip("\n")):
        return False
    old, new = margin.notes(before), margin.notes(after)
    want = [margin.parse(md)[0] for md in added]
    return new[:len(old)] == old and [(n.id, n.anchor, n.text) for n in new[len(old):]] \
        == [(n.id, n.anchor, n.text) for n in want]


def write(cfg: Config, path: Path, analysis: str, proposed: list[tuple[str, str]], at: datetime,
          written: list | None = None) -> Counter:
    """Write her analysis and the notes she proposed that ``choose`` keeps, in one write, reading the entry as it is
    now (call under ``ledger.locked``: the hook and the conversation writer append under it). Returns what happened:
    ``written`` and each reason a note was dropped, as counts. ``written`` (a list), when given, gets the id of each
    note written, in order (MARGIN-CHAT: what may be owed to the chat)."""
    body = path.read_text(encoding="utf-8")
    try:
        notes, result = choose(cfg, body, proposed, at, path.stem) if proposed else ([], Counter())
        new = entries.with_annotations(body, analysis, cfg.names, notes)
        sound = not notes or _sound(body, new, notes)
    except Exception as e:  # noqa: BLE001  (a note is never worth her analysis: it is written alone)
        notes, result, sound = proposed, Counter({f"an error ({type(e).__name__})": len(proposed)}), False
    if not sound:
        if notes and not any(r.startswith("an error") for r in result):
            result["the entry would not read back"] += len(notes)
        notes, new = [], entries.with_annotations(body, analysis, cfg.names)
    entries.write_file(path, new)
    if notes:
        result["written"] = len(notes)
        if written is not None:
            written.extend(margin.parse(md)[0].id for md in notes)
    return result


def describe(result: Counter) -> str:
    """A log line's part for what ``write`` did: counts and reasons, never words."""
    parts = [f"+{result['written']} margin note{'s' if result['written'] != 1 else ''}"] if result.get("written") else []
    dropped = sorted((r, n) for r, n in result.items() if r != "written")
    if dropped:
        parts.append("dropped " + ", ".join(f"{n} ({r})" for r, n in dropped))
    return "; ".join(parts)
