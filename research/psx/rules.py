"""Frozen rules from PREREGISTERED_RULES.md as code: signal generation, exits, portfolio with size / cap / one-position-per-stock,
and Monte Carlo drawdowns. Used by the bear-market stress check and by the Step 7 holdout. Do not edit after the holdout opens."""
import os, sys
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import step3_drift_meanrev as s3

SIZE = {"S2-A": .02, "S2-B": .05, "S2-C": .05, "S2-C-G": .05, "S5-Q": .02}
MIN_TO = 10e6


def load_all(D, end):
    s3.CUT = pd.Timestamp(end)
    out = s3.load(D)
    return out


def frozen_regime(R, k):
    """Step-2 regime without the event leg (frozen definition)."""
    c = k.close.reindex(R.index)
    stress = (R.r5 < -.05) | (R.volpct > .9)
    bull = (c > R.ma50) & (R.ma50 > R.ma200) & (R.slope50 > 0) & (R.breadth > 50)
    corr = c < R.ma50
    reg = np.select([stress, bull, corr], ["Stress", "Bull", "Correction"], "Neutral")
    reg = pd.Series(reg, index=R.index)
    reg[R.ma200.isna() | R.ma50.isna()] = "NA"
    return reg


def s2_signals(px, bm, book, reg, B, start, end):
    S = s3.surprises(bm)
    pxi = px.set_index(["symbol", "date"])
    Bs = B.sort_values("valid_from")
    rows = []
    for r in S.itertuples():
        a = book.s.get(r.symbol)
        if a is None: continue
        i = np.searchsorted(a["d"], np.datetime64(r.meeting_date), side="right")
        if i >= len(a["d"]) or i < 11: continue
        sig = pd.Timestamp(a["d"][i - 1]); ent = pd.Timestamp(a["d"][i])
        if not (pd.Timestamp(start) <= sig < pd.Timestamp(end)) or (ent - r.meeting_date).days > 7: continue
        try: q = pxi.loc[(r.symbol, sig)]
        except KeyError: continue
        if pd.isna(q.to20) or q.to20 < MIN_TO or q.event_day or q.ex_day: continue
        rg = reg.get(sig, "NA")
        bb = Bs[(Bs.symbol == r.symbol) & (Bs.valid_from <= sig)]
        bucket = bb.bucket.iloc[-1] if len(bb) else "unlabelled"
        base = dict(symbol=r.symbol, sig=sig, entry=ent, i=i, to20=q.to20, regime=rg, bucket=bucket, rvol=q.rvol)
        if rg == "Bull" and r.yoy == ">+25%": rows.append(dict(rule="S2-A", **base))
        if bucket == "FOLLOWER" and r.yoy == ">+25%": rows.append(dict(rule="S2-B", **base))
        if r.qoq == "turn to profit":
            rows.append(dict(rule="S2-C", **base))
            if rg in ("Bull", "Neutral"): rows.append(dict(rule="S2-C-G", **base))   # added after the 2022 check
    return pd.DataFrame(rows)


def s5_signals(px, bm, book, reg, start, end):
    px = px.copy()
    px["r3"] = px.groupby("symbol").close.transform(lambda s: s / s.shift(3) - 1)
    px["r5"] = px.groupby("symbol").close.transform(lambda s: s / s.shift(5) - 1)
    px["reg"] = reg.reindex(px.date).values
    bmk = {(r.symbol, r.meeting_date + pd.Timedelta(days=d)) for r in bm.itertuples() for d in range(3)}
    px["news"] = [(s, d) in bmk for s, d in zip(px.symbol, px.date)]
    px["excl5"] = (px.ex_day | px.event_day).groupby(px.symbol).transform(lambda s: s.rolling(5, min_periods=1).max().astype(bool))
    m = (px.date >= start) & (px.date < end) & (~px.excl5) & (px.to20 >= MIN_TO) & px.reg.isin(["Bull", "Neutral"]) & ~px.news & \
        ~px.dn_lock_hist & (px.rvol < 2) & ((px.ret <= -.07) | (px.r3 <= -.10) | (px.r5 <= -.15))
    rows = []
    for r in px[m].itertuples():
        a = book.s[r.symbol]; i = a["idx"].get(np.datetime64(r.date))
        if i is None or i + 1 >= len(a["d"]): continue
        look = 1 if r.ret <= -.07 else 3 if r.r3 <= -.10 else 5
        rows.append(dict(rule="S5-Q", symbol=r.symbol, sig=r.date, entry=pd.Timestamp(a["d"][i + 1]), i=i + 1, to20=r.to20,
                         regime=r.reg, rvol=r.rvol, close=r.close, drop_hi=a["c"][max(0, i - look)]))
    return pd.DataFrame(rows)


