"""Controlled A–E candidate-inclusion experiments."""

import json
from collections import defaultdict
from dataclasses import asdict, dataclass
from functools import cache

from .offline import FIXTURES, K_VALUES, MAX_BYTES, POSITIONS, TOPICS, padded_world
from .selectors import SELECTORS, World, measure_selection

LEVELS = {
    "A": ("2", "10", "50", "100", "500"),
    "B": ("2", "10", "50", "100", "500"),
    "C": ("10", "100", "1000"),
    "D": ("unrelated", "similar"),
    "E": POSITIONS,
}
AXES = {
    "A": "Agent count with two reminders and fixed history",
    "B": "Reminder count with ten agents and fixed history",
    "C": "History length with ten agents, two reminders and the same previous user message",
    "D": "Unrelated versus similar distractor names with 100 agents",
    "E": "Target position with 500 agents",
}


def target_name(case: dict) -> str | None:
    expected = case["expected"]
    return expected.get("required_agent") or expected.get("preferred_agent")


def _reminders(world: World, count: int) -> list[dict]:
    """Extend a fixed prefix with deterministic reminder decoys on existing agents."""
    reminders = list(world["reminders"])
    if len(reminders) > count:
        raise ValueError("Fixture reminders exceed the controlled minimum")
    next_id = max((row["id"] for row in reminders), default=0) + 1
    owners = [agent["name"] for agent in world["agents"]]
    for offset in range(count - len(reminders)):
        topic = TOPICS[offset % len(TOPICS)]
        owner = owners[(offset + 1) % len(owners)]
        cycle = offset // len(TOPICS)
        reminders.append({
            "id": next_id + offset,
            "owner": owner,
            "payload": f"Check in about {topic} during week {cycle + 1}.",
            "status": "active",
        })
    return reminders


@dataclass(frozen=True)
class Trial:
    experiment: str
    level: str
    position: str
    world: World
    query: str


def trials_for_case(case: dict):
    world = case["world"]
    anchor = target_name(case) or world["agents"][0]["name"]
    request = case["request"]
    fixed_history = f"Thanks for helping earlier.\n{request}"
    # Pad to two reminders using only the original owners, independent of roster size.
    base = {**world, "reminders": _reminders(world, 2)}

    @cache
    def roster(size, position):
        return padded_world(base, size, anchor, position)

    for level in LEVELS["A"]:
        for position in ("first", "last"):
            yield Trial("A", level, position, roster(int(level), position), fixed_history)

    ten = roster(10, "first")
    for level in LEVELS["B"]:
        yield Trial("B", level, "first", {**ten, "reminders": _reminders(ten, int(level))}, fixed_history)

    for level in LEVELS["C"]:
        # Only the final prior user message enters offline routing, as in production.
        # The earlier entries vary in number and are outside this query surface.
        history = ["We can return to this later."] * (int(level) - 1)
        history.append(case.get("previous_user_message", "Let's continue with today's tasks."))
        yield Trial("C", level, "first", ten, f"{history[-1]}\n{request}")

    unrelated = roster(100, "middle")
    yield Trial("D", "unrelated", "middle", unrelated, fixed_history)
    originals = {agent["name"] for agent in world["agents"]}
    similar = [
        agent if agent["name"] in originals else {
            **agent, "name": f"{anchor} — {agent['name']}",
        }
        for agent in unrelated["agents"]
    ]
    yield Trial("D", "similar", "middle", {**unrelated, "agents": similar}, fixed_history)

    for position in POSITIONS:
        yield Trial("E", position, position, roster(500, position), fixed_history)


@dataclass
class Counts:
    trials: int = 0
    targets: int = 0
    hits: int = 0
    total_bytes: int = 0

    def add(self, hit: bool | None, size_bytes: int) -> None:
        self.trials += 1
        self.total_bytes += size_bytes
        if hit is not None:
            self.targets += 1
            self.hits += hit


