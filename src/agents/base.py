from __future__ import annotations

from abc import ABC, abstractmethod
from src.core.environment import Percept


class BaseAgent(ABC):
    @abstractmethod
    def act(self, percept: Percept) -> str:
        raise NotImplementedError

    def reset(self) -> None:
        """Reset internal state between episodes."""
        return None

