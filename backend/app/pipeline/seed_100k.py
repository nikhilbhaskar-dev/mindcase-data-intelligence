import hashlib
import logging
import random
from collections import defaultdict
from datetime import datetime, timedelta, date
from typing import Dict, List, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import SessionLocal, Base, engine
from app.models.db_models import DailyMetric, WebRecord

logger = logging.getLogger(__name__)

CATEGORIES = ("AI & Cloud", "FinTech", "Enterprise SaaS", "Consumer Tech")

SOURCES_BY_CATEGORY: Dict[str, List[str]] = {
    "AI & Cloud": ["TechCrunch", "VentureBeat", "Hacker News", "MIT Tech Review", "The Information"],
    "FinTech": ["Finextra", "Bloomberg Markets", "FT Alphaville", "PYMNTS", "CoinDesk"],
    "Enterprise SaaS": ["SaaStr Brief", "InfoWorld", "The Register", "TechTarget", "ZDNet"],
    "Consumer Tech": ["The Verge", "Ars Technica", "Wired", "Engadget", "9to5Mac"],
}

TOPICS_BY_CATEGORY: Dict[str, List[str]] = {
    "AI & Cloud": ["Agentic AI", "LLM Inference", "GPU Clusters", "Cloud Native", "Vector Search"],
    "FinTech": ["Instant Rails", "RegTech Compliance", "Embedded Finance", "Fraud Defense", "Treasury Ops"],
    "Enterprise SaaS": ["AI Copilots", "Zero-Trust IAM", "Data Lakehouse", "Usage Pricing", "RevOps Automation"],
    "Consumer Tech": ["Edge Silicon", "Smart Wearables", "Spatial Computing", "Creator Economy", "Battery Tech"],
}

TEMPLATES: Dict[str, Dict[str, List[Tuple[str, str]]]] = {
    "AI & Cloud": {
        "Positive": [
            (
                "Enterprise {topic} deployments cut inference latency by {pct}% across production clusters",
                "Engineering benchmarks confirm major throughput gains and lower cloud spend as organizations standardize on {topic} pipelines.",
            ),
            (
                "Hyperscalers expand {topic} capacity amid surging enterprise AI adoption",
                "Quarterly infrastructure reports highlight record utilization and strong ROI from automated {topic} workflows.",
            ),
            (
                "Open-weights reasoning breakthrough accelerates {topic} commercialization",
                "Developers reported rapid accuracy improvements and seamless multi-region deployment across managed cloud platforms.",
            ),
        ],
        "Neutral": [
            (
                "Cloud standards consortium publishes updated {topic} interoperability draft",
                "Working group members outlined reference architectures and telemetry specifications for cross-cloud orchestration.",
            ),
            (
                "Annual infrastructure survey benchmarks {topic} adoption across mid-market firms",
                "Respondents reported steady pilot-to-production transitions with mixed budget allocation across Q3.",
            ),
        ],
        "Negative": [
            (
                "Power grid bottlenecks delay {topic} datacenter expansion across key regions",
                "Utility interconnect backlogs and rising thermal cooling expenses forced operators to revise deployment timelines.",
            ),
            (
                "Escalating GPU memory shortages pressure {topic} serving margins",
                "Cloud buyers face extended lead times and higher reserved-instance pricing amid supply constraints.",
            ),
        ],
    },
    "FinTech": {
        "Positive": [
            (
                "Cross-border {topic} volume climbs {pct}% as corporate treasuries modernize rails",
                "Institutional settlement networks reported faster clearing times and higher liquidity efficiency across major corridors.",
            ),
            (
                "Next-gen {topic} risk models reduce payment false positives by {pct}%",
                "Real-time anomaly scoring boosted merchant approval rates while maintaining strict fraud containment.",
            ),
        ],
        "Neutral": [
            (
                "Central bank working group releases technical memo on {topic} governance",
                "Industry participants reviewed proposed ISO messaging standards and quarterly audit reporting intervals.",
            ),
            (
                "Regional banks evaluate modular {topic} vendors for core ledger upgrades",
                "Procurement committees compared multi-cloud resilience and API latency benchmarks ahead of RFP selection.",
            ),
        ],
        "Negative": [
            (
                "Tighter regulatory capital audits slow {topic} onboarding across fintech sponsors",
                "Compliance reviews uncovered reconciliation gaps at middleware providers, increasing oversight costs and launch delays.",
            ),
            (
                "Rising credit delinquencies weigh on {topic} lending unit economics",
                "Quarterly portfolio disclosures signaled elevated provisioning requirements and tighter underwriting thresholds.",
            ),
        ],
    },
    "Enterprise SaaS": {
        "Positive": [
            (
                "B2B leaders post {pct}% net retention surge driven by {topic} expansion tiers",
                "Enterprise buyers consolidated point tools onto unified SaaS suites featuring embedded automation and governance.",
            ),
            (
                "Automated {topic} rollouts slash analyst review cycles across global ops teams",
                "Customer telemetry confirmed strong seat engagement and faster time-to-value for newly onboarded enterprise accounts.",
            ),
        ],
        "Neutral": [
            (
                "Enterprise procurement teams standardize {topic} SOC2 compliance checklists",
                "Security architects published updated vendor assessment templates covering encryption and audit log retention.",
            ),
            (
                "Mid-market SaaS benchmark tracks {topic} hybrid pricing experiments",
                "Vendors continue testing blended platform fees alongside consumption-based metering tiers.",
            ),
        ],
        "Negative": [
            (
                "Seat consolidation pressures trigger slower {topic} renewal cycles",
                "CFO budget scrutiny prompted enterprise customers to trim underutilized licenses and delay multi-year expansions.",
            ),
            (
                "Token validation flaw in {topic} connector sparks urgent security patching",
                "IT administrators rotated OAuth credentials following disclosures affecting multi-tenant cloud integrations.",
            ),
        ],
    },
    "Consumer Tech": {
        "Positive": [
            (
                "Next-gen {topic} launch drives {pct}% surge in pre-order ecosystem demand",
                "Hardware reviewers praised dramatic battery efficiency gains and sub-second on-device neural processing.",
            ),
            (
                "Subscription attach rates climb for {topic} health and media bundles",
                "Retail channel checks point to resilient consumer upgrades and strong recurring services revenue.",
            ),
        ],
        "Neutral": [
            (
                "Supply chain report details {topic} component sourcing shifts for next cycle",
                "Analysts tracked gradual assembly diversification and steady panel inventory across flagship lines.",
            ),
            (
                "Consumer electronics expo previews standardized {topic} connectivity specs",
                "Device makers demonstrated cross-platform pairing protocols slated for late-year firmware updates.",
            ),
        ],
        "Negative": [
            (
                "High component costs dampen {topic} shipment forecasts for upcoming quarter",
                "Retail analysts cited price elasticity headwinds and slower replacement cycles in mature hardware tiers.",
            ),
            (
                "Thermal throttling bug prompts firmware rollback on flagship {topic} devices",
                "Early adopters reported degraded sustained performance prior to an emergency software hotfix.",
            ),
        ],
    },
}

