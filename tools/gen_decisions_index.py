"""Keep the index at the top of docs/DECISIONS.md current (issue #49).

DECISIONS.md is long (hundreds of KB) and every package is asked to read it before a change. The index at its top
lists every decision once: its key, a one-line title, its status and a link to its entry, so a reader opens the index
and then only the entries a change touches.

What this script reads (it changes no decision's words):

* the table of numbered decisions at the top (rows ``| N | **…** | … |``), status *decided*, or *superseded* when the
  row's decision is struck through (``~~``);
* every top-level bullet ``- **KEY — title.** …`` in the section "Raised by packages (open, not decided)" (status
  *open*) and in "Taken by packages" (status *decided*, or *superseded* when its bold lead says so).

Each entry carries an anchor, ``<a id="…"></a>``, written at the start of the bullet (or of the row's first cell).
An existing anchor is kept as it is, so a link survives an edit of the title; a new entry gets one made from its
bold lead (and ``-2``, ``-3`` for a repeat). The index sits between ``<!-- decisions-index:start -->`` and
``<!-- decisions-index:end -->`` and is rewritten whole.

    python3 tools/gen_decisions_index.py            # adds missing anchors and rewrites the index
    python3 tools/gen_decisions_index.py --check    # exit 1 (and say what) if either would change

CI runs ``--check`` beside ``gen_builtins.py --check``. A merge conflict inside the index is resolved by running the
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


def superseded(lead: str, after: str = "") -> bool:
    """Whether the whole entry was replaced: struck through, its lead says so, or the line right after its lead opens
    with the file's ``*Superseded …`` mark (ONE-PROGRAM's form)."""
    if lead.startswith("~~") or re.search(r"\bsuperseded\b", lead, re.IGNORECASE):
        return True
    return bool(SUPERSEDED_MARK.match(after.strip()))


def amended(entry: str) -> bool:
    """Whether a ``*Superseded …`` mark sits further down: one part was replaced (the sandbox paragraph of SETTINGS
    and TSAUTH, WP12's fork rule) and the rest stands, so the entry must be read."""
    return bool(SUPERSEDED_MARK.search(entry))


def closed(entry: str) -> bool:
    """Whether a raised point records its own closing (``*Closed by WP4:*``) and nothing left (no ``*Still open:*``)."""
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
            rows.append(("table", anchor, title, "superseded" if superseded(lead) else "taken"))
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
            ends = next((k for k, part in enumerate(span) if part.count("**") % 2 == 1 and k > 0), 0) \
                if span[0].count("**") % 2 == 1 else 0   # the line the bold lead closes on
            after = span[ends + 1] if ends + 1 < len(span) else ""
            if section == "open":
                status = "closed" if closed(entry) else "raised"
            elif superseded(lead, after):
                status = "superseded"
            else:
                status = "amended" if amended("\n".join(span[ends + 1:])) else "taken"
            rows.append((section, anchor, lead, status))
    ids = [r[1] for r in rows]
    problems += [f"anchor used twice: {a}" for a in sorted({a for a in ids if ids.count(a) > 1})]
    index = [START,
             "<!-- Generated by tools/gen_decisions_index.py (CI runs it with --check); do not edit between the markers. -->",
             "",
             "## Index",
             "",
             "Read this, then only the entries your change touches. Statuses come from the file's own marks: *raised*: under "
             "\"Raised by packages\" with no closing mark (or a `*Still open:*` part left); *closed*: raised, with a "
             "`*Closed …*` mark and nothing still open; *taken*: in the number table or \"Taken by packages\"; "
             "*superseded*: struck through, or its lead or a `*Superseded …*` mark right after the lead says it was "
             "replaced; *amended*: taken, with a `*Superseded …*` mark further down (one part replaced: read it). An "
             "entry that settles in words without a mark still reads *raised*: the entry is the record.",
             ""]
    heads = {"table": "Numbered decisions", "open": "Open points (raised by packages)", "taken": "Taken by packages"}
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
