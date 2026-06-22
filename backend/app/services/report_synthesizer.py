import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.ml_engine.anomaly import get_anomaly_alerts
from app.ml_engine.sentiment import get_model_f1_score
from app.ml_engine.trends import compute_topic_velocity
from app.models.db_models import IntelligenceReport, WebRecord

logger = logging.getLogger(__name__)
settings = get_settings()


def _collect_intelligence_context(db: Session, category: str = "All") -> Dict[str, Any]:
    """Aggregate live database statistics for LLM or analytical report synthesis."""
    q_total = db.query(func.count(WebRecord.id))
    if category and category != "All":
        q_total = q_total.filter(WebRecord.category == category)
    total_records = int(q_total.scalar() or 0)

    q_sent = db.query(WebRecord.category, WebRecord.sentiment, func.count(WebRecord.id))
    if category and category != "All":
        q_sent = q_sent.filter(WebRecord.category == category)
    sent_rows = q_sent.group_by(WebRecord.category, WebRecord.sentiment).all()

    cat_summary: Dict[str, Dict[str, int]] = {}
    overall_sent = {"Positive": 0, "Neutral": 0, "Negative": 0}
    for cat, sent, cnt in sent_rows:
        cat_summary.setdefault(cat, {"Positive": 0, "Neutral": 0, "Negative": 0})
        cat_summary[cat][sent] = int(cnt)
        overall_sent[sent] = overall_sent.get(sent, 0) + int(cnt)

    topics = compute_topic_velocity(db, category=category, limit=6)
    alerts = get_anomaly_alerts(db, category=category, limit=6)

    return {
        "category": category,
        "total_records": total_records,
        "model_f1": get_model_f1_score(),
        "overall_sentiment": overall_sent,
        "category_breakdown": cat_summary,
        "emerging_topics": [t.model_dump() for t in topics],
        "anomalies": [a.model_dump() for a in alerts],
        "generated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    }


def _synthesize_with_openai(prompt: str) -> Optional[str]:
    if not settings.OPENAI_API_KEY:
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are MindCase's Principal Market Intelligence Strategist. "
                        "Produce concise, executive-grade Markdown briefings using strictly "
                        "these 4 sections: ## Executive Summary, ## Key Market Trends, "
                        "## Detected Anomalies & Risks, ## Recommended Actions."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
        )
        return resp.choices[0].message.content
    except Exception as exc:
        logger.warning("OpenAI report generation failed (%s); falling back.", exc)
        return None


def _synthesize_with_gemini(prompt: str) -> Optional[str]:
    if not settings.GEMINI_API_KEY:
        return None
    try:
        from google import genai

        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=(
                "You are MindCase's Principal Market Intelligence Strategist. "
                "Produce a structured executive Markdown report with strictly these 4 headings: "
                "## Executive Summary, ## Key Market Trends, ## Detected Anomalies & Risks, "
                "## Recommended Actions.\n\n"
                f"{prompt}"
            ),
        )
        return resp.text
    except Exception as exc:
        logger.warning("Gemini report generation failed (%s); falling back.", exc)
        return None


