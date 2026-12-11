"""Run and meter paired routing scenarios through actual interaction runtimes."""

import asyncio
import json
import math
from collections import defaultdict, deque
from contextlib import nullcontext
from dataclasses import asdict, dataclass
from unittest.mock import patch

from .experiments import target_name
from .metrics import metric_summary, metric_table, trial_metrics
from .offline import padded_world
from .sandbox import FIX_VERSIONS, reminder_writes, seed_world, snapshot
from .scenario import EXECUTION_PROTOCOL, ScriptedExecutor, ScriptedModel, grade
from .search_rescue import (
    assert_target_hidden, grade_rescue, hold_out_upstream, is_rescue, observed_pages,
    rescue_scores, rescue_table, rescue_world, roster_names, target_for, validate_search_setup,
)
from .trials import run_matrix

VERSIONS = ("upstream", "last8", *FIX_VERSIONS)


@dataclass(frozen=True)
class Price:
    input_per_million: float
    output_per_million: float

    def cost(self, input_tokens, output_tokens) -> float:
        return (input_tokens * self.input_per_million + output_tokens * self.output_per_million) / 1_000_000


def _size(value) -> int:
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


class MeteredClient:
    """Capture actual request size and returned usage without logging prompt or key."""

    def __init__(self, transport, price: Price | None = None, *, rescue_case=None, version=None):
        self.transport = transport
        self.price = price
        self.calls: list[dict] = []
        self.rescue_case = rescue_case
        self.version = version
        self.initial_roster = None
        self.shown_rosters = {}
        self.search_pages = {}
        self.setup_error = None

    async def __call__(self, *, messages, system, tools, **kwargs):
        content = messages[0]["content"]
        if "<active_agents>" in content:
            shown = roster_names(content)
            self.shown_rosters.setdefault(tuple(shown), shown)
            if self.rescue_case and self.initial_roster is None:
                self.initial_roster = shown
                try:
                    assert_target_hidden(self.rescue_case, self.version, self.initial_roster)
                except ValueError as exc:
                    self.setup_error = exc
                    raise
        for call_id, page in observed_pages(messages):
            self.search_pages[call_id, json.dumps(page, sort_keys=True)] = page
        system = f"{system or ''}\n\n{EXECUTION_PROTOCOL}"
        call = {
            "prompt_bytes": _size({"messages": [{"role": "system", "content": system}, *messages], "tools": tools}),
            "completion_bytes": 0,
            "prompt_tokens": None,
            "completion_tokens": None,
            "billed_cost": None,
            "computed_cost": None,
            "model_replies": [],
        }
        self.calls.append(call)
        try:
            payload = await self.transport(messages=messages, system=system, tools=tools, **kwargs)
        except Exception as exc:
            call["transport_error"] = type(exc).__name__
            raise RuntimeError(f"Model transport failure ({type(exc).__name__})") from None
        messages_out = [choice.get("message") or {} for choice in payload.get("choices", [])]
        call["completion_bytes"] = _size(messages_out)
        for message in messages_out:
            content = message.get("content") or ""
            if not isinstance(content, str):
                content = json.dumps(content, ensure_ascii=False)
            replies = {
                "text": content[:500],
                "tool_calls": [],
            }
            for raw in message.get("tool_calls") or []:
                function = raw.get("function") or {}
                arguments = function.get("arguments")
                if isinstance(arguments, str):
                    try:
                        arguments = json.loads(arguments)
                    except ValueError:
                        pass
                replies["tool_calls"].append({
                    "id": raw.get("id"), "name": function.get("name"), "arguments": arguments,
                })
            call["model_replies"].append(replies)
        usage = payload.get("usage") or {}
        for field in ("prompt_tokens", "completion_tokens", "cost"):
            value = usage.get(field)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                call["billed_cost" if field == "cost" else field] = value
        if self.price is not None and all(call[field] is not None for field in ("prompt_tokens", "completion_tokens")):
            call["computed_cost"] = self.price.cost(call["prompt_tokens"], call["completion_tokens"])
        return payload


