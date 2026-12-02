"""The ``journal`` command line.

    journal [--config FILE] [--hermes-home DIR] <command>

    tick                     one scheduler tick: send due practices, fold, annotate, reply, prune
    send <id>                send a practice now (any id in the library; waits for a running tick); --dry-run previews
    open <id>                show a practice as you would write it (its opener, its questions, the slot it fills);
                             writes nothing
    write [<id>] [-]         write your words: for a practice (into the slot it fills), else a note; --entry STEM adds
                             to an entry already written; --at TIME backdates. From $EDITOR as git commit does, or
                             from stdin (piped, or `-`)
    sweep                    capture replies the gateway hook missed (busy path), from the sessions DB
    backfill-conversations   save past chat (both sides) into the journal by the thread rules; dry run by default
    status                   last tick, due rituals, open prompts, notebook, recent errors
    today                    the today block the companion gets at the start of a thread (--json: the data)
    doctor                   configuration, journal root, token, sources (and Hermes cron when under Hermes)
    practices                the practice library: list, show <id>, validate [FILE…], render <id|FILE>, fork <id>,
                             reset <id> (back to the shipped built-in), diff <id> (the default against your edit)
    config                   settings the person may change: list | get KEY | set KEY VALUE (the web app's allow-list);
                             diff --overlay FILE: where the live config file and a deployment's overlay disagree
    serve                    the private web app and its API (foreground); serve pair | token --rotate | check,
                             serve --print-unit (the systemd user unit from this config)
    program                  programs and situational sessions: start <id> [--session N], next|skip|back|pause|resume|
                             abandon [RUN], status, settle RUN, insights [RUN|ID]
    mcp                      the journal's tools for an MCP client (Claude Desktop, Claude Code, …) over stdio;
                             needs the optional extra journal[mcp]
    migrate-config           convert an old journal.json (read-only on the source); a `schedule` block becomes forked
                             practice files
    migrate-state            copy an old state directory (never moves)

Exit codes: 0 ok; 1 a check or delivery failed; 2 unusable configuration or arguments.
"""
from __future__ import annotations

import argparse
import contextlib
import html
import json
import os
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import __version__
from . import config as jconfig


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="journal", description="Deterministic guided journaling over a chat.")
    p.add_argument("--version", action="version", version=f"journal {__version__}")
    p.add_argument("--config", metavar="FILE", help="JSON config file (default: $JOURNAL_CONFIG, the Hermes "
                                                    "`config_file` setting, or ~/.config/journal/config.json)")
    p.add_argument("--hermes-home", metavar="DIR", help="Hermes profile home to read settings and state from "
                                                        "(default: $HERMES_HOME; unset = standalone)")
    subs = p.add_subparsers(dest="command", metavar="<command>")
    t = subs.add_parser("tick", help="Run one tick (what the scheduler runs every few minutes)")
    t.add_argument("--dry-run", action="store_true", help="Preview due sends; change nothing")
    subs.add_parser("sweep", help="Capture journal replies the gateway hook missed (reads the Hermes sessions DB)")
    add_backfill_parser(subs)
    s = subs.add_parser("send", help="Send a practice now")
    s.add_argument("ritual", metavar="ID", help="a practice id (journal practices list)")
    s.add_argument("--dry-run", action="store_true", help="Print the message instead of sending it")
    s.add_argument("--hold-off-record", action="store_true",
                   help="Send nothing while a bare /x window is open (a send a script or a model asks for)")
    op = subs.add_parser("open", help="Show a practice as you would write it: its opener, its questions, and the "
                                      "slot your words would fill (writes nothing)")
    op.add_argument("practice", metavar="ID", help="a practice id (journal practices list)")
    op.add_argument("--json", action="store_true")
    wr = subs.add_parser("write", help="Write your words: for a practice, into the slot it fills; with no id, a note; "
                                       "from $EDITOR, or from stdin")
    wr.add_argument("practice", metavar="ID", nargs="?", help="a practice id; leave it out for a note; `-` reads stdin")
    wr.add_argument("dash", metavar="-", nargs="?", choices=["-"], help="read the words from stdin")
    wr.add_argument("--entry", metavar="STEM", help="add to an entry already written (2026-10-14-evening)")
    wr.add_argument("--at", metavar="TIME", help="when you wrote them: an ISO time (with or without its offset) or "
                                                 "HH:MM (the latest such time not ahead of now), in the journal's time zone")
    st = subs.add_parser("status", help="Show what the journal is doing")
    st.add_argument("--json", action="store_true")
    td = subs.add_parser("today", help="Print the today block the companion gets at the start of a thread")
    td.add_argument("--json", action="store_true", help="The data behind it (what GET /today will serve)")
    d = subs.add_parser("doctor", help="Check that everything the journal needs is in place")
    d.add_argument("--json", action="store_true")
    d.add_argument("--deep", action="store_true",
                   help="Also run each enabled context source once and count how the newest 50 chat rows read")
    ob = subs.add_parser("ops", help="The operator's notice: open incidents, or one pass now (`ops check`)")
    obs = ob.add_subparsers(dest="ops_command", metavar="<ops command>")
    obst = obs.add_parser("status", help="How notices are delivered and the incidents open (the default)")
    obst.add_argument("--json", action="store_true")
    obc = obs.add_parser("check", help="Judge every incident now and deliver what is due; the one pass that can see "
                                       "a tick that stopped (run it from a scheduler other than the tick's)")
    obc.add_argument("--dry-run", action="store_true", help="Print what would be filed; write and send nothing")
    add_practices_parser(subs)
    add_serve_parser(subs)
    add_program_parser(subs)
    subs.add_parser("mcp", help="Serve the journal's tools to an MCP client over stdio (needs journal[mcp])")
    add_config_parser(subs)
    mc = subs.add_parser("migrate-config", help="Convert an old journal.json to the new format")
    mc.add_argument("--from", dest="src", required=True, metavar="FILE")
    mc.add_argument("--to", dest="dest", metavar="FILE", help="Write here (default: print to stdout)")
    mc.add_argument("--merge", metavar="FILE", help="JSON overlay applied on top (deployment values)")
    mc.add_argument("--force", action="store_true", help="Overwrite --to if it exists")
    mc.add_argument("--practices-dir", metavar="DIR",
                    help="Where a `schedule` block's forked practice files go (default: where the new config "
                         "puts practices_dir; written only with --to). If that is not where the config would "
                         "point, it is recorded in the new config")
    ms = subs.add_parser("migrate-state", help="Copy an old state directory into the new one")
    ms.add_argument("--from", dest="src", required=True, metavar="DIR")
    ms.add_argument("--to", dest="dest", metavar="DIR", help="Default: the configured state dir")
    ms.add_argument("--force", action="store_true", help="Replace existing files (kept as .bak-<time>)")
    ms.add_argument("--no-lock", action="store_true", help="Don't wait for the old tick/ledger locks")
    return p


