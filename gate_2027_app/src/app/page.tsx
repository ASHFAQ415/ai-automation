"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowRight, BookOpen, CalendarCheck, Flame, Layers, ShieldAlert } from "lucide-react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { db, todayKey } from "@/lib/db";
import type { AppManifest, SprintDay } from "@/lib/types";

function daysUntil(isoDate: string): number {
  const target = new Date(`${isoDate}T09:30:00+05:30`).getTime();
  const diff = target - Date.now();
  return Math.max(0, Math.ceil(diff / (1000 * 60 * 60 * 24)));
}

export default function TodayPage() {
  const { data: manifest, isLoading } = useQuery<AppManifest>({
    queryKey: ["manifest"],
    queryFn: async () => (await fetch("/data/manifest.json")).json(),
  });
  const { data: sprint } = useQuery<SprintDay[]>({
    queryKey: ["sprint"],
    queryFn: async () => (await fetch("/data/sprint.json")).json(),
  });

  const [stats, setStats] = useState({
    reviewedToday: 0,
    totalReviewed: 0,
    dueNow: 0,
    bookmarks: 0,
    sprintDone: 0,
    errors: 0,
    bySubject: {} as Record<string, number>,
  });

  useEffect(() => {
    let active = true;
    async function load() {
      const [todayLogs, states, bookmarks, doneDays, errors] = await Promise.all([
        db.reviewLogs.where("dayKey").equals(todayKey()).count(),
        db.cardStates.toArray(),
        db.bookmarks.count(),
        db.sprintProgress.filter((d) => d.done).count(),
        db.errorEntries.count(),
      ]);
      const now = Date.now();
      const bySubject: Record<string, number> = {};
      let due = 0;
      for (const s of states) {
        if (s.reps > 0) bySubject[s.subjectId] = (bySubject[s.subjectId] ?? 0) + 1;
        if (s.dueAt <= now) due += 1;
      }
      if (!active) return;
      setStats({
        reviewedToday: todayLogs,
        totalReviewed: states.length,
        dueNow: due,
        bookmarks,
        sprintDone: doneDays,
        errors,
        bySubject,
      });
    }
    load().catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const daysLeft = useMemo(() => daysUntil(manifest?.exam_date ?? "2027-02-06"), [manifest]);
  const nextSprintDay = sprint?.[stats.sprintDone] ?? sprint?.[0];

  if (isLoading || !manifest) {
    return (
      <div className="space-y-4">
        <div className="h-28 animate-pulse rounded-xl border border-[var(--line)] bg-[var(--surface)]" />
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          {[1, 2, 3, 4].map((n) => (
            <div key={n} className="h-24 animate-pulse rounded-xl border border-[var(--line)] bg-[var(--surface)]" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Hero strip */}
      <section className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-6">
        <div className="flex flex-col gap-5 md:flex-row md:items-end md:justify-between">
          <div>
            <p className="font-mono text-xs font-semibold tracking-wider text-[var(--amber-accent)] uppercase">
              Exam Countdown · IIT Madras
            </p>
            <h2 className="mt-1 text-3xl font-bold tracking-tight sm:text-4xl">
              {daysLeft} days to GATE 2027 CS
            </h2>
            <p className="mt-2 max-w-xl text-sm text-[var(--ink-muted)]">
              {manifest.total_cards.toLocaleString()} unique, source-grounded flashcards compiled from
              your 10 stored subject notes. Zero fabricated PYQs.
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link
              href="/flashcards/"
              className="inline-flex items-center gap-2 rounded-lg bg-[var(--ink)] px-4 py-2.5 text-sm font-semibold text-[var(--paper)] transition hover:opacity-90"
            >
              <Layers className="h-4 w-4" />
              Start Flashcards
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/subjects/"
              className="inline-flex items-center gap-2 rounded-lg border border-[var(--line)] px-4 py-2.5 text-sm font-medium transition hover:bg-[var(--surface-muted)]"
            >
              <BookOpen className="h-4 w-4" />
              Browse Notes
            </Link>
          </div>
        </div>
      </section>

      {/* Metrics row */}
      <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <MetricCard
          label="Reviewed Today"
          value={String(stats.reviewedToday)}
          sub={`${stats.dueNow} due for repeat`}
          icon={Flame}
        />
        <MetricCard
          label="Deck Coverage"
          value={`${stats.totalReviewed} / ${manifest.total_cards.toLocaleString()}`}
          sub={`${((stats.totalReviewed / Math.max(1, manifest.total_cards)) * 100).toFixed(1)}% seen`}
          icon={Layers}
        />
        <MetricCard
          label="46-Day Sprint"
          value={`${stats.sprintDone} / ${manifest.sprint_days}`}
          sub={nextSprintDay ? `Next: ${nextSprintDay.id} (${nextSprintDay.date})` : "Complete"}
          icon={CalendarCheck}
        />
        <MetricCard
          label="Error Book"
          value={String(stats.errors)}
          sub={`${stats.bookmarks} bookmarked cards`}
          icon={ShieldAlert}
        />
      </section>

      {/* Next sprint focus */}
      {nextSprintDay && (
        <section className="flex flex-col gap-3 rounded-xl border border-[var(--line)] bg-[var(--surface)] p-5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="font-mono text-xs font-semibold text-[var(--emerald-accent)] uppercase">
              Current Sprint Target · {nextSprintDay.id} ({nextSprintDay.date})
            </p>
            <p className="mt-1 text-sm font-medium">{nextSprintDay.focus.replaceAll("`", "")}</p>
            <p className="mt-0.5 text-xs text-[var(--ink-muted)]">
              Checkpoint: {nextSprintDay.checkpoint.replaceAll("`", "")}
            </p>
          </div>
          <Link
            href="/sprint/"
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-[var(--line)] px-3.5 py-2 text-xs font-semibold hover:bg-[var(--surface-muted)]"
          >
            Open 46-Day Plan <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </section>
      )}

      {/* Subject matrix */}
      <section>
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-base font-bold">10 Core Subjects (72 + 13 Marks)</h3>
          <Link href="/syllabus/" className="text-xs font-semibold text-[var(--amber-accent)] hover:underline">
            View 2027 Syllabus Deltas →
          </Link>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {manifest.subjects.map((sub) => {
            const seen = stats.bySubject[sub.id] ?? 0;
            const pct = Math.min(100, (seen / Math.max(1, sub.card_count)) * 100);
            return (
              <Link
                key={sub.id}
                href={`/subjects/${sub.id}/`}
                className="group rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4 transition hover:border-[var(--ink)]"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="font-mono text-[11px] font-semibold text-[var(--ink-muted)]">
                      {sub.code} · ~{sub.marks}m
                    </span>
                    <h4 className="mt-0.5 text-sm font-semibold leading-snug group-hover:underline">
                      {sub.title}
                    </h4>
                  </div>
                  <StatusPill status={sub.status_2027} />
                </div>
                <div className="mt-3 flex items-center justify-between text-[11px] text-[var(--ink-muted)]">
                  <span>{sub.card_count} cards</span>
                  <span>
                    {seen} reviewed ({pct.toFixed(0)}%)
                  </span>
                </div>
                <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-[var(--surface-muted)]">
                  <div
                    className="h-full rounded-full bg-[var(--emerald-accent)] transition-all"
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </Link>
            );
          })}
        </div>
      </section>
    </div>
  );
}

function MetricCard({
  label,
  value,
  sub,
  icon: Icon,
}: {
  label: string;
  value: string;
  sub: string;
  icon: React.ComponentType<{ className?: string }>;
}) {
  return (
    <div className="rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4">
      <div className="flex items-center justify-between text-[var(--ink-muted)]">
        <span className="text-xs font-medium">{label}</span>
        <Icon className="h-4 w-4" />
      </div>
      <p className="mt-2 font-mono text-xl font-bold tracking-tight sm:text-2xl">{value}</p>
      <p className="mt-0.5 text-[11px] text-[var(--ink-muted)]">{sub}</p>
    </div>
  );
}

function StatusPill({ status }: { status: string }) {
  const cls =
    status === "REVISED"
      ? "bg-[var(--crimson-accent)]/12 text-[var(--crimson-accent)]"
      : status === "REWORDED"
      ? "bg-[var(--amber-accent)]/15 text-[var(--amber-accent)]"
      : "bg-[var(--surface-muted)] text-[var(--ink-muted)]";
  return (
    <span className={`shrink-0 rounded-full px-2 py-0.5 font-mono text-[10px] font-semibold ${cls}`}>
      {status}
    </span>
  );
}
