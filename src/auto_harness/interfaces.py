"""Structural contract for the current synchronous runner."""
from typing import Protocol, runtime_checkable


@runtime_checkable
class Agent(Protocol):
    def run(self, prompt: str) -> str:
        """Return a final answer, never the grading verdict."""
        ...
