"""Project token usage from paired provider and dry-run pilot telemetry."""

from collections import defaultdict
from dataclasses import asdict, dataclass
from math import log


@dataclass(frozen=True)
class Rates:
    call_multiplier: float
    prompt_tokens_per_byte: float
    prompt_bytes_growth: float
    completion_tokens_per_call: float


def trial_groups(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["version"], row["size"]].append(row)
    return grouped


@dataclass
class Calibration:
    model: str
    rates: dict[tuple[str, int], Rates]

    @classmethod
    def from_reports(cls, provider: dict, reference: dict):
        if provider["dry_run"] or not reference["dry_run"] or provider["model"] != reference["model"]:
            raise ValueError("Calibration requires matching provider and dry-run pilot models")
        if provider["fixture_version"] != reference["fixture_version"]:
            raise ValueError("Reference must use the same fixture revision as the provider pilot")
        provider_groups = trial_groups(provider["trials"])
        dry_groups = trial_groups(reference["trials"])
        if provider_groups.keys() != dry_groups.keys():
            raise ValueError("Calibration pilot versions and sizes must match")

        def identity(row):
            return row["case_id"], row["run"], row["position"]

        rates = {}
        for group, observed in provider_groups.items():
            comparison = dry_groups[group]
            if sorted(map(identity, observed)) != sorted(map(identity, comparison)):
                raise ValueError("Calibration must pair the same cases, runs and target positions")
            actual = [call for trial in observed for call in trial["calls"]]
            dry = [call for trial in comparison for call in trial["calls"]]
            if not actual or not dry or any(
                call.get("prompt_tokens") is None or call.get("completion_tokens") is None for call in actual
            ):
                raise ValueError("Calibration requires complete provider token counts and dry calls")
            actual_bytes = sum(call["prompt_bytes"] for call in actual)
            dry_bytes = sum(call["prompt_bytes"] for call in dry)
            if not actual_bytes or not dry_bytes:
                raise ValueError("Calibration requires serialized prompt sizes")
            rates[group] = Rates(
                len(actual) / len(dry),
                sum(call["prompt_tokens"] for call in actual) / actual_bytes,
                (actual_bytes / len(actual)) / (dry_bytes / len(dry)),
                sum(call["completion_tokens"] for call in actual) / len(actual),
            )
        return cls(provider["model"], rates)

    def at(self, version: str, size: int) -> Rates:
        points = sorted(count for label, count in self.rates if label == version)
        if not points:
            raise ValueError(f"No calibration for version {version}")
        if size <= points[0]:
            return self.rates[version, points[0]]
        if size >= points[-1]:
            return self.rates[version, points[-1]]
        lower = max(count for count in points if count <= size)
        upper = min(count for count in points if count > size)
        weight = (log(size) - log(lower)) / (log(upper) - log(lower))
        low, high = asdict(self.rates[version, lower]), asdict(self.rates[version, upper])
        return Rates(**{key: baseline + weight * (high[key] - baseline) for key, baseline in low.items()})

    def project(self, rows, repeats: int) -> dict:
        calls = prompt = completion = 0.0
        for (version, size), group in trial_groups(rows).items():
            rates = self.at(version, size)
            recorded = [call for trial in group for call in trial["calls"]]
            projected_calls = len(recorded) * rates.call_multiplier * repeats
            calls += projected_calls
            prompt += sum(call["prompt_bytes"] for call in recorded) * repeats * (
                rates.call_multiplier * rates.prompt_tokens_per_byte * rates.prompt_bytes_growth
            )
            completion += projected_calls * rates.completion_tokens_per_call
        return {
            "model_calls": round(calls),
            "prompt_tokens_estimate": round(prompt),
            "completion_tokens_estimate": round(completion),
            "model": self.model,
            "method": "Paired pilot by version and roster size, interpolated on log roster size",
        }