def add_backfill_parser(subs) -> None:
    b = subs.add_parser("backfill-conversations", help="Save past chat into the journal by the conversation rules "
                                                       "(a dry run unless --write)")
    b.add_argument("--since", required=True, metavar="YYYY-MM-DD", help="Local date to start from")
    mode = b.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="List what would be written (the default)")
    mode.add_argument("--write", action="store_true", help="Write it")


def add_practices_parser(subs) -> None:
    pr = subs.add_parser("practices", help="List, show, check, render, fork or reset practice definitions")
    ps = pr.add_subparsers(dest="practices_command", metavar="<action>")
    li = ps.add_parser("list", help="Every practice: built-ins and your own files, with problems")
    li.add_argument("--json", action="store_true")
    sh = ps.add_parser("show", help="One practice: schedule, opener, questions with their ids")
    sh.add_argument("practice", metavar="ID")
    sh.add_argument("--json", action="store_true")
    va = ps.add_parser("validate", help="Check practice files (default: everything in the practices directory)")
    va.add_argument("files", nargs="*", metavar="FILE")
    re_ = ps.add_parser("render", help="Print the canonical Markdown of a practice (an id, or a file to tidy)")
    re_.add_argument("target", metavar="ID|FILE")
    fo = ps.add_parser("fork", help="Copy a built-in (a practice, program or situational one) into the practices "
                                    "directory to edit it in place")
    fo.add_argument("practice", metavar="ID")
    rs = ps.add_parser("reset", help="Remove your edit of a built-in: the shipped one applies again")
    rs.add_argument("practice", metavar="ID")
    df = ps.add_parser("diff", help="Your edit of a built-in against the shipped default, and what changed in the "
                                    "default since you edited it")
    df.add_argument("practice", metavar="ID")


def add_config_parser(subs) -> None:
    cf = subs.add_parser("config", help="List, read or change the settings the web app's Settings page may change")
    cs = cf.add_subparsers(dest="config_command", metavar="<action>")
    li = cs.add_parser("list", help="Every setting: its value, the layer that owns it, and whether it can be changed")
    li.add_argument("--json", action="store_true")
    ge = cs.add_parser("get", help="One setting (or a group such as windows)")
    ge.add_argument("key", metavar="KEY", help="dotted, as in `journal config list`")
    ge.add_argument("--json", action="store_true")
    se = cs.add_parser("set", help="Change a setting in the config file (checked exactly as the web app checks it)")
    se.add_argument("key", metavar="KEY")
    se.add_argument("value", metavar="VALUE", help="JSON (5, true, '{\"lat\": 1, \"lon\": 2}') or, when it is not "
                                                    "JSON, plain text (Europe/London)")
    se.add_argument("--json", action="store_true")
    di = cs.add_parser("diff", help="Where the live config file and a deployment's overlay disagree (reads both, "
                                    "writes neither; secrets show only as differing)")
    di.add_argument("--overlay", metavar="FILE", help="the overlay the live config was built from")
    di.add_argument("--json", action="store_true")


CONFIG_ACTIONS = ("list", "get", "set", "diff")
PRACTICE_ACTIONS = ("list", "show", "validate", "render", "fork", "reset", "diff")
PROGRAM_ACTIONS = ("start", "next", "skip", "back", "pause", "resume", "abandon", "status", "settle", "insights",
                   "refresh-summary")


FACE_HELP = ("Asked for on a face (what the web app sends), not in the chat: a chat send it causes waits while a "
             "bare /x holds the chat off the record, and next or skip move on from a phase still owed to the chat")


def add_program_parser(subs) -> None:
    pr = subs.add_parser("program", help="Programs and situational sessions: start, move on, pause, status, insights")
    ps = pr.add_subparsers(dest="program_command", metavar="<action>")
    st = ps.add_parser("start", help="Start a program (or resume its run): an id or alias from `program status`")
    st.add_argument("target", metavar="ID")
    st.add_argument("--session", type=int, metavar="N", help="Jump to session N")
    st.add_argument("--new", action="store_true", help="Only if the program has no run in progress (what the web "
                    "app sends, so two requests at once start one run)")
    st.add_argument("--face", action="store_true", help=FACE_HELP)
    for name, what in (("next", "Move the run on to the next phase now"), ("skip", "Skip the open phase"),
                       ("back", "Send the previous phase again"), ("pause", "Pause the run"),
                       ("resume", "Resume a paused run"), ("abandon", "End the run where it is (its entries stay)")):
        a = ps.add_parser(name, help=what)
        a.add_argument("target", nargs="?", metavar="RUN", help="A run id (default: the run last active)")
        if name == "resume":
            a.add_argument("--paused", action="store_true", help="Only if the run is on a break")
        if name in ("next", "skip", "back"):
            a.add_argument("--expect", metavar="S:P:V", help="Only if the run is still at session S, phase P, "
                           "visit V (the phase the command was given for); otherwise do nothing")
        if name in ("next", "skip", "back", "resume"):
            a.add_argument("--face", action="store_true", help=FACE_HELP)
    se = ps.add_parser("settle", help="Wait programs.settle_minutes, then move the run on if he has gone quiet")
    se.add_argument("target", metavar="RUN")
    se.add_argument("--now", action="store_true", help="Check at once instead of waiting first")
    ins = ps.add_parser("insights", help="Compile the insights document of a run (or of a program's latest run)")
    ins.add_argument("target", nargs="?", metavar="RUN|ID")
    rs = ps.add_parser("refresh-summary", help="Write a completed session's ## Summary again from his words as they "
                       "are now (what the web app spawns after he edits a phase answer)")
    rs.add_argument("target", metavar="RUN")
    rs.add_argument("--session", type=int, required=True, metavar="N")
    s = ps.add_parser("status", help="The programs in the library and the runs in progress")
    s.add_argument("--json", action="store_true")
    for sub in ps.choices.values():
        sub.add_argument("--notify", action="store_true", help=argparse.SUPPRESS)  # errors go to the chat


def _notify(cfg: jconfig.Config, text: str) -> None:
    """Tell him in the chat (a spawned ``/next`` that could not run): best effort, plain text. No chat, no note."""
    if not cfg.has_channel:
        return
    try:
        cfg.channel().send(cfg.chat_id, html.escape(text, quote=False))
    except Exception:  # noqa: BLE001 - the log has it
        pass


