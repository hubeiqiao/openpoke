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


class Candidate(NamedTuple):
    entry: Entry
    reminder: str = ""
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
            entry, reminder.payload if reminder else "", sender,
            bool(reminder or lexical or exact_match),
        )))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [candidate for _, candidate in scored]


def preview(text: str, limit: int) -> str:
    text = INVALID_XML.sub("\ufffd", text)
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _attribute(text: str) -> str:
    return escape(text, quote=True).replace("\n", "&#10;").replace("\r", "&#13;").replace("\t", "&#9;")


def _row(fields: dict[str, str]) -> str:
    attributes = " ".join(f'{key}="{_attribute(value)}"' for key, value in fields.items())
    return f"<agent {attributes} />"


def render_candidates(
    ranked: list[Candidate], limit: int = 8, max_bytes: int = 2048
) -> tuple[str, list[str]]:
    """Return the complete XML block and the exact handles it contains."""
    rows: list[str] = []
    selected: list[tuple[Candidate, dict[str, str]]] = []

    def block(parts: list[str]) -> str:
        omitted = len(ranked) - len(parts)
        return "\n".join([
            "<active_agents>", *parts,
            f'<more count="{omitted}">search_agents</more>',
            "</active_agents>",
        ])

    if len(ranked) <= 2:
        upstream_rows = "\n".join(
            f'<agent name="{escape(candidate.entry.name or "agent", quote=True)}" />'
            for candidate in ranked
        ) or "None"
        upstream_bytes = len(f"<active_agents>\n{upstream_rows}\n</active_agents>".encode("utf-8"))
        max_bytes = min(max_bytes, upstream_bytes + 100)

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
        fields = {"name": entry.name}
        if entry.ambiguous:
            fields["history"] = "ambiguous"
        if candidate.sender:
            fields["sender"] = "true"
        row = _row(fields)
        if fits([*rows, row]):
            rows.append(row)
            selected.append((candidate, fields))

    def add_field(index: int, key: str, value: str) -> bool:
        _, fields = selected[index]
        row = _row({**fields, key: value})
        if fits([*rows[:index], row, *rows[index + 1:]]):
            fields[key] = value
            rows[index] = row
            return True
        return False

    # Preserve exact handles first, then show the strongest evidence within the byte budget.
    for index, (candidate, _) in enumerate(selected):
        if candidate.reminder:
            add_field(index, "reminder", preview(candidate.reminder, 120))
    for index, (candidate, _) in enumerate(selected):
        entry = candidate.entry
        if len(entry.name) > 64:
            for display_limit in (64, 32, 16):
                if add_field(index, "display", preview(entry.name, display_limit)):
                    break
        if entry.purpose:
            add_field(index, "purpose", preview(entry.purpose, 12 if len(ranked) <= 2 else 64))

    return block(rows), [candidate.entry.name for candidate, _ in selected]
