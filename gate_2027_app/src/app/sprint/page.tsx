"use client";

import { useQuery } from "@tanstack/react-query";
import { CheckSquare, Square } from "lucide-react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { db } from "@/lib/db";
import type { SprintDay } from "@/lib/types";

export default function SprintPage() {
  const { data: days } = useQuery<SprintDay[]>({
    queryKey: ["sprint"],
    queryFn: async () => (await fetch("/data/sprint.json")).json(),
  });
  const [doneMap, setDoneMap] = useState<Record<string, boolean>>({});

  useEffect(() => {
    db.sprintProgress.toArray().then((rows) => {
      const m: Record<string, boolean> = {};
      for (const r of rows) m[r.dayId] = r.done;
      setDoneMap(m);
    });
  }, []);

  const toggle = async (dayId: string) => {
    const next = !doneMap[dayId];
    setDoneMap((p) => ({ ...p, [dayId]: next }));
    await db.sprintProgress.put({ dayId, done: next, updatedAt: Date.now() });
  };

  const completed = useMemo(() => Object.values(doneMap).filter(Boolean).length, [doneMap]);
  const total = days?.length ?? 46;
  const pct = Math.min(100, (completed / Math.max(1, total)) * 100);

  if (!days) {
    return <div className="h-64 animate-pulse rounded-xl border border-[var(--line)] bg-[var(--surface)]" />;
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-mono text-xs font-semibold text-[var(--emerald-accent)] uppercase">
            Dec 22, 2026 → Feb 6, 2027
          </p>
          <h2 className="text-2xl font-bold tracking-tight">46-Day Sprint Checklist</h2>
        </div>
        <span className="font-mono text-sm font-semibold">
          {completed} / {total} days ({pct.toFixed(0)}%)
        </span>
      </div>

      <div className="h-2 overflow-hidden rounded-full bg-[var(--surface-muted)]">
        <div
          className="h-full rounded-full bg-[var(--emerald-accent)] transition-all"
          style={{ width: `${pct}%` }}
        />
      </div>

      <div className="space-y-2.5">
        {days.map((d) => {
          const isDone = Boolean(doneMap[d.id]);
          return (
            <div
              key={d.id}
              className={`flex items-start gap-3 rounded-xl border p-4 transition ${
                isDone
                  ? "border-[var(--emerald-accent)]/40 bg-[var(--emerald-accent)]/5 opacity-80"
                  : "border-[var(--line)] bg-[var(--surface)]"
              }`}
            >
              <button
                type="button"
                onClick={() => void toggle(d.id)}
                aria-label={`Mark ${d.id} complete`}
                className="mt-0.5 shrink-0 text-[var(--ink)]"
              >
                {isDone ? (
                  <CheckSquare className="h-5 w-5 text-[var(--emerald-accent)]" />
                ) : (
                  <Square className="h-5 w-5 text-[var(--ink-muted)]" />
                )}
              </button>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-bold">{d.id}</span>
                  <span className="rounded bg-[var(--surface-muted)] px-2 py-0.5 font-mono text-[11px] text-[var(--ink-muted)]">
                    {d.date}
                  </span>
                </div>
                <p className={`mt-1 text-sm ${isDone ? "line-through" : "font-medium"}`}>
                  {d.focus.replaceAll("`", "").replaceAll("**", "")}
                </p>
                <p className="mt-0.5 text-xs text-[var(--ink-muted)]">
                  Checkpoint: {d.checkpoint.replaceAll("`", "").replaceAll("**", "")}
                </p>
                {d.subjects.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {d.subjects.map((sid) => (
                      <Link
                        key={sid}
                        href={`/subjects/${sid}/`}
                        className="rounded border border-[var(--line)] px-2 py-0.5 font-mono text-[10px] font-semibold hover:bg-[var(--surface-muted)]"
                      >
                        Open Note →
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
