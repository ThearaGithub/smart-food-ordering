"""Score a System Usability Scale (SUS) questionnaire from a CSV file.

CSV columns: participant, q1 ... q10, each answer on the 1-5 scale.
Odd-numbered questions score (answer - 1); even-numbered score (5 - answer).
Each participant's total is multiplied by 2.5 to give a 0-100 score.

Usage:
    python scripts/sus_score.py docs/usability/responses.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

QUESTIONS = [f"q{i}" for i in range(1, 11)]


def score_participant(answers: dict[str, int]) -> float:
    """Return the 0-100 SUS score for one participant's ten answers."""
    total = 0
    for index, key in enumerate(QUESTIONS, start=1):
        value = answers[key]
        if not 1 <= value <= 5:
            raise ValueError(f"{key}={value} is outside the 1-5 scale")
        total += value - 1 if index % 2 == 1 else 5 - value
    return total * 2.5


def score_rows(rows: list[dict[str, str]]) -> list[tuple[str, float]]:
    scored = []
    for row in rows:
        answers = {key: int(row[key]) for key in QUESTIONS}
        scored.append((row.get("participant", "?"), score_participant(answers)))
    return scored


def summarise(scores: list[float]) -> tuple[float, float]:
    """Mean SUS score and the standard deviation for the participant set."""
    if not scores:
        raise ValueError("no participants to score")
    mean = sum(scores) / len(scores)
    variance = sum((s - mean) ** 2 for s in scores) / len(scores)
    return mean, variance**0.5


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv", type=Path, help="responses file with q1..q10 columns")
    args = parser.parse_args(argv)

    with args.csv.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        print(f"{args.csv}: no responses", file=sys.stderr)
        return 1

    scored = score_rows(rows)
    for participant, score in scored:
        print(f"{participant:>4}  {score:6.2f}")
    mean, deviation = summarise([score for _, score in scored])
    print(f"\nn = {len(scored)}  mean SUS = {mean:.2f}  SD = {deviation:.2f}")
    print("target from the rubric: 85.00")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
