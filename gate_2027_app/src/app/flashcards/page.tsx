"use client";

import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  Bookmark,
  BookmarkCheck,
  RotateCw,
  Shuffle,
  Sparkles,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { MathText } from "@/components/MathText";
import { db, todayKey } from "@/lib/db";
import { createInitialCardState, formatInterval, scheduleNext, type CardState, type Rating } from "@/lib/sm2";
import { useStudioStore } from "@/lib/store";
import type { AppManifest, CardType, Flashcard } from "@/lib/types";

const CARD_TYPES: { id: CardType; label: string }[] = [
  { id: "concept", label: "Concept" },
  { id: "formula", label: "Formula" },
  { id: "table", label: "Table" },
  { id: "trap", label: "Trap" },
  { id: "example", label: "Example" },
  { id: "cloze", label: "Cloze" },
];

export default function FlashcardsPage() {
  const {
    selectedSubjectId,
    setSelectedSubjectId,
    selectedCardTypes,
    toggleCardType,
    deltaOnly,
    setDeltaOnly,
    bookmarkedOnly,
    setBookmarkedOnly,
    resetFilters,
  } = useStudioStore();

  const { data: manifest } = useQuery<AppManifest>({
    queryKey: ["manifest"],
    queryFn: async () => (await fetch("/data/manifest.json")).json(),
  });

  const { data: deck, isLoading } = useQuery<Flashcard[]>({
    queryKey: ["cards", selectedSubjectId],
    enabled: Boolean(selectedSubjectId),
    queryFn: async () => {
      if (selectedSubjectId === "ALL") {
        const ids = manifest?.subjects.map((s) => s.id) ?? [];
        const chunks = await Promise.all(
          ids.map((id) => fetch(`/data/cards/${id}.json`).then((r) => r.json() as Promise<Flashcard[]>))
        );
        return chunks.flat();
      }
      return (await fetch(`/data/cards/${selectedSubjectId}.json`)).json();
    },
  });

  const [statesMap, setStatesMap] = useState<Map<string, CardState>>(new Map());
  const [bookmarksSet, setBookmarksSet] = useState<Set<string>>(new Set());
  const [sessionIdx, setSessionIdx] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [shuffleSeed, setShuffleSeed] = useState(0);
  const [sessionCount, setSessionCount] = useState(0);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function load() {
      const [states, bms] = await Promise.all([db.cardStates.toArray(), db.bookmarks.toArray()]);
      if (!active) return;
      setStatesMap(new Map(states.map((s) => [s.cardId, s])));
      setBookmarksSet(new Set(bms.map((b) => b.cardId)));
    }
    load().catch(() => {});
    return () => {
      active = false;
    };
  }, [selectedSubjectId]);

  const queue = useMemo(() => {
    if (!deck) return [];
    const now = Date.now();
    let list = deck.filter((c) => {
      if (selectedCardTypes.length && !selectedCardTypes.includes(c.card_type)) return false;
      if (deltaOnly && !c.tags.includes("2027-delta")) return false;
      if (bookmarkedOnly && !bookmarksSet.has(c.id)) return false;
      return true;
    });
    // Prioritize due cards first, then unseen cards, then later cards.
    if (shuffleSeed > 0) {
      list = [...list].sort((a, b) => hashSort(a.id, shuffleSeed) - hashSort(b.id, shuffleSeed));
    } else {
      list = [...list].sort((a, b) => {
        const sa = statesMap.get(a.id);
        const sb = statesMap.get(b.id);
        const pa = !sa ? 1 : sa.dueAt <= now ? 0 : 2;
        const pb = !sb ? 1 : sb.dueAt <= now ? 0 : 2;
        return pa - pb;
      });
    }
    return list;
  }, [deck, selectedCardTypes, deltaOnly, bookmarkedOnly, bookmarksSet, statesMap, shuffleSeed]);

  const current = queue[sessionIdx % Math.max(1, queue.length)];
  const currentState = current ? statesMap.get(current.id) : undefined;
  const isBookmarked = current ? bookmarksSet.has(current.id) : false;

  const flash = useCallback((msg: string) => {
    setToast(msg);
    setTimeout(() => setToast((cur) => (cur === msg ? null : cur)), 1600);
  }, []);

  const handleRate = useCallback(
    async (rating: Rating) => {
      if (!current) return;
      const base = statesMap.get(current.id) ?? createInitialCardState(current.id, current.subject_id);
      const next = scheduleNext(base, rating);
      await db.cardStates.put(next);
      await db.reviewLogs.add({
        cardId: current.id,
        subjectId: current.subject_id,
        rating,
        reviewedAt: Date.now(),
        dayKey: todayKey(),
      });
      setStatesMap((prev) => {
        const copy = new Map(prev);
        copy.set(current.id, next);
        return copy;
      });
      setSessionCount((n) => n + 1);
      setFlipped(false);
      setSessionIdx((i) => i + 1);
    },
    [current, statesMap]
  );

  const handleToggleBookmark = useCallback(async () => {
    if (!current) return;
    if (bookmarksSet.has(current.id)) {
      await db.bookmarks.delete(current.id);
      setBookmarksSet((prev) => {
        const copy = new Set(prev);
        copy.delete(current.id);
        return copy;
      });
      flash("Removed bookmark");
    } else {
      await db.bookmarks.put({ cardId: current.id, subjectId: current.subject_id, createdAt: Date.now() });
      setBookmarksSet((prev) => {
        const copy = new Set(prev);
        copy.add(current.id);
        return copy;
      });
      flash("Bookmarked card");
    }
  }, [current, bookmarksSet, flash]);

  const handleSendToErrorBook = useCallback(async () => {
    if (!current) return;
    await db.errorEntries.add({
      subjectId: current.subject_id,
      topic: current.section,
      question: current.front,
      mistake: "Flagged during flashcard review",
      fix: current.back,
      createdAt: Date.now(),
    });
    flash("Added to Error Book");
  }, [current, flash]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement) return;
      if (e.code === "Space" || e.code === "Enter") {
        e.preventDefault();
        setFlipped((f) => !f);
      } else if (flipped && e.key >= "1" && e.key <= "4") {
        void handleRate(Number(e.key) as Rating);
      } else if (e.key.toLowerCase() === "b") {
        void handleToggleBookmark();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [flipped, handleRate, handleToggleBookmark]);

  const previews = useMemo(() => {
    if (!current) return null;
    const base = currentState ?? createInitialCardState(current.id, current.subject_id);
    return {
      1: formatInterval(scheduleNext(base, 1).intervalDays),
      2: formatInterval(scheduleNext(base, 2).intervalDays),
      3: formatInterval(scheduleNext(base, 3).intervalDays),
      4: formatInterval(scheduleNext(base, 4).intervalDays),
    };
  }, [current, currentState]);

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-mono text-xs font-semibold text-[var(--emerald-accent)] uppercase">
            SM-2 Spaced Repetition
          </p>
          <h2 className="text-2xl font-bold tracking-tight">Flashcard Studio</h2>
        </div>
        <div className="flex items-center gap-2 text-xs text-[var(--ink-muted)]">
          <span className="rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-1.5 font-mono">
            {queue.length.toLocaleString()} matching
          </span>
          <span className="rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-1.5 font-mono">
            {sessionCount} done today
          </span>
        </div>
      </div>

      {/* Controls */}
      <section className="space-y-3 rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4">
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={selectedSubjectId}
            onChange={(e) => {
              setSelectedSubjectId(e.target.value);
              setSessionIdx(0);
              setFlipped(false);
            }}
            className="rounded-lg border border-[var(--line)] bg-[var(--paper)] px-3 py-2 text-sm font-medium outline-none focus:border-[var(--ink)]"
          >
            <option value="ALL">All 10 Subjects ({manifest?.total_cards.toLocaleString() ?? "—"})</option>
            {manifest?.subjects.map((s) => (
              <option key={s.id} value={s.id}>
                {s.code} · {s.short_title} ({s.card_count})
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={() => {
              setShuffleSeed((s) => s + 1);
              setSessionIdx(0);
              setFlipped(false);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--line)] px-3 py-2 text-xs font-semibold hover:bg-[var(--surface-muted)]"
          >
            <Shuffle className="h-3.5 w-3.5" /> Shuffle
          </button>

          <button
            type="button"
            onClick={() => {
              setDeltaOnly(!deltaOnly);
              setSessionIdx(0);
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-semibold transition ${
              deltaOnly
                ? "border-[var(--amber-accent)] bg-[var(--amber-accent)]/15 text-[var(--amber-accent)]"
                : "border-[var(--line)] hover:bg-[var(--surface-muted)]"
            }`}
          >
            <Sparkles className="h-3.5 w-3.5" /> 2027 Deltas
          </button>

          <button
            type="button"
            onClick={() => {
              setBookmarkedOnly(!bookmarkedOnly);
              setSessionIdx(0);
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-semibold transition ${
              bookmarkedOnly
                ? "border-[var(--ink)] bg-[var(--ink)] text-[var(--paper)]"
                : "border-[var(--line)] hover:bg-[var(--surface-muted)]"
            }`}
          >
            <Bookmark className="h-3.5 w-3.5" /> Bookmarked
          </button>

          {(selectedCardTypes.length > 0 || deltaOnly || bookmarkedOnly) && (
            <button
              type="button"
              onClick={resetFilters}
              className="text-xs font-medium text-[var(--ink-muted)] underline hover:text-[var(--ink)]"
            >
              Clear filters
            </button>
          )}
        </div>

        <div className="flex flex-wrap gap-1.5">
          {CARD_TYPES.map((t) => {
            const active = selectedCardTypes.includes(t.id);
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => {
                  toggleCardType(t.id);
                  setSessionIdx(0);
                  setFlipped(false);
                }}
                className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                  active
                    ? "bg-[var(--ink)] text-[var(--paper)]"
                    : "bg-[var(--surface-muted)] text-[var(--ink-muted)] hover:text-[var(--ink)]"
                }`}
              >
                {t.label}
              </button>
            );
          })}
        </div>
      </section>

      {/* Flashcard stage */}
      {isLoading ? (
        <div className="h-80 animate-pulse rounded-2xl border border-[var(--line)] bg-[var(--surface)]" />
      ) : !current ? (
        <div className="rounded-2xl border border-dashed border-[var(--line)] bg-[var(--surface)] p-12 text-center">
          <p className="text-sm font-medium">No flashcards match these filters.</p>
          <button
            type="button"
            onClick={resetFilters}
            className="mt-3 rounded-lg bg-[var(--ink)] px-4 py-2 text-xs font-semibold text-[var(--paper)]"
          >
            Reset filters
          </button>
        </div>
      ) : (
        <div className="space-y-4">
          <motion.div
            key={current.id + (flipped ? "-back" : "-front")}
            initial={{ opacity: 0.65, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18 }}
            onClick={() => setFlipped((f) => !f)}
            role="button"
            tabIndex={0}
            className="flex min-h-[290px] cursor-pointer flex-col justify-between rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-6 shadow-sm transition hover:border-[var(--ink)] sm:min-h-[330px] sm:p-8"
          >
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--ink-muted)]">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="rounded bg-[var(--surface-muted)] px-2 py-0.5 font-mono font-semibold text-[var(--ink)]">
                  {current.subject_code}
                </span>
                <span className="rounded bg-[var(--surface-muted)] px-2 py-0.5 capitalize">
                  {current.card_type}
                </span>
                <span className="rounded bg-[var(--surface-muted)] px-2 py-0.5">
                  {current.section}
                </span>
              </div>
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    void handleToggleBookmark();
                  }}
                  aria-label="Bookmark card"
                  className="rounded-lg p-1.5 hover:bg-[var(--surface-muted)]"
                >
                  {isBookmarked ? (
                    <BookmarkCheck className="h-4 w-4 text-[var(--amber-accent)]" />
                  ) : (
                    <Bookmark className="h-4 w-4" />
                  )}
                </button>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    void handleSendToErrorBook();
                  }}
                  aria-label="Send to Error Book"
                  className="rounded-lg p-1.5 hover:bg-[var(--surface-muted)]"
                >
                  <AlertTriangle className="h-4 w-4" />
                </button>
              </div>
            </div>

            <div className="my-6 text-base leading-relaxed sm:text-lg">
              {!flipped ? (
                <MathText text={current.front} />
              ) : (
                <div className="space-y-3">
                  <p className="font-mono text-[11px] font-semibold tracking-wider text-[var(--emerald-accent)] uppercase">
                    Answer
                  </p>
                  <MathText text={current.back} />
                </div>
              )}
            </div>

            <div className="flex items-center justify-between border-t border-[var(--line)] pt-3 text-[11px] text-[var(--ink-muted)]">
              <span className="font-mono">{current.source_file}</span>
              <span className="inline-flex items-center gap-1 font-medium">
                <RotateCw className="h-3 w-3" />
                {flipped ? "Rate below (keys 1–4)" : "Tap or press Space to reveal"}
              </span>
            </div>
          </motion.div>

          {/* Rating buttons */}
          {!flipped ? (
            <button
              type="button"
              onClick={() => setFlipped(true)}
              className="w-full rounded-xl bg-[var(--ink)] py-3.5 text-sm font-semibold text-[var(--paper)] transition hover:opacity-90"
            >
              Show Answer <span className="ml-1 font-mono text-xs opacity-70">(Space)</span>
            </button>
          ) : (
            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              {(
                [
                  { r: 1 as Rating, label: "Again", cls: "border-[var(--crimson-accent)] text-[var(--crimson-accent)]" },
                  { r: 2 as Rating, label: "Hard", cls: "border-[var(--amber-accent)] text-[var(--amber-accent)]" },
                  { r: 3 as Rating, label: "Good", cls: "border-[var(--emerald-accent)] text-[var(--emerald-accent)]" },
                  { r: 4 as Rating, label: "Easy", cls: "border-[var(--ink)] text-[var(--ink)]" },
                ] as const
              ).map((btn) => (
                <button
                  key={btn.r}
                  type="button"
                  onClick={() => void handleRate(btn.r)}
                  className={`rounded-xl border-2 bg-[var(--surface)] py-3 text-sm font-semibold transition hover:bg-[var(--surface-muted)] ${btn.cls}`}
                >
                  <div>
                    {btn.label} <span className="font-mono text-xs opacity-70">({btn.r})</span>
                  </div>
                  <div className="mt-0.5 font-mono text-[11px] opacity-80">
                    {previews?.[btn.r]}
                  </div>
                </button>
              ))}
            </div>
          )}

          {toast && (
            <div className="fixed bottom-20 left-1/2 z-40 -translate-x-1/2 rounded-full bg-[var(--ink)] px-4 py-1.5 text-xs font-semibold text-[var(--paper)] shadow-lg lg:bottom-8">
              {toast}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function hashSort(id: string, seed: number): number {
  let h = seed * 2654435761;
  for (let i = 0; i < id.length; i++) h = Math.imul(h ^ id.charCodeAt(i), 16777619);
  return h >>> 0;
}
