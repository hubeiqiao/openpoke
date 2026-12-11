"""Evaluate roster size and target coverage without loading the server or a model."""

import json
import random
from collections import defaultdict
from pathlib import Path

from .selectors import Agent, SELECTORS, World, measure_selection, roster_block_bytes

FIXTURES = Path(__file__).parent / "fixtures" / "cases.json"
SEED = 41827
ROSTER_SIZES = (2, 10, 50, 200, 500, 2000)
K_VALUES = (4, 8, 16)
MAX_BYTES = 2048
POSITIONS = ("first", "middle", "last")

PEOPLE = (
    "Alice", "Amira", "Benoît", "Chen", "Daniel", "Elena", "Fatima", "Gabriel",
    "Hana", "Iris", "Javier", "Jordan", "Kai", "Leila", "Marcus", "Maya",
    "Nadia", "Noah", "Olivia", "Priya", "Rafael", "Sam", "Sofia", "Yusuf",
)
TOPICS = (
    "lunch", "the ferry schedule", "paint samples", "library hours", "membership renewal",
    "bike repairs", "a school fundraiser", "the book club", "recipe swaps", "museum tickets",
    "garden supplies", "the choir rehearsal", "a spare monitor", "the carpool",
    "the weekend hike", "pottery lessons", "a winter coat", "office plants", "a camping stove",
    "a community cleanup", "the team offsite", "a wedding invitation", "bike parking",
    "the volunteer fair", "the neighborhood newsletter", "the pool schedule", "the film festival",
    "a coffee subscription", "the board meeting", "a cooking class", "the yard sale",
    "the train reservation",
)
TASKS = (
    ("Email {person} about {topic}", "Draft an email to {person} to ask about {topic}."),
    ("Follow up with {person} on {topic}", "Check with {person} for an update on {topic}."),
    ("Plan {topic} with {person}", "Work out the details of {topic} with {person}."),
)
PROJECTS = (
    ("Q3 budget review", "Pull together the latest Q3 expense figures for review."),
    ("Ottawa lease", "Collect maintenance and move-in notes for the Ottawa lease."),
    ("Friday grocery list", "Organize the ingredients for Friday dinner by aisle."),
    ("Winter tire swap", "Find local garages with weekend tire appointments."),
)


def distractor_agents(count: int, exclude: set[str] | None = None, *, accept=None) -> list[Agent]:
    """Return a prefix of a seeded pool of realistic, uniquely named agents."""
    excluded = exclude or set()
    pool = [
        {
            "name": name.format(person=person, topic=topic),
            "first_instruction": instruction.format(person=person, topic=topic),
        }
        for person in PEOPLE
        for topic in TOPICS
        for name, instruction in TASKS
    ]
    pool.extend({"name": name, "first_instruction": instruction} for name, instruction in PROJECTS)
    random.Random(SEED).shuffle(pool)
    eligible = [agent for agent in pool if agent["name"] not in excluded and (accept is None or accept(agent))]
    if not 0 <= count <= len(eligible):
        raise ValueError(f"Requested {count} distractors from a pool of {len(eligible)}")
    return eligible[:count]


