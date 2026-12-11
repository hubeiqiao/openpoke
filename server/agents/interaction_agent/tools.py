"""Tool definitions for interaction agent."""

import asyncio
import json
from dataclasses import dataclass
from typing import Any, Optional

from .agent_directory import close_matches, search_agents
from ..dispatch import Dispatch
from ...logging_config import logger
from ...services.conversation import get_conversation_log
from ...services.execution import get_agent_roster, get_execution_agent_logs
from ..execution_agent.batch_manager import ExecutionBatchManager


@dataclass
class ToolResult:
    """Standardized payload returned by interaction-agent tools."""

    success: bool
    payload: Any = None
    user_message: Optional[str] = None
    recorded_reply: bool = False

# Tool schemas for OpenRouter
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "send_message_to_agent",
            "description": "Deliver instructions to a specific execution agent. Reuses an existing agent by its exact name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "agent_name": {
                        "type": "string",
                        "description": "The full, exact name returned by the agent list or search_agents."
                    },
                    "instructions": {"type": "string", "description": "Instructions for the agent to execute."},
                },
                "required": ["agent_name", "instructions"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_agents",
            "description": "Search existing agents by name, purpose or matching reminder. Continue with the returned cursor.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 5},
                    "cursor": {"type": "string"},
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_agent",
            "description": "Create and dispatch an agent for new work. If the name is taken, reuse that agent or use the reserved alternative for distinct work.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "purpose": {"type": "string", "description": "Short description. The directory derives the stored purpose from the first instruction."},
                    "instructions": {"type": "string"},
                },
                "required": ["name", "purpose", "instructions"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_message_to_user",
            "description": "Deliver a natural-language response directly to the user. Use this for updates, confirmations, or any assistant response the user should see immediately.",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "Plain-text message that will be shown to the user and recorded in the conversation log.",
                    },
                },
                "required": ["message"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_draft",
            "description": "Record an email draft so the user can review the exact text.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {
                        "type": "string",
                        "description": "Recipient email for the draft.",
                    },
                    "subject": {
                        "type": "string",
                        "description": "Email subject for the draft.",
                    },
                    "body": {
                        "type": "string",
                        "description": "Email body content (plain text).",
                    },
                },
                "required": ["to", "subject", "body"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "wait",
            "description": "Wait silently when a message is already in conversation history to avoid duplicating responses. Adds a <wait> log entry that is not visible to the user.",
            "parameters": {
                "type": "object",
                "properties": {
                    "reason": {
                        "type": "string",
                        "description": "Brief explanation of why waiting (e.g., 'Message already sent', 'Draft already created').",
                    },
                },
                "required": ["reason"],
                "additionalProperties": False,
            },
        },
    },
]

_EXECUTION_BATCH_MANAGER = ExecutionBatchManager()


DISPATCH_ACTIONS = {
    "send_message_to_agent": ("reuse", "agent_name"),
    "create_agent": ("create", "name"),
}


def _submit(agent_name: str, instructions: str, dispatch: Dispatch | None) -> None:
    get_execution_agent_logs().record_request(agent_name, instructions)
    if dispatch is not None:
        dispatch.record("submitted")

    async def execute() -> None:
        try:
            await _EXECUTION_BATCH_MANAGER.execute_agent(
                agent_name, instructions, dispatch=dispatch,
            )
        except Exception as exc:  # pragma: no cover - defensive
            logger.error("Execution agent %r failed: %s", agent_name, exc)

    asyncio.create_task(execute())


def _check_dispatch(name: str, instructions: str) -> None:
    if not all(isinstance(value, str) and value.strip() for value in (name, instructions)):
        raise ValueError("Provide a nonempty agent name and instructions")
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        raise ValueError("No event loop available") from None


def send_message_to_agent(
    agent_name: str, instructions: str, *, dispatch: Dispatch | None = None
) -> ToolResult:
    """Dispatch to an existing exact name."""
    _check_dispatch(agent_name, instructions)
    if not get_agent_roster().record_dispatch(agent_name):
        return ToolResult(False, {"error": "Unknown agent", "close_matches": close_matches(agent_name)})

    _submit(agent_name, instructions, dispatch)
    return ToolResult(True, {"status": "submitted", "agent_name": agent_name, "new_agent_created": False})


