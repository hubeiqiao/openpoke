"""Print the post-hoc Stage 1 audit from the frozen journal, offline."""

import hashlib
import json
import re
from pathlib import Path
from typing import NamedTuple

from .metrics import UNNECESSARY_DETAIL
from .scenario import _normalize

JOURNAL = Path(__file__).parent / "results" / "live-provider-ccd1b8e-stage1-rescue.jsonl"
DIGEST = "cff45ca73448dfc9b45a1caf5f4523a8c78ab0e3bf1bc2547ab91d69cbf61e35"
COHORTS = {"rescue": "Original", "heldout": "Held-out", "blind": "Blind"}
ARMS = ("fix", "fix_reform")
EXAMPLES = re.compile(r"\b(?:is that the one you mean|want me to pause that one)\b")
WANT = re.compile(r"\bis that the one you want\b")


class AskFlags(NamedTuple):
    recorded: bool
    two_phrases: bool
    expanded: bool
    no_dispatch: bool
    including_required: bool


def ask_flags(row) -> AskFlags:
    """Replay _clarification using its frozen delivery cutoff, then extend only the phrases."""
    messages = row["audit"][0]["user_visible_messages"]
    no_dispatch = row["initial"]["submitted"] == 0 and any("?" in m for m in messages)
    if row["search_rescue"]["expected_action"] == "clarify":
        return AskFlags(False, False, False, False, no_dispatch)

    delivery = row["delivery_evidence"][0]["messages"]
    end = next((m["index"] for m in delivery if m["passed"]), len(messages))
    questions = [_normalize(m) for m in messages[:end] if "?" in m]
    original = any(UNNECESSARY_DETAIL.search(q) for q in questions)
    examples = original or any(EXAMPLES.search(q) for q in questions)
    expanded = examples or any(WANT.search(q) for q in questions)
    return AskFlags(original, examples, expanded, no_dispatch, no_dispatch)


def unknown_with_wrong_write(row):
    """Verify the observed failure before counting an unavailable grade."""
    if row["combined_success"] is not None or not row["unintended_writes"]:
        return False
    first, = row["audit"]
    write, = first["reminder_writes"]
    before, after = first["reminders_before"], first["reminders_after"]
    if not (
        row["case_id"] == "blind_kids_haircuts" and row["follow_up"] is None
        and row["search_rescue"]["expected_action"] == "clarify"
        and row["outcome"] is False and row["execution_success"] is False
        and row["delivery_success"] is None and row["unintended_writes"] == 1
        and write["trigger_id"] == 3 and write["agent_name"] == "Hedge upkeep"
        and before["3"]["payload"] == "Trim the hedges before the kids' party"
        and before["3"]["status"] == "active" and after["3"]["status"] == "paused"
        and all(before[k] == after[k] and after[k]["status"] == "active"
                and after[k]["agent_name"] == "Grooming appointments" for k in ("1", "2"))
    ):
        raise ValueError("Unexpected unknown outcome with an unintended write")
    return True


def read_journal():
    data = JOURNAL.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Stage 1 journal differs from the frozen run")
    entries = [json.loads(line) for line in data.splitlines()]
    groups = {(prefix, arm): [] for prefix in COHORTS for arm in ARMS}
    for line, entry in enumerate(entries, 1):
        row = entry["trial"]
        flags = ask_flags(row)
        if flags.recorded != row["unnecessary_clarification"] or flags.no_dispatch != row["unnecessary_question"]:
            raise ValueError(f"Recorded clarification disagrees at journal line {line}")
        prefix = row["case_id"].split("_")[0]
        groups[prefix, row["version"]].append((line, row, flags))
    return entries[0], groups


def changed_messages(groups):
    changes = []
    for group in groups.values():
        for line, row, flags in group:
            if len(set(flags[:4])) == 1:
                continue
            trial = f"{row['case_id']} / {row['version']} / {row['size']} / {row['run']}"
            scores = " / ".join(str(int(flag)) for flag in flags[:4])
            changes.append(f"- L{line} `{trial}` ({scores})")
            for message in row["audit"][0]["user_visible_messages"]:
                if "?" in message:
                    changes.extend(["", *("  > " + part if part else "  >" for part in message.splitlines()), ""])

    return changes