class LegacyEvents:
    """Observe accepted legacy dispatches and completion without changing upstream decisions."""

    def __init__(self, lab):
        self.lab = lab
        self.events = []
        self.pending = defaultdict(deque)
        self.handle = lab.runtime.handle_tool_call
        self.execute = lab.manager.execute_agent

    def record(self, stage, request_id, name, action):
        self.events.append({
            "stage": stage, "request_id": request_id, "agent_name": name, "action": action,
        })

    def handle_tool_call(self, tool, arguments):
        if tool != "send_message_to_agent":
            return self.handle(tool, arguments)
        name = arguments.get("agent_name")
        exact = name if isinstance(name, str) else None
        action = "reuse" if exact in self.lab.roster.get_agents() else "create"
        request_id = str(len(self.events) + 1)
        start = (request_id, exact, action)
        self.record("attempted", *start)
        result = self.handle(tool, arguments)
        if result.success and result.payload.get("status") == "submitted":
            self.pending[name].append(start)
            self.record("submitted", *start)
        return result

    async def execute_agent(self, name, instructions, **kwargs):
        start = self.pending[name].popleft()
        result = await self.execute(name, instructions, **kwargs)
        self.record("completed", *start)
        return result


async def _drain_tasks(existing_tasks) -> None:
    while tasks := asyncio.all_tasks() - existing_tasks:
        await asyncio.gather(*tasks)


