"""Generate sample trade-level correlation sensitivity data.

Output:
  data/sample_correlation_trades.csv

The trade-level Corr01 values are based on the pair-level dataset, but are
intentionally not exact matches. Stressed values use wider, more random factors
than the pair-level sample.
"""

from __future__ import annotations

import csv
import random
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data" / "sample_correlation_pairs.csv"
OUTPUT = ROOT / "data" / "sample_correlation_trades.csv"
MATURITIES = ["3M", "6M", "12M", "2Y", ">2Y"]
NORMAL_NOTIONAL_RANGE = (-25_000_000, -300_000)
TOTAL_TRADE_COUNT = 3_000
SPECIAL_NOTIONAL = 100
SPECIAL_TRADE_COUNT = 5
NORMAL_TRADE_COUNT = TOTAL_TRADE_COUNT - SPECIAL_TRADE_COUNT
MICRO_CORR01_REFERENCE_NOTIONAL = 1_000_000


def random_notional(rng: random.Random) -> int:
    return int(round(rng.randint(*NORMAL_NOTIONAL_RANGE) / 1_000) * 1_000)


def trade_factor(rng: random.Random, special: bool = False) -> float:
    if special:
        return rng.uniform(0.4, 18.0)

    r = rng.random()
    if r < 0.70:
        return rng.uniform(0.8, 12.0)
    if r < 0.90:
        return rng.uniform(12.0, 28.0)
    return rng.uniform(0.2, 0.8)


def split_corr01_by_notional(
    rng: random.Random, value: int, notionals: list[int]
) -> list[int]:
    weights = [abs(notional) * rng.uniform(0.75, 1.25) for notional in notionals]
    weight_total = sum(weights)
    values = [int(round(value * weight / weight_total / 10) * 10) for weight in weights]
    values[weights.index(max(weights))] += value - sum(values)
    return values


def nearby_pair_corr01(rng: random.Random, value: int) -> int:
    return int(round(value * rng.uniform(0.96, 1.04) / 10) * 10)


def read_pair_rows() -> list[dict[str, str]]:
    with INPUT.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_trade_row(
    rng: random.Random,
    pair: str,
    notional: int,
    corr01_by_maturity: dict[str, int],
    trade_id: int,
    special: bool = False,
) -> dict[str, object]:
    row: dict[str, object] = {
        "TradeID": trade_id,
        "TradeName": f"{'Micro' if special else 'TRD'}-{trade_id:04d}-{pair.replace('/', '-')}",
        "Pairs": pair,
        "Notional": notional,
    }

    corr01_total = 0
    corr01_down_30_total = 0
    for maturity in MATURITIES:
        corr01 = corr01_by_maturity[maturity]
        corr01_down_30 = int(round(corr01 * trade_factor(rng, special) / 10) * 10)

        corr01_total += corr01
        corr01_down_30_total += corr01_down_30
        row[f"Corr01_{maturity}"] = corr01
        row[f"Corr01_-30_{maturity}"] = corr01_down_30

    row["Corr01"] = corr01_total
    row["Corr01_-30"] = corr01_down_30_total
    return row


def build_normal_trade_rows(
    rng: random.Random,
    source_row: dict[str, str],
    trade_count: int,
    starting_trade_id: int,
) -> list[dict[str, object]]:
    notionals = [random_notional(rng) for _ in range(trade_count)]
    splits = {
        maturity: split_corr01_by_notional(
            rng,
            nearby_pair_corr01(rng, int(source_row[f"Corr01_{maturity}"])),
            notionals,
        )
        for maturity in MATURITIES
    }

    rows = []
    for index in range(trade_count):
        rows.append(
            build_trade_row(
                rng,
                source_row["Pairs"],
                notionals[index],
                {maturity: splits[maturity][index] for maturity in MATURITIES},
                starting_trade_id + index,
            )
        )
    return rows


def normal_trade_counts(rng: random.Random, pair_count: int) -> list[int]:
    base_count, extra_count = divmod(NORMAL_TRADE_COUNT, pair_count)
    counts = [base_count] * pair_count
    for index in rng.sample(range(pair_count), extra_count):
        counts[index] += 1
    return counts


def micro_corr01(rng: random.Random, value: int) -> int:
    scaled = value * SPECIAL_NOTIONAL / MICRO_CORR01_REFERENCE_NOTIONAL
    return int(round(scaled * rng.uniform(0.4, 1.8)))


def generate_rows(seed: int = 99) -> list[dict[str, object]]:
    rng = random.Random(seed)
    pair_rows = read_pair_rows()
    rows = []
    next_trade_id = 1
    for pair_row, trade_count in zip(
        pair_rows, normal_trade_counts(rng, len(pair_rows)), strict=True
    ):
        trade_rows = build_normal_trade_rows(rng, pair_row, trade_count, next_trade_id)
        rows.extend(trade_rows)
        next_trade_id += trade_count

    most_negative_rows = sorted(pair_rows, key=lambda row: int(row["Corr01"]))[
        :SPECIAL_TRADE_COUNT
    ]
    rows.extend(
        build_trade_row(
            rng,
            pair_row["Pairs"],
            SPECIAL_NOTIONAL,
            {
                maturity: micro_corr01(rng, int(pair_row[f"Corr01_{maturity}"]))
                for maturity in MATURITIES
            },
            next_trade_id + index,
            special=True,
        )
        for index, pair_row in enumerate(most_negative_rows)
    )

    return rows


def main() -> None:
    fieldnames = ["TradeID", "TradeName", "Pairs", "Notional", "Corr01", "Corr01_-30"]
    fieldnames.extend(f"Corr01_{maturity}" for maturity in MATURITIES)
    fieldnames.extend(f"Corr01_-30_{maturity}" for maturity in MATURITIES)

    rows = generate_rows()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} rows to {OUTPUT}")


if __name__ == "__main__":
    main()
