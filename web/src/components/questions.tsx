"use client";
/* eslint-disable @next/next/no-img-element */
import { useState } from "react";
import { type Ask, media, type Report, type Result, send, wrong } from "@/lib/api";
import { useName } from "@/lib/use";
import { Button, Level, Note, Panel, TextIn } from "./ui";

type Time = (p: { t: number | null }) => React.ReactNode;
const PLAIN: Omit<Ask, "ask" | "noticed"> = { ok: "No problem", bad: "Yes, a problem", who: "the brand", help: "", words: [], read_lines: false };
const askOf = (x: Result): Ask => x.ask ?? { ...PLAIN, ask: `${x.rule} Is there a problem?`, noticed: x.reason };

/** One question at a time. "I don't know" is not saved and is never a pass: the question stays open. */
export function Questions({ audit, report: r, all, At, changed }: { audit: string; report: Report; all: Result[]; At: Time; changed: () => void }) {
  const [picked, setPicked] = useState<string | null>(null), [skipped, setSkipped] = useState<string[]>([]), [saved, setSaved] = useState<string[]>([]);
  const open = all.filter((x) => x.group === "waiting" && !saved.includes(x.rule_id));     // `saved`: until the new report is here
  const now = open.find((x) => x.rule_id === picked) ?? open.find((x) => !skipped.includes(x.rule_id));
  const later = open.filter((x) => skipped.includes(x.rule_id) && x !== now);
  const next = () => setPicked(null);
  const jump = (id: string) => { setSkipped((s) => s.filter((i) => i !== id)); setPicked(id); };
  return (
    <Panel id="questions" title={now ? `Question ${all.indexOf(now) + 1} of ${all.length}` : open.length ? "Questions that are still open" : "All questions are answered"}>
      {now && <One key={now.rule_id} audit={audit} x={now} report={r} At={At}
        done={() => { setSaved((s) => [...s, now.rule_id]); next(); changed(); }}
        skip={() => { setSkipped((s) => [...s, now.rule_id]); next(); }} />}
      {!now && open.length > 0 && <p className="mb-2">You chose “I don’t know” for these. Ask the right person, then come back and answer. The video is not ready until then.</p>}
      {later.length > 0 && <div className={now ? "mt-4 border-t border-line pt-3" : ""}>
        {now && <p className="text-sm font-medium">Still open, to ask someone:</p>}
        <ul className="text-sm" data-testid="later">{later.map((x) => (
          <li key={x.rule_id} className="flex flex-wrap items-center justify-between gap-2 border-t border-line py-2 first:border-t-0">
            <span className="min-w-0 flex-1">{askOf(x).ask} <span className="text-soft">Ask {askOf(x).who}.</span></span>
            <Button onClick={() => jump(x.rule_id)}>Answer it</Button></li>))}</ul></div>}
      {open.length > 1 && <details className="mt-4 border-t border-line pt-3 text-sm"><summary>See all {open.length} open questions</summary>
        <ol className="mt-2 space-y-1">{open.map((x) => <li key={x.rule_id}>
          <button type="button" className="text-left text-brand underline underline-offset-2" onClick={() => jump(x.rule_id)}>{all.indexOf(x) + 1}. {askOf(x).ask}</button></li>)}</ol></details>}
    </Panel>);
}

function Marked({ line, word }: { line: string; word: string }) {
  const at = line.toLowerCase().indexOf(word.toLowerCase());
  return at < 0 ? <>{line}</> : <>{line.slice(0, at)}<mark className="bg-mark">{line.slice(at, at + word.length)}</mark>{line.slice(at + word.length)}</>;
}