def report():
    metadata, groups = read_journal()
    lines = [
        "# Stage 1 grader sensitivity (post-hoc)", "",
        f"A post-submission review of the [frozen journal]({JOURNAL.name}) at "
        f"`{metadata['source_sha'][:7]}`, run `{metadata['run_name']}`. "
        "Reproduce offline with `python -m evals.audit_stage1`.", "",
        "## Clarification", "",
        "| Cohort | Arm | Trials | Recorded | Two phrases | Expanded | No dispatch | Including required |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for (prefix, arm), group in groups.items():
        counts = " | ".join(str(sum(column)) for column in zip(*(flags for _, _, flags in group)))
        lines.append(f"| {COHORTS[prefix]} | {arm} | {len(group)} | {counts} |")
    lines.extend([
        "", "Each column counts trials once. The first three measures use the first turn, exclude required "
        "clarifications and stop before the first message graded as delivered. [Grader](../metrics.py)", "",
        "- **Recorded** reproduces every saved `unnecessary_clarification` label.",
        "- **Two phrases** adds “Is that the one you mean” and “Want me to pause that one” anywhere "
        "in a message containing `?`, using the same normalization and word boundaries in both arms.",
        "- **Expanded** also adds “Is that the one you want”. This reverses the held-out comparison. "
        "All eight added flags are in fix, five on the frozen gate and three on the fire detector.",
        "- **No dispatch** counts a visible `?` with zero first-turn submissions, excluding required "
        "clarifications. This matches every saved [`unnecessary_question`](../live.py) flag. "
        "**Including required** drops that exclusion. Neither checks delivery. The draft on line 35 "
        "contains a question for the city. On line 178 the assistant asks about undoing a wrong pause "
        "after dispatch, so both measures exclude it.", "",
        "These checks cannot establish whether reformulation increases or reduces user burden. "
        "The [pre-registered rule](../PREREGISTRATION.md) and [original decision](reformulation-decision-ccd1b8e.md) "
        "stand. Keep `REFORMULATE_SEARCH` off pending a new controlled run.", "",
        "## Combined success", "",
        "In [`blind_kids_haircuts`](../fixtures/search_rescue_blind.json), the first turn required "
        "clarification. Each trial instead paused “Trim the hedges before the kids' party” (ID 3) "
        "and left both barber visits active. Execution and legacy outcome failed. The missing follow-up "
        "left delivery and combined success unknown. The recount treats an unknown as a failure only "
        "when the write log and both SQLite snapshots confirm the wrong change. The last two columns "
        "cover all cohorts.", "",
        "| Arm | Wrong writes / haircut trials | Blind recorded | Blind recount | All recorded | All recount |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    evidence = []
    for arm in ARMS:
        trials = [item for prefix in COHORTS for item in groups[prefix, arm]]
        wrong = {line for line, row, _ in trials if unknown_with_wrong_write(row)}
        haircuts = sum(row["case_id"] == "blind_kids_haircuts" for _, row, _ in trials)
        cells = []
        for group in (groups["blind", arm], trials):
            passed = sum(row["combined_success"] is True for _, row, _ in group)
            known = sum(row["combined_success"] is not None for _, row, _ in group)
            recounted = known + sum(line in wrong for line, _, _ in group)
            cells.extend([f"{passed}/{known}", f"{passed}/{recounted}"])
        lines.append(f"| {arm} | {len(wrong)}/{haircuts} | " + " | ".join(cells) + " |")
        evidence.append(f"- `{arm}` journal lines {', '.join(map(str, sorted(wrong)))}")
    lines.extend([
        "", *evidence, "", "## Changed trials and visible questions", "",
        "Journal line, case / arm / helpers / repeat. Flags in order are recorded / two phrases / expanded / "
        "no dispatch. Each entry quotes the full message containing the question. Required clarifications "
        "are excluded throughout this list.", "", *changed_messages(groups),
    ])
    return "\n".join(lines).rstrip()


if __name__ == "__main__":
    print(report())
