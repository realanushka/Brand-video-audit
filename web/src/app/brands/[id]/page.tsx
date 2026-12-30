"use client";
import { useParams } from "next/navigation";
import { useState } from "react";
import { Button, Choose, FileIn, Note, Panel, TextIn } from "@/components/ui";
import { type Brand, call, type Draft, type Fact, type Question, send, wrong } from "@/lib/api";
import { useLoad, useName } from "@/lib/use";

type Saved = { audits_to_check_again?: number };
const list = (t: string) => t.split("\n").map((x) => x.trim()).filter(Boolean);
const plain = (v: unknown) => Array.isArray(v) && v.every((x) => typeof x === "string");
const show = (f: Fact): string => f.state !== "provided" ? { not_provided: "Not provided. Ask the brand.", confirmed_none: "None (confirmed)", not_applicable: "Does not apply" }[f.state] ?? f.state
  : plain(f.value) ? (f.value as string[]).join("; ") : typeof f.value === "string" ? f.value : JSON.stringify(f.value, null, 1);
const TRUST: Record<string, string> = { client: "from the client", person: "from a person", auto: "automatic, not confirmed" };
const KIND: [string, string][] = [["product_photo", "Product photo"], ["logo", "Logo"], ["brand_document", "Brand document"], ["claim_proof", "Proof for a claim"], ["music_licence", "Music licence"]];

export default function BrandPage() {
  const id = String(useParams().id), brand = useLoad<Brand>(`/brands/${encodeURIComponent(id)}`), b = brand.data;
  const [said, setSaid] = useState("");
  const done = (text: string) => (x: Saved) => { setSaid(`${text}${x.audits_to_check_again ? ` ${x.audits_to_check_again} old audit(s) are now marked “Re-check needed”.` : ""}`); brand.reload(); };
  if (!b) return brand.error ? <Note kind="stop">{brand.error}</Note> : <p className="text-soft">Loading…</p>;
  const open = b.questions.filter((q) => !q.answer), answered = b.questions.filter((q) => q.answer);
  return (
    <div className="space-y-4">
      <h1>{b.name}</h1>
      {brand.error && <Note kind="stop">{brand.error}</Note>}
      {said && <Note kind="good">{said}</Note>}
      <Panel title="Never say"><p className="mb-3">{b.never_say}</p><NeverSay brand={b} done={done("The words are saved. The next audit searches for them.")} /></Panel>
      <Panel title={`Questions for the brand (${open.length} open)`}>
        <ul className="divide-y divide-line">{open.map((q) => <Ask key={q.id} brand={id} q={q} done={done("The answer is saved. If it changes a fact, change the fact too.")} />)}</ul>
        {answered.length > 0 && <details className="mt-3"><summary>Answered ({answered.length})</summary><ul className="mt-2 space-y-2">{answered.map((q) => <li key={q.id}>{q.question}<br /><b>{q.answered_by}:</b> {q.answer}</li>)}</ul></details>}
      </Panel>
      <Panel title={`Files (${b.files.length})`}>
        {b.files.length > 0 && <ul className="mb-4 list-disc pl-5">{b.files.map((f) => <li key={f.id}>{f.original_name} <span className="text-soft">{KIND.find((k) => k[0] === f.kind)?.[1] ?? f.kind}{f.product ? `, ${f.product}` : ""}{f.valid_until ? `, until ${f.valid_until}` : ""}</span></li>)}</ul>}
        <AddFile brand={id} done={done("The file is saved.")} />
      </Panel>
      <Panel title={`Facts (${b.facts.length})`}><ul className="divide-y divide-line">{b.facts.map((f) => <FactRow key={f.key + f.product} brand={id} f={f} done={done("The fact is saved as a new version.")} />)}</ul></Panel>
      <Panel title={`Rules (${b.rules.length})`}><ul className="divide-y divide-line">{b.rules.map((r) => <li key={r.id} className="py-2">{r.text || r.id}{r.words.length > 0 && <span className="text-soft"> Words: {r.words.slice(0, 12).join(", ")}{r.words.length > 12 ? "…" : ""}</span>}
        <br /><span className="text-sm text-soft">{r.needs_person ? "A person decides." : "Code can check it."} {r.status === "confirmed" ? "Confirmed." : "Nobody has confirmed it."} Source: {r.source}</span></li>)}</ul></Panel>
    </div>);
}

function useSave<T>(done: (x: T) => void) {
  const [busy, setBusy] = useState(false), [error, setError] = useState("");
  const save = async (work: () => Promise<T>) => {
    setBusy(true);
    setError("");
    try { done(await work()); return true; } catch (e) { setError(wrong(e)); return false; } finally { setBusy(false); }
  };
  return { busy, error, setError, save };
}

