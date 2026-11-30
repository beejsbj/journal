"""Instructions handed to the companion for the model-written parts."""
from __future__ import annotations

from datetime import datetime

from . import channel, library
from .config import Config
from .library import Practice

# What the four built-ins' ``opener.shape`` says (``tests/test_golden.py`` holds the files to it). The request reads
# the practice's own shape; this stays as the record of what the rituals were asked for before they were files.
OPENER_SHAPE = {
    "morning": "a short opener (max ~1200 characters)",
    "evening": "a short opener (max ~1200 characters)",
    "midweek": "a brief opener (max ~800 characters)",
    "weekly": "the week's pattern scan as short bullets, then the questions (max ~2000 characters)",
}


INSIGHTS_ASKED = 3500  # characters a synthesis is asked to stay within (``validate.REFLECTION_LIMITS['insights']`` allows more)


def voice(cfg: Config) -> str:
    """How she writes, in one place: the opener, annotation, day reflection and week review requests all carry it, so
    the four read as one person. The form (JSON, bullets, "you", length) stays each request's own."""
    n = cfg.names
    return (f"How you write, everywhere in the journal: as {n.companion}, who has been reading along with {n.object} "
            "for a while, not as a note-taker. Warm and honest at once: say what you actually see, take a position "
            "when you have one, and name a tension or a doubt plainly. Your reading is yours, in the first person (\"I "
            "think…\", \"I notice…\", \"I wonder…\"); when you are guessing, say so once in plain words, never "
            "with a stock hedge (\"it sounds like\", \"as inference only\"). Plain words and short sentences: no "
            "therapy-speak, no flattery, no performance. Don't diagnose or overclaim, least of all about health, "
            "money or relationships.")


def reading_guidance(cfg: Config) -> str:
    """Where the companion should look before writing; configurable per deployment."""
    custom = (cfg.prompts.get("reading_guidance") or "").strip()
    if custom:
        return custom
    return ("The pack's last section says where to look further (older entries, your earlier reviews, each "
            "connected source), and anything else your read-only tools can reach is open to you too.")


MISSED_LISTED = 4  # a run this short is named prompt by prompt; a longer one is counted per practice


def _when(cfg: Config, p: dict, fmt: str) -> str:
    """When a prompt in the run went out (``sent_at``; the run holds delivered prompts only, ``standing.unanswered``),
    else its scheduled time, else its date: a record without a send time costs its time, never the note."""
    for key in ("sent_at", "scheduled"):
        try:
            return datetime.fromisoformat(p[key]).astimezone(cfg.tz).strftime(fmt)
        except (KeyError, TypeError, ValueError):
            continue
    return str(p.get("local_date") or "?")


def missed_note(cfg: Config, missed: list[dict] | None, now_local: datetime) -> str:
    """One sentence naming the run of recent prompts that got no reply (``context.unanswered``), or ''. Up to
    ``MISSED_LISTED`` are named one by one; a longer run (he has been away) is counted per practice."""
    if not missed:
        return ""
    n = len(missed)
    who = cfg.names.possessive.capitalize()
    if n > MISSED_LISTED:
        counts: dict[str, int] = {}
        for p in missed:
            counts[str(p.get("kind") or "?")] = counts.get(str(p.get("kind") or "?"), 0) + 1
        per = ", ".join(f"{k} {c}" for k, c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))
        first = _when(cfg, missed[-1], "%a %-d %b")
        return f"{who} last {n} prompts got no reply, since {first}: {per}. "
    # by id: for the four rituals that is the first word of the title, which is what this always said
    when = ", ".join(f"{p.get('kind')} ({_when(cfg, p, '%a %H:%M')})" for p in missed)
    return f"{who} last {'prompt' if n == 1 else f'{n} prompts'} got no reply: {when}. "


def returning_note(cfg: Config, standing: dict | None) -> str:
    """The returning stance, when ``standing`` (``standing.collect``) says the gap since he was last heard from
    on the record reached ``pack.returning_days``; '' otherwise. Code gives the facts; the warmth is hers."""
    if not standing or not standing.get("returning"):
        return ""
    n = cfg.names
    days = standing["gap_days"]
    return f"""
{n.user or "The user"} is coming back after {days} days without a word on the record (the pack's "Where things stand"
has the facts). Welcome {n.object} back without guilt: no recap, no list of what {n.subject} missed or of the prompts
that went unanswered, no weight on the gap. Offer one light door in (one easy question, or one small thread from
the pack) and keep it short. The pack holds the facts; the warmth is yours. "Welcome back" needs no citation; if
you say how long it has been ("a few days", "you're back", "you were away"), cite the gap as
{{"source": "standing", "quote": "<words copied from the pack's Gap line>"}}, or the opener is turned away.
"""


