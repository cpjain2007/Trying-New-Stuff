"""Generate sample stock-pair correlation sensitivity data.

Output:
  data/sample_correlation_pairs.csv

Each row is one stock pair. Corr01 and Corr01_-30 values are generated for
3M, 6M, 12M, 2Y, and >2Y maturities.
"""

from __future__ import annotations

import csv
import random
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data" / "sample_correlation_pairs.csv"
MATURITIES = ["3M", "6M", "12M", "2Y", ">2Y"]
STRESS_FACTOR_RANGES = {
    "3M": (6.0, 14.0),
    "6M": (4.0, 10.0),
    "12M": (2.0, 6.0),
    "2Y": (1.2, 4.8),
    ">2Y": (1.2, 4.8),
}
NEGATIVE_ROW_SHARE = 0.95
BASE_CORR01_ABS_MIN = 1_200
BASE_CORR01_ABS_MAX = 11_000

STOCKS = [
    ("AAPL", "Apple"),
    ("MSFT", "Microsoft"),
    ("NVDA", "NVIDIA"),
    ("AMZN", "Amazon"),
    ("GOOGL", "Alphabet"),
    ("META", "Meta"),
    ("TSLA", "Tesla"),
    ("BRK.B", "Berkshire Hathaway"),
    ("JPM", "JPMorgan Chase"),
    ("BAC", "Bank of America"),
    ("GS", "Goldman Sachs"),
    ("MS", "Morgan Stanley"),
    ("V", "Visa"),
    ("MA", "Mastercard"),
    ("AXP", "American Express"),
    ("PYPL", "PayPal"),
    ("XOM", "Exxon Mobil"),
    ("CVX", "Chevron"),
    ("COP", "ConocoPhillips"),
    ("SLB", "Schlumberger"),
    ("UNH", "UnitedHealth"),
    ("JNJ", "Johnson & Johnson"),
    ("PFE", "Pfizer"),
    ("MRK", "Merck"),
    ("LLY", "Eli Lilly"),
    ("ABBV", "AbbVie"),
    ("KO", "Coca-Cola"),
    ("PEP", "PepsiCo"),
    ("WMT", "Walmart"),
    ("COST", "Costco"),
    ("HD", "Home Depot"),
    ("LOW", "Lowe's"),
    ("MCD", "McDonald's"),
    ("SBUX", "Starbucks"),
    ("NKE", "Nike"),
    ("DIS", "Disney"),
    ("NFLX", "Netflix"),
    ("CMCSA", "Comcast"),
    ("ADBE", "Adobe"),
    ("CRM", "Salesforce"),
    ("ORCL", "Oracle"),
    ("INTC", "Intel"),
    ("AMD", "AMD"),
    ("QCOM", "Qualcomm"),
    ("AVGO", "Broadcom"),
    ("TXN", "Texas Instruments"),
    ("LIN", "Linde"),
    ("CAT", "Caterpillar"),
    ("DE", "Deere"),
    ("GE", "GE Aerospace"),
    ("BA", "Boeing"),
    ("RTX", "RTX"),
    ("LMT", "Lockheed Martin"),
    ("NOC", "Northrop Grumman"),
    ("UPS", "UPS"),
    ("FDX", "FedEx"),
    ("SPY", "SPDR S&P 500 ETF"),
    ("QQQ", "Invesco QQQ ETF"),
    ("IWM", "iShares Russell 2000 ETF"),
]

SEED_PAIRS = [
    ("AAPL", "MSFT"),
    ("NVDA", "AMD"),
    ("GOOGL", "META"),
    ("AMZN", "WMT"),
    ("JPM", "BAC"),
    ("V", "MA"),
    ("XOM", "CVX"),
    ("UNH", "JNJ"),
    ("KO", "PEP"),
    ("HD", "LOW"),
    ("NFLX", "DIS"),
    ("BA", "RTX"),
    ("LMT", "NOC"),
    ("UPS", "FDX"),
    ("SPY", "QQQ"),
]


def build_pairs(rng: random.Random, count: int) -> list[tuple[str, str]]:
    tickers = [ticker for ticker, _name in STOCKS]
    pairs: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for a, b in SEED_PAIRS:
        key = tuple(sorted((a, b)))
        if key not in seen:
            seen.add(key)
            pairs.append((a, b))

    while len(pairs) < count:
        a, b = rng.sample(tickers, 2)
        key = tuple(sorted((a, b)))
        if key in seen:
            continue
        seen.add(key)
        pairs.append((a, b))

    return pairs


def stress_factor(rng: random.Random, maturity: str) -> float:
    """Return a broad random factor while preserving the maturity trend."""
    low, high = STRESS_FACTOR_RANGES[maturity]
    r = rng.random()
    if r < 0.85:
        return rng.uniform(low, high)
    if r < 0.93:
        return rng.uniform(max(0.5, low * 0.5), low)
    return rng.uniform(high, high * 1.5)


def generate_rows(count: int = 100, seed: int = 42) -> list[dict[str, object]]:
    rng = random.Random(seed)
    rows: list[dict[str, object]] = []
    pairs = build_pairs(rng, count)
    positive_row_count = len(pairs) - round(len(pairs) * NEGATIVE_ROW_SHARE)
    positive_row_indexes = set(rng.sample(range(len(pairs)), positive_row_count))

    for row_index, (stock_a, stock_b) in enumerate(pairs):
        row: dict[str, object] = {"Pairs": f"{stock_a}/{stock_b}"}

        sign = 1 if row_index in positive_row_indexes else -1
        base_corr01 = sign * rng.randint(BASE_CORR01_ABS_MIN, BASE_CORR01_ABS_MAX)
        corr01_total = 0
        corr01_down_30_total = 0
        for maturity_index, maturity in enumerate(MATURITIES):
            drift = rng.uniform(0.75, 1.45) + maturity_index * rng.uniform(0.03, 0.18)
            corr01 = int(round(base_corr01 * drift / 10) * 10)
            corr01_down_30 = int(round(corr01 * stress_factor(rng, maturity) / 10) * 10)

            corr01_total += corr01
            corr01_down_30_total += corr01_down_30
            row[f"Corr01_{maturity}"] = corr01
            row[f"Corr01_-30_{maturity}"] = corr01_down_30

        row["Corr01"] = corr01_total
        row["Corr01_-30"] = corr01_down_30_total
        rows.append(row)

    return rows


def main() -> None:
    fieldnames = ["Pairs", "Corr01", "Corr01_-30"]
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