def program(args, cfg: jconfig.Config) -> int:
    """``journal program …``: every transition waits for the tick's lock (``programs.locked``)."""
    import time

    from . import programs, tick
    action = getattr(args, "program_command", None)
    if action not in PROGRAM_ACTIONS:
        print("usage: journal program {" + ",".join(PROGRAM_ACTIONS) + "}", file=sys.stderr)
        return 2
    target = getattr(args, "target", None)
    notify = getattr(args, "notify", False)
    if action == "status":
        if getattr(args, "json", False):
            print(json.dumps(programs.status(cfg), indent=2, ensure_ascii=False))
        else:
            print(programs.status_text(cfg))
        return 0
    if action == "settle" and not getattr(args, "now", False):
        time.sleep(jconfig.settle_minutes(cfg) * 60 + 2)  # outside the lock: a later message restarts nothing
    log: list[str] = []
    code = 0
    pending = None
    if action == "refresh-summary":   # one waiting refresh per session is enough: it reads the entry once it has the lock
        run = programs.find_run(cfg, target or "")   # (the run's own id names the lock file, never the argument)
        if run is None:
            print(f"journal: no run called “{target}”; `journal program status` lists them.", file=sys.stderr)
            return 2
        target = run["id"]
        try:
            pending = programs.claim_refresh(cfg, target, args.session)
        except OSError as e:
            print(f"journal: cannot take the refresh lock in {cfg.state_dir}: {e}", file=sys.stderr)
            return 1
        if pending is None:
            return 0
    # --face: the web app asked (``programs.on_a_face``); a chat send it causes waits for a bare /x window, and next
    # or skip there move on from a phase still owed to the chat. The chat's commands and a shell's act as before.
    face = programs.on_a_face() if getattr(args, "face", False) else contextlib.nullcontext()
    try:
        expect = programs.parse_where(args.expect) if getattr(args, "expect", None) else None
        with programs.locked(cfg), face:
            if pending is not None:   # (the tick's lock is held: an edit saved from here on needs a refresh of its own)
                programs.release_refresh(pending)
                pending = None
            now = datetime.now(timezone.utc)
            if action == "start":
                programs.start(cfg, target, now, log, session=getattr(args, "session", None),
                               only_new=getattr(args, "new", False))
            elif action == "next":
                run, _ = programs.require(cfg, target)
                if not programs.advance(cfg, run["id"], now, log, reason="next", expect=expect):
                    log.append("nothing to move on")
            elif action == "settle":
                if not programs.settle(cfg, target, now, log):
                    log.append("not settled yet (or already moved on)")
            elif action == "refresh-summary":
                programs.refresh_summary(cfg, target, args.session, log)
            elif action == "insights":
                path = programs.insights(cfg, target, now, log)
                if notify:
                    _notify(cfg, f"Your insights document is in the journal: {path.name}")
            elif action in ("skip", "back"):
                getattr(programs, action)(cfg, target, now, log, expect=expect)
            elif action == "resume":
                programs.resume(cfg, target, now, log, only_paused=getattr(args, "paused", False))
            else:
                getattr(programs, {"pause": "pause", "abandon": "abandon"}[action])(
                    cfg, target, now, log)
    except programs.ProgramError as e:
        print(f"journal: {e}", file=sys.stderr)
        if notify:
            _notify(cfg, str(e))
        return 2
    except tick.SendFailed as e:
        log.append(f"ALERT: {e}")
        code = 1
    except Exception as e:  # noqa: BLE001 - say it in the chat when he asked for it there
        print(f"journal: program {action} failed: {type(e).__name__}: {e}", file=sys.stderr)
        if notify:
            _notify(cfg, f"Couldn't do that ({type(e).__name__}); `journal doctor` and manual-trigger.log say why.")
        return 1
    if log:
        print("\n".join(log))
    return code


SCISSORS = "# ------------------------ >8 ------------------------"


def open_command(args, cfg: jconfig.Config) -> int:
    """``journal open <id>``: the practice as a face shows it (``actions.view``). Nothing is written."""
    from . import actions
    try:
        v = actions.view(cfg, args.practice, now=datetime.now(timezone.utc))
    except actions.Refused as e:
        return _err(str(e).replace(": nothing was saved", ""))
    if args.json:
        print(json.dumps(v, indent=2, ensure_ascii=False))
        return 0
    print("\n".join([*_shown_practice(v), "", f"journal write {v['practice']}"]))
    return 0


def _shown_practice(v: dict) -> list[str]:
    """A view (``actions.view``) as lines: title, opener, questions in their sections, and the slot it fills."""
    out = [" ".join(x for x in (v.get("emoji"), v["title"]) if x), ""]
    if v["prompt"].get("opener"):
        out += [v["prompt"]["opener"], ""]
    section = None
    for q in v["prompt"]["questions"]:
        if q["section"] and q["section"] != section:
            out += ["", q["section"]] if out[-1] else [q["section"]]
        section = q["section"]
        out.append(f"{q['id']}. {q['text']}")
    return out + ["", v["fills"]]


def _at_arg(cfg: jconfig.Config, raw: str | None, now: datetime) -> datetime | None:
    """``--at``: an ISO time (one without an offset is in the journal's time zone), or ``HH:MM``: the latest such
    time that is not ahead of now by more than a face's slack (at 00:30, ``23:30`` is last night's; at 10:00,
    ``10:04`` is this morning's, as the same time written in full would be)."""
    from .actions import FUTURE_SLACK
    if raw is None:
        return None
    try:
        when = datetime.fromisoformat(raw)
    except ValueError:
        try:
            hh, mm = (int(x) for x in raw.split(":"))
            when = now.astimezone(cfg.tz).replace(hour=hh, minute=mm, second=0, microsecond=0)
        except ValueError:
            raise ValueError(f"--at must be an ISO time or HH:MM (got {raw!r})") from None
        if when > now + FUTURE_SLACK:
            when -= timedelta(days=1)
    return when if when.tzinfo is not None else when.replace(tzinfo=cfg.tz)


TEMPLATE_HEAD = "# Write above this line; everything from it down is left out."


def _edit(argv: list[str]) -> int:
    """Run the editor and wait for it (its exit status). While it runs this process ignores the terminal's interrupt
    and quit, as git does: a Ctrl-C or an editor's C-g reaches the editor, and this process lives on to remove or
    keep the file (``_Draft``) rather than dying with his words in it. The editor itself starts with them as usual."""
    import signal
    import subprocess
    child = subprocess.Popen(argv)
    held = {sig: signal.signal(sig, signal.SIG_IGN) for sig in (signal.SIGINT, signal.SIGQUIT)}
    try:
        return child.wait()
    finally:
        for sig, old in held.items():
            signal.signal(sig, old)