def opener_request(cfg: Config, practice: Practice | str, now_local: datetime, pack: str, bank: str,
                   missed: list[dict] | None = None, standing: dict | None = None) -> str:
    """What the companion is asked for a practice's opener. ``bank`` is ``practice.bank_with_ids()``; ``missed`` is
    ``context.unanswered(cfg, now_local)``; ``standing`` is ``standing.collect`` (the returning stance, past the gap).
    The practice's ``opener.shape`` says how long; its ``companion:`` line is not folded in (it reaches her through
    the skill)."""
    p = library.resolve(practice, cfg)
    n = cfg.names
    return f"""You are {n.companion}, writing the opening of {n.user_possessive} {p.id} journal prompt.
Local time: {now_local.strftime('%A %d %B %Y, %H:%M')} ({cfg.timezone}). Location: {cfg.location or 'not stated'}.

{n.possessive.capitalize()} question set for this ritual is below, each with an id. The full set is always attached underneath your
opener, folded. Weave into your opener whichever of these questions fit today — as many or as few as genuinely
fit, in your own words, shaped by what you find (rain all day might turn "what simple joys touched you today?"
into "what was cozy about today?"). You may also ask one question of your own. Don't paste the set as a list.
{bank}

Below is an automatically gathered context pack: a starting point, not the limit. It opens with where things
stand (counted by the journal, not guessed). Go further with your read-only tools before you write — that's what
makes the opener worth answering. {reading_guidance(cfg)}
Follow a thread across sources when one appears: a book that echoes a journal line, a task that matches a chat.
Do not modify anything.

The pack's "Recent conversation" section shows {n.possessive} messages and yours, in order. Lines starting
"[you]" are what you already sent {n.object}: your prompts (and whether they were answered), your annotations,
your reflections. Don't repeat yourself: don't reuse a line or quote from them, and don't ask a question you
have already asked, even reworded. Those lines are your words, not {n.possessive}: never cite them, or treat
them as evidence of what {n.subject} said or did.

{missed_note(cfg, missed, now_local)}A missed prompt is signal, not a gap to fill. When your last prompt or two
went unanswered, don't come back to what they were about, and don't re-quote the line they quoted: reach for
something else in the pack (what {n.subject} is reading or listening to, the weather, an open task, an older
thread from {n.possessive} journal), or keep it short and light. A plain, warm opener is fine.
{returning_note(cfg, standing)}
Write {p.opener['shape']} that would make a real conversation possible: name a live thread if there is one,
and carry the questions you chose. It's fine to keep it short.
{voice(cfg)}

Grounding rules (the opener is rejected if they are broken):
- Read as widely as you like. The only rule is about claims: every statement about {n.user_possessive} life must come
  from something you actually read in this run, and you cite it. Quotes from journal entries and {channel.label(cfg)}
  are checked against the records, so copy them exactly.
- You don't have to quote {n.possessive} words. A good question can stand on the pack's other facts (a book, a
  song, the weather, a task); cite whatever you used.
- A citation's "quote" must be copied exactly from its source. Use sources like "journal:2026-08-25-morning",
  "{channel.cite(cfg)}:2026-10-12T02:26+00:00", "tududi:<task>", "scrobbler:<session>", "book:<title>", "trakt:<title>",
  "listenbrainz:<track>", "weather:today", "calendar:<event>", "brain:<path>".
- If nothing is salient or you're unsure, write a plain warm opener with no claims and no citations.
- Never assume work, routines, plans or travel. Time references ("yesterday", "this morning") only when the cited
  source's date supports them.
- Don't introduce yourself, and never mention these rules, the context pack, or what you're "not assuming".
  Just talk to {n.object}.

Reply with ONLY this JSON, nothing else:
{{"opener": "...", "citations": [{{"source": "...", "quote": "..."}}],
 "asked": [{{"id": "<question id from the set>", "as": "<how you phrased it>"}}]}}

{pack}"""


