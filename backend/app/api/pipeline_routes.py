import math
from collections import defaultdict
from datetime import date
from typing import Dict, List, Tuple

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.ml_engine.anomaly import recompute_daily_anomalies
from app.models.db_models import DailyMetric, WebRecord
from app.models.schemas import PaginatedRecordsResponse, PipelineRunResponse, WebRecordOut
from app.pipeline.extractor import fetch_live_records
from app.pipeline.validator import validate_and_deduplicate

router = APIRouter(prefix="/api", tags=["Pipeline & Records"])

SENTIMENT_SCORE_MAP = {"Positive": 1.0, "Neutral": 0.0, "Negative": -1.0}


def _update_daily_metrics_for_new_records(db: Session, records: List[WebRecord]) -> None:
    """Incrementally update DailyMetric rows for newly ingested records and refresh anomalies."""
    affected_dates: set[date] = {r.published_at.date() for r in records}
    affected_pairs: set[Tuple[date, str]] = {(r.published_at.date(), r.category) for r in records}
    for d in affected_dates:
        affected_pairs.add((d, "All"))

    for d, cat in affected_pairs:
        day_start = d
        q = db.query(WebRecord.sentiment, func.count(WebRecord.id)).filter(
            func.date(WebRecord.published_at) == day_start
        )
        if cat != "All":
            q = q.filter(WebRecord.category == cat)
        rows = q.group_by(WebRecord.sentiment).all()
        total_cnt = sum(int(c) for _, c in rows)
        if total_cnt == 0:
            continue
        score_sum = sum(SENTIMENT_SCORE_MAP.get(s, 0.0) * int(c) for s, c in rows)
        avg_sent = round(score_sum / total_cnt, 4)

        metric = (
            db.query(DailyMetric)
            .filter(DailyMetric.date == d, DailyMetric.category == cat)
            .first()
        )
        if metric:
            metric.record_count = total_cnt
            metric.avg_sentiment = avg_sent
        else:
            db.add(
                DailyMetric(
                    date=d,
                    category=cat,
                    record_count=total_cnt,
                    avg_sentiment=avg_sent,
                    anomaly_score=0.0,
                    is_anomaly=False,
                    spike_pct=0.0,
                )
            )
    db.commit()
    recompute_daily_anomalies(db)


@router.post("/pipeline/run", response_model=PipelineRunResponse)
def run_live_pipeline(db: Session = Depends(get_db)) -> PipelineRunResponse:
    """Trigger live web/RSS extraction, Pydantic validation, deduplication, and ML scoring."""
    raw_records = fetch_live_records(target_count=12)
    validated, duplicates_skipped = validate_and_deduplicate(raw_records, db)

    new_orm_rows: List[WebRecord] = []
    for item in validated:
        new_orm_rows.append(
            WebRecord(
                title=item.title,
                source=item.source,
                category=item.category,
                summary=item.summary,
                sentiment=item.sentiment,
                confidence=item.confidence,
                topic_tag=item.topic_tag,
                published_at=item.published_at,
                record_hash=item.record_hash,
            )
        )

    if new_orm_rows:
        db.add_all(new_orm_rows)
        db.commit()
        _update_daily_metrics_for_new_records(db, new_orm_rows)

    total_records = int(db.query(func.count(WebRecord.id)).scalar() or 0)
    ingested_count = len(new_orm_rows)

    return PipelineRunResponse(
        status="success",
        fetched_count=len(raw_records),
        ingested_count=ingested_count,
        duplicates_skipped=duplicates_skipped,
        total_records=total_records,
        message=(
            f"Ingested {ingested_count} new validated intelligence records "
            f"({duplicates_skipped} duplicates filtered)."
        ),
    )


@router.get("/records", response_model=PaginatedRecordsResponse)
def list_records(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    search: str = Query(default=""),
    category: str = Query(default="All"),
    sentiment: str = Query(default="All"),
    db: Session = Depends(get_db),
) -> PaginatedRecordsResponse:
    """Paginated, searchable, category- and sentiment-filterable record explorer."""
    query = db.query(WebRecord)

    if category and category != "All":
        query = query.filter(WebRecord.category == category)
    if sentiment and sentiment != "All":
        query = query.filter(WebRecord.sentiment == sentiment)

    cleaned_search = search.strip()
    if cleaned_search:
        pattern = f"%{cleaned_search}%"
        query = query.filter(
            or_(
                WebRecord.title.ilike(pattern),
                WebRecord.source.ilike(pattern),
                WebRecord.topic_tag.ilike(pattern),
            )
        )

    total = int(query.with_entities(func.count(WebRecord.id)).scalar() or 0)
    total_pages = max(1, math.ceil(total / page_size))
    safe_page = min(page, total_pages)
    offset = (safe_page - 1) * page_size

    items = (
        query.order_by(WebRecord.published_at.desc(), WebRecord.id.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )

    return PaginatedRecordsResponse(
        items=[WebRecordOut.model_validate(row) for row in items],
        total=total,
        page=safe_page,
        page_size=page_size,
        total_pages=total_pages,
    )
