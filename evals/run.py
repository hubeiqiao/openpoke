"""Command-line entry point for the deterministic roster evaluation."""

import argparse
import json
import subprocess
from pathlib import Path

from .offline import evaluate, markdown

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["offline"])
    parser.parse_args()

    sha = subprocess.check_output(
        ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
    ).strip()
    report = evaluate(sha)
    table = markdown(report)
    results = ROOT / "evals" / "results"
    results.mkdir(exist_ok=True)
    for extension, content in (("json", json.dumps(report, indent=2) + "\n"), ("md", table)):
        path = results / f"offline-{sha}.{extension}"
        path.write_text(content, encoding="utf-8")
        print(f"Wrote {path.relative_to(ROOT)}")
    print()
    print(table, end="")


if __name__ == "__main__":
    main()
