"""Report returns in percentage points and money in USD."""
from math import sqrt


def metrics(trades, curve, capital):
    equity = curve.set_index("date").equity
    daily = equity.pct_change().dropna()
    vol = daily.std(ddof=1)
    sharpe = sqrt(252) * (daily.mean() - 0.04 / 252) / vol if vol > 0 else None
    drawdown = equity / equity.cummax() - 1
    trough = drawdown.idxmin()
    before = equity.loc[:trough]
    peak = before[before == before.max()].index[-1]
    years = (equity.index[-1] - equity.index[0]).days / 365.25
    ratio = equity.iloc[-1] / capital
    wins = trades.loc[trades.pnl > 0]
    losses = trades.loc[trades.pnl < 0]
    return dict(
        final_usd=equity.iloc[-1], total_return_pct=100 * (ratio - 1),
        cagr_pct=100 * (ratio ** (1 / years) - 1) if years else None,
        sharpe=sharpe, max_drawdown_pct=100 * drawdown.min(),
        peak=peak.date().isoformat(), trough=trough.date().isoformat(),
        trades=len(trades), win_rate_pct=100 * len(wins) / len(trades) if len(trades) else None,
        avg_win_pct=wins.return_pct.mean() if len(wins) else None,
        avg_loss_pct=losses.return_pct.mean() if len(losses) else None,
        profit_factor=wins.pnl.sum() / -losses.pnl.sum() if len(losses) else None,
        buy_hold_return_pct=100 * (curve.buy_hold.iloc[-1] / capital - 1),
    )
