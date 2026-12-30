"use client";
import { useState } from "react";
import { type Ask, send, wrong } from "@/lib/api";
import { useName } from "@/lib/use";
import { Button, Note, TextIn } from "./ui";

/** With `ask`, the answers have the same words and order as in the question box: the clearing answer first. */
/** One question, two possible answers, always with a reason and a name. Several ticked checks can share one answer. */
export function Review({ audit, rules, changed, again, locked, ask }: { ask?: Ask; audit: string; rules: string[]; changed: (count: number) => void; again?: boolean; locked?: boolean }) {
  const [answer, setAnswer] = useState<"problem" | "no_problem" | null>(null), [open, setOpen] = useState(!again);
  const [reason, setReason] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const [name, setName] = useName();
  if (locked) return null;
  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!reason.trim() || !name.trim()) return setError("Write a short reason and your name.");
    setBusy(true);
    setError("");
    try {
      await send(`/audits/${audit}/reviews`, { rule_ids: rules, answer, reason: reason.trim(), person: name.trim() });
      setAnswer(null);
      setReason("");
      setOpen(false);
      changed(rules.length);
    } catch (problem) { setError(wrong(problem)); }
    setBusy(false);
  }
  const yes = ask?.bad ?? "Yes, a problem", no = ask?.ok ?? "No problem";
  const many = rules.length > 1 ? ` in all ${rules.length}` : "";
  if (!open) return <Button className="mt-2" onClick={() => setOpen(true)}>Change my answer</Button>;
  if (!answer) return (
    <div className="mt-2 flex flex-wrap items-center gap-2">
      <span className="text-sm font-medium">{rules.length > 1 ? `Is there a problem in these ${rules.length} checks?` : ask?.ask ?? "Is there a problem?"}</span>
      {!ask && <Button look="stop" onClick={() => setAnswer("problem")}>{yes}{many}</Button>}
      <Button onClick={() => setAnswer("no_problem")}>{no}{many}</Button>
      {ask && <Button look="stop" onClick={() => setAnswer("problem")}>{yes}</Button>}
      {again && <Button onClick={() => setOpen(false)}>Cancel</Button>}
    </div>);
  return (
    <form onSubmit={save} className="mt-2 space-y-3 rounded-md border border-line bg-page p-3">
      <p className="font-medium">Your answer: {answer === "problem" ? yes : no}{many}</p>
      <div className="grid gap-3 sm:grid-cols-2">
        <TextIn label="Why?" value={reason} set={setReason} autoFocus />
        <TextIn label="Your name" value={name} set={setName} />
      </div>
      {error && <Note kind="stop">{error}</Note>}
      <div className="flex gap-2"><Button type="submit" look="main" busy={busy}>Save</Button><Button onClick={() => setAnswer(null)}>Cancel</Button></div>
    </form>);
}
