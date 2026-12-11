"""Isolated trial workers and an append-only, resumable results journal."""

import asyncio
import fcntl
import hashlib
import json
import multiprocessing
import os
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from .offline import FIXTURES
from .sandbox import ROOT, load_version
from .search_rescue import is_rescue


def case_fingerprint(case):
    payload = json.dumps(case, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def source_fingerprint():
    """Hash source and prompts as read from the working tree, including dirty edits."""
    paths = set(ROOT.glob("evals/*.py"))
    for folder in ("agents", "services", "openrouter_client", "utils"):
        paths.update(
            path for path in (ROOT / "server" / folder).rglob("*")
            if path.is_file() and path.suffix in {".py", ".md"}
        )
    paths.update(path for path in (ROOT / "server").glob("*.py"))
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.relative_to(ROOT).as_posix().encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


@dataclass(frozen=True)
class TrialSpec:
    case: dict
    version: str
    size: int
    run: int
    position: str

    @property
    def key(self):
        return self.case["case_id"], self.version, self.size, self.run


def _trial_key(row):
    return row["case_id"], row["version"], row["size"], row["run"]


class SpendLimitReached(RuntimeError):
    def __init__(self, message, rows):
        super().__init__(message)
        self.rows = rows


class SpendCap:
    """Account for paid journal rows and reserve the cost of outstanding trials."""

    def __init__(self, limit, price, reservations):
        self.limit = Decimal(str(limit))
        self.rates = Decimal(str(price.input_per_million)), Decimal(str(price.output_per_million))
        self.reservations = {version: Decimal(str(value)) for version, value in reservations.items()}
        self.spent = Decimal(0)
        self.unmetered_calls = 0
        self.stop_reason = None

    @property
    def computed_usd(self):
        return float(self.spent)

    def record(self, row, *, same_model=True):
        for call in row["calls"]:
            if same_model:
                tokens = (call.get("prompt_tokens"), call.get("completion_tokens"))
                if all(isinstance(token, (int, float)) and not isinstance(token, bool)
                       and Decimal(str(token)).is_finite() and token >= 0 for token in tokens):
                    self.spent += sum(Decimal(str(token)) * rate for token, rate in zip(tokens, self.rates)) / 1_000_000
                    continue
            else:
                cost = call.get("computed_cost")
                if isinstance(cost, (int, float)) and Decimal(str(cost)).is_finite() and cost >= 0:
                    self.spent += Decimal(str(cost))
                    continue
            self.unmetered_calls += 1

    def allow(self, spec, inflight=()):
        if self.stop_reason:
            return False
        reserved = sum(self.reservations[trial.version] for trial in inflight)
        proposed = self.reservations[spec.version]
        if self.unmetered_calls:
            self.stop_reason = "Stopped because some completed provider calls have no computed cost."
        elif self.spent + reserved + proposed > self.limit:
            self.stop_reason = (
                f"Spend cap ${self.limit:.6f} would be exceeded before {spec.version}/{spec.case['case_id']} "
                f"(computed cost ${self.spent:.6f}, in-flight reservations ${reserved:.6f}, next trial ${proposed:.6f})."
            )
        return self.stop_reason is None

    def failure(self):
        if self.unmetered_calls:
            return f"Provider usage was unavailable for {self.unmetered_calls} calls. Computed cost so far ${self.spent:.6f}."
        if self.spent > self.limit:
            return f"Computed cost ${self.spent:.6f} exceeded the ${self.limit:.6f} spend cap."
        return self.stop_reason


@contextmanager
def _journal(path, source_sha, model, dry_run, source_hash=None, spend=None):
    """Lock one journal and discard an interrupted final, unterminated record."""
    if path is None:
        yield {}, lambda row, case_hash: None
        return

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    source_hash = source_hash or source_fingerprint()
    scope = (source_sha, source_hash, model, dry_run)
    with path.open("a+b") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError(f"Another evaluation is writing {path}") from None

        rows = {}
        stream.seek(0)
        while True:
            start = stream.tell()
            line = stream.readline()
            if not line:
                break
            if not line.endswith(b"\n"):
                stream.truncate(start)
                stream.seek(0, os.SEEK_END)
                os.fsync(stream.fileno())
                break
            entry = json.loads(line)
            if spend is not None and entry["dry_run"] is False:
                spend.record(entry["trial"], same_model=entry["model"] == model)
            if (entry["source_sha"], entry.get("source_fingerprint"), entry["model"], entry["dry_run"]) == scope:
                row = entry["trial"]
                rows[_trial_key(row), entry.get("case_fingerprint")] = row

        def append(row, case_hash):
            record = {
                "source_sha": source_sha, "source_fingerprint": source_hash, "case_fingerprint": case_hash,
                "model": model, "dry_run": dry_run, "trial": row,
            }
            stream.write((json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())

        yield rows, append


async def _execute(lab, spec, api_key, price):
    # Import locally so the single-trial runtime remains usable independently.
    from .live import run_case

    return await run_case(
        lab, spec.case, spec.size, spec.run, position=spec.position,
        dry_run=api_key is None, price=price,
    )


def _isolated_trial(spec, model, api_key, price, directory):
    # Each process owns its imports, socket guard, event loop and filesystem.
    with TemporaryDirectory(prefix=f"{spec.version}-", dir=directory) as temporary:
        with load_version(spec.version, Path(temporary), model, api_key) as lab:
            return asyncio.run(_execute(lab, spec, api_key, price))


async def _parallel_trials(pending, jobs, model, api_key, price, directory, finish, spend):
    loop = asyncio.get_running_loop()
    queue = iter(pending)
    futures = {}
    with ProcessPoolExecutor(max_workers=jobs, mp_context=multiprocessing.get_context("spawn")) as pool:
        def submit_next():
            spec = next(queue, None)
            if spec is not None and (spend is None or spend.allow(spec, futures.values())):
                future = loop.run_in_executor(pool, _isolated_trial, spec, model, api_key, price, directory)
                futures[future] = spec

        for _ in range(min(jobs, len(pending))):
            submit_next()
        error = None
        while futures:
            done, _ = await asyncio.wait(futures, return_when=asyncio.FIRST_COMPLETED)
            for future in done:
                spec = futures.pop(future)
                try:
                    row = future.result()
                except Exception as exc:
                    error = error or exc
                else:
                    finish(spec, row)
            if error is None:
                for _ in done:
                    submit_next()
        if error is not None:
            raise error


async def _sequential_trials(pending, versions, model, api_key, price, directory, finish, spend):
    for version in versions:
        specs = [spec for spec in pending if spec.version == version]
        if specs:
            with load_version(version, Path(directory) / version, model, api_key) as lab:
                for spec in specs:
                    if spend is not None and not spend.allow(spec):
                        return
                    finish(spec, await _execute(lab, spec, api_key, price))


def _reprice(row, price):
    # Resume reuses the original metered tokens at the caller's current rates.
    for call in row["calls"]:
        prompt = call["prompt_tokens"]
        completion = call["completion_tokens"]
        call["computed_cost"] = price.cost(prompt, completion) if price and prompt is not None and completion is not None else None


async def run_matrix(
    cases, versions, sizes, runs, model, *, api_key=None, price=None, jobs=1,
    journal=None, source_sha=None, source_hash=None, progress=None, spend=None,
):
    """Grade trials, journal completions, and return rows in requested matrix order."""
    if jobs < 1:
        raise ValueError("jobs must be positive")
    if journal is not None and not source_sha:
        raise ValueError("A journal requires a source SHA")
    original_cases = json.loads(FIXTURES.read_text(encoding="utf-8"))["cases"]
    positions = {case["case_id"]: ("first", "last")[index % 2] for index, case in enumerate(original_cases)}
    specs = [
        TrialSpec(case, version, size, run, "first" if is_rescue(case) else positions.get(case["case_id"], "first"))
        for version in versions for case in cases for size in sizes for run in range(1, runs + 1)
    ]

    completed = {}
    case_hashes = {case["case_id"]: case_fingerprint(case) for case in cases}
    with _journal(journal, source_sha, model, api_key is None, source_hash, spend) as (saved, append):
        def record(spec, row, status):
            completed[spec.key] = row
            if progress:
                progress(
                    f"[{len(completed)}/{len(specs)}] {status} · {spec.version} · "
                    f"{spec.key[0]} · {spec.size} agents · run {spec.run}"
                )

        pending = []
        for spec in specs:
            cached = saved.get((spec.key, case_hashes[spec.case["case_id"]]))
            if cached is None or cached["position"] != spec.position:
                pending.append(spec)
            else:
                _reprice(cached, price)
                record(spec, cached, "resumed")

        def finish(spec, row):
            append(row, case_hashes[spec.case["case_id"]])
            if spend is not None:
                spend.record(row)
            record(spec, row, "finished")

        if pending:
            with TemporaryDirectory(prefix="openpoke-eval-") as directory:
                if jobs == 1:
                    await _sequential_trials(pending, versions, model, api_key, price, directory, finish, spend)
                else:
                    await _parallel_trials(pending, jobs, model, api_key, price, directory, finish, spend)
    if spend is not None and (failure := spend.failure()):
        raise SpendLimitReached(failure, [completed[spec.key] for spec in specs if spec.key in completed])
    return [completed[spec.key] for spec in specs]
