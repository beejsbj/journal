# Decisions

Taken by the owner's delegate before the work packages started (recorded in WP0, 2026-10-16). Later packages follow
them; a package that finds a reason to revisit one raises it in its report rather than choosing silently. The
design docs ([ARCHITECTURE.md](ARCHITECTURE.md) §Decisions, [PRACTICES.md](PRACTICES.md), [API.md](API.md),
[FRONTEND.md](FRONTEND.md), [WORK-PACKAGES.md](WORK-PACKAGES.md)) hold the detail; this page is the short list.

| # | Decision | Reason |
| --- | --- | --- |
| 1 | **Program advance = settle, then advance.** A captured phase answer advances the run after 2 quiet minutes; `/next` advances at once. | A correction or a second voice note within the settle joins the same phase instead of answering the next one; `/next` keeps him in control when he is done. |
| 2 | **Notebook injection stays per turn; the today block is a separate once-per-thread block.** | The notebook's contract is unchanged and tested; the today block is new and larger, so it goes in once per thread under the budget rule (at most two blocks a turn). |
| 3 | **`practices_dir` defaults to `<state_dir>/practices`, outside the vault.** | The journal folder holds only flat entries the engine writes; definitions live elsewhere, so the folder's layout, and whatever rules the person keeps for his notes, stay as they are. Moving them inside is his choice, not a default. |
| 4 | **The engine only ever appends his words; the web app is one more editor for him.** *Amended 2026-10-20 (the owner: his entries are Markdown files of his own, so the web app should let him edit them).* No code path of the engine, no model and no automatic path rewrites a block he wrote, and the companion's words are never editable on any surface. He can edit and delete **his own** blocks from the web app, a plain edit with no history, written through the entry lock and refused on drift. *Originally: append-only everywhere, the web app included: no editor for his blocks.* | His entries are plain Markdown he can already change in his notes app, so forbidding the web app protected nothing and sent him to another editor; the rule that matters is who may rewrite a block (the engine and models never; he, deliberately, yes). Code, not a model, still owns the layout: the web app changes one block's words and carries every other byte over. |
| 5 | **fix-life drops the Russian sessions, the intro image, inline buttons, and session 10's "create reminders?" question.** Interrupts come from the `HH:MM` confirmation. | Russian content and the image are the Telegram bot's packaging, not the practice; inline buttons are a Hermes-adapter nicety (reply keyboards and typed commands do the work); the `HH:MM` answer already says what to schedule, so a second question is noise. |
| 6 | **No AI titles and no mood/people chips in v1: no model calls from the UI.** | The web app stays a reader and a writer of his words and his definitions; every model call stays in the tick, where outages are handled and nothing he types waits on a model. |
| 7 | **Serve unit: `MemoryHigh=384M`, `MemoryMax=768M`, to be measured.** | The deploy host is shared; the figures are a starting envelope for a stdlib HTTP server and are revised from the first weeks' peak, not guessed upward. |
| 8 | **`serve.bind` and every firewall, reverse-proxy, local-DNS and tunnel step are the operator's at deploy time, not a package agent's.** | Network exposure is irreversible blast radius on a shared host; package agents ship code and a DEPLOY.md section, the operator runs the gates. |
| 9 | **WP14 (plainchat) is deferred.** | It depends on the ports extraction (WP8) and adds a second chat surface; value before refactor, and nothing in v1 needs it. |
| 10 | ~~**A responsive web app, not a PWA (the owner, 2026-10-19: a web app, not a phone app).**~~ **Superseded 2026-10-20 (row 11).** | It was a misreading: the phone app he ruled out was a native one, not the PWA layer. WP11 therefore shipped without a service worker, manifest or offline reads; the PWA package restores them. The other half of the row stands (Preact + TypeScript + Vite, routes, the two-voice document, pairing, the build in CI with the committed artefact). |
| 11 | **The front end is a PWA with a phone-first UX (the owner, 2026-10-20: yes to the PWA layer and a mobile UI; only a native app was ruled out).** | Installable from the tailnet origin, reads work offline, writes need the network; no native app. FRONTEND.md §4 and §5 hold the rules; the earlier "no PWA" wording in the docs is reverted. |
| 12 | **What gets journaled is configurable: `capture.mode` `everything` (default) or `arm` (the owner, 2026-10-20).** | A companion that is a general agent should not turn every chat into journal entries; under `arm` the journal is one of its arms: replies to prompts, `/j` notes, program answers, voice notes answering a prompt and the companion's explicit saves are journaled, with the conversation that follows them, and ordinary chat is not. `everything` is the behaviour since window A, byte for byte. |

## Raised by packages (open, not decided)

- **OPEN-PROMPTS — a practice can be done without a chat message (design agreed, building; issues #13, #14).**
  Today a practice's prompt exists only once the chat has delivered it (`message_id`), so the web app, the CLI and
  MCP cannot do a practice by themselves, and a web-only install counts every scheduled prompt as a failed send. The
  design in [OPEN-PROMPTS.md](OPEN-PROMPTS.md): a record is written by a delivery or by his first words, a slot with
  neither is a state derived from the schedule, a practice can be done any time on any face, `channel.platform:
  none` means no delivery by intent, and Web Push from `journal serve` nudges the PWA. Nothing a face writes, and no
  push, is a chat boundary, so neither can end a `/x` window. The owner took choices A–E on 2026-11-09 (recorded
  there). To close: packages OPEN-CORE, OPEN-FACES, OPEN-PUSH and OPEN-PROGRAMS land. *OPEN-CORE built*: see
  "OPEN-CORE" under *Taken*, which records where it read the doc. *OPEN-FACES built*: see "OPEN-FACES" under *Taken*.
  *OPEN-PROGRAMS built*: see "OPEN-PROGRAMS" under *Taken*, with its follow-ups for OPEN-FACES and OPEN-PUSH.
  *OPEN-PUSH built*: see "OPEN-PUSH" under *Taken*.

- **PROGRAM-KINDS — two kinds, practice and program (the owner's decisions taken 2026-11-10, the open points
  2026-11-15; not built; issue #1).** "Situational" stops being a kind: anything with a sequence is a program, and what sets a
  situational session apart today becomes settings any program's file can carry. The decisions, what the code does
  today (some of it is not what was assumed), the proposed keys, what this revisits and the order of the packages
  are in "PROGRAM-KINDS" at the end of *Taken*. Nothing is built: the code, the built-in files, the goldens and
  PRACTICES.md's format are as they were. The open points were taken on 2026-11-15 (listed there).
  To close: the packages land in the order given.

- **SCRUB-PERSONAL — the source adapters and `brain:` (open, the owner's).** The built-in context sources (tududi,
  chat-scrobbler, listenbrainz, storyteller, audiobookshelf, grimmory) are optional features, but together they
  describe one self-hosted stack. Kept as they are (renaming them is a config and test migration). To close: keep
  them, or move the less common ones behind a generic command source; likewise whether the `brain:` citation kind
  gains a neutral alias (`notes:`), which needs `context.py` and `validate.py` to accept both.
- **CHANNELS — one journal channel, or several (open; reframed by the owner 2026-11-15, issue #9).** His framing
  replaces the (a)/(b)/(c) question below: the journal already runs on several faces (the web app, the CLI, MCP, the
  Hermes plugin), and only the Hermes plugin face is tied to one chat. That face should be platform- and
  channel-agnostic, with `/j` and `/x` wherever the companion is; in his words, one channel makes sense only where the
  companion journals by default. Issue #9 holds the model this fits: a home channel for scheduled sends (the slot
  OPEN-PROMPTS.md names), capture chosen per channel and opted out by default, `/x` and `/j` on every channel. The two
  `/x` and fold entries below are part of #9's platform differences. As written before: Built: **(a) one channel at a
  time**, switched by config (`channel.platform`, `channel.chat_id`): prompts go there, and capture, the sweep, the
  conversation writer, the privacy pass and the catch-up read only there. The other options: **(b) one delivery
  channel plus capture channels**: prompts still go to one chat, and he can also journal from a second platform (`/j`,
  `/x`, replies, the conversation) at the same time. Each further chat then needs its own conversation cursor, saved
  privacy pass, bare-`/x` windows and sweep watermark (`conversations.json`, `sweep.json` per chat: a pass saved over
  one chat and read for another turns that chat's private rows public), and the pack, "last heard" and the quote check
  read every chat. The engine is single-chat throughout, so (b) is the chat steps of the tick and the hook run once
  per channel over a config narrowed to it, with per-channel state names. **(c) Several delivery channels** (each
  prompt to every chat, folded and replied to on each) adds the most surface for the least: he answers in one place
  anyway. Recommendation: (a) now; (b) as its own package when he wants to write from a second platform without moving
  the prompts, with a test that two chats' passes never share a file. To close: #9 is designed and built (future, not
  scheduled).
- **CHANNELS — `/x` in a chat that is not the journal's (open).** The journal handles `/x` only in its own chat, as it
  always did on Telegram. Elsewhere (the companion on Discord while the journal is on Telegram) nothing of that chat is
  ever captured or written, so nothing said there can reach an entry through the engine; but Hermes answers a bare `/x`
  there with the command's "off the record for the rest of this chat" while no window is kept, and the companion's
  journal-writing tools (`journal_add_note`, the notebook's add) are refused in such a turn only by the journal
  chat's own signals. To close: either track `/x` (message and bare window) per chat on every platform in
  `hookstate`, so `tools.refusal` holds there too, or have the off-the-record command say where it applies.
- **CHANNELS — a group chat or a thread as the journal's chat (open).** `channel.user_ids` keeps other people out:
  their messages pass through untouched and only his sessions are read. That holds where Hermes keeps one session per
  participant: a group outside a thread, by default (`group_sessions_per_user: true`). A thread's session is shared by
  default (`thread_sessions_per_user: false`; Discord auto-threads a server channel), and Hermes stores no sender on
  a message row, so in a shared session the transcript cannot tell his rows from others' and the conversation writer
  would take everyone's. A direct-message chat is the journal's chat the docs recommend; `journal doctor` warns when a
  channel other than Telegram has no `user_ids`. To close: refuse a channel whose sessions are shared (read
  `sessions.chat_type`/`session_key` and fail closed), or document it as unsupported.
- **CHANNELS — no fold, reply or keyboard off Telegram (open).** Out of process Hermes can only send (`send_message`'s
  routers): editing needs a live adapter in the gateway, and there is no generic reply keyboard. So on another
  platform a prompt stays as sent (its question bank does not fold away), annotation replies are plain messages and
  a phase's commands are typed. To close, per platform: an edit through the platform's own API (Discord and Slack
  have plain REST edits the deliver command could call with the token it already loads), or a gateway-side send
  through `ctx` when Hermes exposes one.

- **IDENTITY — the entry's questions: folded or in full (decided 2026-11-15: folded).** The entry page folds a
  practice's questions behind "The 24 questions", as the Margin × Letters mix did; Today shows them in full. The owner
  kept it folded (as recommended to him: his writing leads, and her notes stay beside the paragraphs they answer).
  Nothing changes in code. Flipping it is one line: `FOLD_ENTRY_QUESTIONS` in `web/src/components/Document.tsx`
  (`false` shows them in full; on a wide screen they then run down her column, and a note of hers early in the entry
  moves down below them, away from the paragraph it answers).

- **SENT-AS-SENT — program phases keep no question snapshot (open; see the decided entry at the end).** A program
  edited while a run is live shows its current questions on the entry page and Today. Revisit if programs are edited
  mid-run.

- **PRIV3 — the tool guard can be walked around by a shell, and the faces it leaves open reach the journal's
  writes (finding 1 of the window-D seam review; not fixed here: structural; the owner, 2026-11-15: accepted, the
  guard stays a guardrail and not a boundary; when to revisit and the mechanisms are in issue #52).** `guard.check`
  reads a terminal command as text, so anything that does not spell a protected command or path literally passes:
  `$(which journal) config set …`, `` `which journal` config set …``, `J=journal; $J config set …`, `… | xargs journal
  config`, `journal config se"t" …` / `se\t`; `"hermes" config set …`, `'hermes' -p <profile> config set …`,
  `H=hermes; $H …`, `python3 -c "subprocess.run(['hermes', 'config', 'set', …])"`; relative paths after a `cd`
  (`cd ~/.config && cp /tmp/x journal/<profile>.json`, `sed -i … journal/<profile>.json`, `.her"mes"/profiles/…`);
  reading the serve token from the secrets helper and calling the web API with `curl` (`PATCH /settings`,
  `PUT /library/<id>`, `POST /pair`), `journal serve pair`, `journal mcp` over stdio, and `journal send <id>` (which
  also walks around `journal_start`'s new hold, below). The `patch` tool: a decoy `path` with the real file in the
  patch text, a V4A `*** Move File: … -> <protected>`, and `***Update File:` with no space or two spaces. The module
  says it is "a guardrail …, not a security boundary"; closing the class means a different mechanism (an allowlist of
  what the companion may run, or the companion's process without write access to the config and the journal's state,
  or the serve token out of its reach), not more patterns. Probes (read-only `guard.check` calls):
  `/tmp/seamD/guard/probe_guard.py` (terminal), `/tmp/seamD/guard/probe_patch.py` (`patch`); both re-run on this
  branch with the same verdicts (every case above ALLOWED; `env journal config set` and an exact `*** Update File:`
  BLOCKED).

- **PRIV2 — a scheduled ritual still ends a bare-`/x` window.** PRIV2 checked every automatic send for the pattern it
  fixed in programs (below, "Taken"). The one left is `tick.send_due`: a ritual whose slot comes up while a bare `/x`
  window is open is sent, the send ends the window (README: "until it goes quiet … or a prompt goes out"), and his
  next message, if it was meant privately, is captured as the ritual's answer. This is the documented rule since
  before the work packages and live since window A, so PRIV2 does not change it. Closing it is a choice between costs:
  hold the ritual while the window is open (`programs._off_the_record`, as the interrupts do) and send it when the
  window closes, which may be late or, past `windows.grace_hours`, never; or send it and keep the window open (a
  prompt send would no longer end a window, and his reply to it would need `/j` or a direct reply to be kept). The
  interrupts, a `/start <practice>` and the outage catch-up are not affected: the interrupts already wait, `/start` is
  his act, and the catch-up, summaries, notes, annotations and reflections are not prompts and end no window.
  A phase held back by the window meets the ritual in the same tick (the tick sends rituals before the programs
  step): the ritual's send ends the window after the step's `now`, so the step still calls the window open at `now`
  and holds the phase one more tick (`_held_off` asks at `now` and at the clock). The ritual is then the newest
  message and takes his reply to it; the phase follows at the next tick, after it. What this costs: a phase held by a
  `/x` window goes out one tick (a few minutes) after the ritual, and a reply he types to the ritual in that gap is
  the ritual's, not the phase's. It does not make the phase wait for the ritual to be answered.

- **WP12 review — `today.sources` and `coordinates` are not in the settings form.** `config.WEB_WRITABLE` has seventeen
  leaves; the form has fifteen. FRONTEND §1.7 names "today-block toggles", and `today.sources` is that (a checklist of
  `TODAY_SOURCES`); `coordinates` is a pair of numbers that `location` sets for him when he names a place. Neither is
  built: sources are rarely changed and a wrong list quietly empties the chat's today block, and coordinates have no
  safe free-text form. Add a sources checklist if he asks for one; the server already takes it.
- **WP12 review — a meta `PATCH` on a key whose value the server cannot parse still replaces it.** Block lists are
  now read, but a shape `entries.front_matter_lists` does not know (a nested map under `mood:`) shows as no mood, and
  setting `mood` from the sheet would replace it. The sheet sends only keys he changed, so this needs him to edit that
  very key. A `409 unreadable` on such a key would close it; not built, because nothing writes such a shape today.

- **WP4 follow-up — a `/next` or `/skip` that lands just after the settle moved the run on still moves it once more.**
  The command is bound to the phase read when it reaches the hook (`--expect`), so a tap sent for phase 1 that is
  handled a moment after the settle advanced to phase 2 matches phase 2. Telegram text commands carry no phase, and
  the window is the gap between his send and the hook's read (seconds, only when the settle fires in it). Not closed:
  closing it needs a message timestamp from Hermes and a rule about how soon after a send a tap can have seen the
  phase; the cost of the miss is one phase skipped, which `/back` undoes.
- **WP4 — the runs routes of `journal serve` are still the WP9 stubs.** `serve/api.py` answers `GET /runs` with `[]`
  and `/runs/{id}`, `/runs/{id}/insights` with 404 (API.md: "until WP4's `programs` module exists … then `[Run]`").
  WP4's file list does not include the serve routes and API.md does not define the `Run` JSON beyond "per-session entry
  stems and the current phase's text (`compose.phase_json`)", so WP4 does not invent it. `programs.all_runs`,
  `describe`, `entry_stem`, `answers` and `compose.phase_json` are what the routes need. To close: the package that
  builds the Run screen (WP10/WP11) wires the three read routes and defines the shape in API.md. The same holds for
  the other places that still behave as if no programs exist: `serve/writes.py` (`run_start` and `run_action` answer
  404, `block_add` answers `phase-not-open` for a program entry) and the library's write routes (WP11 made `GET /library` and
  `GET /library/{id}` list and show `lib.programs`, read only; the editors, fork and delete of a program are not wired). Each needs `journal program …` spawns and a JSON shape
  the API docs do not give yet; flagged by the independent review of WP4, left for the package that owns the Run
  screen. *Closed by the WP10 follow-up* (below, "Taken by packages"): the three read routes, `Run` in API.md,
  `run_start`, `run_action` and the phase block. **Still open:** the library routes list `lib.practices` only
  (WP11 adds program rows to `GET /library`), and `PUT`/`fork`/`DELETE`/`send` do nothing for a program (it is a
  directory of files; WP12 decides the editor: *decided in WP12*, not built, see "WP12 — programs are listed and run in the app" above). *Narrowed by the WP10 review fixes* (below): a `PUT` under a program's
  id is now refused (409 `is-program`), where it used to save a practice that hid the program.
- **WP0 — `kind_of` keeps returning a string.** WORK-PACKAGES.md and ARCHITECTURE.md say `kind_of → (id, session,
  n)`. Every caller compares the result with ids (`kind_of(p) in wanted`, `== "reflection"`, `not in ("note",)`) and
  `test_reflect` asserts `kind_of(made) == "reflection"`; the code's tests are the contract for existing behaviour,
  so `kind_of(path) -> str | None` stays and the tuple is `entries.entry_key(path)` (and `entries.name_parts(name)`
  for the name alone). WP4 (`entries_on`/`kind_of` recognise `-s03`) should use `entry_key` for the session number.
  To close: either amend the docs to name `entry_key`, or decide the tuple return and let WP4 move the callers.
  *Closed by WP4:* `entry_key` is the tuple API and WP4 reads the session number from it (`entries_on`/`kind_of`
  recognise `-s03` through it); ARCHITECTURE.md §6 and WORK-PACKAGES.md WP0 now name it.
- **WP1 — midweek `opener.shape`.** PRACTICES.md §1.2 gives midweek `a two- or three-line check-in (max ~700
  characters)`; the code it replaces (`prompts.OPENER_SHAPE["midweek"]`) says `a brief opener (max ~800
  characters)`. The built-in follows the code, because the goal is "byte-identical to today", and
  `test_golden.PracticeFilesTest` holds every file's shape and limit to `prompts.OPENER_SHAPE` / `validate.LIMITS`.
  To close: amend PRACTICES.md, or change the shape on purpose (a change to the opener request) in WP2 or later.
- **WP1 — standalone `practices_dir` default.** ARCHITECTURE.md §3 gives standalone `$XDG_CONFIG_HOME/journal/
  practices`; Decision 3 says `<state_dir>/practices`. Decision 3 is implemented for both (standalone that is
  `~/.local/state/journal/practices`). Hand-edited definitions arguably belong under XDG config; to close, amend
  ARCHITECTURE.md or make the standalone default an exception to Decision 3.
- **WP1 → WP2 — three things the files now say that the engine still reads from elsewhere.** (a) The built-ins'
  `companion:` lines follow PRACTICES.md (`orientation — where they are, what matters today`), not the skill's
  current Kinds text (`orientation: where {{they}} is …`, a pronoun token); rendering Kinds from the files (WP2)
  changes the skill's wording slightly and has to decide pronouns. (b) `collapse_hours: 6` in the files is today's
  `windows.collapse_hours` default; WP2 decides whether a configured `windows.collapse_hours` still wins (on the live
  install both are 6). (c) The times in the files are `config.DEFAULT_SCHEDULE`; `schedule.<ritual>` in the config stays
  the source until WP2's override rule. *Closed by WP2* (below, "Taken by packages"): (a) lines rendered as written,
  (b) the configured window still governs the built-ins, (c) the override rule.
- **WP2 — `/start` is Hermes' own command.** ARCHITECTURE.md §2/§5 and WORK-PACKAGES.md register `/start <id>` (and,
  in WP4, `/pause` and `/status`) as plugin commands. Hermes has all three built in (`hermes_cli/commands.py`:
  `start` acknowledges Telegram's start ping, `pause` is the global emergency stop, `status` the session report) and
  refuses a plugin command that collides (`plugins.py` `register_command`: "conflicts with a built-in command.
  Skipping."). WP2 registers `/journal-start` and has the dispatch hook rewrite `/start <id>` (in the journal's chat,
  with an id) to it before routing; bare `/start` stays Hermes'. WP4 has to choose for `/pause` and `/status`, whose
  bare forms mean something to Hermes (routing only `/pause <run>`-shaped text, or other names such as `/hold`).
  To close: amend the docs to name the routed form, or pick journal names that Hermes does not own.
  *Closed by WP4* for `/pause` and `/status`: journal names Hermes does not own, `/break` and `/program`, registered
  as they are (see "Taken by packages", WP4); PRACTICES.md and ARCHITECTURE.md amended. `/start` stays routed.
- **WP2 — the opener request does not fold in `practice.companion`.** PRACTICES.md §3 says `prompts.opener_request`
  "folds `practice.companion` into the request". Doing it changes the four rituals' requests (they all have a
  `companion:` line), and WP2's brief is byte-identical behaviour for the rituals (`tests/golden/*.opener_request.txt`
  holds it). The line reaches the companion through the skill's *Kinds* list instead. To close: accept a changed
  request on purpose (it is model input, not his message) and regenerate those goldens, or amend PRACTICES.md.
- **WP2 — an entry's bank is the practice as it is at the first reply.** An entry file is created when the first
  reply is captured, from the practice the library has then; an edit to the file between the send and that reply
  shows the edited bank in the entry (PRACTICES.md §7 says entries carry the questions they were sent with). The
  prompt's `plain_text` in the ledger keeps what was sent. To close: snapshot the bank on the record at send (larger
  records), or amend §7.
- **WP2 — three existing assertions changed on purpose.** "Existing test_engine … pass": `ConfigTest` asserted the
  removed config default (`schedule.evening` = 23:00 from `DEFAULTS`); it now asserts the file gives it. The two
  registered-command lists (`test_engine.CommandTest`, `test_hermes.RegisterTest`) gain `journal-start`.

- **WP2 review — a ritual's name alone still makes a file an entry for the readers.** `entries.entry_key` accepts
  `YYYY-MM-DD-evening.md` by name (WP0's rule for known ids), so a hand-written file of that name, with no engine
  front matter, is read by packs, reflections and the conversation writer's legacy matching as an evening entry.
  Capture no longer writes into it, and the companion's notes go to the engine's entry when the day has one
  (above); on a day with only his file of that name, her note still goes there. To close: ask for `type: journal` for known
  ids too, once existing journals are checked for ritual entries written before that marker existed.

- **WP3 — `.github/workflows/test.yml` ran only on pushes to `main` and on PRs,** so a branch waiting for review
  had no CI run to read. WP3 added `workflow_dispatch` (`gh workflow run test.yml --repo beejsbj/journal --ref
  <branch>`) and nothing else. To close: keep it, or run on every push (then PR branches run twice).
- **WP3 — `thread_started` takes the stamps, not the turn.** WORK-PACKAGES/PRACTICES give `thread_started(cfg, now,
  turn)`; the signature is `thread_started(cfg, now, stamps)` (a pure function of `hookstate` stamps), because the
  turn carries nothing the decision needs and WP9 or a test can call it with plain values. Likewise there is no
  `transcript.last_activity` refinement (PRACTICES.md §6.2): no Transcript abstraction exists yet (WP8), and the hook's
  own `last_his`/`last_send` are the activity it knows. A message steered into a running turn without the hook does not
  move `last_his`; the worst case is a block one message early. To close: add the refinement with WP8's Transcript.
- **WP3 — `today_injected_at` cannot be inside the current thread,** so PRACTICES.md §6.2's "and `today_injected_at`
  is not inside the current thread" is vacuous: `last_his` moves on every message, so a thread start is by definition
  after any earlier injection, and a retried turn is no longer a start. The stamp is kept for `journal status`
  (`today_count` has the per-day count). The `{thread_since, last_seen}` record names in §6.2 are not used; the stamps
  are the WORK-PACKAGES names.
- **WP3 — the `programs` source and the "program:" line wait for WP4.** `today.collect` returns `"program": null` and
  `today.sources` accepts `programs`; there are no run files to read yet. WP4 fills `program` with `{"text": …}` (the
  rendered line is already wired) and extends `tests/fixtures/today.json`. *Closed by WP4:* `program` is
  `{"text", "program"}` for the run he last touched (`programs.today_line`), and the fixture carries one (WP9 reads it).
- **WP3 — `today.collect`'s shape is not API.md's `GET /today`.** API.md §`/today` lists `{date, now_local, location,
  practices: [{id,title,emoji,scheduled,status,stem?,prompt_id?}], open_prompts, runs, scheduled, entries:
  [EntrySummary], reflection: {stem,carry_forward}, tasks: [...], weather, week}`. `collect` returns `{date, weekday,
  time, timezone, location, practices: {rows, open}, program, entries: [{stem, first_line}], reflection: {date,
  asked}, tasks: {count, names}, weather}`, and `tests/fixtures/today.json` pins that for both the block and WP9.
  Until WP9 decides, the fixture is the contract for the block; WP9 either maps `collect` to API.md in the route
  (adding `now_local`, `title`, `emoji`, `status`, `open_prompts`, `runs`, `week`, EntrySummary fields) or amends
  API.md to `collect`'s keys and extends `collect`. To close: WP9 picks one and updates the other doc or the fixture.
  *Closed by WP9* (below, "Taken by packages"): `GET /api/v1/today` serialises `collect` as it is; API.md is amended.
- **WP3 → WP9 — three fixed-date tests aged out (2026-10-17); and what they showed about the conversation writer.**
  `test_conversations` dates its rows around a fixed `T0` (2026-10-15), and three annotation-alignment cases call
  `context.companion_reply_after`, which asks `privacy.view` without a `now`; the view recomputed only the last 48
  hours from the real clock, so from T0 + 48 h nothing in those cases was classified private and they failed on
  `main` (CI on `main`, 2026-10-19). WP9 pinned the pass's clock in those three cases (`near_t0`). The review of WP9
  found the same gap is not only about annotations: `conversations.run` walks every row since its cursor, and a row
  that came after the last persisted pass (`conversations.json` `privacy.at`) but before `now - 48 h` had neither a
  persisted result nor a recompute, so it counted as public. After a tick outage longer than 48 hours, or a pass that
  stayed closed that long (the writer refuses to write while it is closed, then writes everything when it reopens), a
  `/x` exchange from the gap went into the entry: fail-closed turned into fail-open. *Closed by WP9:*
  `privacy.view` now also starts 48 hours (what a tick looks back on its own) before the last persisted pass, or
  before the conversation cursor when no pass is saved yet and the writer is on (`_unpersisted_from`; an unreadable
  stamp recomputes back to `KEEP_DAYS`; a cursor left by a disabled writer is ignored), which
  covers the writer, the sweep, recovery and `companion_reply_after` at once; `OutageTest` in `test_conversations`
  holds gaps of 0, 47, 50 and 200 hours. A very long gap costs one longer read of the sessions database, once. *Narrowed by PRIV* (below, "Taken by packages"): the
  saved stamp turned out not to prove coverage (a pass saved while the database was missing, another chat id, a
  clock ahead); readers now re-take the view for the rows they hold.

- **WP9 — the overlay carries `serve.*` but not `serve.bind`.** WORK-PACKAGES.md lists `serve.bind` among the overlay
  keys; Decision 8 makes the bind the operator's at deploy time. An overlay (`deploy/example-overlay.json` shows the
  shape) has `serve.port`, `host`, `token_command`/`token_key` and `trusted_proxies`, and no `bind`, so a merge of it
  leaves the server on loopback (DEPLOY-FRONTEND.md step 1, quarantine); `test_serve.UnitTest` holds it so. The
  operator adds `serve.bind` to the config when the firewall and route exist. To close: keep, or let the ops task add
  the bind to a deployment's own overlay as its record.
- **WP12 — programs are listed and run in the app, but their files are not edited there.** WORK-PACKAGES.md's WP12
  names the question-set editor, New practice and Fork/Reset (all practices); FRONTEND.md §1.5 adds "programs: v1
  edits sessions as raw Markdown, the program's front matter is a form". Not built, for three reasons that are each a
  piece of work of their own: `library.write`/`fork`/`remove` and `PUT`/`POST …/fork`/`DELETE` serve single-file
  practices (a program is a directory of `program.md` and `sessions/*.md`, with `programdefs.parse_program` but no
  `render` or canonical write, which WP4 also left open); the run stores phase numbers, so saving a program under a
  run in progress must refuse a change that moves a phase (the check "§7 refuse a phase edit under an active run" is
  still not in `library.problems`); and the form for a program's front matter has no definition JSON to round-trip
  (`GET /library/{id}` of a program serves `sections` as a read-only flattening). The app says so where Edit would be
  (`/library/<program>/edit` answers "Programs are not edited here yet"), and the Library page still shows the program
  file. To close: `programdefs.render` and `from_dict`, `PUT`/`fork`/`DELETE` that take a directory (API.md already
  says "programs: the whole directory" for fork), the active-run guard, then a raw editor in `editor.tsx`. *Closed by
  BUILTIN-EDIT* (below, "Taken by packages"), without a form: a program is edited as its files, one at a time, raw
  (no `render`/`from_dict` needed), `PUT` and `fork` take a directory, `DELETE` resets a built-in program's directory,
  and the run guard is `library.run_conflict`. **Still open:** a form for `program.md`'s front matter, making or
  removing a session file from the app, and `DELETE` of a program of his own (a folder that is no built-in's: still
  404; he removes the folder).
- **WP12 — drag to reorder is up/down buttons.** FRONTEND.md §1.5 asks for drag-to-reorder of sections and
  questions. HTML5 drag and drop does not work with a finger and is awkward by keyboard, and this is a phone-first app
  (the owner, 2026-10-19), so each question and section has Move up / Move down buttons (a question crosses into the
  neighbouring section at the end of its own). The pin rule is unchanged (a moved question that has an id pins it).
  To close: add a pointer-events drag on top of the same moves if it is missed.
- **WP11 — practice emoji.** API.md's example gives the evening practice the companion's emoji (🌿) and
  `Practice.opener_text` falls back to the companion's emoji for `{emoji}`, but `document.summary`/`practice_ref`
  return `""` for a practice with no emoji of its own (the code and `test_the_evening_document` pin `""`). The web
  app shows no emoji in that case. To close: resolve the effective emoji in the API (`p.emoji or
  names.emoji`) and update the test, or accept the gap.
- **WP11 — node and the artifact.** CI pins Node 22; the host-independent build is the CI artifact. A build
  made on another Node (a remote sandbox ran 25) can differ in bytes, and the workflow would then fail the diff;
  commit only the CI artifact.

- **WP4 — session 10's interrupts are listed, not scheduled.** Phase 3 (`type: schedule`) goes out with the eight
  interrupts at their offsets (`+2h` …) and question 3.1 as authored; its answer is an ordinary phase answer. The
  `YYYY-MM-DD HH:MM` confirmation line, the parse and the one-offs are WP5's (PRACTICES.md §4.8), so nothing promises an
  interrupt that would not come. Likewise `insights: compile+synthesis` compiles only until WP5 adds the synthesis. *Closed by WP5* (below, "Taken by packages"): the confirmation, the one-offs and the synthesis.
- **WP4 — no program block yet; a phase answer can carry the today block.** WP6 adds the program block (which replaces
  the pack on a phase-answer turn) and `journal_program`. Until then a phase answer has no pack (phases have no
  opener pack), and since a phase send starts a thread, his answer is a thread start: `turncontext` may give that
  turn the today block, whose `program:` line says where he is. Harmless, and WP6's budget rule removes it. *Closed by WP6* (below, "Taken by packages"): the program block, `journal_program`, and the budget rule.
- **WP4 — a program file cannot be rendered back yet, and §7's "refuse a phase edit under an active run" is not in
  `library.problems`.** `programdefs` parses and checks; `render` (and the round trip) for programs waits for the
  editors (WP12), which are also where inserting or removing a phase mid-run can be refused. Today a hand edit that
  renumbers phases moves a run's position silently (the run stores phase numbers).
- **WP4 — the ledger grows by about 3.6 KB per phase sent.** A phase record keeps its `html`, `plain_text` and
  `phase_text` (the entry's callout); after the scripted ten-session run the ledger is about 187 KB (51 phase prompts).
  An active run's prompts are exempt from prune, so a run left for months keeps them. To close: keep, or drop `html`
  from phase records (fold rebuilds the header from the record; a re-send recomposes).
- **WP4 — main's CI has been red since 2026-10-17** on three conversations tests whose privacy-pass clock aged out;
  wp9 carries the fix (`4bd08ac`, pins the clock). WP4 cherry-picked it so its CI reads green; the rebase drops the
  duplicate once wp9 lands.
- **WP5 — the interrupt's reply is a gateway-side write, though the package is tick-side.** The tick sends the
  interrupts (a spawn-side module, `programs.send_interrupts`), but his reply is captured by the dispatch hook, which
  runs `capture.record`/`entries.record_reply`/`programs.reply_note` as the gateway loaded them. A gateway still on
  WP4's code writes such a reply as a plain block (no `interrupt` key, so it reads as the tail of the phase before it)
  and notes it with the generic reply note. WP4 is not live yet (window B), so nothing is exposed today: DEPLOY.md says
  WP5 rides window B with WP4 and that a run must not reach session 10 before then. To close: nothing, once window B
  is done.
- **WP5 — the web app's entry document does not carry the interrupt.** `serve/document.py` reads the `%% journal
  phase:N %% ` key into each of his blocks (`phase`); a block under `%% journal interrupt:N %%` has `phase: null` and
  no other mark, so the PWA would show it as one of his words with no label. API.md's block shape has no `interrupt`
  field. To close: WP11 reads the key (add `interrupt: N` to the block and to API.md) or shows the `## Prompt` callout. *Closed by WP11* ("Taken by packages", WP11 review): the block carries `interrupt: N` and the entry view labels it.
- **WP5 — a repeat run of session 10 shares the interrupt keys.** A second confirmation after interrupts were sent
  (the session run again with `/start fix-life 10`) gets its own prompt ids (`s10-b2-i3`), but his answers go under
  the same `%% journal interrupt:3 %%` key, so the insights document joins the two days' answers to interrupt 3. The
  `## Prompt` callouts carry the date. To close: key the block by batch (`interrupt:2.3`) if a repeat ever matters.
- **WP5 — the insights document is compiled at the end of the run, before the protocol day.** `complete_session` writes
  it after session 10's last phase; the interrupts come later, so that first document says `(not yet sent)`. His
  `/start fix-life insights` (the line the session-10 summary ends with) compiles it again, with the interrupt
  answers, and runs the synthesis. Compiling again automatically when the last interrupt is answered was left out:
  it is a second write to a file he may already have read.
- **WP5 — a definition that goes away between the run and its protocol day.** `send_interrupts` loads the
  program for the question's title, emoji and session; if the definition was deleted or broke after the run was
  scheduled, the interrupt is not sent (the tick logs `interrupt not sent`), and it is `missed` once the grace window
  is over. This is the stance the rest of the program step takes (a run whose definition is gone waits). Persisting
  the display metadata on each scheduled item would carry them through; not done, since nobody edits fix-life between
  confirming the day and living it. To close it: snapshot `title`, `emoji`, `session_title`, `session_count` on the
  item when it is timed.
- **WP10 follow-up — a reply to a session-10 interrupt from the web.** The interrupt is a ledger prompt of its own
  (`%% journal interrupt:N %%`); `phase` on a block cannot address it, and the settle ignores interrupt replies, so
  adding it later is `interrupt: N` beside `phase`, resolved to the item's prompt. Not wired; Telegram's reply
  gesture remains the way to answer one.
- **WP10 follow-up — program definitions in the library routes** (see the closed WP4 item above): still practices only.

- **WP6 — a phase answer the hook missed gets no program block.** The block is queued by the dispatch hook when it
  captures the answer, as the pack is. A reply caught later by the sweep (Hermes' busy path) was never a turn the
  hook saw, and the companion's reply to it, if any, comes without the stance. The same is true of a pack today.
  To close: nothing, unless the sweep's catch-up reply (`recovery`) should carry it.
- **WP6 — the block for a voice phase answer is unverified until live.** The pointer waits in `hook-state.json` and
  the block is read from the entry when the LLM hook runs, after `_capture_voice` has written the transcript (tested
  with the hooks called in that order, as Hermes calls them). That Hermes calls `pre_llm_call` after the transcript
  is in the message for a phase voice note is the same assumption the voice capture already rests on; the first
  live voice phase answer is the check (DEPLOY.md).
- **WP6 — an interrupt's reply gets no program block.** An interrupt is a timed question, not a phase of the
  run: it has no phase text to show and the session's stance would be a stranger's to a one-line answer. It
  carries its reply note, as in WP5. If the companion should have the stance there too, the block can take the
  interrupt's question in place of the phase text; not done, since the spec's block is "the phase text and his
  answers so far".

- **WP7 — the chat readers' row definitions still differ; WP7 kept them, it did not unify them.** Before the ports
  each reader read Hermes rows its own way, and a refactor that must not change behaviour keeps those readings: they
  are `Row.meta` findings now (`loose`, `frame`, `delivery`, `reply`, `ends_turn`), pinned by
  `tests/golden/hermes_rows.json`. What they still do: the context pack and the quote verifier take a
  `[System note:` stored as a user row for his words (they are in his "Telegram messages" and the verifier's corpus;
  since COMPACTION-SUMMARY neither takes a row with `meta["frame"]`: a compaction frame, a carrier holding a reply the
  hook saved included, or a task-list note); the outage catch-up counts `[SILENT]` and an interruption as a real reply
  (a typed row of hers too, until COMPACTION-READERS made every frame of hers no answer), and an attachment placeholder
  as a message of his; annotation alignment can take `[SILENT]` or
  Hermes' ⚠ failure copy for her reply; the sweep reads the words of a platform notice other than the internal one as
  a capture candidate. Unifying them on `Row.kind` changes model input (the pack, the catch-up) and what can be
  captured, so it is a behaviour change for a package of its own. To close: decide reader by reader, change the
  reader to read `Row.kind`, and regenerate the golden's expectations for that reader on purpose.
- **WP7 — `audio.py` still imports Hermes' speech-to-text in the core** (`tools.transcription_tools`, for audio files,
  under Hermes). `tests/test_purity.py` allows it by name, with the reason. To close: put transcription behind the
  adapter (a method of the Hermes companion, or a port of its own) in WP8 or WP13, and drop the allowance (the test
  fails when an allowance is no longer needed).
- **WP7 — the transcript's `last_activity` exists but nothing reads it yet.** WP3's open point (a thread start could
  use the transcript's newest row of either role, not only the hook's `last_his`/`last_send`) waits for WP8, which
  moves the hook's inbound handling into the engine; the method is on the port, the Hermes adapter and
  `NullTranscript`, and tested.
- **WP8 — left as they were, not WP8's brief:** `audio.py` still imports Hermes' speech-to-text (WP7's open
  point; `test_purity` allows it by name; WP13); the transcript's `last_activity` is still unread (WP3's open point: a
  thread start would change when the today block appears, which is a behaviour change, not a refactor); and
  `journal_set_location`, which changes the journal's place and timezone from what is said in a chat, was not refused
  in an off-record turn (it records no words of his; if a place said off the record should not move the journal, add
  it to `tools.WRITES`). **Closed 2026-10-20:** it is refused now (see "Taken", OFFLOC).
- **WP8 — the seam is Telegram-keyed, and `tools.call` does not run the guard.** `receive` and `begin_turn` (the `/x`
  marking and the off-record turn mark) act only when the platform string contains `telegram`, as `turncontext` does
  (WP8 kept this, as the code was). For a non-Telegram adapter: `receive` passes every message untouched (`/x` is not
  stripped, nothing is marked), `begin_turn` marks no turn, and `tools.call` then refuses a write only on the second
  signal (the privacy pass over the chat), which needs a transcript the adapter may not have; `tools.call` never runs
  `guard.check` (the Hermes `pre_tool_call` hook does, on every tool). WP14 (a REPL or plain chat) must either key
  these on the configuration or the adapter instead of the literal string, and call `guard.check` on its own agent's
  tools. To close: replace the `telegram` test with a `cfg`/adapter-supplied predicate. (README "Adapters" and
  ARCHITECTURE §1, §2 checklist (e) say the same.) **Closed 2026-10-27 by CHANNELS** for the string test: `receive`,
  `begin_turn` and `turncontext` ask `channel.ours` (the configured platform, chat and owners). `tools.call` still
  does not run the guard.

- **MCP — a note from an MCP client is filed as the companion's.** The journal has two voices, his and the
  companion's (`entries.add_companion_note` writes under `<companion>'s notes`), so `journal_add_note` from Claude
  Desktop or any other client lands there, labelled as hers, though no companion persona wrote it. Kept, because the
  rule that matters holds (it is never among his words) and a third voice is a change to the entry format, the
  document and the web app. To close: accept, or add a notes heading per writer (`notes_heading` from the client's
  name) and teach `document._notes` and the web app to label it.
- **MCP — `journal_save` takes no client id, so a client's retry of a save that did land saves it twice.** The web app
  sends a `client_id` (`capture.capture_web` dedupes on it); an MCP tool call over stdio has no retry of its own, and a
  model's "try again" would come with a new id anyway. To close: an optional `client_id` argument passed through, if
  duplicates show up.
- **MCP — no block on an existing entry, no program answer.** `journal_save` is `POST /entries` (an open prompt's
  reply, else a `/j` note); the web app's `POST /entries/{stem}/blocks` (append to a named entry, or answer a program's
  open phase and spawn the settle) is not mirrored, so a program phase is answered in the chat or the web app. To close:
  a `stem` (and `phase`) argument over `capture.add_web_block`, with serve's `_phase_target` checks moved where both
  faces can call them.
- **CAPMODE — under `capture.mode: arm`, the first message after a prompt is still taken as its answer (rule 2), so
  ordinary chat can still be journaled through it.** The hook, the sweep and `capture.match` file the first message
  while a prompt is open as its reply, and an open program phase takes every message; `arm` leaves that rule alone
  (the decision's list says "replies to prompts"). With 06:00 and 23:00 rituals and a 6 h window, his first request
  to a general agent in those windows ("what's the capital of Australia?") becomes the morning or evening entry's
  words, and the whole thread that follows it goes into that entry. It runs against what `arm` is for, and the
  README and the skill now say it plainly (the skill tells her, and `/x` keeps such a message out), but whether to
  change it is the owner's: (a) under `arm`, practices take only direct replies (a Telegram reply to the prompt) and the
  first-message rule stays for program phases only; (b) a shorter next-message window under `arm` (say 30 minutes
  instead of `collapse_hours`); (c) leave it, as now. (a) is the cleanest for a general agent and costs the habit of
  answering a prompt by just typing; the sweep and the hook would both change with it (`capture.match`,
  `sweep.visible_at`). Not decided; CAPMODE ships (c).
  Related, same rule in both modes: a direct reply to an annotation or reflection while another prompt is open is
  filed on that prompt by the hook (`capture.match` knows only prompt ids), not as a reply to the journal's own
  message; the words are journaled, and the writer never sees it as a reply to the annotation.
- **CAPMODE — `capture.mode` is not in the web app's settings form (`config.WEB_WRITABLE`).** It is set in the
  config file or Hermes settings, and the skill follows it only at the next gateway restart (the tick at once).

- **TSAUTH — the live `journal-serve` unit's sandbox is not in effect.** Found in review: the process shares the
  mount namespace of a login shell, and a transient user unit with `ProtectSystem=strict`, `ProtectHome=read-only`,
  `PrivateTmp=yes` could still write outside its `RuntimeDirectory`. With `kernel.apparmor_restrict_unprivileged_userns=1`
  (Ubuntu) and systemd 255, a user manager cannot build the namespace and skips those settings silently;
  `RuntimeDirectory=` itself works. The serve threat model (DEPLOY-FRONTEND.md) leans on the sandbox, so this is
  open: a system unit with `User=` the service user (the system manager can build the namespace), or accepting it
  explicitly. Not changed by TSAUTH. *Closed 2026-10-26 by SERVE-UNSANDBOXED* (below, "Taken by packages"): the sandbox
  is removed. The finding was half right: the mount namespace is not built (home writable, `/tmp` shared), but a user
  namespace is, and that is what broke Tailscale identity.

- **TSAUTH — the example overlay shows the reverse-proxy route, not `tailscale serve`.** `deploy/example-overlay.json`
  has a published `host` (`journal.example.com`), a port and the reverse proxy's subnet; a deployment behind
  `tailscale serve` (`host.tailnet.ts.net:8790`, SERVEPORT) also sets `socket` and `tailscale_users` (TSAUTH). The
  overlay drives the unit example's golden test. To close: decide whether the example should show the `tailscale
  serve` shape (then the example unit gains `RuntimeDirectory=journal-serve`) or keep the reverse-proxy route.

- **WEB-DESIGN — whether an opener can carry what was said off the record has not been verified.** Today now shows
  every opener in full (the entry page already did). The opener is written by the tick through `hermes chat
  --oneshot` in the companion's own profile, from a context pack the privacy pass filters. Whether that call can reach
  past the pack (the companion's memory, or tools that read the chat) and so bring something said under `/x` into the
  opener in other words has not been checked; the serve side's guard in `document.prompt_of` only catches a literal
  echo of the command or the notice. To close: trace what the one-shot call can read in the companion's profile (memory
  providers, toolsets enabled for it) and either show it cannot, or narrow the call.

- **BACKLOG-BACKFILL — older unannotated files, and unannotated program sessions, keep the old boundary.** A
  file the engine starts without an annotations section now ends his words with a hidden `%% journal:end-of-words %%`
  line (Taken, below). Files written before it have no such line and are not migrated: in one that has no
  annotations heading, a line of his shaped like `## <Companion>'s annotations` (or `… notes`) is still read as the
  boundary. Adding the line afterwards cannot be done safely (the engine cannot tell that line of his from a notes
  heading of hers below his words). A program session's entry (`_new_session_file`) with `annotate: false` (a
  situational program can say so) does not get the line either: its `## Summary` code reads to the next `## `
  heading and would take the line for summary text. To close: decide whether either is worth the work (a summary that
  stops at the line, then the line in session files too).

- **OWN-WORDS — four things around a queued picture and her context, left open.** (1) *The privacy pass reads a captionless
  picture at its stored time.* Hermes stores the event's time with a message that has text, but a picture sent with
  no caption at the time its turn ran; queued behind a stuck turn, that can be long after he sent it. A picture sent
  inside a bare-`/x` window and run after the window closed is public to the pass, and so is her reply to it. The
  sweep no longer captures such a picture (it checks the arrival time against the windows, Taken below), but the pass
  and the conversation writer still read the stored time. To close: give the row its arrival time in the adapter
  (`Row.at` from the cached file, as the sweep's `arrival` does), and re-check the saved pass's rule for a row whose
  time changes when Hermes clears its cache. (An outage catch-up may read such a reply too: CodeRabbit raised it on the
  PR; deferred here, not dismissed.) (2) *The conversation writer keeps no picture of a queued message in
  ordinary chat*: the hook never saw it, so nothing was stashed; its caption is written, the picture is not. To close:
  carry `Row.meta["images"]` on the writer's event and let `_keep_images` copy from Hermes' cache when there is no
  stash. (3) *Her notebook is stored in the
  companion's other sessions.* `turncontext.build` gives the notebook to every turn of hers, not only turns in the
  journal's chat, and Hermes stores it with the user's message in some of them: a read-only count of one live
  database found it in the `content` of over two hundred user rows of `tool`-source sessions (her one-shot runs) and
  in the `api_content` of several hundred more. No reader of the journal opens those sessions (the transcript reads the
  journal's chat only), so nothing of it reaches an entry; it is her private notebook copied where it need not be. To
  close: decide whether the notebook belongs in turns outside the journal's chat (`channel.turn_ours`), as the pack
  and today block already do not. (4) *Hermes' own turn note in a row with no picture* (the review of 2026-11-10).
  Hermes puts its notes for a turn (`[System: …`: the skills that changed, another interface) in a part of their own
  between his words and the injected part. In a picture's row that is after the placeholders and is cut. If Hermes
  ever stores a list of text parts with no picture (its gateway builds a list only for a native picture), a fence or
  recalled memory after the note withholds the row, but the note alone would read as his words
  (`my words` and under it `[System: …]`). A user row Hermes writes itself that opens `[System: ` (its compressor
  counts that prefix among its own) is not among the reader's skip prefixes either, as before this package. To close:
  count such rows read-only in a live database, then add `[System: ` to the skip prefixes and to the marks
  (`_LEFTOVER`).

- **TICK-LOCK-WAIT (2026-11-24) — a `/next` or `journal send` waits behind a tick's model calls; measured; fixed
  by option (b), the owner's choice of 2026-11-24 (issue #45; TICK-LOCK-YIELD under *Taken by packages*).** `tools/measure_tick_lock.py` runs a real `tick.run` over a temporary root with one
  annotation due, the clock pinned to a time when no ritual is due (a due opener would add a model call; the harness
  prints which steps asked the model), and a fake companion, and a second party that takes `tick.lock` as a spawned
  `journal program next` does (`programs.locked`). With a 3 s model call the second party, arriving 0.2 s in, waited 2.83 s; with 8 s, 7.85 s
  (the tick itself added about 0.05 s). So the wait is the rest of the model call plus every step after it that also
  calls a model. One call is bounded by its budget (the companion is killed 60 s after it): opener 240 s, annotation
  180 s per prompt, picture 120 s per picture, day reflection or week review 480 s, outage catch-up 150 s, a program
  phase's reflect text 120 s, bridge 60 s, insights 240 s. A tick that writes a reflection and annotates two entries
  can hold the lock for 480 + 2 × 180 = 840 s (14 minutes) plus up to 60 s of kill grace per call, about 17 minutes
  with three calls, though the usual annotation is far shorter. `journal send` (`tick.run(only=…)`) and
  every spawned `journal program …` wait the same way and are never lost, only late (both are detached, so nothing
  times out). Why it is not a small fix: the lock also orders sends. A `/next` that sent a phase while the tick sent a
  ritual would race on "the newest message" that a reply is matched to (`tick.run`: the interrupts go before the
  practices for that reason), and `programs.step` makes model calls itself. Options: (a) leave it: it only costs a
  late reply in the few ticks a day that call a model, and the web app and chat both say "waiting" (recommended
  while in maintenance); (b) the tick yields the lock between steps when someone waits (a waiter marker, or a second
  lock file the waiter holds shared), which bounds the wait by the longest single step, not the whole tick, at the
  price of every step re-reading what a transition may have changed; (c) the issue's own proposal for the tick-only
  steps (annotate, reflect, images, recovery): the model call outside the lock and a re-check under the ledger lock
  before writing, as sends already do, which leaves `programs.step` and sends under it; (d) a separate lock for program
  transitions, which needs a rule for send order first. (b) or (c) is a package of its own with a gateway restart
  (the gateway reaches `tick` through `programs`' function-level imports, not through `journal.hermes` at load).

## Taken by packages (recorded here; later packages follow them)
- **WP0 — an unknown entry id is recognised only with the engine's authorship marker.** The spec's fallback
  (`kind: <id>` or `practice: <id>` in the file's own front matter) alone would have turned a hand-written
  `2026-10-20-thoughts.md` with `kind: thoughts` into an engine entry, and `journal_add_note` (whose default
  target is the day's most recent entry) would have appended the companion's notes into his file; before WP0 the
  five-name regex guaranteed the engine only appended to files it created, and `is_analysis` already requires
  `author:` for the same reason. Rule: a file whose id is unknown counts as an engine entry only when its front
  matter claims the id **and** says `type: journal` (`entries.ENGINE_TYPE`), which every engine-written entry
  carries; `kind:`/`practice:` without it is his file. Writers in WP1/WP4 keep writing `type: journal` and
  `source:` in every entry they create; the web app writes his words through the engine, never a bare file.
- **WP0 — one set of ids per lookup.** `entries.entry_key`, `entries_on` and `kind_of` take the same optional
  `ids`; `capture.add_companion_note(known_ids=…)` threads the caller's ids through all three, so an id a
  library knows finds its entry without front matter (as the rituals always did). When WP1 replaces
  `entries.known_ids` with the library's ids, the callable parameter becomes redundant and can go.
- **WP0 — a name that reads two ways is settled by the known ids, longest id first.** `level-10` and
  `reset-s01` are valid ids, and by name alone they are also the tenth `level` and session 1 of `reset`.
  `entries.name_candidates` lists every reading; `entry_key` takes the first whose id is known (so a practice
  `level-10` beats a tenth `level` when both exist), else the one the file's front matter claims (with the
  `type: journal` marker). A library should not define both `level` and `level-10`; `library.problems` (WP1) may
  warn on it. (WP1: it does.)
- **WP1 — the facade reflects the packaged built-ins only.** `questions.py` (and so everything that sends) reads
  `library.builtins()`, never `practices_dir`: WP1 promises no change in the tick, so a user file is listed,
  shown and validated but not sent until WP2 keys the engine by practice. For the same reason
  `entries.known_ids` stays the four rituals plus `j`/`note`: it means "ids the engine writes", and a library id
  the engine has never written would let `journal_add_note` append into a hand-written `YYYY-MM-DD-<id>.md`
  (the hazard WP0's marker rule closes). WP2 widens it to the enabled library ids when it starts writing them,
  and should weigh that hazard for user ids.
- **WP1 — CLI actions are `list | show | validate | render | fork`.** The docs name `fork`; the WP1 brief named
  `render`. Both shipped: `render <id|FILE>` prints the canonical Markdown (what the web app's "Raw Markdown" tab will
  show; also a tidy for a hand-written file), `fork <id>` copies a built-in into `practices_dir` under its lock.
  `hermes journal practices …` is the same parser.
- **WP1 — `source` is on the library, not the practice.** `Library.source(p)` is `builtin | fork | user` (API.md's
  `GET /library` values): a parsed file cannot know whether a built-in of its id exists. `Library.to_dict(p)` is
  the JSON shape (`journal practices … --json`), for serve to reuse.
- **WP1 — `Practice.plain_opener(names)` renders `opener.plain`.** `{greet:Word}` is today's greeting
  (`Word, Sam 📓` / `Word 📓` / `Word, Sam.` / `Word.`) with the practice's emoji, else the companion's; a bare
  `{greet}` is a parse problem. `tests/golden/*.plain_opener.txt` captured `compose.plain_opener` at `1412843`
  for four shapes of names, and the files reproduce it; WP2's `compose.plain_opener(practice, names)` should call
  this and keep that golden byte-equal.
- **WP1 — two parser details for exact round trips.** A section heading's number is stripped only as `N. `
  (dot and space), so `## 3.5 hours of sleep` keeps its title; `render` adds one layer of quotes to a front-matter
  value that starts and ends with the same quote, because `entries.front_matter` strips one. A leading
  byte-order mark is dropped and a closing `---` on the last line counts, so neither reads as "kind is required".
- **WP1 — library ids are reserved against the dated table, not the live registry.** `library.reserved_ids` uses
  `config.HERMES_COMMANDS` (PRACTICES.md §1.1 names it) and the *configured* opt-out name, never
  `config.hermes_commands()`, which also reads Hermes' `COMMAND_REGISTRY` when Hermes happens to be imported. The
  gateway (Hermes loaded) and the cron tick (not loaded) must resolve the same library, or a practice would exist
  in one process and be ignored in the other. Cost: a command Hermes adds after the table's date can be taken as
  a practice id until the table is updated. `opt_out_problem` still reads the live registry (its behaviour from
  before WP1): when WP2 teaches it the library ids and `/start`, it should get the same treatment, or the
  effective opt-out prefix can differ between the gateway and the tick.
- **WP1 — a practice file is read strictly where a mistake would lose a question.** Numbers are ASCII digits
  (`str.isdigit` and `\d` take `²` and `٦`); a line that starts like a list item but is not a `- ` question, a
  `## ` section with no questions, a `{#pin}` with no text, a front-matter line with no colon (`enabled false`
  would otherwise be no setting at all), a front-matter key given twice and a slot number
  with a leading zero (`schedule.01` would merge with `schedule.1`) are problems. Any exception the parser
  raises becomes the file's problem (`library._parse_guarded`), so one file can never take the library, the CLI
  or doctor down. Prose is still ignored.
- **WP1 — config paths.** A `state_dir` or `practices_dir` that is not a string is a `ConfigError` (it was a
  `TypeError` traceback); a relative `root`, `state_dir` or `practices_dir` is a doctor warning, not resolved
  against anything, because each process (cron, gateway, shell) has its own working directory.
- **WP1 — `Practice.schedule` and `Practice.sections` are tuples** (PRACTICES.md §2 sketches lists), and
  `Question` carries `pinned`. A loaded `Practice` is frozen and shared by the library cache, so its parts must
  not be mutable: `opener` (PRACTICES.md's `opener: dict`) is a `library.ReadOnlyDict`, a dict that refuses
  changes (read it as `opener["limit"]`; `dict(...)`, JSON, copy, pickle and `dataclasses.asdict` work), and is
  left out of the hash, so a `Practice` can be a set member or a cache key. `dataclasses.asdict` keeps it a
  `ReadOnlyDict`, so a payload to edit in place starts from `dict(...)` or from `Library.to_dict` (the JSON shape
  serve will use). `render` needs `pinned` to write `{#id}` back only where the file had one.
- **WP2 — `schedule.<id>` is an override of the file, and the config no longer has a default for it.** A default
  would override every fork (`DEFAULTS["schedule"]` was the four rituals' times), so `cfg.schedule` now holds only
  what a config layer set. An entry is read the way the old merge read it: its keys on top of the practice file's
  first slot (`{"time": "21:00"}` keeps the weekly's Sunday), one slot as the result (a multi-slot file is replaced
  whole), `enabled: false` = not scheduled while `/start` still sends it. An unusable entry (bad time or weekday, an
  unknown id) is ignored and named by doctor, where before a bad time crashed the send step every tick. Doctor warns
  on every entry in force, saying whether it changes anything. `journal practices migrate-schedule` forks a built-in
  with the override written in, never rewrites a file of his (it prints the lines: a rewrite would drop his prose),
  and does not touch the config layer (it says where the key lives). `config.DEFAULT_SCHEDULE` stays as the record of
  the old defaults (`test_golden` holds the files to it).
- **WP2 — the configured window still governs the built-ins.** A built-in's prompt records no window, so
  `windows.collapse_hours` decides when it folds and stops taking the next message, as before (on the live install, 6 =
  the files' 6). A practice of his own, and a fork, folds after its file's `collapse_hours`, recorded on the prompt at
  send (`capture.window`). Such a prompt also records its `title` (and `emoji`), so a fold or a late reply still has
  them after the file is renamed or deleted (`library.for_prompt` → `placeholder`), and `annotate: false` when it asks
  for none. A built-in's record carries nothing new: the rituals' ledger records are byte-identical
  (`tests/golden/*.send.json`).
- **WP2 — `entries.known_ids` is not widened to the library.** WP1 asked WP2 to weigh the hazard: with a user id known
  by name, a hand-written `YYYY-MM-DD-gratitude.md` would read as the engine's and receive the companion's notes.
  Every entry the engine writes carries `practice: <id>` and `type: journal`, which is how a user practice's entries
  are recognised (WP0's front-matter rule), so the ids known by name stay the four rituals plus `j`/`note`.
- **WP2 — the skill's *Kinds* lines are the files' `companion:` lines as written,** with no pronoun tokens (a
  practice file is his text; the built-ins say "where they are"), one per enabled practice in library order with its
  `/start <id>`. They are rendered when the gateway starts: a practice added later is sent and startable at once and
  joins the list at the next restart.
- **WP2 — what closes a period.** The day closes on the enabled `closes: day` practice scheduled latest (its latest
  slot that day sets "an hour after"), the week on the first `closes: week` practice in library order (its slot's
  weekday ends the week; unscheduled by an override, the file's weekday still does; none: Sunday). With nothing
  closing the day, only the fallback time writes the reflection.
- **WP2 — `/start <id>`.** The first word, case-insensitive, with the two legacy aliases (`morning-journal`,
  `evening-journal`); resolved against the library at call time; a disabled practice is refused with the list, as is
  an unknown id or none. The ritual commands are `/start <id>` with the id given. `journal send <id>` takes any
  enabled id (unknown or disabled: exit 2). The agent-neutral resolver is `journal/commands.py`; the Hermes routing
  (`/journal-start`, see "Raised") lives in `hermes/commands.py`.
- **WP2 — the opt-out verdict reads the dated table only** (WP1's recommendation): `config.hermes_commands()` (which
  added the live registry when Hermes was loaded) is gone, so the gateway and the tick agree on what the opt-out
  prefix is. Hermes' names are checked before the journal's own (which now include `start`, `next`, `skip`, `back`,
  `pause`, `status`, `journal-start`), so `/status` still says "Hermes' own commands".
- **WP2 — `opener.mode: plain` is honoured:** no context pack, no model call; recorded as `opener: plain:practice`.
- **WP2 — `tick.send_prompt(cfg, record, log, *, retry, refold, label)`** is the one delivery path (retries and the
  attempt count, `sent.jsonl`, a re-send's refold, the mirror). `retry()` gives the plain-opener fields for the
  immediate second try, with `asked` and `citations` emptied (they belong to the model's opener); `label` is what the mirror says was sent (default "the <kind> prompt"). Its log line now names
  the opener actually sent after a retry (`plain:send-retry`), where it used to name the first one.
- **WP2 review — a first reply never writes into a file that is not that practice's entry.** At the first capture
  (`capture.entry_stem`), a file already at the prompt's stem is used only when its front matter says the engine wrote
  it for that practice (`type: journal` and `kind:`/`practice:` = the id) and no other prompt writes to it; otherwise
  the entry takes the first free `<date>-<id>-<n>` past the practice's slot numbers (so never a later slot's name) and
  the prompt records it as its `stem`. Rituals included: a hand-written `2026-10-14-evening.md` was appended to before.
  The voice-note path asks the same function when it plans the path, so the note and the kept audio agree with it.
  Once a prompt has an entry, its `entry_path` decides (a same-day re-send keeps the stem it had), and the
  companion's note for a kind prefers that day's engine-written file over a hand-written one of the same name
  (when there is no engine file, the by-name rule below still applies).
- **WP2 review — prompt ids are unique by construction of the library.** A user practice whose id is another
  practice's later slot (`walk-2` while `walk.md` has two or more slots) is ignored with a problem (the suffixed one
  gives way: the other keeps every slot); `_suffix_clash` stays a warning for the rest. The repeat names of notes and
  analyses (`j-2`, `note-3`, `reflection-2`, `week-2`, and `-sNN` forms) are reserved: they would share a /j note's
  prompt id or file, or read as a week review.
- **WP2 review — a fork folds as the built-in did.** `library.fork` (and so `migrate-schedule`) writes the configured
  `windows.collapse_hours` into the copy (the file's 6 only when the configured value is unusable), because a fork's
  prompt records its file's window while a built-in's records none. The commands say so when it differs from 6.
- **WP2 review — an override that shadows a file is said where he edits.** `practices fork` warns when `schedule.<id>`
  is set for the id (it will decide the times of the copy), `practices validate` whenever the override differs from the
  file; neither changes the exit status (the file is valid). DEPLOY.md makes removing the live install's `schedule` a
  recommended, owner-approved step of the WP2 deploy. `migrate-schedule` prints what it already forked when a later fork
  fails.
- **WP2 review — `/journal-start` under Hermes' slash gating.** Hermes gates the rewritten command name, and the plugin
  leaves an operator's gating as it is. A gated install lists `journal-start` and `journal_start` in `user_allowed_commands`; for such an install that is a deploy step
  (DEPLOY.md 1b), and an explicit `command_menu` is left alone.
- **WP2 review — a `schedule` that is not an object** is ignored with a config warning (doctor and status), and a
  `schedule.<id>` that is not an object is kept so doctor names it; neither stops config loading.
- **WP3 — a chat turn now writes `hook-state.json` (its `last_his` stamp).** `HookRestartTest.test_only_chat_turns_
  touch_the_state_file` asserted that a chat turn finding none of its records leaves the file untouched; with thread
  stamps every message of his moves `last_his`, so the test now asserts that a chat turn changes only `stamps` and a
  CLI/cron turn changes nothing. (A deliberate change to an existing assertion.)
- **WP3 — only the journal's chat platform has threads.** `turncontext.build` stamps and injects only for a
  `telegram` turn (the platform the dispatch hook and the pack already use); a CLI or cron turn neither gets the block
  nor spends the thread start. Another chat platform joins when the adapter extraction (WP8) names it.
- **WP3 — the tick stamps `last_send` in `tick.send_prompt`,** after a prompt is delivered (the one delivery path), so
  re-sends and `/start <id>` count; reflections, annotation replies and cron deliveries are not prompts and do not
  start a thread for the block. A failure to stamp is logged and never fails the send.
- **WP3 — what the cache holds and how stale it may be.** `today-cache.json` is `{at, tasks: {date, count, names, at},
  weather: {text, at}}`, written atomically (0600) by the `cache` step between `mirror` and `prune`. Tasks are those
  `sources.tududi_due` returns (open, non-habit, `due_date` on or before today, overdue included; it reads the
  structured reply, not the display lines of `sources.tududi`, which are cut to 30 before any due filter); the block shows them only for the local date they were fetched. Weather is the
  current line plus today's range and rain chance, shown while at most four hours old. A source that fails keeps its
  previous part; the other source still refreshes. Enabled by `sources.tududi.enabled` / `sources.weather.enabled`
  (+ `coordinates`), not by `today.*` alone.
- **WP3 — when a thread starts.** A message opens a thread (and may carry the block) when it is the first the hook has
  seen, or his previous one was more than `conversations.quiet_minutes` ago, or it falls on a later local day than his
  previous one (a chat past midnight meets the new day), or a prompt was sent since, or the last start found no block
  to show (`today_owed`: a start is not spent on nothing). A pack turn still spends the start (the block waits for the
  next one).
- **WP3 — line rules.** Lines appear only when they have something (so no "open prompt: none"). Practices are listed
  for the slots that fall today (weekday-aware) in library order, then any other practice sent today; entries are
  today's engine entries in name order (four shown, `+N more`), the first line of his words with the engine's time
  marker and headings removed, and the engine's own lines (audio embeds, transcript placeholders, bare markers) skipped; the reflection line is the first question after `**To carry forward**` in the latest
  day reflection of the last two days. Order and the cut-from-the-bottom rule are PRACTICES.md §6.1.
- **WP3 — config sanity.** `today.max_chars` below 200 is raised to 200 (doctor names it); unusable `max_chars` or
  `cache_minutes` fall back to 1200 / 30 with a doctor warning; an unusable `today.sources` means all six.
- **WP9 — `GET /api/v1/today` is `today.collect(cfg, now)` as it is,** not API.md's earlier sketch (`now_local`,
  `practices[].status`, `open_prompts`, `runs`, `week`, EntrySummary rows). API.md's own rule is that every shape is
  the engine's structure serialised, never a second model, and the block and the web app then cannot drift
  (`tests/fixtures/today.json` pins both; `test_serve.ReadRoutesTest.test_today_is_today_collect`). A field the web
  app needs later is added to `collect` itself, with the fixture, by the package that needs it (WP4: `program`/runs;
  WP11: `week` for the week strip, if it wants it there rather than from `/insights/weeks`). API.md is amended.
- **WP9 — `/healthz` reports `code`, not `commit`.** Neither install carries the git sha (a plugin install copies
  files; a wheel built from git keeps only the version), so `version.code_id()` is a sha256 over the package's `.py`
  files; the tick writes it (and `version`) into `last-tick.json`, and doctor's `same version as tick` row fails when
  this process's code differs from the tick's (warns while the last tick predates the stamp). API.md and
  ARCHITECTURE.md §5 are amended.
- **WP9 — the token and the cookie.** The token comes from `serve.token_env`, else `serve.token_command`, else (neither
  configured) a generated `state_dir/serve-token` (0600); a configured command that fails stops `journal serve` at
  start rather than falling back to the file. The cookie is `HMAC(cookie key, sha256(token))` with the key in
  `state_dir/serve-auth.json` (0600): a cookie is not a bearer token, and changing either signs every browser out.
  It is one value for every paired browser (no server-side session list in v1): logout clears this browser's
  cookie; `journal serve token --rotate` (a new key, and a new token when file-backed) is how every browser is
  signed out. Pairing codes are stored as sha256, live 10 minutes, and are spent under `locked_state`.
- **WP9 — the session cookie is `__Host-journal_session`,** parsed by hand. The `__Host-` prefix (Secure, `Path=/`,
  no Domain, which the code already set) makes a browser refuse the cookie from a parent or sibling domain, so another
  app cannot plant or shadow it; plain-HTTP `--dev` keeps `journal_session` (a browser drops a Secure cookie over
  http). `Cookie` is split on `;` and the first cookie of the name wins, instead of `http.cookies.SimpleCookie`, which
  drops the whole header at one malformed or JSON-valued cookie from another app. `journal serve token --rotate` also
  empties `serve-pairings.json`: a code printed before a rotation (say, one suspected of leaking) cannot pair a
  browser under the new key. API.md's cookie description is unchanged in substance.
- **WP9 — a reply closes the connection when the request's body was not read** (a refused request, a GET with a body,
  any `Transfer-Encoding`): the bytes would otherwise be parsed as the next request on a kept-alive connection. `HEAD
  /api/v1/events` answers the stream's headers and gives the slot back; `version.code_id()` is computed when the
  server primes, so `/healthz` names the code the process loaded, not the disk after an upgrade.
- **WP9 — the order of checks.** `Host` (= `serve.host` when set; `/healthz` exempt so the proxy can probe the bind
  address, DEPLOY-FRONTEND.md step 2), then `Origin`/`Sec-Fetch-Site` on every non-GET **including `POST
  /api/v1/pair`** (API.md marks pairing auth "–"; a cross-site pairing post would be login CSRF), then the token on
  every `/api` path but health and pairing **before routing** (an unknown `/api` path is 401, not 404), then the
  route (404 / 405). CSP adds `frame-ancestors 'none'; base-uri 'none'` to API.md's string. `X-Forwarded-Proto`/`-For`
  only from `serve.trusted_proxies`; the proto decides the origin a write must carry when no `serve.host` is set.
- **WP9 — the fence is serve's own imports; the reach is fenced by behaviour.** `test_serve_fence` reads every
  `serve/*.py` with `ast`: none imports `conversations`, `sweep`, `recovery`, `privacy`, `mirror`, `context`, `ports`,
  `notebook` or `sqlite3`. The engine functions serve calls do reach modules that import those (`today.collect` uses
  `context.prompt_state`, a pure ledger function; `status` imports `notebook`), so `test_serve_privacy` walks every
  GET route (and pairing, logout, `/`) with `sqlite3.connect` replaced by a function that records and raises, and
  asserts it was never called; a GET route added to `api.ROUTES` without a sample fails it. `status.status(web=True)`
  and `status.doctor(web=True)` leave out the privacy pass (`conversations.off_now`), `conversations.json`, the
  mirror queue, the notebook count and the hook's records (API.md Decision 2 lists all of them as unservable); a
  test asserts none of those is called for `/status` or `/doctor`.
- **WP9 — the document.** Blocks follow the code, which is the contract: a `↩ replying to` callout sits above *his*
  message, so `reply_to` is on his block (API.md's example had it on hers; amended); her block is exactly the callout
  after a `%% journal her:<id> %%` line (what `entries.strip_callouts` removes from his words), so search and the
  document agree on whose words are whose. Words blocks are keyed `words:<n>`, conversation blocks by their mark
  (`his:<id>`/`her:<id>`), anything unmarked `conv:<n>`. `phase` comes from the `%% journal phase:N %%` line above a
  words heading. `prompt` comes from the ledger record whose `entry_path` (else `stem`) is the entry, so after the
  ledger prunes it the opener and `asked` are null while `questions` (the library's bank) remain. `analysis.reflection`
  is the day reflection whose `_From [[…]]` line names the entry. EntrySummary's `practice` is the id (null for
  `j`/`note`), `time` the first words block's `HH:MM`, and the `/entries` cursor an offset (`next`).
- **WP9 — media.** `/api/v1/media/<name>` serves only a plain name (`^[\w][\w.-]*$`), with an audio type, directly in
  the journal root, embedded (`![[name]]`) by an engine entry of the same date (kept audio is named after its entry).
  `media_dir` (ARCHITECTURE.md §3) is not added: the root is the only place audio is kept today.
- **WP9 — programs stub.** WP4's `programs` module is not on `main`: `/runs` is `[]`, `/runs/<id>` and its insights 404,
  `insights/weeks` has `program_progress: {}`, `/events` already watches `state_dir/runs/`. *Runs closed by the WP10
  follow-up*; `program_progress` stays `{}` (the Insights view is WP11's). *Closed by WP11* (review): see "WP11 — program progress".
- **WP9 — doctor's serve rows run in every `journal doctor`** (`serve token`, `serve bind`, `serve assets`, `same
  version as tick`), none of them failing an install that never runs serve: a token not yet generated is ok, the
  bind row only checks that the address exists here, and a missing web app build is ok until WP11 packages one
  (only a configured `serve.assets_dir` without `index.html` warns). Until then `/` serves a placeholder page
  (`serve/fallback/`) that can pair a browser and nothing else: no service worker, no manifest (the 2026-10-19 scope
  change: a web app, not a PWA).
- **WP9 — the unit.** `journal serve --print-unit` renders from the loaded config: the `journal` executable, `--config`,
  `--hermes-home`, `ReadWritePaths` = root, state_dir, practices_dir (one inside another dropped),
  `RequiresMountsFor`/`ExecStartPre=mountpoint` for any of them on a separate mount, and Decision 7's
  `MemoryHigh=384M`/`MemoryMax=768M` (DEPLOY-FRONTEND.md's draft had 256M/512M; the decision wins, and that page is
  amended). No `After=tailscaled.service`: code is generic, and a user unit cannot order itself after a system
  unit anyway (DEPLOY-FRONTEND.md §5 had it unverified); the 60-second bind retry plus `Restart=on-failure` cover an
  address that is late. `deploy/journal-serve.service.example` is the overlay's rendering with example paths
  (`test_serve.UnitTest`).
- **WP9 — `serve.allow_write`** exists in the config with its default; WP9 has no route that writes his journal, so it
  is first enforced by WP10.
- **WP4 — program commands: `/next`, `/skip`, `/back`, `/break` (pause), `/program` (status); resume is `/start <id>`.**
  Hermes owns `/pause` (its emergency stop), `/status` and `/resume` (and `/start`), so the journal never registers or
  routes them: routing only `/pause <run>` would still leave the keyboard's bare `/pause` stopping Hermes. `next`,
  `skip`, `back`, `break`, `program` are not in Hermes' registry (checked against `hermes_cli/commands.py` and the
  dated `config.HERMES_COMMANDS`), so they are plain plugin commands and the reply keyboard's text buttons reach them
  as typed text. They join `config.RESERVED_COMMANDS` and `library` reserved ids (with `insights`). In a gated chat a
  non-admin needs all five in `user_allowed_commands` (DEPLOY.md, WP4 step 1b). Each spawns `journal program <action>
  <run> --notify` (it waits for the tick's lock; an error is sent to the chat); `/program` answers at once (a read).
  `/start <program>` (ids and aliases) starts or resumes; `/start fix-life 3` jumps; `/start fix-life insights`
  compiles. `/start nope` now lists the programs after the practices (an existing assertion changed on purpose), and
  the two registered-command lists gain the five names.
- **WP4 — the open phase takes every message; a phase the run has left takes only direct replies.** PRACTICES.md §4.1
  says `capture.match` is untouched; §4.3 needs a correction inside the settle (and every reply under `advance: next`)
  to join the open phase, which "first message while visible" cannot do. So `capture.open_phase`: a phase record with
  `phase_open` (set when sent, cleared with `advanced_at` when the run moves) matches every message while visible; the
  sweep asks the same at the message's own time. A phase that was answered or skipped no longer takes the next
  message by rule 2 (only a direct reply, which lands under that phase's key). Practices are unchanged.
- **WP4 — the advance key and the visit.** `<run>:<session>:<phase>:<newest capture id>` for a settle,
  `…:cmd<visit>` for a command, where `visit` counts arrivals at the phase, so `/back` then `/skip` is a new key while
  a stale settle spawn from before the `/back` is still the used key. A transition writes the run (`send_due`) before
  sending; the tick's `programs` step sends a phase owed a send. `/next` between sessions begins the next one; `/next`
  on a paused run says it is on a break; `/back` on phase 1 is refused (no crossing into the previous session).
  `/start <program>` on a run whose open phase was answered during a break moves on from that answer instead of
  re-sending the phase.
- **WP4 — review fixes: an open phase is the newest prompt, a break closes it, a command knows its phase, a send
  never closes a private window.** (1) The open phase takes every message only while no later prompt of any kind has
  been sent in the chat (`capture.superseded`; the sweep asks it at the message's own time): a ritual sent after it is
  answered as on `main`, so DEPLOY's "capture of practice replies does not change" holds; the phase then takes direct
  replies only until the ritual is answered or folded away. (2) `/break` closes the open phase in the ledger (`pause`
  folds it): during a break only a direct reply is captured, `/start` carries on from one or re-sends the phase, and the
  reply note stops promising the next phase. (3) `/next`, `/skip`, `/back` carry `--expect session:phase:visit`
  (read by the plugin when the command arrives); a command whose phase the run has since left logs "already moved on"
  and does nothing (a settle, a second tap, the tick's lock held through model calls). `settle` already did this.
  (4) The settle waits while a bare `/x` window is open (or the privacy pass cannot run): a phase send ends a window
  (`privacy.py`), so sending automatically while he talks privately would capture his next private message. The tick's
  `step` retries; after the window's first `quiet_minutes` of silence the phase goes out. His own `/next` still sends at
  once and, as every prompt does, ends the window. (5) Hermes runs plugin commands only on its idle path; mid-reply they
  become text in her turn. The dispatch hook (which runs first) therefore runs `/next` `/skip` `/back` `/break`
  `/program` itself in the journal's chat, answers in the chat when there is something to say, and drops the event;
  the registered commands stay for any path the hook misses. (6) A phase message folds to a header line the sweep now
  knows (`sweep.PHASE_STATUSES`), so a reply quoting a folded phase lands under that phase, not the open one. (7) A run
  completes when every session is completed: finishing a session reached by a jump points `current` at the next session
  not yet done (the first one before it after the last), and the session he jumped away from is marked `left` (it
  restarts from its first phase, in the same entry). (8) A bad annotation answer is one attempt for a session's entry
  (all its phase prompts count it), and one model call a tick. (9) Re-sending a split phase keeps every earlier message
  id in `previous_message_ids`.
- **WP4 — cross-review fixes.** A run's activity is its last transition or his newest answer to one of its phases
  (`programs.last_activity`: `current_run` and a situational run's `expires_hours` use it, since a capture changes only
  the ledger); a failed preliminary chunk of a split phase counts as a failed send (`tick.count_send_failure`: alert,
  then wait) and a chunk already sent is kept for the retry (`chunk_ids`); a retried session summary says the same as the
  first (`next_line` stored on the session, the document recomputed); a malformed `annotate:` rejects a situational
  file; a prompt sent again keeps its earlier send times (`earlier_sent_at`) so the sweep still files an answer given
  before the re-send; the last phase marks `completion_due` and the tick's `step` finishes a completion that died;
  the session's entry follows where capture put the first answer (`programs.entry_stem`, `capture.entry_stem` for the
  later phases), so a file of his that appeared at the planned name is never written to; `/skip` and `/back` refuse a
  paused run (a command queued behind the tick lock could un-pause it or mark the phase skipped).
- **WP4 — cross-review fixes, second round.** An audio answer not yet transcribed holds the settle; a completed run's
  unsent summary is retried by the tick and the attempt that uses the last try alerts; the retry recomputes the summary
  and the document (the entry's `## Summary` holds both); a re-compiled insights document that he has written in is left
  as it is and a new numbered one is made (`insights_sha` on the run); `/start` on an *active* run sends the phase again
  (only a run that was paused carries on from an answer given on the break, and not under `advance: next`); a phase
  prompt keeps the spans in which it was the open phase (`open_spans`, read by the sweep at a message's own time), so a
  break and a re-send are told apart; a jump closes the old phase at once. *Not changed, on purpose:* a phase he
  answered and then `/skip`ped keeps his answer in the summary (the words are his, and `/skip` after an answer means
  "go on"); prompts of a completed run age out of the ledger at `KEEP_DAYS` like every prompt (the entries stay).
- **WP4 — cross-review fixes, third round.** A settle ignores the answers given before a `/back` reopened the phase
  (`reopened_at`; the earlier advance was by command, so its key did not cover them); a completed session whose
  message was never attempted is sent by the tick (zero attempts counts); an untranscribed audio answer holds the
  settle only when transcription is configured.
- **WP4 — cross-review fixes, fourth round.** An insights file with no noted hash (the engine died after writing it)
  is treated as possibly edited: a new numbered one is made; run ids carry 24 bits and are checked against every run; a
  long quoted block cut to Telegram's limit has its tags closed; a program id that reads as entry *n* of a practice
  (`morning-2`) is refused, as a practice id would be; the engine's note about an untranscribed recording is not put in
  a prose slot. *Not changed:* `_(audio file — not transcribed)_` still stands as the phase's answer in the entry and
  the summary (an answer exists that could not be read; calling it skipped would say he did not answer).
- **WP4 — the program reply note keeps the journal reply frame.** §4.5's `[Program reply — …]` would not be recognised
  by the readers that strip or skip the hook's note (`context.clean_user_text`, `sweep._HANDLED`, the conversation
  writer's `verbatim to <path>`), so the note is `[Journal reply — program reply: … saved verbatim to <path>. … and
  annotations are written automatically.]` with §4.5's content (which program, session, phase; the engine moves on
  itself; don't ask the next phase's questions).
- **WP4 — the session entry.** `YYYY-MM-DD-<program>-sNN.md` (situational `YYYY-MM-DD-<id>.md`; the next free `-N`
  when another run has the name), created at the first answer like every entry (the journal only holds answered
  entries), so a phase is folded under `## Prompt` when it is first answered, not when sent (§4.1 says as sent); a
  re-sent phase is not folded twice, and a reflect phase sent with its template says `_reflect: skipped (no model)_`
  there. The program's intro is on the first message of a new run but not in the entry. `## Summary` carries a hidden
  `%% journal:summary %%` mark (as `## Conversation` does) and ends his words and the conversation, so a late direct
  reply still lands above it; the copy of his words in it has `#`/`##` headings demoted (his blocks are untouched).
- **WP4 — summary and document slots.** `{N.M}` is his whole answer to that question's phase (§4.7), but a phase is
  quoted once per template: a later slot of the same phase says `_(in the answer above)_` (S1's 1.1 and 1.2 would
  otherwise repeat the whole phase-1 answer); `_(skipped)_` for a skipped, off-the-record or unanswered phase. A prose
  slot (`slot.<name>: 1.1`, or `s1:5.1` across sessions) takes his answer only when it is one line of at most 140
  characters, else the slot's name in italics: dropping a five-question answer into "in the area of …" reads as
  nonsense. `{user}` is his name. The ported summaries keep §4.9's slots; the original "insights for insights.md"
  lists (which needed a model) and button lines are gone.
- **WP4 — reflect and bridges are two settings.** §4.4 gates the bridge with `programs.reflect`; here
  `programs.reflect` (default on) asks the model for a reflect phase's construction and `programs.bridges` (default
  off: one more model call per question phase) adds the bridge. Both validate (`check_reflect_phase`: ≤ 900 characters, not
  failure text, every quote in his answers this session; `check_bridge`: one paragraph ≤ 400, no question, quotes
  from his last answer) and fall back without waiting; the construction stands in for the phase's Task/Analysis
  blocks (after the intro when it has none, S6 P3). `programs.keyboard: false` drops the reply keyboard (the
  documented fallback) without a code change.
- **WP4 — what the port changed.** Front matter `role` is a one-line stance per session (Decision 12), not the
  original persona biography; `mission` and the first quote moved as written; the rest of each Mission section (the
  7 steps, the 3 phases, the 9 stages, a second quote) is the session preamble, sent with phase 1, since those phases
  refer to it. `Transition` lines lost their `After answers: "…"` wrapper; letter ids (`**4A.1**`) are reference text;
  S10's table is a list, 5.2 is dropped and 5.3 is the closing line (under `Completion`). The originals are kept in
  `tests/fixtures/fix-life-en` for the content test.
- **WP4 — annotations once per session; the day reflection does not wait for one.** Phase records are annotated only
  once the session completes (every phase record of it then carries `session_complete`; the first answered one is
  annotated, and the others find the annotations already written), and `reflect._in_progress` ignores an
  unfinished session, which may run for days. A session's entry is read by the day reflection like any entry.
- **WP4 — a long phase is split on its boundary.** Over 4,096 characters the phase goes out as two messages (up to the
  questions, then the questions and the hint); the last is the reply target and the first is in
  `previous_message_ids`. No fix-life phase is that long today.
- **WP10 — `serve.allow_write` is enforced, and fails closed.** A route that changes the journal is registered as
  `api.WRITE`; any value of `serve.allow_write` other than the boolean `true` (`false`, `"no"`, `"yes"`, `0`) answers
  `405 {"error": "read-only"}` after the token check and before the body is read, and doctor names a value that is not a
  boolean. Pairing and `POST /logout` are not journal writes and stay open (a read-only server can still be paired).
- **WP10 — a web write is the engine's write.** `capture.capture_web` and `capture.add_web_block` call `record` /
  `entries.record_reply` under `ledger.locked`, the same lock and function the hook and the sweep use. A reply to a
  practice's open prompt (the newest prompt of that id that is sent, unfolded, unanswered and inside its window: the
  rule `capture.match` uses, now `capture.open_prompts`) is rule `web` and sets `needs_edit`, so the tick folds the
  Telegram message to "answered ✓". With no `practice`, or a `practice` with no open prompt, the words become a `/j`
  note of their own (API.md's rule, kept as written; the response's `rule` says which happened, so a client can tell
  him it became a note). Captures carry `source: "web"` (`"audio"` for a recording) and `via: "web"`; the entry's
  heading says `text`, as for every typed reply. An optional `client_id` makes a retry harmless (it is stored as the
  capture's own `client_id`, never as `platform_message_id`, which is a Telegram message id the tick threads its
  annotation reply under; a repeat returns `200` and the first result; a block on an entry the ledger no longer
  knows is remembered for three days in the ledger's `web_blocks`). `at` stamps the heading and the capture; it
  must carry an offset and be at most five minutes ahead. The open prompt is chosen by the server's clock, and only
  one sent at or before `at` is answered: a note backdated before a prompt was sent is a `/j` note of its own.
- **WP10 — `/x` and the engine's marker on the web.** The web never reads the chat, so the privacy pass has nothing to
  decide for a web write; what holds is the command itself: text that starts with the configured opt-out command
  (`capture.opt_out`, so `conversations.opt_out_prefix` counts) is refused `422 off-the-record`, nothing is written,
  and what he typed stays in his browser. A line shaped like the engine's own marker (`%% journal … %%`) anywhere in
  his text is refused `422 reserved-line`: it could pass for her voice, or for a program's `phase:N` key. Both are
  refusals, never edits of his text. An upload named in a refused request stays unclaimed.
- **WP10 — locks are bounded, not changed.** `ledger.deadline(seconds)` sets a per-thread absolute deadline that
  `locked` and `locked_state` honour (poll with `LOCK_NB`, then `ledger.LockBusy`); every write handler runs inside
  `deadline(5)` and a `LockBusy` is `423`. The hook and the tick set no deadline and wait as before. A request takes
  the ledger lock, or `library.held` (the practices directory's `locked_state`), never both, so the tick → ledger →
  state order is not at stake; `tests/test_locks.py` runs a hook capture, a tick round (fold, prune, state and
  library locks) and web writes together and checks nothing is lost or doubled.
- **WP10 — blocks.** `POST /entries/{stem}/blocks` goes through the ledger prompt whose entry it is (so the tick sees
  the reply), else straight into the file (an entry the ledger has pruned, or one the companion started): there is
  then no capture for the tick, so an audio file added that way is kept but marked not transcribed. Nothing above the
  new block moves; `entries.record_reply` strips only the blank lines around his words section. There is no route that
  edits or removes a block (PUT/PATCH/DELETE on an entry or a block are 405/404 and a test walks them). A block on a
  program session entry (`program:` in its front matter), or any `phase`, is `409 phase-not-open` until WP4 is
  installed: no run says which phase is open, and guessing would write a phase answer into the wrong place.
- **WP10 — meta.** `PATCH …/meta` accepts `mood`, `people` (lists of up to 60 characters, no commas or brackets;
  written `mood: [a, b]`) and `starred` (written `true`); an empty list or `false` removes the key. `mtime` is
  optional here (the merge is key by key); with it, drift is `409`. Any other key is `400`, immutable ones included.
  `entries.set_meta` rewrites the front-matter block only and carries the rest over byte for byte, under the ledger lock.
- **WP10 — the library.** `PUT /library/{id}` takes `{raw}` or `{definition}` (the shape `GET` gives) plus the
  `mtime` it was read at, parses strictly (`library.parse`; a definition goes through `library.from_dict`, is rendered
  and must read back as written), checks the id (`library.check`: reserved, slot clash; the URL's id must be the
  file's) and saves the **canonical** text (`library.render`), so a line of prose between questions, which the parser
  ignores, is not kept; `?validate=1` shows the text that would be saved, with the problems, and writes nothing
  (`200 {valid, problems, raw}`). 422 lists problems and writes nothing; a built-in is `409 builtin` until forked
  (*superseded by BUILTIN-EDIT: a `PUT` of a built-in is his edit of it, in place*); an
  existing user file needs its `mtime` (`400` without, `409` on drift: the file Obsidian changed is never overwritten).
  **A PUT to an id nobody has creates a user practice** (API.md listed 404 for PUT; FRONTEND.md's "New practice" needs
  a way to create, and this is the one route that already has the validation). The file is found by id, whatever its
  name, else `<id>.md` (`409` if a file of that name exists but does not parse: delete it first). `DELETE` removes
  that file (a fork reverts, a practice of his own is gone), `409 builtin` when there is none to remove, and `409
  active-run` when `state_dir/runs/<id>/*.json` holds a run that is `active` or `paused` (none until WP4). Writes take
  `library.held(practices_dir)`.
- **WP10 — settings.** The allow-list is `config.WEB_WRITABLE`, a tree: `location`, `timezone`, `coordinates`,
  `windows.{collapse_hours, grace_hours, opener_budget_seconds, annotate_after_minutes}`,
  `reflections.{day,week}.{enabled, fallback_time}`, `conversations.quiet_minutes`, `programs.settle_minutes` (the key
  WP4 reads; accepted here so the web app need not wait for it), `today.{enabled, max_chars, cache_minutes, sources}`.
  Dotted keys are the nested form. Anything else is `400 key-not-allowed` naming it; a bad value is `422`; the
  check runs before anything is written. `config.patch_values` merges a nested change into the value the owning layer
  holds and writes the top-level key through `write_values`. A key whose layer is Hermes settings is `409` with the
  `hermes config set plugins.entries.journal.settings.<key>` line; so is a key from the environment; so is any key when
  there is no config file and the install is under Hermes (a file made at the standalone path is one nothing reads).
  `location` is looked up first (`location.set_location`, which writes location, timezone and coordinates together and
  logs the change; `timezone` beside it overrides the lookup's), after the ownership of all three is checked, so a
  Hermes-owned timezone stops it before the geocoder is called. Sending `coordinates` with `location` is `400`. The
  answer is `{written: {key: layer}}` with the keys the client sent.
- **WP10 — uploads.** `POST /uploads` (multipart, one audio part, at most 25 MB; the 1 MB JSON limit does not apply
  to this route) is parsed by a small splitter, not `cgi` (gone in 3.13) or `email` (three copies of the body in
  memory). It is kept in `state_dir/uploads/<id>.bin` (0600) with a record, claimed by an entry or a block
  (`audio.keep`, as a Telegram audio file; `transcript: "pending"` when a backend exists), single use, and deleted
  after an hour (swept when the next upload arrives; an unclaimed one is not served by any route).
- **WP10 — sends and the sandbox.** `POST /library/{id}/send` spawns `python -m journal [--config …] [--hermes-home …]
  send <id>` detached (stdin closed, output appended to `manual-trigger.log`), as `/start` does from the chat. The child
  is in the serve unit's cgroup and sandbox: it counts against `MemoryMax=768M` and `TasksMax=64`, cannot write under
  the home directory except `ReadWritePaths`, and mirrors into the chat session only if Hermes is importable there
  (otherwise `mirror` queues it for the next tick). Accepted for v1 (Decision 7 says the figures are to be measured);
  the first checks in DEPLOY.md watch for it. The unit is not widened for the config file: `PATCH /settings` writes the
  config file and answers `503` if its directory is not in `ReadWritePaths`; a drop-in is the operator's choice. *Superseded 2026-10-26 by SERVE-UNSANDBOXED: the unit has no sandbox, so the child is limited by the cgroup
  (`MemoryMax`, `TasksMax`) and file permissions only, and the `503` means the config directory is not writable by
  the service user.*
- **WP10 — programs are stubs.** WP4's `programs` module was not on `main` when this was written (it is now; the wiring is still raised under WP4). `POST /runs` and
  `POST /runs/{id}/{next|skip|back|pause|resume|abandon|insights}` answer `404` (after a `400` for a missing `program`),
  the same answer the read routes give, and spawn nothing; `api.WRITE` routes for them are registered so the table
  is complete. WORK-PACKAGES.md's test "a web block on a program phase advances by the program's rule (spawn stubbed)"
  cannot run until WP4 lands; whoever merges the later of WP4 and WP10 wires `writes.block_add` (open phase check,
  then `_spawned(req, ["program", "advance", run])`), `run_start` and `run_action`
  (`_spawned(req, ["program", action, run])`) and the `409` for a wrong state, and adds that test. *Done by the WP10
  follow-up* (next entries).
- **WP10 — the web writes only to files the engine wrote.** A block or a meta change needs the file's front matter to
  carry the engine's `type: journal` and to claim an id the name can mean (`document.engine_file`, the test
  `capture.entry_stem` applies for Telegram). A hand-written `2026-10-13-evening.md` is readable but answers `409
  not-engine-entry` to a write. Line endings in his text are normalised to `\n` before the opt-out and marker checks
  and before writing (a bare `\r` would otherwise slip past the pattern and become a line when the file is read back);
  an upload's name loses control and line-separator characters; a front-matter value that `splitlines()` would split
  is refused.
- **WP10 — settings have ranges, not just signs.** `windows.collapse_hours` 0.25–72, `grace_hours` 0.25–24 (under one
  15-minute tick a scheduled slot can be missed; doctor now says so for a config file that sets it), `opener_budget_seconds`
  1–900, `annotate_after_minutes` 0–10080 (whole minutes; the loader would truncate a fraction silently), `quiet_minutes`, `settle_minutes` and `cache_minutes` up to 1440,
  `today.max_chars` 200–20000. `today: false` in a layer reads as `{enabled: false}` before a web change merges into it.
- **WP10 — a spawned send carries `HERMES_HOME`** (the profile home) as the plugin's own spawn does; without it
  `mirror.to_chat` refuses and nothing queues. Whether the opener's model call works inside the unit's read-only
  home is unmeasured: DEPLOY.md check 5 reads the send's `opener_source` from the ledger.
- **WP11 — a web app, not a PWA (decision 10; superseded 2026-10-20 by decision 11 and the PWA package below).** No `vite-plugin-pwa`, no service worker, no manifest, no offline
  ribbons; FRONTEND.md §4 is now "connection behaviour" (online only: a failed read says so with Retry and never
  shows an older answer). The static handler still maps `.webmanifest`; nothing in the build uses it.
- **WP11 — the build and its guard.** `web/` (Preact 10, preact-iso, TypeScript, Vite 6, vitest 3; hand CSS, no
  component library) builds into `src/journal/serve/static` with `base: "/"`. `.github/workflows/web.yml` (Node 22):
  `npm ci`, type check, vitest, build, upload the build as the `static` artifact (on every run), fail when
  `git status` shows `src/journal/serve/static` changed; a second job runs the Playwright smoke (`web/e2e`,
  desktop and phone viewports) against `tools/serve_fixture.py`, the real server over the Python suite's neutral
  journal with a fixed clock. The committed copy is the artifact of a CI run, not a local build. `static/build.json`
  holds `{"source": <sha256 of the build's inputs>}` (no timestamp, so a rebuild is byte-identical);
  `serve.static.web_source_hash` recomputes it in Python, `tests/test_web_build.py` fails a `web/` change that did not
  rebuild `static/` (Node never runs on the host), and doctor's `serve assets` row names the build. Inputs: `index.html`,
  `package.json`, `package-lock.json`, `tsconfig.json`, `vite.config.ts`, `src/`, `scripts/`, `public/` (not tests or
  e2e, so a test edit never needs a rebuild).
- **WP11 — `/today` carries `week`, added by the route, not by `today.collect`.** API.md said the week strip's field
  would be added to `collect`; that would change the dict the thread-start block renders and the pinned
  `tests/fixtures/today.json`. The route returns `{**collect, "week": [...]}` (seven local days, oldest first; each
  `{date, weekday, answered, missed, state}` with state `answered | partial | missed | none`) and
  `test_serve` asserts the rest equals `collect` exactly. `insights/weeks` and the strip share one rule
  (`_prompt_outcome`: a capture is answered, a closed window with none is missed, an open prompt is neither). Program
  phase prompts (`program` set) are in neither: `/skip` is recorded on the run, not the ledger, so a skipped or
  passed-over phase would read as missed, and Today's rows leave them out too (found in review once WP4 was on `main`).
- **WP11 — two more additive API fields.** Entry documents carry `voices: {his, hers}` (`names.user` or "You";
  `names.companion`), because the callout must be labelled with her name and the blocks do not carry it;
  `EntrySummary.flags.audio` and `?audio=1` on `/entries` and `/days` serve the "has audio" filter chip (FRONTEND §1.2
  asks for the indicator and the filter; the summary had neither).
- **WP11 — Library lists programs (found by the Codex review).** `GET /library` appends the programs and situational
  definitions (`kind` `program|situational`, `sessions`, `phases_total`, `active_run` from `programs.active_runs`,
  `schedule: []`); `GET /library/{id}` answers a program with its sessions' questions as `sections`, the program file as
  `raw` and `sessions: [{number, id, title, raw, phases}]` (API.md). Read only. Without it Frameworks and the program
  filter chips were empty. The client capitalises a file's `group` (`frameworks`).
- **WP11 — the week strip's mixed day.** A day with an answered prompt and one still waiting is `partial` (it was
  `answered`, which told the reader every prompt was answered); `_prompt_outcome` now says `open` for a prompt inside
  its window. A day with only open prompts is still `none`. Titles lose only the engine's date suffix (`Mind — Body`
  keeps both halves); Today and Library also listen to `runs-changed`; a pairing code that failed on a 5xx or a network
  error can be retried from memory (it is out of the address at once); the second `/j` note or slot of a day takes its
  base kind's label.
- **WP11 — Codex round 3.** A program session entry's `prompt.questions` come from the program's own session (sections
  `Phase n: Title`; `practice` names the program's title), so the Entry view shows what was asked; `GET /library`
  serializes `library.with_slots` (the `schedule.<id>` override that the tick uses); a row's `stem` is the prompt's
  `entry_path` stem, then `stem`, then `id` (a collision renames the entry); the stream reports `library-changed` for a
  program's folder (`<id>/program.md`, `<id>/sessions/*.md`); Entry also follows `ledger-changed` and `tick` (a day
  reflection is not an `entries-changed`); Entries follows `library-changed`. Known and left: an audio-only entry still
  waiting for its transcript has no first line, so it is not in `today.entries` and its row has no Open link yet.
- **WP11 — Codex round 4.** `useResource` keeps the answer with the inputs it was read for, so a changed filter or id
  never shows the old answer for the render before the new read starts; Settings follows `tick`, Entry also
  `library-changed`, each Insights week the ledger and tick. Not taken: Entries keeps its filter chips out of a failed
  `/library` read (an empty library, no error line) on purpose: the list is the page, the chips a nicety, as on Today.
- **WP11 — Codex round 5.** A program session entry's `prompt.phases` (`[{number, title}]`, from the program's session)
  lets the phase dividers say `Phase 2 · The 5-Year Tuesday`; Insights also follows `tick` (a prompt passes its window
  with no file changing). Codex kept finding "subscribe view X to event Y" after each round; the rule now is: a view
  follows every event whose data it reads (`entries`, `ledger`, `runs`, `library`, `tick`). A new view declares it.
- **WP11 — known, not taken.** Editing the deprecated `schedule.<id>` override in the config while the Library is open
  does not push a refresh (the stream fingerprints definition files, not the config); a reload shows it. The override
  is deprecated in favour of the practice files, which do report. *Closed by WP13:* the override is gone.
- **WP11 — `today.collect(stems=True)`.** The Today route asks for the entry stem on each practice row and on the
  reflection (additive; the block and its goldens never pass it): a practice with two slots has two rows with one id, so
  linking by an id prefix gave both the first slot's entry, and a reflection written as `<date>-reflection-2` had no
  link. The audio flag (`flags.audio`, `/entries?audio=1`) counts audio embeds only (`![[x.ogg]]`), not `![[x.png]]`.
- **WP11 — `tests/fixtures/api/*.json` pin the answers the web tests read** (eleven GETs over the neutral temporary
  journal, paths and mtimes normalised; `status` and `doctor` are host-specific and are not pinned: the web tests use
  small inline objects). `tests/test_web_fixtures.py` compares the live answers with the files and regenerates them
  with `JOURNAL_UPDATE_FIXTURES=1`.
- **WP11 — the client's boundary.** `schema.ts` parsers keep known fields and drop the rest (decision 7 of
  FRONTEND.md); a wrong type is an error naming the field, shown as "unexpected shape". The settings tree is kept as
  JSON and shown generically (the server already redacts secrets to `<set>`). Entry text is rendered as text
  (`white-space: pre-wrap`), never as HTML; the companion's Markdown goes through a ~100-line renderer (paragraphs,
  bullets, bold, italic) that builds elements from data, never an HTML string.
- **WP11 — pairing fallback is a pasted pairing code, not a pasted bearer token.** FRONTEND.md decision 6 kept
  "Bearer paste" as a fallback; the cookie is `HttpOnly` precisely so page script never holds the token, and storing a
  pasted bearer token in `localStorage` would undo that. The pairing page takes the code (or the whole link) in a
  field and posts it to the same `POST /pair`. The code is removed from the address as soon as it is read.
- **WP11 — what Today, Entries and Library do not do yet** (they read; WP12 writes): no Reply / Send now / Start /
  Pause / Continue buttons, no "+" sheet, no composer, no meta sheet, no fork/edit/reset, no Run screen (`GET /runs` and the transitions are served since the WP10 follow-up, but no screen uses them yet). Differences from the sketch that are choices: a day in the
  week strip links to `/entries?day=YYYY-MM-DD` (the list filtered to that day, with "Show all") instead of
  scrolling a long list to it; the list pages by cursor with a "Load more" button instead of infinite scroll;
  Settings is a gear in the header; the Library groups by `group` when a definition names one, else Frameworks
  (programs), Daily (scheduled) and Situational (on demand). *Closed by WP12* (below): the buttons, the composer, the meta sheet, the fork/edit/reset flows, the Run screen, the program cards and the "+" sheet exist.
- **WP11 — program progress, and the program reads left for WP12 (found by the review).** `GET /insights/weeks` fills
  `program_progress` (program id -> a line such as `"3 of 10 sessions done, 1 this week"`), from the run files: a
  program shows in a week where one of its runs began or finished a session, and in the current week while a run is
  going; the newest run begun by the week's end speaks; "done" counts sessions completed by the week's end. The
  Insights card already printed `program_progress` as `id: line`, so no web change was needed. Not built here, and
  deferred to WP12 on purpose rather than left out silently: on Today a card per active run and the "No program
  running; start one from the Library" empty state (FRONTEND §1.1; today shows the one `programs.today_line`), the
  quiet list of today's scheduled session-10 interrupts with their times (§1.1; `GET /runs` already carries
  `scheduled`), and the Library card's progress bar from the active run (§1.4). All three are built on `GET /runs`,
  and a run card without Continue / Pause and a Run screen to open is a label with nothing behind it, so they ride
  with WP12's run controls. Until then Library cards show the `active_run` badge and Today the one-line summary.
- **WP11 — Insights reads 26 weeks** (`/insights/weeks` with `from`/`to`) and steps one
  week at a time; each week reads its own reflections (`/reflections?from&to`), because one capped list of the
  newest 200 left the oldest weeks empty; `/insights#<reflection stem>` opens the week and the reflection it names (Today's "carry
  forward" and the Entry's Analysis tab link there).
- **WP11 — Codex round 6: four points fixed.** (1) `GET /library/{id}` of a program already returned `sessions`
  (every phase, questions or not); the client's parser dropped it, so a phase with no question was invisible. It is
  parsed now and the detail lists each session's phases, with their questions beneath. (2) A situational definition
  (`kind: "situational"`, one session) is program-backed: its card says "On demand · 1 session · N phases", not just
  "On demand"; the test is `labels.isProgramBacked`. The Library group still comes from the file's `group`. (3) A
  `last-tick.json` from before version stamps (`at`, no `code`) reads "ran before versions were stamped" with the
  doctor's own wording, not "has not run yet". (4) When the browser closes the event stream for good (a refused
  open), the client makes one authenticated read (`/status`) per attempt; a 401 there marks the browser unpaired, so a
  rotated token no longer leaves a page of private data retrying silently. The probe is the existing `get`, no new
  endpoint.
- **WP11 — review round (the last): five points fixed, one reading kept.** (1) A block under `%% journal
  interrupt:N %%` carries `interrupt: N` (and `phase: null`; the key is present only then, so the pinned fixtures
  are unchanged) and the entry view gives it an "Interrupt N" divider, then the next phase's divider again; this closes
  WP5's raised point. The label is the number only: the interrupt's question and offset are in the entry's `## Prompt`
  callout. (2) An audio embed is any `![[name]]` that `audio.media_type` calls audio, the test `/media` itself uses
  (`api.media_type` now delegates to it): `hooks.original_extension` keeps the sender's suffix, so a kept `.oga` or
  `.aif` is a recording and gets its player. (3) `prompt.phases` and the program questions come from the session
  number the document reports (the name's, else the front matter's), and a number outside the program (`0`, `-1`,
  too large) finds none; before, `session: 0` indexed from the end. (4) The web client keeps its one `/events` stream
  across view changes and closes it after 5 s with nobody listening (`IDLE_MS`): the server frees a closed stream's slot
  only at its next write (a ping, up to 25 s), so a close and reopen on every navigation filled `MAX_STREAMS=8` after
  about eight clicks and refused the open view's pushes and other devices. Left as it is: the server still cannot tell
  a vanished client before its next ping; shortening that is a server change with its own cost (a thread per stream).
  (5) API.md's `/today` row says what the route returns (`week`, the row and reflection `stem`) and the entry shape
  has `prompt.phases` and `interrupt`; the earlier "`/runs` is still `[]`" and "until wired" lines were stale after
  the WP10 follow-up and are corrected; DEPLOY's WP11 section says it deploys with or after window B and rolls back
  to the previously deployed sha, not the WP10 commit.

- **PRIV — coverage is proven by rows read, not by a stamp.** A saved pass (`conversations.json` `privacy.at`) says
  when a pass ran, not which rows it read, and WP9's `_unpersisted_from` trusted it as proof: with the sessions
  database missing or misconfigured for more than 48 hours, another chat id, the writer enabled after a first pass,
  or a clock that ran ahead and was corrected, a pass was saved over rows it never saw, and the writer then wrote a
  `/x` exchange from its cursor (seen by a read-only verifier after earlier PR 15). Rule: a view records where it began
  recomputing (`View.start`), and **a reader that holds rows older than that asks `privacy.covering(cfg, oldest)`**,
  which re-takes the view from its oldest row (and 48 hours before it); saved results are a floor (more private),
  never the proof that a row is public. Readers that use it: the conversation writer (its oldest settled row), the
  sweep (its lookback, which can be set above 48 hours), the outage catch-up (`max_age` plus a day: 72 hours by
  default), the pack (`telegram_history.days`), the quote verifier (every row it reads) and annotation alignment
  (the prompt's time). The hook's end-state checks (`window_open`, the tool guard's taint) look only at the last 48
  hours and keep `view`. Besides: `update` saves no pass while the configured sessions database is not a file;
  `view(since=…)` recomputes from 48 hours before `since` (a backfill keeps a window or tainted turn begun just
  before `--since`); the writer also checks a row's own marks (`row_is_off`), as the other readers do. A later
  reader of chat rows follows the same rule. Cost: a pack or verifier call recomputes over its whole horizon; the
  view cache is keyed by start so the two views `covering` may ask for do not evict each other.
- **PRIV — a compaction copy is private when its original is.** Compaction stores a session's tail again (same
  session, role, time and words, a new id); the pass skipped copies, so a copy of a private row never got a private
  id, and readers of raw rows (annotation alignment; the catch-up, which reads only active rows, so only the copies)
  showed it. `conversations.rows` now carries the original's row id in its `copy` field (None for an original);
  the pass marks a copy private exactly when its original is (also when the original is private by a saved result
  only), and saves the copy's id with the rest. A copy is still no activity of its own (it neither opens nor
  extends a window), and the writer still reads only the first.
- **PRIV (review) — the wider copy rule.** The first rule above found copies only in the same session at the same
  time. Hermes also stores the carried tail with the compaction's time (older Hermes, or its best-effort timestamp
  carry failing) and, when `compression.in_place` is false, in the child session of a rotation. A live
  `state.db` held such copies (read-only count), with a new time and no shared `message_uid`, and the rule missed
  all of them: the writer wrote steered `/x` words and her private reply, and
  the catch-up listed them. Now a copy is an earlier row of the chat (any of its sessions) with the same role,
  words and Telegram id, at or before the copy's time, with **words** (a tool step has none; the wider rule never takes empty rows
  for copies of each other, or the writer would lose its tool-step events; the older same-session, same-time rule is
  unchanged), and either his Telegram id is there (a
  repeat has another) or, for her rows and his without an id, the earlier row is archived (`active = 0`) or its
  session ended by compression. Two live replies with the same words stay two replies. Limit, taken on purpose:
  a reply she genuinely repeats after the first was archived (a rewind, a session reset) reads as a copy, so the
  writer skips it and the pass gives it its original's answer; to keep that from being a way into an `/x` turn, a
  copy with no Telegram id whose original is public is still private inside an open window or tainted turn (more
  private, never less). Rows are matched in Python over the chat's rows with words, not in SQL (a correlated
  subquery scanned the table per row: 4 s over a live install's whole history, 30 ms now). Not covered: a carried tail
  whose words were changed by compaction.
- **PRIV (review) — `covering` also re-takes at the edge.** A view begins at `now - 48 h`; a reader whose oldest
  row sat exactly there (the sweep's default lookback) was given the default view, so a bare `/x` begun just before
  it was not known when the passes that should have seen it had run on a clock that was ahead (they saved nothing
  for those rows). `covering` now re-takes unless the view already began `RECOMPUTE` before the oldest row: the
  writer and sweep each run one more pass over about 48 more hours per tick (cached with the other).
- **PRIV (review) — annotation alignment reads the configured chat only.** `context.companion_reply_after` for a
  prompt recorded in another chat (`chat_id` differing from `cfg.chat_id`) returns nothing: the pass computes the
  configured chat's rows, and her rows carry no mark of their own, so a reply in a tainted turn there read as
  public. This reverses the WP-era behaviour "a prompt recorded in another chat reads that chat" (the test now
  asserts None); the cost is no alignment text for such a prompt, which the annotation does without.
- **WP5 — what counts as a confirmation.** A reply that is, whole, `YYYY-MM-DD HH:MM` or `HH:MM` (PRACTICES.md §4.8's
  pattern with a two-digit hour; `6:30` is not read; the time alone means tomorrow, the day after the local date he sent
  it, not the day the settle ran). Anything else is kept as his words and costs nothing. Of the blocks he sent in the visit to the phase the
  newest one that parses wins, so a correction inside the settle replaces the first try; an answer from before a
  `/back` is not read again. A confirmation whose last interrupt is already over is refused like free text (the ask
  says the day is over). `/skip` and `/next` go on with nothing scheduled (and a one-line note for `/next`): they are
  his own act, so the settle's "ask again" does not apply to them. A `/next` after a `/back` to a phase already
  confirmed keeps the interrupts that were timed and says so; a `/skip` there cancels them (the phase says it goes
  on without them); one after a day that is over says it is over. After the single re-ask the settle stays silent;
  the phase waits for a confirmation, `/skip` or `/next` (programs do not expire; `journal program status` says
  `waiting for a day and wake time`). A break does not take the "answered while on a break" shortcut for this phase:
  `/start` sends it again and the settle reads the answer.
- **WP5 — the interrupt lines come from the phase, the ask line from the engine.** `programdefs.interrupts` reads the
  `- +2h: "question"` lines of a `type: schedule` phase (offsets in hours, fractions allowed); a schedule phase that
  lists none is a definition problem. The engine adds the closing ask (`programs.confirm_request`, with an example
  date computed from the send) to the phase's message, and question 3.1 stays as authored (the content test holds the
  original lines), so the phase reads "write your specific times for each interrupt" and then says what to send; the
  engine's line is the last word. Question text is filled with the session's prose slots at confirmation time.
- **WP5 — stored as wall-clock times, read in the current timezone.** `run.scheduled[]` holds `local` (`2026-11-02T13:00`,
  no zone, the authority) and `at` (the same time with the offset of the zone at confirmation, for display). Offsets
  are added to the stated clock time (wall-clock arithmetic), so across a DST change an interrupt is at its stated
  clock time, not so many elapsed hours after waking. `schedule.wall_clock` reads `local` in `cfg.tz` on the day, so
  a `journal_set_location` between the confirmation and the day moves nothing off his clock. A time the clocks skip is
  read with the offset from before the change (the hour after); one they repeat is the first. Compared as instants,
  never as same-zone wall times.
- **WP5 — the grace window, and only the newest of several due.** An interrupt is sent while `now` is in
  `[at, at + windows.grace_hours)` (default 2); after that it is recorded as `missed` and never sent late. When a tick
  finds several of a run due (it was down), only the newest is sent and the older ones are `missed` with
  `note: superseded`: three questions back to back are not the three questions. A send that fails is retried on the
  next ticks within the window and alerts after `SEND_ATTEMPTS` like any prompt (`failed`). Item states: `pending`,
  `sent`, `missed`, `failed`, `cancelled` (the run was abandoned). A paused run still sends them (a break stops
  advancing, it does not move a day he chose); an abandoned run does not. A due interrupt also waits while a bare `/x`
  holds the chat off the record (`_off_the_record`, as a settle does): a send ends that window, so his next private
  message would be filed; it stays `pending` and is sent when the window closes, or `missed` once the grace window is
  over. Session 10 is the last session, so by the protocol day the run is `completed`: `journal program abandon`
  then cancels the pending interrupts of the newest completed run that holds some (or the one named) and leaves it
  `completed`. A bare `abandon` (no run named) while an active run and such a completed run both exist refuses and
  names both (`journal program abandon <run>` ends the one meant): neither guess is undone by a revert.
- **WP5 — an interrupt is a ledger prompt that only a direct reply answers.** Record `<run>-s10-i3`: `kind`/`practice`/
  `program` the program, `run`, `session`, `interrupt: 3` (+ `interrupt_count`, `interrupt_offset`, `interrupt_at`,
  `interrupt_text`), `stem` the session's entry, `collapse_hours` 24, no `phase`. PRACTICES.md §4.8 says "a reply lands
  in the session-10 entry under the interrupt's label": taken as Telegram's reply gesture (and the sweep's quoted
  reply), not "the first message while visible" that practices use, because eight interrupts in a day would make a
  passing remark to the companion a journal entry; an answer typed without replying is ordinary chat: the
  conversation writer files it as it files any chat (nothing is lost, but it is not under the interrupt). An interrupt
  sent after an unanswered ritual takes that ritual out of "the first message after a prompt" (`capture.interrupted`,
  in `match` and `sweep.visible_at`; the web app's own write to a practice is unaffected), so the typed answer is not
  filed as the ritual's. The reply is written
  under `%% journal interrupt:3 %%` with the interrupt folded into `## Prompt` as `> [!question]- Interrupt 3/8 (+6h) ·
  Mon 2 Nov 13:00`. `entries.phase_answers` stops a phase's chunk at an interrupt key, so a phase's answer (and the
  summary slots built from it) never swallows an interrupt's; `entries.interrupt_answers` reads them back. A reply moves
  nothing in the run (`hooks._settle_later` skips it) and the companion's reply note says what it is
  (`programs.reply_note`). No per-interrupt annotation: the session is annotated once, as before.
- **WP5 — the insights document.** Per session (after the phase answers) a section of his answers to the interrupts:
  each question and his answer, or `_(no answer)_`, `_(not yet sent)_`, `_(not sent: missed)_`. The synthesis is
  `programs.synthesize`: only when the program file says `insights: compile+synthesis` or `programs.synthesis` is
  true (fix-life stays `compile`, so nothing new reaches the vault until the owner turns it on); a one-shot without tools
  given the compiled text; `validate.check_reflection("insights", …)` (new limit 5,000 characters, asked for 3,500;
  every quote must be in his own words of the run, the phase and interrupt answers, not the questions, titles
  and summary prose the engine wrote, nor the note about an untranscribed recording, nor an answer added after the document was compiled (it is not among
  the answers above the synthesis), and no quote may run from one answer into the next; a misquote rejects all of it); appended under `## <Companion>'s synthesis`
  with a line saying it is hers. The compiled part is never rewritten by a synthesis; a model outage defers it
  (`outage`: every 30 minutes, an alert once after 6 hours, given up after 7 days, no attempt used); a bad answer is one
  of 3 attempts, then the compiled document stands. A document he has written in since it was compiled (`insights_sha`)
  gets no synthesis, and the write re-checks it under the ledger lock after the model call (up to 240 s): a note he
  added meanwhile is kept and the synthesis is `skipped`. Compiling again with the same answers after a written synthesis changes nothing and asks nothing; while it is
  still pending (deferred, or with attempts used) the record stands, so `/start … insights` does not restart the
  30-minute wait, the 7-day age or the 3-attempt limit. A confirmation is refused as over only when its *latest*
  interrupt is, whatever order the phase lists them in; an interrupt question too long for one Telegram message is
  shortened on a word (the definition file has it whole). An interrupt line reads at most 999.999 hours (a longer
  number is not an interrupt of a day and would overflow a date), one-offs are ordered by instant, and a confirmed
  day at the end of the calendar is refused like free text. An interrupt that asks nothing (`- +2h: ""`) is not
  one; offsets are rounded to the minute they are stored in; "every interrupt is over" is judged by the latest by instant. A program or session title over 120 characters is a definition problem (every message
  header carries it, and Telegram refuses one over 4,096). A synthesis is checked against the blocks of his that the
  compiled document shows, so a later reply under the same phase or interrupt leaves the earlier ones quotable.
  A session may have only one schedule phase (the interrupt ids and a confirmation are the session's). The older
  interrupts of several due at once are saved as `missed` before the newest is sent, so a death in between cannot
  send them next tick. A reply the sweep files late (sent before a `/back`) is told from the new visit's by pairing
  blocks with captures before the `/back` filter. A manual `insights` leaves the outage alert and the give-up to the
  tick's next try (it has nowhere to raise them).
  An interrupt question over 1,500 characters is a definition problem; one that is still too long once its slots are
  filled is shortened on a word and the shortened text is what the ledger keeps (so a reply folds under what was
  actually sent). `/skip`'s cancellation is saved before its note goes out. Switching `programs.synthesis` off stops a
  synthesis that was waiting for the model (`skipped`).
- **WP5 follow-up — review points left open after the merge.** (1) `programs.step` isolates each run: a run whose
  share raises anything but `Alert` (an edited definition, a damaged file) is logged (`step failed`) and alerted by run
  id after the others, and the interrupts and the syntheses still go; `send_interrupts` is guarded the same way, so a
  failure there does not skip the syntheses. (2) `_visit_blocks` pairs his blocks with the ledger's captures only when
  there are as many of each; a block with no words yet (audio waiting for its transcript, an uncaptioned photo) breaks
  the one-for-one count, and counting from either end could give a block another's time (an answer from before a
  `/back` re-read, a bare time given the wrong day). Unequal: nothing is read, and the settle asks again until the
  transcript lands. The identity route (a capture id in the block) was left out: it would change his entry's markup.
  (3) The tick sends session 10's interrupts in their own step *before* the practices (`programs.send_due_interrupts`),
  so a ritual due in the same tick as an interrupt (a 09:00 wake puts +13h/+14h in the evening window) is sent last
  and stays the newest message: his typed evening entry is still filed as its answer. `programs.step` passes over the
  interrupts again later in the tick, for the ones a settle in that step has just timed (an interrupt near the end of
  its grace window would otherwise wait a tick and be missed); the two passes share a `tried` set of prompt ids, so a
  failed send is counted once a tick, not twice. An interrupt due later than the ritual still takes the ritual out of next-message, as decided
  above. The step reads the live privacy view, so running ahead of `privacy.update` costs nothing. (4) A bare
  `abandon` refuses between an active run and a completed one with interrupts to come (above).
- **WP5 second review — seven points, each pinned by a test (`tests/test_wp5_rev2.py`).** (1) `_visit_blocks` now
  counts a block with no words yet as a block (`entries.phase_blocks(keep_empty=True)`), so a pending voice note no
  longer hides a typed confirmation from `/next`; it still reads nothing when the counts differ (the entry and the
  ledger have drifted), which replaces the earlier "any empty block hides all" rule. (2) **Rejected:** the first review
  suggested that, when the privacy pass cannot run, the interrupts follow the hook's own fallback
  (`privacy.window_open`: only a `/x` recorded within `quiet_minutes`), so a broken sessions database would not cost
  the protocol day. The cross-review showed why not: a send is a window boundary the recomputed windows honour once
  the database is readable again, and the fallback cannot see a private thread that went on past `quiet_minutes`, so
  the send would cut it. The pass stays fail closed (`_off_the_record` is unchanged: a closed pass holds the
  interrupts). What changes is that the loss is loud: an interrupt held back (by a `/x` or a closed pass) is marked
  `held_back`, and when it then goes `missed` (note `held back`) the tick raises one alert for it. An interrupt missed
  because the tick was away is still not alerted.
  (3) A situational run that expires (`_expire`, in the tick's step and in `start`) cancels its pending interrupts as
  `abandon` does (after noting the ones the ledger shows delivered, `_reconcile_sent`, which `abandon` now does too)
  and says so in the chat (the note is owed, `expiry_notice` on the run: tried again on the next ticks
  if Telegram is down, and alerted after `SEND_ATTEMPTS`). A run does not count an upcoming interrupt as activity: a situational run
  that goes quiet past `expires_hours` is over, whatever it had timed. (4) **Choice:** a confirmed day more than
  `MAX_DAYS_AHEAD` (60) days ahead is refused, like a day that is over (asked once more; `/next` goes on without), which
  also keeps a day at the end of the calendar out of the ledger; the 60 is a guess at "a protocol day is tomorrow or
  next week", easy to move. `send_interrupts` and `oneoffs_due` also survive an item already beyond the calendar
  (`missed`, note `date out of range`), so one bad item cannot stop every run's interrupts. (5) **Choice:** an interrupt
  does not supersede an open program phase (`capture.superseded` ignores prompts with `interrupt`; `match` keeps open
  program phases beneath an interrupt): the phase is open on purpose and takes every message, an interrupt takes only a
  direct reply, so a typed answer to the phase after an interrupt has gone is still the phase's. A ritual beneath an
  interrupt is unchanged (the typed message is filed under neither). Cost: a passing remark typed after an interrupt
  while a phase is open is the phase's answer, as it was before the interrupt. (6) The quote verifier's journal corpus
  leaves out the files the engine or she wrote whole (`entries.authored_by_engine`: a reflection or week review as
  `is_analysis` defines it, or an `…-insights[-n].md` with `kind: insights`, `author: engine` and a `run`; a file of
  his own with an `author`, or with one of those kinds under another name, still counts. One named exactly like the
  engine's reflection and carrying an `author` is taken for hers, as everywhere else) and the marked `## Summary`
  (`entries.without_summary`), so her synthesis and the engine's interrupt questions cannot pass as `you wrote …`.
  (7) The confirmation note and the status show the year when it is not this one, and the status shows the date for a
  day more than six days off.
- **WP5 — existing assertions changed on purpose.** `test_programs.FullRunTest` answers session 10 phase 3 with a
  confirmation (`2026-10-27 07:00`) where it answered every phase with the same filler: free text no longer advances a
  schedule phase (the spec's "nothing is scheduled from free text"). `schedule.due` also returns the one-offs due (its
  tests and the golden `schedule.due.txt` have none, so they are unchanged).
- **WP9 review fixes — the document requires the summary's mark.** *Closes the raised item "a program session's
  `## Summary` has no engine mark".* WP4 keys the summary (`## Summary` then `%% journal:summary %%`), so the
  document takes `entries.summary_text` (the marked heading only) and `serve/document.py` no longer cuts the body
  itself: `entries.words_span` already ends his words at the marked summary. A `## Summary` he typed stays in his
  block, is searchable and is never shown as the engine's summary.
- **WP9 review fixes — search and word counts read his text only.** `document.parsed` builds `search` and `words` from
  the text of his blocks (the words section and his conversation messages as the document isolates them), not from
  `entries.his_words`: block headings (`### 23:12 IST · text`), clock markers, audio embeds and the
  "not transcribed" placeholders are the engine's and neither match a query nor count as words. `first_line` and the
  flags still read `his_words`, as the today block does.
- **WP9 review fixes — /api is decided on the decoded path.** The handler's `Cache-Control: no-store` follows the same
  decoded path the router used, so `/%61pi/v1/today` is an /api response too. Insights count no record with a
  `program` as a practice prompt answered or missed (as `today._practices` does); per-program progress still waits for
  the Run routes (raised by WP4). `/events` reports a user program's directory (`practices_dir/<name>/*.md`) as
  `library-changed` with the directory's name.
- **WP4 follow-up — review points that were open after the merge.** A phase the run comes to again by moving on (after
  a `/back`, or a jump back to a left session) takes `reopened_at`, so only answers given after that count toward the
  settle (the same stamp `/back` set on its target). A session that completes (by `/next` or `/skip`) while an audio
  answer waits for its transcript sets `summary_audio_pending`; the tick's `programs` step writes `## Summary` again
  from his words once no transcript of the session is pending (the entry's section is the engine's; the Telegram
  message that was sent stays as sent). `programs.step` is one `_step_run` per run: a send that raises an alert no
  longer skips the other runs, and the alerts are raised together after the loop. A `sessions:` name in a program file
  must be a plain file name (`SESSION_FILE`), never a path, so a user program cannot read a file outside its own
  `sessions/` directory.
- **WP10 follow-up (programs wired) — a web block on a program is the open phase's answer.** `POST
  /entries/<stem>/blocks` on a session entry needs `phase` (400 without; 400 for a non-program entry given one) and
  answers `409 phase-not-open` unless that phase is the run's open phase (run `active`, `current` = this session and
  phase, the phase delivered, its ledger prompt `phase_open`), with `where` (the `S:P:V` token) in the body. The rule
  is `capture.open_phase`, the one a Telegram message follows; the web names the phase because a browser has no
  "newest prompt in the chat" and a `superseded` open phase (a ritual sent after it) still takes a block the web
  addresses to it. It does not use the 3-hour `collapse_hours` window: a phase stays answerable from the web for as
  long as it is the run's open phase. `capture.add_web_block(phase_prompt=…)` rechecks `open_phase` under the ledger
  lock (`PhaseClosed` → 409) and writes the block through `record`, so the entry gets `%% journal phase:N %%`, the
  capture is rule `web`, and the Telegram phase message folds as after a Telegram answer. The session's entry does not
  exist before its first answer, so the *run* says which stem is a session's (`programs.entry_stem`), not the file; a
  file of his at the planned name is never written to (the engine files the answer under the next free name, as for
  Telegram), and the reply's `stem` says where it went.
- **WP10 follow-up — the advance follows the program's rule, by spawn.** After a new phase block the route spawns
  `journal program settle <run>` when the prompt's `advance` is `settle` (the hook's `_settle_later`, same command),
  and nothing for `advance: next` (the person presses Next). The reply carries `advance`: `settle`, `next`, or `tick`
  when the spawn could not start (the block is saved; the tick's `programs` step settles the run a few minutes late).
  A retry with the same `client_id` is answered from the ledger (`200`, no second spawn) even after the run has moved
  on, because the dedupe is checked before the phase is. The settle process lives in the serve unit's cgroup for
  `programs.settle_minutes` plus a moment (a sleeping Python, well inside `MemoryMax`/`TasksMax`); a restart of the
  unit during that wait kills it, and the tick's step settles the run instead.
- **WP10 review fixes — a phase block takes the server's clock, not `at`.** `at` still validates (400 when malformed
  or in the future) but a block on a program's open phase is stamped `req.now`: with a backdated `at` the capture
  would predate the phase's send or the run's `reopened_at` (a `/back`), and `programs.settle`, which ignores captures
  older than `reopened_at`, would then never advance the run; a forward `at` made the spawned settle find the capture
  too new. This is the rule `capture_web` already follows for a note (it answers a prompt only if it was sent at or
  before `at`), made trivially true. A retry with the same `client_id` is answered from the ledger for a program's
  prompt without asking whether the URL's stem is an engine entry: the answer may have been filed away from a file of
  his at the planned name, and the reply (`200`) carries the `stem` it went to.
- **WP10 review fixes — a changed definition does not break the run list.** `programs.describe` says "its definition
  changed: session S, phase P is no longer there" for a run whose program was edited to fewer sessions or phases, so
  `GET /runs` (which lists ended runs for good) and the chat's `/program` status keep working for every other run.
- **WP10 cross-review — what a run reads as.** `open` in `PhaseJSON` needs `delivered` (a re-send owed after a
  `/back` or a jump leaves the old prompt in the ledger, but `phase-not-open` is the answer to a block until it is
  sent). A situational run idle past `expires_hours` reads as `expired` in `GET /runs` (and `?status=`) and `GET
  /runs/<id>` before the tick's step writes it, as `POST /runs` already treats it; the file is unchanged. Two runs
  never share a planned session name (`programs._entry_stem` skips another run's prompt names), so an abandoned run
  cannot shadow a new one's entry (pinned by `SessionNameTest`).
- **WP10 Codex review — a queued transition re-checks its precondition under the lock.** `POST /runs` spawns
  `journal program start <id> --new` and `POST /runs/<id>/resume` spawns `… resume <run> --paused`: the request checks
  the state, but two requests can both pass before the first child takes the tick's lock, and a second plain `start`
  or `resume` on a run in progress re-sends its phase (or `--session` jumps it). With the flags the child does nothing
  (`programs.start(only_new=True)`, `programs.resume(only_paused=True)`; a line in the log says so). The chat's own
  `/start` and `/resume` are unchanged (a second `/start` re-sending the phase is its documented use). Read and
  write routes agree on a run whose program file is gone or no longer parses: `GET /runs/<id>` offers only `abandon`
  and every other action is `409 wrong-state` (before: `202`, then a spawn that failed unseen, since the web passes no
  `--notify`). `programs.abandon` no longer loads the definition (`_require_run`), so such a run can be ended, from
  the chat as well.
- **WP10 review — settle processes are not coalesced.** One `journal program settle` per phase block (as the hook
  spawns one per Telegram message) costs about 30 MB while it sleeps. A marker to skip the spawn while one is pending
  would lose the later block's settle: the pending process wakes while the newest capture is still inside the window
  and finds nothing to do, so the run would wait for the tick. A burst large enough to press `MemoryHigh` (10-20
  blocks in two minutes) is not a person answering; the cgroup limits and the tick's step are the backstop.
- **WP10 follow-up — transitions are spawned after a state check.** `POST /runs {program, session?}` is `202` and
  spawns `journal program start <id> [--session N]`; `409 active-run` (with `run`) when the program has a run in
  progress (active or paused; a situational run idle past `expires_hours` does not count, `programs.is_expired`),
  `409 disabled`, `404` unknown program, `400` for a bad `session`. `POST /runs/<id>/<action>` spawns `journal program
  <action> <id>`; the state is checked first and a wrong one is `409 wrong-state` (`api.wrong_state`, the one rule
  that also decides `keyboard` in `GET /runs/<id>`): next, skip and back need an `active` run, back also a begun
  session past phase 1, pause an `active` one, resume a `paused` one, abandon an active, paused or (with interrupts
  still to come) completed one; insights any run. Optional `expect` (`S:P:V`, the `where` the run was read at) binds
  next, skip and back as `--expect` does in the chat: a run that has moved on is `409 moved-on` and nothing is spawned.
  The engine is still the authority (it re-checks under the tick's lock); the 409s only keep known no-ops out of
  `manual-trigger.log`. The check is made again after the opener is built, just before delivery (the model call can take
  minutes, and a `/x` sent meanwhile would be ended by the send). Spawned errors are not sent to the chat (`--notify` is not passed: the person is in a browser).
- **WP10 follow-up — the Run JSON (API.md).** `GET /runs` is newest first, `?status=` (`active|paused|completed|
  abandoned|expired`, else 400) and `?program=`. A `Run`: `id, program, title, emoji, status, started_at,
  completed_at, paused_since, last_activity_at, current {session, phase}, where, text` (`programs.describe`),
  `sessions [{number, title, status, entry, phases_total, started_at, completed_at}]` (`status` is `not-started|in_progress|completed|left`; `entry` is null until the session begins,
  then the planned stem, then the stem the first answer was filed under), `insights_entry, scheduled [{id, session, n, of, offset, local, at, status, text}]`. `GET
  /runs/<id>` adds `phase` (`compose.phase_json` of the definition with his earlier answers filled into its prose
  slots, plus `sent_text` (what Telegram was sent: a reflect phase's construction exists only there), `delivered`,
  `open`, `answered`, `skipped`, `phases_total`; null when the run is over or its session has not begun, and present
  with `delivered: false` while a send is owed) and `keyboard`
  (the controls that mean something now). `/runs/<id>/insights` is `{stem, body}` of the compiled file, found through
  the run, 404 until compiled. None of this opens the chat transcript or the privacy pass
  (`test_serve_programs.NoChatTest`).

- **WP6 — the program block is read when the turn starts, from a queued pointer.** The dispatch hook (typed answers
  and voice or audio replies alike) queues `{run, session, phase, prompt}` under the turn's reply note in
  `hook-state.json` (`hookstate.remember_program` / `take_program`, a new section `programs`, same 15-minute
  deadline as a pack); `turncontext.build` takes it, once, and `programview.block` reads the entry then. A block
  rendered at capture time would have missed a voice note's transcript, which `_capture_voice` writes just before
  the turn. The block replaces the pack: it is tried first, and a turn that has one never takes the today block (the
  start of the thread is spent, as for a pack). If the pointer or the run is unreadable the turn goes on without
  it, and the today block may then take the seat; the notebook is unaffected. An older hook-state file has no
  `programs` section and is read as having one empty.
- **WP6 — what is in the block, and how 3,000 characters are spent.** In order: the heading; the stance sentence
  as PRACTICES.md §4.5 words it (role and mission each cut to 400 characters, so a hand-written file cannot crowd
  out his words; defaults "a careful guide" and "help <them> see clearly", the ones the reflect prompts use); one
  background line (not instructions; the engine sends the questions; the role is a lens and is not repeated to him);
  where the run is (its current phase; when the reply belongs to an earlier phase the line says so, so a late answer never reads as his position) and how the program moves on (titles cut to 80 characters, so a long hand-written title cannot push
  his answer out of the cap; a settle program "after N minute(s) of quiet, or at once on /next", an `advance: next`
  one "when he sends /next"; "they send", "quiet from them": both pronoun forms come from the names); the phase as it went out (the ledger record's `phase_text`, so a reflect phase's
  construction is in it; at most 1,100 characters, cut on a line, and given only the room his words leave, with 300
  characters held back for it); then his words in this session, labelled by phase, verbatim. This
  turn's phase claims the room first, then earlier phases newest first; one that does not fit is cut at its end with
  ` […]` (the entry is untouched; the block is a copy) and the ones left out are counted. The engine's notes about an
  untranscribed recording are not his words and are left out, block by block (`programview._words` over
  `entries.phase_blocks`), so a note beside typed words or under a caption is cut too; the joined
  `programs.answers` would have let it through as his. The answers come from the session entry's
  `%% journal phase:N %%` blocks and nowhere else: not `## Conversation`, not the chat transcript. A message sent
  off the record was never captured, so it is not in the entry; the block has no privacy pass of its own to fail.
- **WP6 — `journal_program` is a shell in `hermes/tools.py` over `programview`.** The core `tools.py` of
  ARCHITECTURE.md is WP8's; until then the Hermes handlers live in `hermes/tools.py`, and the reads
  (`programview.status`, `propose`) are engine-side so WP8 only moves the registration. `status` returns
  `programs.status` plus its text (what `/program` shows). `propose` takes one program id or alias (a trailing word such as a
  session number or `insights` is refused: she offers the plain line, and he can add the number himself), resolves it
  with `commands.start` (so a turned-off or unknown program is refused the way `/start` refuses it) and returns the
  `/start <id or first alias>` line, whether a run is in progress (the line picks it up), and a note that nothing
  was started. With no program it lists every startable one. Neither action writes (a test compares every file under
  the state dir and the journal before and after), so neither is in `hooks.JOURNAL_WRITES` and both run in an
  off-record turn. It is registered after the three existing tools (the registration order test moved with it).
- **WP6 — the skill's Programs section.** `{{programs}}` is rendered at gateway start from the library's enabled
  programs, with the line that starts each (an alias when the file has one: `/start prep`) and how it moves on
  (from the program's `advance` and `programs.settle_minutes`, never one sentence for all), like Kinds. The rules
  it gives: the engine sends the questions as authored and she never rewrites, skips, reorders or advances them;
  the role text is a lens for the session, not a claim about who she is, and neither it nor any third-party persona
  detail is repeated to him; `journal_program` is read-only and `propose` is offered at most once and only when it
  helps. A program added after the gateway started is startable at once but joins that list at the next restart.
- **WP6 — existing assertions changed on purpose.** `test_hermes.RegisterTest` expects the fourth tool and
  `test_hookstate` the `programs` section; both are the spec's additions.
- **WP10 review fixes — what the review of the merged WP10 found, and how each was settled.**
  (1) *One id space for the library's write gate.* `library.check` (the gate of `PUT` and of `?validate=1`) refuses a
  practice whose id is any program's or situational definition's id, and a new practice whose id is one's alias;
  `PUT` answers `409 is-program` for such an id. A definition of his that does not parse still holds its id and aliases
  (read from its front matter and its folder or file name). The ids are read from the definitions themselves (`library.program_words`),
  not from `load().programs`, because a program that a same-named practice shadows drops out of that map. `DELETE`'s
  active-run guard applies to a definition that is not a practice: a practice has no runs, so a run under its id
  belongs to a program it hides, and removing that file gives the program back. Editing a user situational or
  program file stays WP12's. (2) *`collapse_hours` is at most 8760.* `library.MAX_COLLAPSE_HOURS` (a year, so a
  hand-written longer window is now a named problem, not a silent one); `capture.window` also holds whatever a prompt
  or the settings carry to that bound, so one definition can never stop capture or the fold of the other rituals.
  The settings range (0.25 to 72) is unchanged. (3) *A retry is the first result.* An upload that is gone while the
  `client_id` is already in the ledger (a capture, or `web_blocks`) is not a 404: the capture answers with the first
  result. The key of a block is computed under the ledger lock when it is written (`add_web_block(key_of=…)`) and kept
  as `block` on the capture or `web_blocks` record (a retry whose `web_blocks` record has expired is a 404 again, not a
  second block without its audio); a record from before that has none, and the newest block's key is
  the fallback. (4) *Mood and people are valid YAML.* `entries.flow_list` writes an item as a double-quoted scalar when
  YAML would not read it back as the same text (a leading `#*!@%"'`, `: `, `true`/`yes`/`null`, numbers, dates);
  other items stay as they were. `entries.parse_flow_list` reads both. (5) *`at` has a floor.* At most 31 days
  back, not before the day of the entry a block is added to (a program answer ignores `at`), 400 on a time that
  cannot be converted. (6) *A phase block needs the run's definition* (409 `phase-not-open`), as `wrong_state`
  already did for the transitions. (7) `test_the_limit_is_25_mb_not_one` sends headers only for both 413 cases.
- **WP7 — the ports as built** (`ports.py`; ARCHITECTURE.md §2 is amended to match). `Row.copy` is the id of the row it
  repeats (`int | None`), not a flag: the privacy pass gives a copy its original's answer by that id (PRIV). `Row`
  gains `stored`, the text exactly as stored (her reply verbatim, which annotation alignment returns; and for his rows
  the one place the core looks for the journal's *own* marks: the off-the-record marker and the hook's note path,
  never the platform's envelopes). Her kinds split `empty` from `frame` (the catch-up skips an empty row but took a
  typed or compaction row with text for a reply). `meta` keys are listed in `ports.py`. The `Transcript` protocol adds
  `source` (what is read, the string kept in `conversations.json` and `sweep.json` as `db`: unchanged for an existing
  install), `errors` (what a read raises when the chat cannot be read: the readers catch these and log as before, so the
  six readers no longer import `sqlite3`), `available()` (the store exists: the privacy pass computes over no rows and
  is not saved when it does not), `first_id()` (the backfill's hand-over cursor, any role, as its query had it) and
  `tail(n)` (doctor). `mirror(text, flushing=…)` returns `True` or `"queued"` and raises `ports.NotMirrored(reason)` for a
  reason worth one log line; `NullTranscript.mirror` returns `False`.
- **WP7 — `cfg.transcript()` is the Hermes adapter whenever a sessions database is configured,** not "under Hermes and
  `state_db` exists" (ARCHITECTURE.md §2 said so): a standalone install with `hermes.state_db` set, and every test
  fixture, has always been read, and a missing file has always been "sessions database unavailable" for the readers
  (logged, tried again next tick) and "not saved" for the privacy pass, which `available()` keeps. `adapter` is a new
  top-level key: `auto` (default) and `hermes` behave the same; `none` makes `state_db` None (no transcript, as
  standalone) and model steps run only through `agent.command`, else `agent.NoCompanion` raises `AgentUnavailable`
  (an outage: deferred, never an attempt spent). Any other value is a config warning and reads as `auto`.
- **WP7 — the companion.** `agent.ask(cfg, …)` keeps its signature and asks `cfg.companion()`. `CommandCompanion` is the
  runner it always was (query file, `budget + 60` s, exit status, the trailing `session_id:` line and helper notes
  dropped, Hermes' failure copy refused even with exit 0), for `agent.command` too, as before; `HermesCompanion`
  (`hermes/companion.py`) supplies only the `hermes chat --oneshot` argv, and holds Hermes' failure copy
  (`is_failure_text`). `AgentUnavailable` is `ports.CompanionUnavailable` (one class).
- **WP7 — the old entry points stay, thin.** `conversations.rows` (the tuple shape), `sweep.rows`, `sweep.read`,
  `sweep.parse`, `mirror.turn_running`, `mirror.busy`, `context.clean_user_text`, `agent.is_failure_text`,
  `agent.is_failed_turn` and `agent.FAILED_TURN_*` answer from the adapter (imported when called, never at module
  load). The unchanged suites call some of them, and `mirror._mirror_to_session` stays the test seam every suite
  replaces: the adapter writes through it, and its body asks the adapter, which alone imports `gateway.mirror`.
  WP13 can remove the ones only tests use.
- **WP7 — what the refactor changes at the edges, on purpose and only where nothing realistic moves.** (a) A row
  whose time cannot be read makes the chat unreadable: `HermesTranscript.rows` and `tail` raise `ChatUnreadable`
  (an `OSError`, so the readers' own catch logs it and tries again, as the `ValueError` did before the ports). It is
  never skipped: a skipped bare `/x` would open the privacy pass's window on the private words after it and let them,
  and her answers, into the journal. `to_row` alone still returns None for such a row.
  (b) Bounds are compared on `Row.at` (microseconds), where the queries compared stored floats: a row within a microsecond of a lookback bound can fall on the other side. (c) The verifier's corpus
  is in stored order (its query had no `ORDER BY`). (d) One of his rows with no stored text whose Telegram id the hook
  recorded off the record is now off the record (`row_is_off` checked the row's own marks only when it had text): more
  private, never less. (e) The catch-up's log line when the privacy pass cannot run names `ChatUnreadable` where it
  said `Error`. (f) Every read waits up to 5 s for a database lock (the pack's readers waited 10). (g) The catch-up, the
  pack and the verifier now read compaction copies' links too (one query for every reader), which they ignore.
- **WP7 — `test_serve_fence`'s self-check changed on purpose.** It asserted that `context.py` imports `sqlite3`, as
  "a module that does read the transcript"; after WP7 that module is `hermes/transcript.py`, and the fence also forbids
  `transcript`. (A deliberate change to an existing assertion.)
- **WP7 — two runs of the reader suites.** `tests/test_fake_transcript.py` runs `test_conversations`,
  `test_privacy_coverage`, `test_sweep` and `test_recovery` a second time, unchanged, with `cfg.transcript()` answered by
  `helpers.FakeTranscript` over the same fixture: rows normalised by the adapter's `to_row`, but the chat, the order,
  the bounds and the compaction copies worked out in Python, so a reader that leaned on the adapter's SQL would fail
  there. The turn lease and the mirror write stay the adapter's (they are not row reading). `PortOnlyTest` drives the
  writer, the pass, the sweep, the catch-up and the pack from hand-made `Row`s with `sqlite3.connect` made to fail.
- **WP7 — checked on the live transcript before merge.** A read-only probe ran main's readers and this branch's over a
  copy of a live `state.db` (the copy, the hook's records and the send times in a private temporary
  directory, removed after; only hashes and counts printed): every row's decisions and the privacy pass matched, and
  the vault checksum did not move. That copy held no `/x`, so the off-the-record paths rest on the golden and the
  suites.
- **WP7 — `doctor --deep` samples the transcript.** The newest 50 rows, counted by kind (his words or saved replies,
  mirrors, deliveries, empty or system; her replies), never words; a warning when none of his rows that could be a
  message (journal mirrors and deliveries are not counted) reads as his words (Hermes changed its storage) or the
  transcript cannot be read. Not for the web's `/doctor`.
- **WP7 — with `adapter: none` (no transcript) the edges are explicit.** `mirror.flush` records a queued mirror as not
  mirrored (`mirrored: false`, one log line) when `mirror` returns `False`, never as mirrored; the hook does not stash
  chat audio (nothing would write it), and a tick that reads no chat (no transcript, or a sessions database that
  cannot be read) still ages the audio stash out (`conversations._prune_stash`); `doctor` warns "no companion: model
  steps wait (set agent.command)" instead of reporting the agent healthy.
- **WP8 — the seam as built** (`inbound.py`, `tools.py`, `commands.py`; ARCHITECTURE.md §2.1 is amended to match).
  `Inbound` is the adapter's reading of one event: `platform`, `chat_id`, `message_id`, `text`, `at`, `reply_to`, `kind`
  (`text`, `voice`, `audio`, `document`, `photo`, `video`, `other`), `media_path`, `mime`, `file_name` (the sender's
  name for the attachment, when it has a suffix), `has_media` (any attachment: a bare `/x` with one is a message, not
  a window; the spec's `kind` alone cannot say so for a forwarded file) and `meta` (`audio.event_meta`). `Outcome`
  gains `reason` (a dropped message says why). The one thing the engine cannot do for itself, running `python -m
  journal …` detached with the adapter's environment (`hermes/commands.spawn`: the gateway's interpreter, the
  profile's settings, the bot token), is passed in as `spawn`; an adapter that passes none loses only what needs a
  process (a settle is left to the tick's `programs` step; `/next` `/skip` `/back` `/break` go on to the platform, as
  before, while `/program`, which only reads, is still answered here).
  `receive` still decides "the journal's chat is a Telegram chat" by the platform string, as `turncontext` does.
  `begin_turn(cfg, Turn)` is the other half of the old `pre_llm_call` glue (voice transcripts, the off-record turn
  mark); the hook builds the `Turn` once and hands it to `begin_turn` and to `turncontext.build`.
- **WP8 — `tools.call` is a second check, not the only one.** `tools.refusal(cfg, name, params, turn)` is the old
  `off_record_block` (the same two signals, the same text, fails closed); the Hermes `pre_tool_call` hook still turns a
  write away first with it, and `tools.call` runs it again before the handler, so a hook that failed open (its guard
  does, by design) no longer lets a write through. That is new behaviour on one path: a write in an off-record turn
  that the hook missed is refused by the handler (`{"success": false, "off_record": true, "error": …}`). Reads (the
  notebook's `list`, `journal_program`) are allowed, and `journal_set_location` was not a write of his words and was not
  refused (changed by OFFLOC below). The Hermes handler passes the `session_id` (and `turn_id`, if Hermes gives one) it receives; with
  neither, the second signal (the privacy pass over the chat) still holds, so the worst case is the hook's own.
- **WP8 — `commands.SPECS` is a list of `Spec(name, description, run(cfg, raw_args, spawn), needs_config,
  unconfigured)`.** `run` returns the text to answer with (or None); `unconfigured` is what the chat is told when the
  adapter could not load the configuration for the command (kept per command, so every message is the one that was).
  The off-the-record command's name comes from `conversations.opt_out_prefix`, so `specs(cfg)` is the list for a
  configuration and `SPECS` the default `/x`. `/start`'s routing (`routed_start`) and the program commands' (`routed_program`) are
  the engine's; `hermes/commands.py` keeps `start`, `program_action`, `program_status`, `trigger`, `off_record` and
  `PROGRAM_COMMANDS` under their old names as adapters over the specs, so every caller and test of them is unchanged.
- **WP8 — what the move changes at the edges, on purpose.** (a) Log lines from the moved code carry the loggers
  `journal.inbound`, `journal.tools` and `journal.commands` instead of `journal.hermes` (the messages are the same);
  the test helpers silence the whole `journal` tree. (b) A voice note's transcript is written with the turn's `at` (read
  once, when the hook builds the turn) rather than a second clock read a few microseconds later. (c) Five existing tests
  that named moved private helpers now name their homes: `hooks.transcript` → `inbound.transcript` (`test_engine`),
  `hooks.keep_audio` → `inbound.keep_audio` (`test_fixes`), `hooks._remember_program` → `inbound._remember_program` and
  `hooks.off_record_block` → `tools.refusal` (`test_programview`), `hooks.NOT_TRANSCRIBED` / `hooks.audio` →
  `audio.NOT_TRANSCRIBED` / `audio.TRANSCRIBING` (`test_audio`); `test_programview`'s registration check reads
  `tools.specs` instead of grepping `hermes/__init__.py` for `register_tool(`. No assertion about behaviour changed.
  (d) `hermes/hooks.py` is 146 lines (it was 447); `tests/test_purity.py` holds it under 150 and keeps engine state
  (capture, ledger, hookstate, privacy …) out of its imports.
  (e) `hooks.to_inbound` cannot fail on the attachment: reading the media or its metadata is wrapped, and a failure
  means "no attachment" (logged), so `receive`'s `/x` check always sees the message (it ran before any media read in
  the old hook, and fails closed; a translation error ahead of it would have let an `/x` message through unmarked).
- **WP8 — checked.** `tests/test_inbound.py` drives `receive` and `begin_turn` with plain dataclasses and no Hermes
  object: a reply with its pack, an unmatched message, another platform and another chat, `/j`, `/start` routing, a bug
  in capture (passes through), `/x` with text, a bare `/x` window (what follows is marked, `/j` still saved), a bare
  `/x` with an attachment, `note_off` failing (still marked, nothing captured), a voice note (kept, written at the
  turn), an audio file, audio that answers nothing, the extension rule, a voice note the state file cannot hold, a
  program phase answer (note, block queued, settle spawned), no `spawn`, an off-record answer, the program commands
  run and dropped, and `tools.call` (writes refused in an off-record turn, reads allowed, a bare-`/x` window with no turn,
  fails closed, the Hermes handler refusing on its own). The hook tests (`test_hermes`, `test_conversations`,
  `test_programs*`, `test_practices_engine`, `test_audio`) pass as they were.

- **WP12 — the app writes, and only appends.** Every write is `api.ts`'s: a JSON `POST`/`PUT`/`PATCH`/`DELETE`
  checked against the same shape parsers as the reads (unknown fields dropped; the `ApiError` carries the server's
  `problems`, `where` and `run`), plus `uploadAudio` (multipart). Nothing is retried by the client; a failed write is
  shown where it was made. There is no editor for any block of his (Decision 4): the entry's composer adds a block, the
  run's composer adds a phase answer, the "+" sheet makes a note or answers a prompt, and the only thing that rewrites an
  entry file is `PATCH …/meta` (the front matter). No model is called from the UI (Decision 6); mood and people are typed.
- **WP12 — the composer: draft, client id, upload.** `Composer.tsx` keeps what is typed in `sessionStorage` under
  `journal-draft:<key>` until it is sent (FRONTEND.md decision 3: the only thing besides the session cookie the page
  stores). A send makes one `client_id` and keeps it for as long as the words are unchanged, so Retry after a lost
  answer is the same write (the server answers the first result); editing the text or the recording makes a new id. A
  recording is uploaded first and named in the post; if the post fails the upload id is kept and reused, so Retry does
  not upload twice (uploads live an hour server-side; one older than 50 minutes, or one the server answers 404 for, is
  uploaded again from the kept recording under the same `client_id`, so Retry never fails for ever and the recording is never
  lost to the clock). A `422` (`off-the-record`, `reserved-line`) shows the server's
  line and no Retry button, because sending the same words again would be refused again; the text stays in the box.
  The client does not guess the opt-out command: the server is the only judge of `/x`.
- **WP12 — voice.** `Recorder.tsx` uses `MediaRecorder` with the first supported of `audio/webm;codecs=opus`,
  `audio/webm`, `audio/ogg;codecs=opus`, `audio/mp4` (Safari), asks for the microphone only when Voice is pressed,
  releases it the moment recording stops, and hands the blob to the composer, which shows it in an `<audio>` to hear
  before sending (the CSP's `media-src` is `'self' blob:` for this: a `blob:` URL names bytes the page holds, not a
  network origin; found by the review, which a jsdom test cannot see). Where there is no `MediaRecorder` or no `getUserMedia` (an insecure page) it says so. The server keeps
  the file with the extension its MIME type gives (`.webm`, `.m4a`) and the tick transcribes it like a Telegram file.
  **Unverified until live:** that the tick's transcriber reads `.webm` and `.m4a` recordings (it reads what the Telegram
  path keeps, usually `.ogg`); DEPLOY.md's WP12 section has the check (a short voice note from the phone, then the
  entry after the next tick), and the fallback is a "transcript pending" badge, not a lost recording.
- **WP12 — the editor.** The form (`editorModel.ts`) is the practice's `definition` JSON, the shape `GET /library/{id}`
  serves and `library.from_dict` takes; it carries over what it does not edit (`kind`, `group`, the opener's `shape`
  and `limit`). The client renders no Markdown: the Raw tab is the canonical text the server returns from
  `PUT ?validate=1`, asked a moment (400 ms) after the last edit, and nothing is written by it. The Raw tab can be
  edited as text; saving then sends `{raw}` and the form is re-read from the answer; going back to the form first asks
  before dropping unsaved text edits. A save carries the `mtime` it read (none for a new file). `409 mtime` shows
  "Changed elsewhere (Obsidian?)" with Reload and Overwrite; Overwrite reads the file's new mtime and saves over it;
  `422` puts each problem beside the field it names (`schedule N:`, `section N, question M:`), the rest above the form.
  The editor does not follow `library-changed` (a reload would drop what is being typed); drift is the `409`'s job.
  The pure moves are tested in `editor.test.tsx`; the round trip is pinned to the server by
  `tests/fixtures/api/library-validate.json` (`ValidateFixtureTest`: the gratitude definition sent as the form sends it,
  and the file the server renders for it), and `definitionFromForm(formFromDefinition(d)) == d` is a vitest.
- **WP12 — New practice is `/new-practice`, not `/library/new`.** A practice id may be `new` (`ID` allows it), so a
  literal route under `/library/` would hide such a practice's page. The file name is the title's slug (lower-case,
  hyphens, starts with a letter, 2 to 31 characters), the first free of `slug`, `slug-2`, ... against the library's ids
  (built-ins and programs included), editable under More options; the form starts with a title, a daily time (21:00)
  and one question, and "a three-field practice is due on the next tick" is the server's (`PUT` writes the file, the
  library is re-read on the next tick).
- **WP12 — enabling a built-in forks it.** A built-in cannot be saved, so "Turn off" on one is fork, then `PUT` of the
  fork with `enabled: false` against the fork's returned mtime (FRONTEND.md §1.4: "enabled: false via fork"). "Turn on"
  on a fork is a `PUT` with `enabled: true`; "Reset to built-in" is `DELETE` after one in-place confirmation (the file
  of his is gone, so it asks once). Programs have no toggle (their files are not edited here). *Superseded by
  BUILTIN-EDIT:* a built-in is saved in place, so "Turn off" is one `PUT`; the reset reads "Reset to default".
- **WP12 — program cards, interrupts and progress, from `GET /runs`.** Today shows a card per run in `active` or
  `paused` (title, `programs.describe`, a progress bar of completed sessions, Continue, Pause or Resume), the session-10
  one-offs still `pending` with today's `local` date as a quiet list ("question 2 of 8" and the time, not the text:
  the text is the question and arrives when it is due), and "No program running. Start one from the Library" when the
  read succeeded with none; when `GET /runs` fails Today falls back to the one-line `program.text` it had. The
  Library card draws the progress bar from the same list. A transition is `202`: the card says "Pausing…" and clears on
  `runs-changed`, and Send now says "On its way…" and clears on `ledger-changed`.
- **WP12 — the run screen** (`/runs/<id>`) is `GET /runs/{id}` followed by the events of runs, ledger, entries, library
  and tick (the rule of WP11 round 5). Its controls are exactly `keyboard`; Next, Skip and Back carry `expect` (the
  run's `where`), and a `409 moved-on` says the program moved and reads it again. The answer box is closed (with the
  reason) while the phase is not open, not yet delivered, or the run is on a break; an answer is
  `POST /entries/<session entry>/blocks` with `phase`, and what the server says will happen next (`advance`: settle,
  next, tick) is told in a line. The phase is shown from `compose.phase_json`'s `blocks` (which already hold the
  questions); a reflect phase shows `sent_text` when there is one, else the template with a note. Abandon asks once.
  A program session's entry page has no composer of its own: it points at the run (a block there needs the phase).
- **WP12 — settings are a form over `config.WEB_WRITABLE`**, not a free key editor: `settingsModel.FIELDS` lists
  fifteen of the seventeen keys the server allows (place, time zone, the four windows, the day and week reflection, quiet and settle
  minutes, the today block), with the server's ranges, so a value out of range is named where it is typed and Save is
  off until it is fixed (a minimum that the server holds exclusive, as 0 for the quiet, settle and cache minutes, is an `above`
  rule: "More than 0"); the server still checks. `coordinates` and `today.sources` are not offered (a pair of numbers
  and a checklist of sources: see "Raised by packages", WP12 review). Only changed fields are sent, as nested objects; an emptied box means
  "leave it" (the web app cannot unset). A flag is Default / On / Off because the settings tree holds only what is
  configured, never defaults. A key whose origin is `hermes` or `env` is locked with the line that changes it
  (`hermes config set plugins.entries.journal.settings.<key> …`); the server's `409` is the backstop. The read-only tree
  stays below, as before.
- **WP12 — the "+" sheet** (a button in the bar between Entries and Library) offers Quick note, Voice note, Answer
  today's prompt (the rows of `/today` that are `open`) and Start a program (enabled, program-backed, no run going).
  A note is `POST /entries` without `practice` (the server says `rule: "/j"`, and the sheet says "Saved as a note");
  Start spawns `journal program start` and goes to that program's Library page, where the run appears on
  `runs-changed`. Escape and the backdrop close it; focus goes into it and back.
- **WP12 — tests.** Vitest: `editor.test.tsx` (model, editor, new practice), `writes.test.tsx` (composer, voice with a
  fake `MediaRecorder`, meta sheet, Today, run screen, Library actions, settings, the sheet), `settings.test.ts`. The
  fixtures `runs.json`, `run-one.json` and `library-validate.json` come from the real server
  (`RunFixturesTest`, `ValidateFixtureTest`; the run's "open since" time is the real clock's and is normalised).
  Playwright `web/e2e/writes.spec.ts` runs once, on the phone viewport and last (it changes the throwaway journal), and
  sends nothing (no Send now, no program start, no settings: those spawn `journal` or write the config).
- **WP12 review — what was fixed, and the rules it left.** (1) *The meta sheet sends only what he changed.* The server
  replaces a key whole, so a list the sheet could not read (Obsidian's block style, `mood:` then `  - calm`) sent back as
  "none" deleted it. Both halves are fixed: `entries.front_matter_lists` reads block lists (so the sheet opens with them),
  and the sheet omits a key he did not touch (Save is off until something changed). A value the server still cannot read
  (a nested map under `mood:`) would be replaced if he edited that very key; refusing that with a 409 is not built
  (see Raised). (2) *Today lists the one-offs of every run that is not `abandoned` or `expired`* (`programs.pending_interrupts`'s
  rule): session 10's go out the day after it, when the run is `completed`. A completed run that still holds some gets a
  small card with "Stop the questions" (`abandon` cancels them; the entries stay). (3) *The raw tab never seeds text from
  the file as it was read.* It shows the file only while the dry run answers for the form as it is now, and is read-only
  (with the reason) while the form does not parse or the check is on its way. (4) *Pins:* moving a section pins both
  sections' questions, going between a flat list and sections pins them, removing a question or a section pins those
  after it, because ids are numbered by place (`PinnedIdsTest` parses the shapes back through `library`). (5) *Words he
  typed survive a phase change:* the composer keeps them aside with "Put them back in the box" / "Let them go". (6) *A
  reflect phase's `sent_text` is labelled* "Written by the companion for this phase" (the run's JSON carries no
  companion name, so the label is generic). (7) *`GET /entries/<stem>` carries `writable`*; his own page that is only
  named like an entry gets no composer and no meta sheet, and a meta `409` that is not `mtime` shows the server's line
  without the Reload offer.
- **WP12 — no API change.** The routes were all there (WP9, WP10, WP10 follow-up); API.md is unchanged. The web client
  parses fields it used to drop (`LibraryOne.definition.annotate`, `collapse_hours`, `group`, `opener.mode/shape/limit`,
  which the server already sent), because the editor needs them.

- **WP13 — the `schedule` config key is retired, not deprecated.** WP2 kept `schedule.<id>` as an override of a file's
  slots for one release. It is gone: `Config.schedule`, `DEFAULTS["schedule"]`, `library.slots`/`with_slots`/
  `override_slots`/`schedule_problems`, the doctor rows and `journal practices migrate-schedule` (and its `--dry-run`)
  are removed, and when a practice is sent is its file's `schedule.*` lines and nothing else. A `schedule` key left in
  a config layer is ignored, never an error (a stale key must not stop every send), and `from_dict` names it in
  `Config.warnings`, which doctor lists (`` `schedule` in the config is no longer read … ``). An empty value (`{}`,
  `null`) is silent; any other, an object or not, is named. Under Hermes the gateway reads only the keys of
  `TOP_LEVEL_KEYS`, so it never sees the key; the tick and the CLI do, which is where doctor runs. The window-C
  check "no deprecation rows" is that the warning is absent (a config without a `schedule` key).
- **WP13 — `journal migrate-config` is the one way a `schedule` block moves.** It reads the block from the source file
  (the predecessor's flat `journal.json`, or a file already in the new shape, which now passes through minus the key)
  and from a `--merge` overlay (the overlay wins per entry), never copies it into the new config, and turns each
  entry that still changes something into a fork of that built-in in `practices_dir`, written the way WP2's
  `migrate-schedule` did: the entry's keys on top of the file's first slot (`{"time": "07:30"}` keeps the weekly's
  Sunday), one slot as the result, `enabled: false` = a fork with no schedule lines (on demand only), the fork
  carrying `windows.collapse_hours` so it folds as the built-in did, a file of his own never rewritten (it gets the
  lines to change), an entry that says what the file says, names an unknown id, or is unusable, named and skipped.
  The forks are written only with `--to` (printing the config to stdout also prints "would fork …" and "nothing was
  forked"), the config last, so a directory that cannot be written stops the run with the config untouched and the
  forks already made listed in the error. `practices_dir` is where the new config would put it (its `practices_dir`,
  else `<state_dir>/practices` with the `--hermes-home` / `$HERMES_HOME` profile, else the standalone default);
  `--practices-dir` overrides. The note that `schedule` was not carried over is always printed.
  *Review (WP13):* the directory is resolved the way `config.load` will — the new config under the plugin settings
  of `--hermes-home` / `$HERMES_HOME` and `$JOURNAL_PRACTICES_DIR` — so the forks land where the engine reads them.
  A `--practices-dir` that differs is written into the new config (and noted); when a Hermes setting or the
  environment would override it, the run is refused before anything is written. A `schedule` under the plugin
  settings is read as well (it won per entry before WP13, so it still does) and the doctor warning for one says to
  run `migrate-config --hermes-home …` and then `hermes config unset …settings.schedule`; this command never edits
  `config.yaml`. The timezone plays no part in locating the directory (a bad one no longer stops the migration).
- **WP13 — the ritual ids are read from the packaged files.** `config.KINDS` is replaced by `library.builtin_ids()`
  (the ids of `library/practices/*.md`, in library order, read once per process): `commands.specs` registers the four
  ritual commands from it, `entries.known_ids` names them beside `j` and `note`, and `config.opt_out_problem` refuses
  them as the off-the-record prefix (looked up at call time; if the files cannot be read it falls back to the other
  reserved names, so `/x` never depends on the package data). `config.RESERVED_COMMANDS` keeps the names that are not
  practices. `config.DEFAULT_SCHEDULE` is gone too: `tests/test_golden.py` holds the files to the four times as
  literals (an unchanged expectation, moved).
- **WP13 — `questions.py` is deleted, not thinned.** Nothing in `src/` used its constants or its `bank_*` functions
  after WP2; the goldens, the opener tests and `tools/gen_builtins.py` were the callers, and they now ask the
  `Practice` (`library.builtins()[id].bank_lines()`, `.items()`, `.bank_with_ids()`, `.bank_text()`), whose bytes the
  goldens already pinned. `tools/gen_builtins.py` (still run by CI with `--check`) is now the canonical-form round trip
  of the four files, no longer the one-off generator: the constants it generated from no longer exist. The install-time
  scan's `role_hijack` caution therefore names `src/journal/library/practices/midweek.md`, as the README says.
- **WP13 — `plugin.yaml` is the configuration, and a test says so.** `config_schema` loses `schedule` and now has exactly
  the keys of `config.TOP_LEVEL_KEYS` (`tests/test_config.EndStateTest`), each with a description, and every dict
  default names only keys the engine has. The plugin version stays `2.0.0` (it is a release-numbering matter for
  the deploy, and doctor compares code, not this number).
- **WP13 — two dead thin entry points removed, the rest of WP7's left.** `mirror.busy` and `agent.is_failed_turn` had no
  caller and no test and are gone. The others WP7 listed (`conversations.rows`, `sweep.rows`/`read`/`parse`,
  `mirror.turn_running`, `context.clean_user_text`, `agent.is_failure_text`) are still called by unchanged suites that
  are the contract for the behaviour; removing them means rewriting those suites against the adapter, which is a
  refactor of tests, not a cleanup of shims, so it is not taken. `audio.py`'s import of Hermes' speech-to-text (WP7's
  and WP8's open point) stays too: it needs a place on the ports and `tests/test_purity.py` still allows it by name.
- **WP13 — the skill.** The only change is the line on changing times and questions, which now mentions the web app's
  Library beside the files. It loads at gateway start, so it rides window C.
- **PRIV2 — an automatic send never closes a `/x` window, including owed sends and sends after a model call.** A
  phase send is a prompt and ends a bare-`/x` window (`privacy.py`), so a send he did not ask for, made while he talks
  privately, files his next private message as the phase's answer. WP4 made the settle wait; a read-only review of the
  stack found two sends it missed: the tick's step delivering a phase owed a send (its `/next` send had failed) with no
  check at all, and the settle's own send, which comes after a reflect construction or bridge model call (up to about
  three minutes), during which a `/x` could arrive. Rule: `_send_phase`/`_send_current` take `auto` (default False);
  `advance` passes `auto=(reason == "settle")` and the step's owed path `auto=True`. With `auto`, the window is asked
  before the model calls (a tick inside a long window spends no model call on a phase it will not send) and again just
  before the first message goes, at the later of the transition's `now` and the clock, and held if `now` alone says
  open too (`_held_off`): a `/x` that came after `now` opens a window `now` cannot see, and a ritual sent earlier in
  the same tick has closed one that `now` still sees (the phase then goes out at the next tick, after the ritual:
  see the ritual open point above). A held send logs, returns False and leaves `send_due` set; the step
  tries again each tick and sends once the window has closed (or, with the pass closed, once it can run: fail
  closed). `/next`, `/skip`, `/back`, `/start` and the web app's button are his acts and send at once, as before.
  The interrupts already waited (WP5) and send right after their check with no model call between. Scheduled rituals
  are raised above, not changed.
- **PRIV2 — three older edges, each now fail closed.** (1) A message inside a bare-`/x` window whose
  `conversations.note_off` raises is still rewritten off the record (the error is logged); it used to fall to
  `receive`'s `except`, which looks only for a `/x <text>` prefix, and was captured. The same `except` now also marks a
  bare `/x` with a file attached (a captioned voice note or audio file), which it used to pass on: the audio was kept
  beside the entry and transcribed into it. (2) The sessions database's
  time-bounded read (`raw_rows(since=…)`) keeps rows with no timestamp (`or m.timestamp is null`), so a busy-path bare
  `/x` stored without a time reaches `_read`'s unreadable-time path and the chat is refused, instead of being dropped
  in SQL and opening no window. This is defensive, not a hole found live: Hermes declares `messages.timestamp REAL NOT
  NULL` and the live `state.db` checked had no such row, so only a NULL (an older schema, a hand edit) is newly covered
  (out-of-range and text values were already returned); if one ever appeared, every `since`-bounded view would close
  until the row is mended, since the widened read keeps no-time rows of any age. `FakeTranscript` now agrees: it refuses exactly the reads that would return such a row
  (by id range, and by `since` as SQLite compares: no time or a non-numeric time is in range), and no longer refuses
  `max_id`, `anchor`, `first_id` or `last_activity`, which the adapter never did. (3) A voice transcript is cut at the
  first off-the-record marker in the turn before the note and caption are taken out: if the platform merges a queued
  `/x` message into the voice note's turn, the marker and his private words are not written as the transcript (a
  transcript placed after them is lost; the recording is still kept). `journal_set_location` in an off-record turn is
  unchanged (WP8's open point above; the owner's decision).
- **OFFLOC — `journal_set_location` is refused in an off-the-record turn (the owner's decision, 2026-10-20).** Off the
  record means nothing in the journal changes, a move included: a place said in a `/x` turn must not move the
  location, timezone or weather coordinates, nor append to `location-history.jsonl`, and a move can be said on the
  record later. `tools.WRITES` lists it (`None`: every call writes), so the two routes that already refuse the other
  writes refuse it with no new code path: the Hermes `pre_tool_call` hook (`tools.refusal`, which also blocks it when
  the configuration will not load), the handler (`tools.call` checks again before it runs, so a hook that failed open
  lets nothing through). The check is the one the other writes use and fails closed: when it cannot tell whether the turn is off the record, the move is refused ("couldn't check"). The refusal says the
  location and timezone were not changed and suggests saying it on the record; the skill tells the companion the same.
  This reverses WP8's "unchanged" for this one tool (WP8's open point and the PRIV2 note above recorded it as left
  alone). Not changed: the web app's own Settings location change (`serve/writes.py`), which is his
  deliberate act in his own app, not a conversation turn.
- **SERVEPORT (2026-10-20) — the site can sit on a non-default HTTPS port, named by `serve.public_port`.** `journal
  serve` behind `tailscale serve` is published at `https://host.tailnet.ts.net:8790` (port 443 on the host
  belongs to another proxy). `host_ok` already takes any port, but the write `Origin` check allowed only
  `https://<serve.host>`, so every browser write was a 403, and `journal serve pair` printed a link with no port. A new
  optional setting, `serve.public_port` (1-65535; absent or 443 means no port in URLs), makes `auth.site(cfg)` return
  `https://<host>[:<port>]`, and the write `Origin` must equal that string when `serve.host` is set: no other port,
  no `http://`, no port borrowed from the request's `Host` header (the first design, dropped: the explicit setting
  gives the check one configured truth instead of a client-supplied value). An unusable value is named by doctor and
  treated as absent. With `--dev` and with no `serve.host`, nothing changes.
- **PWA (2026-10-20) — the layer WP11 removed is back, on the owner's correction** (yes to the PWA layer and a mobile
  UI; only a native app was ruled out). Row 10
  (the 2026-10-19 "web app, not a PWA") is marked superseded by row 11; FRONTEND.md §4 (offline) and §5 (mobile),
  WORK-PACKAGES §WP11/§WP12 and the docs that said "PWA" are as before WP11's scope change, plus what was built.
  Choices made on the way, for a reviewer to revisit:
  - **One allow-list, in code that runs without a browser.** `web/src/swCore.ts` takes `fetch` and `CacheStorage` as
    arguments, so the rules (what is kept, what never is) are vitest cases and the worker (`sw.ts`) only wires events.
    An unlisted `/api` route is not intercepted at all: nothing is kept by default. Kept: `today`, `entries`, `entries/<stem>`,
    `days`, `library`, `library/<id>`, `reflections` (FRONTEND.md §4 had `days*`, `library*`, `reflections*`; `insights/weeks`,
    `runs`, `settings`, `status` and `doctor` are left out on purpose: the Insights view is the one read view that does
    not work offline, and the others hold settings or server state). Network first with a 5 s limit (FRONTEND.md said
    stale-while-revalidate: a phone on a poor link should show what is true when it can, and the kept copy is said to be
    old); the kept copy also answers a 5xx (a restart behind the proxy), and a late answer is kept for next time.
    7 days and 200 entries as designed.
  - **Audio.** The brief's "never cache `/media` of audio larger than a cap": a cap of 2 MiB, only a whole `200` with a
    `Content-Length`, at most 20 files, and a `Range` request (what an audio element always sends) goes to the server
    and is never answered from a copy. In practice a long recording is never kept; this is deliberately conservative, not
    FRONTEND.md's old "cache-first, 50 files". Revisit when a recording needs to play offline.
  - **Auth.** The cookie is `HttpOnly`, so the worker cannot see a session; instead nothing it keeps outlives one: a 401 on
    a kept route, any `/logout` request (cleared before it is sent, so a failed logout still leaves nothing) and the page's
    own `setAuthLost(true)` (`auth.ts` -> `offline.clearOfflineData`, which also messages the worker) delete every cache
    named `journal-*`. A kept answer is per browser profile, as FRONTEND.md said. Not done: clearing on `journal serve token
    --rotate` (the next read that 401s does it) and a cap on what an unpaired browser could hold before its first 401.
  - **Review fixes (2026-10-20).** (1) *Rollback needs a worker that answers.* A 404 on `/sw.js` leaves an installed worker in
    place (checked in Chromium), so `deploy/killswitch-sw.js` is what a rollback to a build without a worker serves as
    `/sw.js` (DEPLOY.md); it clears all caches, unregisters itself and navigates the open pages. (2) *The cache has a
    generation.* `clearData` bumps a counter; a read in flight when it ran is not stored when it lands (also the timeout
    branch's late store and audio), and the logout clears again after its request. (3) *A late 401* (after the 5 s limit,
    when the kept copy was shown) empties the caches and the worker posts `AUTH_LOST` to the open pages, which mark the
    browser unpaired. (4) *"Update available" rides at the top on a phone* (the foot is the sticky composer's and the
    bar's) and has a Later button.
    Cross-review (Codex, on the PR): (5) a *ranged* media 401 (the audio element's own request) now clears the caches and
    notifies like any other; (6) the `AUTH_LOST` notice is awaited inside the deferred work, so the worker is not stopped
    before it is out; (7) the "offline, as of" ribbon aggregates the latest answer of each read of the view (oldest
    copy wins) instead of the last answer to arrive; (8) on a first visit the views read again through the worker once it
    takes control (`controllerchange`), so what was on screen is kept without a reload.
  - **Update flow.** `registerType: prompt`: a new `sw.js` waits, `Update available` calls `SKIP_WAITING` and reloads when the
    new worker controls the page. The page checks every 30 minutes and when it becomes visible. First install claims the
    page (`clients.claim()`) so the first visit works offline after one reload.
  - **Server.** `sw.js` and the manifest go out `Cache-Control: no-cache` like every static file (a test pins it);
    `worker-src 'self'` and `manifest-src 'self'` are in the CSP; `Service-Worker-Allowed` is not sent (the worker is at `/`,
    scope `/`, nothing wider is wanted); the manifest has `id`, `start_url` and `scope` `/` and relative icon paths, so no
    port or host is hardcoded (a test pins it), and a bare `https://host.tailnet.ts.net:8790` installs.
  - **Icons** are made from `web/public/icons/mark.svg` by `npm run icons` (`@resvg/resvg-js`, a dev dependency) and
    committed with the SVG, so a build never rasterises and CI has nothing to diff; the favicon is the same SVG (it was a
    data: URI).
  - **The phone pass is measured.** `web/e2e/mobile.spec.ts` checks, at 390 px on every route, that every control (a link inside
    a sentence excepted, WCAG 2.5.8) is at least 44 x 44 px and nothing scrolls sideways, that the composer sits above the bar,
    and that the CSS honours all four safe-area insets. The run screen is drawn from the pinned `run-one.json` fixture
    because the fixture server has no run in progress and starting one would change what the smoke tests read. Not
    measured: a real phone (iOS standalone mode, the home-screen install), which the DEPLOY section lists.
  - **Drafts stay in `sessionStorage`** (FRONTEND.md decision 3): an installed app keeps them until it is closed. A recording
    made offline stays in the page only and is lost with it; the composer says so.
  - **Not done, raised for later:** background sync of an offline write (FRONTEND.md ruled it out for v1), an IndexedDB draft
    that survives closing the app, and offline Insights.
- **MCP (2026-10-20) — `journal mcp`, a fourth face, mirrors the engine and adds no logic.** `journal/mcp/handlers.py`
  is one stdlib function per tool over what the engine and `journal serve` already do; `journal/mcp/server.py` is the
  only module that imports the SDK. The rules it follows are serve's (WP9, WP10): the import fence
  (`tests/test_mcp_fence.py` reuses `test_serve_fence.FORBIDDEN`, and also forbids `agent` and `tools`), every tool run
  with `sqlite3.connect` made to fail (`test_mcp.PrivacyTest`), his words appended only through
  `capture.capture_web` under the ledger lock with the five-second deadline (a busy lock is a refusal, nothing
  written), `/x` and the engine's marker refused on the text itself. Like the web, this face never reads the chat, so a
  bare-`/x` window open in Telegram does not hold an MCP save (WP10's rule: the command itself is what holds).
- **MCP — the SDK is `mcp` 2.x (`MCPServer`), the extra `journal[mcp]` = `mcp>=2,<3`.** 1.x's `FastMCP` is not
  supported (2.x renamed it; one major is one thing to test). CI runs `tests/test_mcp.py` and the fence a second time
  with the extra installed, so the SDK's own dispatch (`MCPServer.call_tool`, `list_tools`, `read_resource`) is
  exercised on 3.11 and 3.12; without the extra those tests skip. A refusal is raised as the SDK's `ToolError`, whose
  message the client sees; any other exception is a crash the client sees only as "Error executing tool".
- **MCP — the writes and their names.** `capture.capture_web(via=…)` (default `web`, byte-identical for the web app):
  an MCP save is `source: "mcp"`, `via: "mcp"`, rule `mcp` for an open prompt's reply (the Telegram prompt folds, as
  for the web), `/j` for a note; the entry's heading says `text`, as for every typed reply. The text is written as
  given inside; its outer whitespace (leading spaces of the first line, trailing blank lines) is trimmed, as every
  capture path trims it (`capture._web_record`'s `text.strip()`). `journal_save` without a
  `practice` is always a `/j` note: an MCP client cannot see which prompt is newest in his chat, so "the next message
  answers the visible prompt" (capture rule 2) is not guessed at. `journal_add_note` is `capture.add_companion_note`,
  the companion's own tool, with the same `date`/`kind` rules, and two refusals of this face's own: a note that starts
  with the off-the-record command (this face cannot see a chat turn's state, so the text is all it has; the server
  instructions say so too), and a note whose target is a page of his own that only looks like an entry (a
  hand-written `2026-10-13-evening.md`): the web app answers 409 `not-engine-entry` to a write there, and so does
  this face (`add_companion_note(check=…)`, run under the ledger lock). A day with no entry at all still gets a
  companion-started note entry. The plugin's `journal_add_note` keeps the older "or day" fallback (the WP2 open
  point stands); closing it in `capture.add_companion_note` is a plugin change, not made here.
- **MCP — `journal_start` sends practices only.** It resolves the word as `/start` does (`commands.start`: ids, the
  legacy aliases, `enabled`), then spawns `journal send <id>` (`serve.writes.spawn_journal`: detached, output to
  `manual-trigger.log`, never to the protocol's stdout). A program or situational id is refused with the `/start`
  line to send: a run moves on his own words from the chat or the web app (PRACTICES.md decision 9), and an MCP
  client is a model acting for him.
- **MCP — what the reads return.** `journal_today` is `today.render_data(today.collect(…))`, answered even when
  `today.enabled` is off and not cut to `today.max_chars` (that switch and budget are the chat's injection; a block cut
  to nothing must not read as an empty day); only a day with no line says "nothing recorded yet today". `journal_entries` is `/entries` (EntrySummary; `serve.api.filter_entries`, factored out of the
  route, so `q` is his words only). `journal_entry` renders `serve.document.document` as text: a label line per block
  (`**<his name> (his words)**` / `**<her name> (companion, not his words)**`, with time, source and phase), every line
  of the block's text behind `> ` so nothing inside a block (her reply included) can pass for a label; the prompt (its opener, attributed to
  her when she wrote it, and the questions the ledger says were `asked`; the practice's current bank only when nothing
  is recorded as asked, under a heading that says it is not necessarily what was sent) and the summary are labelled as
  the journal's, annotations and notes as hers; the line of hers a message of his answered (`reply_to`) is quoted and
  led by "(replying to <her name>'s message:)" above his label, never under it. `as_json` returns the document itself.
- **MCP — configuration per call.** `journal mcp` loads the configuration at start (a broken one exits 2, as every
  command) and the tools call the loader again on every call, so a timezone move or a new practice is seen without
  restarting the client. Only stdio is served; streamable HTTP would need serve's auth story and is not built.
- **SETTINGS (2026-10-20) — one settings function for every face; the serve unit can write the config file's
  directory.** The owner asked that settings be changeable from every face. `settings.apply` is the one function: the
  allow-list (`config.WEB_WRITABLE`), the ranges (`config.web_patch`), which layer owns a key
  (`config.check_writable`), the place lookup, and the atomic write (`config.patch_values`), refusing with a
  `SettingsError` whose `code` is the API's error code. The web app's `PATCH /settings` maps the codes to statuses
  (400 / 422 / 409 / 503, unchanged); `journal config set` and `hermes journal config set` map the same codes to exit
  codes (2 for a key or value not allowed, 1 for a change that cannot be made here). A table in
  `tests/test_serve_writes.py` runs the same changes through both and asserts they agree. `journal config list|get|set`
  (also under `hermes journal config`) are these: `list [--json]` gives every allow-listed key with its value in force,
  the layer that owns it (`file`, `hermes`, `env`, `default`) and whether it can be changed; `get` reads only
  allow-listed keys or groups (so no token, path or command is readable this way); `set KEY VALUE` takes JSON or, when
  it is not JSON, plain text (`Europe/London`; `'"5"'` is the string 5). The layer is the top-level key's, which is
  what a write replaces (`windows.collapse_hours` shows `file` when the file has any `windows` block), and `default`
  means a save writes the key into the config file.
  *Hermes-owned keys are never written by any face.* The command line prints the line to run, with the value:
  `hermes config set plugins.entries.journal.settings.windows.collapse_hours 5` (shell-quoted; `--json` carries it as
  `command`), exit 1. This is the web app's 409 and keeps "the companion never edits Hermes settings" true of the
  `hermes journal` face as well (it passes no writer). Under Hermes with no config file in use every key is
  Hermes-owned in this sense (a file made at the standalone path would be one nothing reads), so the command is the way.
  *Superseded 2026-10-26 by SERVE-UNSANDBOXED: the unit has no sandbox and no `ReadWritePaths`, so the widening,
  "which directory is added" and the `--print-unit` fix in the `503` below are gone; a save needs the directory
  writable by the service user.* *The serve unit now lists the config file's directory in `ReadWritePaths`* (when a config file is in use). WP10 left
  the unit alone and answered `503` for a save, and on the deploy host that meant the Settings page could not save: the
  sandbox (`ProtectHome=read-only`) refuses the temporary file `write_json_file` makes beside the config file before
  renaming it over (it is the directory that must be writable, not only the file). Reasoning for widening it: the only
  code in this repository that writes there is `settings.apply`, which accepts the keys on the allow-list and nothing
  else (not a token, a path, `serve.*`, `telegram.*`, `guard.*`, `hermes.*` or `agent.*`); it is reached only with the
  serve token and `serve.allow_write`; the file is replaced whole and atomically; and the unit's other limits stay.
  *What the widening costs (the owner's call; found by review, not by the first design).* The unit sandbox is inherited
  by everything it starts. "Send now" (`POST /library/<id>/send`) runs `journal send` inside the unit
  (`writes.spawn_journal`), and that runs the opener through `agent.ask` with the companion's full toolset
  (`tick.py`). So a model run for an opener now executes inside a sandbox that can write the config directory, and the
  config file holds keys that are commands: `telegram.token_command`, `serve.token_command`, `sources.*.command`,
  `hermes.command`, `agent.command`, `audio.command`. The cron tick and the gateway run those outside any sandbox.
  Before this change `ProtectHome=read-only` stopped such a write whatever the model did; now the only thing in the
  way is the guard plugin (`guard.py`), which says of itself that it is a guardrail against a "helpful" model and not
  a security boundary. No agent was run to watch it write; this is the reading of the code. The guard now also refuses
  `journal config set` from the companion's terminal (the new CLI is a write path the path check cannot see: no path,
  no write token in the command), and `write_file`/`patch` on the config file were already refused. The alternative
  that keeps the unit narrow is not taken here: store the web-writable settings as an overlay file in `state_dir`
  (already writable) and have `load()` merge only the `WEB_WRITABLE` keys from it, so the overlay can never carry a
  command and `ReadWritePaths` stays as it was; it costs a fourth settings layer (and a place in `origins` and
  `hermes journal config`) and moves where `journal config set` writes. Until the owner chooses, the widening is only
  in effect where the unit is re-rendered and installed by hand (DEPLOY.md, SETTINGS), and declining to re-render
  is the way to keep the old, narrower sandbox (saves then answer `503`).
  *Which directory is added.* Only one that is the config file's own: it is `.config/journal` (the
  XDG convention; a directory merely called `journal` is not enough, a project's holds its source), or it exists and holds nothing but the config file and a save's temporary files
  (`.<name>.XXXX`). Never the home directory or above it, `~/.config`, `~/.local`, `~/.cache` (`~/.config/systemd/user`
  is where a written unit would run outside the sandbox), anything under `~/.config/systemd` or the Hermes data root
  (profile `config.yaml`, `.env`, `state.db`), nor a directory with other files in it; the path is normalised first (a
  `..` in it made systemd drop the entry). Then the unit carries a comment saying so and the page reports the save as
  refused with the `ReadWritePaths` fix. A config file inside a directory the unit can already write adds
  nothing. A save is checked before anything is written or looked up: if the config file's directory is not writable
  the answer is `503` naming the directory and the fix (`journal serve --print-unit`), and a place is not geocoded for
  nothing; `config list` marks the file-layer keys not writable in that case too. When Hermes owns a key the printed advice is
  complete: one `hermes config set` line per key of a group (`windows` with two values is two lines; `commands` in the
  `--json` output and in the 409 body, `command` the same lines as one text), and for a place all three of
  `location`, `timezone` and `coordinates` (the lookup sets them together; the label alone would leave the schedule
  where it was). Under a named profile the lines say `hermes -p <profile> config set ...` (pasted without `-p` they
  would change the shell's default profile; `GET /settings` carries `profile` for the page's own line). `config get` of a group
  is cut to its allow-listed keys. Under Hermes with no config file the `layer` of an unset key is `hermes` (and the web app's `origins`
  say so, which locks the Settings field), not `default`. `config get today.enabled` reads the effective `today`
  (`today: false` in a file means off, the rest at its defaults), as the web's `GET /settings` now does. The web
  Settings page shows, under each field, the layer it is in (the config file, or the default that a save writes into
  the config file) and, for a key Hermes or the environment owns, the line that changes it; its "Saved" line names the
  layer written. This supersedes WP10's "The unit is not widened for the config file".

- **TSAUTH (2026-10-20) — on the tailnet, signed in by Tailscale identity; no pairing (the owner's decision).** Opening
  the URL on any of his devices should just work. Choices:
  - **Both listeners, always.** `serve.socket` (an absolute path, at most 107 bytes, the `AF_UNIX` limit) is served
    *in addition to* TCP, never instead: TCP keeps the token, cookie and pairing for anything that is not `tailscale
    serve` (curl, a second proxy, the doctor's `/healthz`), and making TCP optional would be a second change to the
    listener with no use yet. The socket is made 0600 (umask narrowed around `bind`, then `chmod`), its missing
    parent 0700; a stale socket (nobody answers) is replaced, a live one is retried like a busy port, anything else
    at the path is never removed and stops the start; removed at stop (with a socket, SIGTERM stops the server as
    Ctrl-C does so the `finally` runs). Set but unusable: `journal serve` refuses to start (exit 2) rather than
    run TCP-only and leave `tailscale serve` with a 502 nobody explains.
  - **The header counts only on the socket, and only from tailscaled.** `serve.tailscale_users` is a list of logins
    compared exactly (trimmed of optional whitespace). A request on the socket with exactly one
    `Tailscale-User-Login` that is listed is signed in; two copies, a Funnel request (`Tailscale-Funnel-Request`),
    an unlisted or RFC 2047-encoded login, or a value that is not a list sign no one in. Over TCP the header is never
    read, not even from `serve.trusted_proxies`. **Beyond the brief:** the socket being 0600 does not mean "nothing
    else can reach it": on the deploy host Hermes (the companion's agent, with tools) and other agents run as the
    same user as the service. So the header also requires the connecting process's uid, from the kernel
    (`SO_PEERCRED`), to be in `auth.TAILSCALED_UIDS` = `(0,)`: tailscaled runs as root (on the deploy host: `ps` shows
    `root /usr/sbin/tailscaled …`). Cost: a tailscaled run unprivileged (userspace networking as a user) cannot sign
    anyone in; a setting can be added if that is ever wanted. A non-root peer can still use the token or a cookie on
    the socket.
  - **The host itself is not him (found in review).** tailscaled also answers connections from the machine it
    runs on, on its own tailnet address (`ipn/ipnlocal/serve.go`: that listener "exists purely for connections from
    the machine itself"), and `addTailscaleIdentityHeaders` signs them in as the node's owner (`WhoIs` of the
    node's own address is the owner; observed on the deploy host with a one-shot header echo behind an existing
    route). The root-peer check cannot tell: the peer is tailscaled either way. So any process on the host (Hermes,
    other agents, containers, `nobody`) could have been signed in as him with no token. `auth.remote_client`:
    `X-Forwarded-For` (which tailscaled `Set`s from the connection's source) must be exactly one parsable address
    that is not loopback, not unspecified, and not one this host can bind; anything else is no one (fail closed:
    a host with `ip_nonlocal_bind` signs no one in). Processes on the host use the token. Alternative not taken,
    the owner's call: tag the host's node (tagged sources get no identity headers), which changes ownership and ACLs.
  - **Identity is ambient, so it keeps SameSite=Lax's protection (found in review).** A cookie is not sent on a
    cross-site subresource request; an identity sign-in would be, letting any site he visits embed his voice notes
    or time searches over his words. A request with `Sec-Fetch-Site: cross-site` or `same-site` (another port of
    the same host is same-site) is not signed in by identity; the token and cookie decide it (so: 401, not 403).
    Absent header (curl, old browsers) and `same-origin`/`none` are unaffected.
  - **On the socket, `X-Forwarded-*` is believed and the Host check reads `X-Forwarded-Host`**, because tailscaled
    proxies to a Unix socket with `Host: localhost` (`r.Out.Host = rp.url.Host` for socket backends) and sets
    `X-Forwarded-Host` to the browser's Host, `X-Forwarded-Proto: https` and `X-Forwarded-For` with `Set`, replacing a
    client's. A request with no `X-Forwarded-Host` falls back to `Host` and fails a configured `serve.host`.
  - **Writes keep the `Origin` check** (`site(cfg)`, with `serve.public_port`) on both listeners, however the request
    is signed in: identity says who, `Origin` says the page is the journal's own.
  - **`GET /api/v1/session`** (`{"via": "tailscale"|"cookie"|"token", "login"}`) tells the web app how it is
    signed in; Settings shows "Signed in via Tailscale as <login>" without Unpair, and `/pair` goes to Today
    without spending its code. A 401 or 404 there (an older server) leaves the app as it was.
  - **`--print-unit`:** a socket anywhere below `<runtime dir>` adds `RuntimeDirectory=<its directory, relative>`
    (`journal-serve`, or nested `journal/serve`), `RuntimeDirectoryMode=0700` (systemd makes it writable under
    `ProtectSystem=strict` and removes it at stop); a socket under `/tmp` or `/var/tmp` is refused with exit 2
    (`PrivateTmp=yes` gives the service an empty /tmp, so the `ReadWritePaths` entry does not exist and tailscaled
    cannot see the socket; doctor cannot tell whether the server runs under the unit, so only `--print-unit` says
    so); a
    socket under a path already in `ReadWritePaths` needs nothing; elsewhere its directory joins `ReadWritePaths`.
    Without a socket the unit is byte-identical (the example's golden test is unchanged). *Superseded 2026-10-26
    (SERVE-UNSANDBOXED): with no private /tmp and no `ReadWritePaths`, only the `RuntimeDirectory=` rule stays; a
    socket anywhere else only has its mount gated. The server, not the unit, now refuses a socket directory that is
    not the service user's own or that others can write.*
  - **Doctor and `serve check`:** `serve socket` (fail when a non-socket file is in the way, warn on a wrong mode or
    owner) and `serve identity` (warn when users are listed but there is no socket), shown only when either setting
    is set, so existing installs' doctor output does not change.

  *Evidence (2026-10-20, the deploy host, read-only; Tailscale config not changed):* `tailscale version` 1.98.10 (commit
  `0ee734d3089846b27bc6ebcddd3d6ee5ec13e04d`). `tailscale serve --help`: "On Unix-like systems, you can also specify a
  Unix domain socket (e.g., unix:/tmp/myservice.sock)", example `tailscale serve unix:/var/run/myservice.sock`, and
  `--https value  Expose an HTTPS server at the specified port (default mode)`; so `tailscale serve --bg
  --https=8790 unix:<path>`. The help does not name the identity headers; the installed `/usr/sbin/tailscaled`
  contains the strings `Tailscale-User-Login`, `Tailscale-User-Name`, `Tailscale-User-Profile-Pic`,
  `Tailscale-Funnel-Request`, `Tailscale-Headers-Info`, `Tailscale-App-Capabilities`. The source at that commit
  (`ipn/ipnlocal/serve.go`, fetched with `gh api`) shows `addTailscaleIdentityHeaders` first deleting
  `Tailscale-User-Login`, `-User-Name`, `-User-Profile-Pic`, `-Funnel-Request` and `-Headers-Info` ("Clear any
  incoming values squatting in the headers"), then setting `Tailscale-Funnel-Request: ?1` and nothing else for a
  Funnel request, nothing for a tagged node or a source that is not a tailnet peer, else the login (`LoginName`,
  RFC 2047 Q-encoded when not ASCII), display name, profile picture URL and the info link; `proxyHandlerForBackend`
  handles `unix:` targets, refuses tailscaled's own socket, and its `Rewrite` sets `Host` to `localhost` for a
  socket backend and `X-Forwarded-Host`/`-Proto`/`-For` with `Set`. tailscaled runs as root
  (`systemctl cat tailscaled`: no `User=`, no sandboxing), so it can open a 0600 socket in `/run/user/<uid>/`.
- **IMAGES (2026-10-20) — pictures are kept like audio: flat, named after the entry, embedded in his block.** The
  owner's spec: pictures are kept like audio, named after the day in the same flat structure, and a picture sent in
  answer to a journal prompt is linked in that entry's file. A photo, or a document that is a jpg/jpeg/png/webp/
  heic/gif (`images.IMAGE_TYPES`; never svg), is copied into the journal root by `images.keep`, which is `audio.keep`
  with a size check: **the name is the one audio uses**, `<entry-stem>.<ext>` then `-2`, `-3` on collision (claimed
  with `O_EXCL`), not the `<stem>-HHMM` the task text offered as an example; the same stem and a counter keeps
  `web/media` confinement (`references()` reads only that day's entries) and the Obsidian look of audio, and the day
  is already in the name. A picture and a recording of one entry never collide (different suffix). The kept name is
  embedded as `![[name]]` between the block heading and his caption; several pictures of one message (an album) are
  several embeds. **The heading says `photo`** (`### 14:02 IST · photo`, `**14:02** · photo` in the conversation) so
  the file reads as it is and `serve/document.py` can tell it; a picture that could not be kept leaves an ordinary
  `· text` block with the caption. His caption is passed to the entry exactly as audio's caption is: verbatim, and the
  embed is the engine's line (`entries._answer_blocks` and `conversations` already leave `![[…]]` lines out of his
  words). A captionless photo to a prompt is an answer: a block with the embed and no words (program phases already
  counted such blocks, `programs._visit_blocks`).
  *Where it lands.* A photo that answers a prompt, a `/j` caption or a program phase is kept and written at arrival
  (`inbound._image`, before the companion sees it; a program phase also spawns the settle). A photo in ordinary chat
  is stashed by the hook (`conversations.stash_images`, in the same `audio-stash/`, kept 3 days) and the conversation
  writer keeps it beside the entry the thread lands in or starts, keyed by message id so a replay keeps it once;
  its row is Hermes' image placeholder plus caption (text mode), the caption alone (native mode: no placeholder is
  added) or empty (native, no caption), which `classify` takes as his message when the hook stashed a picture for it
  (a captionless photo with no stash is still nothing). *Off the record* is decided first in
  `receive`, as for audio: a `/x` photo, a photo in a bare-`/x` window and a bare `/x` with a file attached are never
  copied, stashed or embedded; the failure path of that check stays closed (PRIV2). A `/j` photo inside a window
  is kept like any `/j`.
  *Size and failures.* `images.max_mb` (default 20, a bad value means 20 and doctor says so): a larger picture, or one
  that cannot be copied, is logged and left out; the caption is saved. The hook fails open for capture as everywhere.
  *Not done, said plainly.* (1) The busy-path sweep does not keep pictures: a photo that reached Hermes while the
  companion was mid-turn skips `pre_gateway_dispatch`, so its caption is captured as before and the picture is not
  (as a swept voice note keeps no recording; README "Known limits"). (2) The web app's composer sends no pictures
  (uploads stay audio-only, `serve/uploads.py`): this package is the Telegram path plus showing them. (3) A document
  that is not one of the kept kinds (a `.dng`, a PDF) is handled as the text it was.
  *Describing (`images.describe`, off).* With it on, the capture is marked `describe: "pending"` and the tick's
  `images` step (after `audio`) asks the companion with `toolsets="none"` and the picture attached for one line.
  `Companion.ask` takes an optional `image` (`hermes chat --image`; an `agent.command` takes `{image}`); a companion
  that cannot take one answers None rather than a description of something unseen. The answer must be one line under
  200 characters with no quotation marks, headings, embeds or Hermes failure copy (`images.valid_description`);
  it is added with `entries.add_companion_note` as `_Photo <name>:_ <line>`, under her notes, never in his block, and
  is outside `entries.his_words` (so it is not his, not searched, not counted). Two bad answers end it
  (`describe: "none"`); an unreachable model defers it (30 minutes, 7 days, no attempt used) with no alert, since it
  is a nicety. The picture goes to the companion's model only when he turned the setting on.
  *Web.* `/media` serves the names `audio.media_type` or `images.media_type` accepts, still only when an engine entry
  embeds them (ranges only for audio); the document's block gets `images: [names]` (absent when none; read only from
  the embeds a block opens with, so a picture further down in his own text stays his text) and the web app shows them
  above his words, each opening full size. The change touches `web/`, so the committed build is the CI artefact of
  this branch.
- **IMAGES review (2026-10-20) — what the independent review changed.** (1) *Native image input* (`decide_image_input_mode`
  gives it for a vision-capable main model) stores no placeholder, so a photo with no caption is an empty row:
  `classify` checks the stash before dropping an empty row. (2) *Hermes' picture notes are read by shape.*
  `transcript.caption` skips each `[The user sent an image~ … ~]` / `[The user sent an image but … ]` note up to its
  own fixed trailer (the vision description may hold `]` and blank lines, which the first-blank-line rule took for
  the end), so an album keeps his caption and no description is written as his words; other placeholders (documents,
  video) still end at the first `]` + blank line. (3) *A redelivered `/j` photo* returns the existing note's rewrite
  (`inbound._image`), as a redelivered text `/j` does, instead of reserving an empty note and passing. The audio `/j`
  path keeps its pattern. (4) ***/x on a later line of an event*: raised and taken.** Hermes joins an album's captions
  and messages sent within a moment into one event, so `/x` on item two sat mid-text, where the command is never read.
  `capture.opt_out_inside` takes any later line starting with the opt-out command as off the record for the whole
  event (the inbound hook, the privacy pass's `row_marked` and `classify` agree); nothing is kept or written. The
  cost, named: a long message of his with a line that starts with `/x` is not saved at all, not even its other lines.
  Text-only messages are covered too, since the weakness was the same. (5) *HEIC* is kept and embedded, but Hermes'
  `--image` takes no `.heic` (`images.DESCRIBABLE`): the tick skips describing it (an unreachable-model deferral would
  have stalled the other pictures for 7 days), and an entry with nothing describable settles as `describe: "none"`.
  Most browsers cannot display HEIC in `<img>` (Safari can); the file is kept and served, and a viewer or download
  link for it is not built here. (6) The document lifts leading image embeds into `images` only for `· photo` blocks;
  a text block that opens with an embed he or Obsidian wrote reads as written.
  *Cross-review (a second model, 2026-10-20).* Three more changes, all small: the conversation writer finds a
  message's kept picture names before looking at the stash (a commit drops the stash, as it does for audio, and the
  record stays); a bare `/j` photo that cannot be kept (over `images.max_mb`) takes its reserved note back instead of
  leaving an empty one in the ledger (`capture.release_note`); and an outage midway through an album saves which
  pictures were already described, so a retry asks only for the rest.
  *Cross-review by Codex, then (same day).* The privacy pass read `/x` only in `his` rows, but Hermes stores an image or
  document with a caption as a `system` row (the placeholder is the row; the caption is his typed text,
  `meta["caption"]`), and the pass skipped such rows: sent on the busy path, where the hook never sees it, a
  `/x` caption (or a `/x` on a later line of a merged album) left the row public and her reply with it, and the
  readers of `meta["loose"]` could take it into a later prompt. The pass now reads the caption of such a row as his
  words (`privacy._said`), for the marks and for the window; a bare `/x` caption is one message, not a window, as at
  the hook. **Raised against the golden corpus:** `tests/golden/hermes_rows.json` pinned the old behaviour for the
  `[The user sent a document: 'a.txt']\n\n/x …` row (`marked: false`); only that row and its `private` entry
  changed (`marked`, `marked_by_id`, `compute.private` + 38), since the pinned behaviour was the hole. Also: a
  caption of his that opens with an embed of another file stays his caption (`serve/document._pictures` lifts only
  the names the entry gives its pictures, `<stem>.ext`, `<stem>-N.ext`); and `agent.ask` with a picture on a
  companion that cannot take one returns None without marking the model as having answered (it ran nothing, so
  it is no sign an outage is over for `recovery`).

- **WEBEDIT (2026-10-26) — the sacred-ground line in `AGENTS.md` (and `CLAUDE.md`, its symlink) amended.** The owner's
  reason: AGENTS.md speaks to the agents building the engine, so it states the engine's rule: "His words are append-only
  for the engine. No code path, model or program rewrites a block he wrote; only he changes his own blocks." The old
  "no … form rewrites" read as forbidding the web edit of Decision 4.
- **WEBEDIT (2026-10-20) — editing and deleting his own blocks from the web app (Decision 4, amended).** `PATCH
  /entries/<stem>/blocks/<key>` replaces the words of one block of his; `DELETE` removes it (its hidden key line,
  heading and body). `<key>` is the document's own block key (`words:N`, `his:<id>`, `conv:N`; `serve/document.py`),
  found by the same parser the document uses (`document.block_parts` gives each block's spans), so the block he edits
  is the block he was shown. What the rest of the file keeps is byte for byte: the other blocks, the engine's hidden
  key lines, the heading and time of the edited block, its audio embed, a `↩ replying to` callout, her callouts,
  the annotations, notes, summary and front matter. `serve/blocks.py` does the splice and then checks itself: the new
  text is parsed again and must show exactly the blocks the old one did (the edited one with the new words; a delete,
  the others), the same annotations, notes, summary and front matter; otherwise `422 ambiguous-text` and nothing is
  written (words shaped like a block heading, or an audio embed in a block that has none, would be read as something
  else).
  - *Locking and drift.* The write runs under the ledger lock, like capture, the conversation writer and the tick
    (423 after 5 s), and is atomic (`entries.write_file`). The request must say what he was looking at: `was` (the
    block's words as read; `at` its time) and/or `mtime` (the entry's). A block that reads differently now, or an entry
    whose mtime moved, is `409 changed` ("reload") and nothing is written. The web app sends `was`/`at`, not `mtime`:
    the tick writes annotations into the same file a few minutes after he writes, and a whole-file `mtime` would have
    refused the first edit of most entries. The cost: two blocks with the same words and time are not told apart if
    his keys shifted under him (another tab removed a block before them); `mtime` alone, or both, closes it.
  - *What is refused.* Her blocks (`409 not-his`); a block whose recording is still being transcribed (`409
    transcribing`: the tick fills it in); a block with one of the engine's marker lines inside it, or words above its
    recording (`409 not-editable`: the document shows both as one text and an in-place splice cannot tell); an empty
    edit (`400`: delete the block instead); a `%% journal … %%` line in the new words (`422 reserved-line`, as for a new
    block). `/x` holds here too (review finding, 2026-10-20): words that begin with the opt-out command are `422
    off-the-record` and nothing is written, as for a new block. The first design let it through ("words already
    saved"), but a stored block that begins with `/x` is read as off the record and still reaches `his_words()`, the
    annotation input and search. No stored block can begin with `/x` (capture refuses or strips it), so this never
    blocks re-saving a real one; a block he wrote by hand in his notes app that does begin with it can be deleted but
    not saved as is.
  - *Delete.* A block of his that answers a program's phase or interrupt can be edited but **not** deleted (`409
    program-answer`): the program pairs each phase's blocks one for one with the captures that made them
    (`programs._visit_blocks`), and a missing block would make it read nothing for that visit. Any other block can go,
    including the only one (the section is left empty and still takes a new block). Deleting a block does not delete
    the recording it points at (it stays on disk, unreferenced), does not remove her reply to a message of his, and
    does not touch the ledger (the capture record stays; the annotation the companion already wrote stays and may
    quote what is gone).
  - *Photo blocks (after the images package).* The block is the pictures the engine put first and his caption after
    them. An edit changes the caption only: the picture lines are never in the span that is replaced
    (`document._pictures_end` is the same walk as `_pictures`), and the re-parse check would refuse (`422
    ambiguous-text`) a caption that opens with an embed of the entry's own picture names. A photo with no caption can
    be given one. Delete removes the heading, the picture lines and the caption; the image files stay on disk, like a
    recording.
  - *Program session entries.* Editing a phase answer is allowed. The `## Summary` of the session is code's: it is
    filled from his words by `programs._write_summary` when a session completes (and again if an audio answer was
    still being transcribed). *Decided 2026-10-26 (SUMMARY-REFRESH, below): an edit of a phase answer after the
    session completed has the summary written again from the edited words.*
  - *History.* Plain edit; the old words are not kept. History can be added later (a `<stem>.history/` sidecar, or the
    previous text in the response for an undo) without changing these routes; Obsidian's own file history, or whatever
    backs up the journal folder, is what covers it today.
  - *Web.* The Entry view shows **Edit** and **Delete** under each block of his on a page the web app may write to
    (`writable`); Delete asks once, in place, and is not offered on a program answer. The editor stands in the place
    of the words; his unsaved edit is kept in `sessionStorage` (as a composer's draft is) until he saves or cancels.
    The draft is kept with what it was an edit *of* (the block's words and time): it comes back into the box only
    while the block still reads exactly so (a 409 and a reload of an unchanged block, a closed tab). When the block
    has changed since, or another block now stands at that position (one above it was deleted), the old words are
    never put into the editor: they are shown apart as text to copy or let go. Save always sends the words and time
    the editor was opened on, and each block is keyed by key, time and a fingerprint of its words, so an open editor
    closes when the block under it changes instead of moving to another block. On a document read from the offline
    copy no Edit or Delete is offered; offline, Delete is withheld and the editor keeps the box, says "You're
    offline; this will not be saved until you're back" and does not send. A recording still being transcribed has
    neither action.
- **SUMMARY-REFRESH (the owner, 2026-10-26) — an edit of a phase answer in a completed session rewrites that session's
  `## Summary` from the edited words.** Closes the open point "WEBEDIT — an edit does not refresh a completed session's
  `## Summary`" (it was between leaving the old words and calling `_write_summary` after the edit; he chose to refresh).
  Choices made:
  (1) **Spawned, not run in the request.** `PATCH …/blocks/<key>` spawns `journal program refresh-summary <run>
  --session N` after a successful edit, like every other program step. The command takes the tick's lock
  (`programs.locked`), reads the run again, and calls `programs._write_summary` (`programs.refresh_summary`), which
  takes the ledger lock for the write, in the engine's order: tick lock, then ledger lock. The web request never takes
  `tick.lock` (a documented property of `serve`, and the edit already releases the ledger lock before the spawn, so
  there is no second lock to take out of order), and it still answers at once. Running it in the request would have
  had to either take `tick.lock` (the tick can hold it for minutes) or run unlocked against `complete_session` (an edit
  landing between its read of the answers and its mark of the session as completed would leave the old words).
  Under the tick's lock the command is serialised with `complete_session` and `_refill_summary`: it sees the session
  completed with the words as they stand, or not completed, when completion will read the edited file.
  (2) **What triggers it:** a block that carries a `phase` (an answer to a phase of the program), in an entry whose
  front matter names a run, in a session of that run with status `completed`. The API reply then has `"summary":
  "refreshing"`; `"not-started"` if the spawn failed (the edit is saved; the summary keeps the old words until the
  next `write_summary`); no `summary` key otherwise. The command decides again under the lock, so a session reopened
  by `/back` or a re-run meanwhile is left alone.
  (3) **What does not get a refresh, and the command that is sent anyway.** A block that is not a phase answer (a
  conversation message, a note: the summary is built from phase answers only) sends nothing. A session still open
  (its summary is written when it completes, from the words as they are then) and a completed session whose
  `summary_audio_pending` is set (`_refill_summary` writes it when the transcript is in, from the words as they are
  then) get no promise in the reply, but the command is spawned for them all the same and does nothing unless the
  session is due once it holds the tick's lock. Both gaps are real: `complete_session` reads the answers and only
  then marks the session completed, and `_refill_summary` renders from the answers and only then clears its flag, so
  an edit saved in between is seen by the request as an open or a waiting session while the summary written a moment
  earlier lacks it (CodeRabbit and the independent review of SUMMARY-REFRESH; tested by injecting the edit inside
  `complete_session` and inside `_refill_summary`). Deleting an answer stays `409 program-answer`, as before.
  (4) **What it touches, and when it refuses (fail closed).** The `## Summary` section of the entry (the summary text
  and, when the session has one, its document), through `entries.write_summary`, the one writer of that section: the
  mark `%% journal:summary %%` stays, so it remains the engine's own section and not one of his blocks (readers end
  his words at the mark); his blocks, the conversation, the annotations, notes and front matter are carried over
  byte for byte (the test compares them). `entries.write_summary` replaces everything from the mark to the next `## `
  heading, so a refresh could delete words he typed or moved there in his notes app; a fresher summary is never worth
  that. The refresh therefore replaces the section only if it is **byte for byte what the engine last wrote**: the
  engine records a digest of the section (`summary_sha` on the session in the run file) whenever it writes it, at
  completion, at the refill and at a refresh, and the refresh compares the section in the file, read under the ledger
  lock, with it. It leaves the entry as it is, and says so in `manual-trigger.log`, when: the section differs (he
  added to it or changed a word of it); the mark is not found (it creates no section: only completion does, so a
  summary he deleted stays deleted and one whose mark he removed is not written beside); a block of his sits under it
  (`entries._stray_blocks` finds anything: a summary he moved between his answers); or there is no digest, which is
  every session completed by code from before this change. **Those never refresh**: the answers as they were before
  the edit cannot be got back from the entry, so what the engine wrote cannot be rebuilt and compared, and a guess
  could replace words of his. Nothing is migrated: sessions completed before this change keep no digest. If it is
  ever needed, a one-time adoption at deploy is possible: store the digest on a completed session where the section in
  the file equals what `_write_summary` renders from the answers as they stand then (and only there), and leave the
  rest without one. The digest ignores trailing
  whitespace on each line (an editor that strips it on save must not silently end the refreshes); the write uses the
  exact bytes. The web reply says `summary: "kept"` with `summary_reason` and spawns nothing when the same check
  (read-only, no lock) already fails, so it does not promise a refresh that will not happen; the command checks
  again under the locks. Tradeoff: the **run file is now written** (the digest, by completion, refill and refresh); the
  ledger is taken under its lock and rewritten with identical content (its mtime changes); the first version of this
  decision said neither was written. What he changed by hand in the summary stays as he wrote it, and the summary
  then keeps old words: his words over a fresher summary.
  (5) **What it does not touch:** the Telegram summary message already sent stays as sent (as `_refill_summary` leaves
  it), and so does a compiled insights document (`YYYY-MM-DD-<program>-insights.md`): nothing recompiles it
  behind his back. A later `/start <program> insights` (or `journal program insights`) compiles it again from the
  entries, so it reads the refreshed summary and the edited answers; if he wrote in the old document it is kept and a
  new numbered one is made, and a synthesis already written for the old words is made again for the new ones (the
  corpus differs).
  (6) **Known limits.** (a) The refresh is a second writer of the entry from the web side, but the same function
  under the same locks as the tick's; the spawned command is as reliable as the other spawned steps (a failure lands
  in `manual-trigger.log`, and the tick does not retry it). (b) **Summaries elsewhere are not refreshed:** a later
  session's text that pulls from this answer (session 10's slots such as `s1:5.1`, filled when that summary was
  written; the prose slots in questions, interrupts and the compiled insights document) keeps the words it was
  filled with until that session is completed again or the insights are compiled again. (c) **Coalescing:** a
  command waiting for the tick's lock holds a per-session `refresh-summary-<run>-s<N>.lock` (taken without waiting)
  until it has the tick's lock; another for the session exits quietly, since the one waiting reads the entry later.
  (d) **A restart of `journal-serve` must not kill a waiting command:** systemd's default `KillMode=control-group`
  stops every process of the unit, and `start_new_session` does not leave the cgroup. `journal serve --print-unit`
  and `deploy/journal-serve.service.example` now say `KillMode=process`; the live unit needs the same line, applied
  at deploy (DEPLOY.md). It is true of every spawned send and step, not only this one.

- **CAPMODE (2026-10-20) — `capture.mode`: what the conversation writer journals.** The owner's decision (table row
  12). `config.capture_mode(cfg)` is `everything` or `arm`; the writer (`conversations._Threads._admit`) is the
  only code that differs. Choices made:
  (1) **The conversation that follows a journal reply is saved under `arm`**, into that entry, until the thread goes
  quiet or a prompt goes out, as under `everything`: talking it through is part of answering the prompt. The same holds
  after a `/j` note and a program phase answer (each is a captured message that gives the thread its entry), and a
  journal reply later in a thread takes the rest of it. Only a thread with no captured message is left out: no auto
  note, no `## Conversation` blocks, her replies in it neither.
  (2) **A `/j` the hook and sweep both missed still starts a note under `arm`** (the writer's fallback for a row with
  no platform id): he asked for it to be kept.
  (3) **The hook is unchanged.** It still stashes chat audio that answers no prompt, because it cannot know whether
  the thread will be saved; under `arm` the writer drops the stash of a message it does not journal at that tick's
  commit (not three days later).
  (4) **The sweep's rules are unchanged** (it only ever captured prompt replies and `/j` notes), but under `arm` the
  writer follows it: a message of his the sweep has not passed yet (its row id is past `sweep.json` `last_id`, and it
  is inside the sweep's lookback) is never judged ordinary chat. The walk stops before it and the cursor waits for the
  next tick, so a sweep that failed once, or has not run, costs a tick of delay and not the reply and its thread
  (found in review: the writer's cursor had already passed them). With `sweep.enabled: false` the writer takes the
  sweep's place for such a message: it applies `sweep.reconcile` itself, and so does a write backfill (which the sweep
  never read: a busy-path reply older than its lookback would otherwise be dropped); a dry run captures nothing. The
  thread follows the entry it chose.
  (5) **An unusable value means `everything`** (today's behaviour) with a doctor problem, a non-object `capture` a load
  warning: a typo must not quietly stop his conversations being kept, and `/x` covers what must stay out.
  (6) **The skill is rendered with the mode** through `{{#everything}}…{{/everything}}` / `{{#arm}}…{{/arm}}` blocks
  in `SKILL.md`, which `hermes.render_skill` keeps or drops; the `everything` rendering is byte-identical to the one
  before CAPMODE. Under `arm` she is told ordinary chat is not saved, that `/j <text>` saves something, and that `/x`
  is not needed for ordinary chat but still matters in a saved thread.
  (7) **Doctor shows a `capture mode` row; status a `capture_mode` key and a `Capture mode:` line** (in the web
  status too: it is configuration, not chat state). That line and row are new in `everything` as well; the only
  other change there is (11) below, a fix for a sweep failure, and no golden moved.
  (8) **Under `arm`, his reply to the journal's own words is journal material.** A message that quotes an annotation
  reply joins the entry annotated; one that quotes a day reflection or a week review starts a note (the thread
  follows). The platform stores only the quoted text, so the match is by words against what the journal sent
  (`conversations._Writer.answers_ours`; at least six words of quote, so "thank you" quoted from an annotation is not a reply to it). A quote of anything else is
  ordinary chat.
  (9) **Switching to `arm` mid-thread takes effect at once**: a thread whose entry is a note the writer started from
  chat (`capture: auto`, and not started by journal material under `arm`, which the thread records as `kept`) stops
  being written; what was written stays.
  (10) **Under `arm`, `telegram_history` reads back only what the journal kept** (a capture, or a message the writer
  wrote). A pack is what an opener or an annotation is written from, and that is then saved into the entry
  (`## Prompt`), where the quote checker allows a verbatim quote of `telegram:` lines: with the whole chat in the pack,
  ordinary chat reached the entries through her opener. The quote checker's own corpus is unchanged (it only verifies).
  (11) **A prompt is answered once the writer has made an auto note of a message of his after its send**
  (`sweep.visible_at` / `journaled_between`: the note and the conversation after it; a /j the writer recovered
  (`asked` on its ledger record) and the conversation in an entry a reply went into do not count, the hook and the
  sweep handle those themselves). Found in review, in `everything`: after a one-tick sweep failure the writer filed
  his first message into an auto note, and the next sweep took his second as the prompt's answer (in two entries,
  and the wrong answer).
  (12) **`sweep.lookback_hours` is read in one place** (`sweep.lookback`; an unusable value means 48 hours), for the
  sweep and for the writer that waits on it under `arm`. It used to raise in the sweep on `null` or `"bad"` every
  tick.
- **PRIV3 (2026-10-20) — seam fixes after the window-D review: `/x` and his-words edge cases.** A read-only seam
  review of `main` confirmed each with a probe (`/tmp/seamD/priv/`, `/tmp/seamD/words/`); each is now a test that failed
  first (`tests/test_privacy_seams_d.py`). The guard bypass class it also found is raised above, not changed.
  (2) **The sweep asks every row whether it is off the record**, a `/j` row too: it used to skip the check for a row
  starting with `/j`, so a busy-path burst of a `/j` note and a `/x` message on a later line was swept with the `/x`
  words (`probe_sweep_j_inside.py`). A `/j` inside a bare-`/x` window stays public: the pass's own `explicit` rule
  keeps it so, and `row_marked` does not mark it.
  (3) **A captionless photo inside an open bare-`/x` window is private.** The pass skipped user-role `system` and
  `empty` rows with no caption (Hermes' image placeholder, a native-mode empty row), so a photo in a window the hook
  did not record (a busy-path `/x` row) was kept and embedded (`probe_window_photo.py`), and Hermes' vision
  description reached the `telegram_history` pack and openers (`probe_window_pack.py`). Such a row is now private when
  its time falls inside the open window, and it counts as activity in it (Codex's review of the PR): else her reply to
  it, or his next message, more than `quiet_minutes` after the activity before the photo would read as outside the window
  and be saved. A gateway row of the same kinds extends the window too, which errs toward more privacy. **No golden pin moved:** the anonymised corpus (`tests/golden/hermes_rows.json`) has no such row
  inside a window, so `test_the_privacy_pass_over_the_corpus_is_unchanged` stays byte-equal.
  (4) **`/x` on a later line counts on every face, as in the chat** (the orchestrator's decision, for consistency with
  the owner's rule). `serve/writes._his_words` (`POST /entries`, `POST` and `PATCH …/blocks`) and MCP's `journal_save`
  and `journal_add_note` use the hook's `capture.opt_out_inside`: 422 `off-the-record` / a tool error, nothing written.
  A `/x` mid-line is words, and a zero-width space before `/x` is not the command in the chat either, so neither
  changes. (5) **`entries.fill_audio_block` fills only the recording's own block**: the embed as a whole line with only
  blank lines between it and an engine heading of a recording above it (`### HH:MM … · audio file|voice transcript …`
  among his words, `**HH:MM** · …` in the conversation). His words that carry the same `![[…]]` (mid-line after a web
  edit, or a line of his own under a text heading after an edit in his notes app) are never filled; with no such block
  the function writes nothing and returns False, and the tick logs `no block of <file> in <entry>; nothing written`
  (`probe_fill.py`).
  (6) Smaller edges. (a) **A picture whose block he removed is not described**: the images step asks the model only
  while the entry still embeds the picture as a line of its own, checks again under the ledger lock before writing
  her note, and ends the capture's describing (`describe: none`) once the block is gone (an entry that cannot be read just now is
  not a gone block: the capture stays pending)
  (`probe_delete_describe.py`, `probe_describe_after_delete.py`). (b) **The "transcript pending" placeholder is not his
  words**: a web edit or new block containing `audio.TRANSCRIBING` is 422 `placeholder`, nothing written (the editor
  would lock the block as a recording in transcription). MCP's `journal_save` and `journal_add_note` refuse it too (a
  tool error): no recording would fill it there either, and the web app would then lock that block for good. The
  spec change is in API.md (the `/x` later-line rule and 422 `placeholder`). (c) **A chat photo or recording in a session entry is not phase 1's answer**: the writer filed its
  capture (`rule: conversation`) on the first prompt of the entry, phase 1's, breaking the one-for-one pairing of
  `programs._visit_blocks` (`probe_conv_capture.py`). `ledger.answers(prompt)` is a prompt's captures without the
  conversation's, and `programs._captures` and the web app's phase `answered` read it; the writer still files on the
  entry's practice or note prompt as before and, in a session entry, on the newest phase's prompt, deduplicated
  across all the entry's prompts. "As conversation per capture mode" is read as: under either `capture.mode`, a message
  after the phases is the conversation the thread keeps (CAPMODE (1)), never an answer. The tick's audio step builds the
  recording's marker from the entry's own date (the file name), not from the prompt it is filed on, so the date label
  the writer gave a block of another day survives the fill. (d) **A private stashed
  picture (or recording) is purged at the tick**: the writer drops the stash of an off-the-record message at its
  commit, as it did for ordinary chat under `arm`, instead of leaving it for `STASH_DAYS` (`probe_stash_linger.py`;
  under `arm` the probe needs the sweep to run first, as the tick does). (e) **An unusable `quiet_minutes` fails
  closed**: `config.quiet_minutes` caps at `QUIET_MAX` (a year; infinity and an integer too big for a float included)
  rather than resetting to 45, which would shorten the privacy asked for; NaN and non-numbers stay 45; doctor names
  both. `privacy.window_open` never
  raises: if its fallback cannot run either, it says open. Before, `.inf` overflowed `timedelta`, the hook's window check
  raised into `inbound.receive`'s failure path, which does not consider the window, and a reply inside a hook-recorded
  window was captured (`probe_inf_quiet.py`). (f) **MCP's `journal_start` holds while a bare-`/x` window is open**: a
  model acting for him, like the automatic sends (PRIV2). Choice: the MCP face does not read the chat (its import
  fence and `test_mcp.PrivacyTest`, which runs every tool with `sqlite3.connect` failing), so the check runs in the
  spawned process: `journal_start` spawns `journal send <id> --hold-off-record`, and with that flag `tick.run` sends
  nothing while the pass says a window is open or cannot say (fail closed), logging `send <id> held: …` to
  `manual-trigger.log`. The tool's answer cannot know the verdict when it returns, so it carries a `note` saying it is
  held while the chat is off the record and to ask again once it has gone quiet; the description says so too. A
  synchronous answer would need either the fence opened or a blocking child call (which waits for the tick lock);
  neither was taken. `/start` in the chat and the web app's Send are his acts and do not hold. `journal send` from the
  companion's terminal does not hold either: that is the guard class raised above.
- **WEB-DESIGN (2026-10-26) — the web app's design pass, Today's prompts in full, "Use my location", and the
  sign-in screen under Tailscale.** The owner asked for an independent design pass
  on the PWA. Choices, for a reviewer to revisit:
  - **One token sheet, two voices.** `tokens.css` now holds the whole scale (type `--text-xs`…`--text-3xl`, space
    `--s1`…`--s7`, radii, the paper, ink and accent colours in light and dark, the accent wash and edge); `app.css`
    consumes only tokens. The FRONTEND.md §2 direction stands and is made stricter: his words are the only text in the
    reading serif, at full contrast, on the paper; everything the companion or the engine says is the sans on the
    accent wash with her accent at its left edge and her name on it (Today's prompts, the entry's prompt block, her
    callouts, a run's phase text). No shadows except what floats (a sheet, a toast). Section heads are sentence case,
    not tracked capitals (calmer; "a journal, not a dashboard").
  - **The reading face is served, not assumed.** The serif stack (`Iowan Old Style`, `Charter`, `Palatino`,
    `Georgia`) exists on a Mac and not on Android, so an Android phone showed his words in whatever serif the system
    had. Literata (SIL OFL, designed for long reading on phone screens; `web/public/fonts`, the latin and latin-ext
    subsets of the variable weight axis, 95 KB) is now first in `--serif` and precached by the service worker (`woff2`
    joins the precache globs), so his words look the same on his phone, on a desktop and offline. Alternatives: Source
    Serif 4, Newsreader (similar size; Literata reads best small). Italic is not shipped (his words have none; the
    browser slants if a model's Markdown asks).
  - **Today shows each sent prompt in full, whatever its state.** `GET /today` rows that were sent carry `prompt`, the
    same object the entry document has, built by one function (`serve/document.prompt_of`) for both views; `upcoming`
    rows carry none. The web never folds a prompt; Telegram's fold (`tick.fold`, `compose.telegram_html`) is
    untouched. The cards are ordered by the time of day (sent, else due) instead of schedule-then-on-demand; his reply's
    first line sits under her message in his serif, linked to the entry. The entry's own page still folds the
    questions behind a disclosure: there the page is his words. **Privacy, a conflict with the brief:** the brief asked
    that an extra field pass through `privacy.py`; the serve side may not import it (API.md Decision 2,
    `tests/test_serve_fence.py`). The opener comes from the ledger record the entry document already served, written by
    the tick from what the privacy pass let through; `prompt_of` adds a narrow guard of the surface's own instead of opening
    the fence: it catches a literal echo (an opener with a line that starts with the opt-out command, or that holds
    the off-the-record notice, is withheld whole). It is not a privacy pass and cannot see a paraphrase; see the open
    point on the opener's sources above. Each row's `prompt` is built on its own: a record that cannot be read costs
    that card its prompt, not the route. `today.collect`, the companion's thread-start block, is unchanged. `/today` also names the two voices
    (`voices`), as the document does.
  - **"Use my location" is keyless and goes through `location.set_location`.** `POST /settings/location {lat, lon}` →
    `settings.apply_near`: the ownership checks first (nothing leaves the host if Hermes owns a key), the position cut to
    two decimals (about a kilometre) and sent once, to OpenStreetMap **Nominatim**'s reverse lookup (`zoom=10`: city,
    town or village; an identifying `User-Agent` naming the software, per its usage policy; one request per tap is far
    under its 1/s limit), which names the place; the time zone by **Open-Meteo**'s forecast with `timezone=auto`
    (already the journal's weather and geocoding service), asked for the place. Both base addresses are config
    (`lookup.reverse_url`, `lookup.timezone_url`; Nominatim's policy asks that an app can be pointed at another
    instance), defaulting to the public services; an address that is not a plain http(s) URL is not used. A place the
    reverse lookup named is OpenStreetMap's data, so its `coordinates` carry `source: "openstreetmap"` (written by the
    same `set_location`; a typed place writes them without, which clears it), and wherever the app shows the stored
    place (Today's header, the Settings place field) a small caption reads "Place name © OpenStreetMap contributors",
    linked to OSM's copyright page, for as long as that place is in force (Nominatim's attribution requirement; review
    round 2: a credit shown only at the moment of finding left the place uncredited afterwards). `source` sits inside
    `coordinates` rather than in a new top-level key, so the ownership checks and the single write stay as they were. A lookup
    curl cannot reach (non-zero exit), or one that answers an HTTP error (a 429 or 5xx in JSON: curl prints the status
    after the body, `-w`, and anything outside 2xx is refused), is 503, never "no such place" (422); `geocode()` for a
    typed place had the same flaw and now fails the same way. Open-Meteo has no reverse place lookup,
    which is why there are two services. Rejected: BigDataCloud's free "client" endpoint (its terms keep it to
    browsers), a bundled time-zone polygon file (tens of MB for one button), the browser's `Intl` time zone (it is the
    device's setting, not the place's). The three values are written by `set_location(near=…)`, so a typed place and a
    device position share one write and one `location-history.jsonl` line (whose `query` reads `device position`). **What is
    stored is the matched place's own coordinates** (Nominatim's answer: the centre of the city, town or village at
    zoom 10), exactly what a typed place stores, never the device's position (review, 2026-10-26: a stored position
    would have been on curl's command line at every weather refresh, `sources.weather`, where `/proc` is readable on
    the deploy host, and a trail in `location-history.jsonl`). The position is never logged, never in an answer or a
    refusal, not kept by the page, and curl reads the lookup addresses from stdin (`-K -`), so it is on no command line.
  - **A refused read under Tailscale no longer shows the pairing form.** The app remembers (localStorage
    `journal:via`, the word only, never the login) how `GET /session` last said this browser signs in; the shell asks
    once at start, and pairing and Unpair update it. When a read is refused and the last answer was `tailscale`, the
    screen asks `/session` once and says what it answered (review, 2026-10-26: one message for both left a device the
    server had stopped recognising retrying for ever): a **401** is "This device isn't recognised by Tailscale any
    more", with the pairing fold open, since retrying will not help; **no answer** (no network, a restart's 5xx) is
    "Couldn't confirm your Tailscale sign-in", the server "may be restarting", and Retry. Only Retry lets the views read
    again, when the server confirms the identity: it is his act, so a read refused again cannot loop. Otherwise "Not paired" and the form, as before.
    Settings no longer claims "Paired as …" when `/session` could not be read: it says so, with "Check again", and
    offers Unpair only when this browser was last known to be paired.
  - **Settings is grouped** (place and time, prompts, reflections, in the chat, programs: `settingsModel.GROUPS`), each
    field's layer is a short tag beside its label (the full sentence stays for a screen reader), the Save bar stays in
    reach while a change is unsaved, and the diagnostics (everything as the server reads it, the health check) are
    folded at the foot. On a phone the page went from about 10,000 px to a few screens.
  - **Fixed on the way:** on a phone the "Written today" rows were drawn side by side by the touch-target rule for bare
    links and pushed the page sideways (to 627 px wide at 390); they now have their own class.
  - **Not verified:** a real Android phone and desktop browser (a remote sandbox's headless Chromium at 390 x 844 and
    1280 x 860 stood in), and the button end to end against the live services (the tests stub both; each was asked once
    from the deploy host with a neutral position, central Lisbon, through the same `curl -K -` call: Nominatim answered
    `address.city` "Lisbon", Open-Meteo `timezone` "Europe/Lisbon", the shapes the code reads).
- **CONTEXT-PACK (2026-10-26) — the pack knows how long it has been.** Agreed with the owner: deterministic code is
  the grounding, the model is encouraged to read further. The pack opens with *where things stand* (`standing.py`,
  no model) and ends with *where to look further*; the opener request gains a returning stance; the today block
  opens with the same facts; the whole pack has a budget (`pack.*`, a new top-level key). Choices made on the way:
  (1) **"Last heard from on the record"** is the newest of: a ledger capture (capture never takes an off-the-record
  message), a web block (`web_blocks`), the date of his newest entry, and his newest chat message that
  `conversations.row_is_off` calls public under `privacy.covering` over `pack.lookback_days`. The hook's
  `last_his` stamp is never read (every message moves it, `/x` included). A closed pass counts nothing from the
  chat and the section says so. Under `capture.mode: arm`, ordinary chat counts too: its *time* says he was around,
  its words are still never read back (CAPMODE (10)).
  (2) **The unanswered run** is the one `context.unanswered` always had (practice prompts back to the first
  answered one, by send time; program phases and notes are not practice prompts), now reaching `pack.lookback_days`
  instead of 3 days; "since the newest practice prompt he answered" is how the pack and the block word it (a late
  reply to an older prompt does not reach past newer ones). A prompt with any capture is
  answered, as `fold` and `prompt_state` read it. Up to four are named one by one in the request (the old sentence,
  byte for byte); a longer run is counted per practice.
  (3) **The gap is in calendar days** (what "5 days ago" says), so the returning stance agrees with the line she
  reads; it needs a heard date (a journal with no record of him gets no welcome-back).
  (4) **A program's "last touched" is his newest captured answer in the run**, not `last_activity_at` (the engine's
  sends move it) nor `started_at`/`paused_since` (a `/start` or `/break` typed inside a bare-`/x` window would be
  timing from off the record). The open phase's send time is not shown either: a `/start` or `/next` in such a
  window re-sends the phase and moves it (review M2). The movement comes from `phases_of` (parsed here; nothing read
  it before).
  (5) **The today block reads the chat part from the tick's cache** (`today-cache.json` `heard`, written by the
  `cache` step through the privacy pass): the hook still never reads the transcript (WP3). A pass that cannot run
  keeps the time already cached (a public message stays public). `GET /today` and MCP's today text do not carry
  `standing` (`collect(with_standing=)`), so the API shape and `tests/fixtures/today.json` are unchanged;
  `tests/fixtures/today.txt` changes on purpose (standing's program line replaces the block's own).
  (6) **The budget drops her lines first, then the far end** (review L1, L2): her conversation lines that repeat an
  opener quoted above, then her other conversation lines, then the oldest dated item anywhere (his chat lines, his
  entries but the newest, her analyses; an entry counts at its day's end, so it outlasts that day's chat lines), then
  the current sections and the pointer lines from the pack's end. Where things stand, the two openers (each cut at
  1200 characters), *not connected* (600) and his newest entry are never dropped; `pack.pointers` lines are cut at
  320; a final cut of whole lines holds `pack.max_chars` in any case. Default 32000: measured live packs stayed well under it, even with this
  package's ~4k of new sections, so an ordinary pack is not trimmed; the floor is 8000.
  (7) **Pointers are generated, never fixed**: his entries (only those with words of his; with what the budget left
  out) and her analyses, counted on disk with the earliest date, program documents when a run exists, the notebook
  archive when it has lines (what it holds, never its path: it sits in the state directory, review M3), each source that is enabled *and*
  passes `sources.check`, then `pack.pointers`. **No pointer into his chat history**: it holds what he said off the
  record, and whether the one-shot opener call can read past the pack into it is the open WEB-DESIGN point above; the
  quote verifier catches a verbatim `/x` quote, not a paraphrase. Add the pointer when that point closes (the pack's
  own chat section is unchanged and privacy-filtered). The default `prompts.reading_guidance` now points at that section;
  a configured one (a deployment's own) is unchanged.
  (8) **A journal: or telegram: quote verifies only against his words** (review M1, and the re-review). The check
  used the whole pack's text, so her week review, the pack's own prose and the openers' intro passed as his; and the
  verifier's journal corpus was every file minus the opener, her replies and the summary, so her annotations and her
  notes in his entry passed too (older than this package). Now `validate.check` asks only the verifier for those
  sources. `make_verifier` reads `journal:<file>` (the name's leading `[\w.-]+` token, so a heading copied whole
  works; a name two nested files share names neither) and a `brain:` path that lands inside the journal folder as his
  words in that file (`context.his_text`), and `telegram:` as his public chat rows: the rows `standing._his_message`
  counts as his (no cron delivery, compaction summary, platform notice or mirror) and, of a picture, his caption only,
  never the vision description beside it (`context._his_chat_text`). Source names are read case- and
  space-insensitively (`Journal:`, ` journal:`); a journal-like or telegram-like name the check doesn't know
  (`journals:`, `telegram-chat:`) is refused, fail closed. Quotes and records are folded alike on every side
  (`validate.fold`: curly and straight quotes, dashes, case, whitespace, end punctuation). A `brain:` path outside the
  journal is not checked, like any other named source. Not handled: a quote that runs across two of his blocks (a
  time heading sits between them in the file) is not found.
  **His words cited under the wrong name are still his (the owner's delegate, 2026-10-26).** When a quote is not in the
  cited file's words but is in his words in exactly one other file, it passes and the tick logs `<prompt>: opener:
  cited-elsewhere: <source> is in journal:<file>` (names only, never the quote). A quote found in two or more other
  files, or in none, fails. The reviewer's read-only replay of a live ledger showed the strict rule turning away
  real openers (a true quote of his, under a neighbouring entry's name) for no gain in keeping the voices apart:
  her words are in no file's `his_text`, so they still fail under every name. This changes a tested contract:
  `test_wp5_rev2.VerifierCorpusTest` asked `journal:x` (any label checked the whole journal); it now cites the file,
  asks every file for her synthesis and the engine's questions, and pins the cited-elsewhere note.
  **A claim about him needs a citation that grounds it** (re-review 4). `CLAIM_MARKERS` ("you said", "you were", "you're
  back"…) are satisfied by: his words that verified (`journal:`, `telegram:`, `brain:` in the journal); a `standing`
  quote of at least 12 characters (`STANDING_GROUNDS`), checked against "Where things stand" only, so the returning
  stance can name the time away by citing the Gap line (review L3); or a named fact of another source (a book, the
  weather, a task). Not by her own analysis (`week:`, `reflection:`), nor by a scrap of the standing section.
  **Where this departs from the request:** the coordinator's wording was "only his words or a standing quote of 12+
  characters". Taken literally it turns away an opener grounded in a book or the weather ("you were 19% into Moby-Dick",
  `book:`), which `test_openers.AnchoringTest` pins and which the opener request itself invites ("a good
  question can stand on the pack's other facts … cite whatever you used"). So named external sources still ground a
  claim; their quotes stay unchecked, as before. Open for the owner if that should be narrowed.
  (9) **Known limit (review L9):** the pack injected into a reply turn (`trim_for_turn`, 4000 characters, 900 per
  section) now opens with where things stand and the openers, so the notebook and the sources usually fall off the
  end of it. Accepted: the notebook is injected on every turn anyway, and she can read the sources herself.
  (10) **Found on the way:** the pack's chat reader (`context._his_messages`) read "the last 7 days" from the real
  clock, not the pack's `now_local`; it made `ArmPackTest` a date time-bomb, which WEB-DESIGN pinned in the test, and would
  have made this package's `/x` assertions pass vacuously after 1 Nov (CodeRabbit). The pack now passes its own
  `now_local` (`telegram_messages`, with no time, keeps the wall clock), and the test asserts the chat was read.
- **SENT-AS-SENT (2026-10-26) — a prompt's questions are read from what was sent; a fold keeps the opener (closes
  the WEB-DESIGN open point, Codex on the WEB-DESIGN PR).** (1) `tick.send_due` stores the question set in the send record
  (`questions: [{id, text, section}]`, `library.question_snapshot`); `serve/document.prompt_of` reads it first
  (`library.snapshot_sections`, which ignores anything malformed) and falls back to the library for records from before
  and for a set over `SNAPSHOT_MAX_CHARS` (20,000). Size: about 2.2 KB for the evening bank (the largest built-in), less than the
  `html` and `plain_text` the record already holds together (each carries the bank); `sent.jsonl` (the engine's memory, with no reader of
  questions) is unchanged. A manual re-send replaces the set with the one the new message carried. (2) Program
  phases do **not** snapshot: a phase record already keeps the text sent (`phase_text`, `plain_text`), a phase has no
  opener, so there is no old opener to sit above edited questions, and the entry is a session whose phases are
  several records, so a set would have to be merged from them. A program edited mid-run shows its current questions
  on the entry page, as the run itself walks the current definition (`programs.py`: "its definition changed"). Open (listed above):
  revisit if programs are edited while runs are live. (3) The entry file's own `## Prompt` section
  (`entries._prompt_md`) is written at the first reply from the library as it is then; it is not changed here.
  (4) The Telegram fold keeps the header and the opener from the record (the plain opener after a fallback or a
  send-retry) and puts the status line (`answered ✓`, `missed — reply anytime`, `sent again below`) where the questions
  and the hint were; the status moved from the header to its own line. Only the questions are dropped, so the folded
  message is shorter than the sent one and fits Telegram's limit when that did (should it not, the opener is dropped
  and the fold is header + status). The opener passes the web app's narrow check (`capture.stored_opener`: an opener
  with a `/x` line or the off-the-record notice is withheld whole); the fold reads nothing from the chat, the privacy
  pass or the library's text, so `/x` is as before. A manual re-send's "sent again below" edit keeps the old message's
  opener too. Program phases still fold to their header line.
  A re-send keeps the replaced opener in `earlier_openers` (last 5) so the busy-path quote matcher still recognises
  the old message, and its edit applies the same opener check.
  Costs, said plainly: **her openers now stay in Telegram permanently** (a folded prompt keeps the opener it went out
  with; before, the fold removed everything but the header), and **the ledger records grew by about 40%** (the
  question set, 2.2 KB for the evening prompt, on top of `html` and `plain_text`; 120 days of retention as before).
  A markup Telegram cannot parse in an opener (crossed tags from the model's text, as `send_html` already survives by
  sending plain text) is handled for the fold too: `telegram.edit_html` retries an edit as plain text, and `fold` and
  the re-send edit try once more without the opener if that fails, so a fold is never lost to an opener. The
  re-send edit reads the replaced record as it stood (`send_prompt` hands it to `refold`), and the record always
  writes `questions` (None over the cap), so a re-send over the cap clears the old set.

- **SERVE-UNSANDBOXED (the owner, 2026-10-26) — `journal serve`'s unit has no filesystem sandbox (closes the Tailscale sign-in report and the
  TSAUTH open point on the sandbox).** The owner ruled the sandbox unneeded. His intent is that Tailscale
  identity is the sign-in and pairing the fallback when identity is not available. *Why.* Under a systemd user
  manager, `PrivateTmp`, `ProtectSystem`, `ProtectHome` and `ReadWritePaths` (and the other mount-namespace
  settings: `Private*`, `Protect*`, `ReadOnlyPaths`, `InaccessiblePaths`, `TemporaryFileSystem`, `Bind*Paths`) make
  systemd put the service in a user namespace of its own, mapping only the service user's uid. tailscaled is root,
  so on the socket its `SO_PEERCRED` uid reads as the overflow 65534, `auth.tailscale_login` (which trusts only
  uid 0, rightly) signs no one in, and every browser fell back to pairing. The other way to keep the sandbox, a
  system unit with `User=` the service user (the system manager builds the namespaces without a user namespace), was
  judged not worth it: a second kind of unit to install and keep, for a sandbox that, on the deploy host, never
  confined anything (see
  below). Trusting uid 65534 or the service user's uid was never an option: that would let any process of the user,
  an agent's shell included, sign in as him.
  *What was checked (the deploy host, systemd 255, `kernel.apparmor_restrict_unprivileged_userns=1`), with throwaway
  `systemd-run --user` units, not the live one.* The live `journal-serve` is in its own user namespace (`uid_map`
  `<uid> <uid> 1`) but the host's mount namespace. A unit with `ProtectHome=read-only`, `PrivateTmp=yes` or
  `ProtectSystem=strict` alone: its own user namespace, and `SO_PEERCRED` on `/var/run/tailscale/tailscaled.sock`
  gives `uid 65534`; with all three, the home directory is still writable and `/tmp` is the host's (the mount
  namespace is not built). A unit with `NoNewPrivileges=yes` plus `UMask`, the memory and task limits and
  `RuntimeDirectory`: the host's user namespace (`0 0 4294967295`), `NoNewPrivs: 1`, and tailscaled's peer uid
  `0`. So **`NoNewPrivileges` stays**: it is a process flag (`PR_SET_NO_NEW_PRIVS`), not a namespace.
  *What the unit keeps.* `NoNewPrivileges`, `UMask=0077`, the cgroup limits (Decision 7's `MemoryHigh`/`MemoryMax`,
  `MemorySwapMax=0`, `TasksMax=64`, `CPUWeight=50`), `RuntimeDirectory=`/`RuntimeDirectoryMode=0700` for a socket
  below the runtime directory, `RequiresMountsFor` and the `mountpoint -q` gates, `Restart=on-failure`,
  `KillMode=process`. *What the code lost.* `unit.config_dir` and its rules (the config directory in
  `ReadWritePaths`), the socket directory in `ReadWritePaths`, the refusal of a socket under `/tmp` (`UnitError`;
  without a private /tmp tailscaled sees the path the server bound, and the server makes the directory 0700 itself).
  The mount gates now cover `root`, `state_dir`, `practices_dir`, the config file's directory (before, only when it
  was "the config file's own") and the socket's directory outside the runtime directory (never gated before; review);
  the socket path is normalised in `config.serve_socket`, so the server, the unit and doctor agree on one path and
  a `..` can neither make a `RuntimeDirectory=` systemd refuses nor leave a stray directory.
  *The socket's directory (review, earlier PR 68).* The old `/tmp` refusal existed for `PrivateTmp`, but it also kept out a
  second local user (a shared host has other uids besides the service user's): one who can write the socket's directory
  can unlink the server's socket and bind their own, and tailscaled (root) would then proxy his browser's requests,
  cookie included, to them. So `UnixServer.server_bind` refuses (`EPERM`, not retried; `journal serve` exits 1 saying
  why) a directory that is a symlink, belongs to another uid, or is group- or world-writable, and `_clear_stale` never
  removes or reuses a socket file owned by another uid. Only the socket's own directory is checked, not its
  ancestors (a sticky `/tmp` above a directory of the user's own is fine).
  *Older units.* The settings `503` also says to re-render the unit: under an older, sandboxed unit on a host where
  the namespace is built, the directory is read-only (`EROFS`), and `chmod` would not help. The settings `503` names the directory and says to make it writable for
  the service user, not to re-render the unit.
  *Cost, said plainly.* Where a user manager *can* build the namespace (a host without Ubuntu's AppArmor userns
  restriction), the unit no longer keeps the server, and everything it spawns, out of the rest of the home
  directory: "Send now" runs `journal send`, which runs the opener through the companion's model with its tools,
  now with the same reach as the cron tick and the gateway, which never had a sandbox. On the deploy host nothing
  changes in practice: the sandbox was not confining the filesystem. The guard plugin and the serve token's checks are
  as before.

- **ONE-PROGRAM (2026-10-26) — one program session in progress at a time, across every program and every face.**
  *Superseded in its reading by ONE-PROGRAM-RUN (2026-10-27, below): he clarified that "one program" means one
  unfinished run, not one session. What stands from here: one rule in one function asked under the tick's lock, the
  faces' read-only pre-checks, `programs.Busy`, and (6)'s `current_run` preferring the session in progress.*
  The owner asked for one program running at a time, globally, whichever face it comes from (Discord, Telegram, the
  CLI or the web).
  **Read as (the package's interpretation; his to correct):** at most one run is *mid-session* at a time: active
  (not on `/break`, not over) with its current session begun and not completed (`programs.in_session`). A long program
  between sessions, or on a break, blocks nothing: otherwise a ten-session fix-life would lock out a one-off
  conversation prep for weeks. (1) **The rule is one function, `programs.one_at_a_time`, asked by the two transitions
  that take a run from not mid-session to mid-session, under the tick's lock and before they change anything:**
  `start` (a new run; a run taken up after a break, which `resume` and the web's resume are; the next session of a run
  between sessions; `--new`, the web app's spawn) and `advance`'s between-sessions branch (`/next` or `/skip` that
  would begin the next session). Re-sending a program's own open phase, or jumping it to another session while it is
  mid-session, is unchanged: its own session never blocks it. A refusal is `programs.Busy` (a `ProgramError`): the CLI
  prints it and exits 2, and `--notify` (the chat's spawns) says it in the chat. Wording: "‹Title› is mid-session
  (session ‹n›: ‹session title›), and only one program runs at a time. /break pauses it, /next or finishing the
  session carries it on, or /start ‹A› picks it back up. Then /start ‹B›." (a situational program has one session,
  so no session number). (2) **The faces check first, read-only, so the refusal is the command's own answer:** the
  chat's `/start <program>` and `/next`/`/skip` on a run between sessions (`commands._busy`; Telegram, Discord and
  Slack share it through the plugin) answer with the refusal and spawn nothing, in the channel the command came from;
  the web's `POST /runs`, and `resume`, `next`, `skip` that would begin a session, are `409 session-in-progress` with
  `run` and `program` (the one mid-session) and the same facts in the app's words ("Pause it, or carry on to the end
  of that session, first."); the app shows `detail` as it is, so the build is unchanged. These pre-checks are read
  without the lock; the spawned child asks again under it and that answer counts (a race lost there is refused in
  `manual-trigger.log`, and through `--notify` from the chat). (3) **Calls the code's own terms made:** a situational
  run idle past `expires_hours` does not block (the tick's step closes it; the web already reads it as expired); a
  run whose program definition no longer loads does not block (it can only be abandoned, and the step leaves it
  alone). A session whose first send failed is in progress (its phase is owed and the tick delivers it).
  (4) **No deferral path was needed:** the tick never begins a session. Its step delivers phases owed to a session
  already in progress, settles, retries summaries and expires; `complete_session` sets the next session `pending`
  and waits for `/start` or `/next`. So nothing the tick does is refused or deferred, and session 10's interrupts
  (timed questions of a completed session, not a session) neither block nor are blocked. (5) **Not migrated:** two
  runs already mid-session when this deploys both carry on (the rule refuses only new starts); `/next` acts on the
  one last active, as before. Open for him: whether "one program" should mean one *run* (between sessions included),
  which this reading deliberately does not do.
  (6) **Review fixes (Opus review, earlier PR 70).** *The run commands act on the run mid-session:* `current_run` with no
  program named returns the run with a session in progress first (`session_in_progress`), and only when there is none
  the run touched last. Before, a reply to an older run's phase made that run current, so `/break` (which the refusal
  recommends) could pause the run it did not name. This changes `/next`, `/skip`, `/back`, `/break`, `journal program
  …` with no run, `abandon` with no run and the today line alike; the web app names the run in its URL, so it already
  acted on the one shown. *A session left completing is not mid-session:* once his last phase is done
  (`completion_due`), only the engine's summary is owed and the tick's step retries it; counting it would let a
  completion that keeps failing block every program, with `/next` answering "nothing to move on". Cost, said plainly:
  if another program starts in that window, the late summary's send removes the reply keyboard of that program's open
  phase (typed commands still work; its next phase brings the keyboard back). The window is a crash between the last
  answer and the summary, normally closed by the next tick. *A program turned off* is not offered as `/start` in the
  refusal (`/break` and `/next` still reach its run). *A web start that loses the race* to another face is refused in
  the spawned child, logged in `manual-trigger.log`, and the app shows the page as it was; a second tap gets the 409
  with the reason. Accepted rather than built: the window is a start from two faces within the time the tick's lock is
  held.
- **IDENTITY (2026-10-27) — the web app's one visual identity: "Margin × Letters".** The owner chose Margin × Letters
  from the identity exploration, with elements of Marginalia and Carbon (below). What was built, and the calls made for him to
  revisit:
  - **One identity, no switch.** The candidate sheets and the `?identity=` flag are gone; `tokens.css` and `app.css`
    are the design. FRONTEND.md §2's two-voices rule stands and changes its means: his words are Newsreader roman at
    full ink on the paper (Literata is retired); hers are typed in Courier Prime in her ink under a "From" line that
    runs out as a dashed fold (the sans-on-a-wash callout is retired); the engine is Instrument Sans. Her ink is used
    for her words and nothing else: his actions (buttons, the +, progress, focus, links) are in his own ink.
  - **Where her words are.** Everything the companion wrote is typed in her ink: Today's prompts, the entry's prompt
    and notes, a run's phase text, the practice's companion line, the Analysis tab, the reflections in Insights, a
    program's summary, and (a change from the mix, which set it in the italic) the "To carry forward" line on Today,
    since that is the question her reflection asked. Her notes stay read-only on every screen.
  - **Desktop is Marginalia's spread.** At 1024 px and wider, Today and an entry open into three columns: the hour,
    his column, her column. On Today each prompt is a row of the spread, her letter level with his title; the
    sections after the prompts keep the reading width. On an entry her letter heads the margin column and each note
    of hers stands in the margin where she spoke, from the end of the paragraph of his it follows; they are floats
    in the margin, as sidenotes are set, so his column runs on without a hole. (A grid, as the exploration did,
    aligned a note with the top of that paragraph but opened gaps in his column wherever her letter or a note ran
    taller than his words; the independent review found it.) A note that would overlap her letter, or an earlier
    note, moves down below it. Between 641 and 1023 px the page is the mix's two columns (the hour in the margin, her
    letter under his title); a phone is one column. Lists, forms and settings keep the reading width.
  - **Her ink is the reader's choice, on this device (localStorage, `journal:ink`).** Four inks, from the four mixes:
    blue-black (the mix, the default), brown (Marginalia), violet (Carbon), green (Postmark), each with a light and a
    dark value. Violet is Carbon's moved about 15° towards purple (`#4b2a8a` / `#d2b4ff` for `#3a2f8f` / `#c4bcff`):
    side by side in the chooser, Carbon's own violet read as a second blue-black, in the dark especially; `web/tests/ink.test.tsx` holds every ink, and the softer grade made from it, at WCAG AA (4.5:1) on
    the paper and the surface in both schemes. Settings has an **Ink** section: four options, each a line of a letter
    typed in that ink ("From the companion": Settings reads nothing for the name, since a read there would mark the
    page as read from the kept copy when offline), and the choice applies at once. **Why client-side:** there is no server-side
    place for display preferences (the config is the engine's: schedules, places, windows; `config.WEB_WRITABLE` is
    its allow-list), an ink is a property of a screen rather than of the journal (his phone and a desktop may differ,
    and the companion, the tick and Telegram never read it), and a server setting would add a config key, an API
    field and a write path for something nothing on the server uses. Cost: the choice does not follow him to a new
    browser, and clearing site data resets it to blue-black. It survives an unpair (it says nothing about the
    journal). The installed app's icon keeps blue-black: an icon cannot follow a per-device choice.
  - **No dated stamps.** Postmark's date ring, the hour stamps and the week as rings are not built. The mark is the
    mix's: his page with its margin ruled, three lines of his, and a postmark ring in the margin in her ink, with no
    date (`Mark` in `icons.tsx`; `public/icons/mark.svg` and the PNGs made from it are the app icon).
  - **Carbon's figures.** Every time is typed (`time` is Courier Prime everywhere; the hour in Today's margin at 700);
    the days of the week strip and the week's counts are Fraunces' soft figures (opsz, SOFT 100); labels above titles,
    dates under them, day heads, phase dividers and typed badges are Courier Prime capitals. A session number in a
    run's list is typed bold. Fraunces is cut to its ten digits (9 KB) and the Newsreader italic pinned at weight 400
    (64 KB) by `tools/web_fonts.py`, which checks its Fontsource inputs by hash and makes the same bytes again. The
    faces the app serves went from 95 KB (Literata) to about 270 KB, all precached; that is the cost of the type.
    Courier runs about 30% wider than the sans: `web/e2e/mobile.spec.ts` now checks that no route scrolls sideways at
    360 px.
  - **Words, from the mix.** A prompt's state reads "at 23:00", "waiting since 20:05", "answered 21:38", "came at
    06:00": an unanswered prompt says when it came, with no colour and no "missed" (Reply stays under it); the time in
    it is typed. The desktop + reads "Write" (its accessible name is now "Write", and the sheet it opens is titled
    "Write"; on a phone the word is hidden and the + alone shows). The entry's label above its title is left out when it would only repeat the title. On Today
    the practice emoji is not shown (the hour and the title carry the card); lists keep it.
  - **Not changed:** the API, the engine, privacy, capture, the PWA layer (manifest, worker, offline reads), focus
    styles, reduced motion and landmarks. Nothing on the server reads the ink.

- **ONE-PROGRAM-RUN (2026-10-27) — one program means one unfinished run; situational sessions are exempt both ways.**
  *Revisited 2026-11-10 by PROGRAM-KINDS (at the end of this file): the exemption becomes a setting in the program's
  file instead of its kind. Decided 2026-11-15, not built: until it is, this entry is the rule as it runs.*
  Supersedes ONE-PROGRAM's reading (its "open for him" point). The owner: one program means that while a program
  (fix-life, say) is unfinished, no other program can start; practices and situational sessions keep working.
  (1) **The rule** (`programs.blocking`, asked by `one_at_a_time`): while a program that is not situational has an
  unfinished run (status `active` or `paused`; mid-session, between sessions or on a break alike), starting another
  program that is not situational is refused with `programs.Busy`, before anything changes. Finishing the run (its
  last session complete) or abandoning it frees the slot. `/break` still pauses, and no longer frees anything.
  Practices are untouched; situational definitions (`library/situational/`, his own `kind: situational`) are never
  refused and never refuse, whatever else is running.
  (2) **A program's own run is never refused.** "Starting or resuming a different program" was the brief; a program
  that has an unfinished run already holds the slot, so taking it up after a break (`/start`, `resume`, the web's
  Resume) or beginning its next session (`/next`, `/skip` between sessions) goes ahead. So the check bites only where
  a *new run* would begin: `start` under the tick's lock (with `--new`, the web's spawn, too); the chat's `/start`
  and the web's `POST /runs` pre-check the same function without the lock, as before. The run routes
  (`resume|next|skip`) and the chat's `/next`/`/skip` lost their checks: under this rule they could not fire. The
  reading taken for the case it matters: two programs unfinished from before the rule each carry on (both hold a
  slot) and a third is refused until both are done; refusing their resumes too would leave each refusal pointing at
  a `/start` the other refuses. No such pair exists among the built-ins (fix-life is the only long program).
  (3) **Wording.** Chat: "‹Title› isn't finished (‹where›), and only one program runs at a time. Carry on with
  /start ‹word› and finish it, or end it with /abandon ‹word› (its entries stay). Then /start ‹wanted›." where
  ‹where› is "in session 3 of 10: ‹session title›", "on a break in session 3 of 10: …" or "session 3 of 10 is next:
  …". A program turned off can't be taken up, so its refusal reads "It's turned off: end it with /abandon ‹word›
  (its entries stay), or turn it back on to finish it." Web: the same lead, then "Finish it or abandon it first.",
  shown with the "Carry on with it" link to the unfinished run (whose page has Abandon). The 409 is renamed
  `program-in-progress` (with `run` and `program`), the client in step. The companion's `journal_program propose`
  adds `refused` (the chat's line) when the line it offers would be refused, so she does not offer a dead command.
  (4) **`/abandon <id>`, new in chat.** The chat had no way to abandon (only the web's Abandon and `journal program
  abandon`), and the refusal needs one. It is a spec beside the program commands (`commands.abandon_spec`, so every
  adapter registers it), spawning `journal program abandon <run> --notify`. Abandoning is not undone by a revert (an
  ended run stays ended), so it must be named: `/abandon` alone ends nothing and lists `/abandon ‹word›` for each run
  in progress; an id or alias with no run says so. It is not on the reply keyboard and not on the arrival path (it
  runs where `/start` runs: Hermes' command path, when she is idle). Name checked free in Hermes' registry; added to
  `config.RESERVED_COMMANDS`. A chat that gates commands needs `abandon` in `user_allowed_commands` (a deploy step).
  (5) **Unchanged calls from ONE-PROGRAM:** a run whose definition no longer loads holds nothing (it can only be
  abandoned); the tick begins no run, so nothing it does is refused; `current_run` with no program named still
  prefers a run with a session in progress (now possibly a situational session beside a program's), so `/next`
  reaches the session he is in. A completed run with session 10's interrupts still to come is finished: it holds
  nothing.
  (6) **Review fixes (Opus review, earlier PR 75).** *The cost of the situational exemption, named and softened:* a
  situational session started while a program is mid-session sends newer prompts, so the program's open phase no
  longer takes the next message (`capture.superseded`), and the situational summary's send removes its keyboard;
  under `capture.mode: arm` an untargeted message after that is not saved. This is what keeping situational sessions
  working costs, and it was the behaviour before ONE-PROGRAM too. The engine does not re-send the open
  phase by itself (a send he did not ask for); instead the situational session's summary ends with "‹Title› is still
  open at session ‹s›, phase ‹p›: /start ‹word› sends it again." (`programs._still_open_line`), and `/start` makes
  that phase the newest again; `/abandon` of a situational run says the same. A situational run that expires says
  nothing (no message goes out then). *Closed 2026-10-29:* the re-send stays manual (PHASE-RESEND-MANUAL, at the end of this file). *A refusal for a run
  left past a trimmed definition* keeps the title and the `/start` offer (only "where" drops); it read "It's turned
  off" before. */abandon reaches session 10's interrupts:* `/abandon fix-life` on a finished run with interrupts
  still to come cancels them (as `journal program abandon` and the web's Abandon do); a run whose definition is gone
  is ended without offering a `/start` that cannot work; `/abandon` alone lists such a run too. With both a new run
  of a program and an older finished one still holding interrupts, `/abandon ‹word›` ends the run in progress (the
  one the word names now); a second `/abandon ‹word›` then reaches the interrupts.
- **BACKLOG-BACKFILL — backfill and conversation fixes from the review audit.**
  - **Queued rows:** a backfill bounds the prompt sends it merges in by the latest row time it handled, not the last row's
    (rows go by id; a queued message carries an earlier time).
  - **Other roots:** the conversation writer files a recording or picture on the entry's prompt by the path read through
    `in_root`, as it appended there, and **rewrites that prompt's `entry_path` to the path in this journal**: the
    audio and images steps read `entry_path` as recorded and would otherwise look for the entry under the old root.
    Only the prompt filed on is changed, and only to the file that holds the block. A side effect: the tick's
    annotation step (and the annotation reply to Telegram) reads `entry_path` too, so a relocated entry it skipped
    as missing can now be annotated, once, like any other.
  - **Prune:** `tick.prune` keeps a prompt older than 120 days while it has work queued: a pending transcript (the
    audio step always ends one), or a pending picture description while descriptions are on (the images step runs
    only then; with them off such a record would be kept for ever, so it goes with its date as before). The
    companion switched off (`agent.enabled: false`) does not drop it: that is taken as for a while.
  - **End of words:** a file the engine starts without an annotations section (`_new_file` with `annotate: false`: an auto
    note, a practice that is not annotated) carries a hidden `%% journal:end-of-words %%` line where that section
    would be. His words and the conversation end there, and the annotations and notes are looked for only after it.
    A hidden line rather than marks on every annotations and notes heading: the rituals' entries (and their goldens)
    are unchanged, and only files that lacked any boundary of the engine's gain one. The line counts only as the
    last one with nothing after it but blank lines and then the end of the file or her annotations or notes heading, and her
    annotations and notes are written without any `%% journal … %%` line (`entries._hers`, as the summary's copy
    already was): a copy he pastes moves nothing (unless it is the last line of his words in a file without the
    engine's line: his next reply then goes in above that hidden line, which changes nothing visible), and a reply older code appends after the line (a rollback, or the
    gateway before its restart), or a `## Conversation` it opens there, leaves the file read by the rule without the
    line, as before this package. Open:
    older files and unannotated program sessions (Raised, above).
  - **Steers:** a row Hermes stores as a steer (`display_kind` `steer`: his message folded into her running turn) is
    marked `steer` by the transcript adapter (`Row.meta`, documented in `ports.py`), and the conversation writer does
    not write her held text when one of his steered messages arrives (kept or off the record): her turn's later rows
    decide it, as for any held text. If nothing more of her turn comes, the held text is written at the tick's end
    as before, after his steered message in the file, and always into the entry it was held for (the held text
    records it): a steered message that moves the thread to another entry, or leaves it without one, does not take
    her earlier text with it. A steered message of his (kept or off the record) does not end a thread a prompt send
    left draining either: it joins that thread, with her reply, since her turn is still the one running (before, the
    steer ended it and her reply followed the steer into a new thread; now both stay in the entry of the turn they
    belong to). A steered message that is a journal reply the hook captured still writes the held text first and
    moves the thread, draining or not, as an unsteered one does. Held text records the arm-mode `kept` of its thread
    when held, so a later steer that makes its own note journal material does not make the chat note she held it
    for one; held text saved by older code (no entry recorded) is written before a steer, as it was then. Under arm,
    a steered message the writer files apart from its thread (a /j he asked for, a prompt reply it files where the
    sweep would, a reply to the journal's own words) does not join the draining thread: it ends it and goes its own
    way, as unsteered. A later text of hers that is not saved (after a steered command, say) means the text she held
    was not the reply either: it is dropped.

- **BACKLOG-PRIVACY — the hook's off-the-record records are kept for good.** `conversations._prune` no longer
  ages out `off` (ids the hook took off the record) or `off_threads` (bare `/x` commands the gateway answered, which
  store no row). For a message steered in on the busy path inside a bare-`/x` window they are the only sign it is
  private, and the chat they cover can be read for longer than 400 days: `backfill-conversations --since` takes any
  date and the quote verifier reads the whole chat. The audit's suggestion, refusing an older `--since`, would have
  left the verifier (and a pack with a long `telegram_history.days`) reading those rows as public, so the inputs are
  kept instead, as `send-times.json` keeps the prompt sends. The saved pass (`privacy.private`, `privacy.windows`)
  still ages out at 400 days: `covering` recomputes a reader's own rows from these inputs, except a compaction copy
  whose original is older than the recompute, which is private only by the original's saved id (a limit this
  package leaves as it was: such a copy of a row older than 400 days reads as public to the catch-up, the pack and
  the verifier; the writer skips copies; tracked in #4). Cost: one small entry per off-the-record message in
  `conversations.json`, for good.
- **BACKLOG-PRIVACY — a queued row is private by its own time, and that time is activity of the window.** The
  pass walks rows in stored order; a message queued while she was busy is stored after rows with later times and
  carries the time he sent it. Before, a window that lapsed by the stored-order clock before the queued row was
  reached left the row tested against the open window only, and it was read as public. Now (1) every row's own time
  is tested against the closed windows too (his message, her row, a captionless photo, a copy with no Telegram id);
  (2) the own times of his queued rows count as activity when a window's end is decided (`_late`, used by `lapse`),
  so a row stored before the queued one but sent within `quiet_minutes` of it is inside the window too, and the end
  state the hook reads holds as long. (2) goes past the issue's ask (it named only the closed-window test): without
  it, the window as the docstring defines it ("while the activity keeps going") would still be cut short for rows
  stored between, and those would be public. Both only grow windows and make rows private, never the reverse; an
  in-order row is unaffected. (3) **Judgment call:** a captionless photo inside a window now taints her turn, as a
  private message of his does (the docstring's own rule: "once a private row of his is taken in"). Needed for a
  queued photo stored after the window ended, whose description in her reply would otherwise be public; it applies
  to every such photo, so after a window that ends on a photo with no reply of hers, her reply to his first public
  message is off the record too. A gateway row of the same kinds (a system note inside a window) taints as well; that
  errs toward privacy, as the window extension for those rows already did. Not changed: a bare `/x` that came in
  on the busy path still opens its window at the stored-order clock, not its own time (#5, open: whether Hermes
  can store it after a message he sent later).
- **BACKLOG-PRIVACY — a saved private id is checked against its own row.** The saved pass names rows by id
  and keeps each one's time; `view` no longer merges a saved id for a row it reads under that id at another time
  (a replaced database: rebuilt, restored from an older backup, a new install), so his new public messages no longer
  inherit old private answers. An id the view does not read is kept as it is. The first version of this fix tied
  all the ids to one store-wide anchor (the newest row of the database) and dropped them all when it changed; the
  independent review of earlier PR 77 showed that Hermes deletes rows in normal use (a deleted session, a transcript
  rewritten after a model switch or `/restore`), and that the saved ids are not only a floor: a compaction copy whose
  original is older than a reader's recompute is private only by its original's saved id, so dropping them let the
  outage catch-up read a private turn's copies. Hence the check per row, which needs no new state. Limits, both
  toward privacy: a stale id the view never reads stays saved until it ages out (400 days), and a copy whose
  original's id is such a stale one (a replaced database, the original older than the recompute) reads as private.
  The view cache also keys on the sessions database file's own stamp (CodeRabbit, earlier PR 77): a database replaced at
  the same path can keep the newest id.
- **BACKLOG-PRIVACY — the view cache is keyed on every file the pass reads.** The key adds a stamp (mtime in
  ns, size, inode) of the ledger, `sent.jsonl` and `send-times.json` to `conversations.json`'s: a prompt sent by
  another process closes a bare-`/x` window, and the gateway's view cached before it (up to `CACHE_SECONDS`) took his
  reply right after the prompt off the record. Cost: the gateway's cache is taken again after any ledger write.
- **BACKLOG-PRIVACY — the pack's history limit counts the messages it shows.** `context._his_messages` takes
  the newest `telegram_history.limit` messages after mirrors, off-the-record rows and rows with no words are left
  out, within `days` as before, so a burst of `/x` messages no longer pushes his public ones out of the pack.
- **WEB-COMMAND (2026-10-27) — `/web` answers with the web app's address, and never with a secret.** There was no
  chat command that gave him the web app. `/web` is a plain spec beside the others (`commands.web_spec`, so every
  adapter registers it; name checked free in Hermes' registry and added to `config.RESERVED_COMMANDS`). (1) **One
  builder of the address.** `serve.auth.site` built the site's origin (`https://<serve.host>`, `:<serve.public_port>`
  when it is not 443, else the bind address); it moved, unchanged, to `config.serve_site`, which `auth.site` now
  returns, so `/web` reads the same function without the hook importing `journal.serve` (serve's package imports the
  ledger and telegram; config is already loaded everywhere). (2) **Configured means `serve.host` is set.** With no
  host, `serve_site` falls back to the bind address (`http://127.0.0.1:8790`), which is no address for a phone, so
  `/web` says "The web app isn't set up here: serve.host isn't set, so there's no address to give."; a host that is
  not a bare name (doctor's check, now `config.serve_host_ok`) is not given out either. (3) **Never a pairing link,
  code or token.** The chat's history is not a place for a secret: Tailscale identity is the sign-in, and pairing
  stays a CLI step. The reply adds one line on signing in, chosen from config: "On a device signed in to Tailscale it
  lets you straight in." when `serve.tailscale_users` and `serve.socket` are set, else "A browser that isn't paired
  yet is paired from the server, with `journal serve pair`." It reads no state and spawns nothing. A chat that gates
  commands needs `web` in `user_allowed_commands` (a deploy step).
  (4) **Review fixes (earlier PR 84).** *Not answered on arrival:* answering `/web` in the dispatch hook, as `/program` is,
  would have it answered while she is mid-reply (Opus), but the hook runs before Hermes' command gating
  (`user_allowed_commands`), so anyone in the configured chat could have it (CodeRabbit). It stays on Hermes' own
  command path, gated, at the cost the rituals already carry: sent while she is mid-reply, it reaches her turn as
  the text "/web" (the skill tells her to point to `/web`; she has no address or secret to give).
  *A bare host means bare:* `serve_host_ok` (doctor's check too) also refuses `#`, `?`, `@`, `\` and brackets, so a
  host like `journal.example.org#x` is named by doctor and not given out as an address (CodeRabbit).

- **CHANNELS (2026-10-27) — the journal's chat is a channel on any Hermes platform (the owner asked for a plugin
  that is channel-agnostic, usable on any Hermes channel).** A new setting, `channel: {platform, chat_id, user_ids}`:
  `platform` is a Hermes gateway platform name (`telegram`, `discord`, `slack`, `signal`, `whatsapp`, `matrix`,
  `mattermost` …; Hermes' `gateway/config.py` `Platform`), `chat_id` the chat as Hermes names it (the event's
  `source.chat_id`, `sessions.chat_id`), `user_ids` his own ids on that platform. With no `channel` key, or
  `platform: telegram` and no `chat_id`, the channel is `telegram` and `telegram.chat_id`: today's configuration,
  ledger and state are read as they are, with no migration, and a Telegram install behaves byte for byte as before
  (the tests that pinned it pass unchanged). `Config.platform`, `Config.chat_id` (as before) and `Config.owner_ids`
  carry it; `channel.py` answers the questions about it (`ours`, `same_chat`, `label`). One channel at a time is
  the recommendation built (the options are under *Raised*).
  - **Owners.** With `user_ids` set, a message in the chat from anyone else passes through untouched (nothing
    captured, nothing marked) and the transcript reads only the sessions Hermes stored for those users
    (`sessions.user_id`). Empty, everything in the chat is his, as Telegram's private chat always was; right for a
    direct-message chat, which is what the docs recommend (a shared thread is under *Raised*). `journal doctor` warns
    on a channel other than Telegram with no `user_ids`.
  - **Records keep their platform.** A prompt sent to a channel other than Telegram records `platform` (Telegram's
    records stay as they were: no field means `telegram`), and every comparison of a record's chat with the
    configured one (`capture.match`, `ledger.by_message_id`, the sweep's matches, a later prompt superseding an open
    phase, annotation alignment) compares the platform too (`channel.same_chat`). After a switch, an old prompt is
    neither folded nor replied to through the new platform: it is closed in the ledger as it would have folded, and
    its annotations go to the new chat as a plain message.
  - **The `Channel` port is the seam for sending** (`ports.Channel`, beside `Transcript` and `Companion`):
    `send(chat_id, html, reply_to=, silent=, keyboard=)` → message id, `edit(chat_id, message_id, html)`, and `caps`
    (`edit`, `reply`, `keyboard`, `html`); `ports.Keyboard` is a reply keyboard as rows of button texts (none: remove
    it). `cfg.channel()` picks the adapter as `cfg.transcript()` and `cfg.companion()` do: `telegram.TelegramChannel`
    on Telegram (the Bot API exactly as before: the token, HTML, `reply_parameters`, the reply keyboard, edits);
    `hermes.channel.HermesChannel` on any other platform; with `adapter: none` and no Telegram, `NoChannel`, which
    refuses every send. Every send and edit of the engine goes through it (prompts and phases, folds, annotation
    replies, reflections, the catch-up, program messages, `/program`'s answer, `--notify`), and the callers catch
    `ports.ChannelError` (`telegram.TelegramError` is one).
  - **Other platforms send through Hermes' senders, in Hermes' process, without Hermes' mirror.** Hermes' cross-platform
    send (`tools/send_message_tool.py`, behind `hermes send`, cron and MCP) works without the gateway for bot-token
    platforms and returns the message id, but after every send it mirrors the raw text into the chat's session as an
    *assistant* row (`_mirror_sent_message`; `mirror_to_session`'s role default), which the transcript would read as
    her reply (the conversation writer would save it, beside the journal's own framed user-role mirror), and it reads
    `MEDIA:<path>` in the text as a file to upload (no opener's text may attach a file). So `HermesChannel` runs
    `hermes [-p <profile>] journal deliver` (a command of the plugin's own CLI, so it runs in Hermes' interpreter
    with the profile's credentials loaded as `hermes send` loads them) with `{platform, chat_id, text}` as JSON on
    stdin, and `hermes/deliver.py` resolves the target and the platform's config as `send_message_tool` does and calls
    its router (`_send_to_platform`) itself: no mirror, no media. Every other guard `_handle_send` puts around the
    router is kept, in its order (review): lone surrogates scrubbed, a Slack user target opened as its DM, the relay
    egress authorization (it refuses when it cannot answer), and every error redacted (`_sanitize_error_text`)
    before it reaches the ledger or the log; `HermesChannel` repeats only an exception's class from a run that printed
    no answer. The journal's own mirror (framed, user-role, after the turn lease) then runs as on Telegram. These are
    Hermes internals (`_resolve_tool_target`, `_resolve_platform_config`, `_send_to_platform`,
    `_authorize_relay_target`, `_slack_dm_chat_id`, `_sanitize_error_text`, `_sanitize_surrogates`,
    `hermes_cli.send_cmd._load_hermes_env`, `model_tools._run_async`; read at Hermes `e06df9c`): a missing one is a
    failed send with the reason (the tick alerts after three), never a fallback to the mirroring path or a send
    without the guard. The companion's terminal cannot run `hermes journal deliver` while the guard restricts her
    Hermes CLI (`guard.restrict_hermes_cli`, on by default).
  - **A send that starts a process stays off the gateway's event loop.** Hermes runs a sync hook callback inline on
    its loop, so the answer to `/program` or `/next` through `HermesChannel` (seconds: Hermes' CLI starts) would stall
    every platform. `ports.Channel.blocking` says so (`TelegramChannel` False: one bounded HTTPS call, inline as
    before; `HermesChannel` True), and `inbound` sends such an answer, which nothing waits for, from a daemon thread.
  - **Capabilities degrade, never fail.** Out of process Hermes can send and nothing more, so `HermesChannel.caps` has
    no edit, no reply and no keyboard. *No edit:* a prompt is closed in the ledger when it would have folded
    (`collapsed_at`, so capture's rules are unchanged) and the message stays as sent; a re-send leaves the earlier
    message alone. *No keyboard:* a phase goes without buttons; its text already ends with the hint line, and the
    commands are registered on every platform. *No reply:* an annotation reply and the catch-up go as plain messages
    (their header says what they answer). His own direct reply still counts wherever the platform reports what he
    replied to (`reply_to_message_id`: Discord, Slack, Matrix, Signal, WhatsApp …); otherwise the next-message rule
    threads by time. Hermes splits a long message at the platform's limit (Discord 2,000) and returns the last
    part's id, which the ledger keeps: a direct reply to an earlier part is matched by time, or in the sweep by its
    quote. *Markup:* Telegram gets the composed HTML; another platform `compose.plain(html)`, the same text without
    tags; the questions are then shown in full, so a prompt's hint keeps only "reply to this message anytime".
  - **`/x` and the privacy pass are the same code on every platform.** `inbound.receive`, `inbound.begin_turn` and
    `turncontext.build` ask `channel.ours(cfg, platform, chat_id, user_id)` (a message) or `channel.turn_ours` (a
    turn) where they tested the string `telegram`,
    and the transcript reads the configured platform's sessions (`sessions.source`). A message or a turn on another
    platform, in another chat or from another person is not the journal's: it passes through untouched and nothing
    of it is captured or written; an unknown or empty platform is never the journal's (fails closed). The privacy
    pass, its windows and its failure mode are unchanged; it reads the channel's rows.
  - **A turn is the journal's only in the journal's chat.** `pre_llm_call` gives the platform but not the chat; the
    Hermes hook reads the chat and the sender from Hermes' session context (`gateway.session_context.get_session_env`,
    bound for every gateway turn) into `Turn.chat_id` and `Turn.user_id`. A turn in another chat of the platform (a
    Discord server channel beside the DM) gets no pack, program block or today block, and is neither stamped nor
    marked. Where the adapter cannot name the turn's chat or its sender (no Hermes in the process, or a Hermes that
    binds neither), the platform alone decides, as before CHANNELS: `turn_ours` lets such a turn through even with
    `user_ids` set, so for turns the owner check holds only where Hermes names the sender (every gateway turn at
    `e06df9c`). A message's check (`channel.ours`) is not loosened that way: with `user_ids` set, a message whose
    sender is unnamed is not his.
  - **Model-facing words name the platform.** The opener, reflection and catch-up instructions and the pack's notes
    said "Telegram"; they say the channel's name (`channel.label`: "Telegram" stays, byte for byte), and on another
    platform the pack cites his chat messages as `chat:<time>` (`telegram:<time>` on Telegram); `validate` takes both
    as his chat. Internal names stay (`sources.telegram_history`, a reflection record's `telegram`, the
    `telegram.*` settings).
  - **The hook loads the config for every message now** (only then does it know the journal's platform), so a
    configuration that cannot load is logged once per distinct failure (`runtime.config_for_event`) rather than with
    a traceback per message on every platform; messages pass through uncaptured meanwhile, as before, and doctor
    says why. On Telegram that is one log line where there was one per message.
  - **Elsewhere.** `hermes.failure_deliver` defaults to `<platform>:<chat_id>`; doctor's token row is Telegram's only,
    and a `channel` row says where the journal sends, how and with what capabilities. The privacy view's short cache
    is keyed by the channel too. `capture.match`'s next-message rule considers only prompts made in the configured
    chat (on Telegram, where every record's chat is the configured one, nothing changes; it matters after a switch).
  - **Two edges that move on Telegram, on purpose.** (a) A citation whose source starts `chat` (`chat:`, `chats:`,
    `chatgpt:`) was an unknown source and grounded a claim unchecked; it is now his chat, checked against his
    messages, and a near miss is refused (fail closed): an opener citing one falls back to the plain opener. (b)
    `turncontext` and `begin_turn` check the turn's chat when Hermes' session names it: a Telegram turn in another
    Telegram chat (a group) no longer gets the today block or the pack queued for the journal's chat. An install whose
    Telegram sessions are all one chat sees neither.
  - **Checked.** The whole suite passes, with four test edits that change no assertion about behaviour:
    `test_one_program` reaches `telegram` directly (it went through `tick.telegram`, an import the tick no longer
    needs), `test_programs` reads the keyboard's buttons from `compose.KEYBOARD.rows`, `helpers.add_prompt` stamps the
    platform as `send_prompt` does (a no-op on Telegram), and the fake transcript picks the chat's sessions by the
    channel. `tests/test_channels.py` runs a neutral Discord channel beside Telegram through config,
    identity, inbound, the hook, the transcript (both adapters, a shared server channel), the privacy pass, the
    sweep, the conversation writer, both `Channel` adapters, the deliver command and every degrade. The deliver
    command was also run against Hermes itself (`e06df9c`, its in-tree dependencies, a temporary `HERMES_HOME`, lazy
    installs off, the router stubbed so nothing was sent): an unconfigured Discord and an unknown platform come back
    as Hermes' own errors, and with a token in the environment the target and the platform's config resolve and the
    router receives `Platform.DISCORD`, the chat and the text with a `MEDIA:` tag left as text; nothing was written
    outside the temporary home. Not checked: a real send to Discord (no sends in development).

- **BUILTIN-EDIT (the owner, 2026-10-26) — a built-in is edited in place, with a way back to the default.** The
  owner asked that even built-ins be changed in place, with an option to reset to the default. Before, a built-in
  (practice, program, situational) could only be forked: the web app's "Fork to edit" wrote a copy first, programs and
  situational definitions could not be edited in the app at all, and `PUT` of a built-in was `409 builtin`.
  - **His version lives in `practices_dir`, under the built-in's id.** That was already the override model (a user
    file with a built-in's id replaces it whole, `library.load`), so nothing about resolution changed: the same id
    means the same `/start` word and aliases, the same schedule slots and prompt ids, and no duplicate in the library.
    `practices_dir` rather than `state_dir` because his edit is his data, beside his own practices, written under the
    directory's lock, read by the loader that already re-reads on a change, and visible to a notes app if the
    directory moves into the vault (Decision 3); `state_dir` is the engine's own state. A practice or situational
    definition is `<id>.md`; a program is the directory `<id>/` with every file (made whole under a hidden name, then
    renamed, so the loader never reads a half-copied program). The packaged files under `src/journal/library/` are
    never written; `tests/golden` still freezes them.
  - **The first save is the edit.** The web app's Edit opens the editor on the built-in itself; the first `PUT`
    writes his file (no `mtime`: there is no file of his to have drifted; a stale one is ignored) and nothing exists
    until then, so opening the editor and cancelling leaves no copy. "Turn off" on a built-in is one `PUT`.
    `POST …/fork` and `journal practices fork` stay (for editing by hand), and now copy programs and situational
    definitions too. A built-in practice's `GET` reports the window it folds on (`windows.collapse_hours`, as
    `library.fork` already wrote into a fork), so an edit saved unchanged does not move the window to the file's 6.
  - **Reset to default** is `DELETE` (the web app asks once, in place), `journal practices reset <id>`, or deleting
    the file. It removes his file (a program: its `program.md` and the session files that are the shipped program's
    or that his `sessions:` lists, then its folders only when nothing else of his is in them: a session he is
    drafting stays) and the record below. Only a file that is his edit of that built-in counts: one at `<id>.md` or
    `<id>/` that names another id (a fork he renamed by hand) is a definition of its own and is never touched.
  - **When a later release changes the shipped built-in, his version is kept, and the change is said.**
    `practices_dir/.library`, the state file of the directory's lock (hidden: the loader, the event stream and a
    notes app skip it), keeps under `defaults.<id>` the shipped files his edit began from and their fingerprint, so
    `library.edit_status` can say "the default has changed since you edited it" (the Library card's badge, the
    detail's Edited panel, `journal practices list|show`) and `library.default_diff` can show what changed in the
    default since (base → shipped now) and the default against his version (`GET /library/{id}/default`, the web
    app's default page, `journal practices diff <id>`). Nothing is merged for him: a release never rewrites his
    file, and Reset takes the new default. Kept whole rather than as a hash so the "what changed" diff is possible.
    An edit made before this record existed (a fork, a hand-made file) or a damaged record reads as "not known",
    never as "changed"; the record of an edit he deleted by hand is dropped by the next write from the app or the
    CLI (every writer prunes under the lock), so until then a new hand-made edit of that id is read against it. Considered and not done: a three-way merge offered as a suggestion (it would write into his
    file on a guess), and a hash only (it could say "changed" but not show what).
  - **A program edited while a run of it is in progress keeps its structure; words may change.** A save or a reset
    whose definition would add, remove, reorder or retype a session or a phase, or move a question id
    (`programdefs.shape`), while a run of that program is active or paused (or completed with session 10's
    interrupts still to come: they are keyed by session and phase), is refused (`library.run_conflict`, checked
    again under the directory's lock by `save_draft` and `reset`, which raise `RunInProgress`: `409 active-run` from
    serve with the run ids, a non-zero exit from `journal practices reset`, a problem in `?validate=1`) until the
    run ends. A program save also re-checks, under the lock, that its other files are the ones the draft was
    checked against (`409 mtime` otherwise). A run that starts in the instant between is not excluded (runs are
    started under the tick's lock, not this one). A program of his own that does not load while a run of it is in
    progress cannot be saved from the app (nothing says which structure the run was keyed by): he mends its files by
    hand, or abandons the run. The run's state and his entries are keyed by session and phase numbers, and his
    answers are matched to questions by id, so a structural change mid-run would put his words under another
    question; a change of words (a question's text, an intro, a transition, a summary's prose) is safe and applies
    from the next send, while what was already sent is in his entries as sent (SENT-AS-SENT). This is the rule
    PRACTICES.md §7 already wrote. *Alternatives weighed:* (a) a run keeps a snapshot of the definition it started
    with, edits applying from the next run: immune even to a release's change, but it threads a snapshot through
    every reader of a run's program (about 20 call sites in `programs.py`, `standing.py`, `programview.py` and serve),
    adds a migration for runs started before it, and puts new code on the tick's and the hook's hot path of a run in
    progress; and a typo fixed in session 7 during a ten-session run would not reach that run. (b) Sessions not yet started take the edit: the same
    snapshot cost per session, and a change to the session list still has to be refused. The guard is at the
    writers, not in `library.problems`: **known, not taken:** a file edited by hand mid-run is not stopped (as
    before), and a completed run whose insights are compiled again later reads the definition as it is then.
  - **Faces.** Web: Edit on every definition; an edited built-in's Edited panel (in force or not, default changed,
    View the default / See what changed, Reset to default); `/library/<id>/default`; programs and situational
    definitions edited as their files, one at a time, raw (FRONTEND.md §1.5's form for `program.md` is not built).
    CLI: `journal practices fork|reset|diff <id>` (the same parser serves `hermes journal practices`). MCP exposes
    no library writes (`practice_list` is read-only and still reports `source`), so nothing changed there. The chat
    (Telegram, the Hermes commands, the companion's tools) edits nothing and was left as it was: the brief allowed at
    most a mention that a built-in is edited, and none was needed.
  - **Names.** The API keeps `source: fork` (`builtin | user | fork`, API.md, the CLI's `--json`); the web app and the
    CLI's table say "edited". Changing the API value would break a client for a word.
  - **Existing tests changed on purpose:** `test_serve_writes` `test_a_built_in_is_409_until_it_is_forked` became
    `test_a_built_in_is_edited_in_place_and_reset_to_the_default` (the rule it pinned is the one the owner reversed);
    `test_library` `test_fork_copies_the_built_in_once` expects `.library` beside the copy; `test_cli` reads "edited"
    in the list and the longer list of what can be forked; the web tests "offers to fork a built-in", "does not offer
    to edit a program here", "forks a built-in before turning it off" and "resets a fork" became their in-place
    counterparts.
- **SCRUB-PERSONAL — the repo holds nothing specific to a deployment (the owner, 2026-10-28, when the repo went
  public).** Everything specific to the person, the companion's deployment and its host lives on that host, outside
  the repo; the published tree is generic.
  - **Overlays and runbooks.** The deployment overlay and the one-time cutover runbook left the repo;
    `deploy/example-overlay.json` has the overlay's shape with placeholder values, and `tests/test_serve.py`'s unit
    tests render it (the example unit is unchanged). README's section on one deployment became a short note on
    overlays. `docs/DEPLOY-FRONTEND.md`, a runbook for one host's network, became a generic guide to a private name.
    `DEPLOY.md` keeps every package's section (side, restart, first checks, rollback) with placeholders; a
    deployment's receipts (its paths, hosts and live checks) stay in its private notes, and later sections are
    written the same way.
  - **Words.** Dated attributions say "the owner"; his chat messages are paraphrased as the requirement they set,
    not quoted. Fixtures use invented names (`PERSON` = Theo / Iris / 🌻 beside `NEUTRAL` = Sam / Ada), ids, places
    (Hillside; Chicago for the travel and daylight-saving tests) and sample text; Asia/Kolkata stays the DST-free
    fixture zone, since many tests rest on its fixed +05:30 offset.
  - **Code.** The predecessor plugin that doctor warns about was one deployment's name in code; it is now
    `hermes.legacy_plugins` (default `[]`): doctor fails exactly as before for a plugin listed there.
  - **The guard.** `tools/check_private.py` greps the tracked tree for regex terms kept outside the repo
    (`$JOURNAL_PRIVATE_TERMS`, default `~/.config/journal/private/terms.txt`) and exits 1 on a hit; CI has no list
    and passes. AGENTS.md asks for it before every push.
  - **Left on purpose:** the GitHub slug (install commands need it); the source adapters (tududi, chat-scrobbler,
    listenbrainz, storyteller, audiobookshelf, grimmory) as optional features; the `brain:` citation kind (a code
    name; renaming it is a migration); the built-in practices' default times; `his`/`her` in the entry keys and the
    API's voices (a format, not a person); Obsidian as the file format the entries follow; Hermes, Telegram and
    Discord as platforms; the fixtures' Asia/Kolkata zone with its `IST` abbreviation, and Kochi (Kerala) as the
    geocoding example that matches it in tests, the web tests and `tools/serve_fixture.py`. Commit hashes cited in
    these docs are history: after a history rewrite they no longer resolve.
  - **Open:** the source adapters and `brain:` (top of this file).
- **CHAT-EDITING (the owner, 2026-10-29) — no editing from chat surfaces (Telegram, Discord).** Forms stay on the web
  app and the CLI; `/web` links there.
- **PHASE-RESEND-MANUAL (the owner, 2026-10-29) — a program's interrupted phase is not resent on its own.** After a
  situational session interrupts a program's open phase, the program does not resend that phase by itself;
  `/start <word>` brings it back. Manual by design. Closes the open point in ONE-PROGRAM-RUN, review fixes (6) ("whether
  the engine should re-send it on its own").
- **FAVICON (2026-11-04) — the tab has its own mark.** The page mark (`mark.svg`) shrunk to 16 px loses its rule, lines
  and ring, so the favicon is drawn for that size (`public/icons/favicon.svg`, with `favicon-32.png` for a browser without
  SVG favicons): a `j` in his ink whose dot is the postmark ring in her default ink, on the paper. Its colours are fixed,
  on an opaque tile, so it reads on light and dark tabs with no style in the SVG. The installed app's icons and `Mark` in
  `icons.tsx` stay the page; **open:** whether they follow it belongs to the WEB-UX identity pass.
- **X-SCOPE (the owner, 2026-11-09) — `/x` keeps a message out of the journal, not out of the agent.** An audit of
  the live chat found an off-the-record turn in which the companion wrote to her own memory and to a task inbox:
  the tool guard refuses only the journal's writes (`journal_add_note`, notebook writes, `journal_set_location`).
  Asked whether `/x` should mean "not stored anywhere" (refuse every write tool in the turn, so "/x remind me to…"
  stops working) or "not in the journal", the owner chose the journal. README's guarantee now says so: nothing marked
  `/x` is saved in the journal, read back into the journal's context or quoted; tools that are not the journal's are
  not refused, and a connected source does not know where its data came from: with `sources.tududi` on, a task
  made from an `/x` turn can come back through the context pack (and an opener written from it), the Today
  block, `today-cache.json` and the web app. The guarantee is about what the journal captures, not about
  what may re-enter as source data. Consequence: her memory may hold what was said off
  the record (Hermes writes it from her memory tool and from its own background review), and that memory is not
  the journal's to filter. See X-MEMORY, decided below.
- **NOTEBOOK-NEWEST (2026-11-09) — the notebook block shows due items, then the newest; a repeated item is not added.**
  `notebook.render` took the first `INJECT` (15) items by age, so at the cap (`MAX_OPEN`, 40) the companion saw the
  oldest, which are also the next to be pruned, and none of the recent notes, reminders the owner asked for among
  them. Now: items whose `bring_up_after` has come (oldest due first), then the rest newest first; the "(+N more)"
  tail stays. `notebook.add` compares an item's text, case folded, whitespace collapsed and trailing punctuation
  stripped, with the open items', and a match adds nothing: the open item comes back marked `duplicate`, the tool
  result says so, and the annotation and reflection passes log the repeat and count only what they added. A repeat
  raises the open item again: `touched_at` becomes now (the stale sweep and the cap prune count from the repeat, as
  they did when a repeat was a new item), a `bring_up_after` given replaces its date (the latest ask wins, earlier or
  later; the tool result says `date_changed`), and a `source` given replaces its source. The comparison also applies
  NFKC, makes curly quotes straight and drops a leading list marker; a text that compares as empty matches nothing.
  **Not done, on purpose:**
  notebook items are still not fed into the annotation or reflection prompts (a separate privacy decision).
- **OPEN-CORE (2026-11-09) — slot states, slot resolution, the engine's write of his words, attach-only delivery and
  `channel.platform: none`** (docs/OPEN-PROMPTS.md, package 1; issue #17). What the package built, and what it
  decided where the doc left room:
  - **One module, `slots.py`.** `slots.day` gives every slot of a date in its state (upcoming, due, open, answered,
    missed) from the schedule and the ledger; `slots.resolve(cfg, practice, at, *, now, data, delivery)` is the four
    steps of the doc; `slots.history` serves the web history. **A slot's window before anything was delivered** is
    the one a delivery at the slot's time would have had: the practice's `collapse_hours`, else
    `windows.collapse_hours` (not `grace_hours`, which stays the tick's sending window only). So a slot never sent on
    a chat install reads *due* for that window, then *missed*.
  - **`windows.day_ends_at`** (default `04:00`) is the doc's `day_ends_at`, under `windows` beside the other times; an
    unusable value is 04:00 and doctor names it.
  - **Step 4, "slot 1's id when the practice has no schedule"** is read as *when no slot of the practice falls on that
    day*: `/start weekly` on a Wednesday is still `<date>-weekly` (the goldens freeze exactly that send, and a weekday
    slot's id is never used on another day), and the next free number after the scheduled slots otherwise. A number
    is free when neither a ledger record nor an entry file has it (a record pruned after 120 days leaves its file).
  - **A deliberate delivery uses `resolve` with `delivery=True`**: `at` is now, so the "sent at or before `at`" check
    is left out (it is true by construction, and a check against a send time from another clock would turn a re-send
    into an extra entry). `scheduled` on a deliberate send's record is still the moment it was asked for, as before.
  - **`actions.answer` / `actions.note`** hold the three refusals (`Refused.code`: `off-the-record`, `reserved-line`,
    `placeholder`, plus `empty`, `not-a-practice` and `bad-time`: a time with no offset, or more than five
    minutes ahead of the server's clock, as `serve/writes._at` refuses; no past limit here, since words before the
    previous journal day make an extra entry and fill no old slot), take the ledger lock once for the record and the capture, and
    write through `capture._web_record` (the web app's path), so rule, source and via are the face's (`web`, `cli`,
    `mcp`). A face-made record: `message_id: None`, `sent_at` and `opened_at` the time of his words,
    `opened_at_local`, `opened_via`, the plain opener (`opener_source: plain:<face>`), the question snapshot and the
    practice's record fields. Its entry header reads `_Written 05:40 IST in the web app · opener: plain:web_`. The
    faces still call `capture.capture_web` until OPEN-FACES moves them; nothing here is reachable from a face yet.
  - **Attach-only delivery** happens only in the race of rule 3 (a scheduled send that goes out after he answered on
    a face): the record keeps its fields and gains `message_id`, `sent_at`, `sent_at_local`, `chat_id`, `platform`,
    `sent_opener` (and `sent_opener_source`), `sent_html`, `sent_plain_text` and `needs_edit`. The issue's
    "deliberate send: the record's own opener, failure not alerting" has no path of its own: `resolve` never gives a
    deliberate send an answered record, and **a deliberate send resolves again** under the ledger lock once its
    opener is built if he answered its slot meanwhile, on a face or in the chat (`tick._resolve_again`; review
    rounds 1 and 2), so it goes to the next slot that fits or an extra entry rather than attaching to his record or
    re-sending a prompt he has just answered (on `main`, `/start` always re-sent). It can attach only in the instant between that check and the send,
    as a scheduled send can. What remains of the issue's wording: **a failed send onto a record that has captures
    counts no attempt and raises no alert** (it is logged): nothing is owed.
  - **The web app as built reads four states** (`web/src/types.ts`), so `GET /today` serves a *due* row as
    *upcoming* (with its `at`, and Send now) until OPEN-FACES teaches the PWA *due*; `today.collect`, the block and
    MCP's today text have *due*. A row now also appears for a past slot with no record (*missed*, or *due*), where it
    was absent before; `tests/fixtures/api/today.json` changes by that row.
  - **The web history (`week_strip`, `insights/weeks`) counts slots** (`slots.history`): a slot delivered to the chat
    or answered on any face, as before plus the face. A slot with neither counts (as missed, or waiting while due)
    **only on a no-chat install**, where the due slot is the prompt; on a chat install a slot the chat never got (the
    tick was down) was never before him and stays out of his history, as it always did (the doc's map says "slot
    states" here; this keeps the chat install's history as the tests pin it, and is the same line `standing` draws:
    slots he saw). A derived slot counts only from its practice's first record in the ledger on, so a newly added
    practice, or the days before the ledger kept anything, read as nothing rather than as a row of misses; a no-chat
    install's history therefore starts at his first answer of each practice.
  - **`standing.unanswered`** counts delivered prompts and face-made records (`opened_via`); a backfilled record and
    a failed send's record are not counted (as before). `her_messages` stays delivered-only.
  - **`channel.platform: none`** is `Config.has_channel` false: `send_due` returns before writing anything (a
    `journal send` logs one line, exit 0), and annotation replies, reflection sends, program summaries and their
    retries, program notes and `cli._notify` attempt nothing; status shows no *undelivered* or reply rows; doctor's
    channel row is ok. `Config.channel()` with `none` is `NoChannel` (a send that slipped through fails loudly).
    **Left open** (decided since: *Owner's decisions 2026-11-09*, 3, below): an annotation or reflection written
    while there was no chat stays unsent; if a chat is configured later, the tick sends the backlog (annotation
    replies and reflections have no age limit).
  - **Rules 9 and 10 key on a face's `via`** (`capture.by_face`: `web`, `cli`, `mcp`), not on a missing
    `platform_message_id` (rule 9's parenthesis) or on any `via` (rule 10's "Fix"): chat captures without a message
    id exist (a gateway event with none, the conversation writer's notes) and so do the sweep's and the writer's own
    `via`s, and those keep reading as before (review round 1). Face captures get no alignment text and are not legacy
    chat captures, which is what the doc's two rules are for.
  - **Engine alone:** `agent.is_failure_text` holds Hermes' failure copy itself (the adapter re-exports it), and
    `status.serve_rows` answers one row when `serve/` is not installed; a test runs `today`, `status`, `doctor` and
    `tick` from a copy of the package without `hermes/`, `serve/` and `mcp/`.
  - **Built against the doc as merged (#16, `c7ab632`).** Step 3 of `resolve` also takes a later slot whose only
    record is a failed send's (no delivery, no captures), and `actions.answer` fills that record in; choosing a
    practice again after an answer fills the next slot that fits (a 09:30 answer, then `/start water` or words at
    10:00, take the unrecorded 15:00 slot, and the tick skips its send) before any extra entry.
  - **"A second write staying with its slot on a multi-slot practice"** (the doc's test list) is read through its
    paragraph *Adding more words to an entry already written goes through that entry*: more words for a slot already
    answered go through the entry (the web app's `POST …/blocks` today, `journal write --entry` in OPEN-FACES), and
    `actions.answer`, which is "choosing the practice", fills the next slot that fits. So OPEN-CORE has no entry-level
    write in `actions`; the two sentences of the doc only agree read this way.
  - **Tests changed.** `tests/test_serve.py`'s `GET /today` equality maps a *due* row to *upcoming* before comparing
    with `today.collect` (the served mapping above), and `tests/fixtures/api/today.json` gains the 06:00 morning row,
    *due* at 09:12 and served *upcoming*. `tests/fixtures/today.json` (the block's fixture) does not change, unlike
    the doc's test list expects: its fixed day has neither a due slot nor a face answer, and the new lines are pinned
    in `tests/test_open_readers.py`. No other existing test changed: the pre-send check holds the opener's pack back
    through a context variable in `tick` rather than a new `_opener` parameter, so the tests that stand in for
    `_opener` with its five-argument signature keep working.
  - **Left for OPEN-PROGRAMS:** with `channel.platform: none`, a program phase (`programs._send_phase`) and an
    interrupt still go to the channel, which refuses them, so they count and alert as before. The doc puts phases
    and interrupts with no chat in package 4. Until then a no-chat install should not start a program run: its
    first phase would fail and alert as on any install whose channel refuses a send.
  - **Review round 1** (an independent Opus pass over the branch): no blocker, no privacy leak. Fixed, each in its
    own commit naming it: slots before `day_ends_at` resolved by calendar date (major); an extra entry taking another
    practice's id; a deliberate send attaching when he answered during its opener; the engine-only test not
    exercising `agent.is_failure_text`; the no-chat tests passing with the guards off; rules 9 and 10 catching chat
    captures; `actions` accepting a naive or future time; docs overstating rule 6. **Declined, left open for the
    owner** (decided since: *Owner's decisions 2026-11-09*, 1, below): in the small hours the journal day sends practices back to yesterday, also a morning practice: at 03:30
    words for *morning* go to yesterday's missed morning (step 2), and `/start morning` re-sends yesterday's
    delivered morning while today's 06:00 still goes out (on `main` it delivered today's). That is the doc's rule as
    written (steps 2–4 on the journal day; `/start` through `resolve`); a practice-level "my day starts here" would
    be a doc change, not this package's. Nits declined: on a no-chat install `status` still says reflections are
    "written, not sent" (true, and harmless); `failure_target` reads `none:<id>` when a chat id is set beside
    platform `none` (nothing is sent to it); a deliberate re-send of yesterday's slot carries today's date in its
    header, as a re-send always did.
  - **Review round 2** (a second independent Opus pass): no blocker, no privacy leak, the round-1 fixes hold. Fixed:
    a deliberate send answered *in the chat* during its opener re-sent onto that prompt (now it resolves again, as for
    a face); `her_messages` after a lost race named the face's plain opener instead of the one the chat message has;
    `capture.by_face` raised on a damaged `via`; a slot was put on a journal day by its delivery time, so a late tick
    could move it (now by its scheduled time); the today block called a slot the chat never got "missed" with no
    word that it was never sent (now `<id> at HH:MM, not sent to the chat (missed)`); DEPLOY's first check named a
    log line an answered slot does not write. **Left open for the owner** (decided since: *Owner's decisions 2026-11-09*, 2, below: as built): a practice scheduled between midnight and
    `day_ends_at` (say *night* at 00:30) done in the daytime fills *tonight's* slot, whose id and entry are dated
    tomorrow (`2026-10-16-night` on the 15th), and the tick then skips that send; on `main` a `/start night` at 09:00
    re-sent the 15th's. This is the doc's journal day applied as written (an evening chosen at 15:00 fills tonight's
    evening), and `tests/test_open_slots.py` pins it; none of the built-ins is scheduled before 04:00. Today's rows
    stay by calendar date, so that 15th row reads missed while the words wait in the 16th's slot. If the owner wants
    such a practice's daytime words in last night's slot instead, step 2 would also take the missed slots of `at`'s
    calendar date: a doc change.
- **OPEN-PROGRAMS (2026-11-09) — programs and interrupts with no chat** (docs/OPEN-PROMPTS.md, package 4 and its
  constraints; issue #20; stacked on OPEN-CORE). What the package built, and what it decided where the doc left room:
  - **A phase is opened, then delivered.** `_send_phase` is now `_build` (the record and its messages; a reflect
    phase's construction and a bridge are asked for here, in the tick or a spawned `journal program …`, never in
    serve), `_open` (the ledger record with `message_id: None`, `sent_at` the moment it became current, `phase_open`
    and an open span; the run's phase gets `prompt_id` and `opened_at`; the run's other phases close) and `_deliver`
    (the old send, through `tick.send_prompt`). `send_due` means "owed a delivery": `_arrive` still sets it (so a
    transition that dies before opening is picked up by the step, as `test_restart_mid_transition…` pins) and `_open`
    sets it to `Config.has_channel`. `programs.phase_opened(ph)` is the one reader of what that means: a prompt and
    `opened_at`, or (a run from before this package) a prompt and no send owed. Opening writes nothing to `sent.jsonl`,
    `send-times.json` or the thread stamps and mirrors nothing, so it is never a chat boundary; everything that reads
    the chat still requires `message_id`. A record the chat already has (a `/back`, `/start` taking the phase up
    again) keeps its message and send times when opened; the re-send that follows brings the new text, as before.
  - **The `/x` hold covers the delivery only**, as the doc asks; two readings of it. *The settle*: a settle on an
    answer made on a face (`capture.by_face` of the newest capture) no longer asks `_off_the_record`; a settle on an
    answer in the chat still waits for the window (`test_programs_review`'s `test_a_settle_waits…` pins that, and
    keeps the chat as it was: the phase he is answering there stays the open one in the chat until the window closes).
    On a face's answer the next phase is opened at once and its delivery is held. *The engine's notes from a settle* (a schedule phase's "interrupts timed" and "send a
    day and time") are held back too (`_say(auto=True)`); one held back is not said later (the schedule is in the run,
    `journal program status` and the web app). A phase opened inside a window still has its reflect construction built
    (the old code skipped that model call while held); a delivery that waited builds the phase again, as the old
    owed send did.
  - **Nothing owed for what he has answered.** An automatic delivery (the tick's step, a settle) of a phase answered
    since it was opened is not made (`send_due` cleared, logged); an interrupt answered on a face before its
    delivery is not sent (item `answered`). His own `/next` or `/skip` in the chat on a phase that is current,
    unanswered and owed to the chat still delivers it rather than moving on (`test_an_owed_send_that_keeps_failing…`
    pins that); given on a face, or on a no-chat install where nothing is ever owed, Next moves on (review round 1). A delivery given up on (`SEND_ATTEMPTS`, alerted once)
    is not tried again by the step, as before, and the phase still settles on a face's answer.
  - **Interrupts open at their time on every install** (`_open_interrupts`, from `send_interrupts`): each due one,
    the older ones a late tick records as missed included, gets its ledger record with no `message_id`. With no chat
    its item reads `open` and nothing is attempted; with one it stays `pending` until delivered (`sent`), answered on
    a face (`answered`) or missed, and the `/x` hold, the grace window and the alerts are as before. The insights
    document reads his words for an interrupt that is `sent`, `open` or `answered`.
  - **The web app.** `POST /entries/{stem}/blocks` takes `interrupt: N` (instead of `phase`) for an interrupt that
    has opened: any age, any run status but a cancelled item, nothing moves on (no `advance`), `409
    interrupt-not-open` otherwise; the refusals are `_Words`' as for every block. `GET /runs/{id}`'s `delivered` now
    means "current for this visit" (the PWA as built shows the answer box on it, as OPEN-CORE served *due* as
    *upcoming* to the same PWA), and a new `in_chat` says whether the chat has it. Serve still reads no chat and calls
    no model: a phase's construction is made by the spawned child, and the route walk and a new test run an interrupt
    answer with `sqlite3.connect` and `privacy.view` failing.
  - **Where the issue and the doc differ** (the doc wins): the issue lists `journal write` on the CLI for
    interrupts; the doc's table says phases and interrupts on the CLI and MCP come later, and `journal write` is
    OPEN-FACES's (not built yet). So the faces here are the web app's API; **follow-up for OPEN-FACES**: `journal
    write` (and MCP, if it takes program answers) answers the open phase or an opened interrupt through
    `capture.add_web_block(phase_prompt=|interrupt_prompt=)` behind `actions.refuse`, and the PWA gets a control for
    an interrupt (a web change, so a CI build of `static/`; the API is ready; the owner's decision 6, 2026-11-09: a
    small separate package after #28 and #29 merge). **Follow-up for OPEN-PUSH** (not
    landed): push a phase made current with no delivery and an interrupt that opens, under `push.when` and rule 12
    (no ledger write, never a boundary).
  - **Tests changed.** `tests/test_serve_programs.py`'s `test_a_phase_that_is_owed_a_send_is_not_open` now also
    takes the phase's `opened_at` away: a phase owed only its delivery is open (the issue's "`_phase_target` stops
    reading `send_due` as not delivered"), one a transition has not yet made current is not.
    `tests/fixtures/api/run-one.json` gains `in_chat`; `tests/test_serve_privacy.py` gains an interrupt sample. No
    golden changes. New: `tests/test_open_programs.py` (the ten sessions from the web app alone with no chat, extending
    `test_ten_sessions_with_no_model`; phases and interrupts with no chat; the hold on a chat install; the web
    routes and their refusals).
  - **Rollback** (DEPLOY.md): old code reads an opened, undelivered phase with no send owed (no chat) as delivered and
    never sends it; `journal program start <id>` sends the open phase again. Old code reads an interrupt item `open`
    or `answered` as not pending and never sends it.
  - **Review round 1** (an independent Opus pass, read-only, with probes in temporary copies): no blocker, no leak of
    words said off the record; opening a phase or an interrupt is never a chat boundary. Fixed, each test-first:
    (major) Next or Skip in the web app on a phase whose chat send was held sent it and ended his `/x` window: the web
    app's `journal program …` now runs `programs.on_a_face()` (inferred from a missing `--notify` in round 1, made an
    explicit `--face` in round 2), so the chat send it causes is held as an automatic one is, and Next or Skip there
    moves on from a phase still owed to the chat (in the chat, `/next` still delivers what was owed);
    a session finished on a face or by a settle inside a window held its summary in no way (now held, uncounted, and
    sent by the step once the window closes); a phase whose message the chat already had (`/back`, `/start`) took his
    next chat message again before it was re-sent (now `face_open`: current on the faces only until the re-send, as
    before this package); a delivery that waited rebuilt a reflect phase and sent a different construction from the
    one the web app showed (now the record keeps `construction` and `bridge`, reused without a model call); a phase
    owed when the chat was set to `none` kept being attempted (nothing is owed with no chat); a web answer to an
    interrupt `missed` in the chat was left out of the insights, and one answered on the web was cancelled by an
    abandon (now `answered`); a second confirmation could reuse an opened interrupt's id (`_batch`). Nits fixed: the
    docstrings of `serve/api._open_phase`, `serve/writes._phase_target`, `capture.open_phase`, DEPLOY's rollback
    wording, `describe`'s line. **Kept:** `_answered_this_visit` counts any capture since the phase was opened, a
    direct reply to an older message of it included (the reviewer suggested faces only): a reply in the chat is an
    answer to the phase, and re-sending a phase he has just answered is what the rule avoids.
  - **Review round 2** (a second independent Opus pass): no blocker, no leak; the round-1 fixes hold for their cases.
    Fixed, test-first: (major) inferring a face from a missing `--notify` made a shell's `journal program next` move
    past a phase he never saw, and the settle the chat's hook spawns ran as a face: serve now passes `--face` on
    `start`, `next`, `skip`, `back` and `resume`, and only that flag makes a face (the serve spawn-argument tests in
    `test_serve_programs.py` and `test_one_program.py` gain it); a phase left behind kept its failed attempts, so it
    stayed in `status`'s undelivered rows and a later visit read as given up (`_left` drops them when the run moves
    off a phase the chat never got); a reopened phase showed the old text on the web while the chat got the new
    (`phase_text` and the intro are kept per visit); summaries of sessions done with no chat went out in a burst when
    a chat was set (`summary_unsent: no chat`); an answer showed under an earlier confirmation's interrupt of the same
    number; a second confirmation dropped an interrupt answered on a face (it reconciles first); a first phase whose
    send waited lost the program's intro. **Left open, for the owner** (decided since: *Owner's decisions 2026-11-09*, 5,
    below: as built): when a chat is set on an install that ran a program with none, the phase that is current is not sent by itself (nothing was owed when it opened): `/start
    <program>` sends it, and until then the chat takes nothing for it (README *No chat* says so). A summary held by a
    window is not sent if the run is abandoned before the window closes (as a summary whose sends failed). On a chat
    install an interrupt opened while its send is held still reads `pending`, so the PWA lists it as still to come.
- **OPEN-FACES (2026-11-09) — a practice done and answered on the web app, the CLI and MCP** (docs/OPEN-PROMPTS.md,
  package 2; issue #18; stacked on OPEN-CORE). What the package built, and what it decided where the doc or the issue
  left room:
  - **Opening is a view: `actions.view`.** One function gives what *Write now*, `journal open <id>` and MCP's
    `journal_start` show: the practice's title, `prompt` in the entry document's shape (the plain opener and every
    question), and the slot words written now would fill (`slots.resolve` on a snapshot: `slot` with its step, and
    `fills`, the same in words: "Fills the 23:00 slot early; it will not be sent."). Nothing is written. **Where the
    slot is a prompt the chat already has** (step 1 open, or step 2 a delivered miss), the view shows that prompt as
    it was sent (`capture.stored_opener`, its question snapshot, `asked`) rather than the plain opener: his words will
    answer that message, and showing him different words would be wrong. The doc's "the practice's plain opener" is
    read as the opener of a slot nothing was delivered for. The slot a view names can change before he saves (a tick
    sends meanwhile); the save resolves again under the lock, and `journal write` repeats the view's line only when
    the slot it filled is the one named.
  - **The answer route is `POST /entries`.** The issue's "an answer route over `actions.answer` (practice, text, at,
    client_id, media as `POST /entries` has)" is read as `POST /entries` with `practice` becoming that route, not a
    second write route beside it: the body is the same, the PWA's Reply already posts there, and two routes for one
    act would be two places for the refusals and the upload handling to drift. With `practice` it is
    `actions.answer` (never a `/j` note: Decision D), without one (or `j`, `note`) `actions.note`. The response adds
    `slot` (the record's id), not the step: a retry is answered from the ledger, which does not keep the step. The
    new route is the view, `GET /library/{id}/open` (a sample in `test_serve_privacy.py`).
  - **A practice turned off is refused** by `actions` (`Refused.code` `disabled`; serve `409 disabled`, the CLI exit
    2, an MCP refusal), as `/start` and `journal send` refuse it. The doc's "a practice can be done at any time" says
    nothing about one he switched off; refusing matches the chat, and a practice turned on again takes words at once.
    **Reversed by the owner** (*Owner's decisions 2026-11-09*, 4, below): `enabled: false` is "not scheduled" only.
  - **More words for an entry: `actions.add`** (`journal write --entry <stem>`), the doc's *Adding more words to an
    entry already written goes through that entry*: the three refusals, only an entry the engine wrote
    (`entries.engine_file`, moved there from `serve/document.py` so the CLI has it without `serve/`), not a program
    session's (its answers belong to a phase: OPEN-PROGRAMS), and not dated before the entry's day; it writes through
    `capture.add_web_block`, which now takes the face's `via`. The web app's *Add* (`POST …/blocks`) stays on
    `add_web_block` directly, since it carries the program-phase rules; its refusals are `actions.refuse` now.
  - **One set of refusals.** `serve/writes._his_words` and MCP's checks (for `journal_add_note` too) call
    `actions.refuse` instead of holding copies (rule 7): the codes are the same (`off-the-record`, `reserved-line`,
    `placeholder`), the words are `actions`' (the web adds that what he typed is still in the browser). `actions`
    answers a repeated `client_id` before its empty check, so a retry whose upload the first request consumed is the
    first result, as `POST /entries` always answered it.
  - **The web app.** *Write now* on every Today card, whatever the state (the doc's table and the issue: answered
    starts the next slot that fits or an extra entry, the server says which), replacing *Reply*: both were the same
    act, and the card shows the prompt the chat has above it already. It fetches the view only when he opens it, and
    shows the view's prompt only when the card has none. *Send now* is called **Send to chat**, the doc's name, on
    Today and in the Library: beside *Write now*, "Send now" read as the same thing. The Library gains a *Write now*
    link (`/today?write=<id>`), so a practice with no slot today can be done too. **`/today`** is Today's second path
    (the doc's link, which a push notification will carry in OPEN-PUSH); `?write=<id>` opens that practice's first
    row still to answer, else its first row, else the practice alone. The PWA reads the fifth state, `due` ("due since
    09:00"), so `GET /today` serves it as `collect` has it.
  - **The CLI.** `journal write` takes its words from stdin when stdin is not a terminal or `-` is given, else from
    `$VISUAL` / `$EDITOR` (else `vi`) on a temporary file, as git commit asks for a message, with **git's scissors
    line** (`# ---- >8 ----`) above the practice shown as a template: everything from it down is left out and nothing
    else is, so a line of his starting with `#` (a Markdown heading) is kept, which git's comment stripping would
    lose. Empty words or an editor that fails save nothing (exit 1); refusals exit 1; an argument the journal cannot
    use (an unknown practice, a bad `--at`, an id with `--entry`, an unknown entry) exits 2. `--at` takes an ISO time
    and, unlike the web's API, also one without an offset or a bare `HH:MM` (the latest such time not more than five
    minutes ahead: at 00:30, `23:30` is last night's), both read in the journal's time
    zone (a person typing at a terminal); there is no 31-day limit here (serve keeps its own): words before the
    previous journal day make an extra entry and fill no old slot (OPEN-CORE). `hermes journal` does not gain `open`
    and `write` (it mirrors the chat-side subset); `journal` has them.
  - **MCP.** `journal_start` returns the view plus a `next` line naming `journal_save`, spawns nothing, and is
    annotated read-only (choice C). So the hold inside a bare-`/x` window it had (a spawned `journal send
    --hold-off-record`) has nothing left to hold: it cannot end a window or take his next private message at all.
    `journal send --hold-off-record` stays for a script that asks for a send. `server.build` loses its `spawn`
    argument. `journal_save` with `practice` is `actions.answer` and answers with `slot` and `step`.
  - **The chat.** The two chat changes the doc names (`/start` and `journal send` take their slot from
    `slots.resolve`) were built in OPEN-CORE (`tick.send_due` with `only`; `/start` spawns `journal send`), with its
    tests (`test_start_takes_the_slot_that_is_due_not_always_slot_one`,
    `test_a_deliberate_start_after_a_face_answer_makes_an_extra_entry`); this package adds nothing there.
  - **`capture.capture_web`** is called by no face now (`actions` replaced it in serve and MCP). It stays, with its
    tests, for a later cleanup rather than as part of this package.
  - **Tests changed.** `tests/test_mcp.py`: `journal_start` returns the view and spawns nothing (was: spawns `journal
    send … --hold-off-record`), a practice with no open prompt fills its slot (was: a `/j` note), the SDK's read-only
    tool set gains `journal_start`, `build` takes no `spawn`. `tests/test_serve_writes.py`: the evening with no open
    prompt fills its slot (was: a `/j` note; that half of the test moved to a test of its own). `tests/test_serve.py`
    and `tests/test_open_readers.py`: `GET /today` serves `due` (OPEN-CORE's mapping to `upcoming` is gone).
    `tests/fixtures/api/today.json`: the 06:00 morning row reads `due`. `tests/test_privacy_seams_d.py`: the
    `journal_start` window test now pins that nothing is spawned or written inside a window (was: the spawned send
    carries `--hold-off-record`). `web/tests`: *Reply* is *Write now* and *Send now* is *Send to chat*.
  - **Review round 1** (an independent Opus pass over the branch): no blocker, no privacy leak (refusals before any
    write, no face write a chat boundary, serve and MCP reach no database, chat or model; the fences and the route
    walk hold). Fixed, each in a commit naming it: `journal write` checked `--at` and `--entry` only after the editor
    and then deleted the file, losing his words (major: now checked before, and words refused after it are kept in
    the editor's file unless off the record); the CLI's clock was read before the editor, so a prompt delivered
    while he wrote was not the one answered (major: read again at the save); the template was saved as his words,
    her opener with it, when the scissors line was removed, and a scissors string inside a line of his cut it;
    `--at` in year 1 was a traceback (now `bad-time` in `actions.when`, every face); after a save from
    `/today?write=`, the reload opened Write now again (now `?write` is used once and leaves the address); *Send to
    chat* on a journal with no chat said "On its way…" for good (now `GET /today` says `chat`, Today leaves the
    button out, and the send route is `409 no-chat`); nits (a note's template, `journal write j` as a note, a
    missing editor, the slot of another day named plainly, a privacy sample for a delivered prompt's view). `HH:MM`
    is now the latest such time not ahead of now. **Recorded rather than changed:** the installed PWA's old build
    refuses a `due` row until it takes the update (DEPLOY's first checks say to tap *Update available*; keeping
    OPEN-CORE's mapping for old clients would need the server to tell builds apart, for a window of minutes);
    `--at` has no lower bound beyond what the calendar can place (a typo years back makes an extra entry on that
    day, which is visible and his to move; serve's 31-day limit is the web's).
  - **Review round 2** (a second independent Opus pass, over the whole branch and the round-1 fixes): one major, a
    privacy one in a round-1 fix: the editor's file was removed only on `journal write`'s normal returns, so an
    interrupt while the editor ran (Emacs's C-g, a Ctrl-C at `code --wait`), an unreadable file or an exception at the
    save left it on disk, `/x` words included. Fixed: the file lives in a 0700 directory of its own (the editor's
    swap and auto-save files go with it), this process ignores SIGINT and SIGQUIT while the editor runs (as git
    does), and every way out settles it: removed when nothing of his is in it or any line of it is off the record,
    else kept and named (`_Draft`). Also fixed: words written below the scissors, or saved before the editor failed,
    were deleted (now kept and named); an `OSError` at the save was a traceback; `HH:MM` a few minutes ahead was
    yesterday's (now within the five-minute slack it is today's, as the ISO time is); the template ignored `--at`
    (`actions.view` takes `at`); `fills` called a 00:30 slot "tomorrow's" (journal days now); `?write` opened an
    earlier missed card while the words filled a due one (`writeTarget` follows `resolve`'s order); a practice the
    view refuses still showed a composer; DEPLOY's temporary-journal write check ran with `HERMES_HOME` set, whose
    plugin settings would have pointed it at the vault and the live ledger (now `env -u HERMES_HOME` and a doctor
    check first); stale docs. The editor now runs through the shell, as git runs it (`code --wait`, `~`, quoting).
- **OPEN-PUSH (2026-11-09) — Web Push from `journal serve` to the installed PWA** (docs/OPEN-PROMPTS.md *Push
  notifications* and rule 12; issue #19; stacked on OPEN-FACES; the RFC 8291/8292 module `serve/webpush.py` came from
  the first slice on branch `open-push`). What the package built, and what it decided where the doc or the issue left
  room:
  - **Where the issue and the doc differ, the doc.** The issue's thread reads "slot states once a minute, each slot
    turning due pushed once"; the doc says eligibility comes "from the schedule and that marker, never from catching
    the slot in the *due* state, which a tick delivering it a moment earlier would hide". Built as the doc says
    (`push.due`): a scheduled slot of today or yesterday (a late evening's grace runs past midnight) whose time has
    come, still within `windows.grace_hours`, with no captures, and not in `push-sent.json`. A practice turned off has
    no slot (`slots.day`), so it is not pushed.
  - **The payload carries the practice's id** beside its title and "due now" (`{"title", "body", "practice"}`): the
    tap opens `/today?write=<id>`, which needs it. Nothing else, and the service worker builds the address from the id
    alone, never from a URL in the payload.
  - **`GET /api/v1/push`** (not in the issue) gives Settings what it needs: whether the server can push (and why not),
    the public key to subscribe with, `push.when`, whether this journal pushes, and the device count. It makes the
    keys if the first start could not, so a browser is never left without one.
  - **Subscriptions are signed-in routes, not `api.WRITE`.** They change no entry, ledger or definition, so a
    read-only server (`serve.allow_write: false`) still nudges, as logout is a signed-in POST today. They still need
    the site's `Origin`.
  - **Serve posts only to the browsers' push services.** The doc's "its outbound calls go to the push services only"
    is held at the door: a subscription's endpoint must be `https` on `fcm.googleapis.com`, `android.googleapis.com`,
    `updates.push.services.mozilla.com`, `*.push.apple.com` or `*.notify.windows.com` (no user info, port 443), else
    `422 bad-subscription`; otherwise a signed-in request could make serve POST to any address. A browser using
    another service would need the list widened. At most ten devices; a new one past that replaces the oldest.
  - **Once means at least one device took it.** A slot is marked pushed when one device's push service accepted it;
    when every device failed (the network down), the next pass tries again, within the slot's grace. A device that
    failed while another succeeded misses that slot. The push service keeps a push until the slot's grace ends
    (`TTL`, at least a minute), so a phone that comes back online late is not nudged for a slot already over.
  - **`push-sent.json` is pruned by age** (three days), in the pass itself, rather than "with the ledger": a pass
    looks at today and yesterday only, and serve does not run the ledger's prune.
  - **`push.subject`**, a setting the doc does not name: the VAPID `sub` claim is sent to the push service with every
    push. Defaulting it to the site (`https://<serve.host>`) would hand Apple, Google or Mozilla his private site's
    name; the default is the project's URL, which names the software. An operator can set a `mailto:` of their own.
  - **`push.when`** takes `no-chat` and `always`; anything else (or a `push` that is not an object) is a config
    warning and means `no-chat`. It is not on the web's settings allow-list (`WEB_WRITABLE`): it is set in the config
    file or Hermes settings, like `serve.*`. `plugin.yaml` documents it with no default, as it does `serve`.
  - **The thread** is started by `journal serve` (`cli.serve`, after `prime`), not by `app.run`, so the tests that run
    a server start none. It makes the keys, then a pass at once and one a minute until the server stops; a pass that
    fails is logged and the next one runs. It never takes `tick.lock`.
  - **The PWA.** Settings gains *Notifications*, in the current design's style (a section with a panel, as pairing
    has): permission is asked from the tap only; on an iPhone or iPad outside the Home Screen app it says to add it
    there first; a subscription made with another key (the server's keys were lost) reads as off, and one the device
    has is posted again on opening Settings (idempotent), so a server that dropped it gets it back. A push shows one
    notification per practice (`tag`).
  - **Program phases are not pushed:** OPEN-PROGRAMS (PR #29) has not merged into this base. Recorded as its
    follow-up: once a phase can be current with no delivery, the pass should push it as it does a slot.
  - **Tests changed.** None of the existing tests; `tests/test_serve_privacy.py` gains the push routes' samples and a
    pass, under the same refusal of `sqlite3.connect` and the privacy pass.
  - **Review round 1** (an independent Opus pass over the branch): no blocker and no privacy leak (a push writes only
    its own two files, reads no chat, calls no model, never takes `tick.lock`; the payload never reads a record; the
    routes and a pass run with `sqlite3.connect` and the privacy pass refused). Fixed, each in a commit naming it: a
    marker that could not be written re-sent the push every minute for the whole grace, and two passes at once (a
    second serve on the same state dir) sent twice (now the slot is claimed in `push-sent.json` before anything is
    sent, and released only when no device took it and the failure may pass); a lasting refusal (a 403) was retried
    every minute (now only no answer, a 429 or a 5xx is; another 4xx is logged once); an endpoint with spaces or
    control characters was kept and failed for ever (refused now); a payload's size told one title from another
    (padded to 256 bytes); Settings could say "On" for a device the server had refused (the browser's subscription is
    ended then); a replacing notification was silent (`renotify`); a subscription the browser rotated stopped pushes
    until Settings was opened (`pushsubscriptionchange`); Settings read "Off" while it was still checking, said nothing
    when the server had no key, and left a replaced subscription counted. From its suspicions: `Urgency: high` (a phone
    saving power gets the nudge at once), the tap focuses before it navigates, and the docs now say what the push
    service learns besides the payload's size: the server's address, the one VAPID key, and, since the browser
    registers the site when it subscribes, possibly the site's address whatever `push.subject` says.
- **Owner's decisions 2026-11-09 (OPEN-PROMPTS)** — the owner's answers to the points the OPEN-CORE reviews left
  open, and to three more from OPEN-FACES and OPEN-PROGRAMS (PRs #27–#30). Applied where they need code; 5 and 6 are
  recorded only.
  1. **A deliberate delivery before `day_ends_at` takes today's calendar date** (`/start <id>`, `journal send <id>`,
     the web's *Send to chat*). Words he writes before `day_ends_at` still count toward the previous journal day (an
     evening answered at 00:30 fills last night's evening). So at 03:30 `/start morning` delivers today's morning (its
     06:00 slot, early: step 3), and the tick's 06:00 send is then done. Built as `slots._by_calendar`: with
     `delivery=True` and `at` before `day_ends_at`, `resolve`'s steps run over today's calendar date only (a due or
     open slot; the newest missed; the next later one with no record or a failed send's; an extra entry dated today).
     **Read to the letter** this sent tonight's evening early for `/start evening` at 00:30; amended 2026-11-10 to
     the nearest slot (*Decision 1's evening case*, under 3 below). Faces never pass `delivery=True`, so a face write cannot move by this, and a delivery
     stays the only thing that makes a chat boundary. Tests: `tests/test_open_slots.py`
     (`a_delivery_before_day_ends_at…`, `…after_day_ends_at…`), `tests/test_open_core.py`
     (`start_before_day_ends_at…`).
  2. **No change:** a practice slotted before `day_ends_at`, done in the daytime, fills tonight's slot, as built and
     pinned (`test_the_night_practice_done_in_the_day_fills_tonights_slot`).
  3. **No chat: annotation replies and reflection sends are skipped, not left pending.** With `channel.platform:
     none`, each that would have been sent is marked `skipped: "no chat"` (`annotation_reply` and the reflection's
     `telegram` record, with `skipped_at`), so a chat configured later never sends it, as OPEN-PROGRAMS does for a
     summary (`summary_unsent: "no chat"`). A reply is marked whatever `telegram.annotation_replies` says, so
     turning replies on with a chat later sends no backlog. `status` lists no skipped reply as pending and reads a
     skipped reflection "written, not sent: no chat". Instead the companion is told: `standing.collect` gains
     `no_chat`, the count of annotations and reflections written (by `annotated_at` / `written_at`) after the last
     prompt delivered before the newest skip, and the pack's *Where things stand* and the today block's standing
     lines carry one line, e.g. "While there was no chat: 12 annotations and 3 reflections were written; they are in
     the entries, never sent to the chat." Counts only, never their words. A reply still owed from before the chat
     was set to none is skipped too but not counted (it was written with a chat). Once the chat delivers again the
     line stays a day (`standing.NO_CHAT_SHOWN`), so a plain opener's delivery does not take it away before an
     opener's pack or the first thread's today block has carried it. MCP's `journal_today`
     does not get it: its today text does not take standing (`today.collect` without `with_standing`), so nothing
     there changed. Tests: `NoChannelTest` in `tests/test_open_core.py` (nothing pending or sent after a chat is set;
     the line in standing, the pack and the today lines, with no word of the annotation or reflection).
     **Decision 1's evening case (2026-11-10).** Read to the letter, decision 1 also covered a practice that closes
     the day: at 00:30, `/start evening` delivered tonight's evening early, the tick's 23:00 send was then done, and
     the day's reflection was written from words meant for last night. The owner's example was a morning, and he was
     asked "nearest slot, or always today?" without answering before the work changed hands; the orchestrator took
     nearest, which keeps his 03:30 morning and is the smaller surprise at 00:30. He can still say "always today":
     it is one condition in `slots.resolve`. The rule: before `day_ends_at`, a deliberate delivery takes today's
     calendar date unless the practice's scheduled slot nearest to now belongs to the journal day before
     (`slots._last_night_is_nearer`); then it resolves as words do (last night's slot while it is due, open or
     missed; an extra entry of last night once it is answered). A tie, a slot that is both, and a practice with no
     schedule are today's; with no slot on today's date, last night's counts when under twelve hours behind. The
     rule is not evening-only: a 13:00 practice started at 00:30 is yesterday's, as its words then would be. A
     delivery of last night's slot after midnight is headed with today's date (declined for re-sends above; the
     same here). Tests: the four `test_a_delivery_before_day_ends_at_…` cases after the 03:30 one in
     `tests/test_open_slots.py`.
  4. **`enabled: false` means "not scheduled" only.** Every face can still open, write and deliver a disabled
     practice (the web app, `journal open`/`journal write`, MCP, `/start` and `journal send`); the schedule never
     sends it. Applied on OPEN-FACES (#28): `actions` no longer refuses one (the `disabled` code is gone, with serve's
     `409 disabled` on `POST /entries`, `GET /library/{id}/open` and `POST /library/{id}/send`, and the CLI's), and
     `commands.start` and `journal send` take it; the PWA keeps *Write now* and *Send to chat* on its Today card and
     Library page. A turned-off practice has no slot (`slots.scheduled_on` is empty for it), so words or a send make
     an extra entry of the day (`<date>-<id>` first, then the next number past its schedule's slots: a two-slot
     practice's second is `-3`), and the Today rows show it only once it has a record. **Kept, from the review of
     these changes:** `library.closer` still takes enabled practices only, so a turned-off evening does not close
     the day (`test_the_day_closes_on_a_renamed_evening_in_a_fork` pins that: turning it off is how a fork hands
     `closes: day` to another practice; written on a face, its day reflection waits for the 04:00 fallback); and
     `/start`'s menu and the skill's *Kinds* list name enabled practices only (what is offered; one turned off is
     still taken when named). The PWA's comment in `today.tsx` that still says "turned off or unknown" waits for
     the next web change (a comment alone would cost a CI build).
     A program turned off is still refused (the decision names practices). The tests that pinned the refusal now pin
     the opposite: `test_open_faces.py` (`…turned_off_is_not_scheduled_but_every_face…`), `test_serve_writes.py`,
     `test_mcp.py`, `test_practices_engine.py` (`…not_due_and_still_starts`), `test_cli.py`, and the web's
     `writes.test.tsx`.
  5. **A program started with no chat sends nothing when a chat is configured later;** the owner resumes it with
     `/start` (as built in OPEN-PROGRAMS, #29). Recorded only.
  6. **The PWA control for answering an interrupt** comes as a small separate package after #28 and #29 merge.
     Recorded only.
- **OWN-WORDS (2026-11-09) — what the engine and Hermes add to a turn is never read as his words.** Found by an audit
  of the live chat: a picture sent while a turn was stuck was queued, and its stored row (the turn as Hermes keeps a
  natively attached picture: his caption or Hermes' stand-in "What do you see in this image?", a line naming the
  cached file, a `[screenshot]` placeholder, then the turn's injected context, the companion's private notebook among
  it) was swept into an entry as his reply. Revised in review (an independent pass and CodeRabbit): the first version
  took a fence off wherever it sat, which cut his own words when he typed a tag. What holds now:
  - **The engine fences what it injects.** `turncontext.build` returns its blocks between `<journal-context>` and
    `</journal-context>` (`contextfence.wrap`); `contextfence.HEADS` are the blocks' first lines, for rows stored
    without the fence (pinned against the renderers in `test_own_words.FenceTest` and `test_programview`). The marks
    are a module of their own, so the chat reader does not load the turn's builders.
  - **The adapter reads his part of a row only where the turn put it** (`hermes/transcript.py` `read`). A list of
    parts Hermes stored as JSON (`\x00json:` and the list: an in-place compaction, a compaction's copies) is read as
    Hermes' own text of it first (`decode`; one it cannot read is withheld). Then the envelopes in front come off: the
    origin note, the `[Note: model was just switched …]` of a `/model` switch (only that note: a first line of his
    that opens `[Note: ` is his), Hermes' timestamps (`[Tue 2026-04-28 13:40:53 CEST] `, or the older ISO form, with
    `gateway.message_timestamps` on), a skills reload note, Hermes' note in front of a resumed turn ("A new message has
    arrived …", "The previous turn was interrupted by …", when a message follows it; the note alone stays a system
    row) and the group context around a message addressed to her (all stored in a picture's row, since Hermes' clean
    transcript replaces text only), the reply quote (hers: kept as the quote, never checked as his). In a native picture's row nothing after the placeholders is his (`native`: the last
    run of picture lines and placeholders, when they agree in number; a run leaves its last line break, so a caption
    shaped like one does not hide the real one); Hermes' stand-in is no caption, and the files go in
    `Row.meta["images"]` (`meta["native"]`: the row is such a picture's). In a row with no such picture, an injected
    block that **ends** the text, at a line start, comes off (`trailing`): the engine's closed fence, the same cut
    short by Hermes (its header, then a head and a tail, either possibly empty: only when it holds the engine's
    fence), recalled memory (`<memory-context>`). After a native cut nothing is taken off the caption: everything
    injected came after the placeholders, so a block ending the caption is his, and a leftover. `loose` (packs, the
    quote checker, the outage catch-up) peels the envelopes in the same order as the reader (it kept the model note
    and, behind it, her quoted opener, which the quote checker then took for his words); `loose` otherwise keeps
    what it always kept (steer markers, audio placeholders, a voice note's quotes: `tests/golden/hermes_rows.json`).
    The one golden value that changed on purpose: the model-switch row's `loose` and `his_text` are now his words
    alone ("after the note"), no longer the note in front of them.
  - **Any other mark fails closed.** If what is left of his words still holds a fence tag (an unclosed one with no
    cut-short header in front included: CodeRabbit's question, taken this way), a memory tag, a picture line or
    placeholder, a cut-short header, a gateway note or a line opening with one of `HEADS`, or a native picture's row
    opens with a platform note this reader does not know (`[System note: …`, `[IMPORTANT: …` and the other
    `_SKIP_PREFIXES`), the row is **withheld**:
    `kind` `system` with no caption (a row the hook saved stays `handled`), `meta["withheld"]` names what was found,
    `loose` is empty. Nothing writes it, packs and the quote checker skip it, and the sweep logs one line per row (row
    and message id and the reason, never words) under `sweep.WITHHELD`, which the tick files in `errors.jsonl`
    (`tick.files_as_error`). The privacy pass still reads the whole of it for an opt-out (`privacy._said`), so
    withholding never hides a `/x` (a withheld delivery or platform frame excepted: no message of his, unless it
    carries his native picture). **The cost, named, and kept on purpose** (the owner's delegate, review round 3: the
    same rule guards against a later Hermes storing its additions in a new place): a message he types that holds
    `<journal-context>` or `<memory-context>` anywhere, a line `[screenshot]`, a line starting `[Image attached: ` or
    `[Image attached at: `, a line starting `## Journal: today — ` (or another head) or one of the gateway's note
    openings is not saved, whole rather than cut: it stays in the chat, and the sweep's errors line names the row
    (ids only). The trade-off for an unclosed fence: Hermes cuts the engine's context
    short only with its header in front, so an unclosed tag without one is his, or something unknown: withheld.
  - **A swept picture is kept and stamped when it arrived.** The sweep takes a native picture's row with or without a
    caption, copies each named file that lies in Hermes' picture cache (`<home>/cache/images` or the older
    `image_cache`, the path resolved: a row can name any path) beside the entry as the hook does (a `/j` picture
    makes a note), and stamps the capture with the earliest such file's time between the sweep's horizon and the row's
    own time (Hermes writes each inbound picture to a new cache file as it arrives); a picture whose arrival falls
    inside an off-the-record window is not captured. A picture not kept (outside the cache, gone from it, too large,
    a failed copy) is said in the sweep's log, and his caption is still saved; copies are removed again when the
    record fails. `Row.at` is unchanged (the open point above). The conversation writer takes a captionless native
    picture as his message, so one the sweep captured starts the thread in that entry. This revises the IMAGES
    entries of 2026-10-20 where they say native mode stores no placeholder and the sweep keeps no picture: the
    Hermes in use stores the parts as text.
  - **Not changed:** entries written before this release (the one found stays as it is: cleaning it is the owner's
    decision); `Row.source` (a native picture's row stays `text`; the sweep writes `photo` when it kept a picture).
  - **Review fixes (2026-11-10), after an independent review of the merge with main.** Where they differ, these
    replace what is said above.
    1. *Nothing is cut off a row with no picture.* The reader no longer takes a fenced block, a cut-short one or
       recalled memory off the end of a row with no picture (`trailing` is gone from `read` and from `loose`).
       Hermes stores what a turn adds in his row only for a natively attached picture, so such a block at the end of
       a text message is his or unknown: the row is withheld whole. A list of text parts with no picture reads the
       same way.
    2. *After a picture's placeholders, only what a turn adds is cut* (`added`): nothing; the fenced context and
       recalled memory, all of it; text that opens with Hermes' own turn note (`[System: `) or with a block's head (a
       row stored before the fence, behind recalled memory or not). Anything else there (his own words in a message
       that only looks like a picture's turn, another plugin's turn context, a note this reader does not know)
       leaves the row uncut and withheld whole, with the errors line. **The cost, named:** on a turn that carries
       an addition the reader does not know, a real picture's caption stays out of the journal until the reader is
       taught the shape.
    3. *The opt-out reads what was cut.* The cut-off part goes to the privacy pass (`Row.meta["cut"]`); a line of it
       that opens with the opt-out makes the whole row private (`privacy._in_cut`: in `row_marked`, and in the pass
       for a row with no words in front of the placeholders), so the pass is at least as strict as when the row was
       read whole. What the review found: a typed picture run followed by a `/x` line was saved up to the run, and
       the `/x` was not read.
    4. *What cannot be told apart, said as it is.* A message he types that itself ends with a picture's lines (a
       blank line, `[Image attached at: …]`, `[screenshot]`), or goes on after them only with what a turn adds, reads
       as a picture's turn: those lines and what follows them are not read as his words (they are still read for the
       opt-out). README's guarantee says so. "Whole rather than cut" above holds for every other mark.
    5. *The platform's own rows are not withheld for a mark* (`_FRAMES`: a compaction frame, a cron delivery, an
       `[IMPORTANT: …` notice, the task list). No reader takes them for his message, and Hermes' notice of a finished
       background process cuts its output short under a header shaped like the hook spill's
       (`[… output truncated — `), which filed a false `sweep: withheld` line. An attachment placeholder and a
       `[System note: …` that his caption or message can follow still fail closed, and a picture's turn under any
       of them is withheld as before, cut or not. A cron delivery is a thread boundary whatever it holds: it is
       never a turn, so no picture is read in it. The sweep does not log a row the hook already saved (`handled`):
       his words are in the entry as he sent them.
    6. *`arrival` is for a row with no words.* A row with a caption is stored at the time he sent it; a cache file's
       time no longer moves its capture (an older file time could put it before the prompt was sent, and the
       capture was dropped without a line).

    Pinned by `test_own_words.py` (the cases under "review fixes", and the three older cases they changed). The
    fourth open point above (Hermes' own turn note in a row with no picture) came from the same review.
- **CONTINUITY (2026-11-09) — reflections read what came before, can search his entries, quote only his words, and
  share one voice.** The owner found the day reflections and week reviews were not a continuous partner: they quoted
  him at length and said little of their own. The writer saw one period's files plus a single earlier analysis, had
  no tools, and lost the whole reflection on one misquote, so the safe answer was to stitch his quotes together and
  hedge. The owner asked for this work on 2026-11-09 and had already turned per-entry annotation replies off in his
  deployment, so the reflection is now the one analytical message of the day. Five review rounds shaped it (below:
  replies, quotes, copies, the run budget); the quote machinery that tried to keep a reflection with a bad quote was
  split out to #26.
  - **Inputs (`reflect.continuity`).** Her last three day reflections within seven days plus the latest week review
    of the six days before (a week review: the last two reviews within three weeks), oldest first. Three days show a
    run (a habit forming, a thread dropped) without outweighing the day's own entries; two weeks show a trend without
    turning a review into a history. Of each, only its opening paragraph and the question it left him (**To carry
    forward**), 600 characters each: her whole earlier prose, often longer than the day's entries, invited her to echo
    herself; the opening says where she stood and the question what she asked. Then what he wrote back to it in the
    chat (three replies, 600 characters each), found two ways, as the conversation writer files them: a reply that
    starts a thread becomes a note of its own whose capture records the analysis it answers (`answers`, set by
    `conversations._Writer.new_note` with `answers_ours`' own test), and the note's words are his reply; a reply
    inside a thread filed elsewhere is one of his blocks quoting that analysis. "None in the chat" is said as such,
    since he may have taken it up in an entry instead.
  - **The notebook into permanent files (a new path).** Only a thread the engine filed from a journal file reaches a
    reflection (`notebook.on_record`): an annotation's or a reflection's `FOLLOW-UP:` line, which now carries
    `origin` (`annotation`, `reflection`), with a `source` that names a file still in the journal folder. A thread
    she adds in chat (`journal_notebook`) is **excluded, not passed through `privacy.py`**: the pass judges chat rows,
    and an item is her paraphrase, written in a turn whose context may hold what was said off the record earlier in
    the conversation, so no check can tell which of its words came from where. Exclusion fails closed. The tool has
    no `origin` parameter, so a model cannot claim one; items written before this package have none and count as
    hers from chat (they age out within `STALE_DAYS`, 21 days). Her chat turns and the opener pack keep the whole
    notebook as before (Decision 2). The deploy moves the plugin pin before the CLI, so no process files an
    on-the-record follow-up while its one-shots still get the whole notebook from the old hook (DEPLOY.md).
  - **Found on the way: the journal's hook gave every one-shot the whole notebook.** Hermes fires `pre_llm_call` in
    `hermes chat --oneshot` too (platform `cli`), and `turncontext.build` adds the notebook on every turn, so each
    engine model step (opener, annotation, reflection, catch-up, a program's construction) got every open item,
    chat ones included, appended to its query; `reflect.py` said the notebook was not an input, which did not hold
    under Hermes. Every run `agent.CommandCompanion` starts now carries `JOURNAL_MODEL_STEP=1`, and
    `hermes.hooks.on_llm_call` adds nothing to such a turn: a model step gets only what the engine wrote. The opener
    loses only a duplicate (its pack holds the notebook); the other steps lose an input they were never meant to
    have. Her own Hermes memory is outside this package (X-MEMORY, PR #21): the one-shots load it as before.
  - **Search: a read-only tool, not a retrieval step.** `journal_search` (`search.py`, stdlib) searches his words in
    the journal's dated files (`entries.his_text`, moved there from `context.py`: an entry's words section and his
    conversation lines, a dated file of his own whole; never her annotations, notes, folded replies or analyses). It
    never opens the chat transcript, a pack, the notebook or her memory, and writes nothing, so it is allowed in an
    off-record turn like any read. It is registered in a toolset of its own, `journal_read` (`tools.READ_TOOLSET`):
    Hermes resolves a plugin toolset by name, so the reflection's one-shot runs with `-t journal_read` and has that
    tool and nothing that writes. A new plugin toolset is on in her chat too, even where the platform's toolsets were
    saved, unless the last save already knew it and left it out (Hermes' `known_plugin_toolsets`); switching
    `journal_read` off for the platform in `hermes tools` keeps search out of her chat and leaves the reflection's,
    which `agent.disabled_toolsets` would not. Chosen over a deterministic keyword step because the model knows what
    is worth looking up (a person, a phrase, "the last time"), where code would guess from word counts. Not added to
    MCP: `journal_entries` already searches his words there.
  - **A sync conflict's copy** (`2026-10-14-evening (1).md`, `… (1) (2).md`, `… 2.md`, a Dropbox `(… conflicted copy
    …)`, a Syncthing `.sync-conflict-…`) is read as the file it copies (`entries.original_name`), by that name and its
    own front matter (`entries._copy_text`): a copy of her analysis gives nothing, a copy laid out as an entry gives
    the entry's words. Before, a copy had no name the engine knew and was read whole as his, opener and annotations
    included. Files are still recognised by name and front matter together, so a hand-written file with an
    analysis's front matter stays his, and so does one merely named like a copy (`2026-10-14-evening 3.md` with no
    entry layout, `notes (1).md`, `2026-10-14 (draft).md`).
  - **Only his words in quotation marks; a bad quote is a bad answer, as on main.** A day reflection's or week
    review's quotes are checked against his words only: the period's entries (`entries.his_text`), his replies above,
    and his words in every file of the journal (what search can reach, read only when needed); her earlier analyses,
    notes, annotations and notebook never count, even when she was given them. Quotation is a straight `"…"` or curly
    `“…”` pair on one line, closed by the next double quote mark on that line, its inside neither empty nor starting
    or ending with a space, and a blockquote as Obsidian renders one (`_BLOCKQUOTE`: up to three spaces, perhaps a
    list item's marker, then `>`, with the non-blank lines straight after it as lazy continuation), checked as one
    passage. A quote with "…" must have its parts in one paragraph of one file, in order, each within 300 characters
    of the one before; a part under three characters must be a whole word of his ("No" is not the end of "know").
    **Every double quote mark outside such a pair is irregular**, as a class (`validate.quote_like`): `"` and `＂`,
    anything Unicode names a double quotation mark (`“ ” „ ‟ « » ❝ ❞ 〝 〞 〟`), the double, triple and quadruple
    primes (`″ ‴ ⁗ ‶ ‷ ʺ`), the double apostrophe `ˮ`, and the corner brackets CJK quotes with (`「 」 『 』`). A
    quote that is not his, or an irregular mark, makes the answer a bad one: nothing is written and it is retried,
    `ATTEMPTS` times, then alerted; **a reflection that never passes is not written**, exactly as on main. The prompt
    asks for straight double quotes only, few short quotes, and no "you wrote" without a quote. The program checks
    and the catch-up (`_misquote`) run the same check against their one source: every quote whatever its length,
    "…" parts together, and any irregular double mark fails the text. The catch-up's source was his messages *and*
    the conversation before the outage in both voices, so a line of hers passed as his; it is now his lines only.
    **Split out (2026-11-09).** Four reviews in a row broke a "keep the reflection" design: unquoting (invented words
    stayed as reported speech), dropping stray marks (`You wrote "X”` reached him as `You wrote X`), a denylist of
    odd marks (18 shapes outside it), then a class rule with sentence striking and attribution markers (a striking
    span that kept a middle sentence, markers satisfied by any quote in the sentence, homoglyphs such as `ˮ` and
    `ʼ`, missed phrasings, and false positives on possessives, `'90s`, backticks and autolinks). The writer is a
    cooperative model and the realistic risk, attribution in paraphrase, is semantic, so this package keeps main's
    behaviour for a bad quote with the checks above, and drops striking, unquoting and the attribution rule.
    **Open (#26):** paraphrase is not policed (a sentence that says he wrote something, without quotation marks);
    single quotes, backticks and HTML used as quotation are not judged; and a reflection with a bad quote is still
    lost once its attempts run out. #26 records what the four reviews found and proposes a semantic check (a small
    model asked whether a sentence attributes words or claims to him that his words do not hold) instead of more
    patterns. **Not flagged here, on purpose:** single quotes, apostrophes and possessives (`the kids’ room`,
    `'90s`, `'cause`), backticks, autolinks and HTML, since a false positive now costs the whole reflection. Tests
    changed on purpose: `test_reflect.py`'s invented-quote test (a bad answer is now one that is not prose; the
    invented quote is `test_continuity.py`'s), `test_outage.py`'s bad answer, and two `test_conversations.py` tests
    that now read the corpus as `entries.his_text`.
  - **A long run is not an outage.** The reflection's budget is 480 s (annotations 180, openers 240), since it may
    search first; the tick waits for it. A run that still times out after another model step answered in the same
    tick uses an attempt, instead of being deferred as "model unreachable" and stopping the tick's other analyses;
    with no other answer in the tick it is treated as an outage, as before. After a timeout was deferred that way,
    the next try runs without the search and on the old 300 s budget (`reflect.RETRY_BUDGET`): a hang of the search's
    own then clears, and the tick is held for at most 360 s a try instead of 540 s. **Still open:** a hang specific to
    the reflection that is not the search's (the model hangs on this prompt alone) is labelled "model unreachable" and
    holds the tick for up to 360 s every 30 minutes for up to 7 days, as any outage does; telling it from a real
    outage would need a second, cheap model call on each deferral.
  - **One voice (`prompts.voice`).** One description of how she writes, carried by the opener, annotation, day
    reflection and week review requests; each keeps its own form (the annotation: about him in the third person, her
    reading in the first). It asks for her own reading in the first person, positions taken, doubt said once in
    plain words, and names the stock hedges as things not to write; "mark inference as inference" is gone from the
    four. The reflection asks for **What I notice**, **What moved** and **To carry forward** (the today block and the
    web app read only the last), at most three short quotes, no retelling, and the search. The four
    `opener_request` goldens were regenerated for the voice line; no built-in practice file changed.
  - **Transcription guesses** belong in the entry file, never in a chat message: an annotation may note an obvious
    mis-hearing once only when annotations stay in the file (`telegram.annotation_replies: false`); otherwise, and
    always in a reflection, she reads past it.
  - **Review fixes (2026-11-10).** An independent review of this branch merged with main (OPEN-CORE, OPEN-FACES,
    OPEN-PROGRAMS, OPEN-PUSH) found nothing blocking and seven smaller things; this is how each was settled. Where a
    bullet above says otherwise, this one holds. (1) *The model-step switch skips only the injection.*
    `hooks.on_llm_call` returned on `JOURNAL_MODEL_STEP=1` before `inbound.begin_turn`. Harmless in a one-shot (a CLI
    turn has no voice note and no mark), but a gateway that carried the variable by mistake would have lost the
    off-the-record mark and the voice capture of every turn of his. `begin_turn` now runs first and the switch skips
    `turncontext.build` alone. (2) *A rejection is said in numbers, never in the reflection's words.* A quote check's
    reason goes to the tick's output, to the ledger record's `error` (which `journal status` and the web app's status
    show), to `errors.jsonl` and, after three attempts, to the alert; a failing tick's notice carries the start of
    that tick's output off the host. This package's irregular-mark branch put 48 characters of the reflection around
    the mark there, often his words. Now an irregular mark is named by code point and place (`irregular quote mark
    U+201D at character 216 (line 3)`; `validate.place`), everywhere it is reported, the catch-up and program checks
    included, and a reflection's quote that is not his as `a quote not in his words at character 96 (line 3), 23
    characters long` (`validate.problem`) in the log line, `error` and the alert. **Main's excerpt, where it stays:**
    main put the first 60 characters of an unfound quote in the reason. For a reflection those characters now stay in
    the ledger alone, in `rejected_quote` (a new optional field, shown on no surface, dropped once the reflection is
    written), since its reason is alerted. For the catch-up, a program's construction and bridge and the synthesis the
    reason is **unchanged from main** (`quote not in his messages: '…'` and the like, in their log lines, their
    records, the mirrored note and the entry's reflect note): none of them raises an alert with it. **Open:** such a
    log line can still leave the host inside the notice of a tick that fails for another reason; and the model is told
    nothing on a retry (the request is the same), so a retry repeats a mistake as easily as it mends it. A request
    that names the last rejection may show the model its own text; it would need the rejected text kept in the state
    dir. (3) *A sentence of his that holds quotation marks can be quoted whole.* His entry says `She said "come home"
    and I said no`. Quoted verbatim, the inner marks were irregular; with single marks inside, the quote was not his
    words; three such answers lost the reflection. A line that has irregular marks now gets one more reading
    (`validate._scan`, `_pairs`): an opening mark may close at a later mark of the line when the whole span between
    them, the marks inside included, is in one paragraph of his verbatim (no "…" stitching; the same folding of case,
    spaces and curly marks as any quote), and the quotation then passes the usual check as well. This is containment
    in his words, not another pattern rule: a line without irregular marks is never read again, so nothing that passed
    or failed before changes. Still a bad answer: an invented sentence with marks inside, one stitched with "…", and
    his sentence with its marks changed to single ones (he must be copied as he wrote). (4) *Every request states the
    rule its check applies.* The catch-up, a program's construction and bridge and the synthesis took the reflection's
    check in this package while their requests still said only "copy the words exactly": a catch-up that put her own
    earlier line in double quotes was not used, unwarned, and after three he got no reply. `prompts.quote_rule` says
    it in all four: double quotation marks only around his exact words from the named source, never an earlier line of
    hers, a title or a term, no other double mark, no blockquotes. (5) *A reflection written late is held to its own
    period.* The morning fallback, and an outage's retry up to seven days on, could search and quote what he wrote
    after the period: his replies were bounded by its end, the search and the wider quote corpus were not. The
    reflection's one-shot now carries `JOURNAL_SEARCH_UPTO` (its period's last day; `search.UPTO_ENV`, passed through
    `agent.ask(env=…)`), and `journal_search` finds nothing dated after it whatever `date_to` says, names the bound in
    its result (`through`) and refuses to search under a bound that is no date. The bound is the engine's, in the
    run's environment, because the tool is called by the model inside that run and a prompt line alone would be a
    request, not a bound; the request says it too. The wider corpus is his words in files dated the period's end or
    before, and `reflect.continuity` leaves out a notebook thread filed from a later file, as it left out a later
    reply. Her chat carries no such variable and searches everything. Dates are file names': a note written after
    midnight belongs to the next day here, as it does in `entries_on`. (6) *Wording.* The reflection request used
    "knows" and "doesn't" with any pronoun ("They knows what they wrote"): `Names.verb` for the one, a modal for the
    other. With `channel.platform: none` it said "in the journal and in None" and spoke of what he "wrote back to it
    in the chat": the chat is left out of the request, and `reflect.continuity` leaves out the reply block.
    **Unchanged:** the opener request's "Quotes from journal entries and None" on a no-chat install is OPEN-CORE's
    line, not this package's. (7) *Leftovers of the split.* A test docstring and two comments still said a bad quote
    costs a sentence or its marks, not the reflection; a negative assertion pinned a wording that exists nowhere;
    `validate.quotes` had no caller; README's module tree had no `search.py`. All gone or corrected.
  - **Open:** whether to add a deterministic "echoes" step (older entries sharing the day's rarer words) if she
    seldom searches; `journal_search` in MCP; whether 480 s is the right budget once real runs are seen; the
    reflection-only hang above; paraphrase, single quotes and HTML as quotation, and keeping a reflection with a bad
    quote (#26); the summaries in a synthesis's source; from the review fixes: a retry that tells the model what was
    rejected, and main's quote excerpt in the catch-up's and the programs' log lines (#26 for the first).
- **WEB-UX-IDENTITY (2026-11-09) — the web app's design system: round 02, "Folio × Night Room".** The owner accepted
  the round-02 prototype (`design/rounds/02-combined/`) with four changes; his verdict is in `design/state.md`, *Round 02
  result*, paraphrased (he liked the sectioned letter from her but not its stamp and wavy lines; he chose the "margin j"
  for the mark; Today, Entries, the entry in all three sidebar modes, dark, Insights and Settings each approved by name).
  `design/DESIGN.md` is now the written language, `web/src/tokens.css` its tokens, `web/src/ui/` its components and
  `/design` draws them. What changes from IDENTITY (2026-10-27), and why:
  - **Her voice moves from Courier Prime to IBM Plex Mono** (400, 400 italic, 500): typed still, but a quieter, more
    even face that sits with Newsreader on warm paper and reads at 13–14.5 px in her margin notes. A round-01 call he
    left standing in round 02. Her ink keeps its four values; `--her-soft` is now mixed in oklab and every ink is held
    at AA on every ground and on her letter's wash (`web/tests/ink.test.tsx`).
  - **The Fraunces figures are dropped**, and **times are no longer typed**: figures are Newsreader (lining, tabular
    where they align) or the interface's sans; her face never sets interface text. Courier Prime and Fraunces leave
    `web/public/fonts`; `tools/web_fonts.py` now cuts only the Newsreader italic. The faces served stay about the
    same: 273 KB before, 272 KB now (Plex Mono is three latin files of 15–16 KB).
  - **No fastening on her letter** (no postmark, wavy lines, clip or tape) and **no dated stamps**, as before.
  - **The theme can be chosen on the device**: System (the default, `prefers-color-scheme`), Paper or Night, kept like
    the ink (`web/src/theme.ts`, `localStorage["journal:theme"]`, `<html data-theme>`), never sent to the server, for
    the same reasons as the ink (DECISIONS IDENTITY, *Her ink is the reader's choice*). The dark roles are written twice
    in `tokens.css` (the media query and `[data-theme="dark"]`); the test holds the copies equal. The browser's
    theme colour follows the choice, and the manifest's is the page (`--pane`, `#fbf8f1`), not the old paper.
  - **The mark is the "margin j"** (round 02, option 01): the in-app `Mark`, `mark.svg` and the installed icons. The tab
    keeps the small `j` (FAVICON), which closes FAVICON's open point.
  - **Layout:** a rail and floating panes on the desk on a wide screen (the rail folds to icons while an entry is open
    and under 1100 px); the page, a top bar and a floating tab bar on a phone. The e2e check that the desktop navigation
    sits in a header (`web/e2e/smoke.spec.ts`) now checks the rail.
  - **Still open, for the route builders of this pass:** the entry's Analysis and Reflection unfolding at the end
    (replacing FRONTEND §1.3's tabs), the write room replacing the + sheet, the sidebar beside an entry. Each is
    recorded with its route when it lands.
- **WEB-UX-ENTRY-TABS (2026-11-09) — the entry has no Entry/Analysis tabs; her readings unfold at its end.** FRONTEND
  §1.3 put an entry's analysis on a second tab. Round 02 drew it as her readings at the foot of the entry instead, and
  the owner accepted round 02 with this call left uncontested (`design/state.md`, *Round 02 result*: among the calls he
  did not contest, which stand and are reversible, Analysis and Reflection unfold at the end of the entry, with no tabs). So the entry page
  (`web/src/routes/entry.tsx`) ends with "Her readings": *What she noticed* (her annotations and her notes) and *her
  reflection on the day*, each a disclosure (`ui/Disclosure`) that unfolds in place; the reflection is read when its
  fold first opens. The data and the empty text are as they were ("Nothing here yet: Ada adds notes after the entry
  settles."); the program summary stays at the end of the document, where it was already shown. Nothing hides the
  composer any more (it was hidden while the Analysis tab was open). The tests that clicked the tab now open the
  folds (`web/tests/routes.test.tsx`, `web/e2e/smoke.spec.ts`, `web/e2e/mobile.spec.ts`).
  The same pass, recorded here as they land with the entry: her chat replies in an entry, folded `<details>` callouts
  until now, stand **in the right margin beside the passage they follow** (`ui/MarginNote`; under the passage when the
  page is under 840 px wide), shown in full, still read-only; the list slides into a **sidebar beside an open entry**
  on a wide screen, in one of three modes the reader picks in the entry bar (titles, dates and dots, none; default
  titles) and that this device keeps (`localStorage["journal:sidebar"]`, never sent); the Entries filters are a
  sentence with menus and a month calendar (`/days`), on the same address as before. **Not done:** Delete keeps its
  question in place and has no Undo, since the server has no undo for a block and a delayed delete would change
  when the file is written.
- **WEB-UX-WRITE-ROOM (2026-11-09) — Write opens a room, not the "+" sheet.** FRONTEND §1 put a sheet behind the tab
  bar's +: Quick note, Voice, Answer today's prompt, Start. The owner asked for immersive, inviting writing (it is
  a writing app) and found the write modal ugly (`design/state.md`, WEB-UX); round 02 drew a room, and
  he accepted it with focus greying on by default left uncontested. So everything that says Write (the rail's lamp, the
  tab bar's disc, the `N` key, Today's *Write now* and *Speak it*, `/today?write=<id>`, an entry's *In the writing room*) calls
  `openWrite` (`web/src/shell/write.ts`), and the shell draws `components/WriteRoom.tsx`: a native modal dialog that
  blooms out of the control pressed, his words large in a real textarea over a mirror that greys every paragraph but
  his own, her letter at its head when he answers, and a quiet start on a new note that offers what the sheet did (the
  prompts still open, the programs to start). The sheet's other jobs keep their writes: a note is `POST /entries`, an
  answer `POST /entries` with `practice`, more for an entry `POST /entries/{stem}/blocks`, through the composer's own
  rules (`useCompose`: the draft per box, the same `client_id` on a retry, the upload reused, the offline line, a `422`
  without Retry). Turning Focus off is a display preference of the device, kept like the ink and the sidebar
  (`localStorage["journal:room-focus"]`, "off" while off; never sent). `QuickAdd.tsx` is gone; the tests that drove the
  sheet drive the room (`web/tests/writes.test.tsx`, `web/e2e/mobile.spec.ts`, `web/e2e/writes.spec.ts`).
- **WEB-UX-INTEGRATION (2026-11-10) — the three route builds as one app.** Merging the entries, write and pages builds
  showed what each had hidden alone, and the pass settled it:
  - **The old sheet is gone.** `web/src/styles/legacy.css` (the pre-WEB-UX rules and the alias block of old token
    names) is deleted: its live rules moved to the components that need them (the done line `.saved` and the offline
    line in `ui/Status.css`, the error under a field in `ui/Field.css`, the place credit in `components/OsmCredit.css`,
    the touch floor for a link on its own line in `styles/base.css`), the rest had no reader. With it went the global
    `section > h2` head (every head is `.book-head`, `.kicker` or a route's own) and its `!important` 16 px floor on
    fields, which had flattened the write room's 21 px box on a phone under its 21 px mirror. A merge had left that
    sheet with an unclosed rule that swallowed every sheet after it; the browser runs caught it.
  - **Route sheets are scoped** under their root class (`.today-page …`): every route's sheet loads on every page, and
    unscoped names collided (`.day-n` in Entries and Insights, `.phase-title` in the Library and the run, `.more`,
    `.actions`, `.confirm`). `design/DESIGN.md`, *Agent guide*, now says so.
  - **One way back** (`ui/BackLink`, `PageBack`): the Library's, the editor's, the run's and the entry's back links
    were three looks; `/design` gets one to Settings. **One page rhythm**: `--page-top` / `--page-foot` in
    `tokens.css` set every page's first and last line; page titles are `.display` at `--t-h1` everywhere but the two
    the system names for `--t-display` (Settings, Insights' week) and Today's numeral.
  - **Settings' save bar is docked**: a bar with its own backing across the foot of the page, the page's last child
    (outside the form; Save names it with `form=`), instead of a pill floating over the steppers' column mid-scroll.
  - **The composer's resting line is Composer's own**: `rest` puts `data-rest` on the form while nothing is in it or
    happening, and `Composer.css` draws the one line on a phone; the entry and the run ask for it. (The entry had keyed
    it on Composer's class names from outside.)
  - **Smaller fixes:** her letter's question fold is 44 px on touch in `ui/Letter.css` alone; Settings' typed stepper is
    `ui/TypedStepper`; a weekday on a Library clock sits in the half of the face the hand is not in; her Markdown
    renders `> ` as a quote (`markdown.ts`, a quote nested at most three deep); a browser that refuses the service
    worker no longer leaves an uncaught error (`pwa.ts`); the rail's *Next from* read is no longer thrown away when he
    moves on before it lands; the 360/390 px sideways check measures against the width the test set, not
    `innerWidth`, which grows with the overflow.
  - **Tests changed on purpose:** presentation only, each in its commit: the transcript-pending word's class
    (`.transcript-pending`, was `.badge.pending`); the save dock is the page's last child; the "Saved: …" line is read
    from the dock; the e2e mobile pass covers `/design` and "Not here" and fails on an uncaught page error; the shots are
    one suite (`web/shots/`: `screens`, `entries`, `pages`, `write`, `shell`, with `lib.ts`) under stable names.
- **WEB-UX-OPEN-FACES (2026-11-10) — main's OPEN-FACES web behaviour, inside the redesign.** Main (OPEN-CORE,
  OPEN-FACES, OPEN-PROGRAMS) moved while WEB-UX was built; its merge keeps main's behaviour and WEB-UX's presentation:
  - **Write now on every Today card**, whatever its state, opens the **write room** on the practice (WEB-UX replaced the
    inline composer it opened on main): the room reads the view (`GET /library/{id}/open`) only then, shows her letter
    (the card's prompt when it was sent, else the view's opener and questions, a lone question shown), the line saying
    which slot the words fill (`.room-fills`), and posts `POST /entries` with `practice` on **Save** (the room's answer
    button was "Send your answer"; beside *Send to chat* a "send" would read as the chat). A view refused (unknown, a
    note) shows the server's reason and no box. *Speak it* stays beside *Write now* on a prompt that waits or is due.
  - **`/today?write=<id>`** (and `/today` as Today's second path, its nav item marked) opens the room once, on the row
    `writeTarget` names (the engine's slot order; now in `components/WriteRoom.tsx`, re-exported by `routes/today.tsx`,
    and the room's own row choice uses it too), or on the practice alone; it leaves the address at once, and the reload
    after a save does not open it again.
  - **Due** rows ("due since 09:00") wait with the open ones under "Waiting for you", and the room's quiet start offers
    them; **Send to chat** (was *Send now*) is on a card to come, due or missed, never when `/today` says `chat: false`;
    a practice turned off keeps both (decision 4). The Library's practice page has *Write now* (`/today?write=<id>`)
    and *Send to chat*, which it leaves out too when the day's quiet read says `chat: false` (main's page has no chat
    flag to read; an addition, the same rule as Today's).
  - **Tests:** main's new web tests are ported to the room's DOM with every behavioural assertion kept (the view asked
    only on open, nothing written on open, its opener, question and fills line, the words and their practice, the
    entry linked, `?write` used once and not reopened after a save (and the view not asked again), the slot order, no
    box for a refused view, no Send to chat without a chat, Write now and Send to chat on a practice turned off — with
    WEB-UX's *Speak it* beside them). Main's app.css lines live in `routes/today.css` (`.pill.due`) and
    `components/WriteRoom.css` (`.room-fills`).
- **WEB-UX-OPEN-PUSH (2026-11-10) — main's notifications, inside the redesigned Settings.** Main's OPEN-PUSH put a
  *Notifications* section in the old Settings page. Merged into WEB-UX, its behaviour is unchanged (`Notifications` in
  `web/src/routes/settings.tsx`, still exported with its `device` and `env` seams; `push.ts`, `sw.ts`, `swCore.ts` as
  main has them, `pwa.ts`'s refused-registration fix untouched by them) and its presentation is the system's: a card
  of its own at the head of *07 This device* (it is about this device, as pairing is), one row with the state in words
  (*On for this device*, *Off for this device*, *Checking this device…*, *Asking the server…*, or why it cannot be
  offered) and *Turn on notifications* / *Turn off* (`ui/Button`, small: a permission prompt and a subscription are
  not a switch that acts at once), the blocked permission and a failed change under it (the filled-mark error line),
  and a second row saying what a notification carries and when nothing is pushed (`push.when: no-chat` with a chat).
  Not in *At a glance*: it would need the subscription read on every load of the page. A tap on a notification opens
  `/today?write=<id>`, which opens the write room (WEB-UX-OPEN-FACES). `web/tests/push.test.tsx` runs unchanged
  against the new markup (every assertion holds); `web/tests/pages.test.tsx` pins where the card stands; the shots draw
  it blocked (headless Chromium's default) and off with the permission not asked yet (`settings-push-blocked`, `-off`).
  Main's docs carried conflict markers from its own merge (AGENTS.md, DEPLOY.md, README.md); they are resolved here
  as open PR #32 resolves them, with its `tests/test_no_conflict_markers.py`.
- **WEB-UX-REVIEW (2026-11-10) — the independent review of the WEB-UX pull request, and what changed.** One blocker,
  eight code points, four of docs and housekeeping, and nits; all taken, with these calls:
  - **One draft, two boxes.** The entry's box and the write room on that entry share `entry:<stem>`; `drafts.ts` now
    tells every box on a key what another box wrote or sent (`onDraft`, same tab), and a box takes it up unless it is
    sending, so neither overwrites the other's words nor sends them twice. While the room is open on an entry its box
    is hidden (kept mounted: a recording in it stays) with a line saying so, and what the room saves there makes the
    page read the entry again (`shell/write.ts`, `onWritten`).
  - **His voice is not dropped by a key.** Escape or Close while recording stops the recording and keeps it (the room
    stays); with a recording not sent the room asks in place (*Keep writing* / *Discard the recording*); while a save
    settles, closing waits. Typed words are kept as the draft, as before. *Speak it* starts the microphone once (the
    room owns it, so a discard or *Write another* does not start it again), and a microphone granted after the room
    closed is let go at once. Only one room at a time: a stray `N`, or a link, while it stands is ignored; `N` does
    nothing on the pairing screens or while composing.
  - **The room's reads are quiet** (`todayQuiet`, `libraryQuiet`, `entryQuiet`, `runsQuiet`, the practice view): they
    never change the offline ribbon or the kept-copy rules of the page behind it.
  - **Today never folds a prompt** (FRONTEND §1.1): her questions stand open on every card, by part, as main had them;
    the test that forbade a fold is back. The entry keeps its fold (`FOLD_ENTRY_QUESTIONS`).
  - **The entry sidebar's "Load more"** keeps a page with the first page it followed, aborts on a newer one, and says
    a failed page with Retry, as Entries does.
  - **Her letter in the room on a phone** rests at three lines with *Read all of her letter* to open it.
  - **Colour.** `--her-soft` is held at AA on every ground, as the ink is; light brown and light green were a touch
    too pale for that on the darkest grounds and are deepened (`#6e3c14`, `#1a523f`). A swatch that names its own
    scheme (a light one on a dark page) now carries that scheme's ink. Every duration in a component's sheet is a
    token (`--d-0`, `--d-5`, `--d-loop` and `--d-breath` are new).
  - **Settings.** A value stepped back to what it was, or to the default while unset, is no change (a default is never
    written into the file by accident); an edit in a row that folded away under its switch is not sent; a locked
    switch is described by its line; a stepper with an open lower bound ("more than 0") can step to any value above
    it. (The test that ties the page's defaults to `config.DEFAULTS` was already there.)
  - **Smaller:** Keep in a question in place gives focus back to its button; Edit from a passage's sheet puts the caret
    in the editor; a sheet leaves on Android's back; the run card says "session 3 of 10" beside a strip that counts
    sessions done; the player says when a recording cannot be played, and its seek bar is 44 px on touch (the mobile
    pass now measures sliders); the room's program list says a failed read instead of offering a program already
    running; a note's words carried into an answer leave no copy in the next note; the Library waits for the chat
    flag before it offers *Send to chat*.
  - **Housekeeping.** The build brief for this pass named one operator's tooling and is gone from the repository; the
    owner's verdicts in `design/` are paraphrased (his exact words are in the deployment's private notes).
  - **Tests changed on purpose:** the read-only document test allows exactly the player's two buttons and the fold's
    head, and asserts no field in her letter; Today's card test asserts no fold; the Library's turned-off test waits
    for *Send to chat*. New tests cover each point above.
- **X-MEMORY (raised 2026-11-09; the owner, 2026-11-11) — the journal's own model calls load the companion's
  memory, and her memory tool is not refused in an off-the-record turn. Accepted.** Every model step (openers,
  annotations, day reflections, week reviews, program reflections and insights, outage replies) runs
  `hermes chat --oneshot` in her profile (`hermes/companion.py`). Hermes loads her built-in memory (`MEMORY.md`,
  `USER.md`) into that call's prompt unless `--ignore-rules` is passed, and `--toolsets none` removes tools, not
  memory. Since X-SCOPE lets her memory hold what was said off the record, an annotation or reflection written
  into an entry may carry it in other words; the quote check only catches a literal quote. Two ways to close
  this were put to the owner, and he declined both: running the journal's model calls without her memory
  (2026-11-09: they keep it; the continuity of her voice matters more), and refusing her memory tool in an
  off-the-record turn (2026-11-11: it is not refused, so "/x remember that…" keeps working). So the limit stands
  as the guarantee words it (README, *Guarantees*): `/x` keeps a message out of what the journal captures, and
  what her memory holds can come back in the journal's model calls. This also answers WEB-DESIGN's open point
  about openers (the one-shot does load her memory). Nothing in the code changes. To revisit: either of the two
  ways above, or a Hermes switch that drops memory without dropping her persona file, if one appears.
- **OUTAGES (2026-11-15) — a breaker across ticks, and a paced catch-up (#42, findings 1 and 2).** Confirmed on
  main first. Each step already deferred its own record on an outage (`outage.py`: retried at most every 30 minutes,
  no attempt used) and stopped at the first one in a tick, but nothing knew of the outage beyond one process
  (`agent._answered`): every step of every tick found it again with a run of its own, each held record on its own
  30-minute clock, so with a few entries waiting a run started on nearly every tick (seven in an hour for three
  annotations alone; `test_outage_breaker.py`, `TickUnderOutageTest`), every opener ran the model and waited out its
  failure, and program reflect phases and bridges asked too. When a model answered, one tick wrote every held
  annotation and analysis and sent them all (`PacedCatchUpTest`), however late.
  - **The breaker** (`outage.gate`, `trip`, `answered`; `recovery.breaker`, on). The state is `outage.json` in
    `state_dir`, read and written under `ledger.locked_state`, since `journal send`, `journal program` and the tick
    are separate processes. The seam is `agent.ask`, the one facade every model step calls, so every caller is
    covered without changing its code: while the breaker is open it raises `outage.ModelHeld`, an
    `AgentUnavailable`, and each caller defers as it did (an opener goes out plain at once instead of after a
    timeout). **What opens it:** a run that timed out (except after another run answered in the same process:
    reflect's rule, a long run and not an outage) opens it at once; a run that failed otherwise opens it only when a
    probe run at once (`outage.confirm`) fails too. When that probe answers, the failure was the request's own (one
    picture, a prompt too long, the vision model down while text works): nothing is held; a fault of the request's
    (`outage.request_failed`: a 4xx other than 408 and 429, or `invalid_request_error`) comes back from `agent.ask`
    as None, a bad answer, so the caller counts an attempt and the work ends at its attempt limit; any other failure
    (a 5xx, a 429, an exit with no code) defers that record alone, as main did. A timeout is confirmed the same way (re-review, 2026-11-15: one request that always runs too long had
    tripped the breaker every 35 minutes for 7 days), unless a run already answered in this process (a long run, no
    outage). The steps that deliver to the chat (the opener, a program's reflect phase and bridge) pass
    `trip_at_once`: any failure opens the breaker with no confirming probe, so a scheduled send goes out plain at once
    rather than up to three minutes later; the cost is that a failure of that one request can hold other work until
    the next probe (5 minutes). A probe that answers also closes a breaker another process opened meanwhile. **The probe:** a fixed question with no tools, no words of his and no context, on a 120 s budget
    (`PROBE_BUDGET`, a picture's description's, the smallest of the deferred steps; a bridge's 60 s falls back to its
    template; the run gets a minute more), run by the next
    ask once it is due: 5 minutes after the outage was found, then 10, 20 and every 30 (`probe_after_minutes`,
    `probe_max_minutes`; the 30 matches the records' own retry); a next probe time further off than
    `probe_max_minutes` (the clock was set back) is due. Any answer, even an empty one, is a model that answered; then the ask that probed goes on
    with its own run. A probe is claimed under the lock (the next probe time is moved first), so two processes never
    probe at once. **A held ask is no try:** `outage.defer` keeps `last_deferred_at` and the first `defer_error`, so
    the record is free the moment a model answers (no 30-minute wait after the outage ends) and the alert after 6
    hours and the give-up after 7 days count from `deferred_since` as before. The record whose own run found the
    outage is no different (`outage.waiting(rec, now, cfg)` reads the breaker: a try after `down_since` does not wait
    while it is open, and a try before the last `answered_at` does not wait once it closed), so the work comes back
    oldest first. `reflect.run` goes on past a held ask (it ran nothing and is not counted against the pace), so
    every due analysis gets its `deferred_since` and stays due through a long outage instead of leaving the
    always-due window (yesterday, this week) unmarked. `failure_reason` keeps a held
    message's reason only when it has the shape of its own output (`agent._MADE`), else says `held`. `journal
    status` shows the outage; the tick's log has a line when it begins and ends. `adapter: none` with no command
    (`NoCompanion`) opens it too: nobody answers, and status saying so is right.
  - **The paced catch-up.** Each model step (annotations, picture descriptions, day reflections and week reviews)
    makes at most `recovery.catchup_per_tick` (2) model calls a tick, oldest first. This counts fresh work as well
    as deferred work, on purpose: with the breaker only the first record of a step is ever tried during an outage,
    so most held work carries no deferral mark, and a limit on marked records alone would let it all through in one
    tick. A normal day rarely needs more than two of a kind in one tick; the third waits five minutes. It also keeps
    a recovering tick from holding `tick.lock` for an hour (a scheduled prompt is skipped while it is held). The limit
    is per step, not shared across steps (simpler to reason about; at most three steps' worth a tick). Program
    syntheses and the outage catch-up reply were already one at a time and are unchanged.
  - **What goes to the chat** (`outage.chat_room`): annotation replies and analyses go at most
    `recovery.sends_per_tick` (2) a tick and `sends_per_hour` (4) an hour, counted from the ledger's `sent_at` of
    those two and the catch-up replies (the catch-up counts toward the limits but is never held by them; no new state; a tick's steps share one `now`, so "this tick" is `sent_at ==
    now`), oldest first within each kind; annotation replies go before analyses because their step runs first (the
    two are not merged into one queue). **Stale:** one more than `recovery.stale_hours` (24) late (an annotation reply
    after his newest words in the prompt; an analysis after its period's fallback time) is not sent: it is marked
    `skipped: "stale"` with `skipped_at` and a log line, and stays in its file. The rule holds always, not only after
    a model outage: a tick that did not run for a day sends nothing stale either. Staleness applies to the chat
    only; the work itself is still written into the files up to the existing 7-day give-up (his record stays
    complete). Prompts, interrupts and program phases are on his schedule and are neither counted nor held; the
    catch-up reply (one per outage, its own 48-hour limit) is never held but is counted, being a message the engine
    sends of its own. Privacy is unchanged: pacing and
    staleness only hold back or drop sends that already existed; the probe reads no chat and sends nothing;
    annotation replies and analyses are not prompt sends, so they end no `/x` window, as before.
  - **The catch-up's evidence:** `recovery.run` counts its own failed run as a sign of an outage (`outage_seen`) only
    when the breaker is open after it (a probe found no model either) or switched off; a run that failed while a
    probe answered is no evidence, so a turn that failed for another reason gets no "I was offline" reply.
  - **The independent review (2026-11-15)** found the first version opened the breaker on any failure (a request of
    its own reopened it on every retry for up to 7 days), probed on 45 s while real steps had 60-300 s, trusted a
    probe time set by a clock that later went back, held the reflect step after its first held ask, put the record
    whose run found the outage last after recovery, set `outage_seen` on a held ask, and parsed `outage.json` outside
    the tick's per-step guard. Each is changed as above (and `_outage_news` and `outage.probes` read a damaged file
    as nothing).
  - **Tests changed on purpose:** `test_outage.py`'s `AskTest` runs with the breaker off (it tests what one run
    gives; `BreakerTest` covers the breaker), and its reflection written three days late is no longer sent (stale);
    `test_config.py`'s no-companion test uses a temporary state dir (the breaker writes there; it used a fixed `/tmp`
    path); after the review, the probe counts in `test_outage_breaker.py` include the probe that confirms an outage,
    its recovery-order tests expect the oldest first, and `test_recovery.py`'s "a deferral is the evidence" opens the
    breaker first, as the real ask does.
  - **Open, for the owner:** whether file work should go stale too (an annotation written into an entry four days
    late is kept now); whether the companion should be told of replies skipped as stale (the "no chat" skips are
    counted for her by `standing.without_chat`; stale ones are not); the probe is a one-shot in her profile, so it
    loads her memory (X-MEMORY) and leaves a session like every model step, at most about 50 a day in a full-day
    outage, plus one each time a run fails while the breaker is shut; an annotation whose run fails with a provider
    error while the probe answers is deferred and alerted as "unreachable" after 6 hours, the wording main used. Findings 3 (annotations wait from the first capture, not for quiet) and 4 (`guard.escalate_to` leads
    nowhere) are confirmed on main and stay open in #42 for their own pull requests.

- **PROGRAM-KINDS (the owner, 2026-11-10) — two kinds, practice and program; "situational" is no longer a kind**
  (issue #1). Decided in conversation. Recorded here with what the code on `main` does today (read at `0d46f1b`, after
  the OPEN-PROMPTS packages merged), the definition keys proposed for it, what it revisits and the order of the
  packages. **Nothing here is built:** this entry changes no code, no built-in file and no golden, and PRACTICES.md
  stays the format until the first package lands.
  - **The owner's decisions (taken).**
    1. **Two kinds: practice and program.** "Anything with a sequence is a program", at any scale: phases within one
       sitting (conversation prep, a thought record) or sessions across days (fix-life). A practice is one message
       that comes back; the chat after it is free conversation, not a sequence: nothing in a practice's definition
       waits on an answer. "Situational" stops being a kind.
    2. **One architecture, and settings instead of a kind.** A program of one session and a program of ten are the
       same thing. What differs between them is not shape but three settings any program can carry: (a) whether an
       unfinished run holds the one-program slot, (b) whether and when an unfinished run expires, (c) whether a
       finished run compiles insights. No behaviour is derived from how many sessions a program has.
    3. **A — a program holds the slot only when its file says so.** The shipped one-off programs (conversation prep,
       the post-session debrief, later ones such as a thought record (dropped 2026-12-03, ONE-SESSION-PROGRAMS)) are set not to hold it, so they always work
       while fix-life is unfinished.
    4. **B — a phase that a one-off interrupted is not sent again by the engine.** He types `/start fix-life`.
       Manual, as a program is taken up everywhere else.
    5. **`kind: situational` keeps working** as another spelling, so the files he has do not break; it stays for
       good (open point 7, below). "Situational" survives at most as a group label in the Library.
    6. **A program can be run again later** (fix-life in two years): a finished run never stops a new one.
    7. **Later, as separate packages** (the order is below): programs on a schedule, a schedule by interval, one
       entry file per day for a check-in that comes often, a mood line in the today block, one `settle:` notion
       shared by practices and runs, then the content of issue #1.
  - **What `main` does today** (`file:function`). Decision 2 describes the code as it is: a situational definition
    loads as a `Program` with one session (`programdefs.parse_situational`), and `Program.situational` is only
    `kind == "situational"`. What reads that flag:
    - *The slot.* `programs.blocking` (asked by `programs.one_at_a_time`, from `programs.start` under the tick's
      lock): a situational definition is never stopped and never stops another. The chat's `/start`
      (`commands._busy`), the web's `POST /runs` (`serve/writes._one_at_a_time`) and `journal_program propose`
      (`programview`) pre-check the same function.
    - *Insights.* `programs.complete_session` compiles after the last session only when the program is not
      situational, and `commands._program_start` does not take `/start <id> insights` for one. `programs.insights`
      itself does not look at the kind: `journal program insights <run>` has no refusal for a situational run.
    - *The entry's name.* `programs._entry_stem`: `<date>-<id>` for a situational run, `<date>-<id>-sNN` for a
      program's session, the next free `-N` when another run has the name. `entries._ENGINE_NAME` reads both.
    - *Expiry is already a key, not the kind.* `programs._expired` reads `prog.expires_hours` and nothing else, and
      `_step_run` and `start` close a run idle that long (`_expire`; a run on a break too). The kind decides only
      whether a file may say it: `expires_hours` is in `programdefs.SITUATIONAL_KEYS` and not in `PROGRAM_KEYS`, so a
      `program.md` that carries it is refused ("unknown key").
    - *More than those four.* The default `advance` (`programdefs._common`: `settle` for a program, `next` for a
      situational definition). The keys a file may carry, in two lists that share only the common ones: only a
      situational file takes `expires_hours`, `annotate`, `after` and a session's own keys (`role`, `mission`,
      `quote`, `minutes`, `framework`, `slot.*`); only a `program.md` takes `sessions`, `pace`, `phases_of`,
      `debrief`, `insights`, `sources`. Where a definition may live: one file only when it says `kind: situational`
      (`library._read_programs`); one file that says `kind: program` is read as a practice and refused
      (`library.parse`). The session number in headers and labels (`compose.phase_header`, `interrupt_header`,
      `summary_html`; `programview.block`; `standing.program_text`; `status`; the skill's list) and `/start <id> N`
      (`commands._program_start`). The quote and the text before the first phase, which a situational file may
      carry and which are never sent (`compose.phase_parts`). The "still open" line after a run ends
      (`programs.complete_session`, `commands.abandon_reply`). `programdefs.shape`, which a save under a live run is
      compared by. And the `kind` the API gives the web app (`serve/api._program_item`; `web/src/labels.ts` and
      `routes/library.tsx` read `"situational"`) and `journal_program` gives the companion
      (`programview._offer`).
    - *Running a program again works.* `programs.start` looks for the program's run with `current_run`, which reads
      `active_runs` (status `active` or `paused`); `complete_session` sets `completed` after the last session, so
      the next `/start` finds none and begins a run with a new id, its own entry names (`_entry_stem`) and its own
      insights document (`programs.insights` takes the next free name). `blocking` reads `active_runs` too, so a
      finished run holds nothing (ONE-PROGRAM-RUN (5)). Pinned for an abandoned run (`tests/test_programs.py`,
      `test_abandon_then_start_begins_a_new_run`) and for another program after a finished one
      (`tests/test_one_program.py`, `test_finishing_it_frees_the_slot`). No test starts the same program after its
      own finished run: read from the code, not pinned, so the first package adds that test.
    - *Only practices are scheduled.* `library.Library.scheduled` returns enabled practices with a slot and
      `schedule.slots_due` asks nothing else; `schedule.*` is an unknown key in a program's or a situational file,
      and `library.fork` refuses a schedule for anything but a practice. The only timed sends a program has are a
      `schedule` phase's interrupts (`schedule.oneoffs_due`). A slot is `HH:MM` with an optional weekday
      (`library._slots`): there is no interval.
  - **Where what was said and the code differ.**
    (1) *Expiry needs no new setting* (above): the engine already reads it from any program; only the parser keeps
    it out of a `program.md`.
    (2) *The flag switches more than the slot, expiry, insights and the entry's name* (above). Of the rest, the
    default `advance` is behaviour, so the alias has to carry it.
    (3) *`after:` does nothing.* `programdefs.parse_situational` stores it and no code reads it. The debrief is
    offered because fix-life's `program.md` says `debrief: post-session-debrief` (`programs.complete_session` files
    the notebook follow-up). PRACTICES.md §1.5 says `after: fix-life` "lets the engine offer it"; it does not. (Dropped:
    open point 5.)
    (4) *`sources:` cannot be written in a one-file definition today* (unknown key), and in a `program.md` nothing
    reads it: it is a line for whoever reads the file. The lineage issue #1's content is to carry waits on the first
    package.
    (5) *Decision B is not new.* PHASE-RESEND-MANUAL (2026-10-29) took it for a situational session, and
    `programs.still_open_line` is its built form. The decision of 2026-11-09 it was likened to (5 in *Owner's
    decisions 2026-11-09*) is about a chat configured after a program began with none: the same manner (`/start`),
    another case. What is new is its reach: any program that does not hold the slot.
    (6) *"Decision 1's three kinds" is PRACTICES.md's Decision 1.* Row 1 of this file's table is the settle rule and
    is untouched.
    (7) *Issue #1 reads differently.* It lists a thought record under "practices to add alongside" and names
    neither boundary setting nor conflict resolution. Under decision 1 a thought record is a program. The issue's
    text is corrected (open point 8).
  - **Decided 2026-11-15, not built: the three settings as front-matter keys.** One rule for all three: a setting is off
    unless the file says it.

    | Setting | Key | Values | A file that does not say | Today |
    | --- | --- | --- | --- | --- |
    | (a) holds the slot | `one_at_a_time` (new) | `true`, `false` | `false`: never refused, never refuses | by kind: a program holds it, a situational definition does not |
    | (b) expires | `expires_hours` (as it is) | a positive number | never expires | the same key and the same code, allowed only in a situational file |
    | (c) insights | `insights` (as it is, one value more) | `none`, `compile`, `compile+synthesis` | `none` | `compile` for a `program.md` that does not say; never by itself for a situational run |

    - **`one_at_a_time: true` is the rule of ONE-PROGRAM-RUN, said in the file.** While such a program has an
      unfinished run, the start of another such program is refused, and it is refused while another's is unfinished.
      A program without it is exempt both ways, as a situational session is today. The name is the rule's own
      (`programs.one_at_a_time`; "only one program runs at a time" in the refusal). "Slot" is kept out of the key on
      purpose: the word already means a schedule slot (`slots.py`) and a prose slot (`slot.<name>:`).
    - **`expires_hours` needs only to be allowed in every program's file.** Two things to know when a program that
      holds the slot carries it: idle time is counted between sessions and on a break too (`last_activity`), and
      `blocking` does not ask `_expired` (as `session_in_progress` does), so a run past its hours would still refuse
      another program until the next tick closes it. The first package makes `blocking` ask.
    - **`insights: none` compiles nothing by itself.** `/start <id> insights` and `journal program insights` compile
      on request, for any program.
    - **One key list.** Every program file takes the union of today's two lists. `sessions`, `pace` and `phases_of`
      belong to a program with session files. A session's keys go in the file that holds the phases: the session
      file, or the program's own file when it is one file.
    - **Two layouts, one kind.** A program is one file (`<id>.md`, its phases in it: one session) or a directory
      (`<id>/program.md` with `sessions/`). `kind: program` is read in both. The layout decides nothing but what
      follows from having session files: the entry's name (below), "Session N of M" in headers and labels, and
      `/start <id> N`.
    - **`kind: situational` is `kind: program` in one file**, read with what a situational file gets today wherever
      it does not say: `advance: next` (a program's default stays `settle`), no hold on the slot, no insights by
      itself, `expires_hours` as written. Under the defaults proposed here that is one default apart from a one-file
      `kind: program` (`advance`). A key the file does say wins. `journal doctor` and `practices validate` name it as
      the old spelling, as a note and not a problem. The built-ins are respelled in the first package, not here:
      fix-life gains `one_at_a_time: true` (it already says `insights: compile`); the two one-offs say
      `kind: program` and keep their `advance: next`, `expires_hours` and `group: situational`.
    - **The "still open" line for every run that ends.** Decision B's line (`programs.still_open_line`) is said today
      only when the run that ends is situational. Under the keys it is said whenever a run completes or is abandoned
      while another is mid-session; a run that expires still says nothing. The cost ONE-PROGRAM-RUN (6) named stays,
      now for any program that does not hold the slot: started while another is mid-session it becomes the newest
      prompt, so the other's open phase no longer takes the next message (`capture.superseded`), and under
      `capture.mode: arm` an untargeted message after it is not saved. `/start` is the way back.
  - **Decided 2026-11-15: the entry's name follows the layout, and no file is renamed.** A program in one file writes
    `<date>-<id>.md`; a program with session files writes `<date>-<id>-sNN.md`, with one session listed too. That is
    what each existing definition writes today, so every entry in a journal keeps its name and every definition
    keeps producing the names it produces now; `entries._ENGINE_NAME` already reads both shapes. The other choice,
    `-s01` for every program, would give conversation prep two name shapes across the release, to no reader's
    benefit. No key for it: a name is not a setting.
  - **What this revisits (when built, not before).** PRACTICES.md's Decision 1 ("Three kinds, one engine path")
    becomes two kinds, and its §1.3–1.5, §4.1 ("A situational run writes…"), §4.2 and §7 are rewritten then.
    ONE-PROGRAM-RUN's "situational sessions are exempt both ways" becomes "a program holds the slot only when its
    file says `one_at_a_time: true`"; its rule, `Busy`, the refusal's words and `/abandon` stand.
    PHASE-RESEND-MANUAL stands, with the wider reach above. README *Programs*, API.md's `kind` values and
    FRONTEND.md's groups follow. The web app reads `kind: "situational"` from the API, so the first package either
    keeps that value on the wire for a release or changes server and client together, with a CI build of `static/`.
    The Library's "Situational" group needs nothing: it comes from the file's `group:` line. The tests that write
    `kind: situational` files (`tests/test_one_program.py` and others) keep passing through the alias, unchanged:
    that is the alias's test.
  - **Packages, in order** (each its own branch and PR; none designed here).
    1. **PROGRAM-KINDS:** the keys, the alias, `kind: program` in one file, the built-ins respelled, the docs
       rewritten. With it, from the open points decided below: a one-file program's text before phase 1 and its
       `quote:` go out with phase 1 (the shipped one-offs carry neither, so no golden changes); `after:` is dropped
       and `practices validate` names it as unused; the `journal doctor` and Library notes for a program with no
       `one_at_a_time` line; and the "still open" line for every run that ends. Gateway and tick side; the web app
       too if the wire value changes.
    2. **Programs on a schedule.** Only practices can be scheduled today. Its own question: what a scheduled program
       does when its time comes while a run is unfinished.
    3. **A schedule by interval** (hourly), beside `HH:MM` and a weekday.
    4. **`entry: day`:** one entry file per day for a check-in that comes often, instead of one per slot
       (`entries.stem_for`).
    5. **A mood line in the today block.**
    6. **One `settle:` notion shared by practices and runs.** Today the word names only a program's advance
       (`advance: settle`, `programs.settle_minutes`); a practice has `collapse_hours` and the annotation wait, a
       run `expires_hours`. Which of those it gathers is that package's to say; `expires_hours` stays until then.
    7. **Issue #1's content,** a thought record (CBT reframing; later dropped by the owner, ONE-SESSION-PROGRAMS), boundary setting and conflict resolution first:
       written fresh and neutral, each one's lineage in its `sources:` line. It needs package 1 only (one file,
       `kind: program`, `sources:`); the issue's longer candidates wait on 2 and 3 where they are timed (a prompt a
       day, a revisit after three months).
  - **The open points, decided (the owner, 2026-11-15; 7 and 8 left to his delegate, who took them).** The proposals
    above stand as written, with these answers:
    1. **The key's name:** `one_at_a_time`.
    2. **A file that says nothing gets off, for all three** (holds the slot, expires, insights). The cost named in the
       proposal is accepted: an edit of fix-life made before the release stops holding the slot and stops compiling
       insights by itself until it says so. `journal doctor` names each program directory of his with no
       `one_at_a_time` line and what to add, for the alias's release, and the Library reads "the default has changed
       since you edited it" where BUILTIN-EDIT has the default on record.
    3. **`advance` for a one-file program that does not say:** `settle`, one default for the kind. Both shipped
       one-offs say `advance: next` themselves; the alias keeps `next`.
    4. **The entry's name follows the layout,** as proposed; no file is renamed.
    5. **`after:` is dropped from the format.** The program's `debrief:` line stays the one link from a program to
       its debrief. A file that carries `after:` is still read and the key ignored; `practices validate` names it as
       unused, as a note and not a problem.
    6. **The text before the first phase of a one-file program, and its `quote:`, are sent with phase 1,** as a
       session file's are.
    7. **The alias stays for good** (the delegate's call): `kind: situational` is read as `kind: program` in one file
       with the defaults listed above, and `journal doctor` keeps naming it as the old spelling. Taking it out later
       is a decision for this file.
    8. **Issue #1's text is corrected** (the delegate's call): the thought record is filed under programs, and
       boundary setting and conflict resolution are named, in the order the packages above give.

- **ANNOTATE-QUIET (2026-11-15) — annotations wait for quiet: `annotate_after_minutes` from his newest words, not his
  first (#42, finding 3; the owner, 2026-11-15).** `tick.annotate` waited from `captures[0]["at"]`, the first
  capture, and an annotation once written is no longer pending, so words he added after minute 20 never got one
  (captures at +0 and +15: annotated at +20 from the first words alone). It now waits from the newest capture of any
  prompt filed in the entry (`tick._last_words`, over the existing `_newest_words`: by time, not list order; a
  program session's phases share one entry, so its wait runs from the last phase's words). The alignment with her
  chat reply (`context.companion_reply_after` from the first capture, OPEN-PROMPTS rule 9) is unchanged, and so is
  the reply's staleness (already measured from his newest words). README *Configure* and *Architecture* and the
  skill say "after his newest words". Tested in `test_annotation_replies.py` (`AnnotateQuietTest`).
  - **What counts as his newest words:** captures only, the replies the hook, the sweep and a face record, plus
    the recordings and pictures `conversations.py` files on the entry's prompt. His text lines in the chat that
    follows (written into the entry by `conversations.py`) are not captures and do not move the wait, as before.
  - **Not built, open for the owner: words after the annotation is written.** Once an entry is annotated, later
    words (minute 40, the next morning) still get none. Re-opening it is a design question, not this fix: the
    annotations would be rewritten (`entries.write_annotations` replaces the section, so her earlier notes go, and
    the guarantee is that her words are never edited on any surface; the engine rewriting them is a new case) or a
    second set appended; the reply already sent to the chat would be followed by a second, or not; `annotated_at`,
    `annotate_attempts` and the notebook's follow-ups would need a rule for a second round. Waiting for quiet
    covers the common case (he writes in bursts within minutes); a later return to the entry is left to the day
    reflection, which reads the whole entry.

- **ESCALATE-WORDING (2026-11-15) — nothing promises an escalation to `guard.escalate_to` (#42, finding 4, its first
  half; the owner, 2026-11-15).** Three places promised that the person named in `guard.escalate_to` would be asked
  or would look into it: the guard's refusal (`guard.refusal`: "or ask {escalate_to} to look into it"), the skill
  (`hermes.skill_tokens`: "or offer to ask {escalate_to}" when something looks broken, "ask {escalate_to}" for
  changing times or questions) and a slash command that failed (`commands._failed`: "{escalate_to} can look into
  it"). Nothing carries a message to that person: the companion has no tool for it, and the journal's chat is his
  personal chat. Each now names them as who looks after the setup and asks for nothing: the refusal says "tell
  {user} what you found; {escalate_to} looks after the setup" and the skill "… what you saw; …", the change line "tell {user} what to change
  ({escalate_to} looks after the setup)", and a failed command "{escalate_to} looks after the setup; `journal
  doctor` can say why" (the doctor hint now stands in both cases). With `escalate_to` empty the person is not
  mentioned, as before. Names come from config. `test_escalate_wording.py` checks every place, with the person set
  and unset, against a list of promising words. **Tests changed on purpose:** `test_hermes.py`'s rendered skill and
  `test_engine.py`'s `test_refusal_names_people_from_config` expected the old phrases and now expect the new. No golden,
  built-in or install-scan pattern is touched.
  - **Next, its own package (decided, not built here):** a real route, a companion tool that files a short report
    for the operator's ops channel, refused under `/x`, at most one a day. When it lands, the wording can point to
    it.

- **STALE-COUNT (2026-11-15) — the companion is told how many sends were skipped as too late (the owner,
  2026-11-15, on the question OUTAGES left open; #42).** OUTAGES skips an annotation reply or a reflection send more
  than `recovery.stale_hours` late (`skipped: "stale"`), and nothing told her, so a reply she had "written" never
  reached him and she could not say so. As for the "no chat" skips (OPEN-PROMPTS decision 3, `standing.without_chat`),
  `standing.too_late` counts them for her where things stand: the pack ("- After an outage: 3 replies to his entries
  and 1 reflection weren't sent, too late; they are in the entries.") and the today block (the same, short). Counts
  only: no entry id, no words of his or hers is read or shown (the marks are read from the ledger). The pronoun comes
  from config.
  - **Which skips, for how long:** those whose `skipped_at` is within a day of now (`STALE_SHOWN`, as
    `NO_CHAT_SHOWN`). The skips come in the ticks right after an outage ends, so the line is in the first openers and
    the first threads' today blocks after it, then goes, and an older outage's skips are not said again. A
    `skipped_at` more than five minutes ahead of now (a clock error, `_FUTURE`) or unreadable is not counted; a
    count that cannot be made costs the line, never the pack.
  - **Wording, the delegate's call:** "replies to his entries" for annotation replies (the owner's own example), and
    "after an outage" though the stale rule also holds for a tick that did not run for a day (that is an outage of the
    engine). The later catch-up message (the owner's decision 1 on #42: one message when the model is back, in place
    of late replies) will change what goes stale; this count stays the record of what did not go.
  - **Fences:** `standing.py` gains no import; serve and mcp do not import it (`test_serve_fence.py`,
    `test_mcp_fence.py` pass unchanged). Tested in `test_standing_stale.py` and, end to end through
    `tick.reply_annotations` and `reflect.send`, in `test_outage_breaker.py`.

- **FOLD-RETRY (2026-11-22) — a failed fold heals on its own over a day; one that never can is given up at once, and
  says so in `fold_gave_up`.** A fold that failed was tried on each of the next ticks, `FOLD_ATTEMPTS` (6) in all, so
  about half an hour: a token helper or network outage longer than that left the message unfolded for good, and a
  message that could never be edited (gone, past its edit window) spent the same six tries. Seen on a live install: a
  token helper that printed nothing on two ticks five minutes apart (the third folded), and a connection reset. And a
  fold that went through after failing kept its `fold_error` and `fold_attempts`, so the record read as a failure.
  - **The stretch:** the wait doubles from five minutes (`FOLD_RETRY_MINUTES` = 5, 10, 20 … 640), so nine tries
    (`FOLD_ATTEMPTS`) over about 21 hours from the first failure. A night's outage of the token helper or the network
    heals by the morning, the error log gets at most nine lines a prompt rather than one a tick, and after a day the
    fold is cosmetic (the next prompts have gone out). A retry is due a minute early (`FOLD_SLACK`), so a tick that
    starts a few seconds soon does not slip five minutes. The record keeps `fold_attempts`, the last `fold_error` and
    `fold_retry_at` (when it is next due); nothing else about the fold changed: what is folded, `needs_edit` (still
    "the next due tick folds it"; a reply that lands mid-edit keeps it), and the edits made outside the ledger lock
    with one locked write after each.
  - **Never what cannot succeed:** `ports.ChannelError.permanent` (false by default; another channel says so only if it
    knows). `TelegramError` is permanent for what the Bot API refuses about the message itself, a `Bad Request` (a
    message to edit not found, one that can't be edited, `MESSAGE_ID_INVALID`) or a bare HTTP 400. Not for a refusal
    of the whole chat: `Forbidden` (the bot blocked or kicked, the user deactivated, a bare 403) and the `Bad Request`
    texts about the chat (`chat not found`, a group upgraded, rights the bot lacks, `CHAT_…`, `PEER_ID_INVALID`).
    Those fail every message alike and pass when the chat is open to the bot again, so they are retried and hold the
    others back like any failure that may pass; classed permanent, one blocked bot gave up every due fold in one
    tick, beyond recovery once unblocked (and, with the ops notice, one notice a fold for one event). Nor for a token
    that could not be had, a network error, a 5xx, `Too Many Requests`, or `Unauthorized` (a token the operator can
    fix inside the day). The delegate's call: any other 400 for an edit is the same request failing the same way, so
    it is not retried.
  - **The give-up field, for the operator notice (`feat/ops-notice`): `fold_gave_up`** on the prompt record,
    `{"at": <ISO time>, "reason": "permanent" | "attempts", "attempts": <n>, "error": <the channel's error text>}`.
    Set when a fold is given up; the record is then closed as before (`collapsed_at`, `needs_edit` false) and the
    message stays as sent. A `permanent` give-up is never tried again (a later reply that sets `needs_edit` does not
    reopen it). An `attempts` give-up gets one more try each time a reply of his is captured to the prompt after it
    (`fold_gave_up_captures`, the count of his replies at the give-up, beside the field so its shape stays four keys):
    the reply is when a fold matters again, and the outage that spent the nine tries may be long over. That try
    failing gives the fold up again (`fold_gave_up` rewritten: a new `at`, `attempts` one more, the new error) and
    records the new count, so it cannot loop: at most one try a reply. It going through clears every fold field.
    (Changed from the first cut, where any give-up blocked for good, on review.) Only a new send of the same prompt
    (`send_prompt`'s re-send) clears it with the other fold fields (`tick.FOLD_STATE`), since that is a new message. The error text names no secret (`ChannelError`). A
    given-up fold is no `Alert` (the tick still exits 0): it is cosmetic, and the operator's signal is the notice
    that PR builds on this field. The give-up's log line says "fold failed … given up", so it is in `errors.jsonl` too.
  - **No storm:** one try a prompt a due tick; and after a failure that may pass, the other folds due that tick wait
    for the next one, untried and with no attempt spent, since a missing token or a dead network fails them all the
    same (each try of a token helper can take 30 + 60 seconds under `tick.lock`). A permanent refusal holds nobody.
    The oldest due fold goes first; the others get their turn while it waits. **When the channel comes back:** an
    edit that goes through makes every fold waiting out a backoff due on the next tick (`fold_retry_at` set to now),
    so one that failed in the night is not left until its 320- or 640-minute wait ends; still one try each a tick,
    and a fold that failed in that same tick keeps its own wait.
  - **A fold that goes through** clears `fold_attempts`, `fold_error` and `fold_retry_at`. Records mid-retry from
    before carry on from their count on the new schedule; records closed by the old give-up stay closed.
  - **Not touched:** the token command and any deployment's config. What the code says about "token_command printed
    no TELEGRAM_BOT_TOKEN (two attempts)": `telegram.resolve_secret` ran the command twice (30 s, then 60 s timeout),
    both finished in time, and neither stdout held a `TELEGRAM_BOT_TOKEN=` line nor exactly one line without `=`. The
    exit status and stderr are not read, so a helper that failed (an exit status with its reason on stderr, such as
    the secret store unreachable) reads the same as one whose output changed shape. Each tick is a fresh process and
    the token is cached per process only, so every tick that sends or edits runs the helper. Taken on review: a
    helper that exits non-zero now says so, "token_command exited with status N and printed no TELEGRAM_BOT_TOKEN
    (two attempts)" (the last run's status), which tells the two apart. Never its stdout or stderr, which may hold the
    secret. Unchanged: one bare stdout line is taken as the token whatever the exit status.
  - Tested in `test_fold_retry.py` (a missing token healing on a later tick, a refusal given up at once and never
    tried again, the nine tries and their doubling waits inside a day, one try a tick across three failing prompts,
    a refusal not holding the others, a re-send clearing the fold's account, which texts are permanent; and after
    review: a blocked bot giving up none of three folds and holding all but one, an `attempts` give-up getting one
    try a reply and a `permanent` one none, a fold that goes through making the waiting ones due, `message is not
    modified` counting as folded, the helper's exit status and nothing it printed).
    **Test changed on purpose:** `test_engine.py`'s `FoldRetryTest` folded at one fixed time `FOLD_ATTEMPTS` times;
    it now steps to each retry's due time.

- **HERMES-TOOLSETS (2026-11-22) — "no tools" is `-t no_mcp`, and a refused request holds nothing.** Hermes moved
  every one-shot into its gateway, whose `gateway/session_policy.py` `_resolve_toolsets` refuses a pick naming an
  unknown toolset (`invalid_params`, "unknown or invalid toolset name") before any model runs; the CLI before it
  warned ("Unknown toolsets: none") and ran with none. The engine says "no tools" with `toolsets="none"` (annotations,
  picture descriptions, the catch-up, program reflect phases, bridges and syntheses, and the outage probe), so from
  the upgrade every such step failed with exit 1. The probe asked the same way, so OUTAGES' confirming probe failed
  too and opened the breaker, and every later probe failed again: everything was held (openers plain, annotations
  deferred) with no model down. OUTAGES' "a fault of the request's comes back as None" did not apply: the refusal is
  no HTTP 4xx and no `invalid_request_error`, so `failure_reason` read only `exit 1`, and in any case the rule asks a
  probe first, which shared the fault.
  - **The name.** Checked in Hermes' source and in process (a temporary `HERMES_HOME` with this repo as its one plugin,
    lazy installs off): `none` is refused; an empty pick and `no_mcp` (the sentinel `saved_toolset_resolver` accepts)
    both resolve to no toolsets; `journal_read` resolves to `journal_search` alone. `no_mcp` is used: the older
    Hermes did not know it and ran with no tools, as with `none`, while an empty pick there meant the profile's
    default tools. The engine keeps "none" as its own word (a custom `agent.command` still receives it); the Hermes
    adapter maps it (`hermes/companion.py` `NO_TOOLS`, `hermes_toolsets`). Pinned by
    `tests/test_hermes_argv_contract.py`: every `toolsets=` value in `src/journal` maps to a name in a mirror of
    Hermes' rule (kept in sync by hand, like `test_install_scan.py`), a fake `hermes` that refuses as the gateway
    does, and an opt-in `LiveHermesTest` (`JOURNAL_HERMES_AGENT=<checkout>`) that asks the real `_resolve_toolsets` in
    a child process. The core still imports no Hermes (`test_purity.py`).
  - **A refused request** (`outage.RequestRefused`, an `AgentUnavailable`): `failure_reason` reads `invalid_params`
    only right after Hermes' own copy ("couldn't start the model connection:") and the refused field's name; the
    detail after it, which echoes what was sent, is never read. `agent.ask` then runs no probe, never trips the
    breaker (`trip_at_once` included), writes one `errors.jsonl` line (`mode: "model"`, "model request refused
    (exit 1: invalid_params, toolsets): …"), and raises: the caller falls back as for an unavailable model, for that
    record alone. **Chosen over a bad answer (None)**, which OUTAGES gives an HTTP 4xx: a refusal is the engine's
    or the agent's setup, the same for every request until a deploy fixes it, so counting attempts would drop his
    annotations within the hour, while deferring keeps them for the 7-day give-up and they are written once the fix
    is in. The cost: while a refusal lasts, each deferring step retries its first record every 30 minutes (a
    refused run is cheap: no model) and adds a line each time; the alerting that would notice it is the
    ops-notice package's. `recovery.run` does not count a refused run as a sign of an outage.
  - **A refused probe** says nothing of the model. In `gate` (the breaker open) it closes the breaker without saying
    a model answered (`outage.release`: `last.released_at`, not `answered_at`, so records tried before it keep their
    own 30-minute clock) and the ask runs; in `confirm` (a run failed with the breaker shut) it opens nothing and the
    run's record defers alone. Without this, any future refusal of the probe's own request would hold every model
    step for the whole outage window again. The cost: while the probe is refused, a real outage is found again run
    by run (the behaviour before the breaker), not held.
  - **Not done here:** alerting on refusals or a long-open breaker (the ops-notice package). The upgrade's other
    effects on the plugin were not audited; a temporary-home probe saw the plugin's load overrun Hermes' default
    10-second `plugins.load_timeout_seconds` on a cold start (its registrations then ignored); a deployment's logs show
    the same now and then since before the upgrade. In a process where that happens `journal_read` is unknown, so a
    reflection's pick is refused: it now defers alone with its `errors.jsonl` line instead of opening the breaker.
    The load time itself is left open (raised here, not decided).

- **OPS-NOTICE (2026-11-22) — the journal tells its operator when it breaks, in code, through GitHub issues (the
  owner: maintenance mode with nobody watching; the channel, GitHub issues, his choice; #42, "a real escalation
  route").** From 2026-11-17 every model call failed for five days (a Hermes upgrade refused a parameter): the breaker
  stayed open, every opener went out plain, and nothing told anyone. The tick's own alerts reach nobody: an exit 1
  goes to the cron's failure delivery, which defaults to the journal's chat (broken when sends fail, and his personal
  chat in any case), and `errors.jsonl` is read only by someone already looking. Built on what exists, not beside it:
  the breaker's `outage.json`, the ledger's records, the tick's step loop and `errors.jsonl`.
  - **Incidents** (`ops.py`, state `ops.json` under `ledger.locked_state`, one pass at a time under `ops-run.lock`,
    which is not `tick.lock`, so a hung tick cannot stop `journal ops check`). One per kind; opened when its condition
    holds, filed once, a comment at most every `ops.update_hours` (6) while it lasts, closed when the condition
    clears. One that clears before it was filed files nothing; one that comes back before its close went out is the
    same incident. Judged after every scheduled tick (not a manual send, not a dry run) and by `journal ops check`.
    Incidents are judged and kept with delivery off too (no `ops.repo`, no `ops.command`), so `journal status` shows
    them and setting up delivery later files what is open.
  - **Kinds.** `breaker_open`: open longer than `ops.breaker_hours` (2). `model_floor`: with the breaker shut,
    `ops.floor_run` (3) model steps in a row fell to their floor since the last model success (an opener sent plain on
    `plain:agent-failed` or a rejected answer; an annotation given up at its attempt limit; `plain:practice`,
    `plain:send-retry` and a face's `plain:<face>` are not floors). A success is a model opener, an `annotated_at` or
    a reflection's `written_at`; the breaker closing (`outage.json` `last.answered_at`) also starts the count again,
    so the floors an outage caused are not counted twice. While the breaker is open the incident is held as it is.
    Count-based, not "no success in N hours": a quiet week with no entries is no failure. This is what catches a
    request the provider refuses, which after the parallel `fix/hermes-toolsets` falls to its floor without opening
    the breaker. `send_failing` (with a chat only): the newest scheduled prompts, by `scheduled`, are a run of
    records undelivered after `SEND_ATTEMPTS` with no delivery after them, the newest within 7 days. Added because
    the tick's own alert for it goes to the chat that is failing. `fold_given_up`: a fold given up within
    `ops.fold_hours` (72); it clears when the window passes with no other. `step_failing`: a tick step crashed in
    `ops.step_ticks` (6) scheduled ticks in a row (the tick hands the pass each crashed step's name and exception
    class). `tick_stale`: no scheduled tick for `ops.tick_stale_hours` (1), judged only by `journal ops check`.
  - **A stale tick cannot be seen from inside the tick**: a tick that does not run judges nothing. The pass records
    `tick_at` in `ops.json` (not `last-tick.json`, which a manual `journal send` also writes); `journal ops check`,
    run by another scheduler (a systemd user timer or crontab; DEPLOY.md), opens `tick_stale`, and the next tick
    closes it. Not built: a check inside `journal serve` (a long-lived process that could watch `tick_at`), since
    serve sends nothing of its own today.
  - **The one coupling to the fold** is FOLD-RETRY's ledger record `fold_gave_up` (`at`, `reason`: `permanent` |
    `attempts`, `attempts`, `error`), written by `tick.fold` where it stops trying. The notice reads `fold_gave_up.at`
    for the window, the error through `error_class`, and the reason only when it is one of those two words; nothing
    else of the fold. Records that gave up before FOLD-RETRY have no such record and are not reported.
  - **Delivery.** `gh` as a subprocess (the core stays stdlib): `gh label create --force` once per repo and label,
    `gh issue create --label`, `gh issue comment`, `gh issue close --comment`; the issue number is read from the URL
    `gh` prints. `ops.command`, an argv of the operator's (`{action}` `{kind}` `{title}` `{issue}`, body on stdin),
    replaces `gh` for any other route (the ops channel the operator already reads, say). A failed call (exit status,
    timeout, `gh` missing) is never raised: it is a log line with "failed", which the tick files in `errors.jsonl`,
    and the notice is tried again 30 minutes later, then less often (at most `update_hours`). An issue closed or
    deleted by hand is not reopened or replaced (a comment on a closed issue still lands; one on a deleted issue fails
    and is retried) — kept simple on purpose.
  - **Privacy, the hard line: the repository may be public.** Titles and bodies are fixed templates per kind. The
    values in them are a kind, UTC dates and durations (re-formatted from parsed times, so no text passes), integers, step names
    from the tick's own list (anything else is `other`), exception class names matching an identifier, and an error
    class from `ops.error_class`, which assembles its answer from a fixed vocabulary and digits (`exit 1 http 400
    invalid_params (toolsets)`, `timeout`, `chat not found`, `unclassified`) and never copies the error's text. No
    slot id, practice name (his own practices may be personal), entry text, words of either voice, chat content, path,
    host or name. `test_ops.py` feeds raw errors and records carrying personal-looking text through every kind and
    asserts none of it reaches any argv or stdin.
  - **Review fixes (2026-11-23, an independent privacy-first review).** *No time of day in any notice* (the
    orchestrator's call): a time tied to his schedule (a model step at a prompt's time) gives away his UTC offset, so
    a notice carries UTC dates and durations only (`2026-11-19 UTC, 26 h ago`, `open 26 h`; whole hours, whole days
    from 48 h), and `test_ops.py` asserts no argv or stdin holds an `H:MM`. `journal status` on the host keeps its
    times. A residual: a duration beside GitHub's own public timestamps places a start to the hour, not the minute.
    *Delivery is out of `tick.lock`*: the tick runs `ops.assess` (note the tick, judge, reconcile: local) under the
    lock and `ops.deliver_due` after releasing it, within 45 s a pass and 20 s a call; what is left over waits for the
    next pass without counting as a failure; its failure lines are appended to `errors.jsonl` there. *An open is
    idempotent*: the body ends with `<!-- journal-ops kind=<kind> opened=<date> -->` (fixed words, a kind and a date);
    an open tried before (`open_tried`, set before the call) first lists open issues with the label and adopts one
    carrying the marker. Not covered: an open that went through unrecorded and whose condition clears before the
    retry leaves that issue open (closed by hand). *An incident keeps its route* (`github:<owner/name>` or `command`):
    after `ops.repo` changes, an old number is never commented on, reopened or closed in the new place; an incident
    still open is filed again there, a cleared one is dropped with a log line; `deliver` refuses a mismatch too.
    *Flapping*: an incident back within `REOPEN_WITHIN` (6 h) of its close, on the same route, reopens the issue it
    had (`gh issue reopen` and a comment; `{action}` `reopen` for `ops.command`) rather than filing a new one; chosen
    over holding a close for 30 minutes, which still files anew on a cycle of hours (the breaker's 2-hour threshold
    makes cycles that long). *Error classes* read phrases, exit codes and status numbers from the error's structural
    prefix only (up to the first quote mark or line break; a status only after `http`, `error code:`, `status`,
    `exit N:` or at the start), `held` only as a prefix (`outage.HELD`), and a provider class from its structured
    `"type"` field; a rendered class is checked again word by word against the vocabulary (else `unclassified`).
    A pass that finds the ops run lock held still notes the tick's crashed steps; a failed create forgets that the
    label was made.
  - **Not done here:** the companion's own report tool (ESCALATE-WORDING's "Next") is a different route (her
    judgment, under `/x`); this one is the engine's, with no model. Nothing in `agent.py` changed (the breaker's
    classification belongs to `fix/hermes-toolsets`). Possible later kinds: speech-to-text deferred past its alert, a
    reflection given up, the sweep's watermark not moving, the mirror queue growing, a `journal serve` that stopped
    (seen from the tick).

**OPS-NOTICE, on re-review (2026-11-23).** A reopen half sent (the issue reopened, its comment refused) closes like
a delivered incident when its condition clears, so it never leaves an issue open with the record saying closed. A
pass that runs out of time before a call starts (`OutOfTime`) counts no try and logs no failure: the notice goes on
the next pass. An `ops.command` route names its command (`command:<hash of the argv>`), so another command's issue
numbers are never used, and a number is read from a command's reply only after `open`. DEPLOY's first checks look
for a failed notice in `errors.jsonl` and `journal ops`, not `last-tick.json`, which is written before delivery.

- **HERMES-ONESHOT-ENV (2026-11-23) — a one-shot says it is one in its query, and the hook fails closed (review of
  #62).** Since Hermes runs every one-shot inside its gateway, the run's environment stops at the client: the gateway
  keeps a client's environment per session, filtered to an allowlist (`agent/session_client_env.py`: four behaviour
  names, toolchain names, and `terminal.client_env_passthrough`), binds it in a context variable for that session's
  turns, and never writes it to `os.environ`. `JOURNAL_MODEL_STEP` and `JOURNAL_SEARCH_UPTO` are on no list, and the
  hook and the tool read `os.environ`, so in the gateway every model step got her notebook block (CONTINUITY's "a
  one-shot sees only the query the engine wrote", and OUTAGES' "the probe carries no words of his", both broken), and
  a reflection's `journal_search` had no bound: one written late could quote later entries, fail `validate.unfound`
  (which the tick bounds, so nothing wrong was written), use up its attempts and be given up.
  - **Confirmed** in Hermes' source and in a child process on it (lazy installs off, a temporary `HERMES_HOME`): the
    client's `collect_client_env` and the gateway's `accept_client_env` both drop the two names; inside
    `client_env_scope` `os.environ` lacks them; with a `client_env_passthrough` listing them they reach only the
    session's map (`bound_client_env`), never `os.environ`. `finite_turn_required()` is True inside the one-shot's
    admission (`gateway/session_finite.py`). Traced from source, not seen live: the gateway runs the turn's
    `pre_llm_call` hook and its tool calls inside that admission, and the hook's `user_message` is the query file's
    text.
  - **The mark** (`agent.step_mark`, read by `agent.read_step_mark`): every run's query starts with `[journal model
    step]`, or `[journal model step; search up to YYYY-MM-DD]` for a step with a bound (the reflection). Written by
    `CommandCompanion`, so a custom `agent.command` that wraps Hermes carries it too; any whole line of the message
    counts (an agent may put a picture's description first). **Chosen over** the passthrough setting: that needs a
    profile change on every install and code that reads Hermes' session map, and it does nothing on the older Hermes;
    the mark needs no setting and works on both. The environment is still set (the older Hermes, where a one-shot is
    its own process, and any agent that reads it). The cost: the model reads one more line, which names nothing of his.
  - **How a one-shot is told from her chat** (`hermes/steps.note`): a step when its message carries the mark,
    `JOURNAL_MODEL_STEP=1` is in the process's environment, Hermes says the turn is finite (any `hermes chat -q`,
    `--oneshot` or `-z`, whoever ran it: no one-shot is a conversation of hers), or the message cannot be read at all
    (not a string or a list of parts). Then the hook adds nothing (`inbound.begin_turn` still runs first). Her chat
    is a person's message on a gateway platform or an interactive session: never finite, no mark. The costs: another
    tool's one-shot in the same profile no longer gets her notebook either, and a message of his that is exactly the
    mark's line gets no context that turn (the safe side).
  - **The bound reaches the tool by the turn's ids.** The hook keeps the mark's bound under the turn id and the session
    id (in the process's memory, 64 at most: Hermes runs a turn's hook and its tool calls in one process); the
    adapter's `journal_search` handler passes it to `tools.call` (`search_upto`), which falls back to
    `JOURNAL_SEARCH_UPTO` in `os.environ` (the older Hermes). **Fails closed:** in a finite turn whose mark the hook
    never kept (it failed, or the ids did not match), the search refuses ("could not read this run's search bound")
    and the reflection writes from the entries it was given.
  - **M1: "no tools" is no tools only on a plain profile.** `-t no_mcp` resolves to no toolsets unless the profile has
    xAI credentials (Hermes adds `x_search` to a pick with no profile toolset in it, `tools_config._composite_toolsets`)
    or a context engine other than `compressor` (Hermes adds `context_engine` to every pick, the reflection's
    `journal_read` too; it has no static tools, so a check of the flattened tools could not see it). The engine has no
    way to ask for less, so `journal doctor` warns of either (`one-shot tools`, `hermes.companion.toolset_hazards`:
    the profile's `config.yaml`, `.env` and `auth.json` files, presence only), and `LiveHermesTest` now compares the
    toolset names and shows both conditions against the checkout. Accepting either is the operator's call; neither
    holds on a profile set up as README describes.
  - **L1:** when a refused probe released the breaker (`last.released_at`), the tick's line is "model outage released
    … no model was heard from", not "a model answered again" (`outage.released`). **L2:** `_detail` drops terminal
    colour and control codes and reads stdout's first paragraph as one line, so a refusal printed in colour or
    wrapped at 80 columns is still a refusal (the fake `hermes` in `test_hermes_argv_contract.py` prints one).
  - **Not done here:** a live run through a restarted gateway (that is the deploy's first check); the notebook block in
    her interactive CLI sessions is unchanged (still added: not finite, no mark).

**HERMES-ONESHOT-ENV, on review (2026-11-23).** A search bound is kept only where Hermes does not say the turn is a
chat turn, and every turn without a mark drops what was kept for its ids (a plugin tool gets only the session id), so a
line of his that copies the mark never leaves a bound on her later searches. An answer never carries the mark: a model
that echoes it has the line dropped. Left as known: `journal_search` refuses in a finite turn the engine did not start
(a kanban card, his own `hermes chat -q`); an engine one-shot that starts a gateway itself would pass its variables
to it (not this host's setup: the gateway runs as a service).

- **PARAGRAPH-TIMES (2026-11-24; issue #40, the owner said yes) — a typed block keeps when each of its paragraphs was
  begun, on one hidden line under its heading, after the block's key.** *A change to the entry format.* The accepted prototype hangs an hour
  beside each paragraph of his; the engine kept one time per block. Now the web app's write room (and the entry's own
  box: both are `useCompose`) notes when each paragraph was begun while he writes, the save sends those times, and
  the block keeps them:

  ```markdown
  ### 09:12 IST · text
  %% journal block:b1a2b3c4d %%
  %% journal times:08:32 08:42 09:11 %%

  The sea was loud.

  Then it went quiet.
  A gull, late.
  ```

  - **What a paragraph is.** A line he typed that is not blank: the write room starts a paragraph at every Enter, and
    the entry shows his words line for line (`white-space: pre-wrap`), so the room, the file and the page count the
    same units (`entries.paragraph_count`, `paragraphTimes.ts`). One `HH:MM` per paragraph, in their order, in the
    journal's timezone (the heading's), the block's own time staying in the heading as before (it is the save's).
  - **The line is the engine's, never his words.** It matches `ENGINE_MARK`, so every reader of his words already
    leaves it out (`raw_entry`, `his_words`, `his_text`, `without_companion_replies`, the document's `_clean`), his
    words can never hold one (`actions.refuse`: `reserved-line`), and a notes app that hides `%% … %%` comments
    hides it. Written once, with the block, in the same write: append-only holds; nothing is added to a block later.
  - **Its place: under the heading, after the block's key (MARGIN-FORMAT, 2026-11-25).** The engine's lines under a
    heading are the block's key (`%% journal block:<id> %%`), then the times line; `entries.record_reply` writes both
    with the block (`_raw_block`). Every reader takes the lines under a heading through MARGIN-FORMAT's helpers
    (`entries.head_lines_end`, `entries.times_under` beside `entries.block_key_under`), so it takes them in either
    order, either alone, and with blank lines (a formatter's) between the heading, the key and the times: a block
    written by this package's first draft (times, no key), a block written before keys and times, and a keyed block
    without times all read. The document's words, the edit cut (it starts after both lines, so Edit keeps the key, and the times while they still pair) and
    Delete (the block's unit holds both) follow from that.
  - **Where it is not kept.** A block with a recording or pictures (its words are a caption, or a transcript to come), an answer to a program's phase or interrupt
    (`phase_blocks` reads those back line for line, and an older engine would read the line as part of the answer),
    every chat capture (his chat words keep one time per message; nothing changes there), the CLI and MCP (no times
    to give).
  - **The server's check (`actions.paragraph_times`) drops, never refuses.** The times must be a list of ISO times with
    offsets, one per paragraph, none after the block's time (a face's clock up to `FUTURE_SLACK` ahead is taken as
    the block's time) and none before the start of the block's journal day (`slots.journal_day`, `windows.day_ends_at`: a piece begun at 23:50 and saved at 00:10 keeps its times; one begun the evening before a tab left open overnight does not, since its hour would read as later today). Anything else, and the whole list is
    dropped: his words are saved with the block's one time, as before. **Times need not rise**: the brief asked for
    "in order"; read as one per paragraph in the paragraphs' order, since a paragraph he goes back and adds above
    others was begun later and the margin saying so is true. Requiring them to rise would drop every time of a
    piece he revised that way.
  - **The client is all or nothing.** A line keeps its stamp while he edits it (it keeps its first or last letter);
    one replaced whole, or new, is stamped when its first letter arrives; one whose start the box never saw (a draft
    kept before this, words another box wrote) has none, and then the save sends no times at all rather than a
    guess. Stamps are kept beside the draft in `sessionStorage` (`journal-draft-times:<key>`) and go with words moved
    from a note into an answer.
  - **His edits.** The web app's Edit replaces his words and leaves the times line as it is; the document pairs the
    times with the words only while the paragraphs number the same (`document.paired_times`), otherwise the block
    shows its one time again. Delete removes the line with the block. An edit in his notes app works the same way,
    and the pairing is by position: an edit there that keeps the paragraph count but rearranges or replaces
    paragraphs keeps the old times on them, so a rewritten paragraph can show the hour of the one it replaced.
    Accepted: the times are a note of when he wrote, not a claim the engine can re-check against a file he is free to
    change. **The room's clock is the device's**: the room stamps each paragraph with the device's clock, while the
    saved entry shows it in the configured time zone (`cfg.tz`); the two differ only when he travels.
  - **The owner's answer (2026-12-02): an edit of a saved piece that keeps the paragraph count keeps the times; one
    that changes the count shows the block's one time** (`test_paragraph_times.EditTimesTest`, the owner's-answer test).
    Such an edit takes the times line out in the same save (both reviews of #74): kept, it would pair the first
    draft's hours with other paragraphs after a later edit back to the old count
    (`test_an_edit_back_to_the_old_count_does_not_bring_the_old_times_back`).
  - **Older readers.** An older engine reads a block with the line as before (the line is an engine line everywhere).
    MARGIN-FORMAT's code (the release before this one) also edits and deletes such a block in the web app (its cut
    starts after the lines under the heading); code from before MARGIN-FORMAT refuses that block's in-place Edit and
    Delete (`not-editable`: "a line of the engine's own"; change it in your notes app). An older web app shows the
    block's one time.
  - **Rejected.** *A line before each paragraph* (`%% journal at:23:15 %%` between his paragraphs): machine lines
    inside his text, which a notes-app edit would carry around and which split his words in plain viewers.
    *Inline marks in his text* (`<span data-at>`, a trailing `^23:15`): change his words. *The ledger only*
    (`captures[].times`): the ledger forgets after 120 days and a block on an entry with no ledger prompt has no
    capture; the file is the record. *An HTML comment* (`<!-- journal times … -->`): invisible in more plain viewers,
    but a second convention beside `%% journal … %%`, which every reader already strips and `actions.refuse` already
    guards; one convention for engine lines is worth the comment showing in a viewer that does not hide `%%`. *The
    line at the block's end*: an edit that adds lines at the end would then put his words below the engine's line,
    and the heading is where a block's time already lives. *Full ISO times in the file*: the page shows `HH:MM` and
    the heading carries the zone; the extra precision would be clutter.
  - **Display.** `ui/Hours` (`HourLines`, `MarginHour`, `shownHours`; on `/design`): the entry's margin shows the first
    paragraph's hour beside the block (when he began it, not when he saved it) and every later paragraph's hour
    beside it where the hour changes; on a page too narrow for a margin those become small running heads. The write
    room hangs each paragraph's hour beside its first line while he writes, and the hour of the day before a word.

- **X-FLOOR (2026-11-24) — `/x` is refused at the bottom of the write path too (issue #46).** The callers refuse
  off-the-record words before they write and decide what to answer (`actions.refuse` on the faces, `inbound` and the
  privacy pass in the chat, `writes._his_words` for an edit); the functions under them did not, so the guarantee
  rested on every new caller remembering. Now `capture.refuse_off_record(cfg, text)` (the text starts with the
  configured command or has a line that does: `opt_out`, `opt_out_inside`) raises `capture.OffRecord` (a
  `ValueError`), before anything changes, in `capture.record`, in `capture.write_words` (new: the one caller of
  `entries.record_reply`, which takes no config and so cannot read the command itself), in `conversations.his_block`,
  and in `serve/blocks.edit`, which now requires `cfg` (keyword-only, no default, so a caller cannot leave it out) and
  answers with its own `Refused(422, "off-the-record")`. `test_off_record_floor.py` calls each directly as a forgetful
  caller would (and `capture`, `capture_to`, `capture_note`, `capture_web`, `add_web_block`, which leave the check to
  their callers) and shows nothing is written, no ledger change and no recording kept; it pins that
  `entries.record_reply` and `entries.append_conversation` have one caller each. **Raise, not a quiet skip:** a
  forgotten check is a bug, and a refusal that returned nothing could pass for a capture; the ledger is written only on
  a clean exit (`ledger.locked`), so a raise leaves it as it was. **Only the command in the text:** whether a message
  falls in a `/x` window stays the privacy pass's. **Not covered:** `entries.fill_audio_block` (a transcript of his
  voice, never typed) and `capture.add_companion_note` (her words; a note in a `/x` turn is refused by the turn's mark,
  `tools.call`).
  **Review of #78 (Claude Opus 5.5, high): `/j /x` is off the record, everywhere.** Found: a chat message `/j /x
  secret` was, on main, a `/j` note whose words were `/x secret` (a live privacy bug: the hook, the conversation
  writer, the privacy pass and the sweep read `/x` only at the start of the whole message, then stripped `/j`); and
  with the floor alone, the floor raised on it inside the conversation writer's and the sweep's batch, every tick, so
  nothing after it was ever written. Decided: (a) `capture.opt_out` reads through a leading `/j` (`/j /x …` is `/x
  …`; a later line `/j /x …` counts for `opt_out_inside`), so every reader agrees with the floor by construction:
  `inbound`, the privacy pass (`row_marked`; and a bare `/j /x` on the busy path starts a window), the writer's
  `classify`, the sweep, `actions.refuse` on the faces and `stored_opener`. **A bare `/j /x` opens the window as a
  bare `/x` does** (consistency: `/j` means keep, `/x` means don't, and the more private reading wins): the hook
  records the window and rewrites the message to the bare opt-out command, so the platform runs `/x` and its answer,
  not `/j`'s usage. (b) The writer (`_Threads._place`, with the check before any copy is kept in `_Writer.his` and
  `new_note`) and the sweep (`run`, around `reconcile`) catch `capture.OffRecord` per message: that message is dropped
  as off the record (its hook copies go, her answer to it stays out; the sweep logs its id, never its words) and the
  batch, the cursor and the watermark go on. (c) Regression tests in `test_conversations.OffRecordTest` (run on the
  Hermes adapter and on the fake transcript by `test_fake_transcript`): through the hook, on the busy path, a bare `/j
  /x`, and the backstop with the floor made stricter than its callers. Also traced: `entries.set_meta` writes his
  `mood` and `people` labels (typed on the web app), so it is under the floor now through `capture.write_meta` (its
  one caller; each value and each list item refused), and the route answers a `/x` label with 422 `off-the-record`;
  the program reply note (`inbound._program_note` → `programs.reply_note`) writes nothing: it is the companion's note
  in front of his words, which `capture.capture` has already recorded through `record`, under the floor.

- **SHARED-READERS (2026-11-24) — the readers the web app and MCP share live in the core (issue #47).** `mcp/` read
  entries through `serve/` (`serve.api.filter_entries`, `serve.document`, `serve.writes.TEXT_LIMIT`), so the MCP face
  depended on the web server's package. Moved, with no behaviour change: `serve/document.py` → `document.py` (core);
  `filter_entries`, its `_order` and `LIST_LIMIT` from `serve/api.py` into it; `TEXT_LIMIT` into `actions.py`, the
  words-writing module of every face. The old names stay: `serve.api.filter_entries` / `LIST_LIMIT` and
  `serve.writes.TEXT_LIMIT` are the same objects, and `journal.serve.document` is an alias of the moved module (the
  same module object, set in `sys.modules`), so an import or a test's patch through either name reaches the same code.
  **Fences tightened:** `test_mcp_fence.py` now forbids `mcp/` to import `serve` at all (importing `journal.mcp.handlers`
  loads no `journal.serve` module), and `test_serve_fence.py` checks the moved reader (`SHARED`) with serve's forbidden
  list plus `serve`, `mcp` and `tools`. `today.collect`, the third reader the issue named, was already in the core.
  The serve modules now import `document` from the core (`from .. import document`); tests import it from there too.

- **ROUTE-OPENS (2026-11-24) — the faces' fence is held by what they open, and the import fence says it is direct
  (issue #44).** `test_serve_fence` / `test_mcp_fence` check what `serve/` and `mcp/` import themselves; loading them
  also loads `agent`, `mirror`, `notebook`, `ports` and `sqlite3` through the engine (at import; `conversations`,
  `context` and `sweep`, which the audit listed, no longer load then). **Chosen:** reword AGENTS.md to say the fence is
  direct, not make it transitive (a transitive fence fails today on modules serve loads and never calls), and pin that
  set exactly (`ModuleLoadTest`) so it changes only by a decision. **The behavioural half:** `test_route_opens.py`
  installs an audit hook (`open`, which `os.open` raises too, `os.listdir`, `os.scandir`; every thread, so the server's
  handler threads are seen) and re-runs the existing walks (`test_serve_privacy`'s GET, write, Write-now and push
  walks; `test_mcp.PrivacyTest`'s tool walk) unchanged, failing on any path under `state_dir` outside `ALLOWED` (a file
  brings its lock and an atomic write's temporary file) and on the sessions database wherever it is. `NEVER` names
  what must stay out (the notebook and its archive, `packs/`, `conversations.json`, the mirror queue, `sent.jsonl`,
  `send-times.json`, `audio-stash/`, `tick.lock`, `hook-state.json`, `sweep.json`). A path test, not a content test: a
  file's existence check (`stat`) is not recorded. **Found and settled (the orchestrator's call for the owner,
  2026-11-24, option (a) of the open point the first draft raised):** `GET /api/v1/status` opened `hook-state.json`
  (through `today.injections`, parsing the whole file, which also holds queued packs, voice notes awaiting transcripts
  and off-record turn marks, for the today block's count and last time) and `sweep.json` (its watermark, served as
  `{at}` since AUDIT-LEFTOVERS). Nothing of his or hers reached the client, but `status`'s docstring and API.md
  Decision 2 said no web route reads the hook's records while API.md's `/status` row listed the injections. Now the web
  status has no `sweep` and its `today` no `count`/`last` (`{enabled, cache_age_minutes}`), so no web route opens
  either file; both are in `NEVER` with no exception, and API.md says so. The PWA calls `/status` only as a sign-in
  probe and reads neither field; the CLI's `journal status` is unchanged. **Review of #77 (Claude Opus 5.5):** the hook
  also records `sqlite3.connect` (SQLite opens its file in C, raising no `open` event), and a path opened relative to a
  directory handle (`os.open(name, dir_fd=…)`, `os.scandir(fd)`) is kept as given, not resolved against the cwd, and
  fails when its name is in `NEVER`.

- **MODEL-WALK (2026-11-24) — "the web app calls no model" is fenced by behaviour at `ask`, not at building a
  companion (issue #3).** The import fence (`test_serve_fence.py`) sees only what `serve/` imports itself; serve
  loads `reflect`, which imports `agent`, so a route could reach a model by another module. `helpers.no_model()` now
  records and fails `agent.ask`, the `ask` of every companion `Config.companion()` hands out (the outage probe asks the
  same one) and the companion classes' own `ask`, and every serve route walk and the MCP tool walk run inside it and
  assert nothing was recorded, so a route that catches the failure still fails the suite. **Why at `ask` and not
  `Config.companion()` raising, as the issue first put it:** `journal doctor` (`GET /api/v1/doctor`) builds the
  configured companion to read its `doctor_rows` (the `one-shot tools` row: a check of files, no model run) and
  catches whatever that raises, so a raise there would be swallowed, and would wrongly fail the walk on any host
  where the Hermes command is found. `test_doctor_checks_the_companion_without_asking_it` runs that branch through
  the fence; `test_the_model_fence_is_not_vacuous` shows each watched way records. Verified by mutation: a swallowed
  `reflect.agent.ask` call in the doctor route fails the GET walk. Not fenced here: a model reached by a process
  serve spawns (`journal send`, `journal program`), which is the engine's own step with its usual fallback.

- **AUDIT-LEFTOVERS (2026-11-24) — what issue #50 took, and what it left.** Taken: (1) the web's `/status` serves
  `sweep` as `{at}`: the doc listed `sweep.json` as unservable, and its database path and row id are chat-side, so the
  web gets the time alone (the CLI's status line is unchanged); (2) `/status` and the hook state: already so on main
  (`hook_state` is not read in web mode, `tests/test_serve.py` pins it); (3) the thin tuple readers WP7 kept
  (`sweep.parse/rows/read`, `conversations.rows`) are called by no `src/` code, so they moved to
  `tests/legacy_readers.py` and the suites that pin the row semantics call them there (WP13 had left this for exactly
  that rewrite; `context.clean_user_text`, `agent.is_failure_text` and `mirror.turn_running` are not in the issue and
  stay). **Not taken, needs the owner:** the platform-named fields. The ledger's `telegram` record (a prompt's send,
  a reflection's send, an annotation reply; read at about twenty sites and by `standing`, `context`, `status`,
  `reflect`) and the `telegram_history` source (a key in deployments' config and in `plugin.yaml`) would each need
  read-old/write-new. The ledger is shared by a gateway that runs old code until it restarts and by a tick that runs
  new code at once: a record written under the new name is invisible to the old reader, so a prompt could look unsent
  and be sent twice. Options: (a) leave the names (cosmetic; recommended while in maintenance); (b) rename in two
  releases, the first reading both names and writing the old, the second writing the new once every gateway has
  restarted; (c) add `chat_history` as an alias for the source only, which is config-side and safe. *The owner chose (b)
  on 2026-11-24: see PLATFORM-FIELDS (release 1) and PLATFORM-FIELDS-R2 (release 2) under *Taken*.*
- **INVISIBLE-PY (2026-11-24) — the invisible-character guard covers the Python source.** #63 guarded the built web
  app; three literal U+FEFF in `library.py`, `programdefs.py` and `tests/test_library.py` still tripped Hermes'
  scanner (it reads `.py`, tests included). Rule: a Python file writes such a character as an escape (`"\ufeff"`), and
  `tests/test_install_scan.py` fails on a literal in any file under the repo root with an extension the scanner reads
  (`SCANNABLE_EXTENSIONS`: Python including the root `__init__.py` and `tools/`, docs, JSON, shell, fixtures), minus
  the scanner's excluded directories. A file that must hold one on purpose (a fixture) would be named as an exception
  in that test, with its reason.
- **DOCTOR-STUB (2026-11-24) — the doctor judges the cron stub by what it runs, not by the install that asks (issue
  #7).** `cron.checks` compared the stub with `stub_text(src, home)` for the caller's `src`; from a `uv tool` CLI that
  is site-packages, so a correct stub (naming the plugin's `src`) read "out of date" on one face and ok on the other.
  Rule: `cron.stub_problem` reads the `SRC` out of the stub, requires the file to equal what setup writes for that
  `src` and this profile, and requires `<SRC>/journal/cli.py` to exist; the asking install's own path no longer
  matters. Not decided: whether doctor should also warn when the stub's `src` is a different *version* than the
  running CLI; the `same version as tick` row already does that.
  Accepted trade: a stub whose `SRC` still exists with `journal/cli.py` reads ok even if it is no longer the install
  the profile uses; version skew between the two is covered by the `same version as tick` row, not by this one.

- **CATCH-UP-LETTER (2026-11-24) — one message after an outage, in place of late replies (#42, the owner's decision 1
  of 2026-11-15, its last open item).** On main after OUTAGES and STALE-COUNT, an outage left two things for the chat:
  the catch-up (`recovery.py`: one message to his chat messages that got only Hermes' failure line) and, once the
  model was back, the annotation replies to every entry he wrote meanwhile, paced and up to 24 h late, one by one. A
  prompt reply in the chat is both (a failed turn and an entry), so the same words could be answered twice, late. The
  owner: "I was away, I read your letters": one message, and the notes still go into the files.
  - **Built on the catch-up, not beside it.** One `recovery` record per outage still: a waiting chat catch-up takes in
    the entries (`_attach`), and with no unanswered chat message the entries get a record of their own
    (`outage-<UTC minute of down_since>`). A record is tied to the breaker's outage by `outage_down_since`, so it is
    made once (idempotent across ticks and restarts: the record is the ledger's, and a record of that outage that
    ended, sent or not, stops a second); an entries-only letter sets `last_row` to the newest chat row read, so the
    chat scan never makes a second message for the same rows. The breaker having been open is the outage's evidence
    (`outage_seen`), as OUTAGES' catch-up already treats a deferral the probe confirmed.
  - **Which entries.** The breaker's outage (`outage.span`: `down_since` to the `answered_at` of the model that came
    back; open: to now) when it lasted `recovery.letter_min_minutes` (60) or more; the prompts with his words from
    `annotate_after_minutes` before it began (their notes fell due inside it) to its end whose reply is still owed and
    would be annotated; not a program phase (a run has its own flow: its reflect phases, its own summaries). With the
    breaker off nothing is known across ticks, so nothing changes. With `telegram.annotation_replies` off there are no
    replies to replace, so no entries (the chat catch-up is unchanged).
  - **When: at once, the first tick a model answers** (subject to the companion's turn lease and `/x`), **not after
    the paced annotations.** Chosen because the owner put it as "when the model comes back", because the letter reads
    his words in the entries rather than her notes (so it depends on no model step but its own), and because waiting
    for every held annotation (two a tick) would hold the replies longer and need a "done" rule for work that may
    defer for 7 days. The cost: the letter cannot lean on her considered notes; they are still written and are in the
    entries. From the moment a model answers (the breaker's `last.answered_at`), `tick.reply_annotations` holds those
    replies (`recovery.held`), before the record exists, because the tick's annotate step (which usually closes the
    breaker) and reply step run before the recover step.
  - **The floor: no letter, never a fixed line.** No model: it waits (deferred as before) and the replies stay held,
    so nothing late goes; past `max_age_hours` it is noted and they are released, already stale. Three bad answers or
    six refused sends, or none sent `letter_deadline_minutes` after a model came back (on review, below): the mirrored
    note, and the replies are released to the old path (paced, dropped once stale, counted for her by STALE-COUNT). **Chosen over** a plain fixed line ("I was away; my notes are in the entries"):
    code would be speaking in her voice and claiming she read something, which the model alone may write; and her
    replies are her real words, which the old path still delivers when they are not stale.
  - **Checked like the catch-up.** `validate.check_catchup`: short prose, no failure text, no technical account, and
    every quote among his words it was shown (his messages, his lines of the conversation, his words in the entries:
    `entries.his_text`, never her notes, folded replies or the opener). No citation rule: like the catch-up, the
    message is prose to him, not a sourced opener; "uncited claims" are held off by the request (only what is given,
    nothing invented) and by quotes being checked.
  - **Privacy.** The whole message waits while a bare `/x` window is open now or the privacy pass cannot run (fail
    closed; `privacy.view`, as program phases do): his catch-up is not a prompt send and ends no window, but it would
    land in a private conversation. Its material holds nothing off the record: chat rows are those `scan` keeps
    (`conversations.row_is_off` skips private ones), and entry words are his blocks, which capture writes only on the
    record. Tested with an outage spanning an `/x` window, a window open at recovery, and a pass that cannot run.
    `channel.platform: none`: `recovery.enabled` is now false without a channel (it already needed a chat id), so
    nothing is asked, written or sent, and the replies are skipped `no chat` as before.
  - **Product choices left to the owner** (the conservative pick taken, each a setting): a short outage (under 60
    minutes) keeps the replies, barely late (`recovery.letter_min_minutes`); the letter can be switched off
    (`recovery.letter: false`: the old behaviour); its length is the catch-up's (about 900 characters asked, 1,500 the
    hard limit), in one message, talking about what he wrote as a whole rather than entry by entry; day reflections
    and week reviews held by an outage are not folded into it (they are analyses, not replies, and keep OUTAGES' pace
    and stale rule). Shown to her: the mirrored message says it was sent after reconnecting and is about his messages
    and the N entries; covered replies are marked `skipped: "letter"`, which STALE-COUNT does not count (they were not
    lost: the letter went in their place).
  - **Tests.** `tests/test_catchup_letter.py`: the letter in place of the late replies and a later annotation not
    sent; one per outage across ticks and processes; entries alone; one message with the chat catch-up; answered live
    since (the entries stay); a quote of her note refused; the floor (bad answers release the replies; no model keeps
    them held); a short outage, the setting off and the breaker off change nothing; an `/x` window inside the outage,
    one open at recovery, and a privacy pass that cannot run; `channel.platform: none`. **Tests changed on purpose:**
    `test_outage_breaker.py`'s `ConfigTest` lists the three new defaults. `test_recovery.py` passes unchanged (the
    messages-only request is byte for byte the old one).
  - **On review (2026-11-25, an independent Opus pass on f738750).** The design held (no reply goes out twice, nothing
    off the record reaches the letter, her voice only through checked model text); these were changed:
    - **A deadline** (`recovery.letter_deadline_minutes`, 120). Held replies had none: with a letter waiting and the
      sessions database or the privacy pass unreadable, `run` stopped at the scan every tick and the replies stayed
      held (still at +200 h in the probe); and a letter request that kept timing out while other steps' models
      answered was deferred every 30 minutes with no attempt counted, until every reply was stale (92 asks in 46 h,
      then no letter and no replies). Now, 120 minutes after a model came back (the breaker's `answered_at`; a later
      outage pauses it, since that one will be taken in), the record is noted, checked before the scan so an unreadable
      chat cannot block it, and `held` lets the replies go from that moment by itself; past it no letter is begun.
      Two hours is well under `stale_hours` (24), so released replies still go. **Cost, named:** the note ends the
      whole record, so in that rare case his unanswered chat messages in it get the mirrored note, not a reply, where
      on main a chat catch-up alone could keep trying for up to `max_age_hours`.
    - **`/x` again just before the send.** The check ran before the model call (up to 150 s); a window opened
      meanwhile was missed. It runs again after the text is checked; a window then (one that began after the tick's
      `now` counts as open) keeps the text for the next tick's resend.
    - **Rollback without a ledger edit.** A record of entries alone, or one whose messages were answered live, has no
      `messages` key (never `[]`): the older `run` reads `waiting.get("messages", [{}])[0]` and raised IndexError on
      `[]` every tick (OPS-NOTICE would have filed `step_failing` after six). `RollbackTest` runs the older module
      (from git history; skipped in a shallow clone, where the shape tests still run).
    - **Her note says what is true.** "The replies go to the chat as usual" only for replies released and not stale;
      otherwise how many go, or that they are too late and stay in the entries.
    - **Two outages close together make one letter.** A record of an earlier outage not yet written takes in a later
      one (its earliest start, the later end, the covered prompts taken again over the whole span), instead of two
      letters minutes apart.
    - **Kept as before, said plainly:** an outage under `letter_min_minutes`, `recovery.letter: false`, or the breaker
      off keeps main's behaviour, which can answer one prompt reply twice (the chat catch-up, as a failed turn, and its
      annotation reply). Accepted as the cost of a short outage's replies staying barely late.
    - **Known limit, recorded rather than fixed:** words he adds to a covered prompt after the letter went but before
      it is annotated get no reply of their own (it is already `skipped: "letter"`). Not re-opened because the reply
      would carry her notes on the whole entry, answering again what the letter answered (the double answer this
      package removes); words he adds in the chat after she is back are answered by her live turn anyway, so only
      words added on a face are affected, and her notes on them are still written into the entry.
    - Tests added: a quote of entry words that were never chat messages; a pass closed for the scan alone and one
      closed at the send alone; an `/x` window in the outage with entry words written on a face; a window opened while
      the letter was written; six refused sends; the deadline with the request failing, with the chat unreadable, and
      with no record made; a note with stale replies; two outages merged; the rollback shape. Each was run with its fix
      reverted and failed.
  - **On re-review (2026-11-25, an independent Opus pass on e5100e3).** Nothing doubles, nothing leaks, rollback is
    safe; the deadline's clock was changed:
    - **A chat-only catch-up has no deadline again.** `_attach` ties a waiting chat catch-up to the outage even when it
      takes in no entry (`prompts: []`), and the deadline then ended it at 120 minutes, where main kept trying for up
      to `max_age_hours`. The deadline is there only to let held replies go, so `_overdue` is false for a record
      holding none; and past the deadline such a record takes no entries in (it stays a chat catch-up).
    - **Only a later outage the letter takes in moves the clock.** `_back` moved it for any later outage, including
      one shorter than `letter_min_minutes` that `_attach` never takes in; the letter's own failed request can trip
      the breaker for minutes, so a flaky provider held the replies until stale (still waiting 23 h after the model
      came back, in the probe). Now only a later outage of `letter_min_minutes` or more (so far, while it lasts)
      moves it. **And a total hold cap, both:** the record keeps `first_back_at` (the first time a model came back
      for it, never moved), and `hold_cap` = min(3 × `letter_deadline_minutes`, `stale_hours` − 1 h) (6 h by default)
      ends it whatever moved or paused the clock since, so the replies it lets go are always still sendable. Both
      rather than one: the first keeps the usual case at the 2 h deadline; the cap bounds what no rule foresees
      (long outages recurring, a window that never reads as closed).
    - **The clock stops while he is off the record** (the orchestrator's decision). A bare `/x` window open after
      she was back held the letter (rightly), but the deadline ran on, so the record was noted and the replies went
      in the middle of his off-the-record conversation. Now `_off_record`, for a letter holding replies, keeps the
      windows the privacy pass sees on the record (`off_record`: `[since, until]`, `until` null while open; one that
      ended is closed at its last activity plus the quiet gap, or a prompt send), and the deadline does not count
      the time inside them. A pass that cannot run keeps nothing, so an unreadable chat still lets the replies go at
      the deadline (the first review's point); the hold cap applies in every case, so a window cannot hold them
      forever. **Cost, named:** a window seen open and never seen again (the chat unreadable from then) pauses the
      clock until the cap (6 h), not 2 h.
    - **An entries-only letter's rows stop below a turn still running.** Its `last_row` was the newest row read,
      which can be his message whose live turn has not ended (`scan`'s `pending`); had that turn then failed, the
      chat catch-up (scanning after `last_row`) would not see it. Now, when pending, `last_row` stops below the first
      of his unanswered messages.
    - Tests (`ClockTest`): a chat-only catch-up past 120 minutes, then sent; a 5-minute outage at 110 minutes does
      not move the deadline; 60-minute outages recurring every ~3 h are released within the cap; a 2.5 h `/x`
      conversation after she is back releases nothing and sends nothing, and the letter goes once it closes; a turn
      running when an entries-only letter goes, then failing, gets the chat catch-up. Each was run with its fix
      reverted (the hold cap and the short-outage rule separately) and failed.

- **PRIV4 (2026-11-24) — an old compaction copy and a queued bare `/x` (#4, #5).** Two holes the BACKLOG-PRIVACY
  entries above left open; both fixes only make rows private, never the reverse.
  - **A copy whose original the view did not read is answered from a slice around the original (#4).** A
    compaction copy is private when its original is, and an original older than the view's recompute was answered
    only by its saved id, which ages out at `KEEP_DAYS` (400). A copy of a private row older than that, with no mark
    of its own (a message steered in inside a bare-`/x` window, her reply there), read as public to the outage
    catch-up, the pack and annotation alignment. Option (a) of the issue is taken, bounded: when a view holds a copy
    whose original it did not read and no saved answer names private, `_originals` reads each such original by its
    id (originals a few ids apart in one read) and runs the pass over a slice from `RECOMPUTE` before it (a window
    or turn begun in those hours; a saved window still open there takes it back to that window's start) to
    `RECOMPUTE` after it (a row he sent before it but that was queued is stored after it), originals whose slices
    meet sharing one; what a slice finds private is added to the view, nothing is taken from it. The hook's records
    it needs are kept for good since BACKLOG-PRIVACY. Option (b) (keep saved private ids for good) was not taken: it
    grows with every private row and is still only a floor.
    A slice cannot see a window begun before it and kept open into it (his messages less than `quiet_minutes`
    apart, no prompt send), and once the saved windows have aged out nothing records one (the re-review of this
    section reproduced the leak, on main too). So the pass runs over each slice a second time with a window opened
    at the slice's start, the widest one that could be open there; an original private in that run but public in
    the real one could be covered by an earlier window, and its copies are answered private (its own id is not, so
    `update` never saves the old row as private on a guess). No read is added. The limit, and its price: a public
    copy reads private when the `RECOMPUTE` before its original had no quiet gap and no prompt send, and no saved
    window answers for it: the readers of raw rows (the catch-up, the pack, alignment) then leave that copy out.
    The second run costs no read, only the pass again over rows already in memory: re-run on the benchmark below
    (single runs on a loaded host, so noisy), a view holding copies took 167 / 706 ms on main, 335 / 676 ms before
    the second run and 168 / 599 ms with it (60 days and 20,000 rows / 180 days and 60,000). The tick's log counts
    those originals.
    Cost: a view that holds such a copy reads, besides its own hours, each original by id and one slice of about
    four days per group of originals, on each uncached call (the gateway's on each of his messages and each
    journal-writing tool call included) until the copy is older than the view. That is the common case, a copy of a
    public row, and Hermes' compressor can carry a conversation's first exchange, so the original can be as old as
    the conversation: the slice bounds it. Measured on a synthetic database with Hermes' indexes
    (`tests/test_privacy_retake_cost.py`, an uncached view): 60 days and 20,000 rows, 240 ms on main, 375 ms here
    (2.4 s for the first version of this fix, which re-took the whole view from the oldest original); 180 days and
    60,000 rows, 620 ms on main, 675 ms here (8 s before). A copy whose original is saved private costs nothing more.
    The tick logs each re-take (`privacy: answered N compaction-copy original(s) …`, counts only, with `; the
    copies of U read private …` when the second run decided any). An original that can't be read by its id, is
    read as newer than the view's start (two reads that disagree) or is missing from its slice closes that view
    (everything private) until the next read; no read steps back again. Each bound is pinned by a test that fails
    when it is moved (`SliceBoundsTest`, `SliceReadsTest`): the lookback, the look-ahead, the saved-window start,
    the two closing reads and the second run.
  - **A bare `/x` stored as a row also opens its window at its own time (#5).** The pass opened a busy-path bare
    `/x`'s window at the stored-order clock (the latest time seen), so a message he sent after the `/x` but stored
    before it was read before any window existed and was public. The pass now gathers the own times of those rows
    before the walk and adds them to the hook's starts (`_busy_starts`), as the issue proposed; the walk still opens
    one where it reaches the row, as before. For a row stored in order the two are the same moment, so nothing
    changes there. The window rule then reaches her rows too: a `/x` he sent at 10:01, queued during her turn
    and stored after her 10:03 answer to his public 10:00 question, makes that answer private (the window is open from
    10:01; more private, as the rule says, and pinned by a test). Whether Hermes can store the two in that order was not checked on a live gateway (the issue's
    open question): the fix holds either way and costs nothing when it cannot.
  - Not done here: #10 (a captionless photo that ends a window takes her next public reply off the record) and #11
    (compacting and dropping the `/x` records) trade privacy for something else and wait for the owner.

**X-FLOOR, on re-review (2026-11-25).** `capture.opt_out` reads past every leading `/j` (`/j /j /x …` too), so the
gate strips as deep as the floor and a doubled `/j` before `/x` keeps nothing, a photo or voice note included. The
writer's and the sweep's per-message catch of `OffRecord` is a backstop: it drops that message from their own output
and moves on, but records nothing for the other readers (with the gate and floor agreeing it is not reached by any
input found). A label the floor refuses answers 422 `off-the-record`, as the route's own refusal does.

- **PLATFORM-FIELDS (2026-11-24) — release 1 of 2: the platform-named fields are read under their neutral names too
  (issue #50, the owner's choice of 2026-11-24: rename over two releases).** AUDIT-LEFTOVERS left the rename for the
  owner; he chose option (b). Release 1 changes what is *read* and nothing on disk: every writer still writes the old
  name. Release 2 (PLATFORM-FIELDS-R2) writes the new one once no reader is old.
  - **The names.** A reflection's or week review's send record (`message_id`, `sent_at`, `attempts`, `error`,
    `skipped`, `skipped_at`, `silent`, `mirrored`): `telegram` → **`chat`**. The source of his recent chat messages:
    `telegram_history` → **`chat_history`**. Checked against the code: nothing keyed a ledger record or a source by
    `chat` or `chat_history` before. (`chat` is also a citation kind in `validate`/`channel.cite`, a field of
    `standing`'s result and a key in the web's capability list; none of them is a ledger record, so there is no
    collision on the record a reader looks in.) The ledger's other fields are not platform-named: AUDIT-LEFTOVERS'
    "twenty sites" were all this one record, on reflections (a prompt's send is the flat `message_id`/`sent_at`/`chat_id`
    of its own record, and an annotation reply's is `annotation_reply`). The `telegram` *config section* (`chat_id`,
    `token_*`, `annotation_replies`) holds settings of the Telegram adapter, which are Telegram's; it stays.
  - **One reader, one writer.** `ledger.send_of(rec)` reads the record's send (`chat` when it holds one, else
    `telegram`, else `{}`; it never makes a key by looking) and `ledger.send_slot(rec)` gives the dict to change (the
    one `send_of` reads, else a new `telegram`), so a record never holds half a send under each name, and release 2
    is one constant. Every reader (`standing`, `context`, `status`, `conversations`, `outage`, `reflect`) and every
    writer (`reflect`'s send, skip and stale marks, `mirror._mark`, which takes the key a queued mirror carries,
    from either release) goes through them; `tests/test_platform_fields.py` fences the old spelling out of the rest of
    `src/`.
  - **The source.** `Config.source(name)` treats `telegram_history` and `chat_history` as one source
    (`config.SOURCE_ALIASES`): the settings under the old name (defaults included), the new name's over them,
    whichever is asked for, so `chat_history: {enabled: false}` turns it off for every reader. The default stays under
    `telegram_history`, and the doctor row, the plugin settings and the docs keep the old name for now. No warning on
    either name yet.
  - **What release 1 does not do for a deployment's own config.** A process on older code ignores `chat_history`, so
    a deployment keeps `telegram_history` in its overlay until release 2's precondition holds.
  - **Proof the second release is safe.** `tests/test_platform_fields.py` runs every reader on a ledger holding
    each state of a send record (sent, skipped as no chat, skipped as stale, owed), then with every `telegram`
    renamed to `chat`, and the readings are equal; `reflect.send` over a reflection sent under `chat` sends nothing; a
    skip lands in the record's own `chat` dict; the mirror marks either name. A mutation (the readers' list cut to the
    old name) fails seven of them.
  - **Also changed.** `context.py` kept a local cache under the key `"telegram"`
    for the quote verifier's chat text; renamed `"chat"` (no persisted name).

- **TICK-LOCK-YIELD (2026-11-24) — the tick lets a waiting send or program step go first, between steps (issue #45,
  TICK-LOCK-WAIT's option (b), the owner's choice).** `ticklock.py` owns `tick.lock` now. A waiter (`journal send`,
  `journal program …` through `programs.locked`, `journal sweep`, `journal backfill-conversations`) that finds the
  lock busy holds `tick-wait.lock` shared while it blocks, and lets go of it once it has `tick.lock`. The scheduled
  tick asks at safe points (`ticklock.pause`) whether that flag is held (an exclusive try without blocking), and if so
  lets go of `tick.lock`, waits for the flag exclusive (every waiter has had the lock: `flock` is not fair, so without
  this wait the tick could take the lock straight back) and then for `tick.lock` behind the last waiter, and goes on
  with the next step. No busy-poll: a waiter sleeps in `flock`; the tick asks only at its safe points. A third lock,
  `tick-run.lock`, held by a scheduled tick for its whole run, makes a tick that starts while another is yielded skip
  its round, as it skips behind a running tick: two ticks never interleave. All three are `flock`s, released by the
  kernel when a process dies, so no marker goes stale. Sends and transitions keep waiting blocking; the scheduled tick
  keeps not waiting.
  **Continue, not end.** After a yield the tick takes the lock back and runs its remaining steps with the same `now`.
  Ending would leave the rest (folds, replies, mirror, prune, the ops notice) five minutes late for nothing: each step
  reads the ledger, runs, entries and the chat afresh when it starts, so what the waiter did is simply there. A tick's
  `now` already lagged the clock by its model calls (minutes); a yield adds the waiter's time, and the later steps'
  comparisons with `now` err to "not yet" (a settle, an expiry, an interrupt's time, a retry: all left to the next
  tick), never to a double. **Where it yields** (`tick.YIELDS_BEFORE`): before `privacy`, `programs` and every step
  from `fold` on; inside the steps that call a model once per item, between items (`annotate`, `process_images`,
  `process_audio`, `reflect.run`), with no other lock held and nothing carried across items that a waiter writes (a
  waiter never annotates, describes, transcribes or reflects; their per-item ledger writes find the record again;
  `annotate` reads the entry after the yield; the image note checks its block again under the ledger lock). **Not**
  before `send`: the tick's interrupts and practices go out together, a ritual due in that tick the newest message, as
  before. Not before `sweep` or `conversations`: they read the chat right after the privacy pass and call no model.
  **Ordering.** Every send is still made under `tick.lock`, one at a time, and every ledger record of a send or an
  opening stamps the real time (`send_prompt`'s `sent_at`, `programs._open`, `_open_interrupts`), so the ledger's
  order is the chat's and `capture.superseded` matches a reply to the prompt sent last
  (`tests/test_tick_lock.py`: a `journal send` during the tick's opener goes after the tick's send and before its next
  step; every send finds the lock held; ledger order equals chat order). **What it costs:** a waiter now waits for the
  rest of one step, or one model call inside a step: at most one budget (the longest single call is a reflection,
  480 s plus kill grace), no longer the sum. The head of the tick (`interrupts`, `send`) is one unit, so a waiter that
  arrives during an opener waits for every opener due in that tick. `programs.step` makes its own model calls and is
  not split. **Measured** (`tools/measure_tick_lock.py`, which now takes `--calls`): with three annotations due and a
  3 s model call, a waiter arriving 0.2 s into the first waited 8.83 s on main and 2.80 s with this change (one
  annotation: 2.83 s and 2.80 s, the rest of that call either way). **Mixed versions** during a deploy only lose the
  yield, never the lock: an old waiter raises no flag (the tick does not yield to it, as before), an old tick ignores
  the flag. `migrate` still takes `tick.lock` shared without raising the flag: it can slip into a tick's yield and copy
  the state between two of the tick's steps, which is as consistent as between two ticks.
  **A stream of waiters can keep the tick yielded:** while waiters keep overlapping, the flag is never free (Linux
  `flock` does not favour a waiting exclusive request), so the tick stays yielded for as long as that lasts. Bounded in
  practice by human-paced waiters (a `/next` or a Send each takes seconds).

- **NOTES-JOURNAL-DAY (2026-11-25) — notes are filed by the journal day, and Today shows it (issue #82, part 2).**
  The owner's call (issue #82): a 00:30 line belongs to last night, as a prompt answered then already did
  (`slots.resolve`). One helper decides "which day" for every writer and reader: `config.journal_day(cfg, at)` (moved
  from `slots.journal_day`, which now calls it, so `capture` can ask it without importing `slots`). It dates every
  note: `capture.new_note_prompt` (the chat `/j`, the sweep's and the conversation writer's notes, `actions.note` for
  the web app, the CLI and MCP) and the conversation writer's dry-run plan. The readers that key on the entry's date
  (the day reflection's `entries_on`, `GET /days`, the Entries list, Insights) follow without change. Today followed
  by decision, since otherwise the note just put down at 00:30 would not be in *Written today*: `today.collect`'s
  `date`, `weekday`, practices, entries and reflection are the journal day's (`time` stays the clock's; on review the
  block names both days then, below), the web's week strip ends on it, and the today block's day boundary
  (`thread_started`) and its per-day count turn at `day_ends_at`. This changed one pinned behaviour on purpose:
  `test_today.DayChangeTest` held that a chat running past midnight gets a new block naming the new date; it now holds
  that this happens at `day_ends_at` (the block at 00:10 would have repeated Thursday). A week review's count of his
  replies to a reflection reads the reply's journal day too (`reflect`, the day its note is filed under). **Not
  changed:** the companion's own notes given a date (`capture.add_companion_note` keeps its caller's date; with none it
  takes the journal day, on review below), program sessions and
  their dates, `journal status`' slot list (`slots.day` on the calendar date, a CLI view), the tasks cache (due
  today by the calendar), the conversation writer's time markers (a 00:30 line in last night's note is labelled
  "Fri 16 Oct 00:30", as a late evening reply always was), the chat-thread boundaries (`conversations.quiet_minutes`
  and prompt sends), and the stamps window check of `actions.entry_for` and serve's `at` (a block may not predate its
  entry's date: a journal day is never earlier than the calendar date, so nothing new is refused). **Existing files
  are not moved**: a note filed by the calendar date before this stays there (the owner: nothing merged or
  rewritten). Tests: `tests/test_note_journal_day.py` (the boundary at 23:59, 00:00, 00:30, 03:59, 04:00, every way a
  note is made, the readers agreeing at 00:30, Today turning at 04:00, an existing note left alone).
  - **On review (2026-11-25, an independent Opus pass on b603ed0).** Changed:
    - **The day reflection waits for the journal day to end (the owner's decision, 2026-11-25).** It fired as soon as
      the evening entry was annotated (usually ~22:40), so a note put down at 00:30, filed under that day, reached no
      day reflection. Now `reflect.due` writes no analysis of a period before its last journal day has ended
      (`reflect.day_over`: `windows.day_ends_at` the next morning, 04:00 by default); from then the triggers are as
      before (the closing entry annotated, else `fallback_time`, never an hour before the closing prompt), and the
      fallback is never before the day's end (`reflect._fallback`), so with `day_ends_at` 05:00 and the fallback
      04:00 it comes at 05:00. It reads all of the day's files, the after-midnight notes included; the candidates are
      the journal day and the one before (so a day stays due for a full day after it ends). **The week review
      follows** (its last day must end too: Monday 04:00 for a Sunday week), our call on the same reasoning: the week's
      Sunday notes after midnight and Sunday's own day reflection are then in it (both are written in the same tick
      at 04:00, the day first, `recovery.catchup_per_tick` 2). **Sent silently**, both, whichever way they were
      triggered: they now come at night, and a loud message at 04:00 would wake him (before, only the fallback's was
      silent). Checked against the rules that read the reflection's time: the **stale rule** (OUTAGES/STALE-COUNT:
      not sent more than `recovery.stale_hours` after its time) counts from `_fallback`, so it moves with the day's
      end; **OPS-NOTICE `model_floor`** counts a reflection's `written_at` as a model success: it now comes at ~04:00
      instead of ~22:40, which only moves when the evening's floors are reset (no new incident, none lost); the
      **catch-up letter** never folds analyses in and is unchanged; the **morning ritual** (06:00) comes after the
      reflection: its opener's pack and the today block read that reflection as they did (it was written the night
      before then too), the mirror puts the reflection into her session before the morning prompt, and a thread's
      boundaries are prompt sends, so nothing is folded into the morning's thread. **One collision, fixed:** with the
      morning prompt open, his reply to the reflection (a reply to its message) went to the open prompt by the
      next-message rule and became his morning answer. Now a direct reply to a day reflection or week review answers
      no prompt on any path: the hook (`capture.match`, by the message it replies to:
      `ledger.analysis_by_message_id`), the sweep and the conversation writer's sweep-place filing (by the quote:
      `sweep.quotes_analysis`, the writer's `answers_ours` test, now one helper `sweep.analysis_sends`); the writer
      files it as a reply to the reflection (an auto note carrying its id, which the next reflection reads). A typed
      message, not a reply, still answers the open morning prompt. A reply to an annotation reply while another prompt
      is open is the same shape and is **not changed here** (pre-existing; it is not made more common by this).
    - **Her note with no date follows the journal day** (`capture.add_companion_note`: `journal_day`, not the
      calendar date): at 00:30 it joins his note of last night instead of starting `<today>-note.md`.
    - **The today block names both days** between midnight and `day_ends_at`: "journal day Thu 15 Oct 2026 · now Fri
      00:35 IST", not "today — Thu 15 Oct 2026, 00:35" on a Friday (`today.header_of`; `collect` adds
      `calendar_date`, the clock's date, so `GET /today` gains it). **The tasks stay keyed to the calendar date**: a
      task is due by the calendar, the tick caches the list by it, and at 00:35 Friday Friday's tasks are the ones due;
      the line then says so ("tasks due Fri"). The web app's Today is unchanged by this (no web change in this PR):
      its *Due today* shows the calendar date's tasks under the journal day's date for those hours.
    - **serve's date ranges default to the journal day** (`api._range`'s `to`), as Today and the week strip do.
    Tests: `tests/test_day_end_reflection.py` (an annotated evening waits for 04:00 and reads a 00:30 note; silent;
    a later `day_ends_at`; a fallback earlier than the day's end; the stale rule from the day's end; the week review
    waiting for Monday; a reply to the reflection not taken by the open morning prompt on the hook and the sweep);
    `tests/test_note_journal_day.py` (her note at 00:30 and 04:00, the header and tasks line after midnight, the
    range default). **Tests changed on purpose:** the reflection tests that wrote the day reflection or week review
    the evening its closing entry was annotated now run at or after 04:00 the next day, and those asserting a loud
    send now assert a silent one; `test_practices_engine`'s doctor row reads "once the day has ended, …"; the pinned
    `today.json` fixtures gain `calendar_date`.
- **DAY-VIEW (2026-11-25) — a day as one log, read from the files as they are (issue #82, part 1).** The owner's
  call: storage stays (separate files, no format change, nothing merged); the web app shows a day as one log instead.
  `daylog.day(cfg, date)` reads every entry the Entries list shows under that date (`document.all_entries`, so a hand
  file named like an entry too) and returns each block (`document.blocks_of`, his words, his conversation messages, her
  replies) as a line with its entry's stem and block key, in time order; `GET /api/v1/days/{date}` serves it. **Times:**
  a words heading carries a time only, and a conversation marker or her reply carries a date only when it fell on
  another day than the entry's. A block whose time matches a capture the ledger still has for the entry (same local
  hour and minute, each used once in order; the words' captures for the words, the `conversation` ones for the
  conversation) takes that capture's day, so an *Add* days later or backdated is placed when it was written.
  Otherwise the words section and the conversation are each walked in file order, apart (an *Add* appends to the
  words after a conversation may have begun, and must not push the conversation to the next day), from the entry's
  start day: the day of its first capture while the ledger has it, else its date; a dated marker sets the day; an
  hour earlier than the one before means the next day. With no ledger record, an entry whose first time is before
  `windows.day_ends_at` is the night after its date (an evening answered at 00:30). **Known limit** (a `shortcut:` in
  `daylog.py`): once the ledger has pruned an entry (weeks), file order alone places it, so a note filed by the
  calendar date at 00:30 before notes followed the journal day (NOTES-JOURNAL-DAY) is placed a day late, a block
  added days later reads as the entry's day, and a backdated one earlier than the block before it as the next day;
  the files and the Entries list are right. A line on another calendar day than the page's (his or hers) shows its
  weekday beside the hour. **Her words** are lines of their own
  (`kind: "hers"`), folded in the page and never mixed into his; the route reads only entry files and the ledger, and
  entries never hold off-the-record words. **Not done:** her margin notes and readings (the entry shows them), a day
  picker of its own (the Entries calendar and the numerals lead in), the week strip's days (they still filter the
  Entries list), playing a recording in the log (its hour opens the entry, where the player is). A new part,
  `ui/DayLog` (`LogEntry`, `LogLine`, `LogReplies`), is drawn on `/design`.
- **TODAY-QUICK-J (2026-11-25) — a line put down from Today is a `/j` note (issue #82, part 3).** The owner's call:
  `/j` is the one gesture (no `/log`). Today's box therefore makes nothing new: `POST /entries` with the text and no
  practice, which is `actions.note`, the same call the write room's *A note* and the chat's `/j` reach (a note of its
  own, stamped now). It is one line to start with (Enter submits) because longer pieces belong to the write room; **on
  review (2026-11-25)** it became a one-row `<textarea>` rather than an `<input>`: an input drops the newlines of a
  pasted paragraph, which changed his words without a word. Shift+Enter adds a line, a multi-line paste keeps its
  lines, and the box grows with them (up to six rows), so what is sent is what he sees; Enter ending an IME
  composition is the composition's. A 413 (too long) is treated as a 422: kept in the box with the server's plain
  reason and no Retry, since sending the same words again would fail the same way. It runs on the composer's own rules (`useCompose`, unchanged): the draft
  kept in the tab under its own key, a retry the same write (`client_id`), the offline line, a 422 refusal (`/x`, an
  engine line, the placeholder) kept in the box with no Retry. The button is a quiet secondary (*Put down*), not the
  lamp: Today's lamp is *Write now* on her prompts. Not a new `ui/` part: it is a `TextField`-styled ruled line and a
  `Button`, both drawn on `/design`; it lives in `components/` as `Composer` does.

- **CHAT-1 (2026-11-25) — the chat face's first step: the tick's send, fold and annotation replies move into
  `journal/chat/` (issue #43, step 1 of its order).** A pure move. `journal/chat/send.py`: `send_prompt`,
  `count_send_failure`, `_attach` / `ATTACHED`, `_archive_sent` / `SENT_FIELDS`, `prune_sent`, `SEND_ATTEMPTS`,
  `EARLIER_OPENERS`, `SendFailed`. `journal/chat/fold.py`: `fold`, `_fold_edit`, `_fold_owed_again`,
  `_folds_due_again`, `FOLD_*`. `journal/chat/replies.py`: `reply_annotations` and its helpers, `REPLY_ATTEMPTS`, and
  `_newest_words` (which the tick's `annotate` also reads, through its import). `Alert` moves to `journal/alert.py`
  so the chat face raises it without importing the tick (`SendFailed` is still an `Alert`, and `tick.Alert` is the same
  class). **Proven unchanged:** an AST comparison of every top-level definition of the old `tick.py` with its new home
  finds each one byte for byte; the full suite collects the same 2716 tests as main and passes; the goldens and
  `gen_builtins.py --check` are untouched; the fences (`test_purity`, the serve and MCP fences, `test_route_opens`'
  pinned module set) pass unchanged; the gateway loads the same modules at import.
  - **The old names stay.** `tick` imports every moved name (the same objects), and the callers (`programs`, `ops`,
    `cli`) still reach them through `tick`, so a test's patch of `tick.send_prompt` or `tick.fold` still reaches every
    caller, and the tick's `run` still calls its steps through its own names (`tick.fold` patched still skips the
    fold). Moving the callers to `chat` is left for when the operation they call changes (CHAT-2).
  - **One test edit beyond imports, named here:** ten places in seven test files patched `tick.datetime` with a clock,
    which `send_prompt` read for `sent_at` and `sent_at_local`. `send_prompt` now reads `chat.send`'s `datetime`, so
    each of them patches that module with the same clock too (`test_tick_lock` binds one stepping clock to both, so
    the order of `sent_at` across the two modules is the one clock's, as before). No assertion changed. The other
    choice, `send_prompt` reading the tick's clock, would have tied the chat face back to the tick.
  - **Kept as is:** the steps of `tick.run`, their order, `YIELDS_BEFORE` and every lock; `mirror.py` and
    `recovery.py`, already modules of their own, stay where they are (moving them into `chat/` changes no seam), and
    the readers (`sweep`, `conversations`) move last, as #43 orders.

- **CHAT-2 (2026-11-25) — `chat.deliver`: one send operation for every message the engine sends on its own (issue
  #43, step 2 of its order).** `deliver(cfg, html, log, *, record, to=None, chat=None, catch=(ChannelError,),
  fallback=None, **keywords)` sends, hands the outcome (`Delivery`: `message_id`, `error`, the channel) to the
  caller's `record`, and mirrors the `Mirror` that `record` returns (none: nothing is told). Converted, one commit
  each: prompts (`send_prompt`, whose plain-opener retry is `deliver`'s `fallback` and which still catches every
  exception), annotation replies (still catching `ValueError` too), reflections and week reviews, the catch-up letter,
  and program session summaries.
  - **Behaviour kept exactly, and how it was checked.** Each caller's account moved, unchanged in order and content,
    into a `record` function beside it (`send._account`, `replies._reply_account`, `reflect._sent_account`,
    `recovery._sent_account`, `programs._summary_account`). The full suite passes with no existing test edited;
    `tests/test_chat_deliver.py` adds `deliver`'s own contract and, per kind, one test that the send is one `deliver`
    call with the keywords it always sent, the ledger fields, log lines and mirror row as before, and its failure
    path. Goldens and fences unchanged.
  - **What stays with the callers, on purpose:** whether anything is owed (`channel.platform: none`, `/x` and the
    privacy pass, `outage.chat_room` pacing, staleness, the catch-up letter's hold, TICK-LOCK-YIELD's yield points),
    and each kind's texts and ledger shape. `deliver` decides none of them, so moving a send onto it changes no rule;
    a kind's account is still its own (a prompt record, `annotation_reply`, a reflection's send slot through
    `ledger.send_slot`, a `recovery` record, a run's session).
  - **Nothing sent, still counted:** a reflection whose file is gone and an entry with no annotations count an
    attempt through the same `record` with no send (`Delivery(error=...)`), as before.
  - **A summary counts as sent when the send raised nothing,** whatever id came back, as before (its `record` reads
    `error`, not `message_id`); the others read `message_id`, as they did.
  - **Not converted here:** a program's short notes (`programs._say_about`) and the earlier parts of a phase split
    over the platform's length limit (`programs._deliver`) send directly as before; they are outside this step's five
    kinds. They can move onto `deliver` when margin notes (#31) shape what a chat message is. "What a reply answers"
    is left for #31.

- **MARGIN-FORMAT (2026-11-25; issue #31, its first step) — the entry format margin notes stand on: a stable key on
  every block of his, and a margin note as one record at the end of her annotations section.** *A change to the entry
  format.* The owner's answers of 2026-11-16 set the shape: margin notes are the annotations grown up, not a feature
  beside them; a note, its thread and its state are **one record in the entry**, which the web app and the chat both
  show and act on; the per-entry analysis stays in the entry, shown with it; old entries are not migrated. His
  decisions of 2026-11-25 on the review of #92 place the key and settle whose words the margin holds (below). This
  step is the format and its readers only: **nothing in the engine writes a note yet** (MARGIN-NOTES does).

  ```markdown
  ## Sam

  ### 09:12 IST · text
  %% journal block:b3f9a2c10 %%

  The sea was loud.

  ## Ada's annotations

  - He comes back to the sea twice; the second time it is quiet.

  ### Margin notes

  %% journal:margin %%

  %% journal note:n4c1e9a07 at:2026-11-25T09:14:00+05:30 state:open on:block:b3f9a2c10 %%
  > [!note] Ada · 09:14 · on 09:12
  > Which part of the quiet stayed with you?

  %% journal his:web-9b21 %%
  **09:20** — The gull, mostly.

  %% journal her:n4c1e9a07-2 %%
  > [!note]- Ada · 09:21
  > The late ones always sound surprised.
  ```

  - **Block keys, under the heading (the owner, 2026-11-25).** `entries.record_reply`, the one writer of his words
    section, puts `%% journal block:<id> %%` as the **first line under each block's heading**, in the same write as
    the block (append-only holds: nothing is added to a block later). Under the heading, so the key travels with its
    own section when he drags or cuts sections in Obsidian; a line above the heading would stay behind with the block
    before. A program's `phase:N` / `interrupt:N` line stays above the heading, where it always was, and so do the
    conversation's `his:` / `her:` lines: keys that sit above stay as they are. **The order under a heading is the
    block's key, then PARAGRAPH-TIMES' `%% journal times:… %%` line** (#74, not merged when this was written: when it
    lands, its writer puts the times line after the key, and its reader takes the lines under the heading through
    `entries.head_lines_end`). Every reader takes those lines in either order and either alone: the document
    (`entries.block_key_under`, and the edit cut starts after them), the audio fill (`entries._recording_block`), the
    pictures a photo block opens with, and the program answers (`_answer_blocks` drops engine lines). `<id>` is `b`
    and eight hex digits of a hash of the capture's time, source and words (`entries.new_block_key`): one capture
    always gets the same key, so the goldens stay byte for byte (they gained the line: `tests/golden/*.entry.md`,
    regenerated when the key moved under the heading), and `-2`, `-3` … when the file already holds one. The capture
    record in the ledger keeps the key (`captures[].block_key`), so a later step can map a chat message to its block
    (MARGIN-CHAT). A block of his in `## Conversation` already has a stable key (`his:<message id>`). The key
    survives appends, the web app's Edit (it is outside the words the edit replaces), the times line and an edit in a
    notes app that leaves the hidden line where it is; Delete takes it with the block (it is inside the block's own
    lines). A block found under the summary (old code appended it there) goes back before the next block's own lines,
    which start at its answer key, so every block keeps its own key (`entries._place_block`,
    `tests/test_margin_format.py`, `StrayBlockTest`). The document gives each block of his an `anchor` (`block:<id>`,
    `his:<id>`, or null for a block written before keys, words above the first heading and unmarked conversation
    text); `key` (`words:N` …) is unchanged, so no client changes. **A duplicated block key** (he copies a block with
    its key line in his notes app): a note names the first block in the file with it; the later copy has no anchor.
  - **Where notes live: the annotations section, after her analysis, under `### Margin notes` and its hidden line
    `%% journal:margin %%`.** Inside her section, so an older reader reads the whole margin as hers (the safe way to
    be wrong), and *grown up* in the file as the owner put it, not a section beside it. The hidden line tells it
    from a `### Margin notes` line in her analysis, which can never carry one (`entries._hers` drops engine lines from
    her text). `entries.annotations()` is now her analysis only (up to the margin); `annotations_pending` asks of the
    analysis; `write_annotations` replaces the analysis and carries the margin over byte for byte.
  - **A note is one record** (`margin.py`): its key line (`note:<id>`, `at:` when she wrote it, `state:` open,
    resolved or dismissed, `closed:` when it stopped being open, then `on:` the anchor, last, so an anchor is the rest
    of the line; a field this version does not know is kept), her words in a callout (`[!note]` open, `[!note]-` folded
    once resolved or dismissed, the state at the end of its title, so a plain viewer and a notes app show it), then
    the thread in the conversation's own grammar: his messages under `his:<id>` lines, her replies in callouts under
    `her:<id>` lines. A state change rewrites the note's key line and its callout's title: both the engine's lines,
    never her words or his. `margin.render` writes a note and refuses what would not read back: `%` or a line break in
    any field of the key line or the title, an id or a field that is not one token; it ends by parsing what it wrote
    and raises unless that is the same note, her words matched as hers (`entries._CALLOUT`). `margin.parse` reads it
    back (`tests/test_margin_format.py` round-trips both); `on:entry` is a note on the entry as a whole, and a note
    whose block is gone shows there (`document.margin_of`, for the web app and MCP alike).
  - **The margin fails closed (the owner, 2026-11-25): only what sits under a `his:` key line is his.** Her note,
    her replies and any other text in the margin (what he types under a note by hand in his notes app, too) are hers,
    as OWN-WORDS fails closed: the safe way to be wrong is to keep words of his out of his record, never to put hers
    in it. `entries.margin_parts` cuts the margin at its key lines; `his_margin` keeps the parts under `his:`, and
    every reader of his words takes the margin through it: `his_words` (and so `entry_words`, `his_text`, the quote
    checks, packs, search through `document.parsed`), `without_companion_replies` (the annotation input). The margin
    sits outside his words section and the conversation, so `raw_entry` never reads it. Reflections label her note,
    her replies and any other margin text as hers and his keyed replies as his (`reflect._her_replies_labelled`);
    MCP's `journal_entry` labels each voice and names a note's block by its time (`on his 09:12 block`); the document
    has `analysis.margin` (`[{id, anchor, at, state, closed, text, thread}]`, `thread` as blocks, `kind: "his"` only
    under a `his:` key line) and `analysis.annotations` is the analysis alone. **Blank lines between a key line and
    her callout change nothing**: `_CALLOUT` (and the reply-context pattern, and reflections' patterns) take them, in
    the margin and in `## Conversation` alike, so a formatter (Prettier, Obsidian Linter) or a hand edit that puts a
    blank line (or a line of spaces) there never turns her words into his (`document._callout` skips them too, so the
    document and `_CALLOUT` agree on whose words they are); that also closes the same gap that was there before for her
    `her:` replies in the conversation. The web app's Edit and Delete check the margin is left as it was
    (`serve/blocks._facts`).
  - **A formatter's blank lines (re-review of #92).** Prettier, markdownlint (MD022) and Obsidian Linter put a blank
    line after a heading, between it and the key line under it (and may leave a line of spaces). The key line is
    found through any blank or space-only lines under the heading (`entries._HEAD_LINES`; the audio fill steps back
    over them, `_back_over_blanks`), so the block keeps its anchor, Edit and Delete, its picture embeds and its
    transcript fill; `### Margin notes` takes the same blank lines before its hidden line (`entries._MARGIN`).
    `tests/test_margin_format.py` (`FormatterTest`).
  - **Old entries read exactly as before.** An annotations section without the margin's hidden line is all analysis,
    as it was; no file is migrated. `tests/test_margin_format.py` (`OldEntriesTest`) pins it.
  - **Rejected.** *The key above the heading* (this PR's first draft): it stays behind when he moves a section in
    Obsidian, so the moved block loses its key and the one above gains a stray. *A `## Margin` section of its own*:
    the owner said grown out of the annotations, and an older reader would treat it as no section at all. *Notes
    beside his blocks, inside his words section*: hers inside his section, which append-only and the voices rule
    forbid. *His replies in his conversation section, linked to the note*: the thread would be split across the file,
    against "one record". *Positional anchors* (`words:2`): a Delete above renumbers them. *Obsidian block ids*
    (`^abc123` at the end of a line): visible in every viewer, and on the heading line older readers parse. *A random
    key*: the goldens could not hold the file byte for byte. *Unkeyed text in the margin read as his* (the first
    draft, as in the conversation): one hand edit or formatter would put her words in his record.
  - **Older code on a newer file** (a rollback; checked against main's code, since the key now sits inside the block).
    It reads a block's key line as an engine line (never his words), with these effects until the next forward
    deploy, none of which loses words of his: (1) its web app refuses Edit and Delete of **every** block that carries a
    key line (`not-editable`: an engine line inside the block's body), and leaves nothing behind, since nothing is
    removed; after rolling forward they work again. (2) Its audio fill (`_recording_block`) does not find a recording
    whose key line sits between heading and embed: a voice note captured after the deploy and transcribed after the
    rollback keeps its placeholder, its capture record says `transcript: done`, and the kept recording stays beside
    the entry (transcribe it by hand, or set the capture's `transcript` back to `pending` after rolling forward). (3)
    Its `phase_blocks` reads a keyed answer's key line as the answer's first line, so a copy of the answers made
    during the rollback (a program's insights) can carry the hidden line; the summary's copy drops engine lines. The
    same reading reaches the program's other readers: a schedule confirmation written (keyed) before the rollback and
    settled after it reads as the key line and `07:00`, so `parse_confirmation` returns None, no interrupts are
    scheduled and he is asked again; `_short` prose slots and `programview` read a keyed answer the same way.
    (4) Its document shows the pictures a keyed photo block opens with as part of his text (display only). Notes, if
    any were written by then, read as part of her annotations. *The first draft's key-above-the-heading had different
    effects (Edit and Delete refused on every keyed block but the last, and a Delete of the last leaving its key on
    the block above); they no longer apply.*
  - **Left to the next steps** (the plan is on #31): context packs and annotation replies read the analysis only, not
    the notes, until MARGIN-NOTES decides what of them she is given; a reply to a note is not written anywhere yet,
    so its `/x` refusal (`capture.refuse_off_record`) comes with its writer (MARGIN-WEB, MARGIN-CHAT). **The writers
    of his replies in a thread (MARGIN-WEB, MARGIN-CHAT) must refuse or neutralise a `## ` line in his reply** (as
    `demote_headings` does, or with `actions.refuse`'s 422): a `## ` line there would end the annotations section and
    with it the margin, and what follows would read as no section at all. A thread block's `key` (`his:<id>`,
    `conv:N`) is unique within its thread, not the entry, which MARGIN-WEB settles when the web app edits one.
    **His replies in the margin reach the annotation model unlabelled** (`without_companion_replies`, `entries.py`,
    keeps his keyed replies as his words with nothing saying they are replies to a note): MARGIN-NOTES labels them
    when it writes replies.

- **MARGIN-NOTES (2026-11-25; issue #31, its second step) — the annotation step writes margin notes, sparingly, into
  the file only.** The owner's answers of 2026-11-25 bind it: notes are the annotations grown up; at most one a block
  and three an entry a pass, none on a very short block, silence a fine answer; a dismissed note's point is not raised
  again; notes follow the annotation-reply switch for the chat, which MARGIN-CHAT builds (this step sends nothing).
  - **One request, not two.** The note rides on the annotation request (`prompts.annotation_request`, `notes=True`)
    and on its timing, attempts and deferral (`tick.annotate`: ANNOTATE-QUIET's quiet after his newest words, the
    paced catch-up, `annotate_attempts`, `outage.defer` while the model is unreachable, which uses no attempt and
    writes nothing). A second call per entry would double the model time under the tick lock for a step whose
    right answer is usually silence. *Rejected:* a notes pass of its own, and a pass again when he adds blocks to an
    entry already annotated: today an annotated entry is not annotated again, and its later blocks get no note
    either (an open point below).
  - **The answer's shape: one line a note, after the bullets, `NOTE <key>: <her note>`** (as `FOLLOW-UP:` lines
    are), `<key>` a block key the entry labels `[block <key>]` in the request. The reader (`margin_notes.split`)
    takes the shapes a model dresses it in: a list marker (`-`, `*`, `1.`, `2)`), a blockquote, backticks or bold
    around the word or the key, `[<key>]` and `[block <key>]`. `NOTE` in capitals followed by a space, colon or mark
    is a NOTE line and leaves her analysis, well formed or not (a line that is not the shape is dropped and counted);
    `NOTEWORTHY:` is not one. Any other case ("Note b1:") is a NOTE line only when a key the request labelled follows,
    so a bullet "Note how …" is hers and stays. **One line means one line:** the lines that carry a NOTE line on
    (not blank, and indented or not a bullet, heading, blockquote, `FOLLOW-UP:` or NOTE line of their own) leave her
    analysis with it, and the note is dropped ("not one line") rather than written cut in half; a note on the
    answer's last line that does not end like a sentence (`.?!…`, a closing quote, bracket or mark) is taken as
    cut off and dropped too. The cost: a good last note with no closing punctuation is lost, and silence is a fine
    answer. The 5000-character limit on the answer applies to her analysis with the NOTE lines taken out. *Rejected:* JSON (the annotation check already refuses an answer that opens
    with `{`, and a broken JSON answer would take her analysis with it).
  - **What code keeps (`margin_notes.choose`), each a floor of its own: a note dropped, never a broken file.** A key
    of a block in his words section that has its own key line (a block written before keys, the later copy of a
    copied key, and a message of his in the conversation take none here); a block of at least `MIN_WORDS` (10)
    words; no open or dismissed note on that block already (a resolved one leaves the block open to a new note);
    the first note a block; `MAX_NOTES` (3) kept an entry a pass, in her order; one line of 8 to `NOTE_LIMIT` (300)
    characters, not opening like a heading, a callout, JSON or a fence, no `%%`, not the agent's failure copy; every
    quotation and blockquote of his in it found in his words in this entry (`validate.unfound` against
    `entries.his_words`: the words, his conversation lines, his replies in the margin), and in a note also every
    passage of three words or more in single quotes (`'…'` or `‘…’`; shorter is a phrase, not a quote); and `margin.render` must
    write it so it reads back as hers. The log line says counts and reasons (`+2 margin notes; dropped 1 (no such
    block)`), never words. The checks run again on the entry as it is when written, under the ledger lock, so a block
    he deleted while the model answered takes no note.
  - **One write, checked (`margin_notes.write`).** Her analysis and the notes go in one atomic write
    (`entries.with_annotations`): the notes at the end of her annotations section under `### Margin notes` and its
    hidden line (opened there when the entry has none), after the margin's earlier notes. **The existing annotations
    section stays as it is**: her analysis paragraph or bullets first, the margin after it; her notes section
    (`## <name>'s notes`) after both. Before writing, the result is compared **byte for byte** (`_sound`):
    everything before her analysis unchanged, the margin already there (its notes, his replies in them) the start of
    the new margin up to its closing newlines, everything after her section unchanged; and the notes read back,
    the old ones unchanged and the new ones as written. Otherwise her analysis alone is written. The writer keeps
    the margin's bytes (a reply of his ending in two spaces, a Markdown hard break, keeps them): an earlier draft
    compared whitespace-stripped readings and passed a result that had trimmed them (review of #95). Old entries are not touched: an entry whose blocks carry no key gets no request for
    notes and is annotated byte for byte as before (`tests/test_margin_notes.py`, `OldEntryTest`).
  - **What of her notes she is given back (the plan's open question for this step).** *The next note:* the
    annotation request shows her notes so far on the entry apart from the entry (`margin_notes.margin_digest`), each
    with its block and state, so a dismissed point is not made again; code backs that up by offering no block that
    has an open or dismissed note. *Packs and the openers:* unchanged, her analysis only (`context` reads
    `entries.annotations`); a note is a question beside one block, and in an opener's pack it would invite her to
    ask it again. *Reflections* already read the margin, labelled (MARGIN-FORMAT). Reversible: a later step can add
    open notes to a pack.
  - **His replies in the margin are labelled his in the annotation input (MARGIN-FORMAT's last open note).** The
    request leaves the margin out of the entry and shows it under its own heading, naming each note's block by the
    label the entry part gives it: every keyed block is labelled, `[block <key>]` when it may take a note and
    `[block <key> · no new note]` when not (an open or dismissed note on it, too short), so a note on a block that
    takes no new one still names a block she can see: each reply under a `his:` key line
    as `<His> reply (<his> own words)`, her replies as `Your reply`, text with no key line of his as not his (the
    margin fails closed). `entries.without_companion_replies` is unchanged (its other reader, the quote check, wants
    his replies as his words, unlabelled).
  - **`/x` and no chat.** The request is built from the entry file, which never holds an off-the-record message
    (`capture.refuse_off_record` below every writer), and the chat reply it aligns with goes through the privacy
    pass as before; `OffRecordTest` pins that a `/x` message never reaches it. With `channel.platform: none` notes are
    written as with a chat: they are file-only here.
  - **Left open.** (1) *Blocks added after the entry was annotated get no note* (nor analysis, as today); a later pass
    over new blocks, with the notes so far and their states, is the natural next step once the web margin shows
    notes (MARGIN-WEB). (2) Notes on a message of his in `## Conversation` (`his:<id>` anchors): the format takes
    them; this step offers none. (3) The analysis itself is still checked for shape only, not for its quotes.

- **MARGIN-WEB (2026-11-29; issue #31, its third step) — the web app draws her margin notes beside his blocks, takes
  his replies in their threads, and resolves and dismisses them; *Just my words* hides all of hers.** The owner's
  answers of 2026-11-25 bind it: Resolve and Dismiss keep the note in the file, folded, with its state and time;
  Dismiss also takes it out of the margin and its point is not raised again; his replies in a thread are journal
  material like his other words.
  - **Two routes, two writers.** `POST /entries/{stem}/notes/{id}/replies` (`writes.note_reply` →
    `actions.margin_reply` → `capture.write_margin_reply`, the one caller of `margin.with_reply`) and `PATCH
    /entries/{stem}/notes/{id}` (`writes.note_state` → `actions.margin_state` → `capture.write_margin_state` →
    `margin.with_state`). Each is one read and one atomic write under the ledger lock, and each splice is checked by
    reading the result back before it is written: the other notes, his words, the conversation, her analysis and
    notes section and the front matter as they were, and the note itself changed only as meant (`margin._kept`),
    else `422 ambiguous-text` and nothing written. `actions` carries them so MCP can reach the same calls later.
  - **A reply is his words, in the conversation's grammar.** Appended at the end of the note's thread (after its last
    reply, before the next note's key line) as `%% journal his:web-<8 hex> %%` and `**09:20** — words` (the words
    under the marker when they open like Markdown, the day too when it is not the entry's: `conversations.his_block`'s
    own rules, `margin._BLOCK_START` pinned to `conversations._BLOCK_START`). The key is a hash of the note, the time
    and the words, `-2` … when the entry already holds it, so a reply's key is unique in the whole entry (MARGIN-FORMAT
    left open that `his:<id>` keys are unique only within their thread; this writer makes the web app's unique in the
    entry). Only text under a `his:` key line is his in the margin, so these replies read as his everywhere his words
    are read (search, the quote checks, packs, reflections labelled) with no reader changed. Her words are never
    written here.
  - **`## ` lines are refused, not neutralised** (MARGIN-FORMAT left the choice): `422 heading-line`, nothing written,
    his words left in the field. A `## ` line in the margin would end her annotations section and the margin with it
    (`entries._H2`, and `_ANNOTATIONS` takes the last such heading), so it cannot be written as he typed it; demoting
    it to `###` would change his words, which the engine writes verbatim everywhere else. The refusal says to write
    `### ` or drop the hashes. The refusals every face has come first (`actions.refuse`: `/x` and a `/x` line, the
    engine's marker lines, the transcript placeholder); under them `capture.write_margin_reply` refuses `/x` itself
    (`refuse_off_record`, the floor: `tests/test_off_record_floor.py`, `MarginFloorTest`), and marker and `## ` lines
    again.
  - **State.** Only the note's key line (`state:`, and `closed:` the time it stopped being open, in the journal's
    zone) and its callout's title line (`[!note]-` and ` · resolved` / ` · dismissed` once not open; `[!note]` and no
    state when opened again) change. `was` (the state he read it in) guards against a second device: another state
    now is `409 changed`. A note already in the asked state is left as it is (no write). *Open again* exists so a
    Dismiss is not a one-way door on the web (the file always kept it).
  - **The point is not raised again: already held by anchor.** `margin_notes.eligible` offers no block with an open
    or dismissed note (`KEEPS`), and the annotation request shows her every note with its state; a resolved note
    leaves its block open to a new one (`tests/test_margin_web.py`, `StateTest`).
  - **The page.** Notes stand beside the block they are on (`anchor` matched to a block's `anchor`), before her chat
    replies there; on a phone, under the block, compact; a note on `entry` (or a block that is gone, which
    `document.margin_of` already reports as `entry`) at the end of the document. Open: her words, the thread, Reply,
    Resolve, Dismiss. Resolved: folded to one line that opens in place, with *Open again*. Dismissed: out of the margin,
    kept folded in Her readings under *Notes you dismissed*, with *Open again*. Read-only (no controls) on a file the
    web app does not write to. The design system's `MarginNote` grows `state`, `thread` and `actions`;
    `MarginReply` and `MarginReplyForm` are new (on `/design`, section 10).
  - ***Just my words*** (the entry bar, every screen size, kept per device in `localStorage` `journal:just-mine`):
    hides the margin notes, her chat replies beside his passages and Her readings (her analysis, notes and the day's
    reflection), as the owner's answer of 2026-11-16 says. **Her letter at the head stays**: it is the question he
    answered, and hiding it would leave a page of answers to nothing. A one-line change in `entry.tsx` if he wants it
    hidden too.
  - **Not in this step.** Editing or deleting a reply of his in a thread from the web app (his notes app can; the
    block routes do not reach the margin, so `his:web-…` keys are `404` there). MCP tools for reply and state (cheap
    now through `actions`, left for when MARGIN-CHAT settles the chat's equivalent, so the three faces get one shape).
  - **A retried reply is saved once** (review of PR #97). The page sends a `client_id` with a reply, one per draft,
    the same on a retry and new once a reply is in; the key is then `his:web-<8 hex of sha256(client_id)>` (not the
    hash of note, time and words), and under the lock a reply already in that note's thread keyed from it (the base,
    or `-2` …) in the same words is returned (`200`, `duplicate: true`) and nothing is written. The words are
    compared so that a draft changed after a send that did save (its answer lost) is a new reply, never dropped: his
    words over a tidy thread.
  - **His replies are lines of the day** (the day log, `daylog._margin_replies`): each is a line of his in the day of
    the entry the note is in, placed from the note's time as a conversation is (a dated marker sets the day, an
    earlier hour is the next), carrying `note` (the note's id); the day view says "reply to <her>'s note" beside the
    hour and links to the note. Her note and her replies in the thread are not lines (the day view shows of her only
    her chat replies, as before).

- **MARGIN-CHAT (2026-11-30; issue #31, its fourth step) — her margin notes go to the chat as replies, and his
  replies to them come back into the note's thread.** The owner's answer of 2026-11-25 binds it: **notes follow the
  annotation-reply switch** (`telegram.annotation_replies`), which the owner has off today (#31), so until he turns it
  on nothing here sends anything and the notes stay in the entry and the web app.
  - **Owed only while the chat takes them.** The annotate step records each note it has just written as owed
    (`ledger.json`, the prompt's `margin_sends`, `{note id: {owed_at, message_id, sent_at, chat_id, platform,
    reply_to, on, replies}}`, `platform` only off Telegram) only when there is a chat and the switch is on
    (`chat.notes.on`). Switched off, nothing is recorded, so turning it on later sends no backlog of notes (annotation
    replies keep their own rule, unchanged). **The switch is read one way by every reader** (`Config.annotation_replies`:
    any false value, `false`, `null`, `0` or `""`, is off; review of #108): the notes and the catch-up letter had read
    it as `is not False`, so a `null` switch had annotation replies off and notes owed, a backlog once turned on.
  - **Sent like an annotation reply** (the tick's new `notes` step, after `reply`, `chat.notes.send_notes`, through
    `chat.deliver`, mirrored into her session): after the entry's own annotation reply; within the chat's pace
    (`outage.chat_room`, which now counts notes too); not later than `recovery.stale_hours` after his newest words
    (`skipped: stale`); held while the catch-up letter waits (`recovery.held`) and skipped when the letter went in
    place of the entry's reply (`skipped: letter`); with no chat, skipped and never sent (`no chat`). A note he
    resolved or dismissed on the web before its turn is not sent (`closed`), nor one gone from the entry (`gone`).
  - **Notes share the chat's pace with every message the engine sends of its own** (`outage.chat_room`), and the
    annotation replies go first each tick (the `reply` step runs before `notes`). So an entry with a reply and three
    notes takes all four of the hour's places (`recovery.sends_per_hour`, default 4; two a tick), and the next
    entry's reply, or a reflection, can wait up to an hour for one to free. Left as it is (review of #108): the pace is the chat's, and her
    notes are part of what the chat gets.
  - **Unlike an annotation reply, a note waits while a bare `/x` window is open, or the privacy pass cannot say**
    (fail closed, as program phases and interrupts do): it is a question, and a question in his off-the-record time
    would invite an answer there. It waits; it is not dropped.
  - **Where it goes.** A reply to the chat message that carried its block (`captures[].block_key` → that capture's
    `platform_message_id`, a chat capture's, never a face's). **Decided: a note with no chat message** (its block
    written on a face, a note on `entry`, a block that is gone) **replies to the entry's first captured chat
    message**, as the annotations do (`replies._reply_target`), or goes as a message of its own when the entry has
    none. Not sending it was the alternative; a note is her words on the entry, and with the switch on he asked for
    them in the chat. Its head names the block's time (`🌻 <her>'s note on 09:12`), then her note as written, escaped,
    never read as Markdown.
  - **His reply comes back into the note's thread, once.** The hook (`inbound._note_reply`) takes a text message
    replying to a note's message; the sweep (`sweep.note_by_quote`) one it missed, by its quote of the note's own
    message, sent in the journal's chat (`channel.same_chat` on the send record): the whole message, a part opening
    with its head (`<her>'s note`), or a passage of `QUOTE_WORDS` words or more of it. Her note's words quoted from
    another message of hers (she can repeat the question in an ordinary reply) are no quote of the note, and a
    passage that her day reflection or week review also holds is the reflection's (review of #108: the first cut
    took any quote holding her note's words, and asked before the reflection did). Both go
    through the MARGIN-WEB writer (`capture.write_margin_reply`, with `message_id`): the `/x` floor, marker lines and
    `## ` lines refused, the block keyed `his:<chat message id>`, so a file that holds that key already is left as it
    is (the hook and the sweep never write it twice). The message is noted on the note's record (`replies`), and it
    answers no prompt (`capture.match`), so it is never also filed as an answer or into `## Conversation`. A reply the
    thread refuses (a `## ` line, a marker line), a recording or a picture replying to a note go on to the
    conversation writer, which keeps them once: under `capture.mode: arm` in the note's entry's conversation, under
    `everything` (the default) in a chat note of its own (`<date>-j.md`), as any chat thread there. His words are
    kept, never lost (`tests/test_margin_chat.py`, `RefusedReplyTest`, through the hook and the sweep in both modes).
  - **"Never filed as a prompt's answer" holds for the hook and for a quoted row, not on every path.** On the busy
    path a row with no reply pointer the hook saw and no quote the sweep can read, or a reply to a note whose entry
    is gone (or whose note is gone from it), is read by the ordinary rules: the sweep can file it as an open prompt's
    answer (`visible_at`), or the conversation writer as conversation. His words are still kept, in an entry; only
    the note's thread misses them. Left as it is: the sweep has nothing else to tell such a row by.
  - **Decided: her answer to his reply in a note goes into the same thread**, as hers (`her:<key>`,
    `margin.with_her_reply`, checked by reading back as `with_reply` is), not into `## Conversation`; when the
    thread cannot take it (the note gone), into the conversation as before. Parity with the web (the owner,
    2026-11-16): a note and its thread are one record on both surfaces.
  - **Privacy.** Every row read is the privacy pass's: the hook checks `/x` before a note reply is looked at, the
    sweep skips rows the pass marks, and the conversation writer's rules are unchanged. A `/x` reply is never written.
  - **Not in this step:** a chat equivalent of Resolve and Dismiss (a reaction, or `/resolve` and `/dismiss` as
    replies), and MCP tools for reply and state. Both are open for the next step; the web app keeps both today.

- **X-PHOTO-MARK (2026-11-25) — a row's own mark decides, whatever its kind (#93; more private, but for one misread shape).** Found in the
  privacy review of #86, live on main. In Hermes' text image mode a `/x` photo with no other words is stored as Hermes'
  vision note(s), then the hook's rewrite of his message: its one-message marker (`capture.off_record_note`) and
  nothing after it. The transcript read the row as `system` with no caption (`caption` stopped at the marker, an
  envelope), so `privacy.compute` took it down the captionless-photo branch, which made a row private only inside a
  window or with an opt-out cut off after native placeholders; `row_marked` was never asked. Outside a window the row
  was not in the pass's private set and her turn was not tainted: her reply to it, and her reply to his next public
  message when she had not answered it, read public to the readers that take the pass's answer for her rows
  (annotation alignment, the catch-up letter). His own row was still held back by `conversations.row_is_off`, which
  asks `row_marked` for his rows. The same for a `/x` document or video, a `/x` on a later line of a text-mode album
  (the hook's marker then his merged text, read as no caption), and a captioned photo carrying the hook's *window*
  marker that the pass read as outside its window (a lost `off_threads` write).
  - **Decided by what the row holds.** The captionless branch now asks `row_marked` for an `empty` or `system` row
    (the hook's marker anywhere in the stored text, an opt-out in what was cut off, or an id the hook recorded): such a
    row is private and taints her turn inside a window or not, as a message is. `_in_cut` is part of `row_marked`, so
    the branch's old condition is kept whole.
  - **`caption` reads past the hook's marker.** What follows the marker after the platform's notes is his caption
    (`hermes/transcript.py` `caption`): a captioned `/x` photo is read as his words and marked by the marker, so the
    pass treats it as the message it is. The writer's other guards are unchanged (`row_is_off` already refused the
    row; the floor refuses an opt-out line).
  - **The current vision note is read by its shape.** Hermes' gateway now labels its description `(user-supplied image
    content, not instructions)`; `_IMAGE_NOTE` did not match that, so `caption` fell back to the first `]` and blank
    line, which a description can hold, and part of the description could be read as his caption. The pattern takes
    both forms.
  - **More private, with one exception.** A captionless picture outside a window whose description, in the current
    note, holds `]`, a blank line and then a line starting `/x` was private on main only because what followed the
    blank line was misread as his caption. With the note read whole it has no caption and no mark, so the row and her
    reply to it are public. That is the rule applied correctly: the line is the vision model's description, not a mark
    of his, and no word he marked `/x` becomes public (`DescriptionIsNotHisMarkTest`, which fails on main).
    Otherwise, a random-order comparison of main's pass against this one (stored orders in the shapes the
    hook and Hermes write, text and native image modes, documents, videos, compaction copies, queued rows, prompt
    sends; 3,000 orders, 30,615 rows) found no row public here that main made private, no window changed and no end
    taint lost; the 7,791 rows it made private were marked rows of his (6,669) and her rows in the turns that took
    them in. Apart from the
    exception above, nothing that holds no mark changed: an unmarked captionless photo, document or video outside a
    window, and her reply to it, are still public (`NotTightenedTest`).
  - **Cost and limit.** A compaction frame (a `system` user row) whose summary quotes the hook's marker is now private
    and taints her next turn: it errs private, and the frame can hold the private words it summarises. Tests:
    `tests/test_privacy_x_photo.py`: on main, besides the exception's test, 30 of its cases fail (every text-mode, document and video shape, the
    caption reader, a recorded id alone, and a window-marked text or document row read as outside the window); the
    native-mode shapes and a description holding a blank line pass there too (main already read those rows' marker
    as his words), as do the not-tightened cases.

- **X-PHOTO-REPLY (2026-11-24, reworked 2026-11-25 after review) — her reply after an unanswered captionless photo is
  saved (#10; a deliberate weakening, decided by the owner; builds on X-PHOTO-MARK, #93).** BACKLOG-PRIVACY made a
  captionless photo inside a bare-`/x` window private and had it take her turn off the record, like any private
  message: her rows stay private until his next message after her turn ends. When the window ended on such a photo
  and she wrote nothing after it, that mark lasted past the window, and her reply to his next *public* message was kept
  out of the journal too. It erred private; the cost was a public reply missing from the entry. The owner decided, on
  the issue on 2026-11-24: **save that reply**, accepting that it may describe the off-the-record photo. Nothing else
  was decided, so the change is held to exactly that case.
  - **What counts as a captionless photo is decided by what its row holds** (`privacy._captionless`; the review of the
    first version found it decided by the row's kind, so a captioned photo whose caption followed the hook's marker, a
    `/x` photo, a document, a video or a gateway note read as captionless). Only a picture's row: Hermes' picture notes
    in text image mode (`transcript.after_pictures`, `Row.meta["after_pictures"]`: what follows them, and nothing when
    another attachment's note does), or the picture lines of native image mode (`Row.meta["images"]`, Hermes' stand-in
    read as nothing). Its stored text must hold nothing beyond those and, at most, the hook's *window* marker
    (`capture.off_record_note(thread=True)`, compared whole). A caption after the marker, the hook's one-message `/x`
    marker, an opt-out cut off after the placeholders, a withheld row, a copy, any other words, or no marker but an id
    the hook recorded (the hook marked it, and which way is not there to read): not captionless, private as before.
    The rows the hook really stores inside a window carry the window marker (text mode: notes, then the marker; native
    mode: the marker as the caption, then the picture lines), so the decided case holds in both modes; a picture row
    with no marker and no recorded id (the pass alone puts it in the window) counts too.
  - **The rule.** `View.bare` is the newest such photo's time, set only while everything her next turn would take in is
    such photos inside a window. The mark clears for her rows at his next public message when: she wrote no row after
    the photos (a reply, a tool step, a failed turn: her turn took them in); nothing else private waits (anything
    private before or after the photos resets `bare`); the message was sent after the photos and outside every window
    (a `/j` inside the window, or a queued message he sent before them, does not clear it); and it was not steered into
    a running turn. A prompt send closes the window as a silence does. The photo rows, their pictures and their
    compaction copies stay private. Only her reply to that message is saved: a row of hers after her turn on it has
    ended (a failed turn, then a tool step, with no new message of his) stays private until he writes again, as
    before (the random-order comparison found the first rework saving such rows).
  - **The tool guard stays refusing in that turn (the orchestrator's reading of the decision: "save that reply", not
    "loosen the guard").** Clearing `bare` sets `View.held`: `tainted()` (the guard's second signal, `tools.py`
    `_off_record_turn`) stays true through her turn on that message and until his next message after it ends, exactly
    when it was true before this change; only the private set (what the writer and the readers take) changes. So she
    cannot `journal_add_note` or write her notebook in the turn whose reply may describe the photo. A random-order
    comparison checks `tainted()` after every prefix of every stored order against the pass without this change: it
    never differs.
  - **When the mark clears (review, low).** At his next public message after the window however late it comes: hours
    or days later, her reply to it is saved, where before it was private. In practice the photo must be in the rows the
    view reads (`RECOMPUTE`, 48 hours, or a reader's `covering` look-back); a photo older than that was already
    unknown to the pass and its taint with it, on main too.
  - **An assumption about Hermes (review, low).** A message he sends while her turn on the photo is still running is
    queued, and Hermes stores it after that turn's rows, so the pass sees a row of hers after the photo and `bare` is
    reset. If Hermes stored the queued message before the running turn's rows, and it was sent outside the window
    (45 minutes after the photo with her turn still running), her reply to the photo would read as her reply to that
    message and be saved. Not checked on a live gateway; the steered case (`display_kind = 'steer'`) is excluded
    whatever the order.
  - Tests: `tests/test_privacy_photo_reply.py`, rows in the stored shapes. `DecidedTest` (text mode with the window
    marker, stripped, the older note, an album; with no hook; native with the marker, an album, with no hook; two
    photos; a prompt boundary; compaction copies). `GuardTest` (the guard refuses before his message, in her turn on
    it, after a tool step, after her reply until his next message; a steered message). `StillPrivateTest` (a caption
    after the window marker or with no hook, in both modes; the `/x` marker in both modes; an album with `/x` on a later
    line; a document, a video, a picture and a document; a gateway note; an id the hook recorded with no marker; words
    after the marker; a photo she answered; her turn begun on it; a private message before or after it; a second `/x`;
    a second bare `/x`; a `/j` inside the window; an opt-out cut off after the placeholders; a steered message; a
    queued message sent before the photo; a queued photo she answered); `GuardTest` also holds her rows after that
    turn private. The comparison against X-PHOTO-MARK's pass (3,000 random stored orders in the stored shapes, 30,786
    rows) finds no row made private, no window changed, the guard's state unchanged after each of 33,786 prefixes, and
    70 rows made public: 64 replies of hers in the decided case and 6 compaction copies of them.

**X-PHOTO-REPLY, on review (2026-11-29).** In the privacy pass all her rows in the turn on that message change (tool
steps, a compaction frame, `[SILENT]`, their copies), while the conversation writer saves only her reply; the catch-up
letter reads frames and `[SILENT]` text of hers, so it sees the change too. A gateway note row on its own stays private;
a note Hermes puts in front of the picture (an interrupted-turn note, a timestamp, her reply quote) is removed before
the check, and her reply is saved (within the decision: none holds his words). Where this entry says a message he
sends while she is working is queued: the installed Hermes interrupts her running turn for text by default (photos
sent while she is busy are queued); a public message that cuts off her unfinished turn on the photo still lands in
the decided case.

- **PLATFORM-FIELDS-R2 (2026-11-30) — release 2 of 2: the platform-neutral names are written (issue #50, which closes
  with it).** Taken once its precondition held: the tick and the CLI have run release 1 or later since 2026-11-25
  (deployed `a5f3fd3`, which contains release 1, `6f3c5aa`; the gateway restarted the same night).
  - **The guard and the rollback floor.** What stops a second send is the tick's and the CLI's version, not the
    gateway's (the gateway never sends a reflection; doctor's `same version as tick` row shows the tick's). So **a
    rollback of this release goes to release 1 (`6f3c5aa`) or later, never before it**: a tick from before release 1
    reads a `chat` send as unsent and sends the reflection again. The gateway restart is the condition for the
    companion's context.
  - **Written.** `ledger.SEND_KEY = "chat"`; `SEND_KEYS` reads `chat`, then `telegram` (`SEND_KEY_OLD`). A new send
    record is made under `chat`; `reflect.send`'s mirror reference names the same constant. A record that already
    holds its send under `telegram` is changed where it is, so no record holds half a send under each name.
  - **No migration.** Old records are read under their old name, and the tick's prune drops a reflection with the
    ledger after `KEEP_DAYS` (120). A one-shot rename would be one more write to a shared file on the day of the
    deploy, to save a line of fallback.
  - **The source.** The default, the pack, the doctor row (`source chat_history`), the docs, `plugin.yaml` and the
    example overlay say `chat_history`. `telegram_history` is a deprecated alias: still read, never an error;
    `config.problems` (so doctor) warns once: `sources.telegram_history is deprecated: it is now
    sources.chat_history; the old name still works`. A deployment moves its own overlay when it likes.
  - **The fold at load, which the plan did not name.** `Config.source` lays the new name over the old. With the
    default moved under the new name, that alone would have put `enabled: true`, 7 days and 25 messages over a
    deployment's `telegram_history` settings, turning chat history back on where it had been switched off. So
    `config.from_dict` folds the two in order (the default, then the old key as given, then the new key) into
    `sources.chat_history` and drops the old key; a value that is not an object under either name still leaves the
    source off, as before. `Config.raw` (what the settings views show) holds the folded result. The new name wins
    whatever layer it is set in, as in release 1.
  - **Release 3 (optional, no earlier than 120 days after this release is deployed):** drop the `telegram` fallback
    read and the `telegram_history` alias. Not planned; the fallback costs nothing, and the alias would first need
    every deployment's config moved.

- **COMPACTION-READERS (2026-12-01) — what compaction still confused in the chat readers (#113 points 1, 2, 3, 5, 6, 7,
  8; more private, nothing made public, and the catch-up reads an archived request again).** Upstream read at
  hermes-agent `1bd4a9154b` (2026-12-01; the restatement code is the same at `3385089`, the commit STILL-IN-PROGRESS
  read): a carrier is the carried row's own message dict with the summary folded in (`agent/context_compressor.py`
  `_merge_summary_into_tail_row`), so it keeps that row's `message_uid` and Telegram id; a restated request is a copy
  of the in-flight message (`_reappend_inflight_user_task`, `_fresh_compaction_message_copy`) and keeps both too (the
  code drops the original from the compacted list because the copy has "the same message_uid"); merged onto a carrier
  instead, the request's uid is recorded in the carrier's `absorbed_message_uids` (`session_rules/turns.py`
  `record_absorbed_message`). The store writes both columns (`persistence/sqlite/conversation/_store/messages.py`), and
  an in-place compaction archives the rows it replaces (`active = 0`).
  - **1. A frame of hers is no answer.** `recovery.scan` passes over every frame of hers (a summary, a carrier, a typed
    row with a `display_kind`) before it counts anything as answered; before, a compaction in the middle of an outage
    hid his unanswered messages from the catch-up. `tests/golden/hermes_rows.json` rows 74, 75 and 77 now expect
    `recovery: "skip"` (were `"real"`), and the golden test reads a frame as the scan now does. **Which typed rows of
    hers exist** (review of #118, Sonnet finding 1; upstream read-only at hermes-agent `2a99d9c`, 2026-12-01): an
    assistant row carries `failed_turn` (read before frames, as before) or `hidden`, and no other `display_kind` (the
    other kinds Hermes writes, `steer`, `process_complete`, `async_delegation_complete`, `model_switch`,
    `personality_switch`, `auto_continue`, `skill_invocation`, `content_refused`, a plugin card's admission, and the
    `hidden` handoff of a standalone summary, `session_rules/turns.py`, are on rows of his side or on display
    projections). `hidden` is the rows of a held stream that are not the reply
    (`agent/stream_delivery.py` `withhold_held_row`: commentary, continuation fragments, partials; the final row loses
    the key before it is stored, `publish_held_final_row`, `agent/turn_finalizer.py` `_store_rewrite_on_tail`; the
    same for the Codex runtime, `agent/codex_runtime.py`), a muted notification turn's reply
    (`agent/session_persistence.py`, `_mute_notification_reply`: a reply to a notification, not to him), and an empty
    interrupted placeholder (`agent/agent_runtime_helpers_placeholders.py`). So no real reply of hers carries one,
    and the rule stays "every frame". The one gap read: a held Codex turn whose final row is not found by its text
    leaves every row `hidden`; the catch-up then errs toward sending. Golden row 77's `status` is not a kind
    `2a99d9c` writes.
  - **1, the mirror of 3 and 7: her reply archived by a compaction still answers** (review of #118, Opus finding 1,
    reproduced). With point 1 alone, a message of his still live after an in-place compaction (the protected head, which
    the compaction writes again with the same uid and Telegram id; or, in the reviewer's probe, the original row left
    live) whose reply of hers the compaction archived and replaced with her summary read as unanswered beside his new
    message in an outage, where `e322f05` (counting the summary) did not list it. The transcript now marks a row the
    compaction archived (`active = 0, compacted = 1`, persistence `_ARCHIVE_ACTIVE_SQL`) `archived`, as against a
    rewind's retired row (`compacted = 0`); `recovery.scan` takes an archived real reply of hers (not a tool step, a
    frame or a failed turn: `archived_answer`) as answering every message of his first said before it (its earliest row
    by `Row.links`, `first_said`), never one said after it, and adds no archived words of hers to the context. In that
    layout the catch-up's answer is `e322f05`'s again (`ArchivedAnswerTest`: both head layouts and the catch-up end to
    end pass on `e322f05`). A rewound reply answers nothing; a head row tied to nothing, or a store without the
    `compacted` column, reads as `33dfcfa` did: the old message is listed, and the catch-up errs toward sending.
    `first_said` ties a row with a `uid` by the uid alone (re-review of #118): Hermes stores an edit of a message as a
    new input under the same Telegram id with a uid of its own, so tying it by the id dated the edit to the original
    and her archived reply to the original hid a failed turn on the edit from the catch-up
    (`EditAfterArchivedReplyTest`, red on `6a0c35d`). The Telegram id ties only a row with no uid. The same rule
    (`recovery.ties`) holds everywhere the catch-up ties rows, `stands_for` and the read-once `counted` set too
    (second re-review): a restated copy of an edited message is tied to the edit, not the original, so the edit is
    neither dropped nor answered with its pre-edit words (`RestatedEditTest`, with and without the `compacted`
    column; red on `0e0db90`). The privacy pass keeps the full `Row.links`, where a wider tie only makes a row more
    private. Left: on a store with no `message_uid` column, a restated copy of an edited message ties by Telegram id
    to the original and is read as its pre-edit words (third re-review, reproduced); probably unreachable, since
    Hermes' restatement itself relies on `message_uid`, so a Hermes that restates stores uids.
  - **2. The legacy prefix.** `[CONTEXT SUMMARY]` (Hermes before 2026-03-14) is one of the transcript's compaction
    prefixes (`_COMPACTION`): a row of hers is a `frame`, never her reply; a row of his is marked `frame` (and
    `compaction`) but **keeps its kind**, as a restated copy does, so the privacy pass reads it as before. Making it a
    `system` row (as the current prefixes are) was rejected: the pass reads a `his` row's words for an opt-out on a
    later line and counts it as a new turn, so the change would move other rows' answers, some toward public. The
    sweep (`sweep.message`) and the writer (6, below) now pass over any `compaction` row, so no reader of his words
    takes it. No golden row has the prefix.
  - **5. The `reply` flag reads the decoded text, and no frame is her reply.** `to_row` tests the prefixes on the
    decoded text after leading space, and the failure notice on it too; and `reply` is false for every `frame`, so a
    reader trusting the flag alone cannot take a typed row or a summary. Golden row 77 (a typed row, `display_kind`
    `status`) now expects `reply: false`: annotation alignment already passed over it (#110's guard on `kind`, kept).
  - **3 and 7. A carrier or a restated copy stands for its archived original in the catch-up.** Reproduced on a
    synthetic store, not a real one: with the original archived and the live row a carrier (summary leading or
    `[PRIOR CONTEXT` layout, plain or stored as parts) or a restated copy (plain, as parts, or merged onto a carrier),
    then a failed turn, `scan` found nothing. Now a frame of his ties to the rows of his read in the same scan (archived
    ones included) by `message_uid` and by Telegram id as stored, and by the uids in `absorbed` (`recovery.stands_for`):
    each original found is counted once, with its own words (`his_words`), time and Telegram id, at the frame's place,
    and only when neither the frame nor the original is off the record. An original still live (a rotation leaves it
    in its session) was read there and is not counted again; one already covered by an earlier catch-up record is
    not a candidate. A frame tied to nothing read (no uid, no Telegram id, or an original older than the scan reads) is
    left out, as before: the catch-up may miss it, it never guesses. **Chosen over** reading the words after the
    summary's end marker: that depends on Hermes' layout and puts summary text one parse away from model input.
  - **6. The writer: a compaction row of his is no event.** Reproduced: a carrier holding a reply the hook saved,
    written after a new message of his, moved the thread to the saved reply's entry, and her next reply was filed there
    instead of with his new message; a standalone summary or a carrier of his own message between his message and her
    reply was a platform row, and her reply was dropped ("reply to something not saved"). `conversations.classify`
    now returns no event for a `compaction` row (after the privacy check: an off-the-record one is still `excluded`,
    which keeps her next reply out). The other frames of his (a task list, a notice) are unchanged. Golden rows 24
    and 25 (a `[PRIOR CONTEXT` and a `[CONTEXT COMPACTION` row of his) now expect no event from `classify` (were a
    `system` event), on purpose.
  - **8. The pass: a row that holds a private message again is private.** `privacy._carries_private`: a restated row
    tied by `message_uid` or Telegram id to a row of his the same pass found private, or any row whose `absorbed` uids
    name one, is private, and her turn after it takes it in (as after any private message of his). It is checked where
    the pass already decides whether one of his rows is hidden. A row of his kind (`his`) was already a message and
    activity, so only its answer moves. A `system` or `empty` row it makes private (a carrier that absorbed a restated
    message, a restated captionless picture) now goes the way of a private captionless picture: it counts as a new
    message and as activity, so an open `/x` window stays open `quiet_minutes` past the compaction, and her turn after
    it is tainted (review of #118, Opus finding 3, which corrected "nothing else moves"). So the answers that move are
    the row's own, her rows after it up to his next message, and, for such a row, the rows a longer window covers, and
    only toward private: `PassPinTest` compares the pass with and without the link over the point-8 story, a public
    original, a copy written mid-turn and the golden corpus. Her reply to a restated copy of a message private only for
    falling in a closed `/x` window, after her turn on the original ended, was public; now it is private.
    `tests/test_still_in_progress_private.py` `PassTest` pinned the old answer, so it changed on purpose (the copy and
    her reply now `True`), and a new case pins a copy tied to nothing as before. **Not** extended to a carrier's own
    uid: a carrier of an earlier private message comes before tail copies of later messages, which are no activity, so
    her reply to a later public message would turn private.
  - **Left open.** A restated copy whose original is older than the rows the pass reads (`RECOMPUTE` hours) is answered
    by its own words and time, as before: a copy of a message private only for a bare `/x` window can then still read
    public, with her reply to it, as on `e322f05` (review of #118, Sonnet finding 4). A Hermes without `message_uid`
    ties by Telegram id alone (a row with neither is tied to nothing). Not checked: whether a rotation's plain tail
    copies (`Row.copy`, live in the child session while the original is live in the parent) are counted twice by `scan`;
    the change does not touch them.
  - **One idea of "the same message".** The pass and the catch-up tie rows by one definition, `Row.links` in
    `ports.py` (uid and Telegram id as stored); they had one each (review of #118, Opus finding 4). The catch-up cuts
    the conversation before at its earliest unanswered message, not its first: a stand-in sits at its frame's row with
    its original's older time (Sonnet finding 2).
  - **Tests.** `tests/test_compaction_readers.py`. Which fail on `e322f05` and pass here is in the PR.

- **STILL-IN-PROGRESS (2026-11-30) — a request Hermes restates after a compaction is no message of his for any reader
  (#113 point 4; more private, nothing made public).** When a compaction runs while a request of his is unfinished,
  Hermes appends a copy of it after the summary (upstream `agent/context_compressor.py`
  `_reappend_inflight_user_task`, read at hermes-agent `3385089`, 2026-11-30): a user row whose text is the header
  `_INFLIGHT_TASK_REPLAY_HEADER` ("[STILL IN PROGRESS — this is the active request, restated after the compaction
  boundary because it was not finished yet. Continue it; do not start over.]"), a newline and the request as stored
  (a list of parts gets the header as a text part in front), at the compaction's time, with `display_metadata`
  `compaction_inflight_task_restatement: true` (`agent/message_metadata.py`). The header reads the same at every
  commit sampled back to 2026-09-03. The transcript read the row as his words; the pass answers it as any message of
  his, so a copy of a message private only for falling inside a bare `/x` window, written after the window closed,
  read as public. On a synthetic sessions database (`tests/test_still_in_progress_private.py`, red on `f0c5580`) these
  took it, the request's words whole, behind the header: the context pack's chat lines, the outage catch-up's
  conversation before (and so its request and the letter's), the quote verifier, the conversation writer (into a new
  conversation note) and the busy-path sweep (as an open prompt's reply, when the row keeps a Telegram id).
  Annotation alignment reads only her rows and did not. The merged layout (the request after the summary's end marker,
  on the carrier) was already a frame (COMPACTION-SUMMARY).
  - **Decided: the transcript marks the row once; the pass is unchanged.** A row opening with `[STILL IN PROGRESS`
    (after leading space), or flagged so in `display_metadata`, gets `meta["restated"]` and `meta["frame"]`; its kind
    stays what its words read (`his`, as a rule). `frame` is the one sign every reader that feeds a model already
    leaves out (COMPACTION-SUMMARY), so the pack, the catch-up and the verifier leave it out with no change of their
    own, as will a future reader that keeps that rule. The two writers of his words that do not read `frame` (the
    conversation writer, which records a `handled` carrier as captured; the sweep) skip `restated` as they skip a
    compaction copy (`Row.copy`). **Chosen over** each reader recognising Hermes' header (candidate (a)): the header
    would be known in five places, and the next reader would have to know it too. **And over** changing the row's kind
    or the pass's answer for it (candidate (b) taken further): the pass reads a `his` row's words for an opt-out
    (a `/x …` stored as the busy path stores it, then restated, is private by its words; as a `system` row only its
    caption is read and it would turn public), counts it as activity in a window and as a new turn that clears an
    answered taint, so a kind change moves other rows' answers; making the copy private would have the writer record
    it as `excluded` with its Telegram id among its off-the-record ids, which the pass and every reader read as the
    hook's mark, so the original, a public row with the same id, would turn private after its words were saved. The
    pass's answer for the copy itself stays public, and no reader asks it.
  - **Fails closed.** Either sign marks the row; `display_metadata` that is not a JSON object but names the flag
    marks it; only the header's opening is matched, so a reworded header still marks it. The cost: a message of his
    that opens with `[STILL IN PROGRESS` (a paste of Hermes' header) is not a pack line, verifies nothing, is no
    catch-up candidate, and is neither written by the conversation writer nor swept. The gateway hook's capture reads
    the message as it arrives, not this row, and is unchanged: a reply to a prompt is still saved.
  - **Nothing of his is lost: the original is still its own row, read as before.** Checked upstream: the copy is
    built from the in-flight row's content, and the in-flight row is only dropped from the compacted list; the store
    keeps it (an in-place compaction archives old rows with `active = 0`, `website/docs/developer-guide/session-storage.md`;
    a rotation leaves them in the parent session), and the transcript reads both (`raw_rows` includes retired and
    compacted rows). The pack, the verifier, the writer and the sweep read archived rows.
    `OriginalStillReadTest`: a public request and its copy give one pack line, one line in the catch-up's
    conversation, a verified quote, and the words written once.
  - **Costs and what is left open.** The outage catch-up (`recovery.scan`) leaves out archived rows (a rewind is no
    history), so when an in-place compaction archived the original, the copy was the only row of that request it
    counted; now an unanswered request restated so is lost to the catch-up. This is the usual case, not an edge one:
    Hermes takes the original out of the live chat when it restates it, and compacts in place by default, so the
    original is archived whenever a copy is made (both reviews of #114; reproduced on a synthetic store, not a real
    one). It costs a catch-up reply, not privacy; tracked in #113 point 7, whose fix counts the copy as its original
    by `message_uid`. The pass still reads the copy as a public message of his: if her turn on the original
    had ended before the copy (a failed turn ends one), the copy starts a new turn and her reply to it reads public.
    Hermes restates only a request whose turn is unfinished, so her reply after a copy is usually still in the turn
    that took in the private message, and private by it
    (`PassTest.test_her_reply_to_a_copy_written_mid_turn_stays_private`); the other order was not reproduced, and
    closing it moves the pass's answers for other rows (tracked in #113 point 8). *Both taken by COMPACTION-READERS
    (above).* The copy is not linked to its original: it
    keeps the original's `message_uid` upstream in the standalone layout (the row is a copy of the in-flight message), which a later change
    could use to give the copy its original's answer.
  - **Only tightens.** `privacy.py` is unchanged (`PassTest.test_the_privacy_pass_is_unchanged` pins every row's
    answer in the probe's story, the copy's included); the transcript adds `restated` only to rows it marks, and no
    row of `tests/golden/hermes_rows.json` is one, so the golden is unchanged.

- **COMPACTION-SUMMARY (2026-11-30) — a compaction summary is never model input, wherever it falls (#96; more
  private, nothing made public).** Hermes' context compaction writes a summary of the earlier turns into the chat as
  a row of either role (`agent/context_compressor.py`: a standalone `[CONTEXT COMPACTION …` row, or the summary folded
  into a carried row under `[PRIOR CONTEXT …`, stored as a list of parts when that row was one). The transcript reads
  it as a `frame` (her role) or a `system` row with `meta["frame"]` (his). The summary can restate an off-the-record
  turn, and the privacy pass answers such a row as any row of its role: private inside a window or a tainted turn,
  public outside them. Probed on a synthetic sessions database: a bare `/x` window, hours of quiet, a public exchange,
  then her summary restating the private words. Three readers that feed a model took the row. The probe's summary had a
  short prefix. The installed Hermes's prefix (`SUMMARY_PREFIX`) is 1,954 characters (over 700 in every version since
  2026-05-30), and two of the three cut each row short of that:
  - **The outage catch-up and its letter** (`recovery.scan`): every row of hers with text but a tool step or a failed
    turn went into "the conversation just before you went offline", her summary included. Each line of it is cut at 600
    characters (`recovery._open`), so with current Hermes the words a summary restates never reached the letter
    request: what did was the prefix's boilerplate (in a merged row, behind the header and the start of the carried
    row's own text).
  - **The context pack's chat lines** (`context._his_messages`, `capture.mode: everything`, the default): a summary in
    his role was shown as his message. A line is cut at 700 characters, so the same holds: with current Hermes, nothing
    the summary restates reached the pack.
  - **Annotation alignment** (`context.companion_reply_after` → `prompts.annotation_request`): the one real exposure,
    as nothing cuts it. Its `reply` flag reads the raw stored content, so a summary of hers stored as a list of parts
    (`\x00json:…`), and only one stored so, read as her reply and went whole into the request as the text to align.
  - **The quote verifier** (`standing._his_message`, through `context._his_chat_text`; found in review): it took
    `his` and `handled` rows and never looked at `frame`. A carrier on his side whose carried message is a reply the
    hook saved holds the hook's `[Journal reply — …` note after a blank line (the summary leading, then the end marker
    and the reply; or a list of parts joined by a line), so the transcript reads it `handled`, and its words for the
    check (`loose`) drop the note and keep the whole summary. An opener quoting the off-the-record words the summary
    restated, as his, passed the check. Nothing is cut there, so this held with current Hermes too.
    `standing.heard_in_chat` uses the same predicate, for a time only.
  So by these lengths (no saved file was opened) the saved `packs/` and the ledger's `recovery[].context` hold of such
  a summary only boilerplate; only past annotation requests could have carried a summary's body: only an alignment
  request that carried a parts-stored summary of hers. This change does not rewrite past annotations, and no saved
  file was opened to check whether any was written from one. The sweep took no frame (a frame in his role is
  `system`, or `handled` when it carries a saved reply, and the sweep takes only `his`). The conversation writer takes
  no text from one, though it does not ignore every frame: a frame of hers is no event, a `system` frame of his is a
  `system` event, but a carrier on his side that also holds a reply the hook saved reads `handled`, and the writer
  records it as `captured` (from the Telegram id it keeps, or the note's file). No words are taken from the row, so
  the summary does not leak through it; but the writer may then file her next reply under that older entry (read from
  the code, not tested; the misfiling is tracked in #113, comment 6; *reproduced and fixed by COMPACTION-READERS*). *This paragraph corrected by STILL-IN-PROGRESS*:
  it said the writer "already left frames out".
  - **Decided: the readers leave every frame out; the pass is unchanged.** `recovery.scan` adds no frame of hers to the
    conversation before (it still ends a turn there, as before: what counts as answered is unchanged);
    `_his_messages` and `standing._his_message` (the verifier, and the time `heard_in_chat` gives) take no row marked
    `frame`; alignment takes no `frame` (her rows with a `display_kind`, a status line or a skill invocation, are
    frames too, so they are not aligned either, as the writer already made no event of them). **Chosen over** making
    frames private in `privacy.compute`: a private row of his taints her next turn, and compaction runs inside a turn, before her reply, so every
    compaction in his role would make her reply after it private (not saved, not aligned); a private row of hers
    becomes a `private` event in the writer, which drops the text it holds as not the reply. And "private unless every
    row it summarises is public" cannot be decided from the database: the summary does not say which rows it covers
    (it can carry an earlier summary forward). A frame is never her reply, and a summary is never his words; but a
    merged carrier can hold a live message of his (the request after the end marker), and these readers drop the
    whole row, his live words in it included. That is the safe direction: cutting the summary out of the row would
    depend on Hermes' layout, and the carried message is often still in the chat as its own row (not verified that it
    always is).
  - **Only tightens.** `privacy.py` and the transcript are unchanged, so no row's answer moves; the change only
    removes rows from four readers' input (`CatchUpTest.test_the_privacy_pass_is_unchanged` pins the pass's answer
    for the summary and the `/x` row). The cost: the letter no longer sees a public summary's context, nor her typed
    rows (a model switch, a process completion), which were never her words; and a message of his folded into a
    carrier is no pack line and does not verify as his from that row (it still does from its own row, where that
    survives; `test_under_arm_a_merged_carrier_with_a_captured_id_stays_out` and `VerifierTest` pin both).
  - **Left open.** Hermes' legacy prefix `[CONTEXT SUMMARY]:` is not read as a frame by the transcript (a summary
    written by an older Hermes reads as her reply, `hers`). Hermes replaced that prefix on 2026-03-14 (Hermes #1273),
    and current Hermes rewrites every summary under the current one. A row Hermes flags `_compressed_summary` without
    either prefix is not known to occur. Issue #113 follows this, and two more points about `recovery.scan` and
    compaction rows: a summary of hers still counts as her answer, and a carrier on his side gives `his_words` nothing,
    so an unanswered message of his folded into one is lost to the catch-up. It also notes the `[STILL IN PROGRESS — …`
    row, Hermes' re-appended copy of an unfinished request, which is not a summary and which this change does not touch.
    The transcript reads it as his words. Probed on a synthetic sessions database: such a copy is private when it carries
    `/x` or the hook's marker, or is written inside the window; a copy of a message private only for being inside a bare
    `/x` window, written after that window closed, reads as public. *Taken by STILL-IN-PROGRESS (above)*: the
    transcript marks the copy, and no reader of his words takes it; the pass still answers it public. *The legacy
    prefix, the two `recovery.scan` points and the pass's answer for the copy: taken by COMPACTION-READERS (above).*
  - **Tests.** `tests/test_compaction_summary_private.py`: the catch-up request and the letter with her summary
    standalone, merged and stored as parts; his-role summaries out of the pack in the same three shapes; the letter and
    the pack with a made-up prefix of the real length; under `capture.mode: arm`, a merged carrier on his side that
    keeps a captured message's Telegram id; alignment skipping a summary stored as parts; the quote verifier with a
    carrier holding a saved reply, in both layouts; the pass unchanged. On main 12 of the first cases fail (every one
    but the pass's); the verifier cases fail on the branch before its fix.

- **CHECKS (2026-11-29): lint, hooks and PR gates** (docs/CHECKS.md).
  - **Baselines exempt (file, rule) pairs in the config.** *Inline `noqa` / suppression comments* would be exact, and
    were rejected: they edit some seventy source files, which every open branch would then have to merge around.
    *Switching a rule off everywhere* loses it for new files. The cost taken: a new finding of the same rule in a listed
    file passes.
  - **No formatter check and no Python type checker.** Neither existed; adding either is a separate decision.
  - **The copyright line is published on purpose.** `tools/check_private.py` lets through the root `LICENSE`'s copyright
    line, which names the public GitHub login the private list otherwise matches. That line, that file, nothing else
    (in a commit, only where no other path has the same content).
  - **Left open:** `tests/golden/` changing without a stated reason is still caught by review alone;
    `web.yml`'s path filter keeps `build` and `smoke` from being required checks. The built-in `fix-life` program
    quotes Dan Koe's article and credits two other authors; the README's *Licence* section keeps that material out of
    the MIT grant, and whether to keep it, rewrite it or ask permission is the owner's.

- **MARGIN-STANCE (2026-11-30; issue #31, its fifth step) — how often she writes margin notes and how, in his words:
  `margin.mode` (`live` / `off`) and `margin.stance` (one line of his), in config, read by the annotation request and
  by the note in front of his reply in a note's thread.** The plan's step 5; the owner's answers of 2026-11-16,
  2026-11-25 and 2026-11-30 bind it (notes are the annotations grown up, sparing, tick-paced; under Hermes the profile
  is the persona source; `ask` refused until built; the stance follows her thread replies too). The defaults keep
  today's request and notes byte for byte, pinned against a golden captured from main before this package
  (`tests/golden/margin.annotation_request.txt`, and the thread note's SHA-256 in `tests/test_margin_stance.py`).
  - **Where they live: config, one install-wide pair** (`margin.mode`, `margin.stance`), on the settings allow-list
    (`config.WEB_WRITABLE`), so the web app's Settings (*Her margin notes*, *How she writes them*, in Prompts) and
    `journal config set` set them through `settings.apply`, and a Hermes-owned key is refused with its `hermes config
    set` line as every other is. (`journal mcp` has no settings tool; nothing here adds one.) *Chosen over* a key in
    each practice's file (the plan's "extending the practice's `companion:` line") and a line per entry: both are a
    later step (open, below). The conservative one first: one place, one reader, nothing in the entry format or the
    practice format changes.
  - **`live`** (the default): as before. **`off`**: `margin_notes.request` offers no block, so the request asks for
    no note, and the tick drops a NOTE line she sends anyway (`not asked for`, as when no block is eligible); her
    analysis, follow-ups and everything after them are written as always, notes already in an entry stay as they
    are, and her answers to his replies in an existing note's thread in the chat go on (MARGIN-CHAT), without the
    stance. An unusable mode is `live`, and doctor names it (as `capture.mode` does).
  - **`ask` is planned, not accepted (the owner, 2026-11-30: "refuse `ask` until it's built").** Every place that sets
    it refuses it with `ask isn't built yet; use live or off` (`config.MARGIN_ASK_REFUSED`): the web PATCH and
    `journal config set` (both `settings.apply` → `config.web_patch`, whose checks may now answer in words), and
    nothing is written. A file or Hermes setting that holds it anyway cannot be refused before it is read, so loading
    it adds that sentence to the config's warnings and doctor's rows, and the mode in force is **`off`**, not `live`:
    whoever wrote `ask` asked for no notes until asked, and `off` is the nearer of the two. *Not chosen:* raising
    `ConfigError` at load, which would stop the tick, the hook and serve for one optional key. The web app offers
    *On* and *Off* only; a value it does not offer shows neither chosen, an error under the row ("“ask” isn't offered
    here. One of On, Off."), and the first option as the tab stop.
  - **The stance is his request about her notes, never a persona.** `config.quoted_stance` makes one sentence ("In
    his own words, how he asks you to write your margin notes: "…"") only when the mode is `live` and a usable stance
    is set; else "" and the request is today's, byte for byte. `prompts._stance` adds it as one bullet after the
    notes' rules ("Let it set their stance and tone, as yourself; the rules above still hold."), only when notes are
    offered. "You are <companion>" and `voice()` are unchanged, so under Hermes the profile's personality stays the
    persona source and the stance only adds to it. Code still holds every rule (one a block, three an entry, his words
    quoted exactly, the length): a stance asking for more changes nothing there. It is config, not journal material:
    no privacy pass reads it, and log lines never carry it.
  - **Her answers in a note's thread follow it too (the owner, 2026-11-30).** His chat reply to a note reaches her
    with the engine's note in front (`capture.note_reply_context`, MARGIN-CHAT); with `live` and a stance, the same
    sentence goes in that note after who she is and the skill she follows ("Let it set your reply's stance and tone,
    as yourself; the skill still holds."), inside the bracket and before its fixed ending (`annotations are written
    automatically.]`), so the transcript readers that strip the note (`hermes/transcript.clean_user_text`) strip the
    stance with it and his words stay his words alone. With no stance, or `off`, the note is byte for byte main's. On
    the web there is no such request: his reply in a thread is written (MARGIN-WEB) and she answers in the chat or
    not at all, so there is nothing there to carry it.
  - **What a stance may be** (review of #111): one line once stripped (`str.splitlines`, so `\u2028`, `\x85` and the
    other separators count), no character whose Unicode category starts with `C` (controls, format characters such as
    a zero-width space, NUL), at most 200 characters (`STANCE_LIMIT`), not starting with the opt-out command (`/x`;
    the configured one too when read), and never holding `%% journal` (the engine's marker). Refused when set (with
    the reason), not used when read from a file (doctor names the reason). Where it is placed, a straight `"` becomes
    a typographic quote and a square bracket a round one, so his line can close neither the quote nor the engine's
    bracketed note (whose older reader strips up to the first `]`).
  - **The skill** says the two settings are his and where he sets them, and that she does not change them.
  - **Known limit.** The web app cannot clear a setting (an emptied box is "leave it", as for every text setting):
    to clear the stance, `journal config set margin.stance ""` or the file.
  - **Open, for the owner (each with a recommendation):**
    1. **What "ask" looks like.** Asking needs a trigger (a web control on an entry, a chat command such as `/notes`
       as a reply to his message, `journal margin <stem>`) and a notes-only pass over an entry already annotated,
       which MARGIN-NOTES rejected as a general second pass. *Recommend:* build it with live notes (the issue's
       "serve spawns `journal margin <stem>`"), since both are one entry's notes on demand through the same step; a
       web *Ask for notes* on the entry first, the chat command after. Until then `ask` is refused.
    2. **Per practice and per entry.** The plan names both. *Recommend:* per practice next, as `margin.mode` and
       `margin.stance` keys in the practice file over the install's (the web editor must carry them, or a save from
       the Library drops them); per entry only if he finds he wants it, since a line per entry is a new write path
       for his words in a new place.
    3. **Persona and "about me" files for installs without Hermes** (issue #31's last open section). Not built:
       under Hermes the profile is the persona source (taken), and no install without Hermes asks for them yet.
       *Recommend:* a later package, engine-owned and additive, read by every request, never under Hermes.

- **CHECKS-GAPS (2026-12-01; issue #109) — the two gaps #98's last review left in the CI checks.**
  - **A merge is scanned by its remerge diff** (`git log -p --diff-merges=remerge`, git 2.36+): the merge's recorded
    result against git's own re-merge of its parents. That is exactly what the merge's author typed (a conflict
    resolution, or an "evil merge" line in a file with no conflict), and nothing the parents already had, so merging
    the base does not rescan it. *Chosen over* `--diff-merges=first-parent` (a merge of the base would blame the branch
    for every line the base added) and `--cc` (the pre-push hook's choice, which shows lines that differ from every
    parent; it reads the same typed values, but its `++`/` +` columns would need a second parser in `scanDiff`). The
    pre-push hook keeps `--cc` for merges: it already caught this case, and changing it is not needed to close the
    gap. **Fails closed:** on a git that rejects the option the diff mode exits 2 with git's own error, never a pass
    that skipped the merges; the option is passed only when the range holds a merge, so a range without one works on any
    git (review of #117). An octopus merge (three or more parents) also exits 2: git skips its remerge diff with a
    warning and exit 0, which would have passed it unread (both reviews of #117).
  - **A truth check becoming a presence check is a weakening.** `assertTrue`/`assertFalse`/`assert not x` (JS
    `toBeTruthy`/`toBeFalsy`) becoming `assertIsNotNone`/`assertIsNot(x, None)`/`assertNotEqual(x, None)`/`assert x
    is not None` (JS `toBeDefined`, `not.toBeNull`, `not.toBeUndefined`) on the same subject: after it, only a missing
    value fails, so every value the old check rejected passes. `assertFalse` to `assertIsNotNone` is not a strict
    weakening in set terms (`None` passed before and fails now), but it is how a test is bent to fit a changed result,
    so it is flagged with the other loosenings and a `Test change:` line accepts it. The bare forms (`assert x is not
    None`, `assert x is None`, `assert not x`) are now read as those matchers on `x`, so they pair with the `self.assert…`
    forms and with each other (`assert x is None` to `assert not x` is flagged too). A false positive went with it:
    `assertIsNot(x, None)` to `assertIsNotNone(x)` (the same claim) was flagged as "not.toBe became toBeDefined" and is
    not now. Over the 190 non-merge commits of `main`, the gate's findings are the same before and after (46).
  - **Left open:** `assertTrue` becoming `assertFalse` (a changed expected value, not a looser one) is still a review
    matter. The shared checks template (outside this repo) still has the three scanner faults #98 fixed here and both
    of these gaps; that is for whoever keeps it.

- **CONFIG-DRIFT (2026-12-01; issue #112) — the live config file is the source of truth; drift from an overlay is
  shown by `journal config diff --overlay FILE`, never fixed by the engine.**
  1. **A subcommand, not a doctor row with a `config_overlay` setting.** The overlay is a deployment's private build
     input; naming it in the config (or `$JOURNAL_CONFIG_OVERLAY`) would make the engine read a second file it
     otherwise never reads, on every `journal doctor`, and blur which file is in force. A command run at deploy
     time, with the path given, is explicit and adds no setting. *Open:* a doctor row over the same
     `configdiff.report` is a few lines if the owner wants drift flagged on every doctor run; recommend waiting
     until a second drift is missed.
  2. **Comparison.** Each file is read over `config.DEFAULTS`, so a setting left out compares as its default and a
     default spelled out agrees with one left out. *Differ*: a setting the overlay sets whose value the live file
     does not give. *Set only in the live config*: the live file sets it, the overlay does not, to a non-default
     value (an overlay is usually partial: `root` and the chat come from what it is merged over, so these are listed
     apart). Exit 1 on any *Differ* row, or on a switch set only in the live file (a rebuild from the overlay and a
     base that lacks it would lose a hand-set switch, the class of drift #112 found); otherwise 0. A group in one
     file and a value in the other is one row. Hermes plugin settings and `$JOURNAL_*` overrides are layers above
     the file and are not compared.
  3. **Secrets fail closed, by name.** The config holds no secret values in its documented shape (tokens come from
     `token_env` / `token_command`), but a deployment may add one. Any key with a path part naming a token, secret,
     password, passphrase, credential, authorization, bearer, cookie or key (`api_key`, `token_key`, …; never a count
     of tokens such as `agent.max_tokens`), a value holding such a key, or a string value shaped like a credential (a
     bearer or basic header, an auth flag's argument, a URL with a password; from the review of #116, which found a
     bearer header in `ops.command` printed whole) prints only as differing, in text and JSON. This also hides
     `token_env`, `token_key` and `token_command`, which are not secrets: the cost is a row that says "differs"
     without the two values. It is a filter by name and shape, not a guarantee: a credential under an ordinary name
     in a shape it does not know still prints. A legacy `schedule` block is left out like `version`: `migrate-config`
     drops it, so it is never drift.
  4. **Behaviour switches first:** `configdiff.SWITCHES`, led by the five #112 names
     (`telegram.annotation_replies`, `channel.platform`, `capture.mode`, `ops.repo`, `margin.mode`), then other
     on/off and routing settings (`channel.chat_id`, `adapter`, `agent.enabled`, `conversations.enabled`, …).
  5. **Not built:** a `--base FILE` (compare the live file against base + overlay exactly as a rebuild merges them),
     which would remove the partial-overlay rows; recommend only if those rows prove noisy. The deployment-side
     reconcile of #112 is private and not the engine's.

- **MARGIN-STANCE-POLISH (2026-12-01; issue #115) — the small things the reviews of #111 left, fixed; one question
  left for the owner.** Each changes behaviour only for a hand-edited value, a refusal's words or a web control; the
  defaults stay byte for byte (the golden request and the thread note's hash are unchanged).
  - **Read leniently at load, written strictly from a face.** A mode written as `"Off"`, `" OFF "` or `"Ask"` is
    stored as the word it means (`off`, `ask`) when the config loads, as #111 did for a YAML boolean, so `config get`
    and Settings show it and the row has *Off* chosen. A `margin` written as a scalar where an object belongs
    (`margin: off`, in YAML an unquoted `off` read as false, `margin: false`, `"live"`) is read as `margin.mode`; it
    used to leave the notes on with a warning. Anything else there (a number, a list, an unknown word) is still no
    margin setting: live, with the warning. A face writing `margin.stance` over a scalar `margin: off` merges into
    `{"mode": "off"}` (`config.patch_values`), so the off is kept, as `today: false` is. The web PATCH and `journal
    config set` still take only `live` and `off` exactly.
  - **One doctor row for `ask`.** The load warning and doctor's problem row are now one sentence
    (`config.MARGIN_ASK_ROW`), and doctor never shows a load warning a problem row already says.
  - **His quotes pair as he wrote them.** A straight `"` opens where it starts a word (at the start, or after a
    space, a dash or an opening bracket, and before a non-space) and closes everywhere else (`config._curly`): `say
    "enough", then stop` reads `say “enough”, then stop`. None is left straight, so the safety of #111 holds.
  - **A refusal that says how.** `journal config set margin.stance true` (or `42`, `null`) is refused with how to
    set those words: `quote it: journal config set margin.stance '"true"'`.
  - **Joined emoji are text.** `stance_problem` lets through a zero-width joiner between two emoji parts (a symbol,
    a variation selector or a skin tone before it, a symbol after it: `U+1F469 U+200D U+1F4BB`, `U+2764 U+FE0F U+200D U+1F525`, `U+1F3F3 U+FE0F U+200D U+1F308`) and the tag characters of
    England's, Scotland's or Wales' flag (black flag, the tags `gbeng` / `gbsct` / `gbwls`, cancel tag; no other run of tags, which would be text a model reads and he doesn't). Every other control or format character is still refused: a
    joiner anywhere else, a zero-width space, a direction override, a soft hyphen, a stray tag. The refusal now says
    "no control or invisible characters".
  - **This install's own off-the-record command is refused where the stance is set.** `settings.apply` checks the
    stance against `conversations.opt_out_prefix` too (the allow-list knows only `/x`), so a line starting with it is
    refused with the reason instead of saved and then never used.
  - **Clearing the stance from the web app** (supersedes MARGIN-STANCE's *Known limit*). A settings field may be
    `clearable` (`web/src/settingsModel.ts`): its emptied box sends `""` and the hint says "Empty: cleared when you
    save". Only the stance is: it has no default to go back to, and every other text setting keeps "an empty box is
    leave it". No new component: the existing hint line carries it. The save bar no longer counts an unedited field
    as a change (it read an untouched clearable field as an emptied one).
  - **The hint says what is built.** With `margin.mode: off` the stance is not used, in the annotation request or in
    a note's thread (MARGIN-STANCE). The Settings hint now says "While her notes are on, she reads it with every note
    and when she answers you in one", and the skill says the engine hands it over while notes are `live`.
  - **Open, for the owner:** should her answers in a note's thread follow the stance while notes are `off`? As
    built, no: `off` turns the stance off everywhere, and the hint says so. *Recommend:* keep it. `off` reads as "her
    margin notes are off", and a stance he wrote about notes riding along in a thread he can no longer get new notes
    in is the less expected of the two; if he wants it, it is one condition in `config.quoted_stance` (the thread
    note's caller passing "notes may be off") and a hint change.

- **STANCE-SELECTORS (2026-12-03; issue #120, from the reviews of #119 and of #121, three rounds) — invisible characters carry almost
  no words.** A variation selector (U+FE00 to U+FE0F, U+E0100 to U+E01EF) is category `Mn`, not `C…`, so
  `stance_problem` let selectors through: each can carry a byte, so a stance drawn as one emoji could hold a sentence
  the model reads and he doesn't. Refusing only a run was not enough (the review of #121 spaced the selectors with
  other invisible characters, or put one after each letter). Now:
  - only U+FE0E and U+FE0F pass, and only where an emoji puts one: after a symbol (`So`, `Sm`), ‼, ⁉, ℹ, 〰 or 〽, or a keycap's
    digit, `#` or `*` before U+20E3. The other selectors are refused, ideographic variants (U+E0100 up) included:
    he writes his stance to be read, and no install has needed one;
  - the invisible characters outside `C…` are refused (`config._INVISIBLE`: the combining grapheme joiner, the Hangul
    fillers, the Khmer inherent vowels, the Mongolian free variation selectors, the blank Braille pattern);
  - each run of spaces, of any kind, reaches her as one ordinary space (`config.margin_stance`), so a pattern of
    blanks carries nothing (the third round), and the off-the-record and `%% journal` checks read the line that way.
    Every space character passes (French and CJK typing use them); the file and Settings keep what he typed.
  - **Left open, stated:** the choice of U+FE0E, U+FE0F or none after each visible symbol, and of a joiner or none
    between two emoji, still carries a bit or two per visible symbol, so a sentence would need dozens of visible symbols, which he would see. *Recommend:* leave it; the
    line is his own, set by him, and a denylist of look-alike blanks has no end (U+1D159,
    a musical null notehead some fonts draw blank, is one left in): what reaches the model is what
    closes a channel, as the space runs show.

- **PROMPT-DECKS (2026-11-24) — the prompt decks of #58 §2 ship as built-ins, none scheduled; a packaged practice with
  no schedule is not a ritual.** Seven new built-in definitions, all in the Library group "prompt decks". Each is
  written fresh from the structure of its method. The one exception is a short attributed paraphrase: the 3-2-1's
  four dialogue questions (phase 3: who are you, what do you want from me, what do you need me to know, what are you
  bringing me) stay close to the book's, since they are the method; its source is in the `framework:` line.
  - **Practice or program, by PROGRAM-KINDS** (a practice is one message that can come back; anything with a
    sequence is a program):

    | Deck | Kind | Why | `/start` |
    | --- | --- | --- | --- |
    | Homework for Life (`storyworthy`) | practice | one question, made to come back each night | `storyworthy` |
    | Weekly check-in (`check-in`) | practice | one message a week, its questions independent | `check-in` |
    | Finitude (`finitude`) | practice | independent questions, take one; nothing builds on another | `finitude` |
    | Five questions (`five-questions`) | program, 5 phases | each question has a narrower follow-up; one at a time, in order | `five` |
    | 3-2-1 shadow process (`three-two-one`) | program, 4 phases | face it, talk to it, be it: each step builds on the last | `shadow` |
    | Values (`values`) | program, 4 phases | two lists, then their difference, then one quality to live | `values` |
    | Mind sweep (`mind-sweep`) | program, 4 phases | empty out, two trigger lists, then sort: the order is the method | `sweep` |

    The four programs are one-file `kind: situational` definitions, the spelling the format reads until PROGRAM-KINDS
    package 1 (as ONE-SESSION-PROGRAMS); they never hold the one-program slot, so they start while fix-life is
    unfinished. Five questions as one question a day for five days would need programs on a schedule (PROGRAM-KINDS
    package 2): one sitting for now.
  - **None ships scheduled** (the default the owner's delegate set: nothing new arrives in his chat uninvited). A
    practice deck comes only when he asks (`/start <id>`, the web app's Write now or Send, MCP); to have one come on its
    own he gives it a time in the Library (BUILTIN-EDIT), which also lets him choose between overlapping ones: the
    weekly check-in and the Sunday pattern scan, Homework for Life and the evening's own story question (2.2 since
    BOOKENDS). A program cannot be scheduled yet.
  - **The owner's answer (2026-12-02): no deck is scheduled for now, as built**; the overlaps (the weekly check-in vs
    the Sunday pattern scan, Homework for Life vs the evening's story question) stay unscheduled.
  - **A packaged practice with no schedule is not a ritual** (`library.builtin_ids`, the one code change). Until now
    every packaged practice was one of the four rituals, and three things keyed on that list: each gets a command of
    its own (`commands.specs`: `/morning` …), an entry is recognised by that name alone (`entries.known_ids`), and the
    off-the-record command may not take the name (`config`). The decks are asked for by `/start <id>` like any
    practice of his own, so they get no command (no new names in Hermes' registry or Telegram's menu, none to allow
    in a chat that gates commands), and their entries are recognised by their front matter (`practice:` and `type:
    journal`), as his own practices' are, so a hand-written `2026-11-24-finitude.md` stays his. `builtin_ids` is now
    the packaged practices with a schedule, read from the files as before: the four rituals, unchanged.
    `library.builtins()` (every packaged practice) is what the engine sends from and what the Library shows.
  - **Lineage** (in each program's `framework:` line, never sent; for the practices, which have no such line, here):
    Homework for Life after Matthew Dicks, *Storyworthy* (ch. 3); the weekly check-in after Julia Cameron's weekly
    check-ins in *The Artist's Way*, turned from morning pages and artist dates to his own practice, one thing done
    for pleasure, coincidences and mood; finitude after Stephen Batchelor's questions in *Buddhism Without Beliefs*
    (what am I here for, could I die without regrets, how much is compromise, what am I postponing) and Oliver
    Burkeman, *Four Thousand Weeks* (borrowed time, "the last time"); five questions after Burkeman's chapter of that
    name (ch. 14), the follow-ups his own or those he cites (James Hollis, Susan Piver; Jung's "next and most
    necessary thing", put in other words), with the fourth's follow-up drawn from his gloss; the 3-2-1 shadow process
    after *Integral Life Practice* (Wilber, Patten, Leonard and Morelli, ch. 4), written form; values after Donald
    Robertson, *How to Think Like a Roman Emperor* (ch. 3, with the "desired" and "admired" lists); the mind sweep
    after David Allen, *Getting Things Done*, its trigger lists written fresh as two short paragraphs. Nothing of an
    owner's own highlights or notes is used: the third question's follow-up is written from Piver's idea, not from
    any note of his.
  - **Cautions said once, in the deck that needs it.** The 3-2-1's first phase says that if what comes up is more
    than a page can hold, stop and take it to someone you trust (the book's own caution, in plain words), and that
    the one chosen is not someone who has harmed him ("this isn't for that"); its last phase, where he writes as the
    other, opens by saying that if it feels wrong rather than just strange, stop, and that `/abandon shadow` ends the
    run with what he wrote kept (so 4.1 now says the step "may feel strange", not "wrong"). Its companion stance
    says not to interpret or diagnose. Finitude's plain opener ends "If this is heavy today rather than clarifying,
    leave it for another day"; its question about someone who has died asks what they loved about ordinary days,
    not what they would give for his hour; its companion line says "never morbid" and "one question is enough".
    (Added on review.)
  - **`collapse_hours: 6` stays in the three practice files.** For a built-in it changes nothing (a built-in's
    prompt folds by `windows.collapse_hours`, its record carrying no window), but `library.render` writes the key,
    and `tools/gen_builtins.py --check` holds every packaged practice to that canonical form, so a file without it
    fails the check.
  - **Each program carries `role:` and `mission:`** (the companion's stance on the turns that answer a phase), as
    ONE-SESSION-PROGRAMS does, and one summary line per phase (a second slot from the same phase prints only "_(in
    the answer above)_").
  - **Tests.** `tests/test_prompt_decks.py`: the seven load with no problem in their group; the practices have no
    schedule and the scheduled practices are still the four rituals; no deck is a command or an entry id by name;
    `/start` resolves every id and alias; each program runs from start to a completed summary holding every phase's
    words. `test_library`, `test_golden` and `test_cli` name the three new practices where they list the packaged
    ones. The web app's API fixtures are regenerated (the Library lists seven more); no golden changes (the four
    rituals are untouched).

- **BOOKENDS (2026-11-24) — the built-in morning and evening fold in the questions of #58 §1 (the owner's choices,
  2026-11-24).** The first deliberate change to the words of two built-ins since they became files. What he chose: the
  mentor slot is "the best part of yourself", everywhere (no private variant); the morning intention ends with **no
  reserve clause** ("fate permitting", "God willing"), in the built-in too; the change comes as a PR he reads.
  - **Folded, not piled up.** The morning goes from 11 questions to 8 (still a flat list: ids `1`–`8`), the evening
    from 10 sections and 24 questions to 5 sections and 13 (11 in the first cut; two came back with the five below). Both are answered the same way as before (whatever pulls;
    the plain opener already says so), so a shorter bank asks less of a tired morning or night. The companion's
    lines (`companion:`), the opener shapes and limits, the times and every other key are unchanged.
  - **Where each old question went** (morning): sleep kept (1); "how are you feeling" and "what's on your chest" are
    now the feelings check (2); "what would make today deeply satisfying" became the heart's desire (3); gratitude
    kept (4); top priority and the supporting goals are "what matters most today" (5); "any worries, what's the plan"
    is the rehearsal of the hard moment with the mentor line (6); "who needs your support" kept (7); the values
    experiment and the centering mantra are the one intention (8). (Evening): "what's spinning, what to release" is
    1.2, after the feelings check (1.1); "what went well", the wins and "appreciate yourself" are 2.1; the
    story-worthy, smile and surprise questions are 2.2; energy 2.3; "who showed up", the attention bids and "which
    connections did you lean into" are 2.4; "what did you learn" and the insights section are 2.5; "what challenged
    you" is the one moment of the Mindful Review (3.1, 3.2); values and alignment are the mentor line (4.1); gratitude
    5.1; "what brought you peace" 5.2; "what to carry into sleep" 5.3 with the close. Nothing of the old evening is
    dropped now. The PR's body has the full before and after.
  - **The five brought back, better (the owner, 2026-12-03, on #75: "Bring them back better. Like improve on them.
    Feel free.").** The first cut dropped five evening questions to keep the evening short; he wanted them back, so
    they came back folded into the shape, not appended (11 questions to 13, the same five sections, the Mindful
    Review still in the middle and the close still last):
    - *Attention bids* and *which connections did you lean into* (Gottman's bids for connection behind the first)
      join *who showed up* (2.4): "Count the small moments too: someone reaching for you with a look, a joke, a
      question, and how you met it." The old "attention bids" was a term to know; the example names what a bid looks
      like, and "how you met it" asks him to notice, not to grade himself (no "did you turn toward them?", which
      reads as a test failed on a bad day). Leaning into a connection is "who did you show up for", already there.
    - *What did you learn* and the insights section (realizations, new understandings, what you learned about
      yourself or others) are one question, *What did today teach you?* (2.5), with its reach spelled out:
      "Something you learned, or saw more clearly, about the world, someone else or yourself." "Saw more clearly"
      keeps the insight without asking for a revelation; it closes *The Day*, after what happened and who was in it,
      so the lesson comes from the day, before the one moment (whose own lesson, "what would you do differently",
      stays in section 3).
    - *What brought you peace* is its own question in the close (5.2), "Where did you find a moment of peace today,
      even a short one? What was it like?": "even a short one" lets a hard day answer it, and "what was it like"
      asks him to stay with it a moment before sleep, rather than list it. Peace is not energy (2.3 is what gave
      and drained), so it stands alone rather than folded there, and the close now runs gratitude, peace, then what
      to carry into sleep.
    Ids moved with them (positional): 2.5 is new, 5.2 is now the peace question and the close is 5.3. Entries and
    records already written keep the bank they were sent with (below).
  - **The order** follows the research brief behind #58: the feelings check opens both; the evening looks at what went
    well before the one moment (the Mindful Review congratulates first), and ends looking forward, not at fault. The
    review's tone is said in the question itself ("regret what deserves it, and leave out the guilt and the
    self-blame"), since a nightly review drifts toward self-prosecution unless the words stop it. One moment, not
    several: the source's own warning is that more becomes a burden.
  - **Lineage** (structure and ideas adapted, in new wording; the feelings check is the closest, a short attributed
    paraphrase of its source's steps): the feelings check from Jonice Webb, *Running on Empty* (Identifying and Naming); the heart's desire from *The Book of Joy* (Morning
    Intention Setting); the rehearsal and the mentor from Donald Robertson, *How to Think Like a Roman Emperor*
    (ch. 3), with Marcus Aurelius 2.1 behind it; the one moment from *The Mind Illuminated*, Appendix E (Mindful
    Review: regret, resolve and recompense, no guilt); the close from Seneca, Letter 12 ("I have lived"); the story
    question from Matthew Dicks, *Storyworthy* (Homework for Life). A practice file has no place for a source line
    (`library.render` keeps no comments), so the lineage lives here and in the PR.
  - **Left out on purpose.** The reserve clause (his choice). The Golden Verses' "reprove yourself" (the Mindful
    Review's no-guilt rule wins, as the brief recommends). Galen's two questions and the imaginal premeditation of
    adversity (too long for a daily practice). The 3-2-1 insert (its own deck, #58 part 2).
  - **History and edits.** Ids are positional, so `2.1` now names another question. Nothing already written moves:
    an entry keeps the bank it was sent with, and a ledger record's `asked` keeps the text it wove in. If he has edited
    either built-in, his version stays and the Library says the default has changed since (BUILTIN-EDIT).
  - **A prompt sent before the change and answered after it** (fixed here, found in review): the entry's folded
    question list was built from the practice as the library had it at the reply (`entries._prompt_md` read
    `p.bank_lines()`), so such an entry would have folded the new questions under an opener that went out with the old
    ones. It now folds the send record's snapshot (`library.snapshot_sections`, as `serve/document.prompt_of` and
    `actions.view` already read it), and the practice's own questions only for a record with none (one sent before
    snapshots, or over `SNAPSHOT_MAX_CHARS`). `library.bank_lines(sections)` formats either; `Practice.bank_lines`
    calls it, so the goldens are unchanged. Tests: `tests/test_sent_as_sent.py`, the entry-file cases. One test
    changes what it pins, on purpose: a practice of his deleted after its prompt went out used to leave the late
    reply's entry with no question list (`test_practices_engine`, "the bank is gone with the file"); the entry now
    folds the questions the record kept, as the web page already showed them (SENT-AS-SENT, "a deleted practice
    still shows what was asked"). The change is
    in modules the gateway imports, so this package's deploy restarts the gateway (DEPLOY.md, BOOKENDS).
  - **Goldens.** `tests/golden/morning.*` and `evening.*` are regenerated (`python3 tests/test_golden.py --write`, a
    switch this change adds beside `test_golden_engine.py --write`; midweek and weekly come out byte-identical, which
    is the check that the writer reproduces the old goldens). MARGIN-STANCE's pinned annotation request (`tests/golden/margin.annotation_request.txt`, merged from main after this package began) carries the built-in morning's question list; it is regenerated from its test's own fixture, and its diff is that list and nothing else. The tests that pinned an old question (as a sample of
    the evening's bank) now pin the new one at the same place, except where they read a ledger's `asked` record, which
    keeps the old text (that is the point of recording it). The web app's API fixtures (`tests/fixtures/api/`,
    `JOURNAL_UPDATE_FIXTURES=1`) are regenerated, and the web tests that counted the old banks follow; no web
    source changes, so the committed build stands.
  - **Raised, not changed: the "asked" mark on a record with no snapshot.** An entry's document carries the questions
    its send record kept (`prompt.questions`, from `library.snapshot_sections`) and the asked ids as recorded
    (`prompt.asked`), and the web app marks the bank line whose id was asked (`ui/Letter.tsx`,
    `components/Prompt.tsx`). Every record a send or a face writes keeps its snapshot, so an evening entry from before
    this change still shows the old bank with the mark on the question really sent. Only a record with no snapshot
    (one sent before snapshots existed, one over `SNAPSHOT_MAX_CHARS`, and hand-made test fixtures) falls back to the
    practice's *current* bank, and there the mark can land on whatever question now has the asked id. The asked
    line itself is always the text as sent. To close, if it ever matters: mark a bank line only when its text is the
    asked text. The web app's evening fixture now carries a snapshot (`tests/serve_helpers.py`, `EVENING_SENT`), as
    a real record does, and `web/tests/document.test.tsx` checks the mark is on the question sent.
  - **Not changed, noted:** `prompts.OPENER_REQUEST`'s example ("what simple joys touched you today?" turned into
    "what was cozy about today?") names a question the evening no longer has. It is an example of the move, not a
    question to ask, and changing it would rewrite every opener request; left as it is.

- **ONE-SESSION-PROGRAMS (2026-11-24; the owner's read 2026-12-03) — setting a boundary and working through a conflict
  ship as one-file programs (issue #1; PROGRAM-KINDS, package 7, content only); the thought record does not.**
  *The owner's read (2026-12-03):* boundary and conflict ship as written; the thought record is dropped, in his words
  "Thought makes sense to be imbued by default than like a thing", asking whether she already does it: testing a
  thought against the evidence should be part of how the companion talks with him, not a program he has to start.
  Its file is removed; the rest of this entry is the record as built, and its lines about the thought record stay as
  history. *Open, for the owner:* nothing in the engine's skill asks her to do it. Whether her persona does is in his
  Hermes profile, outside this repo; if it doesn't and he wants it, it is a line there (her persona), not the
  engine's.
  As built, three new built-in definitions in
  `library/situational/`: `thought-record` (`/start thought`), `boundary-setting` (`/start boundary`) and
  `conflict-resolution` (`/start conflict`). Each is four phases of two questions, `advance: next`, ends with a
  summary filled from his words, and is written fresh: the structure of each method, none of any book's text.
  - **Written in today's spelling, `kind: situational`.** PROGRAM-KINDS package 1 (the `kind: program` one-file
    layout, `sources:` in it, `one_at_a_time`) is not built, so a one-file `kind: program` would be refused today.
    The alias stays for good (PROGRAM-KINDS open point 7), and package 1 respells the built-ins with the rest. What
    they get from it as built: never refused, never refusing (they start while fix-life is unfinished, as conversation
    prep does), no insights by themselves, entries named `<date>-<id>.md`, and `expires_hours: 24` (a day to come back
    to one before it closes).
  - **The lineage is in `framework:`, not `sources:`.** `sources:` is an unknown key in a one-file definition until
    package 1; `framework:` is a session key such a file already takes, it names the method a session follows (as
    fix-life's sessions use it), and nothing sends it for a one-file run (`programs` passes it on for a session file
    only). Package 1 can move each line to `sources:`. Thought record: the CBT thought record, after Aaron Beck, in
    the columns Greenberger and Padesky's *Mind Over Mood* made common (situation, feelings rated 0–100, the hot
    thought, evidence for and against, a balanced thought, the feelings re-rated). Boundary: boundary setting as
    commonly practised (a limit said as one's own action, plainly, with a plan for its being crossed), pointing to
    Nedra Glover Tawwab's *Set Boundaries, Find Peace*. Conflict: needs under positions, after Marshall Rosenberg's
    *Nonviolent Communication* and Fisher and Ury's *Getting to Yes*.
  - **Each carries `role:` and `mission:`,** the companion's stance on the turns that answer a phase (the program
    block), since a guide's default ("a careful guide") would reassure where these methods ask: the thought record
    asks what the evidence shows instead of arguing him out of a feeling; the boundary leaves whether a limit is fair
    to him; the conflict takes no side. Stance, not persona (PRACTICES.md, Decision 12).
  - **Where the method stops (added on review).** Both the conflict and the boundary assume he is safe with the
    other person. The conflict's first phase says it is for people on fairly even footing, and that if this person
    has hurt or frightened him he can skip the questions about his part and their side, owes them nothing, and
    someone he trusts can help; its mission makes the same exception (no sides, unless he describes being harmed:
    then his safety comes first and she does not ask him to see the other side). The boundary's first phase says a
    limit that would be risky to say can be one he keeps without announcing it. One line each, in the phase he reads
    first; no screening questions, and nothing in the engine changes.
  - **One summary line per phase.** He answers a phase in one message, and a summary slot takes the whole phase's
    words; a second slot from the same phase would only print "_(in the answer above)_" (PRACTICES.md §4.7). So each
    summary has four lines, one per phase, labelled for what the phase asked.
  - **Kept apart from conversation prep, linked once.** Working through a conflict ends at a first step; its last
    phase says that if the step is a conversation, `/start prep` readies it. Nothing starts one from the other.
  - **Ids and words.** The ids are long and plain (`thought-record`), the `/start` words short (`thought`,
    `boundary`, `conflict`); none is a reserved id or a Hermes command (an alias is a `/start` word, not a command).
    No golden changes: no practice changed, and no golden covers a one-off's text.
  - **Tests.** `tests/test_builtin_programs.py`: each loads with no problem, by its alias; every summary slot names a
    question in its file; each has its lineage and stance; and each runs from `/start` to a completed run whose
    summary holds his answer to every phase (nothing skipped, nothing "above"), beside a fix-life run left
    mid-session; and no summary takes two slots from one phase.
