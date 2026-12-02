# The PWA at `journal.<domain>`

Companion to [API.md](API.md). Rosebud-inspired surface (one continuous document per entry, his words plain
and the companion's folded; Analysis separate from Entry; history by day and week; a Today view; a programs
library; editable question sets; the weekly review inline), without copying it. A responsive web app served by
`journal serve`, installable as a **PWA** (manifest, service worker, offline reads) and designed phone-first; it is
not a native app. History: WP11 shipped without the PWA layer; DECISIONS.md rows 10 and 11 record why it was
restored, and the PWA package restored it and did the mobile pass.

## Decisions

1. **Stack: Preact + TypeScript + Vite + `vite-plugin-pwa` (`injectManifest`, Workbox for the precache only),
   `preact-iso` for routing, hand CSS with a token sheet, no component library.** ~15 KB runtime; the surface is documents and forms; TypeScript earns its
   cost across the entry-document JSON shapes. Alternatives: Svelte (comparable, compiler-specific), plain HTML
   + `htm` (no build, but no types once the editor exists).
2. **Build in CI, commit the artefact, the host never runs node.** `npm run build` writes `src/journal/serve/static/`;
   the directory is committed; a GitHub Action rebuilds on PRs touching `web/**` and **fails the PR when the
   committed `static/` differs** (no bot commits). `static/build.json` records the hash of the `web/` sources the
   build came from (`web/scripts` and `tests/test_web_build.py` compute it the same way), so the suite fails when
   `web/` changed and `static/` did not, and `journal doctor` shows which source the installed build is from.
3. **Offline reads, online writes.** The service worker precaches the shell and keeps the last answers of the read
   views (network first, the cache only when the network fails); writes require the network (no IndexedDB queue). A
   failed write stays in the composer with its error line and a retry button, and an unsent draft stays in
   `sessionStorage`. Nothing that needs the session survives a logout or a 401 (§4).
4. **Two voices, one document.** His blocks are plain full-width text; hers are folded callouts, always labelled; the
   composer appends. *Edit* and *Delete* sit under each block of his (never hers): an inline editor in the place of
   the words, Save/Cancel, a conflict message when the block changed meanwhile, a delete that asks once (DECISIONS.md,
   Decision 4 amended 2026-10-20).
5. **No streaks, no model calls from the client, no AI titles or chips in v1.** The week strip shows
   answered/missed from the ledger; titles are the practice's; `mood`/`people` chips render only when
   `meta.mood/people` exist (set by hand through the Entry's meta sheet in v1; an engine tagging step is a later
   decision).
6. **Auth UX: pairing link, not pasted token.** `journal serve pair` prints a URL; opening it on the phone sets
   the cookie; the app shows "Paired as <host>" in Settings with Unpair. Bearer paste remains as a fallback field.
   On the tailnet (TSAUTH) the browser is signed in by its Tailscale identity instead: no pairing, Settings shows
   "Signed in via Tailscale as <login>" with no Unpair, and `/pair` goes to Today (`GET /api/v1/session`). The app
   remembers how `/session` last answered (`journal:via`, the word only): a refused read under Tailscale shows
   "Couldn't confirm your Tailscale sign-in" with Retry when the server cannot be reached, or "This device isn't
   recognised by Tailscale any more" with the pairing fold open when it answers 401, never the bare pairing form
   (WEB-DESIGN, DECISIONS.md); Settings says
   so when `/session` cannot be read rather than claiming "Paired as …".
7. **Never show `/x`.** The client shows only fields it knows from the API types; unknown fields are dropped at
   the boundary (a zod-like runtime check in `api.ts`), so a future API field cannot leak by accident.

## 1. Information architecture

Bottom bar: **Today · Entries · + · Library · Insights**; Settings behind the avatar/gear on Today.

The centre **+** opens a sheet: *Quick note* (a `/j` note: text), *Voice* (record with `MediaRecorder`, upload,
then POST block/entry), *Answer today's prompt* (lists open prompts), *Start* (situational sessions and
programs with no active run).

