"use client";
/* eslint-disable @next/next/no-img-element */
import { Play } from "lucide-react";
import { useRef, useState } from "react";
import { type Area, type Audit, clock, media, type Report, type Result, send, subtitlesLink, type Watch, wrong } from "@/lib/api";
import { useName } from "@/lib/use";
import { Questions } from "./questions";
import { Review } from "./review";
import { Badge, Button, Level, Note, Panel, TextIn } from "./ui";

const AREA: [string, string][] = [["rules_safety", "Law, safety and rights"], ["product", "Product"], ["brief", "Brand and brief"], ["sound_picture", "Sound and picture"]];
const FIX: Record<string, string> = { caption: "Change the caption or post settings", edit: "Edit the video", voice_over: "Re-record or trim the words", reshoot: "Film this part again", ask_brand: "Ask the brand", person: "A person decides" };
const SOURCE: Record<string, string> = { speech: "Speech", screen: "Screen text", visual: "Pictures", sound: "Music and sound", caption: "Caption", gemini: "Google Gemini" };

export function ResultView({ audit, report: r, changed }: { audit: Audit; report: Report; changed: () => void }) {
  const film = useRef<HTMLVideoElement>(null);
  const gone = audit.video_deleted, [broken, setBroken] = useState(false);
  const go = (t: number | null) => {
    if (t === null || !film.current) return;
    film.current.currentTime = Math.max(0, t - 0.3);
    void film.current.play().catch(() => {});
    if (window.innerWidth < 1024) film.current.scrollIntoView({ behavior: "smooth", block: "start" });
  };
  const At = ({ t }: { t: number | null }) => t === null ? null : gone ? <span>{clock(t)}</span> : (
    <button type="button" onClick={() => go(t)} aria-label={`Play the video at ${clock(t)}`} className="inline-flex items-center gap-1 rounded border border-[#8b958e] bg-panel px-1.5 text-sm hover:bg-page">
      <Play aria-hidden className="size-3" />{clock(t)}</button>);
  // A plain function, not a component: then a half-written answer stays when another one is saved.
  const row = (x: Result) => {
    const answers = r.reviews.filter((v) => v.rule_id === x.rule_id), last = answers[answers.length - 1];
    return (
      <li key={x.rule_id} className="flex gap-3 border-t border-line py-3 first:border-t-0 first:pt-0" data-rule={x.rule_id}>
        {x.frame && !gone && <img src={media(audit.id, x.frame)} alt="Picture used as proof" className="h-fit w-16 shrink-0 rounded" />}
        <div className="min-w-0 flex-1">
          <p className="font-medium">{x.group === "must_fix" ? x.rule || x.rule_id : x.ask?.ask ?? (x.rule || x.rule_id)} <At t={x.start} /> {x.group === "must_fix" && <Level of={x} />}</p>
          {x.quote && <p>{x.proof_source}: <mark className="bg-mark">{x.quote}</mark>{x.line && x.line !== x.quote ? <span className="text-soft"> in “{x.line}”</span> : null}</p>}
          {x.group === "must_fix" && <p><b>What to do ({FIX[x.fix.kind] ?? x.fix.kind}):</b> {x.fix.do} {x.fix.done}</p>}
          {last && <p><b>{last.person} answered:</b> {said(x, last)}</p>}
          <Why x={x} />
          <Review key={last?.answer ?? "new"} audit={audit.id} rules={[x.rule_id]} ask={last || x.group === "quiet" ? x.ask : undefined} changed={changed} again={!!last} locked={gone} />
        </div>
      </li>);
  };
  const rows = (list: Result[]) => <ul>{list.map(row)}</ul>;
  const must = r.results.filter((x) => x.group === "must_fix"), waiting = r.results.filter((x) => x.group === "waiting");
  const good = r.results.filter((x) => x.group === "good" && !x.review);
  const mine = r.results.filter((x) => x.review), cleared = mine.filter((x) => x.group === "good"), toAnswer = r.results.filter((x) => x.review || x.group === "waiting");
  const size = Object.keys(FIX).reduce<Record<string, number>>((o, k) => ({ ...o, [k]: ["reshoot", "voice_over", "edit", "caption", "ask_brand", "person"].indexOf(k) }), {});
  must.sort((a, b) => AREA.findIndex((x) => x[0] === a.area) - AREA.findIndex((x) => x[0] === b.area) || size[a.fix.kind] - size[b.fix.kind] || (a.start ?? 0) - (b.start ?? 0));
  const quiet = (k: Result["quiet"]) => r.results.filter((x) => x.group === "quiet" && x.quiet === k);
  const better = (r.areas ?? []).filter((a) => a.state === "better");
  const d = r.decision, unknownBans = r.never_say.startsWith("Not provided");

  return (
    <div className="grid gap-4 lg:grid-cols-[260px_minmax(0,1fr)]">
      <aside className="lg:sticky lg:top-4 lg:self-start">
        {gone ? <Note>The video is not here any more. Reviews are closed.</Note>
          : <video ref={film} src={media(audit.id, r.input.video)} controls preload="metadata" onError={() => setBroken(true)} className="max-h-[70vh] w-full rounded-lg bg-black" aria-label="The checked video" />}
        {broken && !gone && <Note>The browser cannot play this video. You can still read the result.</Note>}
        <p className="mt-2 break-words text-sm text-soft">{r.input.original_name} · {clock(r.seconds)} · checked on {r.input.today}</p>
      </aside>
      <div className="min-w-0 space-y-4">
        <Panel>
          <p className="text-soft">{r.brand} · {r.brief ?? "no brief"} · {r.form.state}</p>
          <p className="mt-1 font-medium">Can it go live?</p>
          <h1 className="mb-2 mt-1" data-testid="decision" data-decision={d.decision}><Badge text={d.decision} show={headline(d)} big /></h1>
          <p>{meaning(d)}</p>
          {toAnswer.length > 0 && <div className="mt-3"><p role="status"><b>{mine.length} of {toAnswer.length}</b> questions answered</p>
            <div className="mt-1 h-2.5 overflow-hidden rounded-full bg-line" aria-hidden><div className="h-full bg-brand" style={{ width: `${(100 * mine.length) / toAnswer.length}%` }} /></div></div>}
          {better.length > 0 && <div className="mt-3"><p className="font-medium">What to improve</p>
            <ul className="list-disc pl-5">{better.flatMap((a) => a.points.slice(0, a.by ? 1 : undefined).map((p) => <li key={a.key + p.kind + p.start}><At t={p.start} /> {p.text}{p.by_ai && <span className="text-soft"> (AI&apos;s idea)</span>}</li>))}</ul></div>}
          <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2">
            {waiting.length > 0 && !gone && <a href="#questions" className="rounded-md bg-brand px-4 py-2 font-medium text-white no-underline hover:bg-brand-dark">{mine.length ? "Continue answering" : "Start answering"}</a>}
            {must.length > 0 && <a href="#fix">See what to fix ({must.length})</a>}
            {!!r.areas?.length && <a href="#improve">See all improvement areas</a>}
          </div>
          {unknownBans && <p className="mt-3 text-sm text-soft">The brand has not told us which words or topics are banned. Please ask the brand.</p>}
          <SignOff audit={audit} decision={d.decision} waiting={d.waiting} changed={changed} />
        </Panel>

        <Five report={r} />
        {waiting.length > 0 && !gone && <Questions audit={audit.id} report={r} all={toAnswer} At={At} changed={changed} />}
        {gone && waiting.length > 0 && <Panel title={`Questions without an answer (${waiting.length})`}><ul className="list-disc pl-5">{waiting.map((x) => <li key={x.rule_id}>{x.ask?.ask ?? x.rule}</li>)}</ul></Panel>}
        <Panel id="fix" title={`Problems to fix (${must.length})`}>{must.length ? rows(must) : <p>{waiting.length ? "No definite problem so far. A question that you answer can still add one." : "No problem to fix."}</p>}</Panel>
        {cleared.length > 0 && <Panel title={`Cleared by your answers (${cleared.length})`}><details><summary>Show them, or change an answer</summary><div className="mt-3">{rows(cleared)}</div></details></Panel>}
        {!!(r.photos.closest?.length || r.photos.logo_at?.length) && !gone && (
          <Panel title="Compare with the brand's photos"><p className="mb-2 text-soft">The tool only finds the closest pictures. It cannot say that it is the same product.</p>
            {r.photos.closest?.map((c) => <div key={c.photo} className="mb-3 flex flex-wrap items-end gap-3">
              <figure><img src={media(audit.id, c.photo)} alt={`Brand photo ${c.name}`} className="h-32 rounded" /><figcaption className="text-sm">Brand photo</figcaption></figure>
              {c.moments.map((m) => <figure key={m.frame}><img src={media(audit.id, m.frame)} alt={`Video at ${clock(m.time)}`} className="h-32 rounded" /><figcaption><At t={m.time} /></figcaption></figure>)}</div>)}
            {!!r.photos.logo_at?.length && <p>The logo seems to be at {r.photos.logo_at.map((m) => <span key={m.frame}><At t={m.time} /> </span>)}</p>}</Panel>)}
        {r.areas?.length ? <Improve areas={r.areas} at={(t) => <At t={t} />} /> : (
  <Panel title={`Ideas (${r.tips.length})`}><p className="mb-2 text-soft">Ideas never change the decision. {r.parts_note}</p>
            <ul>{r.parts.map((p) => <li key={p.key} className="border-t border-line py-2 first:border-t-0"><b>{p.title}</b> <At t={p.start} /> to {clock(p.end)}
              {r.tips.filter((t) => t.part === p.key).map((t, n) => <p key={n}>{t.text}{t.by_ai && <span className="text-soft"> (AI&apos;s idea; it is not in the message)</span>}</p>)}
              {!r.tips.some((t) => t.part === p.key) && <span className="text-soft">: no idea from the tool</span>}</li>)}</ul></Panel>)}
        {quiet("reminder").length > 0 && <Panel title="Before posting"><p className="mb-2 text-soft">A video cannot show these. Check them when you post.</p>
          <ul className="list-disc pl-5">{quiet("reminder").map((x) => <li key={x.rule_id}>{x.ask?.note || x.rule}</li>)}</ul></Panel>}
        {quiet("note").length > 0 && <Panel title="Good to know"><p className="mb-2 text-soft">The tool found these. They look normal, so it does not ask. You can still mark one as a problem.</p>
          {rows(quiet("note"))}</Panel>}
        {r.good.length > 0 && <Panel title="What is good"><ul className="list-disc pl-5">{r.good.map((g) => <li key={g}>{g}</li>)}</ul></Panel>}
        <Message audit={audit} report={r} gone={gone} />
        <h2 className="pt-4">Details</h2>
        <Panel title="All checks in numbers">
          <p className="mb-2 text-sm">{d.checks_done} of {d.checks_total} checks are finished.</p>
          <table className="w-full text-left text-sm"><thead className="text-soft"><tr><th className="py-1 font-medium">Area</th><th className="font-medium">To fix</th><th className="font-medium">Questions</th><th className="font-medium">Not asked</th><th className="font-medium">Fine</th></tr></thead>
            <tbody>{AREA.map(([key, name]) => {
              const some = r.results.filter((x) => x.area === key), n = (g: string) => some.filter((x) => x.group === g).length;
              return some.length > 0 && <tr key={key} className="border-t border-line"><td className="py-1">{name}</td><td>{n("must_fix")}</td><td>{n("waiting")}</td><td>{n("quiet")}</td><td>{n("good")}</td></tr>;
            })}</tbody></table>
          {!unknownBans && <p className="mt-3 text-sm"><b>Words the brand has banned:</b> {r.never_say}</p>}
        </Panel>
        {r.proof_files.length > 0 && !gone && <Panel title={`Proof files (${r.proof_files.length})`}><p className="text-soft">The tool did not read them. Open and check each file.</p><ul>{r.proof_files.map((p) => <li key={p}><a href={media(audit.id, p)}>{p.replace("proof/", "")}</a></li>)}</ul></Panel>}
        {r.differences.length > 0 && <Panel title={`Words that may be misheard (${r.differences.length})`}><p className="mb-2 text-soft">The tool may have misheard, or the subtitle may be wrong. Please listen.</p>
          <ul className="space-y-1">{r.differences.map((x, n) => <li key={n}><At t={x.start} /> heard “{x.heard}”{x.shown && <>, on screen “{x.shown}”</>}{x.gemini && <>, Gemini heard “{x.gemini}”</>}</li>)}</ul></Panel>}
        {quiet("nothing_found").length > 0 && <Panel title={`Checked, nothing found (${quiet("nothing_found").length})`}><p className="text-soft">The tool searched for these and found nothing. It can miss something, so watch the whole video before you sign off.</p>
          <details className="mt-2"><summary>Show them, or mark one as a problem</summary><div className="mt-3">{rows(quiet("nothing_found"))}</div></details></Panel>}
        {quiet("not_read").length > 0 && <Panel title={`Nothing found, but not all words were read (${quiet("not_read").length})`}><p className="text-soft">The “Please listen” question covers these.</p>
          <details className="mt-2"><summary>Show them, or mark one as a problem</summary><div className="mt-3">{rows(quiet("not_read"))}</div></details></Panel>}
        {good.length > 0 && <Panel title={`Checked by the tool and fine (${good.length})`}><details><summary>Show them</summary><div className="mt-3">{rows(good)}</div></details></Panel>}
        {r.questions.length > 0 && <Panel title={`Missing brand information (${r.questions.length})`}><p className="mb-2 text-soft">Ask the brand once. The answers help every later video. Write them on the Brands page.</p><ul className="list-disc pl-5">{r.questions.map((q) => <li key={q.id}>{q.question} <span className="text-soft">{q.why}</span></li>)}</ul></Panel>}
        {r.watch && <Gemini watch={r.watch} at={(t) => <At t={t} />} />}
        <Panel title="What the tool read">
          <table className="w-full text-left text-sm"><tbody>{r.coverage.map((c) => <tr key={c.source} className="border-t border-line align-top first:border-t-0"><th className="py-1.5 pr-3 font-medium">{SOURCE[c.source]}</th><td className="py-1.5 pr-3">{c.label}</td><td className="py-1.5 text-soft">{c.note}</td></tr>)}</tbody></table>
          <details className="mt-3"><summary>Every line ({r.timeline.length})</summary><ul className="mt-2 max-h-96 space-y-1 overflow-y-auto text-sm">{r.timeline.map((i) => <li key={i.id}><At t={i.start} /> <span className="text-soft">{SOURCE[i.source]}:</span> {i.text}</li>)}</ul></details>
          {r.logo_text.length > 0 && <details className="mt-2"><summary>Small text that stays in one place, such as a logo ({r.logo_text.length})</summary><ul className="mt-2 max-h-60 overflow-y-auto text-sm">{r.logo_text.map((i) => <li key={i.id}><At t={i.start} /> {i.text}</li>)}</ul></details>}
        </Panel>
      </div>
    </div>
  );
}

