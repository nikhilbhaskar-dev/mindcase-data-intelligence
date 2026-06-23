import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowUpRight, Flame, PieChart } from "lucide-react";

function SentimentBarTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;
  const row = payload[0]?.payload;
  return (
    <div className="rounded-xl border border-slate-700 bg-[#0F172A]/95 p-3 text-xs shadow-xl">
      <p className="font-semibold text-white">{label}</p>
      <div className="mt-2 space-y-1">
        <p className="text-emerald-400">
          Positive: {row.positive.toLocaleString()} ({row.positive_pct}%)
        </p>
        <p className="text-indigo-300">
          Neutral: {row.neutral.toLocaleString()} ({row.neutral_pct}%)
        </p>
        <p className="text-rose-400">
          Negative: {row.negative.toLocaleString()} ({row.negative_pct}%)
        </p>
      </div>
    </div>
  );
}

export default function SentimentPanel({ sentimentData, loading }) {
  const breakdown = sentimentData?.category_breakdown || [];
  const topics = sentimentData?.emerging_topics || [];

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      {/* Stacked Sentiment Chart */}
      <div className="rounded-xl border border-slate-800 bg-[#111827] p-5">
        <div className="flex items-center justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <PieChart className="h-4 w-4 text-violet-400" />
              <h2 className="text-base font-semibold text-white">
                Category Sentiment Distribution
              </h2>
            </div>
            <p className="mt-0.5 text-xs text-slate-400">
              Stacked classification share across monitored sectors
            </p>
          </div>
          <div className="flex items-center gap-3 text-[11px] text-slate-400">
            <span className="flex items-center gap-1">
              <span className="h-2 w-2 rounded-full bg-emerald-500" /> Pos
            </span>
            <span className="flex items-center gap-1">
              <span className="h-2 w-2 rounded-full bg-indigo-500" /> Neu
            </span>
            <span className="flex items-center gap-1">
              <span className="h-2 w-2 rounded-full bg-rose-500" /> Neg
            </span>
          </div>
        </div>

        <div className="mt-4 h-64 w-full">
          {loading ? (
            <div className="flex h-full items-center justify-center text-sm text-slate-400">
              Loading sentiment breakdown...
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={breakdown}
                layout="vertical"
                margin={{ top: 5, right: 16, left: 10, bottom: 5 }}
              >
                <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" horizontal={false} />
                <XAxis
                  type="number"
                  domain={[0, 100]}
                  tickFormatter={(v) => `${v}%`}
                  stroke="#64748b"
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                />
                <YAxis
                  type="category"
                  dataKey="category"
                  width={110}
                  stroke="#64748b"
                  tick={{ fill: "#e2e8f0", fontSize: 11 }}
                  tickLine={false}
                />
                <Tooltip content={<SentimentBarTooltip />} cursor={{ fill: "rgba(148,163,184,0.06)" }} />
                <Bar dataKey="positive_pct" stackId="a" fill="#10b981" radius={[4, 0, 0, 4]} />
                <Bar dataKey="neutral_pct" stackId="a" fill="#6366f1" />
                <Bar dataKey="negative_pct" stackId="a" fill="#f43f5e" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Emerging Topic Velocity */}
      <div className="rounded-xl border border-slate-800 bg-[#111827] p-5">
        <div className="flex items-center gap-2">
          <Flame className="h-4 w-4 text-emerald-400" />
          <h2 className="text-base font-semibold text-white">
            7-Day Emerging Topic Velocity
          </h2>
        </div>
        <p className="mt-0.5 text-xs text-slate-400">
          Fastest accelerating themes vs. prior 7-day rolling baseline
        </p>

        <div className="mt-4 space-y-2.5">
          {loading ? (
            <div className="py-12 text-center text-sm text-slate-400">
              Ranking topic momentum...
            </div>
          ) : topics.length === 0 ? (
            <div className="py-12 text-center text-sm text-slate-500">
              No emerging topics calculated yet.
            </div>
          ) : (
            topics.slice(0, 6).map((topic, idx) => {
              const isPositiveVel = topic.velocity_pct >= 0;
              const sentColor =
                topic.dominant_sentiment === "Positive"
                  ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20"
                  : topic.dominant_sentiment === "Negative"
                  ? "text-rose-400 bg-rose-500/10 border-rose-500/20"
                  : "text-indigo-300 bg-indigo-500/10 border-indigo-500/20";

              return (
                <div
                  key={`${topic.topic_tag}-${topic.category}`}
                  className="flex items-center justify-between gap-3 rounded-lg border border-slate-800/80 bg-[#0B1120]/80 px-3.5 py-2.5 transition hover:border-slate-700"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-slate-800 text-xs font-semibold text-slate-300">
                      {idx + 1}
                    </span>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-white">
                        {topic.topic_tag}
                      </p>
                      <p className="text-[11px] text-slate-400">
                        {topic.category} · {topic.current_7d_count.toLocaleString()} mentions (7d)
                      </p>
                    </div>
                  </div>

                  <div className="flex shrink-0 items-center gap-2">
                    <span
                      className={`hidden rounded-full border px-2 py-0.5 text-[10px] font-medium sm:inline-block ${sentColor}`}
                    >
                      {topic.dominant_sentiment}
                    </span>
                    <span
                      className={`inline-flex items-center gap-0.5 rounded-md px-2 py-1 text-xs font-semibold ${
                        isPositiveVel
                          ? "bg-emerald-500/15 text-emerald-300"
                          : "bg-rose-500/15 text-rose-300"
                      }`}
                    >
                      <ArrowUpRight className="h-3.5 w-3.5" />
                      {isPositiveVel ? "+" : ""}
                      {topic.velocity_pct}%
                    </span>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
