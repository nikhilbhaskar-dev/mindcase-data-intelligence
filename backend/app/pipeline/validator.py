import hashlib
import html
import re
from datetime import datetime
from typing import Iterable, List, Tuple, Set
from sqlalchemy.orm import Session

from app.models.db_models import WebRecord
from app.models.schemas import RawRecordIn, ValidatedRecord

VALID_CATEGORIES = ("AI & Cloud", "FinTech", "Enterprise SaaS", "Consumer Tech")

POSITIVE_CUES = {
    "accelerate", "accelerates", "surge", "surges", "surging", "record", "strong",
    "growth", "gains", "efficiency", "slash", "unlock", "reliability", "expansion",
    "propelled", "boost", "boosting", "breakthrough", "outperform", "retention",
}
NEGATIVE_CUES = {
    "delay", "delays", "tighten", "flaw", "soften", "risk", "churn", "overhead",
    "bottleneck", "bottlenecks", "gap", "gaps", "decline", "drop", "slump", "breach",
    "compression", "emergency", "pressures", "tempered", "loss", "losses", "fine",
}


def normalize_text(text: str) -> str:
    """Unescape HTML entities, strip control chars, and collapse whitespace."""
    cleaned = html.unescape(text or "")
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def normalize_category(category: str) -> str:
    """Map free-form category strings into one of the four canonical MindCase sectors."""
    lowered = (category or "").lower()
    if "ai" in lowered or "cloud" in lowered:
        return "AI & Cloud"
    if "fin" in lowered or "bank" in lowered or "pay" in lowered:
        return "FinTech"
    if "saas" in lowered or "enterprise" in lowered or "b2b" in lowered:
        return "Enterprise SaaS"
    if "consumer" in lowered or "device" in lowered or "hardware" in lowered:
        return "Consumer Tech"
    return category if category in VALID_CATEGORIES else "AI & Cloud"


def compute_record_hash(title: str, source: str) -> str:
    """Compute a deterministic SHA-256 deduplication hash from normalized title and source."""
    key = f"{normalize_text(title).lower()}::{normalize_text(source).lower()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def _score_text_sentiment(text: str) -> Tuple[str, float]:
    """Score text sentiment using the ML classifier if available, else lexical baseline."""
    try:
        from app.ml_engine.sentiment import predict_sentiment

        return predict_sentiment(text)
    except Exception:
        tokens = set(re.findall(r"[a-z]+", text.lower()))
        pos_hits = len(tokens & POSITIVE_CUES)
        neg_hits = len(tokens & NEGATIVE_CUES)
        if pos_hits > neg_hits:
            conf = min(0.94, 0.72 + 0.06 * (pos_hits - neg_hits))
            return "Positive", round(conf, 4)
        if neg_hits > pos_hits:
            conf = min(0.94, 0.72 + 0.06 * (neg_hits - pos_hits))
            return "Negative", round(conf, 4)
        return "Neutral", 0.78


def validate_and_deduplicate(
    raw_records: Iterable[RawRecordIn],
    db: Session,
) -> Tuple[List[ValidatedRecord], int]:
    """Normalize, score, validate with Pydantic v2, and deduplicate against DB and batch."""
    candidates: List[Tuple[RawRecordIn, str, str, str, str, str]] = []
    batch_hashes: Set[str] = set()
    duplicates_skipped = 0

    for raw in raw_records:
        title = normalize_text(raw.title)[:500]
        source = normalize_text(raw.source)[:120]
        summary = normalize_text(raw.summary)[:1500]
        if len(title) < 5 or len(summary) < 10:
            continue

        category = normalize_category(raw.category)
        topic_tag = normalize_text(raw.topic_tag or "Market Intelligence")[:64]
        rec_hash = compute_record_hash(title, source)

        if rec_hash in batch_hashes:
            duplicates_skipped += 1
            continue

        batch_hashes.add(rec_hash)
        candidates.append((raw, title, source, category, summary, topic_tag, rec_hash))

    if not candidates:
        return [], duplicates_skipped

    existing_hashes = {
        row[0]
        for row in db.query(WebRecord.record_hash)
        .filter(WebRecord.record_hash.in_(list(batch_hashes)))
        .all()
    }

    validated: List[ValidatedRecord] = []
    for raw, title, source, category, summary, topic_tag, rec_hash in candidates:
        if rec_hash in existing_hashes:
            duplicates_skipped += 1
            continue

        sentiment_label, confidence = _score_text_sentiment(f"{title}. {summary}")
        record = ValidatedRecord(
            title=title,
            source=source,
            category=category,
            summary=summary,
            sentiment=sentiment_label,
            confidence=confidence,
            topic_tag=topic_tag,
            published_at=raw.published_at or datetime.utcnow(),
            record_hash=rec_hash,
        )
        validated.append(record)

    return validated, duplicates_skipped
