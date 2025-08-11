from __future__ import annotations

import io
import re
from collections import Counter
from datetime import datetime
from typing import List, Dict, Any, Optional, Union, Tuple

try:
    import pandas as pd  # type: ignore
except Exception:
    pd = None  # type: ignore

try:
    from wordcloud import WordCloud  # type: ignore
except Exception:
    WordCloud = None  # type: ignore


PLANNED_KEYWORDS = [
    r"coming soon",
    r"planned",
    r"roadmap",
    r"preview",
    r"beta",
    r"early access",
    r"rolling out",
]
SHIPPED_KEYWORDS = [
    r"released",
    r"available now",
    r"launched",
    r"general availability",
    r"GA",
    r"now available",
    r"shipped",
]


def classify_planned_vs_shipped(text: str) -> str:
    t = text.lower()
    for pat in SHIPPED_KEYWORDS:
        if re.search(pat, t):
            return "shipped"
    for pat in PLANNED_KEYWORDS:
        if re.search(pat, t):
            return "planned"
    return "unknown"


def _parse_date_string(date_str: str) -> Optional[datetime]:
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m-%d-%Y", "%m/%d/%Y", "%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(date_str, fmt)
        except Exception:
            continue
    if re.match(r"^\d{4}-\d{1,2}-\d{1,2}$", date_str):
        try:
            return datetime.strptime(date_str, "%Y-%m-%d")
        except Exception:
            return None
    return None


def build_timeline_dataframe(pages: List[Dict[str, Any]]) -> Union[List[Dict[str, Any]], "pd.DataFrame"]:
    rows: List[Dict[str, Any]] = []
    for page in pages:
        url = page.get("url", "")
        title = page.get("title", "")
        dates = page.get("detected_dates", [])
        for d in dates:
            dt = _parse_date_string(d) if isinstance(d, str) else None
            if dt:
                rows.append({"date": dt, "title": title, "url": url})
    if pd is None:
        return rows
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows).sort_values("date", ascending=False)
    return df


def _collect_text(pages: List[Dict[str, Any]]) -> str:
    text_parts: List[str] = []
    for page in pages:
        text_parts.extend(page.get("headings", [])[:10])
        text_parts.append(page.get("summary_text", "")[:2000])
    return " ".join([t for t in text_parts if t])


def build_wordcloud_image(pages: List[Dict[str, Any]]):
    if WordCloud is None:
        return None
    text = _collect_text(pages)
    if len(text) < 50:
        return None
    wc = WordCloud(width=900, height=500, background_color="white").generate(text)
    buf = io.BytesIO()
    wc.to_image().save(buf, format="PNG")
    buf.seek(0)
    return buf


def compute_top_word_frequencies(pages: List[Dict[str, Any]], top_n: int = 30) -> List[Tuple[str, int]]:
    text = _collect_text(pages)
    if not text:
        return []
    # Simple tokenization
    tokens = re.findall(r"[A-Za-z]{3,}", text.lower())
    stop = set(
        "the a an and or to for with from this that these those into onto within about over under across against between because while where when which whose who whom been being was were is are am it its they them their you your we our not just more most less least new update release notes feature pricing plan ai data security performance".split()
    )
    tokens = [t for t in tokens if t not in stop]
    counts = Counter(tokens)
    return counts.most_common(top_n) 