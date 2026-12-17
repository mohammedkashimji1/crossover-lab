"""Generate three fictional price series. No private files are read."""
import csv
from datetime import date, timedelta
from math import sin, tau
from pathlib import Path
from random import Random


def make_sample(path):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["symbol", "date", "open", "high", "low", "close", "volume"])
        for index, symbol in enumerate(("CYCLE", "DRIFT", "RANGE")):
            rng = Random(840 + index)
            day = date(2024, 1, 2)
            price = 100.0
            for i in range(504):
                while day.weekday() >= 5:
                    day += timedelta(days=1)
                opening = round(price * (1 + rng.gauss(0, 0.004)), 2)
                drift = {
                    "CYCLE": 0.0045 * sin(tau * i / 155),
                    "DRIFT": 0.0008,
                    "RANGE": 0.07 * (100 - price) / price,
                }[symbol]
                price = round(opening * (1 + drift + rng.gauss(0, 0.012)), 2)
                high = round(max(price, opening) * (1 + rng.random() * 0.012), 2)
                low = round(min(price, opening) * (1 - rng.random() * 0.012), 2)
                writer.writerow([symbol, day, opening, high, low, price, rng.randint(10000, 99000)])
                day += timedelta(days=1)


if __name__ == "__main__":
    make_sample(Path(__file__).parent / "docs" / "sample.csv")