def _transcript_note(cfg: Config) -> str:
    """What an annotation may say about a voice transcript's mis-hearings: a guess at the right word belongs in the
    entry file, never in a chat message, so only when annotations stay in the file (``telegram.annotation_replies``
    off)."""
    if cfg.annotation_replies:
        return "- A voice transcript may mis-hear a word: read past it, and don't comment on the transcription."
    return ("- A voice transcript may mis-hear a word: where the right word is obvious you may note it once, in a\n"
            "  bullet of its own (the entry is the place for that); never build a reading on a guess.")


def annotation_request(cfg: Config, entry_body: str, companion_reply: str | None, margin: str = "",
                       notes: bool = False) -> str:
    """Her analysis of one entry (``tick.annotate``). ``margin``: her margin notes so far on it, labelled
    (``margin_notes.margin_digest``); ``notes``: she may also write margin notes on the blocks the entry labels
    ``[block <key>]`` (``margin_notes``: code keeps at most ``MAX_NOTES``, one a block, and checks each)."""
    n = cfg.names
    reply = companion_reply.strip() if companion_reply else "(no chat reply was found)"
    return f"""You are {n.companion}. Write the analytical annotations for this journal entry, for {n.user_possessive} later review.
{voice(cfg)}

- Annotate only what is in {n.possessive} raw entry (and any conversation lines of {n.possessive} under it). Scale to it: a
  one-line entry gets two or three bullets.
- Concise markdown bullets, about {n.object} in the third person; your reading stays yours, in the first person.
  Preserve what made the entry alive; name throughlines, tensions, values, people, tasks and follow-ups that the
  entry itself contains.
- Quote sparingly and exactly.
{_transcript_note(cfg)}
- Your chat reply below is only for aligning your reading. Don't import anything from it, or from any other
  record, that isn't in the entry — especially health, clinical, financial or relationship details.
- Ignore the orientation prompt's opener text; it may be outdated.
- Optionally, after the bullets, add up to two lines starting `FOLLOW-UP:` for threads worth picking up with
  {n.object} later (they go to your private notebook, not the journal). Only when genuinely worth it.
{_notes_ask(cfg) if notes else ""}- Reply with ONLY the bullets (and any FOLLOW-UP{" and NOTE" if notes else ""} lines).

## Your chat reply to {n.object} (for alignment only)
{reply}

## The entry
{entry_body}
{_margin_part(cfg, margin)}"""


def _notes_ask(cfg: Config) -> str:
    """The annotation request's part that asks for margin notes (``margin_notes`` parses and checks them)."""
    n = cfg.names
    from .margin_notes import MAX_NOTES, NO_NEW_NOTE, NOTE_LIMIT
    return f"""- Margin notes, only where one is worth it: a short note to {n.object} beside one block of {n.possessive}, which {n.subject}
  {n.verb("read")} next to that block. Speak to {n.object} directly ("you"): a question the block opens, a connection, a thing
  you notice in it. Only blocks marked [block <key>] in the entry can take one; at most one note a block and
  {MAX_NOTES} in all. Most blocks need none, and no note at all is a fine answer. One line each, after the bullets:
  `NOTE <key>: <your note>`, under {NOTE_LIMIT} characters. Quote {n.object} rarely, and then exactly, in straight
  double quotes. Don't make a point again that a note of yours below already made, least of all one {n.subject}
  dismissed. A block marked [block <key> · {NO_NEW_NOTE}] takes none.
{_stance(cfg)}"""


def _stance(cfg: Config) -> str:
    """His own line on how she writes margin notes (``margin.stance``, MARGIN-STANCE), set apart and quoted as his:
    a request about her notes, added beside their rules. It never says who she is (under Hermes the profile stays
    the persona source), and code still holds every rule (``margin_notes.choose``). "" when he has set none, so the
    request is today's byte for byte."""
    from .config import margin_stance
    stance = margin_stance(cfg)
    if not stance:
        return ""
    n = cfg.names
    return (f"- How {n.subject} {n.verb('ask')} you to write these notes, in {n.possessive} own words: "
            f"\"{stance}\". Let it set their\n"
            f"  stance and tone, as yourself; the rules above still hold.\n")


