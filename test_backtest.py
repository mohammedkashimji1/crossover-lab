"""Run with python -m unittest -v. No network or external data required."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import pandas as pd
from data_loader import load_prices
from strategy import backtest
from metrics import metrics


def example():
    return pd.DataFrame(dict(symbol="TEST", date=pd.date_range("2025-01-01", periods=6),
                             open=[4, 3, 2, 10, 8, 12], close=[3, 2, 4, 5, 1, 8]))


class PipelineTests(unittest.TestCase):
    def test_next_open_and_both_costs(self):
        # Close crosses on days 3 and 5. Trades execute on days 4 and 6.
        data = example()
        t, e = backtest(data, 1, 2, 101, .01)
        self.assertEqual(len(t), 1)
        self.assertEqual((t.entry_price[0], t.exit_price[0]), (10, 12))
        self.assertAlmostEqual(t.shares[0], 10)
        self.assertAlmostEqual(t.pnl[0], 17.8)
        self.assertAlmostEqual(e.equity.iloc[-1], 118.8)
        self.assertAlmostEqual(e.buy_hold.iloc[-1], 198)
        self.assertTrue((e.cash >= 0).all() and (e.shares >= 0).all())

    def test_invalid_close_does_not_remove_open(self):
        data = example()
        data.loc[3, "close"] = float("nan")
        t, e = backtest(data, 1, 2)
        self.assertEqual(t.entry_date[0], data.date[3])
        self.assertEqual(e.mark[3], 10)

    def test_final_exit_and_drawdown(self):
        t, e = backtest(example().iloc[:5], 1, 2, 100, 0)
        self.assertEqual(t.exit_price[0], 1)
        m = metrics(t, e, 100)
        self.assertAlmostEqual(m["max_drawdown_pct"], -90)
        self.assertEqual((m["peak"], m["trough"]), ("2025-01-03", "2025-01-05"))
        self.assertEqual(m["profit_factor"], 0)

    def test_warmup_no_trades(self):
        t, e = backtest(example())
        self.assertTrue(t.empty)
        m = metrics(t, e, 100000)
        self.assertIsNone(m["sharpe"])
        self.assertIsNone(m["win_rate_pct"])
        self.assertEqual(m["total_return_pct"], 0)

    def test_future_changes_do_not_change_past(self):
        bars = example()
        _, original = backtest(bars, 1, 2)
        bars.loc[5, ["open", "close"]] = [27, 30]
        _, changed = backtest(bars, 1, 2)
        pd.testing.assert_frame_equal(original.iloc[:-1], changed.iloc[:-1])

    def test_demo_and_cash_reconciliation(self):
        data = load_prices(Path(__file__).parent / "docs" / "sample.csv")
        self.assertEqual(len(data), 1512)
        self.assertEqual(data.close.isna().sum(), 0)
        self.assertFalse(data.duplicated(["symbol", "date"]).any())
        self.assertTrue(data.date.dt.dayofweek.lt(5).all())
        for symbol, bars in data.groupby("symbol"):
            self.assertTrue(bars.date.is_monotonic_increasing)
            t, e = backtest(bars)
            self.assertAlmostEqual(t.pnl.sum(), e.equity.iloc[-1] - 100000)
            self.assertEqual(e.shares.iloc[-1], 0)
            for trade in t.itertuples():
                net = trade.shares * (trade.exit_price * .999 - trade.entry_price * 1.001)
                self.assertAlmostEqual(net, trade.pnl)

    def test_mixed_formats_and_duplicates(self):
        raw = """symbol,date,open,high,low,close,volume
demo,03-01-2024,12,14,11,99,
DEMO,01/02/2024,10,12,9,11,"1,200"
DEMO,2024-01-02,10,12,9,11,1200
"""
        with TemporaryDirectory() as folder:
            path = Path(folder) / "sample.csv"
            path.write_text(raw)
            data = load_prices(path)
        self.assertEqual(data.date.dt.day.tolist(), [2, 3])
        self.assertEqual(data.attrs["audit"]["duplicates"], 1)
        self.assertEqual(data.volume.iloc[0], 1200)
        self.assertTrue(pd.isna(data.close.iloc[1]))
        self.assertEqual(data.open.iloc[1], 12)

    def test_conflicting_duplicates_raise(self):
        raw = """symbol,date,open,high,low,close,volume
X,2024-01-02,10,12,9,11,200
X,2024-01-02,10,12,9,12,200
"""
        with TemporaryDirectory() as folder:
            path = Path(folder) / "sample.csv"
            path.write_text(raw)
            with self.assertRaisesRegex(ValueError, "Conflicting"):
                load_prices(path)

    def test_bad_periods(self):
        with self.assertRaises(ValueError):
            backtest(example(), 5, 2)
