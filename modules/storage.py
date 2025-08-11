from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any, List, Tuple
from datetime import datetime

from .utils import get_project_paths


MAX_SNAPSHOTS = 10


def _snapshot_path() -> Path:
    paths = get_project_paths()
    data_dir = paths["assets"] / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "snapshots.json"


def load_snapshots() -> List[Dict[str, Any]]:
    p = _snapshot_path()
    if not p.exists():
        return []
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return []


def load_latest_snapshot() -> Dict[str, Any] | None:
    snaps = load_snapshots()
    if not snaps:
        return None
    # assume chronological order, take last
    return snaps[-1]


def save_snapshot(pages: List[Dict[str, Any]]) -> None:
    snaps = load_snapshots()
    snaps.append({
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "pages": pages,
    })
    # keep last MAX_SNAPSHOTS
    if len(snaps) > MAX_SNAPSHOTS:
        snaps = snaps[-MAX_SNAPSHOTS:]
    _snapshot_path().write_text(json.dumps(snaps, ensure_ascii=False, indent=2), encoding="utf-8")


def _index_by_url(pages: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    return {p.get("url", f"unknown-{i}"): p for i, p in enumerate(pages)}


def diff_pages(prev_pages: List[Dict[str, Any]], curr_pages: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    prev = _index_by_url(prev_pages)
    curr = _index_by_url(curr_pages)
    out: Dict[str, Dict[str, Any]] = {}
    for url, cur in curr.items():
        before = prev.get(url)
        if not before:
            out[url] = {
                "status": "new_url",
                "added_headings": cur.get("headings", []),
                "removed_headings": [],
            }
            continue
        before_set = set(before.get("headings", []))
        after_set = set(cur.get("headings", []))
        out[url] = {
            "status": "updated",
            "added_headings": sorted(list(after_set - before_set))[:20],
            "removed_headings": sorted(list(before_set - after_set))[:20],
        }
    # detect removed urls
    for url in prev.keys() - curr.keys():
        out[url] = {"status": "removed_url", "added_headings": [], "removed_headings": prev[url].get("headings", [])}
    return out 