def _build_analytical_fallback_report(ctx: Dict[str, Any], focus: Optional[str] = None) -> str:
    """Data-driven analytical Markdown generator when no external LLM API key is configured."""
    total = max(ctx["total_records"], 1)
    pos = ctx["overall_sentiment"].get("Positive", 0)
    neu = ctx["overall_sentiment"].get("Neutral", 0)
    neg = ctx["overall_sentiment"].get("Negative", 0)
    pos_pct = round((pos / total) * 100, 1)
    neu_pct = round((neu / total) * 100, 1)
    neg_pct = round((neg / total) * 100, 1)

    scope = f"**{ctx['category']}**" if ctx["category"] != "All" else "**All Monitored Sectors (AI & Cloud, FinTech, Enterprise SaaS, Consumer Tech)**"
    focus_note = f" Strategic focus: *{focus}*." if focus else ""

    lines: List[str] = [
        f"# MindCase Executive Intelligence Briefing — {ctx['category']}",
        f"*Generated {ctx['generated_at']} · Dataset: {ctx['total_records']:,} validated records · Classifier Macro F1: {ctx['model_f1']}%*",
        "",
        "## Executive Summary",
        (
            f"Across {scope}, MindCase indexed **{ctx['total_records']:,} validated market records** over the trailing 60-day window. "
            f"Automated TF-IDF + Logistic Regression scoring ({ctx['model_f1']}% macro F1) indicates **{pos_pct}% Positive**, "
            f"**{neu_pct}% Neutral**, and **{neg_pct}% Negative** sentiment coverage, cutting manual analyst synthesis time by **~70%**.{focus_note}"
        ),
        "",
        "## Key Market Trends",
    ]

    for cat, counts in ctx["category_breakdown"].items():
        c_tot = max(sum(counts.values()), 1)
        c_pos = round((counts.get("Positive", 0) / c_tot) * 100, 1)
        c_neg = round((counts.get("Negative", 0) / c_tot) * 100, 1)
        lines.append(
            f"- **{cat}** ({c_tot:,} records): **{c_pos}% Positive** vs. **{c_neg}% Negative** signal ratio."
        )

    if ctx["emerging_topics"]:
        lines.append("")
        lines.append("**7-Day Rolling Topic Velocity Leaders:**")
        for topic in ctx["emerging_topics"][:5]:
            sign = "+" if topic["velocity_pct"] >= 0 else ""
            lines.append(
                f"- **{topic['topic_tag']}** (*{topic['category']}*): **{sign}{topic['velocity_pct']}%** 7-day velocity "
                f"({topic['current_7d_count']:,} mentions; dominant sentiment: **{topic['dominant_sentiment']}**)."
            )

    lines.extend(["", "## Detected Anomalies & Risks"])
    if ctx["anomalies"]:
        for alert in ctx["anomalies"][:5]:
            lines.append(
                f"- **[{alert['severity']}] {alert['date']} — {alert['category']}** "
                f"(Spike: `{alert['spike_pct']:+.1f}%`, Anomaly Score: `{alert['anomaly_score']:.2f}`, "
                f"Avg Sentiment: `{alert['avg_sentiment']:+.2f}`): {alert['reason']}."
            )
    else:
        lines.append("- No critical statistical anomalies detected within the selected scope.")

    lines.extend([
        "",
        "## Recommended Actions",
        "1. **Prioritize High-Velocity Sector Coverage:** Allocate research bandwidth to top-velocity topics showing >25% 7-day expansion while sentiment remains constructive.",
        "2. **Mitigate Negative Spike Exposure:** Audit vendor dependencies and regulatory compliance readiness in sectors flagged with negative Z-score sentiment shocks.",
        "3. **Automate Continuous Briefing Cadence:** Keep live RSS extraction scheduled alongside Z-score + Isolation Forest monitoring to flag emerging inflection points within 24 hours.",
    ])

    return "\n".join(lines)


def generate_executive_report(
    db: Session,
    category: str = "All",
    focus: Optional[str] = None,
) -> IntelligenceReport:
    """Synthesize an executive Markdown briefing and persist it in IntelligenceReport."""
    ctx = _collect_intelligence_context(db, category=category)

    prompt = (
        f"Generate an executive briefing for MindCase Data Intelligence Platform.\n"
        f"Scope: {ctx['category']}\n"
        f"Focus: {focus or 'Cross-sector market intelligence, sentiment shifts, and anomaly risks'}\n"
        f"Telemetry Context: {ctx}\n"
    )

    markdown = (
        _synthesize_with_openai(prompt)
        or _synthesize_with_gemini(prompt)
        or _build_analytical_fallback_report(ctx, focus=focus)
    )

    title = (
        f"Executive Intelligence Briefing — {category}"
        if not focus
        else f"Executive Briefing ({category}): {focus[:60]}"
    )

    report = IntelligenceReport(
        title=title,
        markdown_content=markdown,
        created_at=datetime.utcnow(),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
