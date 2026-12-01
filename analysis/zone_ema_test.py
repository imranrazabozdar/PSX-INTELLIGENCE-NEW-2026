"""Support-zone confluence test (1h + 4h), with event noise removed.

Setup evaluated once per stock per session (at the session's last hourly bar):
  below_ema   close < EMA50 on 1h AND on 4h (4h = 2 bars/session built from 1h)
  zone_1h/4h  current close lies inside an "accumulation box" on that timeframe:
              >= MIN_RUN consecutive candles whose closes stay within a 2% band
              (max/min <= 1.02), box ended 3+ sessions ago and within LOOKBACK days
              (box zone = [min close, max close] of the run, 0.5% tolerance)
Groups: CONFLUENCE (below_ema & zone_1h & zone_4h), ONE_TF (only one zone),
        NO_ZONE (below_ema, no zone), ALL (every stock-session, for reference).
Outcome (entry next session's first-bar open):
  success = +TARGET reached before a close below zone_low*0.99 (support break) within 20 sessions
  ret5/10/20 = close-to-entry return minus KSE-100 return (excess)
Noise filters: KSE-100 not bear; no results meeting in next 7 days; no ex-date in next 28;
no PSX inquiry in prior 30 days (titles, Jul-2025+). Events deduped: one per stock per 10 sessions.
"""
import argparse, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from integrated_backtest import calendar_flags, inquiry_flag

MIN_RUN, BAND, LOOKBACK, GAP, TARGET = 10, 0.02, 90, 3, 0.05


def boxes(close, ts, min_run=MIN_RUN):
    """end-time, low, high of every maximal run of >=min_run closes within BAND."""
    c = close.values; out = []; start = 0; n = len(c)
    while start < n:
        lo = hi = c[start]; end = start
        while end + 1 < n:
            l2, h2 = min(lo, c[end + 1]), max(hi, c[end + 1])
            if h2 / l2 - 1 > BAND: break
            lo, hi, end = l2, h2, end + 1
        if end - start + 1 >= min_run:
            out.append((ts[end], lo, hi)); start = end + 1
        else:
            start += 1
    return pd.DataFrame(out, columns=["end", "lo", "hi"])


def main():
    ap = argparse.ArgumentParser()
    for k in ("hourly", "indices", "meetings"): ap.add_argument("--" + k, required=True)
    ap.add_argument("--titles"); ap.add_argument("--out", required=True)
    ap.add_argument("--min-turnover", type=float, default=5e5)
    a = ap.parse_args()
    H = pd.read_pickle(a.hourly).sort_values(["symbol", "ts"])
    H["d"] = H.ts.dt.normalize()
    I = pd.read_csv(a.indices, parse_dates=["date"]); I["symbol"] = I.symbol.str.strip()
    k = I[I.symbol == "KSE 100"].set_index("date").close
    e50, e200 = k.ewm(span=50).mean(), k.ewm(span=200).mean(); kbear = (k < e50) & (e50 < e200)
    bm = pd.read_csv(a.meetings, parse_dates=["meeting_date", "ex_date"])
    tit = pd.read_csv(a.titles, parse_dates=["date"]) if a.titles and os.path.exists(a.titles) else None
    rows = []
    for s, g in H.groupby("symbol"):
        g = g.reset_index(drop=True)
        if len(g) < 400: continue
        g["ema1"] = g.c.ewm(span=50, adjust=False).mean()
        g["half"] = np.where(g.ts.dt.hour < 13, 0, 1)
        h4 = g.groupby(["d", "half"]).agg(ts=("ts", "last"), o=("o", "first"), c=("c", "last"), v=("v", "sum")).reset_index()
        h4["ema4"] = h4.c.ewm(span=50, adjust=False).mean()
        b1, b4 = boxes(g.c, g.ts.values), boxes(h4.c, h4.ts.values)
        day = g.groupby("d").agg(ts=("ts", "last"), c=("c", "last"), ema1=("ema1", "last"),
                                 o=("o", "first"), v=("v", "sum"))
        day["ema4"] = h4.groupby("d").ema4.last()
        day["turn60"] = (day.c * day.v).shift(1).rolling(60, min_periods=20).median()
        days = day.index.values
        for i in range(60, len(day) - 21):
            d = days[i]; c = day.c.iloc[i]
            if not (day.turn60.iloc[i] >= a.min_turnover): continue
            below = c < day.ema1.iloc[i] and c < day.ema4.iloc[i]
            lo_t, hi_t = d - np.timedelta64(LOOKBACK, "D"), days[i - GAP]
            def inzone(B):
                z = B[(B.end >= lo_t) & (B.end <= hi_t) & (B.lo * 0.995 <= c) & (c <= B.hi * 1.005)]
                return (z.lo.min(), len(z)) if len(z) else (np.nan, 0)
            z1, n1 = inzone(b1); z4, n4 = inzone(b4)
            grp = ("CONFLUENCE" if n1 and n4 else "ONE_TF" if (n1 or n4) else "NO_ZONE") if below else "ABOVE_EMA"
            zlow = np.nanmin([z1, z4]) if (n1 or n4) else c * 0.95
            # outcome
            e = day.o.iloc[i + 1]; succ = 0
            for j in range(i + 1, i + 21):
                hh = g[g.d == days[j]].h.max()
                if hh >= e * (1 + TARGET): succ = 1; break
                if day.c.iloc[j] < zlow * 0.99: succ = 0; break
            kx = lambda n: k.asof(pd.Timestamp(days[i + n])) / k.asof(pd.Timestamp(d)) - 1
            rows.append(dict(symbol=s, date=pd.Timestamp(d), group=grp, n_box1=n1, n_box4=n4, success=succ,
                             ret5=day.c.iloc[i + 5] / e - 1 - kx(5), ret10=day.c.iloc[i + 10] / e - 1 - kx(10),
                             ret20=day.c.iloc[i + 20] / e - 1 - kx(20)))
    E = pd.DataFrame(rows)
    E = E.sort_values(["symbol", "group", "date"])
    E = E[E.groupby(["symbol", "group"]).date.diff().dt.days.fillna(999) > 14].reset_index(drop=True)
    E["kse_ok"] = ~E.date.map(kbear).fillna(False).astype(bool)
    E["no_exdate"], E["no_results"] = calendar_flags(E, bm)
    E["no_inquiry"], _ = inquiry_flag(E, tit)
    E["clean"] = E.kse_ok & E.no_exdate & E.no_results & E.no_inquiry
    E.to_csv(a.out, index=False)
    f = lambda x: pd.Series({"events": len(x), "success_rate": x.success.mean(), "ex5%": x.ret5.mean() * 100,
                             "ex10%": x.ret10.mean() * 100, "ex20%": x.ret20.mean() * 100,
                             "beat_kse20": (x.ret20 > 0).mean()})
    pd.set_option("display.width", 200)
    for lab, X in [("RAW", E), ("NOISE REMOVED", E[E.clean])]:
        print(f"\n=== {lab} ===")
        print(X.groupby("group").apply(f).round(3).to_string())
    C = E[E.clean & (E.group == "CONFLUENCE")]
    C = C.assign(strength=np.where((C.n_box1 + C.n_box4) >= 4, "4+ boxes", "2-3 boxes"),
                 period=np.where(C.date < "2025-07-01", "Sep24-Jun25", "Jul25-Dec26"))
    print("\nCONFLUENCE by zone strength:"); print(C.groupby("strength").apply(f).round(3).to_string())
    print("\nCONFLUENCE by period:"); print(C.groupby("period").apply(f).round(3).to_string())


if __name__ == "__main__":
    main()
