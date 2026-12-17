"""Long-only crossing strategy for one independently funded stock."""
import pandas as pd

TRADE_FIELDS = ["symbol", "entry_date", "entry_price", "exit_date", "exit_price",
                "shares", "pnl", "return_pct"]


def orders(close, fast, slow):
    # A window spans observed closing prices. A missing close creates no signal.
    valid = close.dropna()
    gap = valid.rolling(fast).mean() - valid.rolling(slow).mean()
    previous = gap.shift()
    signal = pd.Series(0, index=close.index, dtype=int)
    signal.loc[gap.index[(gap > 0) & (previous <= 0)]] = 1
    signal.loc[gap.index[(gap < 0) & (previous >= 0)]] = -1
    return signal.shift(1, fill_value=0)


def backtest(bars, fast=20, slow=50, capital=100000, fee=0.001):
    if not (0 < fast < slow and capital > 0 and 0 <= fee < 1):
        raise ValueError("Require 0 < fast < slow, positive capital and 0 <= fee < 1")
    bars = bars.sort_values("date").reset_index(drop=True)
    if bars.empty or bars.symbol.nunique() != 1 or bars.date.duplicated().any():
        raise ValueError("Pass unique dates for exactly one stock")
    symbol = bars.symbol.iloc[0]
    action = orders(bars.close, fast, slow)
    cash, shares = capital, 0.0
    trades, curve = [], []
    benchmark_shares = capital / (bars.open.iloc[0] * (1 + fee))
    for i, row in enumerate(bars.itertuples(index=False)):
        last = i == len(bars) - 1
        price = row.open
        mark = row.close if pd.notna(row.close) else row.open
        if action.iat[i] == 1 and not shares:
            entry, entry_price, cost = row.date, price, cash
            shares = cash / (price * (1 + fee))
            cash = 0.0
        # A scheduled exit takes priority over the final close liquidation.
        if shares and (action.iat[i] == -1 or last):
            exit_price = price if action.iat[i] == -1 else mark
            cash = shares * exit_price * (1 - fee)
            pnl = cash - cost
            trades.append((symbol, entry, entry_price, row.date, exit_price,
                           shares, pnl, 100 * pnl / cost))
            shares = 0.0
        benchmark = benchmark_shares * mark * (1 - fee if last else 1)
        curve.append((symbol, row.date, cash + shares * mark, benchmark,
                      shares, cash, mark, pd.isna(row.close)))
    columns = ["symbol", "date", "equity", "buy_hold", "shares", "cash",
               "mark", "open_used_for_mark"]
    return pd.DataFrame(trades, columns=TRADE_FIELDS), pd.DataFrame(curve, columns=columns)
