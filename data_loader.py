"""Normalise broker bars without using future prices to fill gaps."""
from pathlib import Path
import pandas as pd
import numpy as np


def load_prices(path):
    data = pd.read_csv(Path(path), dtype={"volume": "string"})
    fields = ["symbol", "date", "open", "high", "low", "close", "volume"]
    df = data[fields].copy()
    df["symbol"] = df.symbol.str.strip().str.upper()
    dates = df.date.str.strip()
    parsed = pd.to_datetime(dates, format="%Y-%m-%d", errors="coerce")
    for fmt in ("%m/%d/%Y", "%d-%m-%Y"):
        parsed = parsed.fillna(pd.to_datetime(dates, format=fmt, errors="coerce"))
    df["date"] = parsed
    df["volume"] = df.volume.str.replace(",", "", regex=False)
    for col in fields[2:]:
        values = pd.to_numeric(df[col], errors="coerce")
        df[col] = values.where(np.isfinite(values) & (values > 0))
    df = df.dropna(subset=["symbol", "date", "low", "high", "open"])
    df = df.loc[df.open.between(df.low, df.high) & df.symbol.ne("")].copy()
    usable = len(df)
    df.loc[~df.close.between(df.low, df.high), "close"] = np.nan
    keys = ["symbol", "date"]
    # Combining duplicate rows is safe only when all observed prices agree.
    if df.groupby(keys)[fields[2:6]].nunique().gt(1).any().any():
        raise ValueError("Conflicting prices on duplicate bars. Check the input.")
    df = df.groupby(keys, as_index=False, sort=True).first()
    if df.empty:
        raise ValueError("No usable bars")
    # A bad close must not erase a real open where a pending order could fill.
    df["valid_close"] = df.close.notna()
    df["volume"] = df.volume.astype("Int64")
    df.attrs["audit"] = dict(raw_rows=len(data), rejected_rows=len(data)-usable,
                             duplicates=usable-len(df), bars=len(df),
                             excluded_closes=int(df.close.isna().sum()),
                             missing_volume=int(df.volume.isna().sum()))
    return df
