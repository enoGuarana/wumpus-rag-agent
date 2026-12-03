"""Seeded, partially observable Wumpus variant: grabbing gold ends the episode."""

import random
from dataclasses import dataclass


@dataclass
class Percept:
    stench: bool = False
    breeze: bool = False
    glitter: bool = False
    bump: bool = False
    scream: bool = False


class WumpusWorld:
    DIRECTIONS = ["NORTH", "EAST", "SOUTH", "WEST"]
    MOVE_VECTORS = {"NORTH": (0, 1), "EAST": (1, 0), "SOUTH": (0, -1), "WEST": (-1, 0)}
    ACTIONS = ("FORWARD", "TURN_LEFT", "TURN_RIGHT", "GRAB", "SHOOT", "CLIMB")

    def __init__(self, grid_size=4, pit_positions=None, wumpus_pos=None, gold_pos=None):
        if not isinstance(grid_size, int) or not 2 <= grid_size <= 8:
            raise ValueError("grid_size must be an integer between 2 and 8")
        self.grid_size = grid_size
        self.pit_positions = (
            [tuple(p) for p in pit_positions] if pit_positions is not None else [(1, 0)]
        )
        self.wumpus_pos = (
            tuple(wumpus_pos) if wumpus_pos is not None else (grid_size - 1, grid_size - 1)
        )
        self.gold_pos = tuple(gold_pos) if gold_pos is not None else (0, grid_size - 1)
        points = self.pit_positions + [self.wumpus_pos, self.gold_pos]
        if any(not self._is_in_bounds(p) or p == (0, 0) for p in points) or len(set(points)) != len(
            points
        ):
            raise ValueError(
                "Hazards and gold must be distinct, inside the grid and outside the start"
            )
        self.reset()

    @classmethod
    def generated(cls, grid_size, seed, pit_density=0.2):
        if not 2 <= grid_size <= 8 or not 0 <= pit_density <= 0.4:
            raise ValueError("Invalid grid size or pit density")
        rng = random.Random(seed)
        cells = [(x, y) for x in range(grid_size) for y in range(grid_size) if (x, y) != (0, 0)]
        rng.shuffle(cells)
        gold, wumpus = cells[:2]
        pits = [p for p in cells[2:] if rng.random() < pit_density]
        return cls(grid_size, pits, wumpus, gold)

    def reset(self):
        self.agent_pos, self.agent_direction = (0, 0), "NORTH"
        self.wumpus_alive, self.has_arrow = True, True
        self.has_gold = self.last_bump = self.last_scream = self.done = False
        self.outcome = None

    def get_percepts(self):
        return Percept(
            self.wumpus_alive and self._is_adjacent(self.agent_pos, self.wumpus_pos),
            any(self._is_adjacent(self.agent_pos, p) for p in self.pit_positions),
            self.agent_pos == self.gold_pos and not self.has_gold,
            self.last_bump,
            self.last_scream,
        )

    def step(self, action):
        if self.done:
            raise RuntimeError("Episode ended; reset before acting again")
        action = str(action).strip().upper()
        if action not in self.ACTIONS:
            raise ValueError("Invalid action")
        self.last_bump = self.last_scream = False
        reward = -1.0
        if action == "FORWARD":
            target = self._next_position()
            if self._is_in_bounds(target):
                self.agent_pos = target
                if target in self.pit_positions or (
                    target == self.wumpus_pos and self.wumpus_alive
                ):
                    reward, self.done, self.outcome = -100.0, True, "death"
            else:
                self.last_bump = True
        elif action in ("TURN_LEFT", "TURN_RIGHT"):
            self._rotate(-1 if action == "TURN_LEFT" else 1)
        elif action == "GRAB" and self.agent_pos == self.gold_pos:
            self.has_gold, self.done, self.outcome, reward = True, True, "success", 100.0
        elif action == "SHOOT":
            reward = -10.0
            if self.has_arrow:
                self.has_arrow = False
                if self._shoot_wumpus():
                    self.last_scream = True
        elif action == "CLIMB" and self.agent_pos == (0, 0):
            self.done, self.outcome = True, "exit"
        return self.get_percepts(), reward, self.done

    def _rotate(self, turn):
        self.agent_direction = self.DIRECTIONS[
            (self.DIRECTIONS.index(self.agent_direction) + turn) % 4
        ]

    def _next_position(self):
        dx, dy = self.MOVE_VECTORS[self.agent_direction]
        return self.agent_pos[0] + dx, self.agent_pos[1] + dy

    def _is_in_bounds(self, p):
        return len(p) == 2 and all(isinstance(v, int) and 0 <= v < self.grid_size for v in p)

    @staticmethod
    def _is_adjacent(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1

    def _shoot_wumpus(self):
        position = self._next_position()
        dx, dy = self.MOVE_VECTORS[self.agent_direction]
        while self._is_in_bounds(position):
            if self.wumpus_alive and position == self.wumpus_pos:
                self.wumpus_alive = False
                return True
            position = position[0] + dx, position[1] + dy
        return False

    def layout(self):
        return dict(
            size=self.grid_size, pits=self.pit_positions, wumpus=self.wumpus_pos, gold=self.gold_pos
        )