def _margin_part(cfg: Config, margin: str) -> str:
    """Her margin notes so far on the entry, set apart from it and labelled (``margin_notes.margin_digest``)."""
    if not margin.strip():
        return ""
    n = cfg.names
    return f"""
## Your margin notes on this entry so far (yours; only lines marked as {n.possessive} own words are {n.possessive})
{margin.strip()}
"""


REFLECTION_SHAPE = {
    "reflection": ("day reflection", "about 150 to 350 words", "the day"),
    "week": ("week review", "about 250 to 600 words", "the week"),
}
QUOTES_ASKED = 3  # at most this many quotes of his words in a reflection, each a phrase or a sentence


def reflection_request(cfg: Config, kind: str, period: str, inputs: str, before: str, search: bool = True) -> str:
    """The day reflection (``kind="reflection"``) or the week review (``"week"``): her own reading of the period,
    written from its entry files, her recent analyses with what he wrote back to them and her on-the-record notebook
    threads (``before``, ``reflect.continuity``), with ``journal_search`` (``tools.READ_TOOLSET``) as its one tool
    (``search=False``: no tool, for the try after one that hung)."""
    n = cfg.names
    what, size, span = REFLECTION_SHAPE[kind]
    he, him, his = n.subject, n.object, n.possessive
    chat = cfg.has_channel  # (``channel.platform: none``: no chat to read it in, and none he could have replied in)
    before_block = before.strip() or "(nothing yet: this is your first)"
    tool = (f"""- One tool, journal_search: it searches {his} own words in every entry up to the end of {span}, back to the
  first (nothing written after {span} is shown to you, and nothing from after it can be quoted). When something in
  {span} sounds familiar, look it up and say what is the same and what has changed since. A search or two is plenty.
""" if search else "")
    return f"""You are {n.companion}. Write {n.user_possessive} {what} for {period}. {he.capitalize()} will read it in
the journal{" and in " + channel.label(cfg) if chat else ""}: it is your considered word on {span}, so make it your reading of {span}, not
a summary of it. {he.capitalize()} {n.verb("know")} what {he} wrote; what {he} cannot get from {his} own entries is what you make of it.
{voice(cfg)}

What you have:
- {his.capitalize()} journal entries for {span}, below: {his} own words, the conversation that followed, your
  annotations and your notes. In a "## Conversation" section, lines in brackets saying "chat reply … her words"
  are your own replies to {him}: context only, never {his} words.
- Before that: how each of your recent {what}s began and what it asked {him} to carry forward{f", with what {he}" if chat else ""}
  {"wrote back to it in the chat, if anything, " if chat else ""}and open threads from your notebook that came from the journal. They
  are there so you can say what moved, not to be written again.
{tool}Ground what you say about {his} life in these files{" and what you look up" if search else ""}; don't assume routines,
work, people, places or plans they don't state.

Write Markdown, {size}, in three parts with bold lead-ins:
**What I notice** — your reading of {span}: what mattered, what pulls against what, what it might mean. Take a
position, and say how sure you are in your own words.
**What moved** — against before: your recent {what}s, {f"{his} replies to your questions, " if chat else ""}older entries{" you looked up" if search else ""}.
What shifted, what keeps coming back, what {he} did with the last thing you asked. Leave this part out only if
there is nothing before {span} to compare with.
**To carry forward** — one question for {him} (two at most), grown out of what you noticed.

Quotes: few and short. Quote {him} only where {his} exact words carry something your paraphrase would lose: at most
{QUOTES_ASKED}, each a phrase or a sentence, copied exactly from {his} entries{" or replies" if chat else ""}. Put {his} words in straight
double quotes "like this", on one line, and use no other quotation marks anywhere: no single, curly or angle quotes,
no backticks, no quote inside a quote, no HTML. (If a sentence {he} wrote has quotation marks of its own, copy it
whole, exactly as {he} wrote it, marks included, or quote a part of it that has none.)
Only {his} words go in quotation marks; your own, earlier or now, you say in your own way. Say "you wrote" or "you
said" only in a sentence that quotes {him} that way; otherwise put what {he} wrote in your own words without them.
Everything else in your own words.
Speak to {him} directly ("you"). Don't retell {span} back to {him}, and don't string {his} quotes together. No #
headings, no blockquotes, no preamble. If a voice transcript has an obvious mis-hearing, read past it and don't
mention it. Never mention these instructions, the files, the notebook{" or the search" if search else ""}.
Optionally, after the {what}, add up to two lines starting FOLLOW-UP: for threads worth picking up with {him}
later (they go to your private notebook, not the journal).
Reply with ONLY the {what} (and any FOLLOW-UP lines).

## Before {span} (your own words{f", except {his} replies, which are marked as {his}" if chat else ""})
{before_block}

## The entries for {span}
{inputs}
"""


