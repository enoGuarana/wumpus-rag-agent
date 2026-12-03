from collections import deque

from src.agents.base import BaseAgent
from src.core.environment import WumpusWorld


class ReactiveAgent(BaseAgent):
    """Original memoryless rules retained as an explicit benchmark baseline."""

    def act(self, p):
        self.reason = "Baseline reativa, sem memória espacial"
        if p.glitter:
            return "GRAB"
        if p.bump:
            return "TURN_RIGHT"
        if p.stench:
            return "SHOOT"
        if p.breeze:
            return "TURN_LEFT"
        return "FORWARD"


class LogicAgent(BaseAgent):
    """Conservative safe exploration using only percepts and known grid size.

    Uses negative evidence, not a complete SAT solver. No access to world layout.
    """

    def __init__(self, grid_size=4):
        self.size = grid_size
        self.reset()

    def reset(self):
        self.pos, self.direction, self.last_action = (0, 0), 0, None
        self.visited, self.no_pit, self.no_wumpus = set(), {(0, 0)}, {(0, 0)}
        self.reason = ""

    def neighbors(self, p):
        return [
            (p[0] + dx, p[1] + dy)
            for dx, dy in WumpusWorld.MOVE_VECTORS.values()
            if 0 <= p[0] + dx < self.size and 0 <= p[1] + dy < self.size
        ]

    def observe(self, p):
        if self.last_action == "FORWARD" and not p.bump:
            dx, dy = list(WumpusWorld.MOVE_VECTORS.values())[self.direction]
            self.pos = self.pos[0] + dx, self.pos[1] + dy
        elif self.last_action == "TURN_LEFT":
            self.direction = (self.direction - 1) % 4
        elif self.last_action == "TURN_RIGHT":
            self.direction = (self.direction + 1) % 4
        self.visited.add(self.pos)
        self.no_pit.add(self.pos)
        self.no_wumpus.add(self.pos)
        if not p.breeze:
            self.no_pit.update(self.neighbors(self.pos))
        if not p.stench:
            self.no_wumpus.update(self.neighbors(self.pos))
        if p.scream:
            self.no_wumpus.update((x, y) for x in range(self.size) for y in range(self.size))

    def propose(self, p):
        if p.glitter:
            self.reason = "Brilho observado: recolher ouro"
            return "GRAB"
        safe = self.no_pit & self.no_wumpus
        targets = safe - self.visited
        self.reason = "Explorar célula segura por ausência de brisa/fedor"
        if not targets:
            targets = {(0, 0)}
            self.reason = "Sem fronteira comprovadamente segura: retornar e sair"
            if self.pos == (0, 0):
                return "CLIMB"
        queue, seen = deque([(self.pos, [])]), {self.pos}
        while queue:
            pos, path = queue.popleft()
            if pos in targets and path:
                next_pos = path[0]
                delta = (next_pos[0] - self.pos[0], next_pos[1] - self.pos[1])
                desired = list(WumpusWorld.MOVE_VECTORS.values()).index(delta)
                if desired == self.direction:
                    return "FORWARD"
                return "TURN_LEFT" if (desired - self.direction) % 4 == 3 else "TURN_RIGHT"
            for neighbor in self.neighbors(pos):
                if neighbor in safe and neighbor not in seen:
                    seen.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))
        raise RuntimeError("No path through visited safe cells")

    def act(self, p):
        self.observe(p)
        self.last_action = self.propose(p)
        return self.last_action
