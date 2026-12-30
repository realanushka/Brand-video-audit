"use client";
import Link from "next/link";
import { Badge, Note, Panel } from "@/components/ui";
import { type AuditRow, day } from "@/lib/api";
import { useLoad } from "@/lib/use";

const NEEDS: Record<string, string> = {
  ffmpeg: "ffmpeg is missing", qwen_models: "an AI model is missing in Ollama", model_files: "model files are missing", disk_space: "less than 5 GB of disk space is free", brands: "there are no brands",
};
const STATE: Record<string, string> = { waiting: "Waiting", running: "Checking now", failed: "Failed", stuck: "Stopped" };

export default function Home() {
  const audits = useLoad<AuditRow[]>("/audits", 5);
  const health = useLoad<{ checks: Record<string, boolean>; note: string }>("/health");
  const checks = health.data?.checks;
  const missing = checks ? Object.keys(NEEDS).filter((k) => !checks[k] && !(k === "qwen_models" && !checks.ollama)) : [];
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1>Audits</h1>
        <Link href="/upload" className="rounded-md bg-brand px-4 py-2 font-medium text-white no-underline hover:bg-brand-dark">Check a video</Link>
      </div>
      {audits.error && <Note kind="stop">{audits.error}</Note>}
      {missing.length > 0 && <Note>Some checks may not work: {missing.map((k) => NEEDS[k]).join("; ")}.</Note>}
      <Panel>
        {!audits.data ? <p className="text-soft">{audits.error ? "No list yet." : "Loading…"}</p> : audits.data.length === 0 ? (
          <p>There are no audits yet. Choose <Link href="/upload">Check a video</Link> to start the first one.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-soft"><tr><th className="py-2 pr-4 font-medium">Video</th><th className="pr-4 font-medium">Brand</th><th className="pr-4 font-medium">Result</th><th className="font-medium">Started</th></tr></thead>
              <tbody>{audits.data.map((a) => (
                <tr key={a.id} className="border-t border-line align-top">
                  <td className="py-2 pr-4"><Link href={`/audit/${a.id}`}>{a.video}</Link>{a.previous_audit_id ? <span className="text-soft"> (new draft)</span> : null}{a.video_deleted ? <span className="text-soft"> (video deleted)</span> : null}</td>
                  <td className="py-2 pr-4">{a.brand_id}</td>
                  <td className="py-2 pr-4"><span className="flex flex-wrap gap-1"><Badge text={a.signed_by ? "Signed" : a.decision ?? (a.control === "stopped" ? "Stopped" : a.control === "paused" && ["waiting", "running"].includes(a.status) ? "Paused" : STATE[a.status]) ?? a.status} />{a.recheck_needed ? <Badge text="Re-check needed" /> : null}</span></td>
                  <td className="whitespace-nowrap py-2">{day(a.created_at)}</td>
                </tr>))}
              </tbody>
            </table>
          </div>)}
      </Panel>
    </div>
  );
}
