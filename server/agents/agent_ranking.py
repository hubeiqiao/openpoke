"""Pure ranking and rendering shared by the live directory and offline evaluator."""

import re
from html import escape
from typing import NamedTuple, Protocol


class Entry(Protocol):
    name: str
    purpose: str
    created_at: str | None
    last_dispatch_at: str | None
    ambiguous: bool


class ReminderMatch(NamedTuple):
    owner: str
    payload: str
    score: int
    matching_reminders: int = 1
    other_payload: str | None = None


class Candidate(NamedTuple):
    entry: Entry
    reminder: ReminderMatch | None = None
    sender: bool = False
    matched: bool = False


class RecentContext(NamedTuple):
    previous_user_message: str = ""
    sender_names: tuple[str, ...] = ()


STOP_WORDS = frozenset("""
    a about an and are at be by can could did do for from had has have how i in
    is it me my of on or please the their them these they this to up us was we
    were what when where which who will with would you your again
    add change edit pause reminder reminders resume set turn update
""".split())
INVALID_XML = re.compile(r"[^\x09\x0a\x0d\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


def keywords(text: str) -> set[str]:
    return set(re.findall(r"[^\W_]+", text.casefold())) - STOP_WORDS


def rank_agents(
    entries: list[Entry],
    query: str,
    reminders: list[ReminderMatch],
    sender_names: tuple[str, ...] = (),
) -> list[Candidate]:
    """Rank by matching reminder, lexical overlap, and recency."""
    terms = keywords(query)
    senders = set(sender_names)
    evidence = {}
    for reminder in reminders:
        existing = evidence.get(reminder.owner)
        if existing is None or reminder.score > existing.score:
            evidence[reminder.owner] = reminder

    exact_query = query.strip().casefold()
    unique = {entry.name: entry for entry in entries}
    scored = []
    for index, entry in enumerate(unique.values()):
        reminder = evidence.get(entry.name)
        lexical = len(terms & keywords(f"{entry.name} {entry.purpose}"))
        exact_match = entry.name.strip().casefold() == exact_query
        sender = entry.name in senders
        # Creation order breaks equal scores, including untouched legacy entries.
        score = (
            reminder.score if reminder else 0,
            exact_match,
            lexical,
            sender,
            entry.last_dispatch_at or entry.created_at or "",
            index,
        )
        scored.append((score, Candidate(
            entry, reminder, sender,
            bool(reminder or lexical or exact_match),
        )))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [candidate for _, candidate in scored]


def preview(text: str, limit: int) -> str:
    text = INVALID_XML.sub("\ufffd", text)
    return text if len(text) <= limit else text[:limit - 1] + "…"


def reminder_excerpt(text: str, limit: int) -> str:
    """Retain both ends so details such as names at the end remain visible."""
    text = INVALID_XML.sub("\ufffd", text)
    if len(text) <= limit:
        return text
    head = limit // 2
    return text[:head] + "…" + text[-(limit - head - 1):]


def reminder_fields(match: ReminderMatch, limit: int | None = None) -> dict[str, str | int]:
    fields: dict[str, str | int] = {"matching_reminders": match.matching_reminders}
    if limit is not None:
        fields["reminder"] = reminder_excerpt(match.payload, limit)
        if match.other_payload is not None:
            fields["other_reminder"] = reminder_excerpt(match.other_payload, limit)
    return fields


def _attribute(text: str) -> str:
    return escape(text, quote=True).replace("\n", "&#10;").replace("\r", "&#13;").replace("\t", "&#9;")


def _row(fields: dict[str, str | int]) -> str:
    attributes = " ".join(f'{key}="{_attribute(str(value))}"' for key, value in fields.items())
    return f"<agent {attributes} />"


def render_candidates(
    ranked: list[Candidate], limit: int = 8, max_bytes: int = 2048
) -> tuple[str, list[str]]:
    """Return the complete XML block and the exact handles it contains."""
    rows: list[str] = []
    selected: list[tuple[Candidate, dict[str, str | int]]] = []

    def block(parts: list[str]) -> str:
        omitted = len(ranked) - len(parts)
        return "\n".join([
            "<active_agents>", *parts,
            f'<more count="{omitted}">search_agents</more>',
            "</active_agents>",
        ])

    def fits(parts: list[str]) -> bool:
        return len(block(parts).encode("utf-8")) <= max_bytes

    if not fits(rows):
        return "", []

    for candidate in ranked:
        if len(rows) >= limit:
            break
        entry = candidate.entry
        if INVALID_XML.search(entry.name):
            continue
        fields: dict[str, str | int] = {"name": entry.name}
        if entry.ambiguous:
            fields["history"] = "ambiguous"
        if candidate.sender:
            fields["sender"] = "true"
        row = _row(fields)
        if fits([*rows, row]):
            rows.append(row)
            selected.append((candidate, fields))

    def add_fields(index: int, details: dict[str, str | int]) -> bool:
        _, fields = selected[index]
        row = _row({**fields, **details})
        if fits([*rows[:index], row, *rows[index + 1:]]):
            fields.update(details)
            rows[index] = row
            return True
        return False

    # Account for all counts first and prioritize paired excerpts to show ambiguity.
    matches = [(index, candidate.reminder) for index, (candidate, _) in enumerate(selected) if candidate.reminder]
    for index, match in matches:
        add_fields(index, reminder_fields(match))
    for index, match in sorted(matches, key=lambda item: item[1].other_payload is None):
        for excerpt_limit in (120, 64, 32):
            if add_fields(index, reminder_fields(match, excerpt_limit)):
                break
    for index, (candidate, _) in enumerate(selected):
        entry = candidate.entry
        if len(entry.name) > 64:
            for display_limit in (64, 32, 16):
                if add_fields(index, {"display": preview(entry.name, display_limit)}):
                    break
        if entry.purpose:
            add_fields(index, {"purpose": preview(entry.purpose, 64)})

    return block(rows), [candidate.entry.name for candidate, _ in selected]
