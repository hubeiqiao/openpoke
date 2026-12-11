"""Creation-order candidate baselines and the upstream roster byte convention."""

from html import escape
from typing import Callable, NotRequired, TypedDict


class Agent(TypedDict):
    name: str
    first_instruction: str


class Reminder(TypedDict):
    id: int
    owner: str
    payload: str
    status: NotRequired[str]


class World(TypedDict):
    agents: list[Agent]
    reminders: list[Reminder]


Selector = Callable[[World, str, list[str], int, int], list[str]]


def _agent_row_bytes(name: str) -> int:
    return len(f'<agent name="{escape(name or "agent", quote=True)}" />'.encode("utf-8"))


def roster_block_bytes(names: list[str]) -> int:
    """Count bytes between the roster tags, including the two framing newlines."""
    if not names:
        return len("\nNone\n")
    return sum(_agent_row_bytes(name) + 1 for name in names) + 1


def upstream_full(
    world: World, query: str, recent: list[str], k: int, max_bytes: int
) -> list[str]:
    """Include the entire roster in creation order, as upstream does."""
    return [agent["name"] for agent in world["agents"]]


def last_k_created(
    world: World, query: str, recent: list[str], k: int, max_bytes: int
) -> list[str]:
    """Take the newest suffix that fits K and the roster byte budget."""
    names = []
    remaining = max_bytes - 1
    for agent in reversed(world["agents"]):
        name = agent["name"]
        row_bytes = _agent_row_bytes(name) + 1
        if len(names) >= k or row_bytes > remaining:
            break
        names.append(name)
        remaining -= row_bytes
    return names[::-1]


SELECTORS: dict[str, Selector] = {
    "upstream_full": upstream_full,
    "last_k_created": last_k_created,
}
