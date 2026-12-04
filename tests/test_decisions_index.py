"""The index at the top of docs/DECISIONS.md is current, and the generator reads the document the way it says (#49)."""
import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from helpers import ROOT

spec = importlib.util.spec_from_file_location("gen_decisions_index", ROOT / "tools" / "gen_decisions_index.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

SAMPLE = """# Decisions

Intro.

| # | Decision | Reason |
| --- | --- | --- |
| 1 | **First.** More. | Why. |
| 2 | ~~**Second.**~~ **Superseded (row 1).** | Why. |

## Raised by packages (open, not decided)

- **ALPHA — an open point.** Words that go
  on over lines.
- **OMEGA — a point since closed.** Words.
  *Closed by WP4:* done.
- **CHI — half closed in words.** Two things.
  **Closed 2026-10-27 by CHANNELS** for the first thing; the second stands.
- **PHI — still open wraps.** Words. *Closed by WP4:* one half; the other is *Still
  open:* not done.
- **RHO — a wrapped code span then a mark.** The route `GET
  /x` answers. Then `y` and *Closed by WP9:* done, `z`.
- **PSI — a point closed in part.** Words.
  *Closed by WP4:* one half. *Still open:* the other.

## Taken by packages (recorded here)

- **BETA (2026-11-01) — a decision with a
  wrapped lead.** Words.
- **BETA (2026-11-01) — a decision with a wrapped lead.** Same lead again.
- **GAMMA (2026-11-02) — replaced later.**
  *Superseded by DELTA (below): read that one.* Words.
- **DELTA (2026-11-03) — the one that stands.** Words.
  More words, then one part replaced. *Superseded by GAMMA's rule:* that part only.
- **EPSILON (2026-11-04) — quotes the mark.** It explains the `*Superseded …` form in backticks, and stands.
- **ZETA (2026-11-05) — lowercase mark.** Words.
  One part, *superseded by EPSILON:* that part.
- **ETA (2026-11-06) — quoted mid-span.** It quotes `the old *Superseded line` inside code, and stands.
- **THETA (2026-11-07) — marked on its own line.** *Superseded by ETA:* all of it.
- **IOTA (2026-11-08) — a lead that wraps over
  two lines.** *Superseded by ETA:* all of it.
- **KAPPA (2026-11-09) — a mark that starts line two.** Words that run on and
  *Superseded by ETA:* this part only, mid-body.
- **LAMBDA (2026-11-10) — amended.** Words. *Amended 2026-11-11:* one part.
- **MU (2026-11-12) — reversed.** Words. **Reversed by the owner** on one part.
- **NU (2026-11-13) — a wrapped lowercase mark.** Words, then one part, *superseded
  by MU:* that part.
- **XI (2026-11-14) — a wrapped span hides no mark.** The route `GET
  /x` answers. Then `y` and *Superseded by NU:* that part, `z`.
- **OMICRON (2026-11-15) — a wrapped span exposes no quote.** The route `GET
  /x` answers; writers use `*Superseded by X:*` for a part.
"""


class DecisionsIndexTest(unittest.TestCase):
    def test_a_superseded_line_after_the_lead_and_no_counts(self):
        # the review of #71: ONE-PROGRAM says it was replaced on the line after its lead; and a per-section count
        # would go wrong when two PRs each add an entry and merge cleanly
        new, _ = gen.build(SAMPLE)
        index = new[new.index(gen.START):new.index(gen.END)]
        self.assertIn("(#gamma-2026-11-02-replaced-later) · superseded", index)
        self.assertIn("(#delta-2026-11-03-the-one-that-stands) · amended", index)   # a part replaced, the rest stands
        self.assertIn("(#epsilon-2026-11-04-quotes-the-mark) · taken", index)      # a quoted mark marks nothing
        self.assertIn("(#omega-a-point-since-closed) · marked closed", index)
        self.assertIn("(#chi-half-closed-in-words) · marked closed", index)   # never "closed": the mark may cover a part
        self.assertIn("(#zeta-2026-11-05-lowercase-mark) · amended", index)
        self.assertIn("(#eta-2026-11-06-quoted-mid-span) · taken", index)
        # the Opus re-review of #71: a mark reads the same wherever the lines wrap
        self.assertIn("(#theta-2026-11-07-marked-on-its-own-line) · superseded", index)
        self.assertIn("(#iota-2026-11-08-a-lead-that-wraps-over-two-lines) · superseded", index)
        self.assertIn("(#kappa-2026-11-09-a-mark-that-starts-line-two) · amended", index)
        self.assertIn("(#lambda-2026-11-10-amended) · amended", index)
        self.assertIn("(#mu-2026-11-12-reversed) · amended", index)
        # the Sonnet review of 105aa23: a mark split by a line break still counts
        self.assertIn("(#phi-still-open-wraps) · raised", index)
        self.assertIn("(#nu-2026-11-13-a-wrapped-lowercase-mark) · amended", index)
        # the Opus review of 105aa23: a code span wrapped across a line neither hides a mark nor exposes a quoted one
        self.assertIn("(#rho-a-wrapped-code-span-then-a-mark) · marked closed", index)
        self.assertIn("(#xi-2026-11-14-a-wrapped-span-hides-no-mark) · amended", index)
        self.assertIn("(#omicron-2026-11-15-a-wrapped-span-exposes-no-quo) · taken", index)
        self.assertIn("(#psi-a-point-closed-in-part) · raised", index)             # *Still open:* keeps it raised
        self.assertNotRegex(index, r"\*\*[^*]+\*\* \(\d+\)")

    def test_the_index_in_the_document_is_current(self):
        text = gen.DOC.read_text(encoding="utf-8")
        new, problems = gen.build(text)
        self.assertEqual(problems, [], "run `python3 tools/gen_decisions_index.py`")
        self.assertEqual(new, text)

    def test_every_entry_is_in_the_index_once_with_a_status(self):
        text = gen.DOC.read_text(encoding="utf-8")
        a, b = text.index(gen.START), text.index(gen.END)
        listed = [line for line in text[a:b].split("\n") if line.startswith("- [")]
        bullets = [line for line in text[b:].split("\n") if gen.BULLET.match(line)]
        rows = [line for line in text.split("\n") if gen.ROW.match(line)]
        self.assertEqual(len(listed), len(bullets) + len(rows))
        self.assertTrue(all(line.rsplit(" · ", 1)[1] in ("raised", "marked closed", "taken", "amended", "superseded") for line in listed))

    def test_a_sample_gets_anchors_an_index_and_its_statuses(self):
        new, problems = gen.build(SAMPLE)
        self.assertTrue(problems)
        again, none = gen.build(new)
        self.assertEqual((again, none), (new, []))            # idempotent, and nothing left to say
        self.assertIn('| <a id="decision-1"></a>1 |', new)
        index = new[new.index(gen.START):new.index(gen.END)]
        self.assertIn("· superseded", index)                    # row 2 is struck through
        self.assertIn("(#decision-2) · superseded", index)
        self.assertIn("[ALPHA — an open point](#alpha-an-open-point) · raised", index)
        self.assertIn("a decision with a wrapped lead](#beta-2026-11-01-a-decision-with-a-wrapped-lead) · taken", index)
        ids = [m.group(1) for m in gen.ANCHOR.finditer(new)]
        self.assertEqual(len(ids), len(set(ids)))              # the repeated lead got its own anchor
        self.assertIn("beta-2026-11-01-a-decision-with-a-wrapped-lead-2", ids)   # the exact repeat id (review of #71)

    def test_a_duplicate_anchor_says_how_to_fix_it_and_the_write_fails(self):
        # the review of #71: rerunning the script cannot fix two equal anchors, so it must not claim to
        new, _ = gen.build(SAMPLE)
        doubled = new.replace('<a id="omega-a-point-since-closed"></a>', '<a id="alpha-an-open-point"></a>')
        with tempfile.TemporaryDirectory() as t, mock.patch.object(gen, "DOC", Path(t) / "DECISIONS.md"), \
                mock.patch.object(gen, "ROOT", Path(t)):
            gen.DOC.write_text(doubled, encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(gen.main([]), 1)
                self.assertEqual(gen.main(["--check"]), 1)
            self.assertIn("delete one of the duplicate `<a id>` tags", out.getvalue())
            self.assertEqual(gen.DOC.read_text(encoding="utf-8"), doubled)   # nothing written

    def test_an_existing_anchor_survives_an_edit_of_the_title(self):
        new, _ = gen.build(SAMPLE)
        edited = new.replace("an open point.", "a re-titled open point.")
        again, problems = gen.build(edited)
        self.assertIn('<a id="alpha-an-open-point"></a>', again)
        self.assertEqual(len(problems), 1)                     # only the index is stale, no anchor was made anew
        self.assertEqual(gen.build(again)[1], [])


if __name__ == "__main__":
    unittest.main()
