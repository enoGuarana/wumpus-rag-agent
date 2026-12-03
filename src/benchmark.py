import hashlib
import json
import math
import platform
import statistics
import time
from collections import Counter
from datetime import datetime, timezone

from src.agents.logic_agent import LogicAgent, ReactiveAgent
from src.core.environment import WumpusWorld


def create_agent(kind, grid_size, **options):
    if kind == "reactive":
        return ReactiveAgent()
    if kind == "logic":
        return LogicAgent(grid_size)
    if kind == "rag":
        from src.agents.rag_agent import RAGAgent

        return RAGAgent(grid_size=grid_size, **options)
    raise ValueError("Unknown agent")


def wilson(success, total):
    if not total:
        return [0.0, 0.0]
    z = 1.959963984540054
    p = success / total
    den = 1 + z * z / total
    center = (p + z * z / (2 * total)) / den
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / den
    return [max(0.0, center - margin), min(1.0, center + margin)]


def summarize(rows):
    counts = Counter(r["outcome"] for r in rows)
    n = len(rows)
    return dict(
        episodes=n,
        success=counts["success"],
        death=counts["death"],
        exit=counts["exit"],
        timeout=counts["timeout"],
        error=counts["error"],
        success_rate=counts["success"] / n,
        success_ci95=wilson(counts["success"], n),
        average_steps=statistics.mean(r["steps"] for r in rows),
        average_reward=statistics.mean(r["reward"] for r in rows),
        average_latency_ms=statistics.mean(r["latency_ms"] for r in rows),
        total_tokens=sum(r["tokens"] for r in rows),
    )


def run_benchmark(
    agents=("reactive", "logic"),
    episodes=20,
    grid_size=4,
    seed=42,
    pit_density=0.2,
    max_steps=None,
    trace=True,
    agent_options=None,
):
    if isinstance(episodes, bool) or not isinstance(episodes, int) or not 1 <= episodes <= 1000:
        raise ValueError("episodes must be between 1 and 1000")
    if not isinstance(seed, int) or isinstance(seed, bool) or not 0 <= seed <= 2**31 - 1:
        raise ValueError("seed must be an integer between 0 and 2147483647")
    if isinstance(grid_size, bool) or not isinstance(grid_size, int) or not 2 <= grid_size <= 8:
        raise ValueError("grid_size must be between 2 and 8")
    if (
        isinstance(pit_density, bool)
        or not isinstance(pit_density, (float, int))
        or not math.isfinite(pit_density)
        or not 0 <= pit_density <= 0.4
    ):
        raise ValueError("pit_density must be between 0 and 0.4")
    if not agents or len(set(agents)) != len(agents):
        raise ValueError("Choose distinct agents")
    max_steps = grid_size * grid_size * 4 if max_steps is None else max_steps
    if isinstance(max_steps, bool) or not isinstance(max_steps, int) or not 1 <= max_steps <= 1024:
        raise ValueError("Invalid step limit")
    instances = {kind: create_agent(kind, grid_size, **(agent_options or {})) for kind in agents}
    results = []
    for episode in range(episodes):
        world = WumpusWorld.generated(grid_size, seed + episode, pit_density)
        layout = world.layout()
        fingerprint = hashlib.sha256(json.dumps(layout, sort_keys=True).encode()).hexdigest()
        for kind, agent in instances.items():
            world.reset()
            agent.reset()
            steps, total, tokens = 0, 0.0, 0
            history = []
            outcome = "timeout"
            error = None
            started = time.perf_counter()
            for index in range(max_steps):
                percept = world.get_percepts()
                before = world.agent_pos
                try:
                    action = agent.act(percept)
                    _, reward, done = world.step(action)
                except Exception as exc:
                    outcome = "error"
                    error = type(exc).__name__
                    tokens += getattr(agent, "tokens", 0)
                    break
                steps += 1
                total += reward
                tokens += getattr(agent, "tokens", 0)
                if trace:
                    history.append(
                        dict(
                            step=index + 1,
                            position=world.agent_pos,
                            direction=world.agent_direction,
                            before=before,
                            percept=vars(percept),
                            action=action,
                            reward=reward,
                            done=done,
                            reason=getattr(agent, "reason", ""),
                            context=[d["id"] for d in getattr(agent, "retrieved", [])],
                            wumpus_alive=world.wumpus_alive,
                        )
                    )
                if done:
                    outcome = world.outcome
                    break
            results.append(
                dict(
                    agent=kind,
                    episode=episode + 1,
                    seed=seed + episode,
                    world_sha=fingerprint,
                    outcome=outcome,
                    steps=steps,
                    reward=total,
                    tokens=tokens,
                    error_type=error,
                    latency_ms=round((time.perf_counter() - started) * 1000, 4),
                    layout=layout,
                    trace=history,
                )
            )
    summary = {kind: summarize([r for r in results if r["agent"] == kind]) for kind in agents}
    return dict(
        schema_version=1,
        created_at=datetime.now(timezone.utc).isoformat(),
        python=platform.python_version(),
        config=dict(
            agents=list(agents),
            episodes=episodes,
            grid_size=grid_size,
            seed=seed,
            pit_density=pit_density,
            max_steps=max_steps,
        ),
        summary=summary,
        episodes=results,
        methodology="Same seeded worlds per agent. Gold GRAB ends success; exit without gold, death, timeout and errors are separate. Wilson 95% interval across sampled worlds, not general performance guarantees.",
    )
