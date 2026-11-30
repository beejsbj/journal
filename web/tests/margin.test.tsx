import { describe, expect, it } from "vitest";
import { App } from "../src/app";
import { Document } from "../src/components/Document";
import { JUST_MINE_KEY } from "../src/routes/entry";
import { EntryDoc } from "../src/types";
import { byText, click, fixtures, json, mount, must, stubApi, type, until } from "./helpers";

// MARGIN-WEB (issue #31): her margin notes beside the block they are on, with their thread; Reply, Resolve, Dismiss;
// "Just my words" hides every note of hers and her readings, and is kept on the device.

const STEM = "2026-10-14-evening";
const NOTE = "n4c1e9a07";
const base = fixtures.entryEvening as Record<string, unknown> & { blocks: Record<string, unknown>[]; analysis: Record<string, unknown> };

const note = (over: Record<string, unknown>) => ({
  id: NOTE, anchor: "block:b3f9a2c1", at: "2026-10-14T23:14:00+05:30", state: "open", closed: null,
  text: "Which part of the quiet stayed with you?", thread: [], ...over,
});

function raw(margin: Record<string, unknown>[]) {
  return {
    ...base,
    blocks: base.blocks.map((b, i) => (i === 0 ? { ...b, anchor: "block:b3f9a2c1" } : b)),
    analysis: { ...base.analysis, margin },
  };
}

const THREAD = [
  { kind: "his", key: "his:web-9b21", at: "23:20", source: "text", text: "The gull, mostly.", audio: null, reply_to: null, anchor: null },
  { kind: "hers", key: `her:${NOTE}-2`, at: "23:21", text: "The late ones always sound surprised." },
];

const reads = {
  "GET /api/v1/today": fixtures.today,
  "GET /api/v1/library": fixtures.library,
  "GET /api/v1/runs": [],
  "GET /api/v1/reflections": fixtures.reflections,
};

function visit(path: string) {
  window.history.replaceState(null, "", path);
}

describe("Margin notes on the entry", () => {
  it("stand beside the block they are on, with the thread, his reply as his and hers as hers", () => {
    const host = mount(<Document doc={EntryDoc(raw([note({ thread: THREAD })]))} />);
    const aside = must(host.querySelector<HTMLElement>(`#note-${NOTE}`));
    const passage = must(aside.closest(".passage"));
    expect(passage.querySelector("article.his .words")?.textContent).toBe("First words, about the lighthouse.");
    expect(aside.closest("article")).toBeNull();
    expect(aside.querySelector(".margin-note-lab")?.textContent).toBe("Ada · 23:14");
    expect(aside.querySelector(".margin-note-body")?.textContent).toContain("Which part of the quiet");
    const his = must(aside.querySelector(".margin-reply.his"));
    expect(his.querySelector(".margin-reply-words")?.textContent).toBe("The gull, mostly.");
    expect(his.querySelector("time")?.textContent).toBe("23:20");
    expect(must(aside.querySelector(".margin-reply.hers")).textContent).toContain("Ada · 23:21");
    // read-only without the page's reload: no Reply, no Resolve
    expect(aside.querySelectorAll("button, textarea")).toHaveLength(0);
  });

  it("folds a resolved note, leaves a dismissed one out, and puts one on the entry (or a block gone) at the end", () => {
    const host = mount(<Document doc={EntryDoc(raw([
      note({ id: "n1", state: "resolved", closed: "2026-10-15T08:00:00+05:30" }),
      note({ id: "n2", state: "dismissed" }),
      note({ id: "n3", anchor: "entry", text: "The whole evening leans toward the sea." }),
      note({ id: "n4", anchor: "block:gone" }),
    ]))} />);
    const folded = must(host.querySelector("#note-n1"));
    expect(folded.classList.contains("folded")).toBe(true);
    expect(folded.querySelector("details")?.hasAttribute("open")).toBe(false);
    expect(folded.querySelector("summary")?.textContent).toBe("Ada · 23:14 · resolved");
    expect(host.querySelector("#note-n2")).toBeNull();
    const last = must([...host.querySelectorAll(".document > .passage")].at(-1));
    expect([...last.querySelectorAll(".margin-note")].map((n) => n.id)).toEqual(["note-n3", "note-n4"]);
    expect(last.querySelector("#note-n3 .margin-note-lab")?.textContent).toBe("Ada · 23:14 · on the entry");
  });

  it("draws none of hers beside his words when he asks for just his words", () => {
    const host = mount(<Document doc={EntryDoc(raw([note({}), note({ id: "n3", anchor: "entry" })]))} justMine />);
    expect(host.querySelectorAll(".margin-note")).toHaveLength(0);
    expect(host.querySelectorAll(".block.hers")).toHaveLength(0);
    expect(host.querySelectorAll("article.block.his")).toHaveLength(4);
  });
});

