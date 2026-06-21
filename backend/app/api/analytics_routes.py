from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db, get_db_status
from app.ml_engine.anomaly import get_anomaly_alerts
from app.ml_engine.sentiment import get_model_f1_score
from app.ml_engine.trends import compute_topic_velocity
from app.models.db_models import DailyMetric, WebRecord
from app.models.schemas import (
    AnomaliesResponse,
    CategorySentimentItem,
    OverviewKPIResponse,
    SentimentResponse,
    TrendPoint,
    TrendsResponse,
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview", response_model=OverviewKPIResponse)
def get_analytics_overview(db: Session = Depends(get_db)) -> OverviewKPIResponse:
    """Return top-level KPIs: record count, model F1-score, active anomalies, and DB status."""
    total_records = int(db.query(func.count(WebRecord.id)).scalar() or 0)

    sent_counts_raw = (
        db.query(WebRecord.sentiment, func.count(WebRecord.id))
        .group_by(WebRecord.sentiment)
        .all()
    )
    sent_map: Dict[str, int] = {label: int(cnt) for label, cnt in sent_counts_raw}
    denom = max(total_records, 1)

    active_anomalies = int(
        db.query(func.count(DailyMetric.id))
        .filter(DailyMetric.is_anomaly.is_(True), DailyMetric.category != "All")
        .scalar()
        or 0
    )

    last_pub = db.query(func.max(WebRecord.published_at)).scalar() or datetime.utcnow()
    db_info = get_db_status()

    return OverviewKPIResponse(
        total_records=total_records,
        model_f1_score=get_model_f1_score(),
        active_anomalies=active_anomalies,
        analysis_time_saved_pct=70,
        db_backend=db_info["backend"],
        is_postgres=db_info["is_postgres"],
        positive_pct=round((sent_map.get("Positive", 0) / denom) * 100.0, 1),
        neutral_pct=round((sent_map.get("Neutral", 0) / denom) * 100.0, 1),
        negative_pct=round((sent_map.get("Negative", 0) / denom) * 100.0, 1),
        last_updated=last_pub,
    )


@router.get("/trends", response_model=TrendsResponse)
def get_analytics_trends(
    category: str = Query(default="All"),
    days: int = Query(default=60, ge=7, le=90),
    db: Session = Depends(get_db),
) -> TrendsResponse:
    """Return daily volume, sentiment score, and anomaly spike flags filterable by category."""
    max_date = db.query(func.max(DailyMetric.date)).scalar()
    if not max_date:
        return TrendsResponse(category=category, days=days, series=[])

    cutoff = max_date - timedelta(days=days - 1)
    rows = (
        db.query(DailyMetric)
        .filter(DailyMetric.category == category, DailyMetric.date >= cutoff)
        .order_by(DailyMetric.date.asc())
        .all()
    )

    series = [
        TrendPoint(
            date=r.date,
            category=r.category,
            record_count=r.record_count,
            avg_sentiment=round(r.avg_sentiment, 3),
            anomaly_score=round(r.anomaly_score, 3),
            is_anomaly=r.is_anomaly,
            spike_pct=round(r.spike_pct, 1),
            anomaly_reason=r.anomaly_reason,
        )
        for r in rows
    ]
    return TrendsResponse(category=category, days=days, series=series)


@router.get("/sentiment", response_model=SentimentResponse)
def get_analytics_sentiment(
    category: str = Query(default="All"),
    db: Session = Depends(get_db),
) -> SentimentResponse:
    """Return sentiment distribution by category plus 7-day emerging topic velocity."""
    q = db.query(WebRecord.category, WebRecord.sentiment, func.count(WebRecord.id))
    if category and category != "All":
        q = q.filter(WebRecord.category == category)
    rows = q.group_by(WebRecord.category, WebRecord.sentiment).all()

    tally: Dict[str, Dict[str, int]] = defaultdict(lambda: {"Positive": 0, "Neutral": 0, "Negative": 0})
    for cat, sent, cnt in rows:
        tally[cat][sent] = int(cnt)

    ordered_cats = (
        [category]
        if category and category != "All"
        else ["AI & Cloud", "FinTech", "Enterprise SaaS", "Consumer Tech"]
    )
    breakdown = []
    for cat in ordered_cats:
        counts = tally.get(cat, {"Positive": 0, "Neutral": 0, "Negative": 0})
        total = counts["Positive"] + counts["Neutral"] + counts["Negative"]
        denom = max(total, 1)
        breakdown.append(
            CategorySentimentItem(
                category=cat,
                positive=counts["Positive"],
                neutral=counts["Neutral"],
                negative=counts["Negative"],
                total=total,
                positive_pct=round((counts["Positive"] / denom) * 100.0, 1),
                neutral_pct=round((counts["Neutral"] / denom) * 100.0, 1),
                negative_pct=round((counts["Negative"] / denom) * 100.0, 1),
            )
        )

    emerging_topics = compute_topic_velocity(db, category=category, limit=8)
    return SentimentResponse(
        category_breakdown=breakdown,
        emerging_topics=emerging_topics,
    )


@router.get("/anomalies", response_model=AnomaliesResponse)
def get_analytics_anomalies(
    category: str = Query(default="All"),
    limit: int = Query(default=15, ge=1, le=50),
    db: Session = Depends(get_db),
) -> AnomaliesResponse:
    """Return detected volume spikes and sentiment drops with severity classifications."""
    alerts = get_anomaly_alerts(db, category=category, limit=limit)
    return AnomaliesResponse(
        category=category,
        total_alerts=len(alerts),
        alerts=alerts,
    )