function NeverSay({ brand, done }: { brand: Brand; done: (x: Saved) => void }) {
  const [open, setOpen] = useState(false), [words, setWords] = useState(""), [source, setSource] = useState(""), [sure, setSure] = useState(false), [name, setName] = useName();
  const s = useSave(done);
  if (!open) return <Button onClick={() => setOpen(true)}>Add never-say words</Button>;
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    const all = list(words);
    if (!all.length || !source.trim() || !name.trim()) return s.setError("Fill in the words, where they come from, and your name.");
    const old = brand.facts.find((f) => f.key === "never_say" && f.product === "all"), before = old?.state === "provided" ? (plain(old.value) ? (old.value as string[]) : [String(old.value)]) : [];
    const ok = await s.save(async () => {
      await send(`/brands/${brand.id}/rules`, { id: `${brand.id}-never-${Date.now().toString(36)}`, area: "rules_safety", check: "banned_word", ban_type: "word", text: `Never say: ${all.join(", ")}`, words: all, brand: brand.id, source: source.trim(), status: sure ? "confirmed" : "unconfirmed", approved_by: sure ? name.trim() : null, fix_type: "voice_over" });
      return send<Saved>(`/brands/${brand.id}/facts`, { key: "never_say", value: [...new Set([...before, ...all])], trust: sure ? "client" : "person", source: source.trim(), person: name.trim() });
    });
    if (ok) { setOpen(false); setWords(""); setSure(false); }
  }
  return (
    <form onSubmit={submit} className="space-y-3">
      <TextIn label="Words or phrases, one on each line" hint="The tool searches for exactly these words in the speech, screen text and caption." rows={4} value={words} set={setWords} />
      <div className="grid gap-3 sm:grid-cols-2"><TextIn label="Where does the list come from?" placeholder="Email from the brand, 24 December" value={source} set={setSource} /><TextIn label="Your name" value={name} set={setName} /></div>
      <label className="flex gap-2"><input type="checkbox" checked={sure} onChange={(e) => setSure(e.target.checked)} /> The brand confirmed this list. Without this, every hit waits for a person.</label>
      {s.error && <Note kind="stop">{s.error}</Note>}
      <div className="flex gap-2"><Button type="submit" look="main" busy={s.busy}>Save the words</Button><Button onClick={() => setOpen(false)}>Cancel</Button></div>
    </form>);
}

function Ask({ brand, q, done }: { brand: string; q: Question; done: (x: Saved) => void }) {
  const [open, setOpen] = useState(false), [text, setText] = useState(""), [name, setName] = useName(), s = useSave(done);
  return (
    <li className="py-3"><p className="font-medium">{q.question}</p><p className="text-sm text-soft">{q.why}</p>
      {!open ? <Button className="mt-2" onClick={() => setOpen(true)}>Write the answer</Button> : (
        <form className="mt-2 space-y-3" onSubmit={(e) => { e.preventDefault(); if (!text.trim() || !name.trim()) return s.setError("Write the answer and your name."); void s.save(() => send<Saved>(`/brands/${brand}/questions/${q.id}/answer`, { answer: text.trim(), person: name.trim() })); }}>
          <div className="grid gap-3 sm:grid-cols-2"><TextIn label="The brand's answer" value={text} set={setText} autoFocus /><TextIn label="Your name" value={name} set={setName} /></div>
          {s.error && <Note kind="stop">{s.error}</Note>}
          <div className="flex gap-2"><Button type="submit" look="main" busy={s.busy}>Save the answer</Button><Button onClick={() => setOpen(false)}>Cancel</Button></div>
        </form>)}
    </li>);
}