def padded_world(world: World, roster_size: int, anchor: str, position: str) -> World:
    """Place the anchor at a known index while retaining all fixture agents and reminders."""
    originals = world["agents"]
    anchor_agent = next(agent for agent in originals if agent["name"] == anchor)
    other_agents = [agent for agent in originals if agent["name"] != anchor]
    padding = distractor_agents(roster_size - len(originals), {agent["name"] for agent in originals})
    agents = other_agents + padding
    index = {"first": 0, "middle": (roster_size - 1) // 2, "last": roster_size - 1}[position]
    agents.insert(index, anchor_agent)
    return {"agents": agents, "reminders": world["reminders"]}


def positions_for_size(size: int) -> tuple[str, ...]:
    """Use two distinct placements when a roster has no middle slot."""
    return ("first", "last") if size == 2 else POSITIONS


def _metrics(rows: list[dict]) -> dict:
    judged = [row for row in rows if row["hit"] is not None]
    total_bytes = sum(row["bytes"] for row in rows)
    return {
        "trials": len(rows),
        "total_bytes": total_bytes,
        "mean_bytes": round(total_bytes / len(rows), 3),
        "hits": sum(row["hit"] for row in judged),
        "targets": len(judged),
    }


def evaluate(source_sha: str, selectors: tuple[str, ...] = tuple(SELECTORS)) -> dict:
    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
    groups = defaultdict(list)
    case_groups = defaultdict(list)
    for size in ROSTER_SIZES:
        for case in fixtures["cases"]:
            expected = case["expected"]
            target = expected.get("required_agent") or expected.get("preferred_agent")
            anchor = target or case["world"]["agents"][0]["name"]
            for position in positions_for_size(size):
                world = padded_world(case["world"], size, anchor, position)
                for selector in selectors:
                    for k in K_VALUES:
                        names, size_bytes = measure_selection(selector, world, case["request"], k, MAX_BYTES)
                        row = {
                            "position": position,
                            "bytes": size_bytes,
                            "hit": target in names if target is not None else None,
                        }
                        groups[size, selector, k, case["task_type"]].append(row)
                        case_groups[size, selector, k, case["case_id"], case["task_type"]].append(row)

    return {
        "source_sha": source_sha,
        "fixture_version": fixtures["version"],
        "seed": SEED,
        "roster_sizes": ROSTER_SIZES,
        "k_values": K_VALUES,
        "max_bytes": MAX_BYTES,
        "selectors": selectors,
        "position_trials": {size: positions_for_size(size) for size in ROSTER_SIZES},
        "size_probes": [
            {
                "roster_size": size,
                "realistic_bytes": roster_block_bytes(
                    [agent["name"] for agent in distractor_agents(size)]
                ),
                "helper_bytes": roster_block_bytes([f"helper-{i:03d}" for i in range(size)]),
            }
            for size in (2, 10, 40, 500, 2000)
        ],
        "by_type": [
            {"size": size, "selector": selector, "k": k, "task_type": task_type, **_metrics(rows)}
            for (size, selector, k, task_type), rows in groups.items()
        ],
        "by_case": [
            {
                "size": size, "selector": selector, "k": k, "case_id": case_id,
                "task_type": task_type, **_metrics(rows),
                "missed_positions": [row["position"] for row in rows if row["hit"] is False],
            }
            for (size, selector, k, case_id, task_type), rows in case_groups.items()
        ],
    }


def markdown(report: dict) -> str:
    selectors = report["selectors"]
    types = ("required_reuse", "preferred_reuse", "new_task", "ambiguous")
    groups = {
        (row["size"], row["selector"], row["k"], row["task_type"]): row
        for row in report["by_type"]
    }
    lines = [
        "# Offline agent routing",
        "",
        f"Base commit `{report['source_sha']}`, fixture version {report['fixture_version']}, "
        f"seed {report['seed']}.",
        "",
        "Each cell shows mean roster bytes and candidate recall as required / preferred. "
        "New and ambiguous cases contribute to byte means. They have no designated recall target. "
        "Bytes cover the contents of the roster tags. K=16 is an offline comparison point. "
        "Production selects at most eight agents.",
        "",
        "| Agents | K | " + " | ".join(selectors) + " |",
        "|---:|---:|" + "---:|" * len(selectors),
    ]
    two_agent_means = {}
    for size in report["roster_sizes"]:
        for k in report["k_values"]:
            cells = [f"{size:,}", str(k)]
            for selector in selectors:
                rows = [groups[size, selector, k, task_type] for task_type in types]
                mean = sum(row["total_bytes"] for row in rows) / sum(
                    row["trials"] for row in rows
                )
                if size == 2 and k == 8:
                    two_agent_means[selector] = mean
                recalls = " / ".join(f"{row['hits']}/{row['targets']}" for row in rows[:2])
                cells.append(f"{mean:,.1f} B · {recalls}")
            lines.append("| " + " | ".join(cells) + " |")

    if "upstream_full" in two_agent_means:
        baseline = two_agent_means["upstream_full"]
        lines.extend([
            "",
            "## Two-agent overhead at K=8",
            "",
            "| Selector | Mean extra roster bytes vs. upstream |",
            "|---|---:|",
        ])
        lines.extend(
            f"| `{selector}` | {mean - baseline:+,.1f} B |"
            for selector, mean in two_agent_means.items()
            if selector != "upstream_full"
        )

    misses = defaultdict(list)
    for row in report["by_case"]:
        if row["selector"] == "evidence_first" and row["missed_positions"]:
            positions = ", ".join(row["missed_positions"])
            misses[row["case_id"]].append(f"{row['size']:,} agents, K={row['k']} ({positions})")
    lines.extend(["", "## Evidence-first misses", ""])
    if misses:
        lines.extend(f"- `{case_id}` · " + " · ".join(items) for case_id, items in misses.items())
    else:
        lines.append("All required and preferred targets were present across the tested trials.")

    lines.extend([
        "",
        "The JSON contains byte counts and recall for each task type, plus per-case summaries and missed positions.",
        "",
        "## Upstream size probes",
        "",
        "| Agents | Realistic names | Helper names |",
        "|---:|---:|---:|",
    ])
    for probe in report["size_probes"]:
        lines.append(
            f"| {probe['roster_size']:,} | {probe['realistic_bytes']:,} B | "
            f"{probe['helper_bytes']:,} B |"
        )
    return "\n".join(lines) + "\n"


def result_json(report: dict) -> str:
    """Keep each aggregate and per-case record on a single readable line."""
    sections = []
    for key, value in report.items():
        if isinstance(value, list) and key in {"by_type", "by_case", "metrics", "misses", "cases", "trials"}:
            records = ",\n".join(f"    {json.dumps(row, ensure_ascii=False)}" for row in value)
            sections.append(f'  "{key}": [\n{records}\n  ]')
        else:
            sections.append(f'  "{key}": {json.dumps(value, ensure_ascii=False)}')
    return "{\n" + ",\n".join(sections) + "\n}\n"
