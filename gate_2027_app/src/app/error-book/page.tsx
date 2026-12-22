"use client";

import { useQuery } from "@tanstack/react-query";
import { Download, Plus, Trash2, Upload } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { MathText } from "@/components/MathText";
import { db, exportAllData, importAllData, type ErrorEntry } from "@/lib/db";
import type { AppManifest } from "@/lib/types";

export default function ErrorBookPage() {
  const { data: manifest } = useQuery<AppManifest>({
    queryKey: ["manifest"],
    queryFn: async () => (await fetch("/data/manifest.json")).json(),
  });

  const [entries, setEntries] = useState<ErrorEntry[]>([]);
  const [subjectId, setSubjectId] = useState("01_Engineering_Mathematics");
  const [topic, setTopic] = useState("");
  const [question, setQuestion] = useState("");
  const [mistake, setMistake] = useState("");
  const [fix, setFix] = useState("");
  const [status, setStatus] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const refresh = async () => {
    const rows = await db.errorEntries.orderBy("createdAt").reverse().toArray();
    setEntries(rows);
  };

  useEffect(() => {
    void refresh();
  }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || !fix.trim()) return;
    await db.errorEntries.add({
      subjectId,
      topic: topic.trim() || "General",
      question: question.trim(),
      mistake: mistake.trim() || "Needs review",
      fix: fix.trim(),
      createdAt: Date.now(),
    });
    setTopic("");
    setQuestion("");
    setMistake("");
    setFix("");
    await refresh();
    setStatus("Saved to local Error Book.");
  };

  const handleDelete = async (id?: number) => {
    if (id === undefined) return;
    await db.errorEntries.delete(id);
    await refresh();
  };

  const handleExport = async () => {
    const json = await exportAllData();
    const blob = new Blob([json], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `gate2027-backup-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
    setStatus("Backup exported.");
  };

  const handleImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      await importAllData(text);
      await refresh();
      setStatus("Backup restored successfully.");
    } catch (err) {
      setStatus(`Import failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      e.target.value = "";
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-mono text-xs font-semibold text-[var(--crimson-accent)] uppercase">
            Local Mistake Autopsy & Backup
          </p>
          <h2 className="text-2xl font-bold tracking-tight">Personal Error Book</h2>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => void handleExport()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-xs font-semibold hover:bg-[var(--surface-muted)]"
          >
            <Download className="h-3.5 w-3.5" /> Export JSON
          </button>
          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-xs font-semibold hover:bg-[var(--surface-muted)]"
          >
            <Upload className="h-3.5 w-3.5" /> Import JSON
          </button>
          <input ref={fileRef} type="file" accept="application/json" onChange={handleImport} className="hidden" />
        </div>
      </div>

      {status && (
        <div className="rounded-lg border border-[var(--emerald-accent)]/40 bg-[var(--emerald-accent)]/10 px-4 py-2 text-xs font-medium">
          {status}
        </div>
      )}

      {/* Add form */}
      <form
        onSubmit={handleAdd}
        className="space-y-3 rounded-xl border border-[var(--line)] bg-[var(--surface)] p-5"
      >
        <h3 className="text-sm font-bold">Log a Real Mistake</h3>
        <div className="grid gap-3 sm:grid-cols-2">
          <select
            value={subjectId}
            onChange={(e) => setSubjectId(e.target.value)}
            className="rounded-lg border border-[var(--line)] bg-[var(--paper)] px-3 py-2 text-sm outline-none"
          >
            {manifest?.subjects.map((s) => (
              <option key={s.id} value={s.id}>
                {s.code} · {s.short_title}
              </option>
            ))}
          </select>
          <input
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Topic (e.g., B+ tree order, TCP Reno)"
            className="rounded-lg border border-[var(--line)] bg-[var(--paper)] px-3 py-2 text-sm outline-none"
          />
        </div>
        <textarea
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Question or concept summary..."
          rows={2}
          required
          className="w-full rounded-lg border border-[var(--line)] bg-[var(--paper)] px-3 py-2 text-sm outline-none"
        />
        <div className="grid gap-3 sm:grid-cols-2">
          <input
            value={mistake}
            onChange={(e) => setMistake(e.target.value)}
            placeholder="What went wrong?"
            className="rounded-lg border border-[var(--line)] bg-[var(--paper)] px-3 py-2 text-sm outline-none"
          />
          <input
            value={fix}
            onChange={(e) => setFix(e.target.value)}
            placeholder="Correct rule / takeaway"
            required
            className="rounded-lg border border-[var(--line)] bg-[var(--paper)] px-3 py-2 text-sm outline-none"
          />
        </div>
        <button
          type="submit"
          className="inline-flex items-center gap-1.5 rounded-lg bg-[var(--ink)] px-4 py-2 text-xs font-semibold text-[var(--paper)] hover:opacity-90"
        >
          <Plus className="h-3.5 w-3.5" /> Save Error Entry
        </button>
      </form>

      {/* Entries */}
      <div className="space-y-3">
        {entries.length === 0 ? (
          <div className="rounded-xl border border-dashed border-[var(--line)] bg-[var(--surface)] p-10 text-center text-sm text-[var(--ink-muted)]">
            Your Error Book is empty. Flag tricky flashcards or log wrong mock questions here.
          </div>
        ) : (
          entries.map((entry) => (
            <div
              key={entry.id}
              className="rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="space-y-1 text-sm">
                  <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] text-[var(--ink-muted)]">
                    <span className="font-semibold text-[var(--crimson-accent)]">
                      {entry.subjectId.slice(0, 2)}
                    </span>
                    <span>{entry.topic}</span>
                  </div>
                  <p className="font-medium">
                    <MathText text={entry.question} />
                  </p>
                  <p className="text-xs text-[var(--ink-muted)]">
                    <strong>Mistake:</strong> {entry.mistake}
                  </p>
                  <p className="text-xs text-[var(--emerald-accent)]">
                    <strong>Fix:</strong> <MathText text={entry.fix} />
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => void handleDelete(entry.id)}
                  aria-label="Delete error entry"
                  className="shrink-0 rounded-lg p-1.5 text-[var(--ink-muted)] hover:bg-[var(--surface-muted)] hover:text-[var(--crimson-accent)]"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
