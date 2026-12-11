"""Evaluate roster size and target coverage without loading the server or a model."""

import json
import random
from pathlib import Path

from .selectors import Agent, SELECTORS, World, roster_block_bytes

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


def distractor_agents(count: int, exclude: set[str] | None = None) -> list[Agent]:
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
    eligible = [agent for agent in pool if agent["name"] not in excluded]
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


def evaluate(source_sha: str) -> dict:
    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
    rows = []
    for size in ROSTER_SIZES:
        for case in fixtures["cases"]:
            expected = case["expected"]
            target = expected.get("required_agent") or expected.get("preferred_agent")
            anchor = target or case["world"]["agents"][0]["name"]
            for position in positions_for_size(size):
                world = padded_world(case["world"], size, anchor, position)
                for selector_name, select in SELECTORS.items():
                    for k in K_VALUES:
                        names = select(world, case["request"], [], k, MAX_BYTES)
                        rows.append({
                            "case_id": case["case_id"],
                            "task_type": case["task_type"],
                            "roster_size": size,
                            "position": position,
                            "selector": selector_name,
                            "k": k,
                            "candidate_count": len(names),
                            "roster_block_bytes": roster_block_bytes(names),
                            "target_agent": target,
                            "candidate_recall": target in names if target is not None else None,
                        })

    return {
        "source_sha": source_sha,
        "fixture_version": fixtures["version"],
        "seed": SEED,
        "roster_sizes": ROSTER_SIZES,
        "k_values": K_VALUES,
        "max_bytes": MAX_BYTES,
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
        "rows": rows,
    }


def markdown(report: dict) -> str:
    rows = report["rows"]
    lines = [
        "# Offline roster baseline",
        "",
        f"Source `{report['source_sha']}`, fixture version {report['fixture_version']}, "
        f"seed {report['seed']}.",
        "",
        "Each cell shows mean roster bytes and candidate recall. Recall counts target inclusion "
        "among required- and preferred-reuse trials. The full-roster baseline ignores K and "
        f"the byte budget. The newest-agents baseline has a {report['max_bytes']:,}-byte budget.",
        "",
        "| Agents | Full K=4 | Full K=8 | Full K=16 | Newest K=4 | Newest K=8 | Newest K=16 |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for size in report["roster_sizes"]:
        cells = [f"{size:,}"]
        for selector in SELECTORS:
            for k in report["k_values"]:
                runs = [
                    row for row in rows
                    if (row["roster_size"], row["selector"], row["k"]) == (size, selector, k)
                ]
                mean_bytes = sum(row["roster_block_bytes"] for row in runs) / len(runs)
                recall = [row["candidate_recall"] for row in runs if row["candidate_recall"] is not None]
                cells.append(f"{mean_bytes:,.1f} B / {sum(recall)}/{len(recall)}")
        lines.append("| " + " | ".join(cells) + " |")

    lines.extend([
        "",
        "## Size probes",
        "",
        "The probes use an all-distractor roster for realistic names and the plan's helper series "
        "for comparison. Byte counts include the two newlines inside the roster tags.",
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