**As built (WEB-UX, 2026-11-10; `design/DESIGN.md` §3).** On a wide screen (761 px and up) a **rail** stands on the
desk: the mark, **Write** (the lamp; the `N` key anywhere but a field), Today ("1 waiting"), Entries, Library,
Insights, and at its foot **Next from <her name>** (what she sends next today; one quiet read a minute at most) and
Settings with the theme toggle; the page is a pane laid beside it, and the rail folds to icons while an entry is open
and under 1100 px. On a phone the page has a top bar (the mark, the theme, Settings) and a floating tab bar at the foot:
Today, Entries, **Write** (a lamp disc in the middle), Library, Insights. **Write opens the write room**, which
replaces the + sheet (DECISIONS.md, WEB-UX-WRITE-ROOM): a full-screen page for his words, large in the book's roman,
with every paragraph but the one he is in greyed (Focus, on by default; turning it off is kept on the device,
`localStorage["journal:room-focus"]`). It opens on a new note; from Today's *Write now* / *Speak it* and from
`/today?write=<id>` on a practice (OPEN-FACES, as built in the room: the practice as a view, `GET /library/{id}/open`,
her letter (the card's prompt when it was sent, else the view's plain opener and questions), the line saying which slot
the words fill, then *Save*; a practice the view refuses shows why and no box; recording at once for *Speak it*); and
from an entry's *In the writing room* (more for that entry). Its quiet start offers the prompts still open or due and
the programs to start. Drafts, retries, uploads and the offline line are the
composer's own (`useCompose`). `/design` (linked from Settings) draws every part of the system.

### 1.1 Today