const many = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;

/** The engine's decision in plain words. The decision itself is never changed here. */
function headline(d: Report["decision"]): string {
  if (d.decision === "Needs a person") return d.waiting ? `Not yet: ${many(d.waiting, "thing")} to confirm` : "Not yet: a person must check it";
  if (d.decision === "Changes needed") return `Not yet: ${many(d.must_fix, "problem")} to fix`;
  return d.decision === "Ready for your sign-off" ? "Yes, after your sign-off" : d.decision === "Do not publish" ? "No, do not publish" : d.decision;
}
function meaning(d: Report["decision"]): string {
  const left = d.waiting ? ` ${many(d.waiting, "question")} ${d.waiting === 1 ? "is" : "are"} still open.` : "";
  if (d.decision === "Needs a person") return "The tool found no definite problem. It could not decide a few things alone, so please answer the questions below.";
  if (d.decision === "Changes needed") return d.waiting ? `First answer the open questions (${d.waiting}). Then send the creator the list of changes.` : "Send the creator the list of changes. Then check the new video.";
  if (d.decision === "Do not publish") return `This video has a problem that an edit cannot solve.${left}`;
  return `No problem is open. Watch the whole video with sound, then sign off.${left}`;
}

/** An answer from the question box already starts with the words that were clicked. */
const said = (x: Result, v: Report["reviews"][number]) => [x.ask?.ok, x.ask?.bad].some((w) => w && v.reason.startsWith(w)) ? v.reason : `${v.answer === "problem" ? "Yes, a problem" : "No problem"}. ${v.reason}`;

