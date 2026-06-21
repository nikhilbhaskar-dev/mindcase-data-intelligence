from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.db_models import WebRecord
from app.models.schemas import TopicVelocityItem


def compute_topic_velocity(
    db: Session,
    category: str = "All",
    limit: int = 8,
) -> List[TopicVelocityItem]:
    """
    Compute 7-day rolling topic velocity by comparing topic frequency over the
    most recent 7 days against the prior 7-day baseline window.
    """
    max_dt = db.query(func.max(WebRecord.published_at)).scalar()
    if not max_dt:
        return []

    recent_start = max_dt - timedelta(days=7)
    prior_start = max_dt - timedelta(days=14)

    def _query_window(start_dt: datetime, end_dt: datetime) -> List[Tuple[str, str, str, int]]:
        q = db.query(
            WebRecord.topic_tag,
            WebRecord.category,
            WebRecord.sentiment,
            func.count(WebRecord.id),
        ).filter(
            WebRecord.published_at >= start_dt,
            WebRecord.published_at < end_dt,
        )
        if category and category != "All":
            q = q.filter(WebRecord.category == category)
        return q.group_by(
            WebRecord.topic_tag,
            WebRecord.category,
            WebRecord.sentiment,
        ).all()

    recent_rows = _query_window(recent_start, max_dt + timedelta(seconds=1))
    prior_rows = _query_window(prior_start, recent_start)

    recent_counts: Dict[Tuple[str, str], int] = defaultdict(int)
    sentiment_tally: Dict[Tuple[str, str], Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for topic, cat, sent, cnt in recent_rows:
        key = (topic, cat)
        recent_counts[key] += int(cnt)
        sentiment_tally[key][sent] += int(cnt)

    prior_counts: Dict[Tuple[str, str], int] = defaultdict(int)
    for topic, cat, _sent, cnt in prior_rows:
        prior_counts[(topic, cat)] += int(cnt)

    items: List[TopicVelocityItem] = []
    for key, cur_cnt in recent_counts.items():
        topic, cat = key
        prev_cnt = prior_counts.get(key, 0)
        if prev_cnt > 0:
            velocity = ((cur_cnt - prev_cnt) / prev_cnt) * 100.0
        else:
            velocity = 100.0 if cur_cnt > 0 else 0.0

        sent_map = sentiment_tally[key]
        dominant = max(sent_map.items(), key=lambda kv: kv[1])[0] if sent_map else "Neutral"

        items.append(
            TopicVelocityItem(
                topic_tag=topic,
                category=cat,
                current_7d_count=cur_cnt,
                prior_7d_count=prev_cnt,
                velocity_pct=round(velocity, 1),
                dominant_sentiment=dominant,
            )
        )

    items.sort(key=lambda x: (x.velocity_pct, x.current_7d_count), reverse=True)
    return items[:limit]
