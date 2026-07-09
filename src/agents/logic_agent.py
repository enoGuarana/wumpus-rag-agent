from src.agents.base import BaseAgent
from src.core.environment import Percept


class LogicAgent(BaseAgent):
    def __init__(self):
        self.last_action = None

    def act(self, percept: Percept) -> str:
        if percept.glitter:
            return "GRAB"

        if percept.bump:
            return "TURN_RIGHT"

        if percept.stench:
            return "SHOOT"

        if percept.breeze:
            return "TURN_LEFT"

        return "FORWARD"

    def reset(self) -> None:
        self.last_action = None
