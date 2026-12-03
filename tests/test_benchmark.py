import json
import subprocess
import sys

import pytest

from src.benchmark import run_benchmark, wilson


def test_paired_reproducible_worlds_and_actions():
    a = run_benchmark(episodes=30, seed=42)
    b = run_benchmark(episodes=30, seed=42)
    for left, right in zip(a["episodes"], b["episodes"]):
        assert {k: v for k, v in left.items() if k != "latency_ms"} == {
            k: v for k, v in right.items() if k != "latency_ms"
        }
    for i in range(0, 60, 2):
        assert a["episodes"][i]["world_sha"] == a["episodes"][i + 1]["world_sha"]
    assert len({r["world_sha"] for r in a["episodes"]}) > 20


def test_metrics_use_executed_steps_not_step_indices():
    report = run_benchmark(episodes=30)
    for agent, summary in report["summary"].items():
        rows = [r for r in report["episodes"] if r["agent"] == agent]
        assert summary["average_steps"] == sum(len(r["trace"]) for r in rows) / 30
        assert sum(summary[k] for k in ["success", "death", "exit", "timeout", "error"]) == 30
        assert summary["average_reward"] == sum(r["reward"] for r in rows) / 30
        assert summary["success_ci95"][0] <= summary["success_rate"] <= summary["success_ci95"][1]


@pytest.mark.parametrize(
    "config",
    [
        {"episodes": 0},
        {"episodes": True},
        {"seed": -1},
        {"seed": "1"},
        {"grid_size": 9},
        {"grid_size": None},
        {"pit_density": float("nan")},
        {"pit_density": True},
        {"max_steps": 0},
        {"max_steps": True},
        {"agents": ["missing"]},
        {"agents": ["logic", "logic"]},
    ],
)
def test_invalid_config(config):
    with pytest.raises(ValueError):
        run_benchmark(**config)


def test_no_trace_keeps_metrics_and_marks_timeout():
    report = run_benchmark(episodes=2, max_steps=1, trace=False)
    assert all(not row["trace"] and row["steps"] == 1 for row in report["episodes"])
    assert report["summary"]["reactive"]["timeout"] == 2


def test_llm_failure_is_error_not_fabricated_success():
    def broken(prompt):
        raise RuntimeError("secret must not appear in report")

    report = run_benchmark(agents=["rag"], episodes=2, agent_options={"llm": broken})
    assert report["summary"]["rag"]["error"] == 2
    assert report["summary"]["rag"]["success"] == 0
    assert "secret" not in json.dumps(report)


def test_wilson_reference_values():
    assert wilson(0, 100)[1] == pytest.approx(0.0369935)
    assert wilson(100, 100)[0] == pytest.approx(0.9630065)


def test_cli_writes_artifacts_and_refuses_overwrite(tmp_path):
    command = [sys.executable, "main.py", "--episodes", "2", "--trace", "--output", str(tmp_path)]
    process = subprocess.run(command, capture_output=True, text=True)
    assert process.returncode == 0, process.stderr
    report = json.loads((tmp_path / "results.json").read_text(encoding="utf-8"))
    assert len(report["episodes"]) == 4
    assert len(report["provenance"]["source_sha256"]) == 64
    assert len((tmp_path / "episodes.csv").read_text().splitlines()) == 5
    assert subprocess.run(command, capture_output=True).returncode != 0