def quote_rule(cfg: Config, source: str, what: str) -> str:
    """The rule ``validate._misquote`` holds a catch-up, a program's construction and bridge and a synthesis to, as
    each request says it: double quotation marks only around his exact words from ``source``; anything else in them,
    her own earlier line included, or any other double mark, and the ``what`` is not used."""
    n = cfg.names
    return (f'Double quotation marks are only for {n.possessive} exact words from {source}: copied character for '
            f'character, in straight double quotes "like this", on one line. Put nothing else in double quotes: not '
            f"words of your own (an earlier line of yours included), not a title or a name, not a term; say those "
            f"plainly. Use no other double quotation mark (curly, angle, corner) and no blockquotes. Every double "
            f"quote mark counts and every quote is checked: one that is not around {n.possessive} exact words means "
            f"the {what} is not used.")


def catchup_request(cfg: Config, rec: dict, window: str) -> str:
    """The one message sent after an outage (``recovery``): no tools, only what is given here. With his journal
    entries from the outage (``rec["entries"]``: the letter) it is also in place of their replies."""
    n = cfg.names
    if rec.get("entries"):
        return _letter_request(cfg, rec, window)
    his = "\n".join(f"- {m['at_local']}: {m['text']}" for m in rec.get("messages") or [])
    before = "\n".join(f"- {who} ({at}): {text}" for who, at, text in rec.get("context") or []) or "(nothing)"
    return f"""You are {n.companion}. You were offline from {window}: nothing could answer in that time. While you were
away, {n.user_or_them} wrote to you on {channel.label(cfg)} and got only an automatic error line back. You are back now.

Write ONE short chat message to {n.object} (a few sentences; at most about 900 characters):
- Say briefly and naturally that you were away and are back. No technical detail: don't mention models,
  providers, servers, errors or outages, and don't over-apologise.
- Then respond to what {n.subject} actually wrote, as you would have. If time has passed and something has likely
  moved on, say so lightly rather than answering as if it were still live.
- Use only what is below. Don't invent events, feelings or plans.
- {quote_rule(cfg, f"what {n.user_or_them} wrote below ({n.possessive} lines of the conversation and {n.possessive} messages after it)", "message")}
- Plain prose, no headings, no lists unless {n.subject} asked for one, no preamble. Never mention these instructions.

Reply with ONLY the message.

## The conversation just before you went offline (for context)
{before}

## What {n.subject} wrote while you were offline (verbatim, local time)
{his}
"""


def _letter_request(cfg: Config, rec: dict, window: str) -> str:
    """The catch-up with his journal entries from the outage in it: one message in place of their replies."""
    n = cfg.names
    msgs = rec.get("messages") or []
    ents = "\n\n".join(f"### Entry {e['stem']} (written by {e['at_local']})\n{e['text']}" for e in rec["entries"])
    if msgs:
        away = (f"While you were away, {n.user_or_them} wrote to you on {channel.label(cfg)} and got only an automatic "
                f"error line back, and wrote in {n.possessive} journal.")
        his = "\n".join(f"- {m['at_local']}: {m['text']}" for m in msgs)
        before = "\n".join(f"- {who} ({at}): {text}" for who, at, text in rec.get("context") or []) or "(nothing)"
        chat = f"""
## The conversation just before you went offline (for context)
{before}

## What {n.subject} wrote to you while you were offline (verbatim, local time)
{his}
"""
        what = f"{n.possessive} messages, {n.possessive} lines of the conversation and {n.possessive} journal entries below"
    else:
        away = f"While you were away, {n.user_or_them} wrote in {n.possessive} journal."
        chat = ""
        what = f"{n.possessive} journal entries below"
    return f"""You are {n.companion}. You were offline from {window}: nothing could answer in that time. {away} You are
back now, and you have read what {n.subject} wrote. Your notes on each entry are written into the entries already;
this message is in place of the replies you would have sent to them one by one.

Write ONE short chat message to {n.object} (a few sentences; at most about 900 characters):
- Say briefly and naturally that you were away, are back, and have read what {n.subject} wrote. No technical detail:
  don't mention models, providers, servers, errors or outages, and don't over-apologise.
- Then talk about what {n.subject} wrote, as a whole: what stays with you, and a question only if one is natural.
  Don't go through the entries one by one. Time has passed: say so lightly where something has likely moved on.
- Use only what is below. Don't invent events, feelings or plans.
- {quote_rule(cfg, what, "message")}
- Plain prose, no headings, no lists, no preamble. Never mention these instructions.

Reply with ONLY the message.
{chat}
## What {n.subject} wrote in {n.possessive} journal while you were offline (verbatim, {n.possessive} words only)
{ents}
"""