- Header: weekday, date, local time and location from `/today`.
- Week strip: seven dots (answered / missed / none) from `today.week`; tap a day → Entries scrolled to it.
- Practice cards (one per scheduled practice today, plus any on-demand practice sent today), in the order of the day:
  emoji + title, a state (`Comes at 23:00` / `Waiting since 06:00` / `Answered 06:41` / `Missed · reply anytime`),
  and, once sent, **the whole prompt in her voice, opener and every question, whatever its state** (the row's
  `prompt`; the web never folds a prompt, only Telegram does), then the first line of his reply in his serif when
  there is one; actions: *Write now* on every card, whatever its state (OPEN-FACES: opens the practice as a view,
  `GET /library/{id}/open`, her plain opener and questions unless the card already shows the prompt, and the line
  saying which slot the words fill, above a composer; *Save* is POST `/entries` with `practice`, which fills the slot
  `slots.resolve` gives or makes an extra entry, never a `/j` note; nothing is fetched or written before he opens it),
  *Send to chat* (POST `/library/{id}/send`, shows "on its way", resolves on `ledger-changed`). A *due* card ("due
  since 09:00") is a slot whose time has come with no chat message for it. `/today?write=<id>` (Today's second path)
  opens *Write now* on the row the words will fill (the newest due or open one, else the newest missed, else the next
  to come), or the practice alone when it has no row today; it is used once (it leaves the address, and a save stops
  it opening again). A practice the view refuses (unknown) shows why and no composer; one turned off is not refused (`enabled: false`
  is off the schedule, nothing more: its card and its Library page keep *Write now* and *Send to chat*). *Send to chat* is
  left out when `/today` says `chat: false` (a journal with no chat).
- Program card for each active run: "Session 3/10 · The Identity Construction Tracer · Phase 2/5 open since
  Sunday", buttons *Continue* (opens the Run screen), *Pause*.
- **A line for today** (issue #82): under the week strip, one ruled line in his roman, Enter (or *Put down*) to put it
  down. It does exactly what `/j` does in the chat: POST `/entries` with the text and no practice (`actions.note`), a
  note of its own stamped now; "Saved as a note. Open it" for a few seconds after. The composer's rules hold
  (`useCompose`: the draft kept in the tab, a retry the same write, the offline line); words the server refuses (`/x`,
  an engine line) stay in the box with its reason and no Retry. The write room stays the place for longer pieces.
- Scheduled one-offs today (session-10 interrupts) as a quiet list with times.
- "Carry forward" quote from the latest reflection, linking to it.
- Tasks due today (plain lines from the tick cache; read-only; absent when the source is off).
- Empty states: "Nothing scheduled today" / "No program running — start one from the Library".
- Loading: skeleton cards; offline: last cached `/today` with an "offline, as of 09:12" ribbon.
- As built (WEB-UX): the day as a numeral with the weekday and month beside it, the week between rules, "Waiting for
  you" (open and due) and "Earlier today" with her letters in full (`ui/Letter`; *Write now* the lamp, *Speak it*,
  *Send to chat*), "Written today", and on a wide page a right-hand column: what is still to come with leaders to the
  hour (*Write now*, *Send to chat*), the programs as
  strips, "Carry forward". States are quiet words in the book's italic, never pills.

### 1.2 Entries (History)

- `/days` grouped: week headers ("Week of 13 Oct"), day headers, rows: practice emoji + title (program rows:
  "🧠 Fix your life · Session 3"), time, kind label, his first line, chips when `meta.mood/people` exist, small
  indicators (annotated, has conversation, audio).
- Filter chips: practice, program, has audio; search field (`q=`; his words only).
- Pages by cursor (a "Load more" button; no infinite scroll to fight the browser's back button); offline shows the
  pages read before.
- As built (WEB-UX): the filters are a sentence with menus ("Showing every entry from any practice, newest first"),
  a search line, and a month calendar (`/days`, written days marked) on the same address; weeks, then days as numerals,
  then his first lines with the time beside the practice. No chips.
- **A day as one log** (issue #82): a day's numeral in the list is a link to `/days/<date>`, every line of every entry
  filed under that journal day (his words, the conversation under a prompt's entry, chat notes, `/j` and web notes) in
  time order, from `GET /days/{date}`. Each line's hour opens it in its entry (`#<block key>`); her replies fold under
  the line they follow (`ui/DayLog`), her words in her ink when opened; a line written after midnight carries its
  weekday. Read-only, and read offline from the kept copy as an entry is. Today's *Written today* ends with *The whole
  day, as one log*.

### 1.3 Entry (the two-voice document)

- Title row: emoji + practice title, date; a meta sheet (mood, people, starred) → `PATCH /meta`.
- Tabs **Entry** / **Analysis**.
- Entry tab, one continuous document:
  - Prompt block in a muted accent: sent time, opener text, "Questions" disclosure with the woven ids marked.
  - His blocks: body type, full width, time and source in the margin (`23:12 · voice`), inline audio player for
    kept files (`/media/{name}`), "transcript pending" badge when flagged.
  - Her blocks: a slim callout with her name and time, collapsed to one line by default, tap to expand; a
    "↩ replying to" quiet quote when present. Never merged into his text; never without a label.
  - Program entries: phase dividers ("Phase 2 · The Origin Excavation") between his blocks, the filled Summary at
    the end.
  - Composer at the bottom: text or voice → `POST /entries/{stem}/blocks`. Under each block of his, *Edit* (inline
  editor → `PATCH /entries/{stem}/blocks/{key}`, bound to the words he opened it on) and *Delete* (asks once →
  `DELETE`; not offered on a program answer). Hers has neither.
- Analysis tab: annotations (Markdown rendered through a 2 KB safe renderer: paragraphs, bullets, bold/italic,
  everything else escaped), her notes with times, the day's reflection (link + inline body), the program summary.
- States: loading skeleton; 404 "Not an engine entry"; offline (cached document with the ribbon); write failure
  (composer keeps the text, shows the error line, Retry).
- As built (PARAGRAPH-TIMES, issue #40): a typed block that kept its paragraph times shows the first paragraph's hour
  in the margin (when he began, not when he saved) and each later one beside its paragraph where the hour changes
  (`ui/Hours`); the write room does the same while he writes, from the stamps `useCompose` keeps beside the draft.
- As built (WEB-UX; DECISIONS.md, WEB-UX-ENTRY-TABS): **no tabs**. A spread: the hours in the left margin, his column,
  her notes standing in the right margin beside the passage they follow (under it when the pane is under 840 px); her
  letter at the head (questions folded, "All 24 questions, in 10 parts"); "Her readings" unfold at the end (*What she
  noticed*, her reflection on the day). On a wide screen the list slides into a sidebar beside the entry (titles,
  dates and dots, or none; kept on the device; the entry bar's switch, or `[` as a shortcut), with newer/older in the
  entry bar; on a phone the entry is pushed over
  the list. A passage's tools stand in the left margin on hover or focus, and in a sheet on a long press. "Keep
  writing" over the composer leads into the write room (wide screens); on a phone the composer rests as one line above
  the tab bar until it is used (Composer's `rest`).
- Margin notes (MARGIN-WEB, issue #31; DECISIONS.md): her margin notes (`analysis.margin`) stand in the right margin
  beside the block they are on (before her chat replies there), under it on a narrow pane or a phone, compact; a note
  on the entry as a whole, or on a block that is gone, stands at the end of the document ("· on the entry"). Open, a
  note shows its thread (his replies in his roman, hers in her ink) and, on an entry the web app writes to, *Reply*
  (in place, his words on a ruled line → `POST /entries/{stem}/notes/{id}/replies`; a refusal is said under the field
  and his words stay), *Resolve* and *Dismiss* (→ `PATCH /entries/{stem}/notes/{id}` with the state it was read in).
  Resolved, it is folded to one line ("Ada · 23:14 · resolved") that opens in place, with *Open again*. Dismissed, it
  leaves the margin and is kept in Her readings under *Notes you dismissed*, folded, with *Open again*. Components:
  `ui/MarginNote` (`state`, `thread`, `actions`), `MarginReply`, `MarginReplyForm`; the page's logic in
  `components/MarginNotes.tsx`. Focus: the reply field takes it as it opens; Cancel hands it back to the note's
  *Reply*; once a reply is in, it lands on that reply (on *Reply* if the page never shows it). A reply carries the
  draft's `client_id`, the same on a retry. The day view lists his replies as his lines, "reply to <her>'s note" beside
  the hour, which opens the note (`#note-<id>`).
- *Just my words* (the entry bar's toggle, beside *Mood, people, star*, on every screen size; kept on the device,
  `journal:just-mine`): the page draws none of hers beside his words (no margin notes, no chat replies) and no Her
  readings. Her letter at the head stays: it is the question he answered.

### 1.4 Library

- Three groups from `group`: **Situational**, **Daily** (practices with schedules; cadence label "Daily 23:00",
  "Wed 12:00"), **Frameworks** (programs: sessions count, phases, progress bar from the active run).
- Source badge: built-in / yours / edited (`source: fork`, a built-in he edited in place), and "default changed"
  when the shipped default has moved on since his edit. Enabled toggle for built-ins (`enabled: false` saved in place).
- Card → Detail: title, description/intro, the question set (practices) or the sessions and phases (programs),
  buttons *Write now* (Today, `?write=<id>`) and *Send to chat* (practices), *Start* / *Continue* / *Insights* (programs; `/runs`), *Edit* on every definition,
  a built-in included (it is edited in place: BUILTIN-EDIT), *New practice* (the five-minute path: a form with title,
  time, and one question field pre-filled; saving writes a complete file).
- An edited built-in shows an *Edited* panel under the actions: his version is used in place of the built-in; "The
  default has changed since you edited it" when it has; *View the default* / *See what changed*
  (`/library/<id>/default`: the shipped definition, what changed in it since the edit, his version against it, as
  unified diffs); *Reset to default* (`DELETE`) after one in-place confirmation. His file that does not load says so
  (the built-in is used meanwhile) and can be reset.
- Run screen: the current phase rendered (`compose.phase_json`): header, intro, questions, his answer composer
  (`POST /entries/{stem}/blocks` with `phase`), buttons *Next*, *Skip*, *Back*, *Pause*; a phase strip across the top;
  after `202` the screen waits on `runs-changed`. A reflect phase shows the companion's text when present or the
  template with its note.
- As built (WEB-UX): Library rows are Folio's with Night Room's clocks (when a practice comes, a weekday for a weekly
  one, a dashed rim for one on demand, an arc for a program) and a bookmark ribbon for his own or his edited ones (no
  source badges). A deeper page (a practice, its default, the editor, a run, an entry, `/design`) has the same way back
  at its head (`ui/BackLink`). The run screen: the sessions as a strip, the phase as a strip of its own, her phase text
  as her letter (her Markdown through the safe renderer, a quote as a quote), his box under it, Next the lamp and
  Abandon apart.

### 1.5 Question-set editor

- Structured form over the parsed definition: title, emoji, enabled, schedule rows (time, weekday, add/remove),
  collapse hours, annotate, closes, opener mode/plain text, companion line; sections with drag-to-reorder and
  add/remove, questions with drag-to-reorder/add/remove (moving a question pins `{#id}` automatically).
- "Raw Markdown" tab showing the canonical file the server will write (`library.render` of the current form,
  fetched from `PUT` dry-run mode `?validate=1` which returns the rendered text and problems without writing).
- Save → `PUT /library/{id}` with `mtime`; 409 → "Changed elsewhere (Obsidian?) — reload or overwrite"; 422 →
  problems inline next to the field.
- Programs: v1 edits sessions as raw Markdown only (phase structure is fragile to form-edit); the program's
  front matter (title, advance, pace, debrief) is a form. **As built (BUILTIN-EDIT)**: a program or situational
  definition is edited as its files, one at a time (a picker of `program.md` and each session file; the picker waits
  while a file has unsaved changes), every file raw Markdown, `program.md`'s front matter included (no form yet);
  the server's dry run checks the whole definition the file makes. Under a run in progress a change of structure is
  refused with the server's reason; a change of words is sent from the next message.
- As built (WP12): the form's up/down buttons replace drag-to-reorder (a finger cannot drag; a keyboard can press); the
  Raw Markdown tab is editable (saving it sends the text; the form is then re-read from the answer); a new practice is
  `/new-practice` (title, time, one question; the file name follows the title); Reset to default and Delete ask once.
  A built-in opens straight into the editor (no fork step); the first save claims no `mtime`.

### 1.6 Insights

- Week stepper; per week: counts (entries, words, answered/missed), program progress, the week review inline
  (collapsible), the week's day reflections as a list. No charts in v1.
- As built (WEB-UX): the week set large in numerals, the figures as a sentence ("You wrote 80 words in 4 entries…"),
  the programs as strips, her review of the week as her letter (its first paragraph large, the rest folded), and her
  days as slips that unfold.

### 1.7 Settings

- As built (WEB-DESIGN): the fields in groups (place and time, prompts, reflections, in the chat, programs), each
  field's layer a short tag beside its label, a Save bar that stays in reach while a change is unsaved, **Use my
  location** in the place group (the browser's position → `POST /settings/location` → the place and time zone saved
  through `location.set_location`; a refusal, a timeout or a lookup failure is said in a line; a place OSM named is
  credited "Place name © OpenStreetMap contributors" in a caption under it, here and in Today's header, for as long
  as it is the place in force; a place or time zone typed and not saved is dropped), and the read-only
  tables and the doctor folded at the foot.
- Pairing status (Paired / Unpaired, Unpair; or "Signed in via Tailscale as <login>" with no Unpair when the
  server signs the browser in by identity, TSAUTH; "Couldn't confirm how this browser is signed in" with Check again
  when `/session` cannot be read), version row (server `version`/`commit` and the tick's; a warning
  when they differ), location/timezone (via `PATCH /settings` → `set_location`), windows, reflections, quiet
  minutes, settle minutes, today-block toggles; each field shows its origin (file / hermes / env) and is locked
  when not writable from here (with the CLI hint). Doctor and Status pages (read-only tables).
- **Notifications** (OPEN-PUSH): this device's Web Push subscription. *Turn on notifications* asks the permission
  from that tap only (never on load), subscribes with `GET /push`'s key and posts the subscription; *Turn off* ends it
  in the browser and on the server. It says why it cannot be offered (the server lacks `journal[push]`, an older
  server, no push in this browser, an iPhone or iPad not running the Home Screen app) and that a journal with a chat
  pushes nothing under `push.when: no-chat`. The service worker shows a push as the practice's title and "due now"
  (one per practice, `swCore.nudge`), and a tap opens `/today?write=<id>` in an open page or a new one
  (`swCore.openTarget`, this site only).
- As built (WEB-UX): a large title with "At a glance" beside it (health, how this browser signs in, her ink), a
  numbered index that follows the scroll (a strip on a phone), and the sections as quiet cards of rows: switches,
  steppers (`ui/Stepper`, and `ui/TypedStepper` where the value is typed), her four inks as blots with a letter of hers
  retyping in the one chosen, the theme. A change raises a save bar docked across the foot of the page ("2 changes not
  saved · Discard · Save"), with its own backing, so it never floats over a row; at the foot of the page it sits under
  the last row. Notifications are a card of their own at the head of *07 This device*: the state in words (On, Off,
  checking, or why it cannot be offered), *Turn on notifications* or *Turn off*, a blocked permission or a failed
  change said under it, and what a notification carries.

## 2. Visual direction

**The language is [`design/DESIGN.md`](../design/DESIGN.md)**: intent, type, colour, her inks, the mark, layout,
motion, components, web rules and the owner's vetoes (no letter-spaced capitals, no stamps or fastenings, no pill rows,
no boxed badges, no emoji labels, no gamification). Its tokens are `web/src/tokens.css`, its parts `web/src/ui/`, and
`/design` in the running app draws every part with its states. The owner's verdicts behind it are in `design/state.md` (paraphrased);
the decision is DECISIONS.md, WEB-UX-IDENTITY (round 02, "Folio × Night Room": Folio's warm paper by day, Night Room's
cool room at night, the reader's choice of theme on the device).

History, superseded where they differ: v1 asked for a quiet paper-like page with her words folded (WP11); WEB-DESIGN
(2026-10-26) put the scale in one token sheet; IDENTITY (2026-10-27) chose **Margin × Letters** (Newsreader for him,
her words typed as letters in her ink, the reader's choice of ink, the hours in a margin). WEB-UX keeps those and
replaces the rest: her voice is IBM Plex Mono (Courier Prime and the Fraunces figures are gone), her letter has no
fastening, the mark is the "margin j", and a wide screen is a rail and panes on a desk while a phone keeps its tab bar
at the foot.

## 3. Build and repository layout

```
web/
  package.json           preact, preact-iso, vite, typescript, vitest
  src/
    api.ts               typed client + runtime shape checks (unknown fields dropped)
    routes/              one TSX and one CSS per screen, the sheet scoped under the route's root class: today, entries,
                         entry, library, editor, run, insights, settings, pair (also "Not here"), design (/design)
    components/          the app's own parts, a TSX and a CSS each: Document (the two-voice spread), BlockActions,
                         Composer (useCompose; `rest` on a phone), WriteRoom (the write room), Recorder, Prompt,
                         QuestionSet, WeekStrip, MetaSheet, RunCard, ConfirmButton, EntryRow, Markdown (the safe
                         renderer's view), OsmCredit, UpdateToast
    editorModel.ts settingsModel.ts drafts.ts   the editor's form and moves, the settings the server allows, unsent drafts
    sw.ts swCore.ts      the service worker (Workbox precache + the runtime rules) and its testable rules
    offline.ts pwa.ts    what the page knows about cached answers and being offline; registration and the update prompt
    tokens.css           the design tokens (design/DESIGN.md); theme.ts and ink.ts keep the device's theme and her ink
    styles/              base.css (reset, element defaults, focus, the two voices, the touch floor, reduced motion)
    ui/                  the design system's components, one TSX and one CSS each (index.ts); drawn at /design
    shell/               the rail, panes, page transitions, Next from her, the write room's seam (app.tsx lays them out)
  public/icons/          mark.svg, favicon.svg and the PNGs made from them (scripts/make-icons.mjs)
  scripts/               source-hash.ts, manifest.ts (the manifest, colours read from tokens.css), make-icons.mjs
  tests/                 vitest on fixture JSON from tests/fixtures/ (shared with the Python suite)
  e2e/                   Playwright against tools/serve_fixture.py: smoke, writes, settings, the PWA, the mobile pass
  shots/                 the design screenshots (not CI): every screen and its states, phone and desktop, light and dark,
                         reduced motion, over `serve_fixture.py --demo`; writes shots/out/<project>-<scheme>-<screen>[-<state>].png
.github/workflows/web.yml   npm ci && npm run build; `git diff --exit-code src/journal/serve/static` fails the PR;
                            Playwright smoke against `journal serve --dev` on an ephemeral port (CI only, never the host)
```

Local development: `vite dev` proxies `/api` to `journal serve --dev --bind 127.0.0.1 --port 8790` (CORS for
`http://localhost:5173` only in `--dev`; the service worker is built for production only). On the deploy host the only
step is the pinned install; the PWA is already in the package.

## 4. Offline behaviour, in detail

- **Install.** `manifest.webmanifest`: `name` Journal, `start_url` and `scope` `/`, `id` `/`, `display: standalone`,
  `theme_color` and `background_color` from `tokens.css` (`--pane`; a test pins them), icons made from `public/icons/mark.svg`
  (192, 512, a maskable 512, and the iOS touch icon). Nothing in it names a host or a port: the same build installs
  from the tailnet origin (`https://<name>.ts.net:8790`), from a published host or from loopback. The route is served at
  `/` with no path prefix (`Host` routing at the reverse proxy). A phone must be on the tailnet to reach it; a service
  worker needs a secure origin, which `https://` (or `localhost`) is.
- **Shell.** Workbox precache of `index.html`, the hashed assets, the manifest and the icons, versioned by content
  hash; every navigation that is not `/api` answers the precached `index.html` (the client routes it). A new build is
  a new `sw.js` (served `no-cache`): the old worker keeps running until the person taps **Update available**, which
  activates the new one and reloads (drafts are in `sessionStorage`, so a reload loses nothing).
- **Data.** The rules are one allow-list in `swCore.ts`, tested: `GET /api/v1/today`, `/entries` (every page and
  filter), `/entries/<stem>`, `/days`, `/days/<date>`, `/library`, `/library/<id>`, `/reflections` are **network first** (a 5 s limit),
  the answer is stored when it is a `200`, and when the network fails, times out or the server answers `5xx` the stored
  answer (at most 7 days old; the last 200 are kept) stands in, marked `X-Journal-Cache: stale` with the time it was
  stored. Everything else on `/api` is not touched by the worker: writes (any method but GET), `/pair`, `/logout`,
  `/uploads`, `/events` (SSE), `/settings`, `/status`, `/doctor`, `/runs*`, `/insights/*`. `/media/<name>` is stored
  only as a full `200` of at most 2 MiB and never answers a `Range` request (the audio element sends one, so a long
  recording is always read from the server).
- **Auth.** The cookie is `HttpOnly`, so neither the page nor the worker sees the token. The stored answers are
  dropped on Unpair (the logout), on any `401` (the page and the worker both), and when `/logout` is requested even if
  the request then fails. They are never shared across browsers or profiles.
- **Ribbon.** A view read from the stored copy shows "offline, as of 09:12" (the time it was stored; a day and date
  when older than today) until a read comes from the server again; a connection that returns (the `online` event)
  makes the live views read again.
- **Writes offline.** The composer says "You're offline; this will not be saved until you're back." and keeps the
  draft in `sessionStorage` (a recording stays on the page); no background sync. Editing his own blocks follows the
  same rule: offline (or on a document read from the kept copy) Delete is not offered, Edit is not offered on a kept
  copy, and an open editor says the edit will not be saved, keeps the box, and sends nothing. A retry is the same write (a
  `client_id` kept while the words are unchanged), a recording is uploaded once and its id reused, and a `422` is not
  retried.
- `/events` (SSE) refreshes the views that care (`entries-changed`, `ledger-changed`, `library-changed`); when the
  stream drops the browser reconnects by itself; when the server refuses it (a 502 during a restart, a 401) the browser
  gives up, so the app opens a new stream with a backoff (1 s doubling to 30 s) and, once it is back, every listening
  view reads again. The views keep what they show until the next successful read.

## 5. Mobile UX

Phone-first, the same document at every width. Touch targets are at least 44 x 44 px (a Playwright test measures every
control on every route at 390 px, `/design` included, and that nothing runs sideways at 390 and 360 px, measured
against the width the test set); the page respects the safe-area insets (`viewport-fit=cover`,
`env(safe-area-inset-*)` on the top bar, the tab bar, sheets, the toast and the composer). At 760 px and under the
page has a top bar (the mark, the theme, Settings) and a floating tab bar at the foot (Today, Entries, **Write**,
Library, Insights), Write a lamp disc in its middle where a thumb lands. Interface type is 15 px, his words 19–21 px,
and every field is 16 px or more so the browser does not zoom on focus. The entry's and the run's composers stick
above the tab bar and rest as one line ("Add more, in your own words" and a round Voice) until they are used; then the
whole box opens. A passage's tools come in a sheet on a long press; Settings' save bar docks above the tab bar. Motion
respects `prefers-reduced-motion` (every duration 1 ms, no View Transitions; the shots check it). The visual language
is `design/DESIGN.md`.