def exits(sig, book, version):
    """version 'orig' or 'impr'. Returns trades with net, kse, days, exit_date."""
    out = []
    for r in sig.itertuples():
        if r.rule.startswith("S2"):
            t = book.trade(r.symbol, r.i, 10 if version == "orig" else 20)
        else:
            if version == "orig":
                t = book.trade(r.symbol, r.i, 5, tgt_px=r.close + .5 * (r.drop_hi - r.close))
            else:
                if not (1 <= r.rvol < 2): continue
                t = book.trade(r.symbol, r.i, 10, stop=.15)
        if not t: continue
        a = book.s[r.symbol]; j = min(r.i + t[2] - 1, len(a["d"]) - 1)
        out.append(dict(r._asdict(), net=t[0], kse=t[1], days=t[2], exit=pd.Timestamp(a["d"][j]), trapped=t[3]))
    return pd.DataFrame(out).drop(columns=["Index"], errors="ignore")


SECTOR_CAP = 0.30


def portfolio(T, cap=1.0, sector_cap=SECTOR_CAP):
    """Chronological fills with per-rule size, total-exposure cap and one position per stock. Equity marked at exits
    (realized). Returns accepted trades and equity series."""
    T = T.sort_values(["entry", "to20"], ascending=[True, False]).reset_index(drop=True)
    open_ = []; eq = 1.0; acc = []; curve = []
    events = sorted(set(T.entry) | set(T.exit))
    ti = 0
    for d in events:
        keep = []
        for p in open_:
            if p["exit"] <= d:
                eq += p["alloc"] * p["net"]; curve.append((p["exit"], eq))
            else: keep.append(p)
        open_ = keep
        while ti < len(T) and T.entry[ti] == d:
            r = T.iloc[ti]; ti += 1
            size = SIZE[r.rule]
            expo = sum(p["size"] for p in open_)
            if expo + size > cap + 1e-9 or any(p["symbol"] == r.symbol for p in open_): continue
            if str(r.get("regime", "")) == "Stress": continue                       # portfolio gate: no new longs in Stress
            sec = r.get("sector", None)
            if sec is not None and sum(p["size"] for p in open_ if p.get("sector") == sec) + size > sector_cap + 1e-9: continue
            alloc = size * eq   # PKR order cap (5% of 20d turnover) is enforced when sizing live orders
            p = dict(r); p.update(size=size, alloc=alloc); open_.append(p); acc.append(p)
    for p in open_:
        eq += p["alloc"] * p["net"]; curve.append((p["exit"], eq))
    C = pd.Series(dict(curve)).sort_index() if curve else pd.Series(dtype=float)
    return pd.DataFrame(acc), C


def max_dd(C):
    if not len(C): return 0.0
    v = np.r_[1.0, C.values]; return float(-(v / np.maximum.accumulate(v) - 1).min())


def mc_dd(T, size, sims=4000, weeks=52, seed=5):
    rng = np.random.default_rng(seed)
    wk = T.assign(w=T.entry.dt.to_period("W")).groupby("w").net.sum()
    allw = pd.period_range(T.entry.min(), T.entry.max(), freq="W")
    wk = wk.reindex(allw, fill_value=0).values * size
    if len(wk) < 8: return [np.nan] * 3
    dd = np.empty(sims)
    for s in range(sims):
        st = rng.integers(0, len(wk) - 4, weeks // 4)
        seq = np.concatenate([wk[a:a + 4] for a in st]); eq = np.cumprod(1 + seq)
        dd[s] = -(eq / np.maximum.accumulate(np.r_[1, eq])[1:] - 1).min()
    return np.percentile(dd, [5, 50, 95])
