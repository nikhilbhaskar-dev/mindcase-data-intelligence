from datetime import datetime, date as dt_date
from typing import List, Optional, Literal
from pydantic import BaseModel, ConfigDict, Field


SentimentLabel = Literal["Positive", "Neutral", "Negative"]
CategoryName = Literal["AI & Cloud", "FinTech", "Enterprise SaaS", "Consumer Tech"]


class RawRecordIn(BaseModel):
    """Incoming raw web/RSS article payload prior to validation and ML scoring."""

    title: str = Field(..., min_length=5, max_length=512)
    source: str = Field(..., min_length=2, max_length=128)
    category: str = Field(default="AI & Cloud", max_length=64)
    summary: str = Field(..., min_length=10)
    topic_tag: Optional[str] = Field(default=None, max_length=64)
    published_at: Optional[datetime] = None


class ValidatedRecord(BaseModel):
    """Normalized, deduplicated, and ML-scored record ready for persistence."""

    model_config = ConfigDict(from_attributes=True)

    title: str
    source: str
    category: CategoryName
    summary: str
    sentiment: SentimentLabel
    confidence: float = Field(..., ge=0.0, le=1.0)
    topic_tag: str
    published_at: datetime
    record_hash: str


class WebRecordOut(BaseModel):
    """Serialized record returned by the Record Explorer endpoint."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    source: str
    category: str
    summary: str
    sentiment: str
    confidence: float
    topic_tag: str
    published_at: datetime
    record_hash: str


class PaginatedRecordsResponse(BaseModel):
    """Paginated response wrapper for searchable records."""

    items: List[WebRecordOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class OverviewKPIResponse(BaseModel):
    """Top-level platform KPIs for the dashboard header cards."""

    total_records: int
    model_f1_score: float
    active_anomalies: int
    analysis_time_saved_pct: int
    db_backend: str
    is_postgres: bool
    positive_pct: float
    neutral_pct: float
    negative_pct: float
    last_updated: datetime


class TrendPoint(BaseModel):
    """Single day observation in the trend & anomaly time-series."""

    date: dt_date
    category: str
    record_count: int
    avg_sentiment: float
    anomaly_score: float
    is_anomaly: bool
    spike_pct: float
    anomaly_reason: Optional[str] = None


class TrendsResponse(BaseModel):
    """Time-series trend and anomaly detection payload."""

    category: str
    days: int
    series: List[TrendPoint]


class CategorySentimentItem(BaseModel):
    """Sentiment count and share breakdown for a single category."""

    category: str
    positive: int
    neutral: int
    negative: int
    total: int
    positive_pct: float
    neutral_pct: float
    negative_pct: float


class TopicVelocityItem(BaseModel):
    """7-day rolling topic velocity metric."""

    topic_tag: str
    category: str
    current_7d_count: int
    prior_7d_count: int
    velocity_pct: float
    dominant_sentiment: str


class SentimentResponse(BaseModel):
    """Sentiment breakdown across categories plus emerging topic velocity."""

    category_breakdown: List[CategorySentimentItem]
    emerging_topics: List[TopicVelocityItem]


class AnomalyAlertItem(BaseModel):
    """Detailed alert item explaining a detected volume spike or sentiment drop."""

    date: dt_date
    category: str
    severity: Literal["Critical", "High", "Moderate"]
    record_count: int
    avg_sentiment: float
    anomaly_score: float
    spike_pct: float
    reason: str


class AnomaliesResponse(BaseModel):
    """List of active detected anomalies."""

    category: str
    total_alerts: int
    alerts: List[AnomalyAlertItem]


class PipelineRunResponse(BaseModel):
    """Response returned after triggering live web/RSS extraction."""

    status: str
    fetched_count: int
    ingested_count: int
    duplicates_skipped: int
    total_records: int
    message: str


class ReportGenerateRequest(BaseModel):
    """Optional request parameters for AI executive report generation."""

    category: str = "All"
    focus: Optional[str] = None


class IntelligenceReportOut(BaseModel):
    """Generated AI executive intelligence report."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    markdown_content: str
    created_at: datetime


class ReportHistoryResponse(BaseModel):
    """List of previously generated AI executive reports."""

    reports: List[IntelligenceReportOut]
