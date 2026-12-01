"""Recently listed NSE stocks with simple tightness measures, from the stored price history."""
import numpy as np
import pandas as pd

from common import DATA, load_prices


def table(months=24):
    s = pd.read_csv(DATA / "meta" / "symbols.csv")
    s["l"] = pd.to_datetime(s["listed"], format="%d-%b-%Y", errors="coerce")
    s = s[s["l"] >= pd.Timestamp.today() - pd.DateOffset(months=months)]
    c = pd.read_csv(DATA / "meta" / "classification.csv")[["symbol", "yahoo_industry", "mcap_cr"]]
    s = s.merge(c, on="symbol", how="left")
    px = load_prices(pd.Timestamp.today() - pd.DateOffset(months=months + 1)).sort_values("date")
    px = px.merge(s[["symbol", "l"]], on="symbol")
    px = px[px["date"] >= px["l"]]
    out = []
    for sym, d in px.groupby("symbol"):
        d = d.reset_index(drop=True)
        n = len(d)
        if n < 2:
            continue
        cl, hi, lo = d["close"].astype(float), d["high"].astype(float), d["low"].astype(float)
        last = cl.iloc[-1]
        w5 = d.tail(5)
        r5 = 100 * (w5["high"].max() - w5["low"].min()) / last
        adr = 100 * ((hi / lo - 1).tail(20)).mean()
        ema = lambda k: cl.ewm(span=k, adjust=False).mean().iloc[-1] if n >= k else np.nan
        if n >= 100 and last < cl.ewm(span=100, adjust=False).mean().iloc[-1]:
            continue
        v5, v20 = d["volume"].tail(5).mean(), d["volume"].tail(20).mean()
        out.append(dict(symbol=sym, sessions=n, close=last, vs_list=100 * (last / cl.iloc[0] - 1), off_ath=100 * (last / hi.max() - 1),
                        r5=r5, adr=adr, tight=r5 / adr if adr else np.nan, e10=100 * (last / ema(10) - 1) if n >= 10 else np.nan,
                        e20=100 * (last / ema(20) - 1) if n >= 20 else np.nan, volr=v5 / v20 if v20 else np.nan,
                        turn=float(d["turnover"].tail(20).mean()) / 1e7 if "turnover" in d else np.nan))
    t = pd.DataFrame(out).merge(s[["symbol", "name", "l", "yahoo_industry", "mcap_cr"]], on="symbol")
    t["ok"] = (t["sessions"] >= 10)
    return t.sort_values(["ok", "tight"], ascending=[False, True]).reset_index(drop=True)
