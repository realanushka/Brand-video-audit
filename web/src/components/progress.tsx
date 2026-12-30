"use client";
import { Check, Circle, Loader2, Pause, Play, Square, X } from "lucide-react";
import { useState } from "react";
import type { Audit, Step } from "@/lib/api";
import { Button, Panel } from "./ui";

const NAME: Record<string, string> = {
  context: "Choose the rules", prepare: "Take pictures and sound from the video", speech: "Read the speech", screen_text: "Read the text on the screen",
  ask_gemini: "Gemini watches the video (only if you allowed it)", scene: "Describe the pictures (slow without Gemini)", sound: "Listen for music", product: "Compare with the brand's photos", timeline: "Put everything in time order", watch: "Compare Gemini with our own tools",
  parts: "Find the parts of the video", rules: "Check the exact rules", judge: "Check the claims", tips: "Collect ideas", verify: "Check every proof",
  close_look: "Look at important moments again", decide: "Make the decision", report: "Write the report",
};

/** Why a step did not work. If Google fails, Qwen does the work, so nobody has to check that part by hand. */
function failed(s: Step): string {
  if (s.name === "ask_gemini") return `${/\(5\d\d\)/.test(s.error ?? "") ? "Google was busy" : /\(429\)/.test(s.error ?? "") ? "the Google limit is reached" : "Gemini did not answer"}, so Qwen does this work (slower)`;
  if (s.name === "watch" && s.error?.startsWith("Gemini gave no answer")) return "nothing to compare, because Gemini did not answer";
  return "did not work; a person must check this part";
}

export function Progress({ audit, act, busy }: { audit: Audit; act: (what: "pause" | "resume" | "stop") => void; busy: boolean }) {
  const [sure, setSure] = useState(false), paused = audit.control === "paused";
  const now = audit.steps.find((s) => s.status === "running");
  return (
    <Panel title={paused ? "Paused" : audit.status === "waiting" ? "Waiting to start" : "Checking the video"}>
      <p role="status">{paused ? `${audit.steps_done} of ${audit.steps_total} steps are finished. Nothing is running now. Press Resume to continue.` : audit.status === "waiting" ? (audit.audits_ahead ? `${audit.audits_ahead} audit(s) must finish first.` : "It starts in a moment.")
        : `${audit.steps_done} of ${audit.steps_total} steps are finished.${now ? ` Now: ${NAME[now.name] ?? now.name}.` : ""}`}</p>
      <progress className="my-3 h-3 w-full accent-brand" max={audit.steps_total} value={audit.steps_done} aria-label="Finished steps" />
      <p className="mb-4 text-sm text-soft">Without Gemini, a video of 20 to 45 seconds took 6 to 18 minutes on this PC. You can close this page; the check continues while the engine is open.</p>
      <ol className="space-y-1.5 text-sm">
        {audit.steps.map((s) => (
          <li key={s.name + s.pass_no} className={s.status === "waiting" ? "flex items-center gap-2 text-soft" : "flex items-center gap-2"}>
            {s.status === "done" ? <Check aria-hidden className="size-4 text-good" /> : s.status === "running" ? <Loader2 aria-hidden className="size-4 animate-spin text-brand" />
              : s.status === "failed" ? <X aria-hidden className="size-4 text-stop" /> : <Circle aria-hidden className="size-4" />}
            <span>{NAME[s.name] ?? s.name}{s.pass_no > 1 ? " (second time)" : ""}</span>
            <span className="text-soft">{s.status === "failed" ? failed(s) : s.status === "skipped" ? "not used" : s.status === "running" ? (paused ? "stopping" : "working") : s.seconds != null && s.status === "done" ? `${Math.round(s.seconds)} s` : ""}</span>
          </li>))}
      </ol>
      <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-line pt-4">
        {paused ? <Button look="main" busy={busy} onClick={() => act("resume")}><Play aria-hidden className="size-4" />Resume</Button>
          : <Button busy={busy} onClick={() => act("pause")}><Pause aria-hidden className="size-4" />Pause</Button>}
        {!sure ? <Button look="stop" onClick={() => setSure(true)}><Square aria-hidden className="size-4" />Stop the check</Button> : (
          <span className="flex flex-wrap items-center gap-2 text-sm">Stop this check? There will be no result. You can run it again later, from the start.
            <Button look="stop" busy={busy} onClick={() => act("stop")}>Yes, stop it</Button><Button onClick={() => setSure(false)}>No</Button></span>)}
        <span className="text-sm text-soft">Pause keeps the finished steps. The step that is running now starts again after Resume.</span>
      </div>
    </Panel>
  );
}