describe("Acting on a note", () => {
  it("replies in place: his words go to the note's thread, and the page reads the entry again", async () => {
    visit(`/entries/${STEM}`);
    let doc = raw([note({})]);
    const api = stubApi({
      ...reads,
      [`GET /api/v1/entries/${STEM}`]: () => doc,
      [`POST /api/v1/entries/${STEM}/notes/${NOTE}/replies`]: () => {
        doc = raw([note({ thread: THREAD.slice(0, 1) })]);
        return json({ key: "his:web-9b21", mtime: 2, note: null }, 201);
      },
    });
    const host = mount(<App />);
    const aside = await until(() => must(host.querySelector(`#note-${NOTE}`)));
    await click(byText(aside, "button", "Reply"));
    const field = must(aside.querySelector("textarea"));
    await until(() => must(document.activeElement === field ? field : null, "focus in the field"));   // as it opens
    await type(aside.querySelector("textarea"), "The gull, mostly.");
    await click(byText(aside, "button", "Reply"));
    const mine = await until(() => must(host.querySelector<HTMLElement>(`#note-${NOTE} .margin-reply.his`)));
    expect(api.writes()).toEqual([{ method: "POST", path: `/api/v1/entries/${STEM}/notes/${NOTE}/replies`,
      body: { text: "The gull, mostly.", client_id: expect.any(String) } }]);
    expect(host.querySelector(`#note-${NOTE} textarea`)).toBeNull();
    // focus lands on the reply just sent, once the page has it
    await until(() => must(document.activeElement === mine ? mine : null, "focus on the reply"));
    expect(mine.id).toBe(`note-${NOTE}-his:web-9b21`);
  });

  it("hands focus back to the note's Reply button on Cancel", async () => {
    visit(`/entries/${STEM}`);
    stubApi({ ...reads, [`GET /api/v1/entries/${STEM}`]: raw([note({})]) });
    const host = mount(<App />);
    const aside = await until(() => must(host.querySelector(`#note-${NOTE}`)));
    await click(byText(aside, "button", "Reply"));
    await click(byText(aside, "button", "Cancel"));
    expect(aside.querySelector("textarea")).toBeNull();
    await until(() => must(document.activeElement === byText(aside, "button", "Reply") ? true : null, "focus on Reply"));
  });

  it("sends a retried reply with the same id, and the next reply with a new one", async () => {
    visit(`/entries/${STEM}`);
    let tries = 0;
    const api = stubApi({
      ...reads,
      [`GET /api/v1/entries/${STEM}`]: () => raw([note({})]),
      [`POST /api/v1/entries/${STEM}/notes/${NOTE}/replies`]: () =>
        ++tries === 1 ? json({ error: "unavailable", detail: "the server did not answer" }, 503) : json({ key: `his:web-${tries}`, mtime: 2, note: null }, 201),
    });
    const host = mount(<App />);
    const aside = await until(() => must(host.querySelector(`#note-${NOTE}`)));
    await click(byText(aside, "button", "Reply"));
    await type(aside.querySelector("textarea"), "Once.");
    await click(byText(aside, "button", "Reply"));
    await until(() => must(aside.querySelector(".field-error")));
    await click(byText(aside, "button", "Reply"));
    await until(() => must(aside.querySelector("textarea") ? null : true, "the form closed"));
    await click(byText(aside, "button", "Reply"));
    await type(aside.querySelector("textarea"), "Twice.");
    await click(byText(aside, "button", "Reply"));
    await until(() => must(api.writes().length === 3 ? true : null, "three sends"));
    const ids = api.writes().map((w) => (w.body as { client_id: string }).client_id);
    expect(ids[0]).toBe(ids[1]);
    expect(ids[2]).not.toBe(ids[0]);
  });

  it("keeps his words in the field when the reply is refused, and says why", async () => {
    visit(`/entries/${STEM}`);
    stubApi({
      ...reads,
      [`GET /api/v1/entries/${STEM}`]: raw([note({})]),
      [`POST /api/v1/entries/${STEM}/notes/${NOTE}/replies`]: () =>
        json({ error: "heading-line", detail: "a line starting `## ` would end the annotations section" }, 422),
    });
    const host = mount(<App />);
    const aside = await until(() => must(host.querySelector(`#note-${NOTE}`)));
    await click(byText(aside, "button", "Reply"));
    await type(aside.querySelector("textarea"), "## mine");
    await click(byText(aside, "button", "Reply"));
    await until(() => must(aside.querySelector(".field-error")));
    expect(aside.querySelector(".field-error")?.textContent).toContain("would end the annotations section");
    expect((aside.querySelector("textarea") as HTMLTextAreaElement).value).toBe("## mine");
  });

  it("resolves and dismisses with the state it was read in", async () => {
    visit(`/entries/${STEM}`);
    const api = stubApi({
      ...reads,
      [`GET /api/v1/entries/${STEM}`]: raw([note({})]),
      [`PATCH /api/v1/entries/${STEM}/notes/${NOTE}`]: { state: "resolved", closed: "2026-10-15T08:00:00+05:30", mtime: 2, note: null },
    });
    const host = mount(<App />);
    const aside = await until(() => must(host.querySelector(`#note-${NOTE}`)));
    await click(byText(aside, "button", "Resolve"));
    await until(() => must(api.writes()[0], "the write"));
    expect(api.writes()[0]).toEqual({ method: "PATCH", path: `/api/v1/entries/${STEM}/notes/${NOTE}`, body: { state: "resolved", was: "open" } });
  });

  it("keeps a dismissed note in her readings, where it can be opened again", async () => {
    visit(`/entries/${STEM}`);
    const api = stubApi({
      ...reads,
      [`GET /api/v1/entries/${STEM}`]: raw([note({ state: "dismissed", closed: "2026-10-15T08:00:00+05:30" })]),
      [`PATCH /api/v1/entries/${STEM}/notes/${NOTE}`]: { state: "open", closed: null, mtime: 2, note: null },
    });
    const host = mount(<App />);
    await until(() => must(host.querySelector(".readings")));
    expect(host.querySelector(`.document #note-${NOTE}`)).toBeNull();
    const kept = must(host.querySelector(`.readings #note-${NOTE}`));
    await click(byText(kept, "button", "Open again"));
    await until(() => must(api.writes()[0], "the write"));
    expect(api.writes()[0]?.body).toEqual({ state: "open", was: "dismissed" });
  });

  it("hides her notes and readings with Just my words, and remembers it on this device", async () => {
    visit(`/entries/${STEM}`);
    stubApi({ ...reads, [`GET /api/v1/entries/${STEM}`]: raw([note({})]) });
    const host = mount(<App />);
    await until(() => must(host.querySelector(`#note-${NOTE}`)));
    const toggle = must([...host.querySelectorAll<HTMLButtonElement>(".entry-bar button")].find((b) => b.getAttribute("aria-label") === "Just my words"));
    expect(toggle.getAttribute("aria-pressed")).toBe("false");
    await click(toggle);
    expect(toggle.getAttribute("aria-pressed")).toBe("true");
    expect(host.querySelector(".margin-note")).toBeNull();
    expect(host.querySelector(".readings")).toBeNull();
    expect(localStorage.getItem(JUST_MINE_KEY)).toBe("1");
    await click(toggle);
    expect(localStorage.getItem(JUST_MINE_KEY)).toBeNull();
    expect(host.querySelector(`#note-${NOTE}`)).not.toBeNull();
  });
});
