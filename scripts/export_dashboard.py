"""Build the public read-only dashboard from archived evidence, without running models.

Run from the project root: python -m scripts.export_dashboard
"""

import json
import shutil
from pathlib import Path

from flask import render_template

from app import app
from src.published import REPORTS, published_report


def export_dashboard(output):
    output = Path(output)
    (output / "data").mkdir(parents=True, exist_ok=True)
    (output / "static").mkdir(exist_ok=True)
    for key in REPORTS:
        (output / "data" / f"{key}.json").write_text(
            json.dumps(published_report(key), ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
    with app.app_context():
        html = render_template(
            "comparison.html", static_mode=True, asset_base="./static/", data_base="./data/"
        )
    (output / "index.html").write_text(html, encoding="utf-8")
    (output / ".nojekyll").touch()
    for asset in ["style.css", "comparison.css", "comparison.js", "favicon.svg"]:
        shutil.copyfile(Path(app.static_folder) / asset, output / "static" / asset)


if __name__ == "__main__":
    export_dashboard(Path(__file__).resolve().parents[1] / "dist")
    print("Published experiments exported to dist/ (no simulation, no model calls).")
