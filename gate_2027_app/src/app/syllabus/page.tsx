"use client";

import { useQuery } from "@tanstack/react-query";
import { AlertCircle, CheckCircle2, Info } from "lucide-react";
import Link from "next/link";
import type { SyllabusData } from "@/lib/types";

export default function SyllabusPage() {
  const { data } = useQuery<SyllabusData>({
    queryKey: ["syllabus"],
    queryFn: async () => (await fetch("/data/syllabus.json")).json(),
  });

  if (!data) {
    return <div className="h-64 animate-pulse rounded-xl border border-[var(--line)] bg-[var(--surface)]" />;
  }

  return (
    <div className="space-y-6">
      <div>
        <p className="font-mono text-xs font-semibold text-[var(--amber-accent)] uppercase">
          Official IIT Madras 2027 Scope
        </p>
        <h2 className="text-2xl font-bold tracking-tight">GATE 2027 CS Syllabus & Deltas</h2>
        <p className="mt-1 text-sm text-[var(--ink-muted)]">
          Highlighted changes from 2026 → 2027 so you focus your 46 days on high-yield named topics.
        </p>
      </div>

      {/* 2027 Change Matrix */}
      <section className="grid gap-3 sm:grid-cols-2">
        {data.subjects.map((s) => {
          const isRev = s.status_2027 === "REVISED";
          const isRew = s.status_2027 === "REWORDED";
          return (
            <Link
              key={s.id}
              href={`/subjects/${s.id}/`}
              className={`rounded-xl border p-4 transition hover:border-[var(--ink)] ${
                isRev
                  ? "border-[var(--crimson-accent)]/50 bg-[var(--crimson-accent)]/5"
                  : isRew
                  ? "border-[var(--amber-accent)]/50 bg-[var(--amber-accent)]/5"
                  : "border-[var(--line)] bg-[var(--surface)]"
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="font-mono text-[11px] font-semibold text-[var(--ink-muted)]">
                    {s.code} · ~{s.marks} marks
                  </span>
                  <h3 className="text-sm font-bold">{s.title}</h3>
                </div>
                <span className="inline-flex items-center gap-1 rounded-full bg-[var(--surface)] px-2 py-0.5 font-mono text-[10px] font-semibold">
                  {isRev ? (
                    <AlertCircle className="h-3 w-3 text-[var(--crimson-accent)]" />
                  ) : isRew ? (
                    <Info className="h-3 w-3 text-[var(--amber-accent)]" />
                  ) : (
                    <CheckCircle2 className="h-3 w-3 text-[var(--emerald-accent)]" />
                  )}
                  {s.status_2027}
                </span>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-[var(--ink-muted)]">{s.delta_note}</p>
            </Link>
          );
        })}
      </section>

      {/* Raw official syllabus entries */}
      {data.items.length > 0 && (
        <section className="rounded-xl border border-[var(--line)] bg-[var(--surface)] p-5">
          <h3 className="text-base font-bold">Stored Official Syllabus Snapshot</h3>
          <div className="mt-3 space-y-2 text-xs leading-relaxed">
            {data.items.map((item, i) => (
              <div key={i} className="border-b border-[var(--line)] pb-2 last:border-0 last:pb-0">
                <span className="font-mono font-semibold text-[var(--emerald-accent)]">
                  [{item.section}]
                </span>{" "}
                <span>{item.text}</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
