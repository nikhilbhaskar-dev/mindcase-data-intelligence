import { AlertTriangle, ShieldAlert } from "lucide-react";

const SEVERITY_STYLES = {
  Critical: "border-rose-500/40 bg-rose-500/15 text-rose-300",
  High: "border-amber-500/40 bg-amber-500/15 text-amber-300",
  Moderate: "border-indigo-500/40 bg-indigo-500/15 text-indigo-300",
};

export default function AnomalyAlerts({ alerts, loading }) {
  return (
    <div className="flex h-full flex-col rounded-xl border border-slate-800 bg-[#111827] p-5">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 text-rose-400" />
          <h2 className="text-base font-semibold text-white">Live Anomaly Feed</h2>
        </div>
        <span className="rounded-full border border-slate-700 bg-[#0B1120] px-2.5 py-0.5 text-xs font-medium text-slate-300">
          {alerts?.length || 0} flagged
        </span>
      </div>
      <p className="mt-0.5 text-xs text-slate-400">
        Automated alerts for volume surges and sentiment drops
      </p>

      <div className="mt-4 flex-1 space-y-3 overflow-y-auto pr-1 max-h-[370px]">
        {loading ? (
          <div className="py-12 text-center text-sm text-slate-400">
            Scanning anomaly signals...
          </div>
        ) : !alerts || alerts.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-800 p-6 text-center text-xs text-slate-500">
            No statistically significant anomalies detected in this filter.
          </div>
        ) : (
          alerts.map((alert, idx) => {
            const sevStyle = SEVERITY_STYLES[alert.severity] || SEVERITY_STYLES.Moderate;
            return (
              <div
                key={`${alert.date}-${alert.category}-${idx}`}
                className="rounded-lg border border-slate-800 bg-[#0B1120]/90 p-3.5 transition hover:border-slate-700"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span
                      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide ${sevStyle}`}
                    >
                      <AlertTriangle className="h-3 w-3" />
                      {alert.severity}
                    </span>
                    <span className="text-xs font-medium text-slate-300">
                      {alert.category}
                    </span>
                  </div>
                  <span className="text-[11px] text-slate-500">{alert.date}</span>
                </div>

                <p className="mt-2 text-xs leading-relaxed text-slate-300">
                  {alert.reason}
                </p>

                <div className="mt-2.5 flex flex-wrap items-center gap-3 text-[11px] text-slate-400">
                  <span>
                    Spike:{" "}
                    <strong className="text-rose-300">
                      {alert.spike_pct >= 0 ? "+" : ""}
                      {alert.spike_pct}%
                    </strong>
                  </span>
                  <span>
                    Volume: <strong className="text-slate-200">{alert.record_count.toLocaleString()}</strong>
                  </span>
                  <span>
                    Sentiment:{" "}
                    <strong
                      className={
                        alert.avg_sentiment < 0 ? "text-rose-300" : "text-emerald-300"
                      }
                    >
                      {alert.avg_sentiment >= 0 ? "+" : ""}
                      {alert.avg_sentiment.toFixed(2)}
                    </strong>
                  </span>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