/** The rule and its source, for a reader who wants to know more. */
function Why({ x }: { x: Result }) {
  return (
    <details className="mt-1 text-sm text-soft"><summary>Why?</summary>
      <p className="mt-1"><b>Rule:</b> {x.rule || x.rule_id}</p><p><b>What the tool says:</b> {x.reason}</p>
      <p className="break-words">{x.why} {!x.confirmed_rule && "Nobody has confirmed this rule yet. "}Source: {x.rule_source}</p>
    </details>);
}

/** Compliance and quality are shown apart, so that good quality can never hide a serious problem. States, not scores. */
function Five({ report: r }: { report: Report }) {
  const checks = (area: string): [string, string] => {
    const some = r.results.filter((x) => x.area === area), n = (g: string) => some.filter((x) => x.group === g).length;
    if (n("must_fix")) return ["Changes needed", many(n("must_fix"), "problem") + " to fix"];
    if (n("waiting")) return ["Needs a person", `${n("waiting")} to confirm`];
    if (some.some((x) => x.quiet === "not_read")) return ["Could not tell", "Not all words were read"];
    return some.length ? ["Good", "No problem found"] : ["Could not tell", "Nothing to compare with"];
  };
  const ideas = (keys: string[]): [string, string] => {
    const some = (r.areas ?? []).filter((a) => keys.includes(a.key)), n = (s: Area["state"]) => some.filter((a) => a.state === s).length;
    if (!some.length) return ["Could not tell", "Not measured"];
    const unsure = n("unknown") ? `, ${n("unknown")} could not be told` : "";
    return n("better") ? ["Can be better", `${n("better")} of ${some.length} can be better${unsure}`] : n("good") ? ["Good", `${n("good")} of ${some.length} good${unsure}`] : ["Could not tell", "Could not be told"];
  };
  const list: [string, string, [string, string]][] = [
    ["Compliance", "Law, ad label, claims and music", checks("rules_safety")], ["Brand and campaign", "Brand rules, brief and other brands", checks("brief")], ["Product accuracy", "What is said and shown about the product", checks("product")],
    ["Content quality", "Name, picture, sound and screen text", ideas(["message", "picture", "sound", "text"])], ["Creative quality", "First seconds, pace, ending, story and audience", ideas(["hook", "pace", "ending", "story", "audience"])]];
  return (
    <Panel title="The five areas"><ul>{list.map(([name, what, [state, text]]) => (
      <li key={name} className="flex flex-wrap items-center justify-between gap-2 border-t border-line py-2 first:border-t-0"><span><b>{name}</b><span className="block text-sm text-soft">{what}</span></span><Badge text={state} show={text} /></li>))}</ul>
      <p className="mt-2 text-sm text-soft">The first three decide if the video can go live. The last two are only ideas. Story and audience are AI’s ideas. The tool cannot tell if the creator is honest.</p></Panel>);
}

