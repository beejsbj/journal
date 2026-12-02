import { useEffect, useRef, useState } from "preact/hooks";
import { api, type ApiError } from "../api";
import { newClientId } from "../drafts";
import { asApiError } from "../hooks";
import type { EntryDoc, MarginItem, NoteState } from "../types";
import { ErrorLine, MarginNote, MarginReply, MarginReplyForm, TextButton } from "../ui";
import { Markdown } from "./Markdown";

/**
 * Her margin notes on the entry's page (issue #31; DECISIONS.md, MARGIN-WEB). A note stands beside the block it is on
 * (`anchor`), open with its thread; resolved, it is folded to one line; dismissed, it leaves the margin and is kept in
 * Her readings, folded, where it can be opened again. His actions, when the page may write: Reply (his words, under
 * a `his:` key line in the file), Resolve, Dismiss, Open again. Her words are never editable here.
 */

/** What a note needs to act: the entry, the reload after a change, and where a done action says so. */
export interface NoteActions {
  stem: string;
  onChanged: () => void;
  notify?: (said: string) => void;
}

/** "2026-10-14T23:50:00+05:30" → "23:50": her note's time on the clock it was written by. */
export function noteHour(at: string): string {
  return at.match(/T(\d{2}:\d{2})/)?.[1] ?? at;
}

/** The margin notes by the block they stand beside, and those on the entry as a whole (a block that is gone, too). */
export function placeNotes(doc: EntryDoc, shown: (n: MarginItem) => boolean): { byAnchor: Map<string, MarginItem[]>; onEntry: MarginItem[] } {
  const anchors = new Set(doc.blocks.map((b) => b.anchor).filter((a): a is string => !!a));
  const byAnchor = new Map<string, MarginItem[]>();
  const onEntry: MarginItem[] = [];
  for (const n of (doc.analysis.margin ?? []).filter(shown)) {
    if (n.anchor !== "entry" && anchors.has(n.anchor)) byAnchor.set(n.anchor, [...(byAnchor.get(n.anchor) ?? []), n]);
    else onEntry.push(n);
  }
  return { byAnchor, onEntry };
}

/** The element id of a reply in note `id`'s thread: where focus lands once his reply is in. */
function replyId(id: string, key: string): string {
  return `note-${id}-${key}`;
}

const SAID: Record<NoteState, string> = {
  resolved: "Resolved. The note stays in the entry, folded.",
  dismissed: "Dismissed. It is kept in Her readings, and she won't raise it again.",
  open: "The note is open again.",
};

export function MarginNoteView({ doc, note, act, onEntry = false }: { doc: EntryDoc; note: MarginItem; act?: NoteActions; onEntry?: boolean }) {
  const her = doc.voices.hers;
  const his = doc.voices.his;
  const [replying, setReplying] = useState(false);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  // one id per draft, the same on a retry (a reply the server saved but whose answer was lost is not saved twice);
  // a new one once a reply is in
  const clientId = useRef<string | null>(null);
  // where focus goes once the page has changed: the reply just sent (its key), or the note's Reply button
  const [focusTo, setFocusTo] = useState<string | null>(null);
  useEffect(() => {
    if (!focusTo) return;
    if (replying) return setFocusTo(null);   // he has opened the form again: focus is in it
    const target = focusTo === "reply" ? document.getElementById(`note-${note.id}-reply-button`) : document.getElementById(replyId(note.id, focusTo));
    if (target || focusTo === "reply") {
      target?.focus({ preventScroll: true });
      setFocusTo(null);
      return;
    }
    // the page reads the entry again before the reply shows; if it never does, the Reply button
    const t = setTimeout(() => setFocusTo("reply"), 1500);
    return () => clearTimeout(t);
  }, [focusTo, note.thread, replying]);

  const move = (state: NoteState) => {
    if (!act || busy) return;
    setBusy(true);
    setError(null);
    api.setNoteState(act.stem, note.id, { state, was: note.state })
      .then(() => {
        act.notify?.(SAID[state]);
        act.onChanged();
      })
      .catch((e: unknown) => setError(asApiError(e)))
      .finally(() => setBusy(false));
  };
  const send = () => {
    if (!act) return;
    setBusy(true);
    setError(null);
    clientId.current ??= newClientId();
    api.replyNote(act.stem, note.id, { text, client_id: clientId.current })
      .then((done) => {
        clientId.current = null;
        setText("");
        setReplying(false);
        setFocusTo(done.key);
        act.notify?.("Your reply is in the entry.");
        act.onChanged();
      })
      .catch((e: unknown) => setError(asApiError(e)))   // his words stay in the field
      .finally(() => setBusy(false));
  };

  const replies = note.thread.map((b) =>
    b.kind === "his" ? (
      <MarginReply key={b.key} id={replyId(note.id, b.key)} voice="his" who={his} at={b.at}>{b.text}</MarginReply>
    ) : (
      <MarginReply key={b.key} id={replyId(note.id, b.key)} voice="hers" who={her} at={b.at}><Markdown text={b.text} /></MarginReply>
    ),
  );
  const form = act && replying && (
    <MarginReplyForm id={`note-${note.id}-reply`} label={`Reply to ${her}'s note, as ${his}`} value={text} onInput={setText}
      onSubmit={send} onCancel={() => { setReplying(false); setError(null); setFocusTo("reply"); }} busy={busy} error={error?.detail} />
  );
  const thread = replies.length || form ? <>{replies}{form}</> : undefined;
  const actions = act && !replying && (
    <>
      {note.state === "open" ? (
        <>
          <TextButton id={`note-${note.id}-reply-button`} onClick={() => setReplying(true)}>Reply</TextButton>
          <TextButton disabled={busy} onClick={() => move("resolved")}>Resolve</TextButton>
          <TextButton disabled={busy} onClick={() => move("dismissed")}>Dismiss</TextButton>
        </>
      ) : (
        <TextButton disabled={busy} onClick={() => move("open")}>Open again</TextButton>
      )}
      {error && <ErrorLine error={error} />}
    </>
  );
  return (
    <MarginNote id={`note-${note.id}`} class="margin-item" who={her} state={note.state} thread={thread} actions={actions || undefined}
      at={<><time dateTime={note.at}>{noteHour(note.at)}</time>{onEntry ? " · on the entry" : ""}</>}>
      <Markdown text={note.text} />
    </MarginNote>
  );
}
