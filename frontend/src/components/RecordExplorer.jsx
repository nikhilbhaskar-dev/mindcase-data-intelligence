import { ChevronLeft, ChevronRight, FileText, Search, X } from "lucide-react";

const SENTIMENTS = ["All", "Positive", "Neutral", "Negative"];

const SENTIMENT_BADGES = {
  Positive: "border-emerald-500/30 bg-emerald-500/15 text-emerald-300",
  Neutral: "border-cyan-500/30 bg-cyan-500/15 text-cyan-300",
  Negative: "border-rose-500/30 bg-rose-500/15 text-rose-300",
};

function formatDate(isoString) {
  if (!isoString) return "";
  const dt = new Date(isoString);
  if (Number.isNaN(dt.getTime())) return isoString;
  return dt.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export default function RecordExplorer({
  recordsData,
  loading,
  searchQuery,
  selectedSentiment,
  selectedCategory,
  page,
  onSearchChange,
  onSentimentChange,
  onPageChange,
}) {
  const items = recordsData?.items || [];
  const total = recordsData?.total ?? 0;
  const totalPages = recordsData?.total_pages ?? 1;
  const pageSize = recordsData?.page_size ?? 12;
  const startIdx = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const endIdx = Math.min(page * pageSize, total);

  return (
    <section className="rounded-xl border border-zinc-800/90 bg-[#0D1117] p-5">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-emerald-400" />
            <h2 className="text-base font-semibold text-white">
              Validated Intelligence Record Explorer
            </h2>
            <span className="rounded-full border border-zinc-700 bg-[#07090D] px-2.5 py-0.5 text-xs font-medium text-zinc-300">
              {total.toLocaleString()} matches
            </span>
          </div>
          <p className="mt-0.5 text-xs text-zinc-400">
            Searchable, deduplicated records filtered by sector ({selectedCategory}) and ML sentiment
          </p>
        </div>

        {/* Search & Sentiment Filters */}
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 sm:w-64 sm:flex-initial">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => onSearchChange(e.target.value)}
              placeholder="Search title, source, topic..."
              className="w-full rounded-lg border border-zinc-700/90 bg-[#07090D] py-1.5 pl-9 pr-8 text-xs text-zinc-100 placeholder-zinc-500 outline-none transition focus:border-emerald-500 focus:ring-1 focus:ring-emerald-500/40 sm:text-sm"
            />
            {searchQuery && (
              <button
                type="button"
                onClick={() => onSearchChange("")}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-zinc-500 hover:text-zinc-300"
                aria-label="Clear search"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>

          <div className="flex items-center gap-1 rounded-lg border border-zinc-800 bg-[#07090D] p-1">
            {SENTIMENTS.map((sent) => {
              const active = selectedSentiment === sent;
              return (
                <button
                  key={sent}
                  type="button"
                  onClick={() => onSentimentChange(sent)}
                  className={`rounded-md px-2.5 py-1 text-xs font-medium transition ${
                    active
                      ? "bg-emerald-600 text-white"
                      : "text-zinc-400 hover:text-zinc-200"
                  }`}
                >
                  {sent}
                </button>
              );
            })}
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="mt-4 overflow-x-auto rounded-lg border border-zinc-800/80">
        <table className="min-w-full divide-y divide-zinc-800 text-left text-xs sm:text-sm">
          <thead className="bg-[#07090D] text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
            <tr>
              <th className="px-4 py-3">Title &amp; Topic</th>
              <th className="px-4 py-3">Source</th>
              <th className="px-4 py-3">Category</th>
              <th className="px-4 py-3">Sentiment</th>
              <th className="px-4 py-3">Confidence</th>
              <th className="px-4 py-3 text-right">Date</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-zinc-800/70 bg-[#0D1117]">
            {loading ? (
              <tr>
                <td colSpan={6} className="px-4 py-10 text-center text-zinc-400">
                  Loading validated records...
                </td>
              </tr>
            ) : items.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-4 py-10 text-center text-zinc-500">
                  No matching intelligence records found.
                </td>
              </tr>
            ) : (
              items.map((rec) => {
                const badgeClass =
                  SENTIMENT_BADGES[rec.sentiment] || SENTIMENT_BADGES.Neutral;
                const confPct = Math.round((rec.confidence || 0) * 1000) / 10;
                return (
                  <tr
                    key={rec.id}
                    className="transition-colors hover:bg-zinc-900/70"
                  >
                    <td className="max-w-md px-4 py-3">
                      <p className="line-clamp-1 font-medium text-zinc-100">
                        {rec.title}
                      </p>
                      <div className="mt-1 flex items-center gap-2">
                        <span className="rounded bg-zinc-800 px-1.5 py-0.5 text-[10px] font-medium text-emerald-300">
                          {rec.topic_tag}
                        </span>
                        <span className="line-clamp-1 text-[11px] text-zinc-400">
                          {rec.summary}
                        </span>
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-xs text-zinc-300">
                      {rec.source}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-xs text-zinc-300">
                      {rec.category}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3">
                      <span
                        className={`inline-flex rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${badgeClass}`}
                      >
                        {rec.sentiment}
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-xs font-medium text-zinc-200">
                      <div className="flex items-center gap-2">
                        <span>{confPct.toFixed(1)}%</span>
                        <div className="hidden h-1.5 w-14 overflow-hidden rounded-full bg-zinc-800 sm:block">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-cyan-400"
                            style={{ width: `${Math.min(100, confPct)}%` }}
                          />
                        </div>
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-right text-xs text-zinc-400">
                      {formatDate(rec.published_at)}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 text-xs text-zinc-400">
        <span>
          Showing <strong className="text-zinc-200">{startIdx.toLocaleString()}</strong>–
          <strong className="text-zinc-200">{endIdx.toLocaleString()}</strong> of{" "}
          <strong className="text-zinc-200">{total.toLocaleString()}</strong> records
        </span>

        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={page <= 1 || loading}
            onClick={() => onPageChange(page - 1)}
            className="inline-flex items-center gap-1 rounded-lg border border-zinc-800 bg-[#07090D] px-3 py-1.5 text-zinc-300 transition hover:border-zinc-700 hover:text-white disabled:cursor-not-allowed disabled:opacity-40"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
            Previous
          </button>
          <span className="px-2 font-medium text-zinc-300">
            Page {page} of {totalPages.toLocaleString()}
          </span>
          <button
            type="button"
            disabled={page >= totalPages || loading}
            onClick={() => onPageChange(page + 1)}
            className="inline-flex items-center gap-1 rounded-lg border border-zinc-800 bg-[#07090D] px-3 py-1.5 text-zinc-300 transition hover:border-zinc-700 hover:text-white disabled:cursor-not-allowed disabled:opacity-40"
          >
            Next
            <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </section>
  );
}