# Realistic anomaly events across the 60-day window (days_ago, category) -> (multiplier, sentiment_weights, forced_topic)
ANOMALY_EVENTS: Dict[Tuple[int, str], Tuple[float, Tuple[float, float, float], str]] = {
    (4, "AI & Cloud"): (2.45, (0.76, 0.16, 0.08), "Agentic AI"),
    (9, "FinTech"): (2.15, (0.14, 0.22, 0.64), "RegTech Compliance"),
    (17, "Enterprise SaaS"): (2.12, (0.74, 0.18, 0.08), "AI Copilots"),
    (26, "Consumer Tech"): (2.28, (0.72, 0.18, 0.10), "Edge Silicon"),
    (38, "AI & Cloud"): (1.92, (0.16, 0.22, 0.62), "GPU Clusters"),
    (49, "FinTech"): (2.05, (0.70, 0.20, 0.10), "Instant Rails"),
}

BASE_DAILY_PER_CATEGORY: Dict[str, int] = {
    "AI & Cloud": 450,
    "FinTech": 395,
    "Enterprise SaaS": 385,
    "Consumer Tech": 345,
}

BASE_SENTIMENT_WEIGHTS: Dict[str, Tuple[float, float, float]] = {
    "AI & Cloud": (0.56, 0.27, 0.17),
    "FinTech": (0.44, 0.32, 0.24),
    "Enterprise SaaS": (0.52, 0.30, 0.18),
    "Consumer Tech": (0.48, 0.31, 0.21),
}

SENTIMENT_SCORE_MAP = {"Positive": 1.0, "Neutral": 0.0, "Negative": -1.0}


def _pick_sentiment(rng: random.Random, weights: Tuple[float, float, float]) -> Tuple[str, float]:
    r = rng.random()
    pos_w, neu_w, _ = weights
    if r < pos_w:
        return "Positive", round(rng.uniform(0.84, 0.98), 4)
    if r < pos_w + neu_w:
        return "Neutral", round(rng.uniform(0.76, 0.93), 4)
    return "Negative", round(rng.uniform(0.82, 0.97), 4)


