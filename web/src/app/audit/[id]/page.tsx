"use client";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Progress } from "@/components/progress";
import { ResultView } from "@/components/result";
import { Badge, Button, Note } from "@/components/ui";
import { type Audit, call, day, type Report, wrong } from "@/lib/api";
import { useLoad } from "@/lib/use";

function AuditPage() {
  const id = String(useParams().id), router = useRouter(), saved = useSearchParams().get("saved");
  const [open, setOpen] = useState(true);     // still working: look again every 3 seconds
  const audit = useLoad<Audit>(`/audits/${encodeURIComponent(id)}`, open ? 3 : 0);
  const a = audit.data, ready = a?.status === "done";
  const report = useLoad<Report>(ready ? `/audits/${encodeURIComponent(id)}/report` : null);
  const [error, setError] = useState(""), [busy, setBusy] = useState(false), [sure, setSure] = useState(false);
  if (a && open !== ["waiting", "running"].includes(a.status)) setOpen(!open);

  async function act(work: () => Promise<void>) {
    setBusy(true);
    setError("");
    try { await work(); } catch (e) { setError(wrong(e)); }
    setBusy(false);
  }
  const again = () => act(async () => router.push(`/audit/${(await call<{ audit_id: string }>(`/audits/${id}/run-again`, { method: "POST" })).audit_id}`));
  const remove = () => act(async () => { await call(`/videos/${a?.video_id}`, { method: "DELETE" }); setSure(false); router.push("/"); });

  if (!a) return audit.error ? <Note kind="stop">{audit.error}</Note> : <p className="text-soft">Loading…</p>;
  return (
    <div className="space-y-4">
      {audit.error && <Note kind="stop">{audit.error}</Note>}
      {saved && ready && <Note kind="good">This is a saved result. The same video with the same answers was already checked on {day(a.created_at)}.</Note>}
      {(a.previous_audit_id || a.next_drafts.length > 0) && (
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 rounded-lg border border-line bg-panel px-4 py-2">
          <b>Draft {a.draft_number}</b>
          {a.previous_audit_id && ready && <Link href={`/audit/${id}/compare`}>See what changed since draft {a.draft_number - 1}</Link>}
          {a.previous_audit_id && <Link href={`/audit/${a.previous_audit_id}`}>Open draft {a.draft_number - 1}</Link>}
          {a.next_drafts.length > 0 && <Link href={`/audit/${a.next_drafts[a.next_drafts.length - 1].id}`}>Open draft {a.draft_number + 1}</Link>}
        </div>)}
      {a.recheck_needed.length > 0 && <Note><b>Re-check needed.</b> {a.recheck_needed.join(" ")} This result is older than the change. Choose “Run again”.</Note>}
      {["waiting", "running"].includes(a.status) && <Progress audit={a} busy={busy} act={(what) => act(async () => { await call(`/audits/${encodeURIComponent(id)}/control/${what}`, { method: "POST" }); audit.reload(); })} />}
      {["failed", "stuck"].includes(a.status) && <Note kind="stop"><b>There is no result.</b> {a.error} The audit can be run again.</Note>}
      {ready && report.error && <Note kind="stop">{report.error}</Note>}
      {ready && !report.data && !report.error && <p className="text-soft">Loading the result…</p>}
      {ready && report.data && <ResultView audit={a} report={report.data} changed={() => { audit.reload(); report.reload(); }} />}
      {error && <Note kind="stop">{error}</Note>}
      {!open && !a.video_deleted && (
        <div className="flex flex-wrap items-center gap-2 border-t border-line pt-4">
          {ready && <Link href={`/audit/${id}/draft`} className="rounded-md bg-brand px-3 py-1.5 text-sm font-medium text-white no-underline hover:bg-brand-dark">Upload the new draft</Link>}
          <Button onClick={again} busy={busy}>Run again</Button>
          {!sure ? <Button look="stop" onClick={() => setSure(true)}>Delete the video</Button> : (
            <span className="flex flex-wrap items-center gap-2 text-sm">
              Delete the video, sound and pictures of every audit of this video? The decisions and report text stay in the database.
              <Button look="stop" busy={busy} onClick={remove}>Yes, delete it</Button><Button onClick={() => setSure(false)}>No</Button>
            </span>)}
          <span className="ml-auto"><Badge text={a.id} /></span>
        </div>)}
    </div>
  );
}

export default function Page() {
  return <Suspense fallback={<p>Loading…</p>}><AuditPage /></Suspense>;
}