class _Draft:
    """The file the editor opens, as git commit asks for a message: ``template`` below a scissors line, in a private
    directory of its own (0700: the editor's swap, backup and auto-save files land beside it, and go with it).

    Whatever happens, it ends one of two ways (``settle``): removed, when nothing of his is in it or when any of it
    is off the record (``actions.refuse``'s first refusal: a line starting with the command); otherwise kept, and
    its path named, so words a refusal, a failure or an interrupt stopped are never lost and never left unnamed."""

    def __init__(self, template: str):
        import tempfile
        self.dir = Path(tempfile.mkdtemp(prefix="journal-write-"))
        self.path = self.dir / "words.md"
        self.blank = f"\n{SCISSORS}\n{template}"
        self.path.write_text(self.blank, encoding="utf-8")
        self.path.chmod(0o600)

    def edit(self) -> str | None:
        """His words: everything above the scissors line (were it removed, above the template's first line); only a
        whole line counts, and nothing else is taken out (a line of his starting with ``#`` is a heading). None when
        the editor failed or could not start, or wrote what cannot be read as text."""
        editor = os.environ.get("VISUAL") or os.environ.get("EDITOR") or "vi"
        try:   # through the shell, as git runs it: ``code --wait``, ``~/bin/ed`` and quoting all work
            if _edit(["/bin/sh", "-c", f'{editor} "$@"', editor, str(self.path)]) != 0:
                return None
            lines = self.path.read_text(encoding="utf-8").split("\n")
        except (OSError, UnicodeDecodeError):
            return None
        for mark in (SCISSORS, TEMPLATE_HEAD):
            if mark in lines:
                lines = lines[:lines.index(mark)]
                break
        return "\n".join(lines).strip("\n")

    def remove(self) -> None:
        import shutil
        shutil.rmtree(self.dir, ignore_errors=True)

    def settle(self, cfg: jconfig.Config) -> Path | None:
        """Remove the file, or keep it (its path) when it holds words of his that are not off the record."""
        from . import actions
        try:
            text = self.path.read_text(encoding="utf-8", errors="surrogateescape")
        except OSError:
            text = self.blank
        keep = text != self.blank
        if keep:
            try:
                actions.refuse(cfg, text)
            except actions.Refused as e:
                keep = e.code != "off-the-record"
        if keep:
            return self.path
        self.remove()
        return None


def _template(v: dict | None, stem: str | None) -> str:
    lines = [TEMPLATE_HEAD, "#"]
    shown = _shown_practice(v) if v else [f"Adding to {stem}."] if stem else ["A note of its own (/j)."]
    lines += [f"# {x}" if x else "#" for x in shown]
    return "\n".join(lines) + "\n"


ARGUMENT_CODES = ("not-a-practice", "bad-time", "not-an-entry", "not-engine-entry", "program-entry")


def write_command(args, cfg: jconfig.Config) -> int:
    """``journal write [<id>] [-] [--entry STEM] [--at TIME]``: his words through ``actions`` (``answer`` for a
    practice, ``add`` for an entry, ``note`` otherwise), with the refusals every face has. The words come from stdin
    when it is piped or ``-`` is given, else from the editor (``_Draft``). What can be checked before he writes is
    (the practice, the entry, the time), so the editor never opens for words that cannot be saved; the clock is read
    again when he saves. Words from the editor that are not saved (refused, empty above the scissors, a failure, an
    interrupt) are kept in its file, which the message names, unless they are off the record. Exit 0 saved, 1
    nothing saved, 2 an argument the journal cannot use."""
    from . import actions, entries
    practice, stdin = args.practice, args.dash == "-"
    if practice == "-":
        practice, stdin = None, True
    if practice in entries.FREEFORM_IDS:   # (``j``: a note, as serve and MCP take it)
        practice = None
    if practice and args.entry:
        return _err("name a practice or --entry, not both")
    now = datetime.now(timezone.utc)
    v = None
    try:
        at = _at_arg(cfg, args.at, now)
        actions.when(cfg, at, now)
        if practice:
            v = actions.view(cfg, practice, now=now, at=at)
        elif args.entry:
            actions.entry_for(cfg, args.entry, at or now)
    except ValueError as e:   # (``actions.Refused`` is one)
        return _err(str(e).replace(": nothing was saved", ""))
    if stdin or not sys.stdin.isatty():
        return _save(cfg, args, practice, sys.stdin.read(), at, v)
    draft = _Draft(_template(v, args.entry))
    try:
        text = draft.edit()
        if text is None:
            return _unsaved(draft.settle(cfg), "the editor did not finish: nothing was saved")
        code = _save(cfg, args, practice, text, at, v, draft)
    except OSError as e:   # the journal could not be written (a lock, a permission): his words stay where they are
        return _unsaved(draft.settle(cfg), f"cannot write the journal ({type(e).__name__}: {e}): nothing was saved")
    except BaseException:
        _unsaved(draft.settle(cfg), "stopped: nothing was saved")
        raise
    if code == 0:
        draft.remove()   # (saved: the words are in the journal now)
    return code


def _unsaved(kept: Path | None, why: str) -> int:
    print(f"journal: {why}" + (f"; your words are kept in {kept}" if kept else ""), file=sys.stderr)
    return 1


def _save(cfg: jconfig.Config, args, practice: str | None, text: str, at: datetime | None, v: dict | None,
          draft: "_Draft | None" = None) -> int:
    from . import actions
    now = datetime.now(timezone.utc)   # he saves now, perhaps minutes after the editor opened
    try:
        if practice:
            info = actions.answer(cfg, practice, text, at, via="cli", now=now)
        elif args.entry:
            info = actions.add(cfg, args.entry, text, at, via="cli", now=now)
        else:
            info = actions.note(cfg, text, at, via="cli", now=now)
    except actions.Refused as e:
        kept = draft.settle(cfg) if draft is not None else None
        print(f"journal: {e}" + (f"; your words are kept in {kept}" if kept else ""), file=sys.stderr)
        return 2 if e.code in ARGUMENT_CODES else 1
    # (the slot the view named, said again: words saved in another one, a race with a tick, are only named by path)
    said = f" {v['fills']}" if v and info.get("slot") == v["slot"]["id"] else ""
    print(f"Saved in {info['path']}.{said}")
    return 0


def add_serve_parser(subs) -> None:
    sv = subs.add_parser("serve", help="Run the private web app and its API (journal serve pair: pair a browser)")
    sv.add_argument("--bind", metavar="HOST", help="Listen address (default: serve.bind, 127.0.0.1)")
    sv.add_argument("--port", type=int, metavar="N", help="Port (default: serve.port, 8790)")
    sv.add_argument("--dev", action="store_true", help="Development: CORS for the Vite dev server, cookies without "
                                                       "Secure over plain HTTP")
    sv.add_argument("--access-log", action="store_true", help="Log method, path, status and bytes (never bodies)")
    sv.add_argument("--print-unit", action="store_true", help="Print the systemd user unit for this configuration")
    ss = sv.add_subparsers(dest="serve_command", metavar="<action>")
    ss.add_parser("pair", help="Print a one-time link that pairs a browser (valid 10 minutes)")
    tk = ss.add_parser("token", help="Manage the serve token")
    tk.add_argument("--rotate", action="store_true", help="New cookie key (every browser pairs again) and, when the "
                                                          "token is a file, a new token")
    ss.add_parser("check", help="Bind address, token, web app, same version as the tick")