/** The second reader. It shows where our tools and Gemini agree, and what is still open. */
function Gemini({ watch: w, at }: { watch: Watch; at: (t: number | null) => React.ReactNode }) {
  return (
    <Panel title="What Gemini saw" id="gemini">
      <p className="mb-2 text-soft">{w.note}</p>
      {w.message && <p className="mb-2"><b>Main message:</b> {w.message} <span className="text-sm text-soft">(AI&apos;s idea)</span></p>}
      {!!w.compared?.length && <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr><th className="pr-3">What</th><th className="pr-3">Our tools</th><th className="pr-3">Gemini</th><th>Result</th></tr></thead>
        <tbody>{w.compared.map((c, n) => <tr key={n} className="border-t border-line align-top"><td className="py-1.5 pr-3">{c.what} {at(c.start)}</td><td className="py-1.5 pr-3">{c.ours}</td><td className="py-1.5 pr-3">{c.gemini}</td><td className="py-1.5">{c.result}</td></tr>)}</tbody></table></div>}
      {!!w.sections?.length && <details className="mt-3"><summary>The video, part by part ({w.sections.length})</summary><ul className="mt-2 space-y-1 text-sm">{w.sections.map((s, n) => <li key={n}>{at(s.start)} <b>{s.purpose}:</b> {s.what}</li>)}</ul></details>}
      {!!w.products?.length && <details className="mt-2"><summary>Product moments ({w.products.length})</summary><ul className="mt-2 space-y-1 text-sm">{w.products.map((p, n) => <li key={n}>{at(p.start)} {p.what}</li>)}</ul></details>}
    </Panel>);
}