async def run_case(
    lab, case, size: int, run: int, *, position: str = "first", dry_run: bool = True,
    price: Price | None = None,
):
    """Grade initial and follow-up turns against isolated SQLite and fake mail."""
    rescue = is_rescue(case)
    if rescue:
        position = "first"
        world = rescue_world(case, size)
    else:
        anchor = target_name(case) or case.get("clarification", {}).get("expected", {}).get("required_agent")
        world = padded_world(case["world"], size, anchor or case["world"]["agents"][0]["name"], position)
    await lab.manager.shutdown()
    seed_world(lab, world, case.get("previous_user_message", ""))
    solving_reformulations = validate_search_setup(case, world) if rescue and lab.is_fix else None
    original_names = {entry["name"] for entry in world["agents"]}
    executor = ScriptedExecutor(lab, case)
    fake_model = ScriptedModel(case, lab.version) if dry_run else None
    meter = MeteredClient(fake_model or lab.client, price, rescue_case=case if rescue else None, version=lab.version)
    legacy = None if lab.is_fix else LegacyEvents(lab)
    callbacks = deque()
    combined_events = []
    audit = []

    def visible_messages():
        return [text for tag, _, text in lab.conversation.iter_entries() if tag == "poke_reply"]

    async def collect(payload, sender_names=None):
        callbacks.append((payload, sender_names))

    async def turn(request, expected):
        before = snapshot(lab)
        first_write = len(reminder_writes(lab))
        previous_tasks = asyncio.all_tasks()
        first_event = len(legacy.events) if legacy else 0
        first_execution = len(executor.observations)
        first_message = len(visible_messages())
        first_call = len(meter.calls)
        if fake_model:
            fake_model.begin(expected)
        runtime = lab.runtime.InteractionAgentRuntime()
        initial = await runtime.execute(request)
        if meter.setup_error is not None:
            raise meter.setup_error
        if rescue and meter.initial_roster is None:
            raise ValueError(f"{case['case_id']} ({lab.version}) did not render an initial roster")
        results = [initial]
        await _drain_tasks(previous_tasks)
        initial_messages = visible_messages()[first_message:]
        initial_events = legacy.events[first_event:] if legacy else initial.dispatch_events
        did_dispatch = any(
            (event["stage"] if legacy else event.stage) == "submitted" for event in initial_events
        )
        delivery_callbacks = []

        # Execute completion callbacks through the same real interaction loop.
        # Keep this bounded if a provider keeps dispatching new work from callbacks.
        for _ in range(8):
            if not callbacks:
                break
            payload, senders = callbacks.popleft()
            delivery_callbacks.append({"first_reply": len(visible_messages()) - first_message, "text": payload})
            kwargs = {"sender_names": senders} if lab.is_fix else {}
            result = await runtime.handle_agent_message(payload, **kwargs)
            results.append(result)
            await _drain_tasks(previous_tasks)

        events = legacy.events[first_event:] if legacy else [
            asdict(event) for result in results for event in result.dispatch_events
        ]
        combined_events.extend(events)
        replies = visible_messages()[first_message:]
        after = snapshot(lab)
        observations = executor.observations[first_execution:]
        completed = all(result.success for result in results) and not callbacks
        assessment = grade(
            case, expected, events, observations,
            replies, before, after, completed,
            original_names,
        )
        audit.append({
            "call_range": [first_call, len(meter.calls)],
            "user_visible_messages": replies,
            "executions": [asdict(observation) for observation in observations],
            "reminders_before": before, "reminders_after": after,
            "reminder_writes": reminder_writes(lab)[first_write:],
            "delivery_callbacks": delivery_callbacks,
            "runtime_completed": completed,
        })
        # A recipient-facing question in a delivered draft is not a user clarification.
        asked = not did_dispatch and any("?" in reply for reply in initial_messages)
        return assessment, asked, sum(
            getattr(result, "agent_searches", 0) for result in results
        )

    with (
        hold_out_upstream(lab, target_for(case)) if rescue else nullcontext(),
        patch.object(lab.runtime, "request_chat_completion", meter),
        patch.object(lab.batch, "ExecutionAgentRuntime", executor.bind),
        patch.object(lab.manager, "_dispatch_to_interaction_agent", collect),
        patch.object(lab.runtime, "handle_tool_call", legacy.handle_tool_call) if legacy else nullcontext(),
        patch.object(lab.manager, "execute_agent", legacy.execute_agent) if legacy else nullcontext(),
    ):
        initial, asked, searches = await turn(case["request"], case["expected"])
        follow_up = None
        clarification = case.get("clarification")
        if clarification and asked and not callbacks:
            follow_up, _, follow_up_searches = await turn(clarification["reply"], clarification["expected"])
            searches += follow_up_searches

    # Normalize random request IDs for reproducible dry-run artifacts while preserving correlation.
    ids = {}
    for event in combined_events:
        request_id = event["request_id"]
        event["request_id"] = ids.setdefault(request_id, len(ids) + 1)
    row = {
        "case_id": case["case_id"], "task_type": case["task_type"], "evidence_kind": case["evidence_kind"],
        "version": lab.version, "size": size, "run": run, "position": position,
        "initial": initial, "follow_up": follow_up,
        "routing": initial["routing"] and (not clarification or bool(follow_up and follow_up["routing"])),
        "outcome": initial["outcome"] and (not clarification or bool(follow_up and follow_up["outcome"])),
        "unnecessary_question": asked and not clarification,
        "events": combined_events, "searches": searches, "calls": meter.calls,
        "audit": audit, "final_user_visible_messages": visible_messages(),
        "shown_rosters": list(meter.shown_rosters.values()), "search_pages": list(meter.search_pages.values()),
    }
    if rescue:
        pages = row["search_pages"]
        row["search_rescue"] = grade_rescue(case, row, pages)
        row["search_rescue"].update(
            initial_roster=meter.initial_roster, pages=pages,
            solving_reformulations=solving_reformulations,
            upstream_target_withheld=lab.version == "upstream" and target_for(case) is not None,
        )
    row.update(trial_metrics(case, row))
    return row


