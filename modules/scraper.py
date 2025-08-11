from __future__ import annotations

import re
import time
from dataclasses import dataclass, asdict
from typing import List, Dict, Any

import requests
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
}

DATE_PATTERNS = [
    r"\b(20\d{2})[-/](0?[1-9]|1[0-2])[-/](0?[1-9]|[12][0-9]|3[01])\b",  # YYYY-MM-DD
    r"\b(0?[1-9]|1[0-2])[-/](0?[1-9]|[12][0-9]|3[01])[-/](20\d{2})\b",  # MM-DD-YYYY
    r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{1,2},\s+20\d{2}\b",
]


@dataclass
class PageUpdate:
    url: str
    title: str
    headings: List[str]
    summary_text: str
    detected_dates: List[str]


def extract_text(soup: BeautifulSoup) -> str:
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True)
    return re.sub(r"\s+", " ", text)


def extract_dates(text: str) -> List[str]:
    found: List[str] = []
    for pattern in DATE_PATTERNS:
        found.extend(re.findall(pattern, text, flags=re.IGNORECASE))
    # Normalize tuples to strings
    normalized: List[str] = []
    for entry in found:
        if isinstance(entry, tuple):
            normalized.append("-".join([str(p) for p in entry]))
        else:
            normalized.append(str(entry))
    # Deduplicate
    dedup = []
    for d in normalized:
        if d not in dedup:
            dedup.append(d)
    return dedup[:10]


@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=1, max=4))
def fetch(url: str) -> requests.Response:
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return resp


def parse_page(url: str, html: str) -> PageUpdate:
    soup = BeautifulSoup(html, "html.parser")
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else url
    headings = [h.get_text(strip=True) for h in soup.find_all(["h1", "h2", "h3"])][:30]
    text = extract_text(soup)
    dates = extract_dates(text)
    return PageUpdate(url=url, title=title, headings=headings, summary_text=text[:5000], detected_dates=dates)


def scrape_competitor_pages(urls: List[str], depth: int = 1) -> List[Dict[str, Any]]:
    pages: List[Dict[str, Any]] = []
    for url in urls:
        try:
            resp = fetch(url)
            update = parse_page(url, resp.text)
            pages.append(asdict(update))
            time.sleep(0.5)
        except Exception as exc:
            pages.append({
                "url": url,
                "title": f"Failed to fetch",
                "headings": [str(exc)],
                "summary_text": "",
                "detected_dates": [],
            })
    return pages 