import pytest

from src.core.environment import WumpusWorld


def test_initial_state():
    """Garante que o agente começa na posição (0,0) e o mundo é criado."""
    env = WumpusWorld(grid_size=4)
    assert env.agent_pos == (0, 0)
    assert env.grid_size == 4
    assert env.agent_direction == "NORTH"


def test_boundary_collision():
    """Garante que o agente recebe um 'bump' ao tentar atravessar a parede."""
    env = WumpusWorld(grid_size=4)
    env.agent_pos = (0, 0)
    env.agent_direction = "NORTH"

    _, _, _ = env.step("TURN_LEFT")
    percept, _, _ = env.step("FORWARD")
    assert percept.bump is True


def test_glitter_at_gold_position():
    """Garante que o brilho (glitter) é percebido na célula do ouro."""
    env = WumpusWorld(grid_size=4)
    env.gold_pos = (1, 1)
    env.agent_pos = (1, 1)
    percept = env.get_percepts()
    assert percept.glitter is True


def test_death_by_pit():
    """Garante que o agente morre ao entrar em um poço."""
    env = WumpusWorld(grid_size=4)
    env.pit_positions = [(0, 1)]
    env.agent_pos = (0, 0)
    env.agent_direction = "NORTH"

    _, reward, done = env.step("FORWARD")
    assert done is True
    assert reward < 0


def test_empty_pits_and_small_grid_are_preserved():
    env = WumpusWorld(grid_size=2, pit_positions=[])
    assert env.pit_positions == []
    assert env._is_in_bounds(env.gold_pos)
    assert env._is_in_bounds(env.wumpus_pos)


def test_arrow_is_consumed_even_when_missed():
    env = WumpusWorld(pit_positions=[], wumpus_pos=(1, 0), gold_pos=(0, 3))
    env.step("SHOOT")
    assert not env.has_arrow and env.wumpus_alive
    env.step("TURN_RIGHT")
    percept, _, _ = env.step("SHOOT")
    assert env.wumpus_alive and not percept.scream


def test_successful_shot_and_transient_percept():
    env = WumpusWorld(pit_positions=[], wumpus_pos=(0, 1), gold_pos=(3, 3))
    percept, _, _ = env.step("SHOOT")
    assert percept.scream and not percept.stench and not env.wumpus_alive
    percept, _, _ = env.step("FORWARD")
    assert not percept.scream and not env.done
    env.reset()
    assert env.has_arrow and env.wumpus_alive


def test_terminal_and_invalid_actions_are_guarded():
    env = WumpusWorld()
    with pytest.raises(ValueError):
        env.step("INVALID")
    assert env.agent_pos == (0, 0) and not env.done
    env.step("CLIMB")
    assert env.outcome == "exit"
    with pytest.raises(RuntimeError):
        env.step("FORWARD")


@pytest.mark.parametrize(
    "kwargs",
    [
        {"grid_size": 1},
        {"grid_size": 9},
        {"pit_positions": [(0, 0)]},
        {"gold_pos": (4, 0)},
        {"gold_pos": (3, 3)},
    ],
)
def test_invalid_layouts_rejected(kwargs):
    with pytest.raises(ValueError):
        WumpusWorld(**kwargs)


def test_generated_world_uses_local_rng():
    import random

    random.seed(123)
    state = random.getstate()
    a = WumpusWorld.generated(4, 42)
    assert random.getstate() == state
    assert a.layout() == WumpusWorld.generated(4, 42).layout()
