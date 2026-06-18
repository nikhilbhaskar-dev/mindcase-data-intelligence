from datetime import datetime, date
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    Index,
    Integer,
    String,
    Text,
)

from app.core.database import Base


class WebRecord(Base):
    """Indexed web/market intelligence record validated and scored by ML."""

    __tablename__ = "web_records"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(512), nullable=False, index=True)
    source = Column(String(128), nullable=False, index=True)
    category = Column(String(64), nullable=False, index=True)
    summary = Column(Text, nullable=False)
    sentiment = Column(String(16), nullable=False, index=True)
    confidence = Column(Float, nullable=False)
    topic_tag = Column(String(64), nullable=False, index=True)
    published_at = Column(DateTime, nullable=False, index=True)
    record_hash = Column(String(64), unique=True, nullable=False, index=True)

    __table_args__ = (
        Index("ix_webrecord_cat_pub", "category", "published_at"),
        Index("ix_webrecord_cat_sent", "category", "sentiment"),
    )


class DailyMetric(Base):
    """Pre-aggregated daily volume, average sentiment, and anomaly detection flags."""

    __tablename__ = "daily_metrics"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, index=True)
    category = Column(String(64), nullable=False, index=True)
    record_count = Column(Integer, nullable=False, default=0)
    avg_sentiment = Column(Float, nullable=False, default=0.0)
    anomaly_score = Column(Float, nullable=False, default=0.0)
    is_anomaly = Column(Boolean, nullable=False, default=False, index=True)
    spike_pct = Column(Float, nullable=False, default=0.0)
    anomaly_reason = Column(String(512), nullable=True)

    __table_args__ = (
        Index("ix_dailymetric_date_cat", "date", "category", unique=True),
    )


class IntelligenceReport(Base):
    """Persisted AI executive intelligence reports generated from analytics data."""

    __tablename__ = "intelligence_reports"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(256), nullable=False)
    markdown_content = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
