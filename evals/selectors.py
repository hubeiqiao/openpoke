"""Creation-order candidate baselines and the upstream roster byte convention."""

from html import escape
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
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


# Import only the pure ranking module. Importing server normally starts the app.


_ranking_path = Path(__file__).resolve().parents[1] / "server" / "agents" / "agent_ranking.py"
_spec = spec_from_file_location("openpoke_offline_ranking", _ranking_path)
_ranking = module_from_spec(_spec)
_spec.loader.exec_module(_ranking)
agent_keywords = _ranking.keywords


def _evidence_selection(
    world: World, query: str, recent: list[str], k: int, max_bytes: int, *, evidence: bool
) -> tuple[list[str], int]:
    entries = [
        SimpleNamespace(
            name=agent["name"],
            purpose=agent["first_instruction"][:160],
            created_at=None,
            last_dispatch_at=None,
            ambiguous=False,
        )
        for agent in world["agents"]
    ]
    terms = _ranking.keywords(query)
    reminders = []
    if evidence:
        scored = []
        for reminder in world["reminders"]:
            if reminder.get("status", "active") not in {"active", "paused"}:
                continue
            score = len(terms & _ranking.keywords(reminder["payload"][:4096]))
            if score:
                scored.append((score, reminder))
        owners: dict[str, list[tuple[int, Reminder]]] = {}
        for score, reminder in sorted(scored, key=lambda item: (-item[0], item[1]["id"])):
            owners.setdefault(reminder["owner"], []).append((score, reminder))
        for owner, matches in list(owners.items())[:32]:
            score, reminder = matches[0]
            other = _ranking.reminder_excerpt(matches[1][1]["payload"], 120) if len(matches) > 1 else None
            reminders.append(_ranking.ReminderMatch(
                owner, _ranking.reminder_excerpt(reminder["payload"], 120), score, len(matches), other,
            ))
    ranked = _ranking.rank_agents(entries, query, reminders, tuple(recent))
    block, names = _ranking.render_candidates(ranked, k, max_bytes)
    # The baseline measures the contents between opening and closing tags.
    tag_bytes = len("<active_agents></active_agents>")
    return names, len(block.encode("utf-8")) - tag_bytes if block else 0


def evidence_first(world: World, query: str, recent: list[str], k: int, max_bytes: int) -> list[str]:
    return _evidence_selection(world, query, recent, k, max_bytes, evidence=True)[0]


def evidence_first_no_evidence(
    world: World, query: str, recent: list[str], k: int, max_bytes: int
) -> list[str]:
    return _evidence_selection(world, query, recent, k, max_bytes, evidence=False)[0]


SELECTORS.update({
    "evidence_first": evidence_first,
    "evidence_first_no_evidence": evidence_first_no_evidence,
})


def measure_selection(
    selector: str, world: World, query: str, k: int, max_bytes: int
) -> tuple[list[str], int]:
    if selector in {"evidence_first", "evidence_first_no_evidence"}:
        return _evidence_selection(world, query, [], k, max_bytes, evidence=selector == "evidence_first")
    names = SELECTORS[selector](world, query, [], k, max_bytes)
    return names, roster_block_bytes(names)