def _compute_baseline_daily_metrics(daily_stats: Dict[Tuple[date, str], List[float]]) -> List[dict]:
    """Compute DailyMetric rows with rolling Z-score anomaly flags (augmented by ML engine when available)."""
    categories_to_compute = list(CATEGORIES) + ["All"]
    # Build "All" aggregate per date
    all_by_date: Dict[date, List[float]] = defaultdict(list)
    for (d, _cat), scores in daily_stats.items():
        all_by_date[d].extend(scores)
    for d, scores in all_by_date.items():
        daily_stats[(d, "All")] = scores

    metric_rows: List[dict] = []
    for cat in categories_to_compute:
        dates_sorted = sorted(d for (d, c) in daily_stats.keys() if c == cat)
        counts = [len(daily_stats[(d, cat)]) for d in dates_sorted]
        sentiments = [sum(daily_stats[(d, cat)]) / max(len(daily_stats[(d, cat)]), 1) for d in dates_sorted]

        for idx, d in enumerate(dates_sorted):
            window_start = max(0, idx - 7)
            baseline_counts = counts[window_start:idx] or counts[: max(1, idx + 1)]
            baseline_sents = sentiments[window_start:idx] or sentiments[: max(1, idx + 1)]

            mean_cnt = sum(baseline_counts) / len(baseline_counts)
            var_cnt = sum((x - mean_cnt) ** 2 for x in baseline_counts) / max(len(baseline_counts), 1)
            std_cnt = max(var_cnt ** 0.5, 1.0)
            z_vol = (counts[idx] - mean_cnt) / std_cnt

            mean_sent = sum(baseline_sents) / len(baseline_sents)
            var_sent = sum((x - mean_sent) ** 2 for x in baseline_sents) / max(len(baseline_sents), 1)
            std_sent = max(var_sent ** 0.5, 0.05)
            z_sent = (sentiments[idx] - mean_sent) / std_sent

            spike_pct = ((counts[idx] - mean_cnt) / max(mean_cnt, 1.0)) * 100.0
            combined_z = max(abs(z_vol), abs(z_sent) * 0.85)
            anomaly_score = round(min(0.99, combined_z / 4.5), 4)
            is_anomaly = idx >= 3 and (z_vol >= 2.0 or z_sent <= -2.1)

            reason = None
            if is_anomaly:
                if z_sent <= -2.0 and z_vol >= 1.5:
                    reason = (
                        f"Volume surged +{spike_pct:.0f}% with sharp sentiment drop "
                        f"({sentiments[idx]:+.2f}) in {cat} coverage"
                    )
                elif z_sent <= -2.0:
                    reason = (
                        f"Negative sentiment shock ({sentiments[idx]:+.2f}, Z={z_sent:.2f}) "
                        f"detected across {cat} feeds"
                    )
                else:
                    reason = (
                        f"Abnormal volume spike +{spike_pct:.0f}% above 7-day rolling baseline "
                        f"(Z={z_vol:.2f}) in {cat}"
                    )

            metric_rows.append(
                {
                    "date": d,
                    "category": cat,
                    "record_count": counts[idx],
                    "avg_sentiment": round(sentiments[idx], 4),
                    "anomaly_score": anomaly_score,
                    "is_anomaly": is_anomaly,
                    "spike_pct": round(spike_pct, 1),
                    "anomaly_reason": reason,
                }
            )
    return metric_rows


