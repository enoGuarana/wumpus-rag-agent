"""Fixed catalog of immutable measured reports; no user-controlled filesystem paths."""

import hashlib
import json
from functools import lru_cache
from pathlib import Path

from src.comparison import analyze_report

ROOT = Path(__file__).resolve().parents[1]
REPORTS = {"4x4": "4x4-seed42", "6x6": "6x6-seed42"}


@lru_cache(maxsize=2)
def published_report(key):
    if key not in REPORTS:
        raise KeyError(key)
    raw = (ROOT / "docs" / "results" / REPORTS[key] / "results.json").read_bytes()
    report = analyze_report(json.loads(raw))
    report["source"] = dict(
        kind="published",
        label=f"Experimento publicado · {key}",
        sha256=hashlib.sha256(raw).hexdigest(),
        url=f"https://github.com/enoGuarana/wumpus-rag-agent/blob/ee7f26dc0193b97ee8cdf4de7bfd55773defb28d/docs/results/{REPORTS[key]}/results.json",
    )
    return report