const STATE = { better: "Can be better", good: "Good", unknown: "Could not tell" };

/** Where, what to do, why, and how the creator knows that it is done. Never a score. */
function Improve({ areas, at }: { areas: Area[]; at: (t: number | null) => React.ReactNode }) {
  const count = (s: Area["state"]) => areas.filter((a) => a.state === s).length;
  return (
    <Panel title="Improvement areas" id="improve">
      <p className="mb-3 text-soft"><b className="text-ink">{count("better")} of {areas.length}</b> areas can be better, {count("good")} are good, and {count("unknown")} could not be told. These are ideas. They never change the decision.</p>
      <ul>{areas.map((a) => (
        <li key={a.key} data-area={a.key} className="border-t border-line py-3 first:border-t-0 first:pt-0">
          <p className="flex flex-wrap items-center gap-2"><b>{a.title}</b><Badge text={STATE[a.state]} /></p>
          {!!a.checks?.length && <><p><b>{a.checks.filter((c) => c.state === "found").length} of {a.checks.length} points found</b> <span className="text-sm text-soft">AI&apos;s idea, from {a.by}. It can be wrong.</span></p>
            <ul className="mt-1 space-y-1">{a.checks.map((c) => (
              <li key={c.key} className="flex gap-2"><span className={`w-20 shrink-0 text-sm font-medium ${c.state === "found" ? "text-good" : c.state === "missing" ? "text-wait" : "text-soft"}`}>{c.state === "found" ? "✓ Yes" : c.state === "missing" ? "✗ Not found" : "? Not sure"}</span>
                <span>{c.name}{c.quote && <span className="block text-sm text-soft">{at(c.start)} “{c.quote}”{!c.read && " (AI’s own words, not checked)"}</span>}</span></li>))}</ul></>}
          {a.note && <p className="text-soft">{a.note}</p>}
          {a.points.map((p) => (
            <div key={p.kind + p.start} className="mt-2 rounded-md bg-page p-3">
              <p>{at(p.start)} <b>What to do:</b> {p.text}</p>
              <p><b>Why:</b> {p.why}</p>
              <p><b>Done when:</b> {p.done}</p>
              {p.by_ai && <p className="text-sm text-soft">This is AI&apos;s idea. It is not in the message for the creator.</p>}
            </div>))}
        </li>))}</ul>
    </Panel>);
}

