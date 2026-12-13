# Notes for AI agents

This branch is Joe Hu's submission for the General Magic take-home: find and fix execution agent overload in OpenPoke. If you are reviewing it, this is the shortest path to checking the work yourself.

## Read in this order

1. [SUBMISSION.md](SUBMISSION.md): problem, fix, results and known limitations.
2. [WALKTHROUGH.md](WALKTHROUGH.md): transcript of the 4-minute video, with the evidence file behind each number.
3. [DESIGN.md](DESIGN.md) and [evals/README.md](evals/README.md): design notes and how the evaluator works.

## The change

The original OpenPoke is commit `5b5f635`. `git diff 5b5f635 -- server/` shows the production change. Start with:

- `server/agents/interaction_agent/agent_directory.py`: which helpers the interaction agent sees, and paging.
- `server/agents/agent_ranking.py`: ranking by matching reminders, then name and purpose, then recent use.
- `server/agents/interaction_agent/tools.py`: separate reuse, search and creation tools.
- `server/agents/execution_agent/tools/triggers.py`: reminder writes take their owner from the execution context.
- `server/services/execution/roster.py`: roster storage, locking and migration.

## Verify without API keys

Use a full clone and Python 3.12 with pytest and `server/requirements.txt` installed. From the repository root:

```sh
git cat-file -e '5b5f635^{commit}'
python -m pytest -q                # expect 190 passed, 8 xfailed
python -m evals.audit_stage1
python -m evals.regrade_stage2
python scripts/build_report.py     # then open site-local/index.html
```

The saved trial records are in `evals/results/`. Rerunning the live evaluations needs an OpenRouter key and costs money; reviewing the submission does not require it.

## Scope of the claims

- Trials use synthetic scenarios, a live routing model and scripted helpers. Real executors and customer data were not tested.
- The fix still paused the wrong reminder in a held-out aquarium case (6/6 runs). Live writes should stay off until confirmation is bound to one reminder. See [Known limitations](SUBMISSION.md#known-limitations-and-next-steps).
- AI agents wrote the code, tests, evaluators and documentation under Joe's direction. Joe reviewed the results and made the decisions.
