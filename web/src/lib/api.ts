/** The only file that talks to the engine. */
export type Step = { name: string; pass_no: number; status: "waiting" | "running" | "done" | "failed" | "skipped"; seconds: number | null; error: string | null };
export type Decision = {
  decision: string; must_fix: number; waiting: number; quiet?: number; checks_done: number; checks_total: number;
  waiting_groups: Record<string, string[]>; signed_by?: string | null; at?: string;
};
export type Control = "go" | "paused" | "stopped";
export type AuditRow = {
  id: string; brand_id: string; status: string; created_at: string; video: string; video_deleted: number;
  decision: string | null; signed_by: string | null; recheck_needed: number; previous_audit_id: string | null; control: Control;
};
export type Audit = {
  id: string; brand_id: string; brief_id: string | null; video_id: string; video_deleted: boolean; status: "waiting" | "running" | "done" | "failed" | "stuck";
  control: Control; error: string | null; created_at: string; steps: Step[]; steps_done: number; steps_total: number; audits_ahead: number;
  decision: Decision | null; recheck_needed: string[];
  previous_audit_id: string | null; draft_number: number; next_drafts: { id: string; status: string }[];
};
/** The plain question for one check. Missing on an audit whose video was deleted. */
export type Ask = { ask: string; ok: string; also_ok?: string; note?: string; bad: string; who: string; help: string; noticed: string; words: string[]; read_lines: boolean };
export type Result = {
  ask?: Ask;
  rule_id: string; area: string; result: string; evidence: string; basis: string; wait_for: string; fixable: boolean; quote: string;
  start: number | null; reason: string; review: "problem" | "no_problem" | null; found: boolean; confirmed_rule: boolean; rule: string;
  rule_source: string; why: string; frame: string | null; fix: { kind: string; do: string; done: string }; proof_source: string; line: string;
  group: "must_fix" | "waiting" | "quiet" | "good"; critical: boolean; quiet?: "" | "nothing_found" | "not_read" | "reminder" | "note";
};
export type Tip = { part: string; text: string; by_ai: boolean; start: number | null };
export type Area = { key: string; title: string; state: "good" | "better" | "unknown"; note: string; points: { kind: string; text: string; why: string; done: string; start: number | null; end: number | null; by_ai: boolean }[];
  by?: string; checks?: { key: string; name: string; state: "found" | "missing" | "unsure"; quote: string; start: number | null; read: boolean }[] };
export type Item = { id: string; source: string; start: number | null; end: number | null; text: string; readings: number };
export type Health = { story_ai: string; gemini_key: boolean };
export type Watch = { used: boolean; note: string; message?: string; compared?: { what: string; start: number | null; ours: string; gemini: string; result: string }[];
  sections?: { start: number | null; purpose: string; what: string }[]; products?: { start: number | null; what: string }[] };
export type Report = {
  watch?: Watch | null;
  decision: Decision; input: { original_name: string; video: string; today: string }; brand: string; brief: string | null; never_say: string;
  form: Record<string, unknown> & { state: string }; seconds: number; results: Result[]; questions: { id: string; question: string; why: string }[];
  left_out: string[]; coverage: { source: string; status: string; note: string; label: string }[]; tips: Tip[]; areas?: Area[]; good: string[];
  parts: { key: string; title: string; start: number; end: number }[]; parts_note: string;
  subtitles: { file?: string; lines?: number; check?: number }; sentences_approved: string; message: string;
  photos: { closest?: { photo: string; name: string; moments: { time: number; frame: string }[] }[]; logo_at?: { time: number; frame: string }[] };
  proof_files: string[]; differences: { start: number; heard: string; shown: string; gemini?: string }[]; timeline: Item[]; logo_text: Item[];
  reviews: { rule_id: string; answer: string; reason: string; person: string; created_at: string }[]; recheck_needed: string[];
};
export type Line = { id: string; source: string; start: number | null; text: string };
export type Side = { quote?: string; start?: number | null; line?: string; source?: string; frame?: string | null; state?: string; result?: string; reason?: string; review?: "problem" | "no_problem" | null };
export type Change = { rule_id: string; status: "fixed" | "still_open" | "cannot_check" | "new"; reason: string; rule: string; area: string; old: Side; new: Side; place: { start: number | null; line: string } };
export type DraftSide = { id: string; number: number; name: string; video: string; seconds: number; decision: string; video_deleted: boolean; lines: Line[] };
export type Compare = { old: DraftSide; new: DraftSide; same_video: boolean; counts: Record<Change["status"], number>; links: Change[]; answered: { rule_id: string; rule: string }[] };
export type Fact = { key: string; value: unknown; state: string; trust: string; product: string; source: string; use: string; note: string };
export type Rule = { id: string; text: string; words: string[]; check: string; needs_person: boolean; status: string; source: string };
export type Question = { id: string; brief_id: string | null; question: string; why: string; answer: string | null; answered_by: string | null };
export type Brand = {
  id: string; name: string; facts: Fact[]; rules: Rule[]; questions: Question[]; never_say: string; off_limits: string;
  briefs: { id: string; version: number; name: string; status: string; products: string[] }[];
  files: { id: string; kind: string; product: string | null; original_name: string; valid_until: string | null; created_at: string }[];
};
export type Draft = { file: string; warnings: string[]; lines: { id: string; place: string; text: string; maybe_ban: boolean }[] };

const BASE = "/api/v1";
export const OFFLINE = "The engine is not running. Start it with start.cmd, then try again.";

function words(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((d) => `${(d?.loc ?? []).slice(1).join(" ")}: ${d?.msg ?? "not right"}`).join("; ");
  return "Something went wrong.";
}

export async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let answer: Response;
  try {
    answer = await fetch(BASE + path, { cache: "no-store", ...init });
  } catch {
    throw new Error(OFFLINE);
  }
  const text = await answer.text();
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch {
    if (!answer.ok) throw new Error(answer.status >= 500 ? OFFLINE : `Something went wrong (${answer.status}).`);
    throw new Error("The engine gave an answer that this page cannot read.");
  }
  if (!answer.ok) throw new Error(words((data as { detail?: unknown }).detail));
  return data as T;
}

export const send = <T,>(path: string, body: unknown) =>
  call<T>(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
export const media = (audit: string, name: string) => `${BASE}/audits/${encodeURIComponent(audit)}/media/${name.split("/").map(encodeURIComponent).join("/")}`;
export const subtitlesLink = (audit: string) => `${BASE}/audits/${encodeURIComponent(audit)}/subtitles`;
export const wrong = (e: unknown) => (e instanceof Error ? e.message : "Something went wrong.");
export const clock = (t: number | null) => (t === null ? "" : `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`);
export const day = (iso: string) => new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
