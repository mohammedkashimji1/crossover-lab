# Crossover Lab

[**Open the live simulator ↗**](https://mohammedkashimji1.github.io/crossover-lab/) · [View the Python strategy](strategy.py) · [Browse the tests](test_backtest.py)

**Mohammed Kashimji** · Python, pandas, NumPy, Matplotlib and JavaScript

Crossover Lab started as my strategy backtesting assignment for the ALPHANUMERIQ internship application. I wanted to answer a simple question. After trading fees, would buying and selling on moving-average crossovers beat buying once and holding?

This public edition includes the Python backtester, a reproducible synthetic dataset and a browser simulator. The original assessment brief, supplied prices and private correspondence are excluded. AI assistance was used for implementation, tests and documentation.

## What the assignment showed

From 3 January 2023 through 17 November 2025, the 20/50 rule lost **5.69%** across three equally funded simulated accounts. Buy-and-hold lost **14.00%**. The difference was 8.31 percentage points. Only Microsoft's strategy account finished above its starting balance.

| Supplied series | Completed trades | SMA return | Buy and hold | Maximum drawdown |
| --- | ---: | ---: | ---: | ---: |
| AAPL | 6 | −23.67% | −30.50% | −28.82% |
| GOOGL | 8 | −1.17% | +15.20% | −31.73% |
| MSFT | 6 | +7.78% | −26.69% | −23.10% |

These are summary figures from the supplied file. They have not been verified against actual exchange history. The public demo uses fictional prices and **will produce different results**.

Two findings stood out. GOOGL won five of eight trades and still lost money because the losses were larger. The best of nine parameter pairs, 30/50, averaged +4.31% over the same sample. Selecting a winner on the evaluation data can reward chance. A better test would fix the parameters first and measure them on an unseen period.

## Run locally

Use Python 3.11 or newer. A virtual environment is recommended.

```sh
git clone https://github.com/mohammedkashimji1/crossover-lab.git
cd crossover-lab
python -m pip install -r requirements.txt
python main.py --fast 20 --slow 50 --capital 100000 --fee 0.001 --output output --sweep
```

The default file is [docs/sample.csv](docs/sample.csv). It contains three fictional paths, each spanning 504 synthetic weekdays. Run `python sample_data.py` to regenerate it from fixed seeds. The dates do not follow an exchange holiday calendar.

| Demo series | Price model | 20/50 return | Buy and hold | Trades |
| --- | --- | ---: | ---: | ---: |
| CYCLE | Recurring upward and downward drift | +23.62% | −18.76% | 4 |
| DRIFT | Small upward drift with noise | −1.08% | −10.95% | 7 |
| RANGE | Reversion toward $100 | −15.86% | +0.05% | 6 |

To analyse your own file, pass a local path. Keep private data outside the repository.

```sh
python main.py --input ../prices.csv --fast 10 --slow 40 --capital 50000 --fee 0.001 --output output
```

Use the header `symbol,date,open,high,low,close,volume`. The CLI writes a trade ledger, daily account values, an equity chart and a JSON report. The optional `--sweep` compares fast windows 10, 20 and 30 with slow windows 40, 50 and 75, ranked by mean net return.

## Model assumptions

- **Cleaning.** The original input had 2,271 rows, three date formats and 45 duplicate records. The loader sorts each symbol, merges compatible duplicates and rejects conflicting prices. Missing volumes stay unknown. A missing or impossible close cannot trigger a signal. A valid open can still fill a pending order and serves as a flagged fallback valuation.
- **Timing.** The first valid pair of simple moving averages establishes the initial state. A crossing from at or below to above schedules a buy. The reverse schedules an exit. Orders execute at the next available open. Any remaining position is sold at the final valuation.
- **Costs.** Each account starts with $100,000 by default. The strategy uses all available cash, allows fractional shares and charges 0.1% per side. The benchmark buys at the first open and sells at the end with the same fee rate.
- **Risk.** The report includes CAGR, maximum drawdown with peak and trough dates, win rate, average wins and losses, profit factor and annualised Sharpe using a 4% annual risk-free rate and 252 trading periods. Undefined ratios become JSON null.
- **Limits.** No leverage, shorts, dividends, interest on idle cash, spread or additional slippage. Twenty original trades are too few to establish that the rule will work in another period.

## Project map and checks

| File | Responsibility |
| --- | --- |
| [data_loader.py](data_loader.py) | Price validation, date parsing and duplicate handling |
| [strategy.py](strategy.py) | Signals, orders, costs, positions and account balances |
| [metrics.py](metrics.py) | Return, risk and trade statistics |
| [main.py](main.py) | Command line, parameter sweep, chart and reports |
| [sample_data.py](sample_data.py) | Deterministic fictional prices |
| [docs/](docs/) | Static GitHub Pages frontend and browser calculations |
| [test_backtest.py](test_backtest.py) | Nine tests including future-data isolation and cash reconciliation |
| [verify_demo.py](verify_demo.py) | Compares browser and Python trades and daily balances in 108 configurations |

```sh
python -m unittest -v
python verify_demo.py
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

The cross-check requires Node.js 18 or newer. Open [localhost:8000](http://127.0.0.1:8000/) after starting the server. GitHub Pages serves the same static files from `main` under `/docs`. The public page runs the simulation in the browser and only reads the bundled sample.

[GitHub profile](https://github.com/mohammedkashimji1) · Independent educational project by Mohammed Kashimji. No employer endorsement is implied.
