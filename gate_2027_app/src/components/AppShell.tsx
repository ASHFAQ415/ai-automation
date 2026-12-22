"use client";

import {
  AlertTriangle,
  BookOpen,
  CalendarCheck,
  FileCheck2,
  Home,
  Layers,
  Moon,
  Sun,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useStudioStore } from "@/lib/store";

const NAV_ITEMS = [
  { href: "/", label: "Today", icon: Home },
  { href: "/flashcards/", label: "Flashcards", icon: Layers },
  { href: "/subjects/", label: "Notes", icon: BookOpen },
  { href: "/syllabus/", label: "Syllabus", icon: FileCheck2 },
  { href: "/sprint/", label: "46-Day", icon: CalendarCheck },
  { href: "/error-book/", label: "Errors", icon: AlertTriangle },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { theme, toggleTheme } = useStudioStore();

  const isActive = (href: string) => {
    if (href === "/") return pathname === "/";
    return pathname.startsWith(href.replace(/\/$/, ""));
  };

  return (
    <div className="min-h-screen bg-[var(--paper)] text-[var(--ink)]">
      {/* Desktop sidebar */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-60 flex-col border-r border-[var(--line)] bg-[var(--surface)] lg:flex">
        <div className="border-b border-[var(--line)] px-5 py-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-mono text-[11px] font-semibold tracking-wider text-[var(--emerald-accent)] uppercase">
                Offline Studio
              </p>
              <h1 className="text-lg font-bold tracking-tight">GATE 2027 CS</h1>
            </div>
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle color theme"
              className="rounded-lg border border-[var(--line)] p-2 text-[var(--ink-muted)] transition hover:bg-[var(--surface-muted)] hover:text-[var(--ink)]"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
          <p className="mt-1.5 text-xs text-[var(--ink-muted)]">
            IIT Madras · Feb 6, 2027
          </p>
        </div>

        <nav className="flex-1 space-y-1 p-3">
          {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
            const active = isActive(href);
            return (
              <Link
                key={href}
                href={href}
                className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                  active
                    ? "bg-[var(--ink)] text-[var(--paper)]"
                    : "text-[var(--ink-muted)] hover:bg-[var(--surface-muted)] hover:text-[var(--ink)]"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-[var(--line)] px-5 py-4 text-xs text-[var(--ink-muted)]">
          <div className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full bg-[var(--emerald-accent)]" />
            <span>100% local · IndexedDB</span>
          </div>
        </div>
      </aside>

      {/* Mobile top bar */}
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-[var(--line)] bg-[var(--surface)]/95 px-4 py-3 backdrop-blur lg:hidden">
        <div>
          <h1 className="text-base font-bold tracking-tight">GATE 2027 CS</h1>
          <p className="text-[11px] text-[var(--ink-muted)]">Local · Offline Flashcards</p>
        </div>
        <button
          type="button"
          onClick={toggleTheme}
          aria-label="Toggle color theme"
          className="rounded-lg border border-[var(--line)] p-2 text-[var(--ink-muted)]"
        >
          {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>
      </header>

      {/* Main content */}
      <main className="pb-24 lg:pb-10 lg:pl-60">
        <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6 lg:px-8">{children}</div>
      </main>

      {/* Mobile bottom nav */}
      <nav className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-6 border-t border-[var(--line)] bg-[var(--surface)]/95 backdrop-blur lg:hidden">
        {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
          const active = isActive(href);
          return (
            <Link
              key={href}
              href={href}
              className={`flex flex-col items-center justify-center gap-1 py-2 text-[10px] font-medium ${
                active ? "text-[var(--ink)]" : "text-[var(--ink-muted)]"
              }`}
            >
              <Icon className="h-4 w-4" />
              <span>{label}</span>
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
