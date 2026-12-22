"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, ChevronDown, ChevronRight, Layers, Search } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { MathText } from "@/components/MathText";
import { useStudioStore } from "@/lib/store";
import type { NoteBlock, SubjectNotes } from "@/lib/types";

const FILTER_CHIPS = [
  { id: "all", label: "All Sections" },
  { id: "formula", label: "Formulas" },
  { id: "trap", label: "Traps" },
  { id: "example", label: "Examples" },
  { id: "delta", label: "2027 Delta" },
] as const;

export function SubjectReaderClient({ subjectId }: { subjectId: string }) {
  const setSelectedSubjectId = useStudioStore((s) => s.setSelectedSubjectId);
  const { data: note, isLoading } = useQuery<SubjectNotes>({
    queryKey: ["note", subjectId],
    queryFn: async () => (await fetch(`/data/notes/${subjectId}.json`)).json(),
  });

  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<string>("all");
  const [collapsed, setCollapsed] = useState<Record<string, boolean>>({});

  const visibleSections = useMemo(() => {
    if (!note) return [];
    const q = query.trim().toLowerCase();
    return note.sections.filter((sec) => {
      if (filter !== "all" && sec.tag !== filter) {
        if (filter === "formula") {
          const hasFormula = sec.blocks.some((b) => b.type === "formula");
          if (!hasFormula) return false;
        } else {
          return false;
        }
      }
      if (!q) return true;
      if (sec.title.toLowerCase().includes(q)) return true;
      return sec.blocks.some((b) => JSON.stringify(b).toLowerCase().includes(q));
    });
  }, [note, query, filter]);

  if (isLoading || !note) {
    return <div className="h-72 animate-pulse rounded-xl border border-[var(--line)] bg-[var(--surface)]" />;
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <Link
            href="/subjects/"
            className="inline-flex items-center gap-1 text-xs font-medium text-[var(--ink-muted)] hover:text-[var(--ink)]"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> All Subjects
          </Link>
          <h2 className="mt-1 text-2xl font-bold tracking-tight">{note.title}</h2>
          <p className="mt-1 text-xs text-[var(--ink-muted)]">
            {note.source_file} · ~{note.marks} marks · {note.section_count} sections · {note.card_count} flashcards
          </p>
        </div>
        <Link
          href="/flashcards/"
          onClick={() => setSelectedSubjectId(note.id)}
          className="inline-flex shrink-0 items-center gap-2 rounded-lg bg-[var(--ink)] px-4 py-2 text-xs font-semibold text-[var(--paper)] hover:opacity-90"
        >
          <Layers className="h-3.5 w-3.5" /> Drill {note.code} Cards
        </Link>
      </div>

      {note.status_2027 !== "UNCHANGED" && (
        <div className="rounded-xl border border-[var(--amber-accent)]/40 bg-[var(--amber-accent)]/10 px-4 py-3 text-xs leading-relaxed">
          <strong className="font-mono uppercase">{note.status_2027} in 2027:</strong> {note.delta_note}
        </div>
      )}

      {/* Search + filter chips */}
      <div className="sticky top-[57px] z-20 space-y-2.5 rounded-xl border border-[var(--line)] bg-[var(--surface)]/95 p-3 backdrop-blur lg:top-3">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--ink-muted)]" />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search formulas, terms, traps..."
            className="w-full rounded-lg border border-[var(--line)] bg-[var(--paper)] py-2 pl-9 pr-3 text-sm outline-none focus:border-[var(--ink)]"
          />
        </div>
        <div className="flex flex-wrap gap-1.5">
          {FILTER_CHIPS.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => setFilter(c.id)}
              className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                filter === c.id
                  ? "bg-[var(--ink)] text-[var(--paper)]"
                  : "bg-[var(--surface-muted)] text-[var(--ink-muted)] hover:text-[var(--ink)]"
              }`}
            >
              {c.label}
            </button>
          ))}
        </div>
      </div>

      {/* Sections */}
      <div className="space-y-3">
        {visibleSections.length === 0 ? (
          <p className="rounded-xl border border-dashed border-[var(--line)] bg-[var(--surface)] p-8 text-center text-sm text-[var(--ink-muted)]">
            No matching sections found.
          </p>
        ) : (
          visibleSections.map((sec) => {
            const isClosed = Boolean(collapsed[sec.id]);
            return (
              <section
                key={sec.id}
                className="overflow-hidden rounded-xl border border-[var(--line)] bg-[var(--surface)]"
              >
                <button
                  type="button"
                  onClick={() => setCollapsed((p) => ({ ...p, [sec.id]: !p[sec.id] }))}
                  className="flex w-full items-center justify-between gap-2 px-4 py-3 text-left hover:bg-[var(--surface-muted)]/60"
                >
                  <div className="flex items-center gap-2">
                    {isClosed ? (
                      <ChevronRight className="h-4 w-4 text-[var(--ink-muted)]" />
                    ) : (
                      <ChevronDown className="h-4 w-4 text-[var(--ink-muted)]" />
                    )}
                    <h3 className="text-sm font-bold sm:text-base">{sec.title}</h3>
                  </div>
                  {sec.tag !== "core" && (
                    <span className="rounded-full bg-[var(--surface-muted)] px-2 py-0.5 font-mono text-[10px] font-semibold uppercase text-[var(--ink-muted)]">
                      {sec.tag}
                    </span>
                  )}
                </button>

                {!isClosed && (
                  <div className="space-y-2.5 border-t border-[var(--line)] px-4 py-4 text-sm leading-relaxed">
                    {sec.blocks.map((block, idx) => (
                      <BlockRenderer key={idx} block={block} />
                    ))}
                  </div>
                )}
              </section>
            );
          })
        )}
      </div>
    </div>
  );
}

function BlockRenderer({ block }: { block: NoteBlock }) {
  if (block.type === "formula") {
    return (
      <div className="overflow-x-auto rounded-lg border border-[var(--emerald-accent)]/30 bg-[var(--emerald-accent)]/5 px-3 py-2">
        <MathText text={`\\[${block.content}\\]`} />
      </div>
    );
  }
  if (block.type === "code") {
    return (
      <pre className="overflow-x-auto rounded-lg bg-[#0e131a] p-3 font-mono text-xs leading-relaxed text-[#e6edf3]">
        <code>{block.content}</code>
      </pre>
    );
  }
  if (block.type === "table") {
    return (
      <div className="overflow-x-auto rounded-lg border border-[var(--line)]">
        <table className="w-full min-w-[420px] border-collapse text-left text-xs">
          <thead className="bg-[var(--surface-muted)]">
            <tr>
              {block.headers.map((h, i) => (
                <th key={i} className="border-b border-[var(--line)] px-3 py-2 font-semibold">
                  <MathText text={h} />
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {block.rows.map((r, ri) => (
              <tr key={ri} className="border-b border-[var(--line)] last:border-0">
                {r.map((cell, ci) => (
                  <td key={ci} className="px-3 py-2 align-top">
                    <MathText text={cell} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }
  if (block.type === "trap") {
    return (
      <div className="flex gap-2 rounded-lg border-l-2 border-[var(--crimson-accent)] bg-[var(--crimson-accent)]/6 px-3 py-2">
        <MathText text={block.content} />
      </div>
    );
  }
  if (block.type === "quote") {
    return (
      <blockquote className="border-l-2 border-[var(--amber-accent)] bg-[var(--amber-accent)]/6 px-3 py-2 italic">
        <MathText text={block.content} />
      </blockquote>
    );
  }
  if (block.type === "bullet" || block.type === "example") {
    return (
      <div className="flex gap-2.5 pl-1">
        <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[var(--ink-muted)]" />
        <MathText text={block.content} />
      </div>
    );
  }
  return (
    <p>
      <MathText text={block.content} />
    </p>
  );
}
