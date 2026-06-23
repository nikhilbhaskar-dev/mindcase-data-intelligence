import {
  Activity,
  CheckCircle2,
  Database,
  Loader2,
  RefreshCw,
  Sparkles,
  X,
} from "lucide-react";

export default function Navbar({
  overview,
  runningPipeline,
  generatingReport,
  pipelineBanner,
  onRunPipeline,
  onGenerateReport,
  onDismissBanner,
}) {
  const dbLabel = overview?.db_backend || "Connecting...";
  const isConnected = Boolean(overview?.db_backend);

  return (
    <header className="sticky top-0 z-30 border-b border-slate-800/90 bg-[#0B1120]/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 via-violet-500 to-emerald-400 p-[1px] shadow-lg shadow-indigo-500/20">
            <div className="flex h-full w-full items-center justify-center rounded-[11px] bg-[#0B1120]">
              <Activity className="h-5 w-5 text-indigo-400" />
            </div>
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-semibold tracking-tight text-white sm:text-lg">
                MindCase Intelligence
              </h1>
              <span className="hidden rounded-full border border-indigo-500/30 bg-indigo-500/10 px-2 py-0.5 text-[11px] font-medium text-indigo-300 sm:inline-block">
                v1.0 Enterprise
              </span>
            </div>
            <p className="text-xs text-slate-400">
              AI-Powered Web Data, Sentiment &amp; Anomaly Telemetry
            </p>
          </div>
        </div>

        {/* Status & Actions */}
        <div className="flex flex-wrap items-center gap-2.5 sm:gap-3">
          <div
            className="flex items-center gap-2 rounded-full border border-slate-800 bg-[#111827] px-3 py-1.5 text-xs font-medium text-slate-300"
            title="Active Database & Pipeline Engine"
          >
            <span
              className={`h-2 w-2 rounded-full ${
                isConnected
                  ? "bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.8)] animate-pulse"
                  : "bg-amber-400"
              }`}
            />
            <Database className="h-3.5 w-3.5 text-slate-400" />
            <span>{dbLabel}</span>
          </div>

          <button
            type="button"
            onClick={onRunPipeline}
            disabled={runningPipeline}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-[#111827] px-3.5 py-2 text-xs font-medium text-slate-200 transition-all hover:border-indigo-500/60 hover:bg-slate-800/80 hover:text-white disabled:cursor-not-allowed disabled:opacity-60 sm:text-sm"
          >
            {runningPipeline ? (
              <Loader2 className="h-4 w-4 animate-spin text-indigo-400" />
            ) : (
              <RefreshCw className="h-4 w-4 text-indigo-400" />
            )}
            <span>{runningPipeline ? "Extracting..." : "Run Live Extraction"}</span>
          </button>

          <button
            type="button"
            onClick={onGenerateReport}
            disabled={generatingReport}
            className="inline-flex items-center gap-2 rounded-lg bg-gradient-to-r from-indigo-600 to-violet-600 px-4 py-2 text-xs font-semibold text-white shadow-lg shadow-indigo-600/25 transition-all hover:from-indigo-500 hover:to-violet-500 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-60 sm:text-sm"
          >
            {generatingReport ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            <span>{generatingReport ? "Synthesizing..." : "Generate AI Report"}</span>
          </button>
        </div>
      </div>

      {/* Live Extraction Notification Banner */}
      {pipelineBanner && (
        <div className="border-t border-emerald-500/20 bg-emerald-500/10">
          <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-2 text-xs text-emerald-200 sm:px-6 lg:px-8">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
              <span>{pipelineBanner}</span>
            </div>
            <button
              type="button"
              onClick={onDismissBanner}
              className="rounded p-1 text-emerald-300/80 transition hover:bg-emerald-500/20 hover:text-emerald-100"
              aria-label="Dismiss notification"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}
    </header>
  );
}