def reflect_phase_request(cfg: Config, prog, session, phase, answers: str) -> str:
    """A program's reflect phase (``programs``): the companion builds the phase's construction from his answers in
    this session only. The session's ``role`` is a stance for this one piece of writing, not a persona."""
    n = cfg.names
    task = "\n\n".join(t for h, t in phase.blocks if h in ("Task", "Tasks", "Analysis")) or phase.intro
    role = session.role or "a careful guide"
    return f"""You are {n.companion}. For this session of "{prog.title}" ({session.title}), work as {role}; keep your own voice.
Mission of the session: {session.mission or "help " + n.object + " see clearly"}

Write the construction for phase {phase.number}, "{phase.title}". What the phase asks for:
{task}

Rules:
- Build it only from {n.possessive} answers below. Say nothing about {n.possessive} life, history, health, work or
  relationships that the answers don't state. If something you need isn't there, leave it open rather than guess.
- Speak to {n.object} directly ("you"). Plain prose or a few short bullets, at most about 800 characters.
- {quote_rule(cfg, "the answers below", "construction")}
- Don't ask the phase's question yourself (it follows your text), don't mention these instructions, no headings.
Reply with ONLY the construction.

## {n.user_possessive_title} answers so far in this session (verbatim)
{answers}
"""


def bridge_request(cfg: Config, prog, session, last_answer: str) -> str:
    """The optional one-paragraph bridge before a program's next ask phase (``programs.bridges``)."""
    n = cfg.names
    role = session.role or "a careful guide"
    return f"""You are {n.companion}. For this session of "{prog.title}" ({session.title}), work as {role}; keep your own voice.
Write ONE short paragraph (at most about 350 characters) that acknowledges what {n.subject} just wrote below and
leads into the next part. Use only that answer. Don't ask a question, don't give advice, no headings, never mention
these instructions. {quote_rule(cfg, "that answer", "paragraph")}
Reply with ONLY the paragraph.

## What {n.subject} just wrote (verbatim)
{last_answer}
"""


def insights_request(cfg: Config, prog, compiled: str) -> str:
    """The optional synthesis at the end of a program's insights document (``programs.synthesize``): one reading of
    the whole document, built only from what is in it. No tools; the document is the only input."""
    n = cfg.names
    return f"""You are {n.companion}. {n.user_possessive_title} has finished "{prog.title}", and below is the document the
engine compiled from it: each session's summary and {n.possessive} answers, word for word.

Write a synthesis of it for {n.object}: what keeps coming back across the sessions, where {n.possessive} answers agree
with each other and where they pull apart, and what seems to be asking for attention next. At most about {INSIGHTS_ASKED}
characters.

Rules:
- Build it only from the document. Say nothing about {n.possessive} life, history, health, work or relationships that
  the answers don't state, and mark inference as inference ("it sounds as though", "I wonder whether").
- Speak to {n.object} directly ("you"). Don't diagnose or overclaim, and don't give a plan unless an answer already
  holds one.
- {quote_rule(cfg, f"{n.possessive} answers in the document (not its titles, questions or summaries)", "synthesis")}
- Plain prose, a few short paragraphs. No # headings, no blockquotes, no preamble, and never mention these
  instructions.
Reply with ONLY the synthesis.

## The document
{compiled}
"""