def serve(args, cfg: jconfig.Config, cfg_loader) -> int:
    """``journal serve …``. The server itself runs in the foreground until stopped (systemd keeps it up)."""
    from .serve import auth, unit
    action = getattr(args, "serve_command", None)
    if getattr(args, "print_unit", False):
        sys.stdout.write(unit.render(cfg))
        return 0
    if action == "pair":
        try:
            tok, where = auth.resolve_token(cfg, create=True)
            if not tok:
                print(f"journal: no serve token ({where}); pairing needs one", file=sys.stderr)
                return 1
            auth.cookie_key(cfg)
            code = auth.new_pairing(cfg)
        except OSError as e:
            print(f"journal: cannot write the pairing in {cfg.state_dir}: {e}", file=sys.stderr)
            return 1
        print(auth.pair_url(cfg, code))
        print(f"Open it on the device within {auth.PAIR_TTL // 60} minutes; it works once.", file=sys.stderr)
        return 0
    if action == "token":
        if not getattr(args, "rotate", False):
            tok, where = auth.resolve_token(cfg)
            print(f"serve token: {'from ' + where if tok else where}")
            return 0 if tok or auth.file_backed(cfg) else 1
        try:
            print("\n".join(auth.rotate(cfg)))
        except OSError as e:
            print(f"journal: cannot rotate in {cfg.state_dir}: {e}", file=sys.stderr)
            return 1
        return 0
    if action == "check":
        from .status import exit_code, format_doctor
        rows = serve_check(cfg)
        print(format_doctor(rows))
        return exit_code(rows)
    from .serve import app as serve_app
    from .serve import push as serve_push
    bind = args.bind or str(cfg.serve.get("bind") or "127.0.0.1")
    port = args.port if args.port is not None else jconfig.serve_port(cfg)
    if port is None or not 0 < port < 65536:
        return _err(f"serve.port must be a port number 1-65535 (got {cfg.serve.get('port')!r})")
    sock = jconfig.serve_socket(cfg)
    if cfg.serve.get("socket") is not None and sock is None:   # set but unusable: no silent TCP-only start
        return _err(next(p for p in jconfig.serve_problems(cfg) if p.startswith("serve.socket")))
    application = serve_app.App(cfg_loader, dev=bool(args.dev), access_log=bool(args.access_log))
    ok, why = application.prime()
    if not ok:
        print(f"journal serve: {why}", file=sys.stderr)
        return 1
    serve_push.start(application)   # Web Push: the keys at the first start, then a pass a minute (a daemon thread)
    return serve_app.run(application, bind, port, socket_path=sock)


def serve_check(cfg: jconfig.Config) -> list[tuple[str, str, str]]:
    """``journal serve check``: the serve rows of doctor, plus whether the port is free or already answered by a
    journal serve (its /healthz)."""
    import socket
    import urllib.request

    from .status import serve_rows
    rows = [("config", "warn", p) for p in jconfig.serve_problems(cfg) + list(cfg.warnings)]
    rows += serve_rows(cfg)
    bind, port = str(cfg.serve.get("bind") or "127.0.0.1"), jconfig.serve_port(cfg)
    if port is not None:
        family = socket.AF_INET6 if ":" in bind else socket.AF_INET
        try:
            with socket.socket(family, socket.SOCK_STREAM) as s:
                s.bind((bind, port))
            rows.append(("serve port", "ok", f"{bind}:{port} is free"))
        except OSError as e:
            host = f"[{bind}]" if ":" in bind else bind
            try:
                with urllib.request.urlopen(f"http://{host}:{port}/healthz", timeout=3) as r:
                    health = json.loads(r.read().decode())
                rows.append(("serve port", "ok", f"journal serve is running there ({health.get('version')} "
                                                 f"{health.get('code')}; tick last at {health.get('tick_last_at')})"))
            except Exception:  # noqa: BLE001 - anything else on the port is the finding
                rows.append(("serve port", "fail" if e.errno == 98 else "warn",
                             f"{bind}:{port}: {e.strerror} and no journal serve answers there"))
    return rows


MCP_MISSING = ("journal mcp needs the MCP Python SDK (mcp 2.x), an optional extra. Reinstall the journal with `mcp` "
               "added to the extras you already install, at the same ref as your plugin: journal[mcp] on its own, or "
               "journal[hermes,mcp] where the Hermes settings are read (a reinstall without hermes drops PyYAML), "
               "e.g. uv tool install --force 'journal[hermes,mcp] @ git+https://github.com/beejsbj/journal@<ref>' "
               "or pip install 'journal[mcp] @ git+https://github.com/beejsbj/journal@<ref>'.")


def mcp(cfg_loader) -> int:
    """``journal mcp``: the MCP server over stdio, its configuration reloaded for every call (the same resolution as
    every other command). stdout is the protocol, so only stderr is written to here."""
    try:
        from .mcp import server
    except ImportError as e:
        if not (e.name or "").split(".")[0] == "mcp":
            raise
        print(f"journal: {MCP_MISSING}", file=sys.stderr)
        return 1
    return server.run(cfg_loader)


def _edited_note(cfg: jconfig.Config, pid: str) -> str:
    """``edited`` for a built-in he has edited, with ``, default changed`` when the shipped one has changed since."""
    from . import library
    status = library.edit_status(cfg, pid) or {}
    return "edited, default changed" if status.get("default_changed") else "edited"


