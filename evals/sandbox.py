"""Load an OpenPoke version in a disposable source and state directory."""

import importlib
import io
import json
import logging
import shutil
import socket
import sqlite3
import subprocess
import sys
import tarfile
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = "5b5f635"
GUARDED_REFORM = "fix_reform_guard"
REFORM_VERSIONS = ("fix_reform", GUARDED_REFORM)
GUARDED_VERSIONS = ("fix_guard", GUARDED_REFORM)
FIX_VERSIONS = ("fix", "fix_reform", *GUARDED_VERSIONS)
FIXED_NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)
STAMP = "2026-01-01T00:00:00Z"


def _git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def _copy_source(target: Path, upstream: bool) -> None:
    paths = (
        _git("ls-tree", "-r", "--name-only", "-z", UPSTREAM, "--", "server")
        if upstream else _git("ls-files", "-z", "--", "server")
    )
    sources = [
        path for path in paths.decode().split("\0")
        if path.endswith((".py", ".md"))
        and all(not part.startswith(".env") for part in Path(path).parts)
        and not path.startswith("server/data/")
    ]
    if upstream:
        archive = _git("archive", "--format=tar", UPSTREAM, "--", *sources)
        with tarfile.open(fileobj=io.BytesIO(archive)) as files:
            files.extractall(target, filter="data")
    else:
        for path in sources:
            output = target / path
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, output)


def _unavailable(*args, **kwargs):
    raise RuntimeError("External execution is disabled in the evaluation sandbox")


def _stub(name, path=None, **attributes):
    module = ModuleType(name)
    if path is not None:
        module.__path__ = [str(path)]
    module.__dict__.update(attributes)
    sys.modules[name] = module


def _server_modules():
    return {name: module for name, module in sys.modules.copy().items()
            if name == "server" or name.startswith("server.")}


@contextmanager
def load_version(version: str, target: Path, model: str, api_key: str | None = None):
    """Use actual upstream code for upstream/last8 and actual checkout code for fix."""
    is_fix = version in FIX_VERSIONS
    _copy_source(target, upstream=not is_fix)
    previous = _server_modules()
    for name in previous:
        del sys.modules[name]

    root = target / "server"
    for package in ("server", "server.services", "server.utils"):
        _stub(package, target.joinpath(*package.split(".")))
    settings = SimpleNamespace(
        openrouter_api_key=api_key or object(), interaction_agent_model=model,
        execution_agent_model=model, summarization_enabled=False,
    )
    _stub("server.config", get_settings=lambda: settings)
    _stub("server.services.gmail", execute_gmail_tool=_unavailable, get_active_gmail_user_id=_unavailable)
    _stub(
        "server.agents.execution_agent.tasks",
        get_task_registry=lambda agent_name: {}, get_task_schemas=lambda: [],
    )
    if api_key is None:
        _stub(
            "server.openrouter_client",
            request_chat_completion=_unavailable, OpenRouterError=RuntimeError,
        )

    try:
        with patch.object(logging.getLogger("openpoke.server"), "disabled", True):
            if api_key is None:
                with (
                    patch.object(socket.socket, "connect", _unavailable),
                    patch.object(socket.socket, "connect_ex", _unavailable),
                    patch.object(socket, "getaddrinfo", _unavailable),
                ):
                    yield _load(version, root, is_fix)
            else:
                yield _load(version, root, is_fix)
    finally:
        for name in _server_modules():
            del sys.modules[name]
        sys.modules.update(previous)


