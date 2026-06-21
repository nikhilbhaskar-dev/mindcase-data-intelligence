from collections import defaultdict
from datetime import date
from typing import Dict, List, Optional

import numpy as np
from sklearn.ensemble import IsolationForest
from sqlalchemy.orm import Session

from app.models.db_models import DailyMetric
from app.models.schemas import AnomalyAlertItem


def classify_severity(anomaly_score: float, spike_pct: float, avg_sentiment: float) -> str:
    """Assign Critical, High, or Moderate severity based on combined anomaly magnitude."""
    if anomaly_score >= 0.80 or spike_pct >= 120.0 or avg_sentiment <= -0.35:
        return "Critical"
    if anomaly_score >= 0.60 or spike_pct >= 80.0 or avg_sentiment <= -0.15:
        return "High"
    return "Moderate"


def recompute_daily_anomalies(db: Session) -> int:
    """
    Run Rolling Z-Score + Isolation Forest anomaly detection across all DailyMetric series
    and persist updated anomaly_score, is_anomaly, spike_pct, and anomaly_reason fields.
    """
    rows = db.query(DailyMetric).order_by(DailyMetric.category.asc(), DailyMetric.date.asc()).all()
    if not rows:
        return 0

    by_category: Dict[str, List[DailyMetric]] = defaultdict(list)
    for r in rows:
        by_category[r.category].append(r)

    flagged_total = 0

    for category, series in by_category.items():
        n = len(series)
        counts = np.array([float(r.record_count) for r in series], dtype=float)
        sents = np.array([float(r.avg_sentiment) for r in series], dtype=float)

        z_vols = np.zeros(n, dtype=float)
        z_sents = np.zeros(n, dtype=float)
        spike_pcts = np.zeros(n, dtype=float)

        for i in range(n):
            start = max(0, i - 7)
            win_cnt = counts[start:i] if i > 0 else counts[:1]
            win_sent = sents[start:i] if i > 0 else sents[:1]

            mean_c = float(np.mean(win_cnt))
            std_c = max(float(np.std(win_cnt)), max(mean_c * 0.05, 1.0))
            z_vols[i] = (counts[i] - mean_c) / std_c
            spike_pcts[i] = ((counts[i] - mean_c) / max(mean_c, 1.0)) * 100.0

            mean_s = float(np.mean(win_sent))
            std_s = max(float(np.std(win_sent)), 0.045)
            z_sents[i] = (sents[i] - mean_s) / std_s

        if_preds = np.ones(n, dtype=int)
        if_scores = np.zeros(n, dtype=float)

        if n >= 10:
            features = np.column_stack([counts, z_vols, sents, z_sents])
            iso = IsolationForest(
                n_estimators=120,
                contamination=0.10,
                random_state=42,
            )
            if_preds = iso.fit_predict(features)
            raw_decision = -iso.decision_function(features)  # higher => more anomalous
            min_d, max_d = float(np.min(raw_decision)), float(np.max(raw_decision))
            span = max(max_d - min_d, 1e-6)
            if_scores = (raw_decision - min_d) / span

        for i, row in enumerate(series):
            z_score_norm = min(1.0, max(abs(z_vols[i]), abs(z_sents[i])) / 4.5)
            combined_score = round(float(0.6 * z_score_norm + 0.4 * if_scores[i]), 4)

            is_stat_anomaly = i >= 3 and (z_vols[i] >= 2.0 or z_sents[i] <= -2.1)
            is_if_anomaly = i >= 3 and (if_preds[i] == -1 and (z_vols[i] >= 1.6 or z_sents[i] <= -1.7))
            is_anom = bool(is_stat_anomaly or is_if_anomaly)

            reason: Optional[str] = None
            if is_anom:
                flagged_total += 1
                if z_sents[i] <= -1.8 and z_vols[i] >= 1.5:
                    reason = (
                        f"Volume surged +{spike_pcts[i]:.0f}% with sharp sentiment drop "
                        f"({sents[i]:+.2f}, Z={z_sents[i]:.2f}) in {category}"
                    )
                elif z_sents[i] <= -1.8:
                    reason = (
                        f"Sentiment drop anomaly ({sents[i]:+.2f}, Z={z_sents[i]:.2f}) "
                        f"detected across {category} coverage"
                    )
                else:
                    reason = (
                        f"Volume spike +{spike_pcts[i]:.0f}% above 7-day rolling baseline "
                        f"(Z={z_vols[i]:.2f}, IF={combined_score:.2f}) in {category}"
                    )

            row.anomaly_score = combined_score
            row.is_anomaly = is_anom
            row.spike_pct = round(float(spike_pcts[i]), 1)
            row.anomaly_reason = reason

    db.commit()
    return flagged_total


def get_anomaly_alerts(
    db: Session,
    category: str = "All",
    limit: int = 15,
) -> List[AnomalyAlertItem]:
    """Fetch detected anomaly alerts ordered by most recent date and highest anomaly score."""
    query = db.query(DailyMetric).filter(DailyMetric.is_anomaly.is_(True))
    if category and category != "All":
        query = query.filter(DailyMetric.category == category)
    else:
        # Exclude duplicate 'All' summary if specific sector alerts exist
        sector_rows = (
            query.filter(DailyMetric.category != "All")
            .order_by(DailyMetric.date.desc(), DailyMetric.anomaly_score.desc())
            .limit(limit)
            .all()
        )
        if sector_rows:
            rows = sector_rows
        else:
            rows = query.order_by(DailyMetric.date.desc(), DailyMetric.anomaly_score.desc()).limit(limit).all()
    if category and category != "All":
        rows = query.order_by(DailyMetric.date.desc(), DailyMetric.anomaly_score.desc()).limit(limit).all()

    alerts: List[AnomalyAlertItem] = []
    for r in rows:
        alerts.append(
            AnomalyAlertItem(
                date=r.date,
                category=r.category,
                severity=classify_severity(r.anomaly_score, r.spike_pct, r.avg_sentiment),
                record_count=r.record_count,
                avg_sentiment=round(r.avg_sentiment, 3),
                anomaly_score=round(r.anomaly_score, 3),
                spike_pct=round(r.spike_pct, 1),
                reason=r.anomaly_reason or f"Detected statistical anomaly in {r.category}",
            )
        )
    return alerts