def estimate(rows, price: Price | None, repeats: int = 1, calibration=None) -> dict:
    """Use each rendered request, including re-sent history and tool schemas."""
    calls = [call for row in rows for call in row["calls"]]
    prompt = sum(math.ceil(call["prompt_bytes"] / 4) for call in calls) * repeats
    completion = sum(math.ceil(call["completion_bytes"] / 4) for call in calls) * repeats
    calibrated = calibration.project(rows, repeats) if calibration else None
    if calibrated:
        prompt = calibrated["prompt_tokens_estimate"]
        completion = calibrated["completion_tokens_estimate"]
    return {
        "trials": len(rows) * repeats,
        "model_calls": calibrated["model_calls"] if calibrated else len(calls) * repeats,
        "prompt_tokens_estimate": prompt, "completion_tokens_estimate": completion,
        "estimated_usd": price.cost(prompt, completion) if price else None,
        "price": asdict(price) if price else None,
        "calibration_method": calibrated["method"] if calibrated else None,
    }


def _disposition(base, fix):
    if base is None or fix is None:
        return "—"
    delta = fix["hits"] * base["runs"] - base["hits"] * fix["runs"]
    return "improved" if delta > 0 else "regressed" if delta < 0 else "unchanged"


def summarize(rows, versions, model, budget, *, dry_run):
    standard = [row for row in rows if not is_rescue(row)]
    rescues = [row for row in rows if is_rescue(row)]
    grouped = defaultdict(list)
    for row in standard:
        grouped[row["case_id"], row["size"], row["version"]].append(row)
    summaries = []
    before, after = ("upstream", "fix") if "upstream" in versions else ("fix", "fix_reform")
    for case_id, size in dict.fromkeys((row["case_id"], row["size"]) for row in standard):
        metrics = {}
        for version in versions:
            trials = grouped[case_id, size, version]
            metrics[version] = {
                metric: {"hits": sum(row[metric] for row in trials), "runs": len(trials)}
                for metric in ("routing", "outcome")
            }
        summaries.append({
            "case_id": case_id, "size": size, "versions": metrics,
            "change": {
                metric: _disposition(metrics.get(before, {}).get(metric), metrics.get(after, {}).get(metric))
                for metric in ("routing", "outcome")
            },
        })
    calls = [call for row in rows for call in row["calls"]]
    actual_usage = {}
    for key in ("prompt_tokens", "completion_tokens", "billed_cost", "computed_cost"):
        values = [call[key] for call in calls if call[key] is not None]
        actual_usage[key] = {"total": sum(values) if values else None, "calls_reported": len(values)}
    return {
        "model": model, "dry_run": dry_run, "versions": versions, "estimate": budget,
        "actual_usage": actual_usage, "cases": summaries, "trials": rows,
        "metrics": metric_summary(rows),
        "search_rescue": {"by_version": rescue_scores(rescues), "by_case": rescue_scores(rescues, by_case=True)},
    }


def cost_line(model: str, budget: dict) -> str:
    price = budget["price"]
    rates = (
        f"${price['input_per_million']:g}/M input, ${price['output_per_million']:g}/M output"
        if price else "unpriced"
    )
    cost = budget["estimated_usd"]
    amount = f"${cost:.4f}" if cost is not None else "—"
    return (
        f"Estimate · {model} · {budget['trials']:,} trials · {budget['model_calls']:,} calls · "
        f"{budget['prompt_tokens_estimate']:,} input / {budget['completion_tokens_estimate']:,} output tokens · "
        f"{amount} · {rates}"
    )


def live_overview(report):
    rows = report["trials"]
    label = "Dry run (scripted, zero provider calls)" if report["dry_run"] else "Live provider run"
    lines = [f"{label} · {report['model']} · {len(rows):,} trials", cost_line(report["model"], report["estimate"])]
    if report["dry_run"]:
        lines.insert(1, f"Scripted interactions observed · {sum(len(row['calls']) for row in rows):,} calls")
    else:
        for key, description in (("billed_cost", "Provider-reported cost"), ("computed_cost", "Token × CLI price cost")):
            datum = report["actual_usage"][key]
            amount = f"${datum['total']:.4f}" if datum["total"] is not None else "unavailable"
            lines.append(f"{description} · {amount} across {datum['calls_reported']} calls")
    for version in report["versions"]:
        trials = [row for row in rows if row["version"] == version and not is_rescue(row)]
        if not trials:
            continue
        routing = sum(row["routing"] for row in trials)
        outcome = sum(row["outcome"] for row in trials)
        clarified = sum(row["follow_up"] is not None for row in trials)
        lines.append(
            f"{version} · routing {routing}/{len(trials)} · legacy combined {outcome}/{len(trials)} "
            f"· clarification follow-ups {clarified}"
        )
    for metric in ("routing", "outcome"):
        changes = [row["change"][metric] for row in report["cases"]]
        lines.append(f"Case/size pairs, {metric} · " + " · ".join(
            f"{changes.count(label)} {label}" for label in ("improved", "regressed", "unchanged")
        ))
    rescue = report["search_rescue"]["by_version"]
    if rescue:
        lines.extend(["", "Search-rescue trials", "", *rescue_table(rescue)])
    return "\n".join(lines) + "\n"