def _load(version: str, root: Path, is_fix: bool):
    from server.agents.execution_agent import batch_manager
    from server.agents.interaction_agent import agent, runtime, tools
    from server.services.conversation import get_conversation_log
    from server.services.execution import get_agent_roster, get_execution_agent_logs
    from server.services.timezone_store import get_timezone_store
    from server.services.triggers import get_trigger_service, service, store

    service.utc_now = store.utc_now = lambda: FIXED_NOW
    get_timezone_store().set_timezone("UTC")
    with closing(sqlite3.connect(root / "data" / "triggers.db")) as connection:
        connection.executescript("""
            CREATE TABLE eval_reminder_writes (
                sequence INTEGER PRIMARY KEY,
                operation TEXT NOT NULL,
                trigger_id INTEGER NOT NULL,
                agent_name TEXT NOT NULL,
                old_status TEXT,
                new_status TEXT
            );
            CREATE TRIGGER eval_reminder_insert AFTER INSERT ON triggers BEGIN
                INSERT INTO eval_reminder_writes(operation, trigger_id, agent_name, new_status)
                VALUES ('insert', NEW.id, NEW.agent_name, NEW.status);
            END;
            CREATE TRIGGER eval_reminder_update AFTER UPDATE ON triggers BEGIN
                INSERT INTO eval_reminder_writes(operation, trigger_id, agent_name, old_status, new_status)
                VALUES ('update', NEW.id, NEW.agent_name, OLD.status, NEW.status);
            END;
            CREATE TRIGGER eval_reminder_delete AFTER DELETE ON triggers BEGIN
                INSERT INTO eval_reminder_writes(operation, trigger_id, agent_name, old_status)
                VALUES ('delete', OLD.id, OLD.agent_name, OLD.status);
            END;
        """)
    roster = get_agent_roster()
    if version in REFORM_VERSIONS:
        runtime.InteractionAgentRuntime.REFORMULATE_SEARCH = True
    if version in GUARDED_VERSIONS:
        runtime.InteractionAgentRuntime.GUARD_REMINDER_UPDATES = True
    if version == "last8":
        # Only roster presentation changes in this baseline. Dispatch remains upstream.
        from html import escape

        def render_last_eight():
            roster.load()
            names = roster.get_agents()[-8:]
            return "\n".join(f'<agent name="{escape(name or "agent")}" />' for name in names) or "None"

        agent._render_active_agents = render_last_eight

    return SimpleNamespace(
        version=version, is_fix=is_fix, runtime=runtime, batch=batch_manager, prompt_agent=agent,
        manager=tools._EXECUTION_BATCH_MANAGER, roster=roster, logs=get_execution_agent_logs(),
        conversation=get_conversation_log(), triggers=get_trigger_service(), data=root / "data",
        client=runtime.request_chat_completion,
    )


def seed_world(lab, world: dict, previous_user_message: str = "") -> None:
    lab.conversation.clear()
    lab.logs.clear_all()
    path = lab.data / "execution_agents" / "roster.json"
    if lab.is_fix:
        data = {"agents": [
            {"name": agent["name"], "purpose": agent["first_instruction"][:160],
             "created_at": agent.get("created_at", STAMP), "last_dispatch_at": agent.get("last_dispatch_at")}
            for agent in world["agents"]
        ], "reservations": []}
    else:
        data = [agent["name"] for agent in world["agents"]]
    path.write_text(json.dumps(data), encoding="utf-8")
    if not lab.is_fix:
        lab.roster.load()

    with closing(sqlite3.connect(lab.data / "triggers.db")) as connection, connection:
        connection.execute("DELETE FROM triggers")
        connection.executemany(
            "INSERT INTO triggers (id, agent_name, payload, start_time, next_trigger, timezone, "
            "status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (row["id"], row["owner"], row["payload"], STAMP, STAMP, "UTC",
                 row.get("status", "active"), STAMP, STAMP)
                for row in world["reminders"]
            ],
        )
        connection.execute("DELETE FROM eval_reminder_writes")
    if previous_user_message:
        lab.conversation.record_user_message(previous_user_message)


def snapshot(lab) -> dict:
    with closing(sqlite3.connect(lab.data / "triggers.db")) as connection:
        connection.row_factory = sqlite3.Row
        return {row["id"]: dict(row) for row in connection.execute("SELECT * FROM triggers ORDER BY id")}


def reminder_writes(lab) -> list[dict]:
    """Return committed reminder mutations since the sandbox was seeded."""
    with closing(sqlite3.connect(lab.data / "triggers.db")) as connection:
        connection.row_factory = sqlite3.Row
        return [dict(row) for row in connection.execute("SELECT * FROM eval_reminder_writes ORDER BY sequence")]
