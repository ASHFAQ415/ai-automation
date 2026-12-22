"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowRight } from "lucide-react";
import Link from "next/link";
import type { AppManifest } from "@/lib/types";

export default function SubjectsPage() {
  const { data: manifest } = useQuery<AppManifest>({
    queryKey: ["manifest"],
    queryFn: async () => (await fetch("/data/manifest.json")).json(),
  });

  if (!manifest) {
    return <div className="h-64 animate-pulse rounded-xl border border-[var(--line)] bg-[var(--surface)]" />;
  }

  return (
    <div className="space-y-5">
      <div>
        <p className="font-mono text-xs font-semibold text-[var(--emerald-accent)] uppercase">
          Structured Reference Library
        </p>
        <h2 className="text-2xl font-bold tracking-tight">10 Subject Notes</h2>
        <p className="mt-1 text-sm text-[var(--ink-muted)]">
          Filter any subject by formulas, traps, tables, worked examples, or 2027 syllabus deltas.
        </p>
      </div>

      <div className="grid gap-3.5 sm:grid-cols-2">
        {manifest.subjects.map((s) => (
          <Link
            key={s.id}
            href={`/subjects/${s.id}/`}
            className="group flex flex-col justify-between rounded-xl border border-[var(--line)] bg-[var(--surface)] p-5 transition hover:border-[var(--ink)]"
          >
            <div>
              <div className="flex items-start justify-between gap-2">
                <span className="font-mono text-xs font-semibold text-[var(--ink-muted)]">
                  #{String(s.order).padStart(2, "0")} · {s.code} · ~{s.marks} marks
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 font-mono text-[10px] font-semibold ${
                    s.status_2027 === "REVISED"
                      ? "bg-[var(--crimson-accent)]/12 text-[var(--crimson-accent)]"
                      : s.status_2027 === "REWORDED"
                      ? "bg-[var(--amber-accent)]/15 text-[var(--amber-accent)]"
                      : "bg-[var(--surface-muted)] text-[var(--ink-muted)]"
                  }`}
                >
                  {s.status_2027}
                </span>
              </div>
              <h3 className="mt-1.5 text-base font-bold group-hover:underline">{s.title}</h3>
              <p className="mt-1 text-xs leading-relaxed text-[var(--ink-muted)]">{s.delta_note}</p>
            </div>

            <div className="mt-4 flex items-center justify-between border-t border-[var(--line)] pt-3 text-xs">
              <div className="flex gap-3 font-mono text-[var(--ink-muted)]">
                <span>{s.section_count} sec</span>
                <span>{s.card_count} cards</span>
                <span>{s.trap_count} traps</span>
              </div>
              <span className="inline-flex items-center gap-1 font-semibold">
                Read <ArrowRight className="h-3.5 w-3.5" />
              </span>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
