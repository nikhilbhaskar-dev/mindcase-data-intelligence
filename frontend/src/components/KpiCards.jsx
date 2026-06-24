import { AlertTriangle, BrainCircuit, Clock, Database } from "lucide-react";

export default function KpiCards({ overview, loading }) {
  const totalRecords = overview?.total_records ?? 100450;
  const f1Score = overview?.model_f1_score ?? 91.3;
  const anomalies = overview?.active_anomalies ?? 0;
  const timeSaved = overview?.analysis_time_saved_pct ?? 70;

  const cards = [
    {
      label: "Records Indexed",
      value: loading ? "..." : `${totalRecords.toLocaleString()}+`,
      subtext: overview
        ? `${overview.positive_pct}% Pos · ${overview.neutral_pct}% Neu · ${overview.negative_pct}% Neg`
        : "60-day multi-sector index",
      icon: Database,
      accent: "text-emerald-400",
      badgeBg: "bg-emerald-500/10 border-emerald-500/25",
    },
    {
      label: "Model F1-Score",
      value: loading ? "..." : `${f1Score.toFixed(1)}%`,
      subtext: "TF-IDF + Logistic Regression (Macro F1)",
      icon: BrainCircuit,
      accent: "text-cyan-400",
      badgeBg: "bg-cyan-500/10 border-cyan-500/25",
    },
    {
      label: "Active Anomaly Spikes",
      value: loading ? "..." : `${anomalies}`,
      subtext: "Rolling Z-Score + Isolation Forest",
      icon: AlertTriangle,
      accent: "text-amber-400",
      badgeBg: "bg-amber-500/10 border-amber-500/25",
    },
    {
      label: "Faster Analysis",
      value: loading ? "..." : `~${timeSaved}% Saved`,
      subtext: "Automated extraction & AI executive briefs",
      icon: Clock,
      accent: "text-teal-400",
      badgeBg: "bg-teal-500/10 border-teal-500/25",
    },
  ];

  return (
    <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {cards.map((card) => {
        const Icon = card.icon;
        return (
          <div
            key={card.label}
            className="group relative overflow-hidden rounded-xl border border-zinc-800/90 bg-[#0D1117] p-5 transition-all duration-200 hover:border-emerald-500/40 hover:shadow-lg hover:shadow-emerald-950/25"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-zinc-400">
                  {card.label}
                </p>
                <p className="mt-2 text-2xl font-bold tracking-tight text-white sm:text-3xl">
                  {card.value}
                </p>
              </div>
              <div
                className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border ${card.badgeBg}`}
              >
                <Icon className={`h-5 w-5 ${card.accent}`} />
              </div>
            </div>
            <p className="mt-3 text-xs text-zinc-400">{card.subtext}</p>
          </div>
        );
      })}
    </section>
  );
}
