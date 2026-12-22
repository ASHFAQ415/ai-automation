"use client";

import katex from "katex";
import React, { useMemo } from "react";

interface MathTextProps {
  text: string;
  className?: string;
}

type Token =
  | { type: "text"; value: string }
  | { type: "math-inline"; value: string }
  | { type: "math-block"; value: string }
  | { type: "code"; value: string }
  | { type: "bold"; value: string }
  | { type: "italic"; value: string };

const TOKEN_RE =
  /(\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)|`[^`]+`|\*\*[^*]+\*\*|_[^_]+_)/g;

function tokenize(input: string): Token[] {
  const out: Token[] = [];
  let last = 0;
  for (const m of input.matchAll(TOKEN_RE)) {
    const idx = m.index ?? 0;
    if (idx > last) out.push({ type: "text", value: input.slice(last, idx) });
    const raw = m[0];
    if (raw.startsWith("\\[") && raw.endsWith("\\]")) {
      out.push({ type: "math-block", value: raw.slice(2, -2).trim() });
    } else if (raw.startsWith("\\(") && raw.endsWith("\\)")) {
      out.push({ type: "math-inline", value: raw.slice(2, -2).trim() });
    } else if (raw.startsWith("`") && raw.endsWith("`")) {
      out.push({ type: "code", value: raw.slice(1, -1) });
    } else if (raw.startsWith("**") && raw.endsWith("**")) {
      out.push({ type: "bold", value: raw.slice(2, -2) });
    } else if (raw.startsWith("_") && raw.endsWith("_")) {
      out.push({ type: "italic", value: raw.slice(1, -1) });
    }
    last = idx + raw.length;
  }
  if (last < input.length) out.push({ type: "text", value: input.slice(last) });
  return out;
}

function renderKatex(expr: string, displayMode: boolean): string {
  try {
    return katex.renderToString(expr, { displayMode, throwOnError: false, strict: "ignore" });
  } catch {
    return expr;
  }
}

export function MathText({ text, className = "" }: MathTextProps) {
  const tokens = useMemo(() => tokenize(text), [text]);

  return (
    <span className={className}>
      {tokens.map((tok, i) => {
        if (tok.type === "math-block") {
          return (
            <span
              key={i}
              className="block my-2 overflow-x-auto"
              dangerouslySetInnerHTML={{ __html: renderKatex(tok.value, true) }}
            />
          );
        }
        if (tok.type === "math-inline") {
          return (
            <span
              key={i}
              className="mx-0.5 inline-block align-middle"
              dangerouslySetInnerHTML={{ __html: renderKatex(tok.value, false) }}
            />
          );
        }
        if (tok.type === "code") {
          return (
            <code
              key={i}
              className="rounded bg-[var(--surface-muted)] px-1.5 py-0.5 font-mono text-[0.88em] text-[var(--ink)]"
            >
              {tok.value}
            </code>
          );
        }
        if (tok.type === "bold") {
          return (
            <strong key={i} className="font-semibold text-[var(--ink)]">
              <MathText text={tok.value} />
            </strong>
          );
        }
        if (tok.type === "italic") {
          return (
            <em key={i} className="italic">
              {tok.value}
            </em>
          );
        }
        return <React.Fragment key={i}>{tok.value}</React.Fragment>;
      })}
    </span>
  );
}
