"""Recompute summaries and paired differences from observed episode rows.

Never trusts user-provided summaries, pairs different maps, or reruns agents.
"""

import math
import re
import statistics
from itertools import permutations

from src.benchmark import summarize

AGENTS = {"reactive", "logic", "rag"}
OUTCOMES = {"success", "death", "exit", "timeout", "error"}


def number(value, low, high, integer=False):
    if (
        isinstance(value, bool)
        or not isinstance(value, int if integer else (int, float))
        or not low <= value <= high
        or not math.isfinite(value)
    ):
        raise ValueError("O arquivo contém uma métrica inválida ou fora dos limites.")
    return value


def analyze_report(report):
    if (
        not isinstance(report, dict)
        or type(report.get("schema_version")) is not int
        or report.get("schema_version") != 1
    ):
        raise ValueError("Importe results.json da CLI (schema_version 1).")
    config = report.get("config")
    if not isinstance(config, dict):
        raise ValueError("Configuração do experimento ausente.")
    agents = config.get("agents")
    if (
        not isinstance(agents, list)
        or not 2 <= len(agents) <= 3
        or any(not isinstance(a, str) or a not in AGENTS for a in agents)
        or len(set(agents)) != len(agents)
    ):
        raise ValueError("Compare 2 ou 3 agentes distintos. Para RAG, exporte com --include-rag.")
    count = number(config.get("episodes"), 1, 1000, integer=True)
    clean_config = dict(
        agents=agents,
        episodes=count,
        grid_size=number(config.get("grid_size"), 2, 8, integer=True),
        seed=number(config.get("seed"), 0, 2**31 - 1, integer=True),
        pit_density=number(config.get("pit_density"), 0, 0.4),
        max_steps=number(config.get("max_steps"), 1, 1024, integer=True),
    )
    rows = report.get("episodes")
    if not isinstance(rows, list) or len(rows) != count * len(agents):
        raise ValueError("A quantidade de episódios não corresponde à configuração.")
    groups = {a: {} for a in agents}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Episódio inválido.")
        agent, outcome, sha = row.get("agent"), row.get("outcome"), row.get("world_sha")
        if (
            not isinstance(agent, str)
            or agent not in groups
            or not isinstance(outcome, str)
            or outcome not in OUTCOMES
        ):
            raise ValueError("Agente ou desfecho inválido.")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise ValueError("O hash de um mapa é inválido.")
        episode = number(row.get("episode"), 1, count, integer=True)
        seed = number(row.get("seed"), 0, 2**32 - 1, integer=True)
        if episode in groups[agent] or seed != clean_config["seed"] + episode - 1:
            raise ValueError("Episódios duplicados ou sementes inconsistentes.")
        groups[agent][episode] = dict(
            agent=agent,
            episode=episode,
            seed=seed,
            world_sha=sha,
            outcome=outcome,
            steps=number(row.get("steps"), 0, clean_config["max_steps"], integer=True),
            reward=number(row.get("reward"), -100000, 100000),
            latency_ms=number(row.get("latency_ms"), 0, 1e12),
            tokens=number(row.get("tokens"), 0, 1e12, integer=True),
        )
    for episode in range(1, count + 1):
        if any(episode not in groups[a] for a in agents):
            raise ValueError("Um agente está sem episódios.")
        if len({groups[a][episode]["world_sha"] for a in agents}) != 1:
            raise ValueError("Comparação recusada: os agentes não usaram os mesmos mapas.")
    summaries = {}
    for agent, group in groups.items():
        observations = list(group.values())
        successes = [r["steps"] for r in observations if r["outcome"] == "success"]
        summaries[agent] = dict(
            **summarize(observations),
            average_steps_on_success=statistics.mean(successes) if successes else None,
            median_latency_ms=statistics.median(r["latency_ms"] for r in observations),
            p95_latency_ms=sorted(r["latency_ms"] for r in observations)[
                math.ceil(0.95 * count) - 1
            ],
        )
    comparisons = []
    for baseline, candidate in permutations(agents, 2):
        paired = []
        counts = dict(candidate_only=0, baseline_only=0, both_success=0, neither_success=0)
        for episode in range(1, count + 1):
            a, b = groups[baseline][episode], groups[candidate][episode]
            sa, sb = a["outcome"] == "success", b["outcome"] == "success"
            category = (
                "both_success"
                if sa and sb
                else "candidate_only"
                if sb
                else "baseline_only"
                if sa
                else "neither_success"
            )
            counts[category] += 1
            paired.append(
                dict(
                    episode=episode,
                    seed=a["seed"],
                    category=category,
                    baseline=a,
                    candidate=b,
                    reward_delta=b["reward"] - a["reward"],
                    steps_delta=b["steps"] - a["steps"],
                )
            )
        comparisons.append(
            dict(
                baseline=baseline,
                candidate=candidate,
                worlds=count,
                success_delta_pp=100 * (counts["candidate_only"] - counts["baseline_only"]) / count,
                **counts,
                rows=paired,
            )
        )
    provenance = report.get("provenance")
    if not isinstance(provenance, dict):
        provenance = {}
    # Only display known string fields; never forward arbitrary uploaded metadata.
    clean_provenance = {
        k: v[:200]
        for k, v in provenance.items()
        if k in {"revision", "model", "source_sha256"} and isinstance(v, str)
    }
    return dict(
        comparison_schema=1,
        config=clean_config,
        summary=summaries,
        comparisons=comparisons,
        provenance=clean_provenance,
    )