def evaluate_experiments(source_sha: str, fixtures: dict | None = None) -> dict:
    fixtures = fixtures or json.loads(FIXTURES.read_text(encoding="utf-8"))
    counts = defaultdict(Counts)
    misses = defaultdict(list)
    for case in fixtures["cases"]:
        target = target_name(case)
        slices = (
            ("all", "all"),
            ("task_type", case["task_type"]),
            ("evidence_kind", case["evidence_kind"]),
        )
        for trial in trials_for_case(case):
            for selector in SELECTORS:
                for k in K_VALUES:
                    selected, size = measure_selection(selector, trial.world, trial.query, k, MAX_BYTES)
                    hit = target in selected if target else None
                    prefix = (trial.experiment, trial.level, selector, k)
                    for group, value in slices:
                        counts[(*prefix, group, value)].add(hit, size)
                    if hit is False:
                        misses[(*prefix, trial.position)].append(case["case_id"])

    degradation = []
    for selector in SELECTORS:
        for k in K_VALUES:
            small = counts["A", "2", selector, k, "all", "all"]
            large = counts["A", "500", selector, k, "all", "all"]
            delta = 100 * (small.hits / small.targets - large.hits / large.targets) if small.targets else None
            degradation.append({
                "selector": selector, "k": k, "recall_2": [small.hits, small.targets],
                "recall_500": [large.hits, large.targets], "percentage_points": delta,
            })
    return {
        "source_sha": source_sha, "fixture_version": fixtures["version"],
        "cases": len(fixtures["cases"]), "selectors": list(SELECTORS), "k_values": K_VALUES,
        "axes": AXES, "levels": LEVELS, "degradation": degradation,
        "metrics": [
            {"experiment": experiment, "level": level, "selector": selector, "k": k,
             "group": group, "value": value, **asdict(value_counts)}
            for (experiment, level, selector, k, group, value), value_counts in counts.items()
        ],
        "misses": [
            {"experiment": exp, "level": level, "selector": selector, "k": k,
             "position": position, "case_ids": case_ids}
            for (exp, level, selector, k, position), case_ids in misses.items()
        ],
    }


def _recall(row: dict) -> str:
    return f"{row['hits']}/{row['targets']}" if row["targets"] else "—"


def experiment_overview(report: dict) -> str:
    table = {
        (row["experiment"], row["level"], row["selector"]): row
        for row in report["metrics"] if row["group"] == "all" and row["k"] == 8
    }
    lines = [
        f"Offline A–E · {report['cases']} cases · fixture v{report['fixture_version']}",
        "",
        "Recall@8 (hits / designated targets)",
        "",
        "| Experiment | Level | " + " | ".join(report["selectors"]) + " |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for exp, levels in report["levels"].items():
        for level in levels:
            recall = [_recall(table[exp, level, selector]) for selector in report["selectors"]]
            lines.append("| " + " | ".join([exp, level, *recall]) + " |")
    lines.extend([
        "", "A degradation (2 → 500 agents, percentage points)", "",
        "| Selector | K=4 | K=8 | K=16 |", "|---|---:|---:|---:|",
    ])
    for selector in report["selectors"]:
        values = [
            f"{row['percentage_points']:+.1f}" if row["percentage_points"] is not None else "—"
            for row in report["degradation"] if row["selector"] == selector
        ]
        lines.append("| " + " | ".join([selector, *values]) + " |")
    lines.extend(["", f"Listed misses across all selectors and K values: {sum(len(row['case_ids']) for row in report['misses']):,}."])
    return "\n".join(lines) + "\n"


def experiment_markdown(report: dict) -> str:
    lines = ["# Offline agent-routing experiments", "", experiment_overview(report)]
    lines.extend(f"- **{key}** · {axis}" for key, axis in report["axes"].items())
    lines.extend([
        "",
        "Recall counts whether the designated required or preferred agent was present. "
        "New and ambiguous tasks have no designated target before any clarification. "
        "C varies the unranked history prefix while holding the previous user message fixed. "
        "It does not test summarization or whole-history costs.",
        "",
        "## Stratified results",
        "",
        "| Experiment | Level | Selector | K | Group | Value | Recall | Mean bytes |",
        "|---|---|---|---:|---|---|---:|---:|",
    ])
    for row in report["metrics"]:
        mean = row["total_bytes"] / row["trials"]
        lines.append(
            f"| {row['experiment']} | {row['level']} | {row['selector']} | {row['k']} | "
            f"{row['group']} | {row['value']} | {_recall(row)} | {mean:,.1f} |"
        )
    lines.extend([
        "", "## Every miss", "",
        "| Experiment | Level | Selector | K | Position | Case IDs |", "|---|---|---|---:|---|---|",
    ])
    for row in report["misses"]:
        ids = ", ".join(f"`{case_id}`" for case_id in row["case_ids"])
        lines.append(
            f"| {row['experiment']} | {row['level']} | {row['selector']} | "
            f"{row['k']} | {row['position']} | {ids} |"
        )
    return "\n".join(lines) + "\n"
