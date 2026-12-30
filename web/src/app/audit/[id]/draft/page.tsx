"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { Button, FileIn, Note, Panel, TextIn } from "@/components/ui";
import { AllowGoogle } from "@/components/google";
import { type Audit, call, type Health, type Report, wrong } from "@/lib/api";
import { useLoad } from "@/lib/use";

const split = (t: string) => t.split(/[\s,]+/).filter(Boolean);

export default function NextDraft() {
  const id = String(useParams().id), path = `/audits/${encodeURIComponent(id)}`;
  const audit = useLoad<Audit>(path), report = useLoad<Report>(`${path}/report`);
  const problem = audit.error ?? report.error;
  if (problem) return <Note kind="stop">{problem}</Note>;
  if (!audit.data || !report.data) return <p className="text-soft">Loading…</p>;
  if (audit.data.video_deleted) return <Note kind="stop">The first video was deleted, so there is nothing to compare with. <Link href="/upload">Check a video</Link> instead.</Note>;
  return <DraftForm audit={audit.data} report={report.data} />;
}

function DraftForm({ audit, report: r }: { audit: Audit; report: Report }) {
  const router = useRouter(), old = r.form as { caption?: string | null; hashtags?: string[]; tags?: string[] };
  const [video, setVideo] = useState<File | null>(null), [proof, setProof] = useState<Record<string, File[]>>({});
  const [f, setF] = useState({ caption: old.caption ?? "", hashtags: (old.hashtags ?? []).join(" "), tags: (old.tags ?? []).join(" ") });
  const [busy, setBusy] = useState(false), [error, setError] = useState("");
  const health = useLoad<Health>("/health"), gemini = health.data?.story_ai === "gemini", [outside, setOutside] = useState(false);
  const must = r.results.filter((x) => x.group === "must_fix");

  async function start(e: React.FormEvent) {
    e.preventDefault();
    if (!video) return setError("Choose the new video.");
    if (video.size > 200 * 1024 * 1024) return setError("The video is larger than 200 MB.");
    setBusy(true);
    setError("");
    const body = new FormData();
    body.append("video", video);
    body.append("form", JSON.stringify({ ...r.form, proof_files: [], outside_ok: gemini ? outside : null, caption: f.caption.trim() || null, hashtags: split(f.hashtags), tags: split(f.tags) }));
    for (const [kind, files] of Object.entries(proof)) files.forEach((x) => body.append(kind, x));
    try {
      router.push(`/audit/${(await call<{ audit_id: string }>(`/audits/${encodeURIComponent(audit.id)}/drafts`, { method: "POST", body })).audit_id}`);
    } catch (p) {
      setError(wrong(p));
      setBusy(false);
    }
  }
  return (
    <form onSubmit={start} className="mx-auto max-w-3xl space-y-4">
      <h1>Upload draft {audit.draft_number + 1}</h1>
      <p className="text-soft">The brand ({r.brand}), the brief ({r.brief ?? "none"}) and your other answers stay the same. The tool checks the whole new video, then shows what happened to each problem of draft {audit.draft_number}.</p>
      {must.length > 0 && <Panel title={`Asked to change in draft ${audit.draft_number} (${must.length})`}><ul className="list-disc pl-5">{must.map((x) => <li key={x.rule_id}>{x.rule || x.rule_id}{x.quote && <> <span className="text-soft">“{x.quote}”</span></>}</li>)}</ul></Panel>}
      {r.decision.waiting > 0 && <Note>{r.decision.waiting} checks of draft {audit.draft_number} still wait for a person. You can upload now, but answer them first if you can: then the tool knows which ones were real problems.</Note>}
      <Panel title="1. The new video"><FileIn label="New video file (needed)" hint="MP4 or MOV, up to 2 minutes and 200 MB" accept=".mp4,.mov" onPick={(x) => { setVideo(x[0] ?? null); setError(""); }} /></Panel>
      <Panel title="2. Change these only if they are different now">
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2"><TextIn label="Caption" rows={3} value={f.caption} set={(caption) => setF((o) => ({ ...o, caption }))} /></div>
          <TextIn label="Hashtags" value={f.hashtags} set={(hashtags) => setF((o) => ({ ...o, hashtags }))} />
          <TextIn label="Tagged accounts" value={f.tags} set={(tags) => setF((o) => ({ ...o, tags }))} />
          <FileIn label="More music proof" hint="Files from the last draft are kept" accept=".pdf,.png,.jpg,.jpeg,.docx,.txt" many onPick={(x) => setProof((o) => ({ ...o, music_files: x }))} />
          <FileIn label="More proof for claims" hint="For example, a test report" accept=".pdf,.png,.jpg,.jpeg,.docx,.txt" many onPick={(x) => setProof((o) => ({ ...o, claim_files: x }))} />
        </div>
      </Panel>
      {gemini && <AllowGoogle title="3. Google Gemini" hasKey={health.data?.gemini_key} checked={outside} set={setOutside} />}
      {error && <Note kind="stop">{error}</Note>}
      <div className="flex flex-wrap items-center gap-4">
        <Button type="submit" look="main" busy={busy} className="px-5 py-2.5 text-base">{busy ? "Uploading…" : "Check the new draft"}</Button>
        <Link href={`/audit/${audit.id}`}>Back to draft {audit.draft_number}</Link>
      </div>
    </form>
  );
}