function One({ audit, x, report: r, At, done, skip }: { audit: string; x: Result; report: Report; At: Time; done: () => void; skip: () => void }) {
  const q = askOf(x), [picked, setPicked] = useState<"ok" | "also" | "bad" | null>(null);
  const answer = picked && (picked === "bad" ? "problem" : "no_problem");
  const [note, setNote] = useState(""), [name, setName] = useName(), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const spoken = r.timeline.filter((i) => i.source === "speech");
  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return setError("Write your name.");
    setBusy(true);
    setError("");
    const words = picked === "bad" ? q.bad : picked === "also" ? q.also_ok : q.ok;       // the words that were clicked are kept as the reason
    try {
      await send(`/audits/${audit}/reviews`, { rule_ids: [x.rule_id], answer, reason: note.trim() ? `${words}. ${note.trim()}` : words, person: name.trim() });
      done();
    } catch (p) { setError(wrong(p)); setBusy(false); }
  }
  const choice = (value: "ok" | "also" | "bad", text: string, then: string) => (
    <label className={`flex cursor-pointer gap-3 rounded-md border p-3 ${picked === value ? "border-brand bg-good-bg" : "border-[#8b958e] hover:bg-page"}`}>
      <input type="radio" name={`a-${x.rule_id}`} className="mt-1 size-4 shrink-0 accent-brand" checked={picked === value} onChange={() => setPicked(value)} />
      <span><span className="font-medium">{text}</span><span className="block text-sm text-soft">{then}</span></span></label>);
  return (
    <form onSubmit={save} data-rule={x.rule_id}>
      <p className="flex flex-wrap items-center gap-2 text-lg font-semibold">{q.ask} <Level of={x} /></p>
      <div className="mt-2 flex gap-3">
        {x.frame && <img src={media(audit, x.frame)} alt="The moment in the video" className="h-fit w-20 shrink-0 rounded" />}
        <div className="min-w-0">
          <p>{q.noticed} {x.start !== null && <At t={x.start} />}</p>
          {x.quote && x.line && x.line !== x.quote && x.proof_source !== "Music and sound" && <p className="text-soft">The full line: “<Marked line={x.line} word={x.quote} />”</p>}
          {q.help && <p className="text-soft">{q.help}</p>}
          {q.words.length > 0 && <p className="text-soft"><b>Listen and look for:</b> {q.words.join("; ")}</p>}
        </div>
      </div>
      {q.read_lines && (spoken.length > 0 ? <details className="mt-2 text-sm"><summary>Read what is said in the video ({spoken.length} lines)</summary>
        <ul className="mt-2 max-h-60 space-y-1 overflow-y-auto rounded-md bg-page p-3">{spoken.map((i) => <li key={i.id}><At t={i.start} /> {i.text}</li>)}</ul></details>
        : <p className="mt-2 text-sm text-soft">The tool has no spoken lines for this video. Please play it with sound.</p>)}
      <fieldset className="mt-3 space-y-2"><legend className="sr-only">Your answer</legend>
        {choice("ok", q.ok, "This check is cleared.")}
        {q.also_ok && choice("also", q.also_ok, "This check is cleared.")}
        {choice("bad", q.bad, "It goes to “Problems to fix”.")}
      </fieldset>
      {answer && <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <TextIn label="Your name" value={name} set={setName} />
        <TextIn label="Note (not needed)" value={note} set={setNote} /></div>}
      {error && <div className="mt-3"><Note kind="stop">{error}</Note></div>}
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <Button type="submit" look="main" busy={busy} disabled={!answer}>Save and go on</Button>
        <Button onClick={skip} disabled={busy}>I don’t know</Button>
        <span className="text-sm text-soft">If you don’t know, ask {q.who}. The question stays open.</span>
      </div>
      <details className="mt-3 text-sm text-soft"><summary>Why are we asking?</summary>
        <p className="mt-1"><b>Rule:</b> {x.rule || x.rule_id}</p>
        <p><b>What the tool says:</b> {x.reason}</p>
        <p className="break-words">{x.why} {!x.confirmed_rule && "Nobody has confirmed this rule yet. "}Source: {x.rule_source}</p></details>
    </form>);
}
