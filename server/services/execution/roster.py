"""Persistent execution-agent directory keyed by the exact agent name."""

import json
import os
from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

import fcntl

from .log_store import ExecutionAgentLogStore, slugify_agent_name


@dataclass(frozen=True)
class AgentEntry:
    name: str
    purpose: str = ""
    created_at: str | None = None
    last_dispatch_at: str | None = None
    ambiguous: bool = False


@dataclass(frozen=True)
class Creation:
    entry: AgentEntry
    alternative: str | None = None


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class AgentRoster:
    def __init__(self, roster_path: Path):
        self._roster_path = roster_path
        self._lock_path = roster_path.with_suffix(".lock")
        self._lock_path.parent.mkdir(parents=True, exist_ok=True)
        # Upgrade the legacy list in place and mark pre-existing shared logs.
        with self._locked():
            entries, reservations, legacy = self._read()
            if legacy:
                logs = ExecutionAgentLogStore(roster_path.parent)
                entries = {
                    name: entry if entry.ambiguous else replace(
                        entry, purpose=logs.first_instruction(name)[:160]
                    )
                    for name, entry in entries.items()
                }
                self._write(entries, reservations)

    @contextmanager
    def _locked(self):
        # Lock a stable inode. Replacing the JSON must leave the lock in place.
        with self._lock_path.open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def _read(self) -> tuple[dict[str, AgentEntry], list[str], bool]:
        try:
            data = json.loads(self._roster_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}, [], False

        legacy = isinstance(data, list)
        if legacy:
            entries = {str(name): AgentEntry(str(name)) for name in data}
            reservations = []
        else:
            entries = {item["name"]: AgentEntry(**item) for item in data["agents"]}
            reservations = data["reservations"]
        counts = Counter(slugify_agent_name(name) for name in entries)
        return {
            name: replace(entry, ambiguous=counts[slugify_agent_name(name)] > 1)
            for name, entry in entries.items()
        }, reservations, legacy

    def _write(self, entries: dict[str, AgentEntry], reservations: list[str]) -> None:
        data = {"agents": [asdict(entry) for entry in entries.values()], "reservations": reservations}
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=self._roster_path.parent, delete=False
        ) as temp:
            path = Path(temp.name)
            try:
                json.dump(data, temp, ensure_ascii=True, indent=2)
                temp.flush()
                os.fsync(temp.fileno())
                os.replace(path, self._roster_path)
            finally:
                path.unlink(missing_ok=True)

    def get_entries(self) -> list[AgentEntry]:
        # Atomic replacement makes this a consistent read even during a write.
        entries, _, _ = self._read()
        return list(entries.values())

    def get_agents(self) -> list[str]:
        return [entry.name for entry in self.get_entries()]

    def create(self, name: str, first_instruction: str) -> Creation:
        """Create a previously unused slug or reserve a distinct alternative."""
        with self._locked():
            entries, reservations, _ = self._read()
            slug = slugify_agent_name(name)
            owners = {}
            for entry in entries.values():
                owners.setdefault(slugify_agent_name(entry.name), entry)
            reserved = {slugify_agent_name(candidate): candidate for candidate in reservations}
            if slug in owners or (slug in reserved and name != reserved[slug]):
                index = 2
                occupied = owners.keys() | reserved.keys()
                while slugify_agent_name(f"{name} {index}") in occupied:
                    index += 1
                alternative = f"{name} {index}"
                reservations.append(alternative)
                self._write(entries, reservations)
                existing = entries.get(name) or owners.get(slug) or AgentEntry(reserved[slug])
                return Creation(existing, alternative)

            now = _now()
            entry = AgentEntry(name, first_instruction[:160], now, now)
            entries[name] = entry
            if name in reservations:
                reservations.remove(name)
            self._write(entries, reservations)
            return Creation(entry)

    def record_dispatch(self, name: str) -> bool:
        """Record a dispatch only if the exact name already exists."""
        with self._locked():
            entries, reservations, _ = self._read()
            entry = entries.get(name)
            if entry is None:
                return False
            entries[name] = replace(entry, last_dispatch_at=_now())
            self._write(entries, reservations)
            return True

    def clear(self) -> None:
        with self._locked():
            self._roster_path.unlink(missing_ok=True)


_DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
_ROSTER_PATH = _DATA_DIR / "execution_agents" / "roster.json"
_agent_roster = AgentRoster(_ROSTER_PATH)


def get_agent_roster() -> AgentRoster:
    return _agent_roster
