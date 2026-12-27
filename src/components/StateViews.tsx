interface ErrorBannerProps {
  message: string;
  onRetry?: () => void;
}

export function ErrorBanner({ message, onRetry }: ErrorBannerProps) {
  return (
    <div
      role="alert"
      className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-rose-500/30 bg-rose-950/30 px-4 py-3 text-xs text-rose-200"
    >
      <div className="flex items-center gap-2.5">
        <span className="inline-flex h-2 w-2 rounded-full bg-rose-400" />
        <span className="font-mono">{message}</span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="rounded-md border border-rose-400/40 bg-rose-500/15 px-3 py-1 font-mono text-[11px] font-semibold text-rose-100 transition hover:bg-rose-500/25"
        >
          Retry
        </button>
      )}
    </div>
  );
}

export function SkeletonRows({ rows = 4 }: { rows?: number }) {
  return (
    <div className="space-y-2.5" aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="h-14 animate-pulse rounded-lg border border-white/5 bg-white/[0.03]"
        />
      ))}
    </div>
  );
}

export function EmptyPanel({
  title,
  subtitle,
  actionLabel,
  onAction,
}: {
  title: string;
  subtitle?: string;
  actionLabel?: string;
  onAction?: () => void;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-white/10 bg-white/[0.015] px-6 py-10 text-center">
      <p className="text-sm font-semibold text-slate-200">{title}</p>
      {subtitle && <p className="mt-1 max-w-md text-xs text-slate-400">{subtitle}</p>}
      {actionLabel && onAction && (
        <button
          type="button"
          onClick={onAction}
          className="mt-4 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-3.5 py-1.5 text-xs font-semibold text-emerald-300 transition hover:bg-emerald-500/25"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}
