"""Run from the directory containing this file."""
import argparse
import json
import math
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as dates
from matplotlib.ticker import FuncFormatter
from data_loader import load_prices
from strategy import backtest
from metrics import metrics


def sweep(groups, capital, fee):
    rows = []
    for fast in (10, 20, 30):
        for slow in (40, 50, 75):
            returns = {}
            for symbol, bars in groups:
                _, curve = backtest(bars, fast, slow, capital, fee)
                returns[symbol] = 100 * (curve.equity.iloc[-1] / capital - 1)
            rows.append(dict(fast=fast, slow=slow, **returns,
                             mean_return_pct=sum(returns.values()) / len(returns)))
    return sorted(rows, key=lambda r: r["mean_return_pct"], reverse=True)


def plot(curves, args):
    fig, axes = plt.subplots(len(curves), 1, figsize=(10, 2.65 * len(curves) + 1.1),
                             sharex=True, squeeze=False)
    fig.suptitle(f"Growth of ${args.capital:,.0f} per stock   /   SMA {args.fast} and {args.slow}",
                 fontsize=16, x=.11, ha="left", y=.97)
    for ax, frame in zip(axes[:, 0], curves):
        symbol = frame.symbol.iloc[0]
        ax.axhline(args.capital, color="#b9c2ca", lw=.9, ls="--")
        ax.plot(frame.date, frame.buy_hold, color="#a86935", lw=1.2, label="Buy and hold")
        ax.plot(frame.date, frame.equity, color="#036765", lw=1.8, label="SMA crossover")
        ax.set_title(symbol, loc="left", fontweight="bold", fontsize=11)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"${x:,.0f}"))
        ax.grid(axis="y", color="#e8edf0")
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, colors="#46535f", labelsize=9)
        ax.margins(x=0)
    axes[0, 0].legend(loc="lower right", bbox_to_anchor=(1, 1), ncol=2, frameon=False)
    axes[-1, 0].xaxis.set_major_formatter(dates.DateFormatter("%b %Y"))
    axes[-1, 0].xaxis.set_major_locator(dates.MonthLocator(bymonth=[1, 7]))
    fig.subplots_adjust(top=.88, left=.11, right=.96, hspace=.33, bottom=.08)
    fig.savefig(args.output / "equity_curve.png", dpi=155)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=Path(__file__).parent / "docs" / "sample.csv")
    p.add_argument("--output", type=Path, default=Path("output"))
    p.add_argument("--fast", type=int, default=20)
    p.add_argument("--slow", type=int, default=50)
    p.add_argument("--capital", type=float, default=100000)
    p.add_argument("--fee", type=float, default=.001, help="decimal cost per side")
    p.add_argument("--sweep", action="store_true", help="compare nine period pairs")
    a = p.parse_args()
    if not (0 < a.fast < a.slow and math.isfinite(a.capital) and a.capital > 0 and 0 <= a.fee < 1):
        p.error("Use 0 < fast < slow, positive finite capital and a fee in [0, 1).")
    data = load_prices(a.input)
    groups = list(data.groupby("symbol"))
    results, curves, logs = {}, [], []
    for symbol, bars in groups:
        trades, curve = backtest(bars, a.fast, a.slow, a.capital, a.fee)
        results[symbol] = metrics(trades, curve, a.capital)
        curves.append(curve)
        if len(trades):
            logs.append(trades)
    report = dict(source=a.input.name,
                  parameters=dict(fast=a.fast, slow=a.slow, capital_usd=a.capital,
                                  fee_per_side=a.fee, annual_rf=.04, periods_per_year=252),
                  cleaning=data.attrs["audit"], results=results)
    print("Data source:", report["source"])
    print("USD per account. Returns, win rates and drawdowns in percent.")
    print(pd.DataFrame(results).to_string(float_format=lambda n: f"{n:,.3f}", na_rep="n/a"))
    if a.sweep:
        grid = sweep(groups, a.capital, a.fee)
        report["sweep"] = dict(best_in_sample=grid[0], ranked=grid)
        print("Highest historical mean return (in sample only):", grid[0])
    a.output.mkdir(exist_ok=True, parents=True)
    ledger = pd.concat(logs, ignore_index=True) if logs else trades
    ledger.to_csv(a.output / "trades.csv", index=False, float_format="%.10f")
    pd.concat(curves).to_csv(a.output / "equity_curve.csv", index=False, float_format="%.10f")
    (a.output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False),
                                         encoding="utf-8")
    plot(curves, a)


if __name__ == "__main__":
    main()
