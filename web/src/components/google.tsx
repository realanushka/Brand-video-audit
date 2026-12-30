"use client";
import { Panel } from "./ui";

/** One tick for one video. It is never copied to another video. */
export function AllowGoogle({ title, hasKey, checked, set }: { title: string; hasKey?: boolean; checked: boolean; set: (v: boolean) => void }) {
  return (
    <Panel title={title}>
      <label className="flex items-start gap-2"><input type="checkbox" className="mt-1 size-4 accent-brand" checked={checked} onChange={(e) => set(e.target.checked)} />
        <span>This video may be sent to Google. <span className="block text-sm text-soft">Gemini is then the main viewer, and our own tools check what it says. Only for public videos, or if the client agreed. Google can use content from the free plan to improve its products. Without this tick, the video stays on this PC and Qwen, the backup, is used. That is slower.</span></span></label>
      {hasKey === false && <p className="mt-2 text-sm text-soft">No Gemini key is saved yet, so Qwen will do the work. Save it in the file gemini_key.txt in the project folder.</p>}
    </Panel>);
}