function FactRow({ brand, f, done }: { brand: string; f: Fact; done: (x: Saved) => void }) {
  const kind = plain(f.value) ? "list" : f.value == null || typeof f.value === "string" ? "text" : "data";
  const [open, setOpen] = useState(false), [state, setState] = useState(f.state), [asList, setAsList] = useState(kind === "list" ? "list" : "text"), [source, setSource] = useState(""), [trust, setTrust] = useState("client"), [name, setName] = useName();
  const [text, setText] = useState(kind === "list" ? (f.value as string[]).join("\n") : kind === "text" ? String(f.value ?? "") : JSON.stringify(f.value, null, 2));
  const s = useSave(done);
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!source.trim() || !name.trim()) return s.setError("Write where the new value comes from, and your name.");
    let value: unknown = null;
    if (state === "provided") {
      if (kind === "data") { try { value = JSON.parse(text); } catch { return s.setError("The brackets, quotes or commas are not right. Please correct them."); } } else value = asList === "list" ? list(text) : text.trim();
    }
    if (await s.save(() => send<Saved>(`/brands/${brand}/facts`, { key: f.key, product: f.product, value, state, trust, source: source.trim(), use: f.use === "no" ? "yes" : f.use, note: "", person: name.trim() }))) setOpen(false);
  }
  return (
    <li className="py-3"><div className="flex flex-wrap items-start justify-between gap-2"><div className="min-w-0 flex-1"><p className="font-medium">{f.key.replaceAll("_", " ")}{f.product !== "all" && ` (${f.product})`}{f.use !== "yes" && <span className="text-wait"> {f.use === "no" ? "Looks wrong; not used" : "Ask first"}</span>}</p>
      <p className="whitespace-pre-wrap break-words">{show(f)}</p><p className="text-sm text-soft">{TRUST[f.trust]} · {f.source}{f.note && ` · ${f.note}`}</p></div>{!open && <Button aria-label={`Correct ${f.key}`} onClick={() => setOpen(true)}>Correct</Button>}</div>
      {open && <form onSubmit={submit} className="mt-3 space-y-3 rounded-md border border-line bg-page p-3">
        <div className="grid gap-3 sm:grid-cols-2"><Choose label="State" value={state} set={setState} options={[["provided", "We have a value"], ["not_provided", "Not provided"], ["confirmed_none", "Confirmed: none"], ["not_applicable", "Does not apply"]]} />
          {kind !== "data" && <Choose label="Kind" value={asList} set={setAsList} options={[["text", "One text"], ["list", "A list, one on each line"]]} />}</div>
        {state === "provided" && <TextIn label="New value" rows={kind === "data" ? 8 : 3} value={text} set={setText} />}
        <div className="grid gap-3 sm:grid-cols-3"><Choose label="Who said it?" value={trust} set={setTrust} options={[["client", "The client"], ["person", "Someone in the team"]]} /><TextIn label="Where does it come from?" value={source} set={setSource} /><TextIn label="Your name" value={name} set={setName} /></div>
        {s.error && <Note kind="stop">{s.error}</Note>}
        <div className="flex gap-2"><Button type="submit" look="main" busy={s.busy}>Save the correction</Button><Button onClick={() => setOpen(false)}>Cancel</Button></div>
      </form>}
    </li>);
}

function AddFile({ brand, done }: { brand: string; done: (x: Saved) => void }) {
  const [kind, setKind] = useState("product_photo"), [product, setProduct] = useState(""), [until, setUntil] = useState(""), [file, setFile] = useState<File | null>(null), [turn, setTurn] = useState(0), [draft, setDraft] = useState<Draft | null>(null);
  const s = useSave((x: Saved & { draft: Draft | null }) => { setDraft(x.draft); setFile(null); setTurn((n) => n + 1); done(x); });
  const photo = kind === "product_photo";
  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!file || (photo && !product.trim())) return s.setError(photo ? "Choose a photo and write the product name." : "Choose a file.");
    const body = new FormData();
    body.append("file", file);
    body.append("kind", kind);
    if (photo) body.append("product", product.trim());
    if (until) body.append("valid_until", until);
    void s.save(() => call(`/brands/${brand}/files`, { method: "POST", body }));
  }
  return (
    <><form onSubmit={submit} className="grid items-start gap-3 sm:grid-cols-2">
      <Choose label="Kind of file" value={kind} set={setKind} options={KIND} />
      {photo ? <TextIn label="Product name" hint="Write the same name in the upload form" value={product} set={setProduct} /> : <TextIn label="Valid until (if there is a date)" type="date" value={until} set={setUntil} />}
      <FileIn label="File" resetKey={turn} accept={photo || kind === "logo" ? ".jpg,.jpeg,.png,.webp" : kind === "brand_document" ? ".pdf,.docx,.pptx,.xlsx" : ".pdf,.png,.jpg,.jpeg,.docx,.txt"} onPick={(x) => setFile(x[0] ?? null)} />
      <div className="sm:self-end"><Button type="submit" look="main" busy={s.busy}>Add the file</Button></div>
      {s.error && <div className="sm:col-span-2"><Note kind="stop">{s.error}</Note></div>}
    </form>
      {draft && <div className="mt-4"><p className="font-medium">Read from {draft.file}: {draft.lines.length} lines. Nothing is used yet.</p><p className="text-soft">Lines that may be a ban come first. Copy the right ones into “Never say” or a fact.</p>
        {draft.warnings.map((w) => <p key={w} className="text-wait">{w}</p>)}
        <ul className="mt-2 max-h-80 overflow-y-auto text-sm">{draft.lines.map((l) => <li key={l.id} className="border-t border-line py-1">{l.maybe_ban && <b>Maybe a ban: </b>}{l.text} <span className="text-soft">({l.place})</span></li>)}</ul></div>}
    </>);
}
