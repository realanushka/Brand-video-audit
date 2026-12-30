"use client";
/* eslint-disable @next/next/no-img-element */
import { Play } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMemo, useRef, useState } from "react";
import { Review } from "@/components/review";
import { Badge, Note, Panel } from "@/components/ui";
import { type Change, clock, type Compare, type DraftSide, media, type Side } from "@/lib/api";
import { useLoad } from "@/lib/use";
import { markWords, type Shown } from "@/lib/words";

const SOURCE: Record<string, string> = { speech: "Speech", screen: "Screen text", visual: "Pictures", sound: "Music and sound", caption: "Caption" };
const GROUPS: [Change["status"], string, string][] = [
  ["still_open", "Still open", "The problem or question of the last draft is still there."],
  ["new", "New", "These were not a problem in the last draft."],
  ["cannot_check", "Cannot check", "The tool has no proof. Look at both videos, then answer."],
  ["fixed", "Fixed", "There is proof for each of these. For claims, codes, labels and safety, still look at both videos."],
];
/** Nothing was found in the last draft; it was only a question for a person. */
const onlyQuestion = (x: Change) => x.status === "cannot_check" && x.old.state === "waiting" && !x.old.quote && x.old.result !== "not_met";
/** Confirmed problems first, then things that were found, then the rest. */
const weight = (x: Change) => (x.old.state === "proven" ? 0 : x.old.quote ? 1 : 2);

export default function ComparePage() {
  const id = String(useParams().id), load = useLoad<Compare>(`/audits/${encodeURIComponent(id)}/compare`);
  if (!load.data) return load.error ? <Note kind="stop">{load.error}</Note> : <p className="text-soft">Comparing the two drafts…</p>;
  return <>{load.error && <Note kind="stop">{load.error}</Note>}<View c={load.data} changed={load.reload} /></>;
}

