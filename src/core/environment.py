from dataclasses import dataclass
from typing import List, Optional, Tuple

@dataclass
class Percept:
    stench: bool = False
    breeze: bool = False
    glitter: bool = False
    bump: bool = False
    scream: bool = False


class WumpusWorld:
    DIRECTIONS = ["NORTH", "EAST", "SOUTH", "WEST"]
    MOVE_VECTORS = {
        "NORTH": (0, 1),
        "EAST": (1, 0),
        "SOUTH": (0, -1),
        "WEST": (-1, 0),
    }

    def __init__(
        self,
        grid_size: int = 4,
        pit_positions: Optional[List[Tuple[int, int]]] = None,
        wumpus_pos: Optional[Tuple[int, int]] = None,
        gold_pos: Optional[Tuple[int, int]] = None,
    ):
        self.grid_size = grid_size
        self.agent_pos = (0, 0)
        self.agent_direction = "NORTH"
        self.pit_positions = pit_positions or [(1, 0), (2, 2)]
        self.wumpus_pos = wumpus_pos or (2, 1)
        self.gold_pos = gold_pos or (1, 2)
        self.wumpus_alive = True
        self.has_gold = False
        self.last_bump = False
        self.last_scream = False

    def reset(self) -> None:
        self.agent_pos = (0, 0)
        self.agent_direction = "NORTH"
        self.wumpus_alive = True
        self.has_gold = False
        self.last_bump = False
        self.last_scream = False

    def get_percepts(self) -> Percept:
        stench = self.wumpus_alive and self._is_adjacent(self.agent_pos, self.wumpus_pos)
        breeze = any(self._is_adjacent(self.agent_pos, pit) for pit in self.pit_positions)
        glitter = self.agent_pos == self.gold_pos and not self.has_gold
        return Percept(
            stench=stench,
            breeze=breeze,
            glitter=glitter,
            bump=self.last_bump,
            scream=self.last_scream,
        )

    def step(self, action: str) -> Tuple[Percept, float, bool]:
        self.last_bump = False
        self.last_scream = False
        reward = -1.0
        done = False
        action = action.upper()

        if action == "FORWARD":
            target = self._next_position()
            if self._is_in_bounds(target):
                self.agent_pos = target
                if target in self.pit_positions:
                    reward = -100.0
                    done = True
                elif target == self.wumpus_pos and self.wumpus_alive:
                    reward = -100.0
                    done = True
            else:
                self.last_bump = True
        elif action == "TURN_LEFT":
            self._rotate(-1)
        elif action == "TURN_RIGHT":
            self._rotate(1)
        elif action == "GRAB":
            if self.agent_pos == self.gold_pos and not self.has_gold:
                self.has_gold = True
                reward = 100.0
                done = True
        elif action == "SHOOT":
            if self._shoot_wumpus():
                reward = 10.0
                self.last_scream = True
            else:
                reward = -10.0
        else:
            raise ValueError(f"Unexpected action: {action}")

        return self.get_percepts(), reward, done

    def _rotate(self, turn: int) -> None:
        current_index = self.DIRECTIONS.index(self.agent_direction)
        self.agent_direction = self.DIRECTIONS[(current_index + turn) % len(self.DIRECTIONS)]

    def _next_position(self) -> Tuple[int, int]:
        dx, dy = self.MOVE_VECTORS[self.agent_direction]
        return self.agent_pos[0] + dx, self.agent_pos[1] + dy

    def _is_in_bounds(self, position: Tuple[int, int]) -> bool:
        x, y = position
        return 0 <= x < self.grid_size and 0 <= y < self.grid_size

    def _is_adjacent(self, a: Tuple[int, int], b: Tuple[int, int]) -> bool:
        return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1

    def _shoot_wumpus(self) -> bool:
        if not self.wumpus_alive:
            return False

        position = self.agent_pos
        dx, dy = self.MOVE_VECTORS[self.agent_direction]
        while self._is_in_bounds(position):
            if position == self.wumpus_pos:
                self.wumpus_alive = False
                return True
            position = (position[0] + dx, position[1] + dy)

        return False