def practices(args, cfg: jconfig.Config) -> int:
    """``journal practices …``: read-only except ``fork`` (writes his copy of a built-in under ``practices_dir``) and
    ``reset`` (removes it)."""
    from . import library
    action = getattr(args, "practices_command", None)
    if action not in PRACTICE_ACTIONS:
        return _err(f"practices needs one of: {', '.join(PRACTICE_ACTIONS)}")
    try:
        lib = library.load(cfg)
    except RuntimeError as e:  # the packaged built-ins are unreadable: an install fault
        print(f"journal: {e}", file=sys.stderr)
        return 1
    known = ", ".join(lib.practices)
    if action == "list":
        if getattr(args, "json", False):
            print(json.dumps({"practices_dir": str(lib.practices_dir), "problems": lib.problems,
                              "practices": [lib.to_dict(p) for p in lib.practices.values()]},
                             indent=2, ensure_ascii=False))
            return 0
        label = {"builtin": lambda p: "built-in", "user": lambda p: "user", "fork": lambda p: _edited_note(cfg, p.id)}
        rows = [(p.id, p.title, library.describe_schedule(p.schedule) + ("" if p.enabled else " · disabled"),
                 label[lib.source(p)](p), "" if p.builtin else str(p.path))
                for p in lib.practices.values()]
        widths = [max(len(r[i]) for r in rows) for i in range(4)]
        for r in rows:
            print("  ".join(c.ljust(w) for c, w in zip(r, widths + [0])).rstrip())
        for msg in lib.problems:
            print(f"! {msg}")
        return 0
    if action == "show":
        try:
            p = lib.get(args.practice)
        except library.UnknownDefinition:
            return _err(f"no practice {args.practice!r} (known: {known})")
        if getattr(args, "json", False):
            print(json.dumps({**lib.to_dict(p), "raw": p.raw}, indent=2, ensure_ascii=False))
            return 0
        source = {"builtin": "built-in", "fork": "your edit of the built-in", "user": "yours"}[lib.source(p)]
        if lib.source(p) == "fork" and (library.edit_status(cfg, p.id) or {}).get("default_changed"):
            source += f"; the default has changed since you edited it: journal practices diff {p.id}"
        o = p.opener
        print(f"{p.id} · {p.title} ({source}{'' if p.enabled else ', disabled'})")
        print(f"file: {p.path}")
        print(f"schedule: {library.describe_schedule(p.schedule)}")
        print(f"closes: {p.closes or '-'} · annotate: {'yes' if p.annotate else 'no'} · "
              f"folds after {p.collapse_hours:g} h" + (f" · emoji: {p.emoji}" if p.emoji else ""))
        print(f"opener: {o['mode']}, {o['shape']}, at most {o['limit']} characters")
        print(f"plain opener: {p.plain_opener(cfg.names)}")
        if p.companion:
            print(f"companion: {p.companion}")
        print()
        print(p.bank_with_ids())
        return 0
    if action == "validate":
        if not args.files:
            if lib.problems:
                print("\n".join(lib.problems))
                return 1
            users = sum(not p.builtin for p in lib.practices.values())
            print(f"ok: {len(lib.practices)} practices ({len(lib.practices) - users} built-in, {users} user) "
                  f"in {lib.practices_dir}")
            return 0
        failed = False
        for f in args.files:
            problems = library.validate_file(Path(f), cfg)
            failed = failed or bool(problems)
            if problems:
                print("\n".join(f"{f}: {m}" for m in problems))
                continue
            parsed = library.parse(Path(f).read_text(encoding="utf-8"))
            print(f"{f}: ok" + (f" (replaces the built-in {parsed.id!r})" if parsed.id in lib.builtins else ""))
        return 1 if failed else 0
    if action == "render":
        target = args.target
        if target.endswith(".md") or "/" in target or Path(target).is_file():
            try:
                text = Path(target).read_text(encoding="utf-8")
                definition = library.parse(text, Path(target))
            except (OSError, UnicodeDecodeError) as e:
                print(f"journal: {target}: cannot read: {type(e).__name__}", file=sys.stderr)
                return 1
            except library.ParseError as e:
                print(f"journal: {target}: {e}", file=sys.stderr)
                return 1
        else:
            try:
                definition = lib.get(target)
            except library.UnknownDefinition:
                return _err(f"no practice {target!r} (known: {known})")
        sys.stdout.write(library.render(definition))
        return 0
    shipped = [*lib.builtins, *library.builtin_programs()]
    if action == "reset":
        return _reset(cfg, args.practice, shipped)
    if action == "diff":
        try:
            diff = library.default_diff(cfg, args.practice)
        except library.UnknownDefinition:
            return _err(f"only a built-in has a default ({', '.join(shipped)}); {args.practice!r} is not one")
        if diff["yours"] is None:
            print(f"{args.practice}: not edited; the shipped default is in force")
            return 0
        status = library.edit_status(cfg, args.practice) or {}
        if diff["since"]:
            print(f"# what changed in the default since you edited it ({status.get('edited_at') or 'date not kept'})")
            sys.stdout.write(diff["since"])
        elif status.get("default_changed") is None:
            print("# the default your edit began from was not kept: whether it changed since is not known")
        else:
            print("# the default has not changed since you edited it")
        print("# the default now against your edit")
        sys.stdout.write(diff["yours"] or "(the same)\n")
        return 0
    try:  # fork
        dest = library.fork(cfg, args.practice)
    except library.UnknownDefinition:
        return _err(f"only a built-in can be forked ({', '.join(shipped)}); {args.practice!r} is not one")
    except library.AlreadyForked as e:
        print(f"journal: {e}; `journal practices reset {args.practice}` goes back to the built-in", file=sys.stderr)
        return 1
    except OSError as e:  # unwritable, or a file where the directory should be: say where, not "already forked"
        print(f"journal: cannot fork into {cfg.practices_dir}: {e}", file=sys.stderr)
        return 1
    note = library.window_note(cfg, args.practice) if args.practice in lib.builtins else ""
    print(f"forked {args.practice} to {dest}; edit it there (it replaces the built-in under the same id), "
          f"`journal practices reset {args.practice}` to go back to the built-in{note}")
    return 0


