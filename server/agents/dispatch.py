"""Interaction dispatch events shared by the tools and execution batch."""

from dataclasses import dataclass
from uuid import uuid4


@dataclass(frozen=True)
class DispatchEvent:
    stage: str
    request_id: str
    agent_name: str | None
    action: str


class Dispatch:
    """One dispatch attempt and the interaction's evaluator event list."""

    def __init__(self, events: list[DispatchEvent], agent_name: str | None, action: str):
        self.events = events
        self.request_id = str(uuid4())
        self.agent_name = agent_name
        self.action = action
        self.record("attempted")

    def record(self, stage: str) -> None:
        self.events.append(DispatchEvent(stage, self.request_id, self.agent_name, self.action))