def seed_database(db: Session, target_count: int = 100450) -> int:
    """High-speed bulk loader generating 100,000+ realistic multi-sector records across 60 days."""
    existing = db.query(func.count(WebRecord.id)).scalar() or 0
    if existing >= target_count:
        logger.info("Database already contains %d records; skipping seed.", existing)
        return existing

    rng = random.Random(20260619)
    now = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
    today = now.date()

    daily_sentiment_scores: Dict[Tuple[date, str], List[float]] = defaultdict(list)
    batch: List[dict] = []
    inserted_total = 0
    seq_id = 0

    # Generate 60 days (59 days ago .. today)
    for days_ago in range(59, -1, -1):
        current_date = today - timedelta(days=days_ago)
        for category in CATEGORIES:
            base_n = BASE_DAILY_PER_CATEGORY[category]
            noise = rng.uniform(0.92, 1.09)
            mult = 1.0
            sent_weights = BASE_SENTIMENT_WEIGHTS[category]
            forced_topic = None

            if (days_ago, category) in ANOMALY_EVENTS:
                mult, sent_weights, forced_topic = ANOMALY_EVENTS[(days_ago, category)]

            day_count = int(base_n * noise * mult)
            sources = SOURCES_BY_CATEGORY[category]
            topics = TOPICS_BY_CATEGORY[category]

            for i in range(day_count):
                seq_id += 1
                sentiment, confidence = _pick_sentiment(rng, sent_weights)

                # Boost emerging recent-7-day topics realistically for velocity metrics
                if forced_topic and rng.random() < 0.62:
                    topic = forced_topic
                elif days_ago < 7 and rng.random() < 0.38:
                    topic = topics[0]
                else:
                    topic = rng.choice(topics)

                tpl_title, tpl_summary = rng.choice(TEMPLATES[category][sentiment])
                pct_val = rng.randint(18, 68)
                source = rng.choice(sources)
                title = f"{tpl_title.format(topic=topic, pct=pct_val)} [#{seq_id}]"
                summary = tpl_summary.format(topic=topic, pct=pct_val)

                pub_dt = datetime.combine(current_date, datetime.min.time()) + timedelta(
                    hours=rng.randint(0, 23),
                    minutes=rng.randint(0, 59),
                    seconds=rng.randint(0, 59),
                )
                if pub_dt > now:
                    pub_dt = now - timedelta(minutes=rng.randint(1, 55))

                rec_hash = hashlib.sha256(f"{seq_id}:{title}:{source}".encode("utf-8")).hexdigest()
                daily_sentiment_scores[(current_date, category)].append(SENTIMENT_SCORE_MAP[sentiment])

                batch.append(
                    {
                        "title": title,
                        "source": source,
                        "category": category,
                        "summary": summary,
                        "sentiment": sentiment,
                        "confidence": confidence,
                        "topic_tag": topic,
                        "published_at": pub_dt,
                        "record_hash": rec_hash,
                    }
                )

                if len(batch) >= 10000:
                    db.bulk_insert_mappings(WebRecord, batch)
                    db.commit()
                    inserted_total += len(batch)
                    batch.clear()

    # Top up if slightly below target_count so we strictly exceed 100,450+
    while inserted_total + len(batch) < target_count:
        seq_id += 1
        cat = rng.choice(CATEGORIES)
        sentiment, confidence = _pick_sentiment(rng, BASE_SENTIMENT_WEIGHTS[cat])
        topic = TOPICS_BY_CATEGORY[cat][0] if rng.random() < 0.45 else rng.choice(TOPICS_BY_CATEGORY[cat])
        tpl_title, tpl_summary = rng.choice(TEMPLATES[cat][sentiment])
        pct_val = rng.randint(15, 55)
        source = rng.choice(SOURCES_BY_CATEGORY[cat])
        d_ago = rng.randint(0, 5)
        current_date = today - timedelta(days=d_ago)
        title = f"{tpl_title.format(topic=topic, pct=pct_val)} [#{seq_id}]"
        pub_dt = now - timedelta(days=d_ago, hours=rng.randint(1, 12), minutes=rng.randint(0, 59))
        rec_hash = hashlib.sha256(f"{seq_id}:{title}:{source}".encode("utf-8")).hexdigest()
        daily_sentiment_scores[(current_date, cat)].append(SENTIMENT_SCORE_MAP[sentiment])

        batch.append(
            {
                "title": title,
                "source": source,
                "category": cat,
                "summary": tpl_summary.format(topic=topic, pct=pct_val),
                "sentiment": sentiment,
                "confidence": confidence,
                "topic_tag": topic,
                "published_at": pub_dt,
                "record_hash": rec_hash,
            }
        )

    if batch:
        db.bulk_insert_mappings(WebRecord, batch)
        db.commit()
        inserted_total += len(batch)
        batch.clear()

    # Rebuild DailyMetric aggregations
    db.query(DailyMetric).delete()
    metric_rows = _compute_baseline_daily_metrics(daily_sentiment_scores)
    db.bulk_insert_mappings(DailyMetric, metric_rows)
    db.commit()

    # Upgrade anomaly flags using Isolation Forest + Z-score engine if available
    try:
        from app.ml_engine.anomaly import recompute_daily_anomalies

        recompute_daily_anomalies(db)
    except Exception as exc:
        logger.debug("ML anomaly engine not yet loaded (%s); baseline Z-score metrics persisted.", exc)

    logger.info("Seeded %d WebRecord rows and %d DailyMetric rows.", inserted_total, len(metric_rows))
    return inserted_total


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        count = seed_database(session)
        print(f"Successfully seeded {count:,} records.")
    finally:
        session.close()
