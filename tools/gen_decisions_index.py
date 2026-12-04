"""Keep the index at the top of docs/DECISIONS.md current (issue #49).

DECISIONS.md is long (hundreds of KB) and every package is asked to read it before a change. The index at its top
lists every decision once: its key, a one-line title, its status and a link to its entry, so a reader opens the index
and then only the entries a change touches.

What this script reads (it changes no decision's words):

* the table of numbered decisions at the top (rows ``| N | **…** | … |``): *taken*, or *superseded* when the row's
  decision is struck through (``~~``) or its lead says so;
* every top-level bullet ``- **KEY — title.** …`` in "Raised by packages": *raised*, or *marked closed* when it carries
  a ``*Closed …`` mark and no ``*Still open`` one (the mark may close only part of it: the entry says how much);
* every such bullet in "Taken by packages": *taken*; *superseded* when struck, when its lead says so, or when the line
  after the lead (on its own line or the next) opens with ``*Superseded``; *amended* when a part-replacing mark
  (``*Superseded``, ``*superseded by``, ``*Amended``, ``**Reversed``) sits further down. Table rows read the same way.

Statuses come only from those marks, never from reading the prose, and marks inside inline code count for nothing.

Each entry carries an anchor, ``<a id="…"></a>``, written at the start of the bullet (or of the row's first cell).
An existing anchor is kept as it is, so a link survives an edit of the title; a new entry gets one made from its
bold lead (and ``-2``, ``-3`` for a repeat). The index sits between ``<!-- decisions-index:start -->`` and
``<!-- decisions-index:end -->`` and is rewritten whole.

    python3 tools/gen_decisions_index.py            # adds missing anchors and rewrites the index
    python3 tools/gen_decisions_index.py --check    # exit 1 (and say what) if either would change

``tests/test_decisions_index.py`` (in CI's suite) fails when the index is stale. A merge conflict inside the index is resolved by running the
script again.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "DECISIONS.md"

START = "<!-- decisions-index:start -->"
END = "<!-- decisions-index:end -->"
OPEN_HEADING = "## Raised by packages"
TAKEN_HEADING = "## Taken by packages"
ANCHOR = re.compile(r'<a id="([a-z0-9-]+)"></a>')
BULLET = re.compile(r"^- (?:<a id=\"[a-z0-9-]+\"></a>)?\*\*")
ROW = re.compile(r"^\| (?:<a id=\"[a-z0-9-]+\"></a>)?(\d+) \| (.*?) \|")
MAX_TITLE = 150


def lead_of(lines: list[str], i: int) -> str:
    """The bold lead of the bullet that starts at ``lines[i]``: text from its opening ``**`` to the closing one (it may
    run over several lines), one line, markdown emphasis left in."""
    text = re.sub(r'^- (?:<a id="[a-z0-9-]+"></a>)?', "", lines[i])
    j = i
    while text.count("**") < 2 and j + 1 < len(lines) and lines[j + 1].strip():
        j += 1
        text += " " + lines[j].strip()
    m = re.match(r"\*\*(.*?)\*\*", text)
    return " ".join((m.group(1) if m else text).split())


def plain(text: str) -> str:
    return re.sub(r"[`*~]", "", text).strip().rstrip(".")


def shorten(text: str) -> str:
    if len(text) <= MAX_TITLE:
        return text
    cut = text[:MAX_TITLE].rsplit(" ", 1)[0].rstrip(" ,;:—-")
    return cut + "…"


def slug(text: str, taken: set[str]) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", plain(text).lower()).strip("-")[:48].strip("-") or "decision"
    out, n = base, 1
    while out in taken:
        n += 1
        out = f"{base}-{n}"
    return out


# the file's own markers, in italics, never inside backticks (an entry quoting one is not marked by it)
SUPERSEDED_MARK = re.compile(r"(?<!`)\*Superseded\b")
CLOSED_MARK = re.compile(r"(?<!`)\*Closed\b")
STILL_OPEN_MARK = re.compile(r"(?<!`)\*Still open\b")
# a part replaced: "*Superseded …", "*superseded by …", "*Amended …" (decision 4), "**Reversed …**" (OPEN-FACES)
AMENDED_MARK = re.compile(r"(?<!`)\*(?:Superseded\b|superseded by\b|Amended\b|\*Reversed\b)")
CODE = re.compile(r"`[^`\n]*`")


def uncoded(text: str) -> str:
    """``text`` as one line (a mark or a code span may wrap: ``*Still`` / ``open:*``), without its inline code spans, so a
    mark quoted in backticks marks nothing and a wrapped mark still counts."""
    return CODE.sub("", " ".join(text.split()))


def after_lead(entry: str) -> str:
    """The entry's text after its bold lead closes, wherever the lines wrap (the review of #71: a mark on the lead's own
    line, or after a lead wrapped over two lines, must read the same as one on the next line)."""
    opens = entry.find("**")
    closes = entry.find("**", opens + 2) if opens >= 0 else -1
    return entry[closes + 2:] if closes >= 0 else ""


def superseded(lead: str, rest: str = "") -> bool:
    """Whether the whole entry was replaced: struck through, its lead says so, or the text right after its lead opens
    with the file's ``*Superseded …`` mark (ONE-PROGRAM's form), on the same line or the next."""
    if lead.startswith("~~") or re.search(r"\bsuperseded\b", lead, re.IGNORECASE):
        return True
    return bool(SUPERSEDED_MARK.match(" ".join(uncoded(rest).split())))


def amended(entry: str) -> bool:
    """Whether a part-replacing mark sits further down (``*Superseded …``, ``*superseded by``, ``*Amended …``,
    ``**Reversed …**``): one part was replaced (the sandbox paragraph of SETTINGS and TSAUTH, WP12's fork rule) and the
    rest stands, so the entry must be read."""
    return bool(AMENDED_MARK.search(uncoded(entry)))


def closed(entry: str) -> bool:
    """Whether a raised point carries a closing mark (``*Closed by WP4:*``) and no ``*Still open:*``. Whether the mark
    closes all of it ("**Closed … by CHANNELS** for the string test" closes half) is the entry's to say, so the index
    calls it *marked closed*, not *closed*."""
    entry = uncoded(entry)
    return bool(CLOSED_MARK.search(entry)) and not STILL_OPEN_MARK.search(entry)


def link_text(text: str) -> str:
    return plain(text).replace("[", "(").replace("]", ")")


def build(text: str) -> tuple[str, list[str]]:
    """(the document with anchors and the index in place, what was missing or stale as readable lines)."""
    problems: list[str] = []
    lines = text.split("\n")
    # drop the old index, keeping the anchors it does not own
    if START in lines and END in lines:
        a, b = lines.index(START), lines.index(END)
        body = lines[:a] + ["@@INDEX@@"] + lines[b + 1:]
    else:
        problems.append("the index markers are missing")
        at = next((n for n, line in enumerate(lines) if line.startswith("| # |")), None)
        if at is None:
            raise SystemExit("gen_decisions_index: no numbered-decisions table to put the index above")
        body = lines[:at] + ["@@INDEX@@", ""] + lines[at:]
    taken = {m.group(1) for line in body for m in ANCHOR.finditer(line)}
    rows: list[tuple[str, str, str, str]] = []   # (section, anchor, title, status)
    section = "table"
    for n, line in enumerate(body):
        if line.startswith("## "):
            section = "open" if line.startswith(OPEN_HEADING) else "taken" if line.startswith(TAKEN_HEADING) else "other"
            continue
        m = ROW.match(line) if section == "table" else None
        if m:
            number, rest = m.groups()
            anchor = f"decision-{number}"
            if f'<a id="{anchor}"></a>' not in line:
                problems.append(f"table row {number} has no anchor")
                body[n] = line.replace(f"| {number} |", f'| <a id="{anchor}"></a>{number} |', 1)
                taken.add(anchor)
            lead = rest.strip()
            first = re.match(r"(~~)?\*\*(.*?)\*\*", lead)
            title = f"{number}. {first.group(2)}" if first else f"{number}. {lead}"
            rest = after_lead(lead)
            rows.append(("table", anchor, title, "superseded" if superseded(lead, rest)
                         else "amended" if amended(rest) else "taken"))
            continue
        if section in ("open", "taken") and BULLET.match(line):
            lead = lead_of(body, n)
            have = ANCHOR.search(line)
            if have:
                anchor = have.group(1)
            else:
                anchor = slug(lead, taken)
                taken.add(anchor)
                problems.append(f"entry without an anchor: {plain(lead)[:70]}")
                body[n] = f'- <a id="{anchor}"></a>' + line[2:]
            span = [line]                    # the whole entry: up to the next top-level bullet or heading
            for line2 in body[n + 1:]:
                if BULLET.match(line2) or line2.startswith("#"):
                    break
                span.append(line2)
            entry = "\n".join(span)
            rest = after_lead(entry)
            if section == "open":
                status = "marked closed" if closed(entry) else "raised"
            elif superseded(lead, rest):
                status = "superseded"
            else:
                status = "amended" if amended(rest) else "taken"
            rows.append((section, anchor, lead, status))
    ids = [r[1] for r in rows]
    problems += [f"anchor used twice: {a}" for a in sorted({a for a in ids if ids.count(a) > 1})]
    index = [START,
             "<!-- Generated by tools/gen_decisions_index.py (tests/test_decisions_index.py checks it); do not edit between the markers. -->",
             "",
             "## Index",
             "",
             "Read this, then only the entries your change touches. Statuses come from the file's own marks: *raised*: under "
             "\"Raised by packages\" with no closing mark (or a `*Still open:*` part left); *marked closed*: raised, with a "
             "`*Closed …*` mark and no `*Still open:*` (the mark may close only part: read the entry); *taken*: in the number table or \"Taken by packages\"; "
             "*superseded*: struck through, or its lead or a `*Superseded …*` mark right after the lead says it was "
             "replaced; *amended*: taken, with a `*Superseded …*`, `*superseded by`, `*Amended …*` or `**Reversed …**` mark further down (one part replaced: read it). A "
             "`*Still open:*` mark is read only under Raised: a *taken* entry may still hold one. An entry that settles in "
             "words without a mark still reads *raised*: the entry is the record.",
             ""]
    heads = {"table": "Numbered decisions", "open": "Raised by packages", "taken": "Taken by packages"}
    for key in ("table", "open", "taken"):
        mine = [r for r in rows if r[0] == key]
        if not mine:
            continue
        index += [f"**{heads[key]}**", ""]   # no count: two clean merges would leave it wrong (review of #71)
        index += [f"- [{shorten(link_text(title))}](#{anchor}) · {status}" for _, anchor, title, status in mine]
        index.append("")
    index.append(END)
    out = "\n".join(body).replace("@@INDEX@@", "\n".join(index))
    if out != text and not problems:
        problems.append("the index is out of date")
    return out, problems


def main(argv: list[str]) -> int:
    check = "--check" in argv
    text = DOC.read_text(encoding="utf-8")
    new, problems = build(text)
    if check:
        if new != text or problems:
            how = ("delete one of the duplicate `<a id>` tags, then run `python3 tools/gen_decisions_index.py`"
                   if any(p.startswith("anchor used twice") for p in problems)
                   else "run `python3 tools/gen_decisions_index.py`")
            print(f"docs/DECISIONS.md: the index is not current ({how}):")
            for p in problems[:20]:
                print(f"  - {p}")
            if len(problems) > 20:
                print(f"  … and {len(problems) - 20} more")
            return 1
        print("decisions index: current")
        return 0
    twice = [p for p in problems if p.startswith("anchor used twice")]
    if twice:
        print("docs/DECISIONS.md: two entries carry the same anchor; delete one of the duplicate `<a id>` tags, then run this again:")
        for p in twice:
            print(f"  - {p}")
        return 1
    if new != text:
        DOC.write_text(new, encoding="utf-8")
        print(f"rewrote {DOC.relative_to(ROOT)}: {len(problems)} change(s)")
    else:
        print("decisions index: already current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
