"""Load the real OpenPoke components without starting the app or reading settings."""

import importlib
import socket
import sys
from datetime import datetime, timedelta, timezone
from itertools import count
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# These modules derive fixed storage paths from __file__ during import.
STATE_MODULES = {
    "services/conversation/log.py",
    "services/conversation/summarization/working_memory_log.py",
    "services/execution/log_store.py",
    "services/execution/roster.py",
    "services/gmail/importance_watcher.py",
    "services/timezone_store.py",
    "services/triggers/__init__.py",
}


def install_stub(monkeypatch, name, *, path=None, **attributes):
    module = ModuleType(name)
    module.__dict__.update(attributes)
    if path is not None:
        module.__path__ = [str(path)]
    monkeypatch.setitem(sys.modules, name, module)


def unexpected_external_call(*args, **kwargs):
    pytest.fail("Offline test attempted an external call")


@pytest.fixture
def upstream(tmp_path, monkeypatch):
    server_root = ROOT / "server"
    for module_name in list(sys.modules):
        if module_name == "server" or module_name.startswith("server."):
            monkeypatch.delitem(sys.modules, module_name)

    # Skip eager HTTP app, service re-exports, and HTTP response utilities.
    for package in ("server", "server.services", "server.utils"):
        install_stub(monkeypatch, package, path=ROOT.joinpath(*package.split(".")))

    settings = SimpleNamespace(
        openrouter_api_key=object(),  # Only the constructors' truthiness check uses this.
        interaction_agent_model="offline",
        execution_agent_model="offline",
        summarization_enabled=False,
    )
    install_stub(monkeypatch, "server.config", get_settings=lambda: settings)
    install_stub(
        monkeypatch,
        "server.openrouter_client",
        request_chat_completion=unexpected_external_call,
        OpenRouterError=RuntimeError,
    )
    install_stub(
        monkeypatch,
        "server.services.gmail",
        path=server_root / "services" / "gmail",
        execute_gmail_tool=unexpected_external_call,
        get_active_gmail_user_id=unexpected_external_call,
    )
    install_stub(
        monkeypatch,
        "server.services.gmail.client",
        execute_gmail_tool=unexpected_external_call,
        get_active_gmail_user_id=unexpected_external_call,
    )
    install_stub(
        monkeypatch, "server.services.gmail.importance_classifier",
        classify_email_importance=unexpected_external_call,
    )
    install_stub(
        monkeypatch, "server.services.gmail.processing", EmailTextCleaner=lambda **kwargs: None,
        ProcessedEmail=object, parse_gmail_fetch_response=unexpected_external_call,
    )
    install_stub(
        monkeypatch,
        "server.agents.execution_agent.tasks",
        get_task_registry=lambda agent_name: {},
        get_task_schemas=lambda: [],
    )
    monkeypatch.setattr(socket.socket, "connect", unexpected_external_call)
    monkeypatch.setattr(socket.socket, "connect_ex", unexpected_external_call)
    monkeypatch.setattr(socket, "getaddrinfo", unexpected_external_call)

    resolved = Path.resolve
    redirected = {
        server_root / relative: tmp_path / "server" / relative
        for relative in STATE_MODULES
    }

    def resolve_state_module(path, *args, **kwargs):
        if path in redirected:
            return redirected[path]
        return resolved(path, *args, **kwargs)

    try:
        # Redirect before import, since constructors can open SQLite or create files.
        with monkeypatch.context() as import_patch:
            import_patch.setattr(Path, "resolve", resolve_state_module)
            interaction = importlib.import_module("server.agents.interaction_agent.runtime")
            execution = importlib.import_module("server.agents.execution_agent.runtime")
            batch = importlib.import_module("server.agents.execution_agent.batch_manager")
            watcher = importlib.import_module("server.services.gmail.importance_watcher")

        from server.agents.interaction_agent import tools
        from server.services.execution import get_agent_roster, get_execution_agent_logs, roster
        from server.services.timezone_store import get_timezone_store
        from server.services.triggers import get_trigger_service, service, store

        def fixed_now():
            return datetime(2026, 1, 1, tzinfo=timezone.utc)

        monkeypatch.setattr(service, "utc_now", fixed_now)
        monkeypatch.setattr(store, "utc_now", fixed_now)
        ticks = count()
        monkeypatch.setattr(
            roster, "_now", lambda: (fixed_now() + timedelta(seconds=next(ticks))).isoformat()
        )
        get_timezone_store().set_timezone("America/Toronto")
        yield SimpleNamespace(
            interaction=interaction,
            execution=execution,
            batch=batch,
            tools=tools,
            watcher=watcher,
            roster=get_agent_roster(),
            logs=get_execution_agent_logs(),
            triggers=get_trigger_service(),
            data_dir=tmp_path / "server" / "data",
        )
    finally:
        for module_name in list(sys.modules):
            if module_name == "server" or module_name.startswith("server."):
                del sys.modules[module_name]


@pytest.fixture
def script_model(upstream, monkeypatch):
    """Feed scripted tool calls and retain prompts and actual tool responses."""
    import json

    def script(*turns):
        pending = iter(turns)
        prompts = []
        replies = []

        async def reply(**kwargs):
            messages = kwargs["messages"]
            prompts.append(messages[0]["content"])
            tool_replies = {}
            for message in messages:
                if message["role"] == "tool":
                    tool_replies[message["tool_call_id"]] = json.loads(message["content"])
            turn = next(pending)
            replies.append(tool_replies)
            if isinstance(turn, str):
                message = {"content": turn}
            else:
                message = {"tool_calls": [
                    {"id": f"{len(prompts)}-{index}", "function": {
                        "name": name,
                        "arguments": json.dumps(arguments),
                    }}
                    for index, (name, arguments) in enumerate(turn)
                ]}
            return {"choices": [{"message": message}]}

        monkeypatch.setattr(upstream.interaction, "request_chat_completion", reply)
        return SimpleNamespace(prompts=prompts, replies=replies)

    return script
