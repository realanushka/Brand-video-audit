"use client";
import { AlertTriangle, CheckCircle2, CircleHelp, CirclePause, CirclePlus, Clock, Loader2, OctagonX, PenLine, TrendingUp } from "lucide-react";
import { clsx, type ClassValue } from "clsx";
import { useId } from "react";
import { twMerge } from "tailwind-merge";

export const cn = (...x: ClassValue[]) => twMerge(clsx(x));

const LOOK = {
  main: "bg-brand text-white hover:bg-brand-dark border-brand",
  plain: "bg-panel text-ink hover:bg-page border-[#8b958e]",
  stop: "bg-panel text-stop hover:bg-stop-bg border-stop",
};
export function Button({ look = "plain", busy, className, children, ...rest }: React.ButtonHTMLAttributes<HTMLButtonElement> & { look?: keyof typeof LOOK; busy?: boolean }) {
  return (
    <button type="button" {...rest} disabled={rest.disabled || busy}
      className={cn("inline-flex items-center gap-2 rounded-md border px-3 py-1.5 text-sm font-medium", LOOK[look], className)}>
      {busy && <Loader2 aria-hidden className="size-4 animate-spin" />}{children}
    </button>
  );
}

export function Panel({ title, aside, children, className, id }: { title?: React.ReactNode; aside?: React.ReactNode; children: React.ReactNode; className?: string; id?: string }) {
  return (
    <section id={id} className={cn("rounded-lg border border-line bg-panel p-4", className)}>
      {title && <div className="mb-3 flex flex-wrap items-center justify-between gap-2"><h2>{title}</h2>{aside}</div>}
      {children}
    </section>
  );
}

export function Note({ kind = "wait", children }: { kind?: "wait" | "stop" | "good"; children: React.ReactNode }) {
  const Icon = { wait: AlertTriangle, stop: OctagonX, good: CheckCircle2 }[kind];
  return (
    <div role={kind === "stop" ? "alert" : "status"} className={cn("flex gap-2 rounded-md p-3 text-sm",
      { wait: "bg-wait-bg text-wait", stop: "bg-stop-bg text-stop", good: "bg-good-bg text-good" }[kind])}>
      <Icon aria-hidden className="mt-0.5 size-4 shrink-0" /><div>{children}</div>
    </div>
  );
}

/** The engine's word, and what a person reads. */
const PLAIN: Record<string, string> = { "Needs a person": "Questions to answer" };

/** Always a word, an icon and a colour. `show` = other words for the same state. */
export function Badge({ text, big, show }: { text: string; big?: boolean; show?: string }) {
  const look: Record<string, [string, typeof Clock]> = {
    "Changes needed": ["bg-stop-bg text-stop", OctagonX], "Do not publish": ["bg-stop-bg text-stop", OctagonX], Failed: ["bg-stop-bg text-stop", OctagonX],
    Stopped: ["bg-stop-bg text-stop", OctagonX], Paused: ["bg-wait-bg text-wait", CirclePause], "Ready for your sign-off": ["bg-good-bg text-good", PenLine], Signed: ["bg-good-bg text-good", CheckCircle2],
    Fixed: ["bg-good-bg text-good", CheckCircle2], "Still open": ["bg-stop-bg text-stop", OctagonX], New: ["bg-stop-bg text-stop", CirclePlus], "Cannot check": ["bg-wait-bg text-wait", CircleHelp],
    Good: ["bg-good-bg text-good", CheckCircle2], "Can be better": ["bg-wait-bg text-wait", TrendingUp], "Could not tell": ["bg-page text-soft", CircleHelp],
    "Needs a person": ["bg-wait-bg text-wait", AlertTriangle], "Re-check needed": ["bg-wait-bg text-wait", AlertTriangle],
  };
  const [colour, Icon] = look[text] ?? ["bg-page text-soft", Clock];
  return <span className={cn("inline-flex items-center gap-1 whitespace-nowrap rounded px-2 py-0.5 text-sm font-medium", colour, big && "gap-2 whitespace-normal px-3 py-1.5 text-2xl")}><Icon aria-hidden className={big ? "size-6 shrink-0" : "size-4"} />{show ?? PLAIN[text] ?? text}</span>;
}

/** How serious a check is. It depends on the kind of rule, never on how sure the AI is. */
export function Level({ of: x }: { of: { area: string; critical: boolean } }) {
  const [text, colour] = x.area === "rules_safety" && x.critical ? ["Critical", "text-stop border-stop"] : x.area === "product" ? ["High", "text-wait border-wait"]
    : x.area === "brief" && x.critical ? ["Medium", "text-wait border-wait"] : ["Low", "text-soft border-[#8b958e]"];
  return <span className={cn("rounded border px-1.5 text-xs font-medium", colour)}>{text}</span>;
}

export function Labelled({ label, hint, children }: { label: string; hint?: string; children: (id: string, hintId?: string) => React.ReactNode }) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-sm font-medium">{label}</label>
      {children(id, hint ? `${id}h` : undefined)}
      {hint && <p id={`${id}h`} className="mt-1 text-sm text-soft">{hint}</p>}
    </div>
  );
}

export function TextIn({ label, hint, value, set, rows, ...rest }: { label: string; hint?: string; value: string; set: (v: string) => void; rows?: number } & Omit<React.InputHTMLAttributes<HTMLInputElement>, "value">) {
  return (
    <Labelled label={label} hint={hint}>
      {(id, h) => rows ? <textarea id={id} aria-describedby={h} rows={rows} value={value} onChange={(e) => set(e.target.value)} />
        : <input id={id} aria-describedby={h} value={value} onChange={(e) => set(e.target.value)} {...rest} />}
    </Labelled>
  );
}

export function Choose({ label, hint, value, set, options }: { label: string; hint?: string; value: string; set: (v: string) => void; options: [string, string][] }) {
  return (
    <Labelled label={label} hint={hint}>
      {(id, h) => <select id={id} aria-describedby={h} value={value} onChange={(e) => set(e.target.value)}>{options.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select>}
    </Labelled>
  );
}

export function FileIn({ label, hint, accept, many, onPick, resetKey }: { label: string; hint?: string; accept: string; many?: boolean; onPick: (f: File[]) => void; resetKey?: number }) {
  return (
    <Labelled label={label} hint={hint}>
      {(id, h) => <input key={resetKey} id={id} aria-describedby={h} type="file" accept={accept} multiple={many} onChange={(e) => onPick([...(e.target.files ?? [])])} />}
    </Labelled>
  );
}