def live_markdown(report):
    columns = report["versions"]
    lines = [
        "# Routing and task completion",
        "",
        "```text",
        live_overview(report).strip(),
        "```",
        "",
        "Each cell shows routing / legacy combined pass counts. Preferred routing scores reuse as efficiency. "
        "Its outcome independently requires the expected mailbox thread and answer. "
        "A dry run uses scripted ground truth and checks the harness.",
        "",
        "| Case | Agents | " + " | ".join(columns) + " | Routing change | Outcome change |",
        "|---|---:|" + "---:|" * len(columns) + "---|---|",
    ]
    for row in report["cases"]:
        cells = [f"`{row['case_id']}`", str(row["size"])]
        for version in columns:
            metrics = row["versions"][version]
            cells.append(" / ".join(f"{metrics[key]['hits']}/{metrics[key]['runs']}" for key in ("routing", "outcome")))
        cells.extend([row["change"]["routing"], row["change"]["outcome"]])
        lines.append("| " + " | ".join(cells) + " |")
    if report.get("metrics"):
        lines.extend(["", "## Independent trial metrics", "", *metric_table(report["metrics"])])
    rescue = report["search_rescue"]["by_case"]
    if rescue:
        lines.extend([
            "", "## Search rescue", "",
            "These trials are separate from the original case totals. The upstream rescue control "
            "withholds the named target from the rendered roster. Its persisted roster remains complete. "
            "The legacy controls have no search tool. The create case has no target to find.", "",
            *rescue_table(rescue, by_case=True),
        ])
    if provenance := report.get("provenance"):
        versions = ", ".join(provenance["versions"])
        case_sets = ", ".join(provenance["case_sets"])
        lines.extend([
            "", "## Run provenance", "",
            f"- Commit `{provenance['commit']}`",
            f"- Versions `{versions}`",
            f"- Case sets `{case_sets}`",
            f"- Source fingerprint `{provenance['source_fingerprint']}`",
            "", "| Case | Case fingerprint |", "| --- | --- |",
        ])
        lines.extend(f"| `{case}` | `{digest}` |" for case, digest in provenance["case_fingerprints"].items())
    if (spend := report.get("spend")) and spend["per_version"]:
        lines.extend(["", "## Spend estimate and accounting", "", spend["estimate_method"] + ".", ""])
        for role, source in spend["calibration_sources"].items():
            lines.append(f"- {role.title()} calibration report `{source['file']}` at `{source['commit']}`")
        if spend["max_cost_usd"] is not None:
            lines.append(f"- Cap ${spend['max_cost_usd']:.6f}")
        if spend["computed_usd"] is not None:
            lines.append(f"- Computed cost ${spend['computed_usd']:.6f}")
        if spend["stop_reason"]:
            lines.append(f"- {spend['stop_reason']}")
        lines.extend([
            "", spend["reservation_method"] + ".", "",
            "| Version | Mean USD per trial | Reservation USD per trial |",
            "| --- | ---: | ---: |",
        ])
        lines.extend(
            f"| {version} | {values['mean_usd_per_trial']:.6f} | {values['reserved_usd_per_trial']:.6f} |"
            for version, values in spend["per_version"].items()
        )
    return "\n".join(lines) + "\n"
