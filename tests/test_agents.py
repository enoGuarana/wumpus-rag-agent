import json
from types import SimpleNamespace

import pytest

from src.agents.logic_agent import LogicAgent, ReactiveAgent
from src.agents.rag_agent import RAGAgent, Retriever
from src.benchmark import run_benchmark
from src.core.environment import Percept, WumpusWorld


def test_reactive_preserves_baseline():
    assert ReactiveAgent().act(Percept(bump=True)) == "TURN_RIGHT"
    assert ReactiveAgent().act(Percept(stench=True)) == "SHOOT"


def test_logic_grabs_gold_and_tracks_pose():
    world = WumpusWorld(pit_positions=[], wumpus_pos=(3, 3), gold_pos=(0, 2))
    agent = LogicAgent()
    for _ in range(8):
        action = agent.act(world.get_percepts())
        assert agent.pos == world.agent_pos
        assert WumpusWorld.DIRECTIONS[agent.direction] == world.agent_direction
        _, _, done = world.step(action)
        if done:
            break
    assert world.outcome == "success"


def test_logic_returns_without_inventing_safe_cells():
    agent = LogicAgent()
    assert agent.act(Percept(breeze=True, stench=True)) == "CLIMB"
    assert agent.no_pit & agent.no_wumpus == {(0, 0)}


def test_logic_safety_across_seeded_worlds():
    report = run_benchmark(agents=["logic"], episodes=200, seed=1000, trace=False)
    assert report["summary"]["logic"]["death"] == 0
    assert report["summary"]["logic"]["error"] == 0
    assert report["summary"]["logic"]["success"] > 0


def test_retriever_returns_relevant_inspectable_documents():
    docs = Retriever().search("glitter gold GRAB")
    assert docs[0]["id"] == "gold"
    assert docs[0]["score"] > 0
    assert Retriever().search("zzzzzz") == []


def test_rag_prompt_has_context_but_no_hidden_map():
    prompts = []

    def llm(prompt):
        prompts.append(json.loads(prompt))
        return " GRAB "

    agent = RAGAgent(llm=llm)
    assert agent.act(Percept(glitter=True)) == "GRAB"
    assert prompts[0]["context"]
    assert prompts[0]["suggestion"] == "GRAB"
    assert not {"gold_pos", "pit_positions", "wumpus_pos", "layout"} & prompts[0].keys()
    agent.reset()
    assert not agent.retrieved and agent.pos == (0, 0) and agent.tokens == 0


def test_invalid_llm_action_is_not_silently_replaced():
    with pytest.raises(ValueError, match="invalid action"):
        RAGAgent(llm=lambda _: "I recommend FORWARD").act(Percept())


def test_rag_requires_explicit_model(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    with pytest.raises(ValueError, match="Configure LLM_MODEL"):
        RAGAgent()


def test_sdk_boundary_and_tokens_including_invalid_output(monkeypatch):
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="invalid"))],
            usage=SimpleNamespace(total_tokens=17),
        )

    agent = RAGAgent(llm=lambda _: "FORWARD", model="test-model")
    agent.llm = None
    agent.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setattr("src.benchmark.create_agent", lambda *args, **kwargs: agent)
    report = run_benchmark(agents=["rag"], episodes=2)
    assert report["summary"]["rag"]["error"] == 2
    assert report["summary"]["rag"]["total_tokens"] == 34
    assert calls[0]["model"] == "test-model"
    assert calls[0]["messages"][0]["role"] == "user"
