"use client";
import Link from "next/link";
import { Note, Panel } from "@/components/ui";
import { useLoad } from "@/lib/use";

export default function Brands() {
  const brands = useLoad<{ id: string; name: string }[]>("/brands");
  return (
    <div className="space-y-4"><h1>Brands</h1>
      {brands.error && <Note kind="stop">{brands.error}</Note>}
      <Panel><ul className="space-y-2">{(brands.data ?? []).map((b) => <li key={b.id}><Link href={`/brands/${b.id}`}>{b.name}</Link></li>)}</ul></Panel>
    </div>);
}
