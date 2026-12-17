/* Browser version for the known clean, synthetic CSV. Use Python for raw data. */
"use strict";

function parseSample(csv) {
  const data = {};
  const [header, ...lines] = csv.trim().split(/\r?\n/);
  if (header !== "symbol,date,open,high,low,close,volume") throw Error("Unexpected sample format");
  for (const line of lines) {
    const [symbol, date, open, , , close] = line.split(",");
    if (!["CYCLE", "DRIFT", "RANGE"].includes(symbol) || !(+open > 0 && +close > 0))
      throw Error("Invalid sample price");
    (data[symbol] ??= []).push({date, open: +open, close: +close});
  }
  return data;
}

function simulate(bars, fast, slow, fee, capital = 100000) {
  if (!(bars.length && fast > 0 && slow > fast && fee >= 0 && fee < 1 && capital > 0))
    throw Error("Invalid backtest settings");
  const trades = [], curve = [];
  const holdShares = capital / (bars[0].open * (1 + fee));
  let cash = capital, shares = 0, entry, order = 0, previous = null;
  let peak = capital, drawdown = 0;
  function sma(i, n) {
    if (i + 1 < n) return null;
    let cents = 0;
    for (let j = i + 1 - n; j <= i; j++) cents += Math.round(bars[j].close * 100);
    return cents / (100 * n);
  }
  bars.forEach(({date, open, close}, i) => {
    const last = i === bars.length - 1;
    // At the open, only the previous session's signal is known.
    if (order === 1 && !shares) {
      entry = {start:i, entryDate:date, buy:open, cost:cash};
      shares = cash / (open * (1 + fee));
      cash = 0;
    }
    if (shares && (order === -1 || last)) {
      const sell = order === -1 ? open : close;
      cash = shares * sell * (1 - fee);
      const pnl = cash - entry.cost;
      trades.push({...entry, end:i, exitDate:date, sell, shares, pnl, pct:100 * pnl / entry.cost});
      shares = 0;
    }
    const value = cash + shares * close;
    const hold = holdShares * close * (last ? 1 - fee : 1);
    peak = Math.max(peak, value);
    drawdown = Math.min(drawdown, 100 * (value / peak - 1));
    const short = sma(i, fast), long = sma(i, slow);
    curve.push({date, value, hold, close, short, long});
    order = 0;
    if (long !== null) {
      const gap = short - long;
      if (previous !== null) {
        if (gap > 0 && previous <= 0) order = 1;
        if (gap < 0 && previous >= 0) order = -1;
      }
      previous = gap;
    }
  });
  return {trades, curve, drawdown, net:100 * (cash / capital - 1),
    benchmark:100 * (curve.at(-1).hold / capital - 1)};
}

if (typeof module !== "undefined") module.exports = {parseSample, simulate};
