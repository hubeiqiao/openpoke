import asyncio
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Barrier

import pytest

from evals import trials
from evals.live import Price
from evals.offline import FIXTURES
from evals.run import main


def cases():
    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))["cases"]
    return fixtures[:3]


def paid_row(spec, tokens=6):
    return {
        "case_id": spec.case["case_id"], "version": spec.version, "size": spec.size,
        "run": spec.run, "position": spec.position,
        "calls": [{"prompt_tokens": tokens, "completion_tokens": 0, "computed_cost": None}],
    }


def test_spend_cap_charges_resumed_rows_before_submitting_a_fake_provider_trial(tmp_path, monkeypatch, capsys):
    from evals.trials import SpendCap, SpendLimitReached

    calls = []

    @contextmanager
    def fake_lab(*args):
        yield None

    async def fake_paid_call(lab, spec, key, price):
        calls.append(spec.key)
        return paid_row(spec)

    monkeypatch.setattr(trials, "load_version", fake_lab)
    monkeypatch.setattr(trials, "_execute", fake_paid_call)
    path = tmp_path / "run.jsonl"
    price = Price(1_000_000, 0)

    def run(limit):
        spend = SpendCap(limit, price, {"fix": 7})
        return asyncio.run(trials.run_matrix(
            cases(), ("fix",), (10,), 1, "fixture-model", api_key="fake-provider", price=price,
            journal=path, source_sha="fixture-source", spend=spend,
        ))

    with pytest.raises(SpendLimitReached, match="computed cost"):
        run(12)
    assert len(calls) == 1 and len(path.read_text().splitlines()) == 1
    with pytest.raises(SpendLimitReached, match="6"):
        run(12)
    assert len(calls) == 1
    assert len(run(20)) == 3
    assert len(calls) == 3 and len(path.read_text().splitlines()) == 3


def test_parallel_spend_cap_reserves_in_flight_trials_and_journals_their_results(tmp_path, monkeypatch):
    from evals.trials import SpendCap, SpendLimitReached

    barrier = Barrier(2, timeout=3)

    def fake_provider(spec, model, key, price, directory):
        barrier.wait()
        return paid_row(spec)

    monkeypatch.setattr(trials, "_isolated_trial", fake_provider)
    monkeypatch.setattr(trials, "ProcessPoolExecutor", lambda max_workers, **kwargs: ThreadPoolExecutor(max_workers=max_workers))
    price = Price(1_000_000, 0)
    path = tmp_path / "parallel.jsonl"
    spend = SpendCap(15, price, {"fix": 7})
    with pytest.raises(SpendLimitReached) as stopped:
        asyncio.run(trials.run_matrix(
            cases(), ("fix",), (10,), 1, "fixture-model", api_key="fake-provider", price=price,
            jobs=3, journal=path, source_sha="fixture-source", spend=spend,
        ))
    assert len(stopped.value.rows) == len(path.read_text().splitlines()) == 2
    assert spend.computed_usd == 12


def test_command_keeps_partial_reports_and_reports_the_fake_provider_stop(tmp_path, monkeypatch, capsys):
    real_load = trials.load_version
    paid = []

    async def fake_provider(**kwargs):
        paid.append(True)
        return {"choices": [{"message": {"content": "I can check that."}}],
                "usage": {"prompt_tokens": 50_000, "completion_tokens": 0, "cost": 0}}

    @contextmanager
    def fake_lab(version, target, model, api_key=None):
        with real_load(version, target, model) as lab:
            if api_key:
                lab.client = fake_provider
            yield lab

    monkeypatch.setattr(trials, "load_version", fake_lab)
    monkeypatch.setenv("OPENROUTER_API_KEY", "fake-provider")
    path = tmp_path / "cli.jsonl"
    monkeypatch.setattr(sys, "argv", [
        "evals.run", "live", "--model", "fake-model", "--versions", "fix", "--sizes", "10",
        "--cases", "pause_sump_pump", "new_bike_tuneup", "--journal", str(path),
        "--input-price-per-million", "1", "--output-price-per-million", "0", "--max-cost", "0.06",
    ])
    with pytest.raises(SystemExit) as error:
        main()
    assert error.value.code == 1
    assert len(paid) == 1 and len(path.read_text().splitlines()) == 1
    [report] = tmp_path.glob("*.json")
    metadata = json.loads(report.read_text())["spend"]
    assert metadata["computed_usd"] == pytest.approx(0.05)
    assert metadata["per_version"]["fix"]["mean_usd_per_trial"] > 0
    assert "computed cost" in capsys.readouterr().err.lower()