def _reset(cfg: jconfig.Config, pid: str, shipped: list[str]) -> int:
    """``journal practices reset <id>``: his edit of a built-in removed, the shipped one in force again. A program's run
    in progress keeps its structure, so a reset that would change it is refused until the run ends."""
    from . import library
    ship = library.shipped(pid) if library.ID.fullmatch(pid) else None
    if ship is None:
        return _err(f"only a built-in can be reset ({', '.join(shipped)}); {pid!r} is not one (a practice of your "
                    "own is deleted by removing its file)")
    try:
        removed = library.reset(cfg, pid)
    except library.RunInProgress as e:
        print(f"journal: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"journal: cannot reset {pid} in {cfg.practices_dir}: {e}", file=sys.stderr)
        return 1
    if removed is None:
        print(f"{pid}: not edited; the shipped built-in is already in force")
        return 0
    print(f"reset {pid}: removed {removed}; the shipped built-in is in force from the next tick")
    return 0


def parse_value(text: str):
    """What was typed after ``config set KEY``: JSON when it is JSON (``5``, ``true``, ``{"lat": 1}``), else the
    text itself, so ``Europe/London`` needs no quotes and ``'"5"'`` is the way to a string that looks like a number."""
    try:
        return json.loads(text)
    except ValueError:
        return text


def _shown(value) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def config_command(args, cfg: jconfig.Config, cfg_loader) -> int:
    """``journal config list|get|set``: the same allow-list, validation and write as the web app's Settings page
    (``settings.apply``). Exit 0 ok; 2 a key or value that is not allowed; 1 a change that cannot be made here
    (Hermes or the environment owns the key, or the config file cannot be written). Hermes settings are never
    edited: for a key they own, the command to run is printed."""
    from . import settings
    action = getattr(args, "config_command", None)
    if action not in CONFIG_ACTIONS:
        print("usage: journal config {list,get,set,diff}", file=sys.stderr)
        return 2
    as_json = getattr(args, "json", False)
    if action == "diff":
        return config_diff(cfg, getattr(args, "overlay", None), as_json)
    if action == "list":
        rows = settings.rows(cfg)
        if as_json:
            print(json.dumps({"config_file": str(cfg.config_file) if cfg.config_file else None, "settings": rows},
                             indent=2, ensure_ascii=False))
            return 0
        width = max(len(r["key"]) for r in rows)
        for r in rows:
            note = "" if r["writable"] else f"  [{r['why']}]"
            print(f"{r['key'].ljust(width)}  {_shown(r['value'])}  ({r['layer']}){note}")
        return 0
    if not settings.allowed(args.key):
        return _err(f"{args.key!r} is not a setting that can be read or changed here "
                    f"(journal config list shows them)")
    if action == "get":
        value = settings.current(cfg, args.key)
        if as_json:
            row = {"key": args.key, "value": value, "layer": settings.layer(cfg, args.key)}
            print(json.dumps(row, indent=2, ensure_ascii=False))
        else:
            print(_shown(value))
        return 0
    try:
        done = settings.apply(cfg, {args.key: parse_value(args.value)}, reload=cfg_loader)
    except settings.SettingsError as e:
        if as_json:
            print(json.dumps({"error": e.code, "detail": e.message, "keys": e.keys, "problems": e.problems,
                              **({"command": e.command, "commands": e.commands} if e.commands else {})},
                             indent=2, ensure_ascii=False))
        else:
            print(f"journal: {e.message}", file=sys.stderr)
            for problem in e.problems:
                print(f"  {problem}", file=sys.stderr)
            for line in e.commands:
                print(f"  run: {line}", file=sys.stderr)
        return 2 if e.code in (settings.KEY_NOT_ALLOWED, settings.BAD_REQUEST, settings.INVALID) else 1
    if as_json:
        print(json.dumps({"written": done["written"], **({"location": done["location"]} if done["location"] else {})},
                         indent=2, ensure_ascii=False))
    else:
        for key, layer in done["written"].items():
            print(f"{key} = {_shown(settings.current(_reloaded(cfg_loader, cfg), key))}  (written to the "
                  f"{'config file' if layer == 'file' else layer})")
    return 0


def config_diff(cfg: jconfig.Config, overlay: str | None, as_json: bool) -> int:
    """``journal config diff --overlay FILE`` (#112): exit 0 when they agree, 1 when a rebuild from the overlay would
    change a setting (or lose a switch set by hand), 2 when either file cannot be read. Writes neither file."""
    from . import configdiff
    if not overlay:
        return _err("config diff needs --overlay FILE (the overlay the live config was built from)")
    if cfg.config_file is None:
        return _err("there is no live config file to compare (--config FILE, $JOURNAL_CONFIG or the config_file "
                    "setting names one)")
    overlay_file = Path(overlay).expanduser()
    try:
        result = configdiff.report(jconfig.read_json_file(cfg.config_file), jconfig.read_json_file(overlay_file))
    except jconfig.ConfigError as e:
        return _err(str(e))
    code = 1 if configdiff.failing(result) else 0
    if as_json:
        print(json.dumps({"live": str(cfg.config_file), "overlay": str(overlay_file), **result}, indent=2,
                         ensure_ascii=False))
        return code
    print(f"live config: {cfg.config_file}\noverlay:     {overlay_file}")
    if not result["differences"]:
        print("no differences in the settings the overlay sets")
    else:
        print("\nDiffer (rebuilding from the overlay would change these):")
        _diff_rows(result["differences"])
    if result["only_in_live"]:
        print("\nSet only in the live config (a rebuild keeps these only if what the overlay is merged over sets "
              "them):")
        _diff_rows(result["only_in_live"])
    if code:
        print("\nThe live config file is what the engine reads. Change the overlay to match, or the live file back; "
              "Hermes settings and $JOURNAL_* overrides are not compared.")
    return code


def _diff_rows(rows: list[dict]) -> None:
    width = max(len(r["key"]) for r in rows)
    for r in rows:
        mark = "[switch]" if r["switch"] else "        "
        if r["secret"]:
            print(f"  {r['key'].ljust(width)}  {mark}  differs (a secret: values not shown)")
            continue
        sides = [f"{side}: {_shown(r[side])}{'' if r[side + '_set'] else ' (default)'}" for side in ("live", "overlay")]
        print(f"  {r['key'].ljust(width)}  {mark}  {'  '.join(sides)}")


def _reloaded(cfg_loader, cfg: jconfig.Config) -> jconfig.Config:
    """The configuration as it reads after a write (what a later command would see); the old one if it cannot be read."""
    try:
        return cfg_loader()
    except jconfig.ConfigError:
        return cfg


def _load(args) -> jconfig.Config:
    return jconfig.load(args.config, hermes_home=args.hermes_home)


def _err(msg: str) -> int:
    print(f"journal: {msg}", file=sys.stderr)
    return 2


def run(args, cfg_loader=None, hermes_checks=None) -> int:
    cmd = args.command
    if cmd == "migrate-config":
        from .migrate import migrate_config
        try:
            new, notes = migrate_config(Path(args.src), Path(args.dest) if args.dest else None,
                                        Path(args.merge) if args.merge else None, args.force,
                                        practices_dir=Path(args.practices_dir) if args.practices_dir else None,
                                        hermes_home=Path(home) if (home := args.hermes_home or os.environ.get("HERMES_HOME")) else None)
        except (jconfig.ConfigError, FileExistsError, ValueError, OSError) as e:
            return _err(str(e))
        if not args.dest:
            print(json.dumps(new, indent=2, ensure_ascii=False))
        for n in notes:
            print(n, file=sys.stderr)
        return 0
    load = cfg_loader or (lambda: _load(args))
    try:
        cfg = load()
    except jconfig.ConfigError as e:
        return _err(f"configuration problem: {e}")
    if cmd == "migrate-state":
        from .migrate import migrate_state
        dest = Path(args.dest) if args.dest else cfg.state_dir
        try:
            for line in migrate_state(Path(args.src), dest, args.force, not args.no_lock,
                                      note=lambda s: print(s, file=sys.stderr)):
                print(line)
        except (FileNotFoundError, FileExistsError, ValueError, OSError) as e:
            return _err(str(e))
        return 0
    if cmd == "sweep":
        from . import tick
        code, log = tick.run_sweep(cfg)
        print("\n".join(log))
        return code
    if cmd == "backfill-conversations":
        from datetime import date
        from . import tick
        try:
            since = date.fromisoformat(args.since)
        except ValueError:
            return _err(f"--since must be a date like 2026-08-01 (got {args.since!r})")
        try:
            code, log = tick.run_backfill(cfg, since, write=bool(getattr(args, "write", False)))
        except (OSError, sqlite3.Error, RuntimeError) as e:  # the sessions DB, the journal or the privacy pass
            print(f"journal: backfill failed: {type(e).__name__}: {e}", file=sys.stderr)
            return 1
        print("\n".join(log))
        return code
    if cmd == "send":
        from . import library
        try:
            library.load(cfg).get(args.ritual)
        except library.UnknownDefinition:
            return _err(f"no practice {args.ritual!r} (known: {', '.join(library.load(cfg).practices)})")
        except RuntimeError as e:  # the packaged built-ins are unreadable: an install fault
            print(f"journal: {e}", file=sys.stderr)
            return 1
        # (``enabled: false`` is "not scheduled" only: ``journal send`` still sends it; the owner, 2026-11-09)
    if cmd == "open":
        return open_command(args, cfg)
    if cmd == "write":
        return write_command(args, cfg)
    if cmd in ("tick", "send"):
        from . import tick
        only = args.ritual if cmd == "send" else None
        code, log = tick.run(cfg, only=only, dry_run=args.dry_run,
                             hold_off_record=cmd == "send" and args.hold_off_record)
        if log:
            print("\n".join(log))
        return code
    if cmd == "status":
        from .status import format_status, status
        s = status(cfg)
        print(json.dumps(s, indent=2, ensure_ascii=False) if args.json else format_status(s))
        return 0
    if cmd == "ops":
        from . import ops
        if getattr(args, "ops_command", None) == "check":
            lines = ops.check(cfg, dry_run=args.dry_run)
            print("\n".join(lines) or "ops: nothing changed")
            return 1 if any("failed" in line for line in lines) else 0
        s = ops.summary(cfg)
        print(json.dumps(s, indent=2, ensure_ascii=False) if getattr(args, "json", False)
              else ops.format_summary(s) or f"Ops incidents: none (delivery: {s['delivery']})")
        return 0
    if cmd == "today":
        from . import today
        now = datetime.now(timezone.utc)
        if args.json:
            print(json.dumps(today.collect(cfg, now), indent=2, ensure_ascii=False))
            return 0
        block = today.render(cfg, now)
        print(block or ("The today block is off (today.enabled)." if not today.enabled(cfg)
                        else "Nothing to say about today yet: the block would be empty."))
        return 0
    if cmd == "practices":
        return practices(args, cfg)
    if cmd == "serve":
        return serve(args, cfg, load)
    if cmd == "program":
        return program(args, cfg)
    if cmd == "mcp":
        return mcp(load)
    if cmd == "config":
        return config_command(args, cfg, load)
    if cmd == "doctor":
        from .status import doctor, exit_code, format_doctor
        rows = doctor(cfg, deep=args.deep)
        if hermes_checks is not None:
            rows += hermes_checks(cfg)
        elif cfg.hermes_home is not None:
            from .hermes import cron
            rows += cron.checks(cfg, Path(__file__).resolve().parent.parent)
        print(json.dumps([{"check": n, "status": s, "detail": d} for n, s, d in rows], indent=2)
              if args.json else format_doctor(rows))
        return exit_code(rows)
    return _err(f"unknown command {cmd!r}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    if not args.command:
        parser.print_help()
        return 2
    return run(args)


def hermes_command(args) -> int:
    """``hermes journal <command>``: the same commands, in the plugin's profile, plus setup/uninstall."""
    from .hermes import cron, runtime
    sub = getattr(args, "journal_command", None)
    if not sub:
        print("usage: hermes journal {setup,doctor,uninstall,status,today,send,sweep,backfill-conversations,practices,"
              "program,config}")
        return 2
    if sub == "setup" and getattr(args, "config_file", None):
        path = Path(args.config_file).expanduser().resolve()
        try:
            jconfig.read_json_file(path)
        except jconfig.ConfigError as e:
            return _err(str(e))
        writer = runtime.settings_writer()
        if writer is None:
            return _err("no plugin context to save the config_file setting in")
        writer("config_file", str(path))
        print(f"set plugins.entries.journal.settings.config_file = {path}")
    try:
        cfg = runtime.load_config()
    except jconfig.ConfigError as e:
        return _err(f"configuration problem: {e}\nSet the plugin's settings "
                    "(`hermes config set plugins.entries.journal.settings.root …`) or point `config_file` at a "
                    "JSON file (`hermes journal setup --config-file FILE`).")
    src = runtime.src_dir()
    if sub == "setup":
        problems = [p for p in jconfig.problems(cfg)]
        if problems:
            for p in problems:
                print(f"! {p}")
        code, lines = cron.setup(cfg, src, paused=getattr(args, "paused", False))
        print("\n".join(lines))
        if code == 0:
            print("Next: `hermes journal doctor`. Restart the gateway if the plugin was enabled while it ran.")
        return code
    if sub == "uninstall":
        code, lines = cron.uninstall(cfg)
        print("\n".join(lines))
        return code
    ns = argparse.Namespace(command=sub, json=getattr(args, "json", False), deep=getattr(args, "deep", False),
                            ritual=getattr(args, "ritual", None), dry_run=getattr(args, "dry_run", False),
                            since=getattr(args, "since", None), write=getattr(args, "write", False),
                            practices_command=getattr(args, "practices_command", None),
                            practice=getattr(args, "practice", None), files=getattr(args, "files", None) or [],
                            target=getattr(args, "target", None), config=None, hermes_home=None,
                            program_command=getattr(args, "program_command", None),
                            session=getattr(args, "session", None), notify=getattr(args, "notify", False),
                            now=getattr(args, "now", False), expect=getattr(args, "expect", None),
                            config_command=getattr(args, "config_command", None), key=getattr(args, "key", None),
                            value=getattr(args, "value", None), overlay=getattr(args, "overlay", None))
    # `config set` reads the settings again afterwards to say what is in force; the other commands use the one loaded
    again = runtime.load_config if sub == "config" else (lambda: cfg)
    return run(ns, cfg_loader=again, hermes_checks=lambda c: cron.checks(c, src))


if __name__ == "__main__":
    raise SystemExit(main())
