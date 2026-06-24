import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertCircle, TrendingUp } from "lucide-react";

const CATEGORIES = ["All", "AI & Cloud", "FinTech", "Enterprise SaaS", "Consumer Tech"];

function CustomTrendTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;
  const point = payload[0]?.payload;
  if (!point) return null;

  return (
    <div className="max-w-xs rounded-xl border border-zinc-700 bg-[#0D1117]/95 p-3.5 text-xs shadow-2xl backdrop-blur-md">
      <div className="flex items-center justify-between gap-4 border-b border-zinc-800 pb-2">
        <span className="font-semibold text-white">{label}</span>
        {point.is_anomaly && (
          <span className="inline-flex items-center gap-1 rounded-full bg-rose-500/20 px-2 py-0.5 text-[10px] font-semibold text-rose-300">
            <AlertCircle className="h-3 w-3" />
            Anomaly Spike
          </span>
        )}
      </div>

      <div className="mt-2.5 space-y-1.5">
        <div className="flex items-center justify-between gap-4">
          <span className="text-zinc-400">Daily Volume:</span>
          <span className="font-semibold text-emerald-300">
            {point.record_count.toLocaleString()} records
          </span>
        </div>
        <div className="flex items-center justify-between gap-4">
          <span className="text-zinc-400">Avg Sentiment:</span>
          <span
            className={`font-semibold ${
              point.avg_sentiment >= 0.1
                ? "text-cyan-400"
                : point.avg_sentiment <= -0.1
                ? "text-rose-400"
                : "text-zinc-200"
            }`}
          >
            {point.avg_sentiment >= 0 ? "+" : ""}
            {point.avg_sentiment.toFixed(3)}
          </span>
        </div>
        <div className="flex items-center justify-between gap-4">
          <span className="text-zinc-400">Baseline Delta:</span>
          <span className="font-medium text-zinc-200">
            {point.spike_pct >= 0 ? "+" : ""}
            {point.spike_pct.toFixed(1)}%
          </span>
        </div>
      </div>

      {point.is_anomaly && point.anomaly_reason && (
        <p className="mt-2.5 border-t border-zinc-800 pt-2 text-[11px] leading-relaxed text-amber-200/90">
          {point.anomaly_reason}
        </p>
      )}
    </div>
  );
}

function AnomalyVolumeDot(props) {
  const { cx, cy, payload } = props;
  if (!payload?.is_anomaly || cx == null || cy == null) return null;
  return (
    <g>
      <circle cx={cx} cy={cy} r={8} fill="rgba(244, 63, 94, 0.25)" />
      <circle
        cx={cx}
        cy={cy}
        r={4.5}
        fill="#f43f5e"
        stroke="#07090D"
        strokeWidth={1.5}
      />
    </g>
  );
}

export default function TrendAnomalyChart({
  series,
  selectedCategory,
  onCategoryChange,
  loading,
}) {
  const formattedSeries = (series || []).map((item) => ({
    ...item,
    shortDate: item.date?.slice(5) || item.date,
  }));

  return (
    <div className="rounded-xl border border-zinc-800/90 bg-[#0D1117] p-5">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <TrendingUp className="h-4 w-4 text-emerald-400" />
            <h2 className="text-base font-semibold text-white">
              60-Day Volume &amp; Sentiment Anomaly Telemetry
            </h2>
          </div>
          <p className="mt-0.5 text-xs text-zinc-400">
            Dual-axis time series highlighting Isolation Forest &amp; Z-Score anomaly spikes
          </p>
        </div>

        {/* Category Filter Pills */}
        <div className="flex flex-wrap items-center gap-1.5">
          {CATEGORIES.map((cat) => {
            const active = selectedCategory === cat;
            return (
              <button
                key={cat}
                type="button"
                onClick={() => onCategoryChange(cat)}
                className={`rounded-full px-3 py-1 text-xs font-medium transition-all ${
                  active
                    ? "bg-emerald-600 text-white shadow-sm shadow-emerald-600/30"
                    : "border border-zinc-800 bg-[#07090D] text-zinc-400 hover:border-zinc-700 hover:text-zinc-200"
                }`}
              >
                {cat}
              </button>
            );
          })}
        </div>
      </div>

      {/* Legend */}
      <div className="mt-4 flex flex-wrap items-center gap-5 text-xs text-zinc-400">
        <div className="flex items-center gap-2">
          <span className="h-2.5 w-2.5 rounded-sm bg-emerald-500" />
          <span>Daily Record Volume</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="h-0.5 w-4 bg-cyan-400" />
          <span>Avg Sentiment Score (-1 to +1)</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="h-2.5 w-2.5 rounded-full bg-rose-500 ring-2 ring-rose-500/30" />
          <span>Detected Anomaly Spike</span>
        </div>
      </div>

      {/* Chart */}
      <div className="mt-4 h-72 w-full sm:h-80">
        {loading ? (
          <div className="flex h-full items-center justify-center text-sm text-zinc-400">
            Loading trend &amp; anomaly series...
          </div>
        ) : formattedSeries.length === 0 ? (
          <div className="flex h-full items-center justify-center text-sm text-zinc-500">
            No trend observations available for {selectedCategory}.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart
              data={formattedSeries}
              margin={{ top: 10, right: 10, left: -10, bottom: 0 }}
            >
              <defs>
                <linearGradient id="volumeGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.36} />
                  <stop offset="95%" stopColor="#06b6d4" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="#27272a" strokeDasharray="3 3" vertical={false} />
              <XAxis
                dataKey="shortDate"
                stroke="#71717a"
                tick={{ fill: "#a1a1aa", fontSize: 11 }}
                tickLine={false}
                minTickGap={22}
              />
              <YAxis
                yAxisId="left"
                stroke="#71717a"
                tick={{ fill: "#a1a1aa", fontSize: 11 }}
                tickLine={false}
                axisLine={false}
              />
              <YAxis
                yAxisId="right"
                orientation="right"
                domain={[-0.75, 0.75]}
                stroke="#71717a"
                tick={{ fill: "#22d3ee", fontSize: 11 }}
                tickLine={false}
                axisLine={false}
              />
              <Tooltip content={<CustomTrendTooltip />} />
              <Area
                yAxisId="left"
                type="monotone"
                dataKey="record_count"
                name="Daily Volume"
                stroke="#10b981"
                strokeWidth={2}
                fill="url(#volumeGradient)"
                dot={<AnomalyVolumeDot />}
                activeDot={{ r: 5, fill: "#34d399", stroke: "#07090D", strokeWidth: 2 }}
              />
              <Line
                yAxisId="right"
                type="monotone"
                dataKey="avg_sentiment"
                name="Avg Sentiment"
                stroke="#22d3ee"
                strokeWidth={2}
                dot={false}
                activeDot={{ r: 4, fill: "#22d3ee" }}
              />
            </ComposedChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
