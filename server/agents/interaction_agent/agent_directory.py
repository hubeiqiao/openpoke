"""Bounded agent discovery for the interaction runtime and its tools."""

import json
from difflib import get_close_matches

from ..agent_ranking import (
    Candidate,
    RecentContext,
    keywords,
    preview,
    rank_agents,
    reminder_fields,
    render_candidates,
)
from ...services.execution import get_agent_roster
from ...services.triggers import get_trigger_service


def _rank(
    query: str, sender_names: tuple[str, ...] = (), *, all_reminder_owners: bool = False,
) -> list[Candidate]:
    entries = get_agent_roster().get_entries()
    reminders = get_trigger_service().find_reminder_matches(
        keywords(query), all_owners=all_reminder_owners,
    ) if entries else []
    return rank_agents(entries, query, reminders, sender_names)


def select_agents(
    query: str, recent_context: RecentContext, limit: int = 8, max_bytes: int = 2048
) -> str:
    combined = f"{recent_context.previous_user_message}\n{query}"
    ranked = _rank(combined, recent_context.sender_names)
    if recent_context.sender_names:
        # A known sender needs a slot for follow-up even when context matches other agents.
        ranked.sort(key=lambda candidate: candidate.sender, reverse=True)
    return render_candidates(ranked, min(limit, 8), min(max_bytes, 2048))[0]


def close_matches(name: str) -> list[str]:
    """Offer exact handles for a typo or partial name, within a small result budget."""
    names = get_agent_roster().get_agents()
    candidates = get_close_matches(name, names, n=5)
    if not candidates:
        terms = keywords(name)
        candidates = [candidate for candidate in names if terms & keywords(candidate)][:5]
    matches: list[str] = []
    for name in candidates:
        if len(json.dumps([*matches, name]).encode("utf-8")) <= 800:
            matches.append(name)
    return matches


def search_agents(query: str, limit: int = 5, cursor: str | None = None) -> dict:
    """Search every agent and page through positive matches without writing state."""
    if not isinstance(query, str) or type(limit) is not int or limit < 1:
        raise ValueError("Expected a search query and a positive integer limit")
    if cursor is not None and (
        not isinstance(cursor, str) or len(cursor) > 12 or not cursor.isascii() or not cursor.isdigit()
    ):
        raise ValueError("Invalid search cursor")

    matches = [candidate for candidate in _rank(query, all_reminder_owners=True) if candidate.matched]
    offset = int(cursor or "0")
    results: list[dict] = []

    def page(entries, index):
        return {"agents": entries, "cursor": str(index) if index < len(matches) else None}

    def fits(entries, index):
        return len(json.dumps(page(entries, index)).encode("utf-8")) <= 1024

    while offset < len(matches) and len(results) < min(limit, 5):
        candidate = matches[offset]
        entry = candidate.entry
        handle = {"name": entry.name}
        if not fits([handle], offset + 1):
            # An individual handle larger than a page cannot be returned.
            offset += 1
            continue
        if not fits([*results, handle], offset + 1):
            break
        results.append(handle)
        offset += 1

    # Fill remaining bytes with previews after accounting for all page handles.
    first_offset = int(cursor or "0")
    candidates_by_name = {
        candidate.entry.name: candidate for candidate in matches[first_offset:offset]
    }
    candidates = [candidates_by_name[handle["name"]] for handle in results]

    def add_fields(index, details):
        proposed = [*results[:index], {**results[index], **details}, *results[index + 1:]]
        if not fits(proposed, offset):
            return False
        results[index] = proposed[index]
        return True

    reminders = [(index, candidate.reminder) for index, candidate in enumerate(candidates) if candidate.reminder]
    for index, match in reminders:
        add_fields(index, reminder_fields(match))
    for index, match in sorted(reminders, key=lambda item: item[1].other_payload is None):
        for excerpt_limit in (100, 64, 32):
            if add_fields(index, reminder_fields(match, excerpt_limit)):
                break

    for index, candidate in enumerate(candidates):
        details = {}
        if candidate.entry.ambiguous:
            details["history"] = "ambiguous"
        if len(candidate.entry.name) > 64:
            details["display"] = preview(candidate.entry.name, 64)
        if candidate.entry.purpose:
            details["purpose"] = preview(candidate.entry.purpose, 64)
        add_fields(index, details)
    return page(results, offset)
