"""Optional cross-check. Requires Node.js 18+ and the Python dependencies."""
from pathlib import Path
import json
import subprocess
from itertools import product
from math import isclose

from data_loader import load_prices
from strategy import backtest

ROOT = Path(__file__).resolve().parent
NODE = """
const {parseSample, simulate} = require('./docs/engine.js');
const data = parseSample(require('fs').readFileSync('./docs/sample.csv', 'utf8'));
const runs = JSON.parse(require('fs').readFileSync(0,'utf8'));
const output = runs.map(([symbol,fast,slow,fee]) => {
  const {curve,trades} = simulate(data[symbol],fast,slow,fee);
  return [curve.map(r=>[r.value,r.hold]),trades.map(t=>[t.entryDate,t.exitDate,t.pnl])];
});
process.stdout.write(JSON.stringify(output));
"""


def verify():
    data = load_prices(ROOT / "docs" / "sample.csv")
    groups = dict(list(data.groupby("symbol")))
    configs = list(product(groups, (10, 20, 30), (40, 50, 75), (0, 0.001, 0.0025, 0.005)))
    response = subprocess.run(["node", "-e", NODE], input=json.dumps(configs), text=True,
                              cwd=ROOT, check=True, capture_output=True)
    results = json.loads(response.stdout)
    for config, (values, trades) in zip(configs, results, strict=True):
        symbol, fast, slow, fee = config
        ledger, curve = backtest(groups[symbol], fast, slow, fee=fee)
        for (v, h), row in zip(values, curve.itertuples(), strict=True):
            assert isclose(row.equity, v, abs_tol=1e-6), (config, row.date)
            assert isclose(row.buy_hold, h, abs_tol=1e-6), (config, row.date)
        for (start, end, pnl), t in zip(trades, ledger.itertuples(), strict=True):
            assert start == str(t.entry_date.date()) and end == str(t.exit_date.date()), config
            assert isclose(t.pnl, pnl, abs_tol=1e-6), config
    print(f"Python and browser calculations agree for {len(configs)} configurations.")


if __name__ == "__main__":
    verify()
