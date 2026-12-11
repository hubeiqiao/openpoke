"""Probe the opt-in reminder guard through the real execution tool and SQLite."""

import argparse
import asyncio
import json
import subprocess
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory

from .sandbox import ROOT, load_version, reminder_writes, seed_world
from .search_rescue import BLIND_FIXTURES, FIXTURES, HELDOUT_FIXTURES


async def audit_cases():
    rows = []
    for fixture in (FIXTURES, HELDOUT_FIXTURES, BLIND_FIXTURES):
        cases = json.loads(fixture.read_text(encoding="utf-8"))["cases"]
        for case in cases:
            if case["expected"]["action"] != "reuse":
                continue
            outcomes = {"correct_allowed": 0, "correct_blocked": 0, "wrong_allowed": 0, "wrong_blocked": 0}
            wrong_allowed = []
            [change] = case["expected"]["trigger_changes"]
            with TemporaryDirectory(prefix="openpoke-guard-audit-") as directory:
                with load_version("fix_reform_guard", Path(directory), "scripted") as lab:
                    execution = import_module("server.agents.execution_agent.runtime")
                    for reminder in case["world"]["reminders"]:
                        seed_world(lab, case["world"])
                        runtime = execution.ExecutionAgentRuntime(reminder["owner"], reminder_request=case["request"])
                        allowed, response = await runtime._execute_tool("updateTrigger", {
                            "trigger_id": reminder["id"], "status": change["status"],
                        })
                        writes = reminder_writes(lab)
                        if allowed:
                            if [row["trigger_id"] for row in writes] != [reminder["id"]]:
                                raise RuntimeError(f"{case['case_id']} tool success did not match the write log")
                        elif writes or "confirm with the user" not in response.get("error", "").lower():
                            raise RuntimeError(f"{case['case_id']} returned an unexpected tool result: {response!r}")
                        correct = reminder["id"] == change["id"]
                        key = f"{'correct' if correct else 'wrong'}_{'allowed' if allowed else 'blocked'}"
                        outcomes[key] += 1
                        if allowed and not correct:
                            wrong_allowed.append(reminder["payload"])
            rows.append({"case": case["case_id"], **outcomes, "wrong_reminders_allowed": wrong_allowed})
    return rows


def markdown(rows, sha):
    columns = ("correct_allowed", "correct_blocked", "wrong_allowed", "wrong_blocked")
    lines = [
        "# Reminder overlap guard audit", "",
        f"Checkout `{sha}`. Each probe starts with the original SQLite fixture and calls `updateTrigger` "
        "with the candidate's real owner and the original user wording.", "",
        "| Case | Correct allowed | Correct blocked | Wrong allowed | Wrong blocked |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append("| " + " | ".join([row["case"], *(str(row[key]) for key in columns)]) + " |")
    lines.append("| " + " | ".join(["Total", *(str(sum(row[key] for row in rows)) for key in columns)]) + " |")
    lines.extend(["", "## Wrong reminders accepted", ""])
    lines.extend(
        f"- `{row['case']}` · " + " / ".join(row["wrong_reminders_allowed"])
        for row in rows if row["wrong_reminders_allowed"]
    )
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail on a blocked target or accepted decoy")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "evals" / "results")
    args = parser.parse_args(argv)
    sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    rows = asyncio.run(audit_cases())
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output = args.output_dir / f"guard-audit-{sha}.md"
    output.write_text(markdown(rows, sha), encoding="utf-8")
    print(f"Wrote {output}")
    return int(args.check and any(row["correct_blocked"] or row["wrong_allowed"] for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