function SignOff({ audit, decision, waiting, changed }: { audit: Audit; decision: string; waiting: number; changed: () => void }) {
  const [name, setName] = useName(), [error, setError] = useState(""), [busy, setBusy] = useState(false), [watched, setWatched] = useState(false);
  const signed = audit.decision?.signed_by;
  if (signed) return <div className="mt-3"><Note kind="good">Signed off by {signed}.</Note></div>;
  if (audit.recheck_needed.length) return null;
  if (decision !== "Ready for your sign-off") return <p className="mt-3 text-sm text-soft">You can sign off when {waiting ? "the questions are answered" : "the problems are solved"}.</p>;
  async function sign(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return setError("Write your name.");
    if (!watched) return setError("Watch the whole video with sound, then tick the box.");
    setBusy(true);
    setError("");
    try { await send(`/audits/${audit.id}/sign-off`, { person: name.trim(), watched }); changed(); } catch (p) { setError(wrong(p)); }
    setBusy(false);
  }
  return (
    <form onSubmit={sign} className="mt-3 flex flex-wrap items-end gap-3 rounded-md bg-good-bg p-3">
      <label className="flex w-full items-start gap-2"><input type="checkbox" className="mt-1 size-4 accent-brand" checked={watched} onChange={(e) => setWatched(e.target.checked)} /> I watched the whole video with sound, and nothing else is wrong.</label>
      <div className="min-w-56"><TextIn label="Your name" value={name} set={setName} /></div>
      <Button type="submit" look="main" busy={busy}>Sign off this video</Button>
      <p className="w-full text-sm">Your name is saved, but there is no login yet. It does not prove who signed.</p>
      {error && <Note kind="stop">{error}</Note>}
    </form>);
}

function Message({ audit, report: r, gone }: { audit: Audit; report: Report; gone: boolean }) {
  const [copied, setCopied] = useState("");
  const copy = () => navigator.clipboard.writeText(r.message).then(() => setCopied("Copied."), () => setCopied("Copying did not work. Select the text and press Ctrl+C."));
  return (
    <Panel title="Message for the creator" aside={r.decision.waiting ? <Badge text="Needs a person" /> : undefined}>
      {r.decision.waiting > 0 && <p className="mb-2"><b>Do not send it yet.</b> First answer the {r.decision.waiting === 1 ? "open question" : `${r.decision.waiting} open questions`}.</p>}
      <pre className="whitespace-pre-wrap rounded-md border border-line bg-page p-3 font-sans">{r.message}</pre>
      <div className="mt-2 flex flex-wrap items-center gap-3"><Button onClick={copy}>Copy the message</Button><span role="status" className="text-sm">{copied}</span>
        {!r.sentences_approved && <span className="text-sm text-soft">Nobody has approved these ready-made sentences yet.</span>}</div>
      {r.subtitles.file && !gone && <p className="mt-3"><a href={subtitlesLink(audit.id)} download>Download the subtitle file</a> ({r.subtitles.lines} subtitles). {r.subtitles.check ? `${r.subtitles.check} spoken lines are marked [CHECK]; correct them first.` : ""} Read all of it before you use it.</p>}
    </Panel>);
}