function View({ c, changed }: { c: Compare; changed: () => void }) {
  const oldFilm = useRef<HTMLVideoElement>(null), newFilm = useRef<HTMLVideoElement>(null), [said, setSaid] = useState("");
  function play(which: "old" | "new", t: number) {
    const [film, other] = which === "old" ? [oldFilm.current, newFilm.current] : [newFilm.current, oldFilm.current];
    other?.pause();
    if (!film) return;
    film.currentTime = Math.max(0, t - 0.3);
    void film.play().catch(() => {});
    film.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
  const at = (which: "old" | "new", t?: number | null) => t == null ? null : c[which].video_deleted ? <span>{clock(t)}</span> : (
    <button type="button" onClick={() => play(which, t)} aria-label={`Play draft ${c[which].number} at ${clock(t)}`} className="inline-flex items-center gap-1 rounded border border-[#8b958e] bg-panel px-1.5 text-sm hover:bg-page"><Play aria-hidden className="size-3" />{clock(t)}</button>);
  const side = (which: "old" | "new", s: Side, place?: Change["place"]) => (
    <div className="min-w-0 rounded-md bg-page p-2">
      <p className="text-sm font-medium">Draft {c[which].number} {at(which, s.start ?? place?.start)}</p>
      {s.frame && !c[which].video_deleted && <img src={media(c[which].id, s.frame)} alt={`Proof in draft ${c[which].number}`} className="float-right ml-2 w-12 rounded" />}
      {s.quote ? <p className="break-words">{SOURCE[s.source ?? ""]}: <mark className="bg-mark">{s.quote}</mark>{s.line && s.line !== s.quote && <span className="text-soft"> in “{s.line}”</span>}</p>
        : place?.line ? <p className="break-words">The nearest line: “{place.line}”</p> : <p className="text-soft">{which === "old" && !s.reason ? "Not found in this draft." : s.reason || "Nothing was found."}</p>}
    </div>);
  // A plain function, not a component: then a half-written answer stays when another one is saved.
  const row = (x: Change) => (
    <li key={x.rule_id} data-rule={x.rule_id} className="border-t border-line py-3 first:border-t-0 first:pt-0">
      <p className="font-medium">{x.rule || x.rule_id}</p>
      <p>{x.reason}</p>
      <div className="mt-2 grid gap-2 sm:grid-cols-2">{side("old", x.old)}{side("new", x.new, x.place)}</div>
      {x.new.reason !== undefined && <Review key={x.new.review ?? "new"} audit={c.new.id} rules={[x.rule_id]} again={!!x.new.review || x.status === "fixed"} locked={c.new.video_deleted} changed={() => { setSaid("Your answer is saved."); changed(); }} />}
    </li>);
  const questions = c.links.filter(onlyQuestion), problems = c.links.filter((x) => !onlyQuestion(x));
  const film = (which: "old" | "new") => (
    <figure className="min-w-0">
      {c[which].video_deleted ? <Note>This video was deleted.</Note>
        : <video ref={which === "old" ? oldFilm : newFilm} src={media(c[which].id, c[which].video)} controls preload="metadata" className="max-h-[35vh] w-full rounded-lg bg-black" aria-label={`Draft ${c[which].number}`} />}
      <figcaption className="mt-1 break-words text-sm"><b>Draft {c[which].number}</b> · {c[which].name} · {clock(c[which].seconds)} · <Link href={`/audit/${c[which].id}`}>open the full result</Link></figcaption>
    </figure>);

  return (
    <div className="space-y-4">
      <h1>What changed: draft {c.old.number} and draft {c.new.number}</h1>
      <Panel>
        <ul className="flex flex-wrap gap-3" data-testid="counts">{GROUPS.map(([key, name]) => <li key={key} className="flex items-center gap-2"><b className="text-2xl">{key === "cannot_check" ? c.counts[key] - questions.length : c.counts[key]}</b><Badge text={name} /></li>)}</ul>
        {questions.length > 0 && <p className="mt-2 text-soft">And {questions.length} open {questions.length === 1 ? "question" : "questions"} that a person must answer. They were open in draft {c.old.number} too.</p>}
        <p className="mt-3">Decision for draft {c.new.number}: <Badge text={c.new.decision} /></p>
        <p className="mt-1 text-sm text-soft">This page does not make the decision. “All fixed” does not mean that the video is ready.</p>
        <p role="status" className="text-sm">{said}</p>
      </Panel>
      {c.same_video && <Note><b>The two videos look and sound the same.</b> Did the creator send the old file again?</Note>}
      <div className="z-10 grid grid-cols-2 gap-3 rounded-lg border border-line bg-panel p-3 lg:sticky lg:top-2">{film("old")}{film("new")}</div>
      {GROUPS.map(([key, name, what]) => {
        const some = problems.filter((x) => x.status === key).sort((a, b) => weight(a) - weight(b));
        return <Panel key={key} title={`${name} (${some.length})`}>{some.length ? <><p className="mb-3 text-soft">{what}</p><ul>{some.map(row)}</ul></> : <p>Nothing here.</p>}</Panel>;
      })}
      {questions.length > 0 && <Panel title={`Questions for a person (${questions.length})`}><details><summary>Nothing was found in draft {c.old.number}, but the tool was not sure. Show them</summary><ul className="mt-3">{questions.map(row)}</ul></details></Panel>}
      {c.answered.length > 0 && <Panel title={`Answered questions (${c.answered.length})`}><details><summary>They were open in draft {c.old.number}, and are fine now. They were never a confirmed problem</summary><ul className="mt-3 list-disc pl-5">{c.answered.map((x) => <li key={x.rule_id}>{x.rule || x.rule_id}</li>)}</ul></details></Panel>}
      <Words old={c.old} now={c.new} at={at} />
    </div>
  );
}

function Words({ old, now, at }: { old: DraftSide; now: DraftSide; at: (which: "old" | "new", t?: number | null) => React.ReactNode }) {
  const [all, setAll] = useState(false);
  const parts = useMemo(() => ["speech", "screen", "caption"].map((s) => ({ source: s, sides: markWords(old.lines.filter((l) => l.source === s), now.lines.filter((l) => l.source === s)) })), [old, now]);
  const list = (which: "old" | "new", lines: Shown[], number: number) => {
    const some = lines.filter((l) => all || l.changed || l.moved), Mark = which === "old" ? "del" : "ins";
    return (
      <div className="min-w-0"><p className="mb-1 text-sm font-medium">Draft {number}</p>
        {some.length === 0 ? <p className="text-sm text-soft">{lines.length ? "No changed words." : "Nothing was read."}</p> : (
          <ul className="max-h-96 space-y-1.5 overflow-y-auto">{some.map((l) => <li key={l.id} className="break-words">{at(which, l.start)} {l.pieces.map((p, n) => p.changed ? <Mark key={n} className={which === "old" ? "bg-stop-bg text-stop" : "bg-good-bg font-medium text-good"}>{p.text}</Mark> : <span key={n}>{p.text}</span>)}
            {l.moved && <span className="text-sm text-soft"> (same words, other place)</span>}</li>)}</ul>)}
      </div>);
  };
  return (
    <Panel title="Changed words" aside={<label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={all} onChange={(e) => setAll(e.target.checked)} />Show all lines</label>}>
      <p className="mb-3 text-soft"><del className="bg-stop-bg text-stop">Crossed out</del> = only in draft {old.number}. <ins className="bg-good-bg text-good">Underlined</ins> = only in draft {now.number}. A small difference can also be a reading mistake of the tool.</p>
      {parts.filter((p) => p.sides[0].length || p.sides[1].length).map((p) => (
        <section key={p.source} className="border-t border-line py-3"><h3 className="mb-2 font-semibold">{SOURCE[p.source]}</h3>
          <div className="grid gap-4 sm:grid-cols-2">{list("old", p.sides[0], old.number)}{list("new", p.sides[1], now.number)}</div></section>))}
    </Panel>);
}