def create_agent(
    name: str, purpose: str, instructions: str, *, dispatch: Dispatch | None = None
) -> ToolResult:
    """Create and dispatch, or reserve an alternative if the name collides."""
    _check_dispatch(name, instructions)
    if not isinstance(purpose, str) or not purpose.strip():
        raise ValueError("Provide a nonempty purpose")
    creation = get_agent_roster().create(name, instructions)
    if creation.alternative is not None:
        return ToolResult(False, {
            "error": "Agent name is taken or reserved",
            "existing_agent": creation.entry.name,
            "alternative_name": creation.alternative,
        })

    _submit(name, instructions, dispatch)
    return ToolResult(True, {"status": "submitted", "agent_name": name, "new_agent_created": True})


# Send immediate message to user and record in conversation history
def send_message_to_user(message: str) -> ToolResult:
    """Record a user-visible reply in the conversation log."""
    log = get_conversation_log()
    log.record_reply(message)

    return ToolResult(
        success=True,
        payload={"status": "delivered"},
        user_message=message,
        recorded_reply=True,
    )


# Format and record email draft for user review
def send_draft(
    to: str,
    subject: str,
    body: str,
) -> ToolResult:
    """Record a draft update in the conversation log for the interaction agent."""
    log = get_conversation_log()

    message = f"To: {to}\nSubject: {subject}\n\n{body}"

    log.record_reply(message)
    logger.info(f"Draft recorded for: {to}")

    return ToolResult(
        success=True,
        payload={
            "status": "draft_recorded",
            "to": to,
            "subject": subject,
        },
        recorded_reply=True,
    )


# Record silent wait state to avoid duplicate responses
def wait(reason: str) -> ToolResult:
    """Wait silently and add a wait log entry that is not visible to the user."""
    log = get_conversation_log()
    
    # Record a dedicated wait entry so the UI knows to ignore it
    log.record_wait(reason)
    

    return ToolResult(
        success=True,
        payload={
            "status": "waiting",
            "reason": reason,
        },
        recorded_reply=True,
    )


# Return predefined tool schemas for LLM function calling
def get_tool_schemas():
    """Return OpenAI-compatible tool schemas."""
    return TOOL_SCHEMAS


# Route tool calls to appropriate handlers with argument validation and error handling
def handle_tool_call(
    name: str, arguments: Any, *, dispatch: Dispatch | None = None
) -> ToolResult:
    """Handle tool calls from interaction agent."""
    try:
        if isinstance(arguments, str):
            args = json.loads(arguments) if arguments.strip() else {}
        elif isinstance(arguments, dict):
            args = arguments
        else:
            return ToolResult(success=False, payload={"error": "Invalid arguments format"})

        if name == "send_message_to_agent":
            return send_message_to_agent(**args, dispatch=dispatch)
        if name == "create_agent":
            return create_agent(**args, dispatch=dispatch)
        if name == "search_agents":
            return ToolResult(True, search_agents(**args))
        if name == "send_message_to_user":
            return send_message_to_user(**args)
        if name == "send_draft":
            return send_draft(**args)
        if name == "wait":
            return wait(**args)

        logger.warning("unexpected tool", extra={"tool": name})
        return ToolResult(success=False, payload={"error": f"Unknown tool: {name}"})
    except json.JSONDecodeError:
        return ToolResult(success=False, payload={"error": "Invalid JSON"})
    except ValueError as exc:
        return ToolResult(False, {"error": str(exc)})
    except TypeError as exc:
        return ToolResult(success=False, payload={"error": f"Missing required arguments: {exc}"})
    except Exception as exc:  # pragma: no cover - defensive
        logger.error("tool call failed", extra={"tool": name, "error": str(exc)})
        return ToolResult(success=False, payload={"error": "Failed to execute"})
