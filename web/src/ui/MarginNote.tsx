/**
 * Her note beside a passage of his: "Ada · 08:02" with her dot, then her words typed in her ink behind a hairline of
 * it. It stands in the right margin beside the passage it belongs to, and under the passage when the pane is narrow
 * or on a phone (the entry's grid places it; design/DESIGN.md, "The page"). Her words are read-only, in light and in
 * dark alike.
 *
 * A margin note (issue #31) can carry its thread under her words (`thread`: `MarginReply` lines, his in his roman and
 * hers in her ink) and his actions on it (`actions`: Reply, Resolve, Dismiss, as quiet text buttons). Once it is not
 * open (`state` resolved or dismissed) it is folded: one line, "Ada · 08:02 · resolved", that opens in place.
 */
import type { ComponentChildren } from "preact";
import { useEffect, useRef } from "preact/hooks";
import { Button } from "./Button";
import { TextArea } from "./Field";
import "./MarginNote.css";

type State = "open" | "resolved" | "dismissed";

export function MarginNote({ who, at, children, class: cls, state = "open", thread, actions, id }: {
  who: string; at?: ComponentChildren; children: ComponentChildren; class?: string;
  state?: State; thread?: ComponentChildren; actions?: ComponentChildren; id?: string;
}) {
  const lab = (
    <>
      <span class="her-mark" aria-hidden="true" />
      {who}
      {at && <> · {at}</>}
      {state !== "open" && <span class="margin-note-state"> · {state}</span>}
    </>
  );
  const rest = (
    <>
      <div class="margin-note-body her">{children}</div>
      {thread && <div class="margin-thread">{thread}</div>}
      {actions && <div class="margin-note-actions">{actions}</div>}
    </>
  );
  const classes = ["margin-note", state !== "open" && `folded ${state}`, cls].filter(Boolean).join(" ");
  if (state !== "open") {
    return (
      <aside class={classes} id={id} aria-label={`${who}'s note, ${state}`}>
        <details>
          <summary class="margin-note-lab">{lab}</summary>
          {rest}
        </details>
      </aside>
    );
  }
  return (
    <aside class={classes} id={id} aria-label={`${who}'s note`}>
      <p class="margin-note-lab">{lab}</p>
      {rest}
    </aside>
  );
}

/** One reply in a margin note's thread: his in the book's roman with the hour before it (his name said to a screen
 *  reader only), or hers ("Ada · 09:21") in her ink. Read-only. `id`: the reply can take focus (tabindex -1), so a
 *  reply just sent is where focus lands. */
export function MarginReply({ voice, who, at, id, children }: { voice: "his" | "hers"; who: string; at?: string | null; id?: string; children: ComponentChildren }) {
  const focus = id ? { id, tabIndex: -1 } : {};
  if (voice === "his") {
    return (
      <div class="margin-reply his" {...focus}>
        <span class="visually-hidden">{who}, </span>
        {at && <time>{at}</time>}
        <p class="margin-reply-words">{children}</p>
      </div>
    );
  }
  return (
    <div class="margin-reply hers" {...focus}>
      <p class="margin-reply-lab"><span class="her-mark" aria-hidden="true" />{who}{at && <> · {at}</>}</p>
      <div class="her">{children}</div>
    </div>
  );
}

/** His reply to her note, written in place under its thread: his words on a ruled line (`TextArea voice="his"`),
 *  then Reply and Cancel. The field takes focus as the form opens (as the block editor's does). What the server
 *  refused is said under the field, and his words stay in it. */
export function MarginReplyForm({ id, label, value, onInput, onSubmit, onCancel, busy, error }: {
  id: string; label: string; value: string; onInput: (text: string) => void; onSubmit: () => void; onCancel: () => void;
  busy?: boolean; error?: ComponentChildren;
}) {
  const form = useRef<HTMLFormElement>(null);
  useEffect(() => {
    form.current?.querySelector<HTMLTextAreaElement>("textarea")?.focus({ preventScroll: true });
  }, []);
  return (
    <form ref={form} class="margin-reply-form" onSubmit={(e) => { e.preventDefault(); if (value.trim() && !busy) onSubmit(); }}>
      <TextArea id={id} label={label} hideLabel voice="his" rows={2} value={value} placeholder="Your reply, in your own words"
        error={error} onInput={(e) => onInput((e.currentTarget as HTMLTextAreaElement).value)} />
      <div class="margin-reply-buttons">
        <Button type="submit" size="small" disabled={busy || !value.trim()}>{busy ? "Saving…" : "Reply"}</Button>
        <Button size="small" variant="quiet" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  );
}
