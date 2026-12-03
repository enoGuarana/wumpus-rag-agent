from copy import deepcopy

import pytest

from src.benchmark import run_benchmark
from src.comparison import analyze_report
from src.published import published_report


def fixture_report():
    report = run_benchmark(episodes=4, trace=False)
    # Four known paired categories, independent of agent implementation.
    outcomes = [
        ("success", "success"),
        ("exit", "success"),
        ("success", "error"),
        ("timeout", "exit"),
    ]
    for i, (base, candidate) in enumerate(outcomes):
        report["episodes"][2 * i].update(outcome=base, steps=10, reward=10, latency_ms=i + 1)
        report["episodes"][2 * i + 1].update(
            outcome=candidate, steps=4, reward=20, latency_ms=(i + 1) * 2
        )
    report["summary"] = {"forged": "must be ignored"}
    return report


def test_paired_categories_and_recomputed_summaries():
    result = analyze_report(fixture_report())
    pair = result["comparisons"][0]
    assert [
        pair[k] for k in ["candidate_only", "baseline_only", "both_success", "neither_success"]
    ] == [1, 1, 1, 1]
    assert pair["success_delta_pp"] == 0
    assert pair["rows"][0]["reward_delta"] == 10
    assert pair["rows"][0]["steps_delta"] == -6
    assert result["summary"]["logic"]["error"] == 1
    assert result["summary"]["logic"]["average_steps_on_success"] == 4
    assert result["summary"]["logic"]["median_latency_ms"] == 5
    assert result["summary"]["logic"]["p95_latency_ms"] == 8


def test_published_delta_and_pairs_are_consistent():
    result = published_report("4x4")
    pair = result["comparisons"][0]
    assert result["summary"]["logic"]["success"] == 169
    assert pair["success_delta_pp"] == pytest.approx(20.2)
    assert (
        sum(pair[k] for k in ["candidate_only", "baseline_only", "both_success", "neither_success"])
        == 500
    )
    assert pair["candidate_only"] - pair["baseline_only"] == 101
    assert result["source"]["kind"] == "published"


def test_rag_is_compared_only_when_present_in_input():
    report = fixture_report()
    report["config"]["agents"].append("rag")
    report["provenance"] = {"model": "test fixture", "secret": "must not be returned"}
    for row in list(report["episodes"]):
        if row["agent"] == "logic":
            new = deepcopy(row)
            new["agent"] = "rag"
            report["episodes"].append(new)
    result = analyze_report(report)
    assert len(result["comparisons"]) == 6
    assert result["summary"]["rag"] == result["summary"]["logic"]
    assert "secret" not in result["provenance"]


@pytest.mark.parametrize(
    "mutation",
    [
        lambda r: r.update(schema_version=True),
        lambda r: r["episodes"].pop(),
        lambda r: r["episodes"][0].update(world_sha="f" * 64),
        lambda r: r["episodes"][0].update(episode=2),
        lambda r: r["episodes"][0].update(seed=-1),
        lambda r: r["episodes"][0].update(steps=True),
        lambda r: r["episodes"][0].update(outcome=["success"]),
        lambda r: r["episodes"][0].update(reward=float("nan")),
        lambda r: r["episodes"][0].update(tokens=10**400),
        lambda r: r["config"].update(agents=[{}, "logic"]),
        lambda r: r["config"].update(agents=["logic", "logic"]),
    ],
)
def test_invalid_or_unpaired_reports_are_rejected(mutation):
    report = fixture_report()
    mutation(report)
    with pytest.raises(ValueError):
        analyze_report(report)


def test_zero_success_has_no_success_only_step_average():
    report = fixture_report()
    for row in report["episodes"]:
        row["outcome"] = "exit"
    assert analyze_report(report)["summary"]["logic"]["average_steps_on_success"] is None


def test_export_static_has_relative_assets_and_no_import(tmp_path):
    from scripts.export_dashboard import export_dashboard

    export_dashboard(tmp_path)
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "./static/comparison.js" in html
    assert 'id="import-file"' not in html
    assert (tmp_path / "data/4x4.json").is_file()
