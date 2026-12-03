import argparse
import csv
import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from src.benchmark import run_benchmark


def main():
    parser = argparse.ArgumentParser(description="Reproducible paired Wumpus benchmark")
    parser.add_argument(
        "--agent", choices=["compare", "reactive", "logic", "rag"], default="compare"
    )
    parser.add_argument(
        "--include-rag",
        action="store_true",
        help="Include an explicitly configured LLM in the paired comparison",
    )
    parser.add_argument("--episodes", type=int, default=100)
    parser.add_argument("--grid-size", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--pit-density", type=float, default=0.2)
    parser.add_argument("--max-steps", type=int)
    parser.add_argument("--model")
    parser.add_argument("--base-url")
    parser.add_argument("--trace", action="store_true")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results") / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"),
    )
    args = parser.parse_args()
    if args.include_rag and args.agent != "compare":
        parser.error("--include-rag requires --agent compare")
    if (args.output / "results.json").exists():
        parser.error("Output already contains results; choose another directory")
    try:
        report = run_benchmark(
            agents=(["reactive", "logic"] + (["rag"] if args.include_rag else []))
            if args.agent == "compare"
            else [args.agent],
            episodes=args.episodes,
            grid_size=args.grid_size,
            seed=args.seed,
            pit_density=args.pit_density,
            max_steps=args.max_steps,
            trace=args.trace,
            agent_options=dict(model=args.model, base_url=args.base_url),
        )
    except (ValueError, ImportError) as exc:
        parser.error(str(exc))
    corpus = Path(__file__).parent / "src/agents/knowledge.json"
    root = Path(__file__).resolve().parent
    try:
        revision = (
            subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=False
            ).stdout.strip()
            or "unknown"
        )
        dirty = bool(
            subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            ).stdout.strip()
        )
    except FileNotFoundError:
        revision, dirty = "unknown", None
    source_files = sorted((root / "src").rglob("*.py")) + [root / "main.py", corpus]
    source_hash = hashlib.sha256()
    for source in source_files:
        source_hash.update(source.relative_to(root).as_posix().encode())
        source_hash.update(source.read_bytes().replace(b"\r\n", b"\n"))
    report["provenance"] = dict(
        revision=revision,
        working_tree_dirty=dirty,
        source_sha256=source_hash.hexdigest(),
        model=(args.model or os.getenv("LLM_MODEL"))
        if "rag" in report["config"]["agents"]
        else None,
        corpus_sha256=hashlib.sha256(corpus.read_bytes()).hexdigest(),
    )
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "results.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    fields = [
        "agent",
        "episode",
        "seed",
        "world_sha",
        "outcome",
        "steps",
        "reward",
        "tokens",
        "latency_ms",
        "error_type",
    ]
    with (args.output / "episodes.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(report["episodes"])
    print(json.dumps(report["summary"], indent=2))
    print("Artifacts:", args.output)
    return 1 if any(s["error"] for s in report["summary"].values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
