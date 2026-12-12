"""Step 4 (reduced): S3 MTS (margin trading) study. Crowding before drawdowns, unwinding at bottoms, MTS as a filter
on the 4 Step-3 candidates (S2-A, S2-B, S2-C, S5-Q). MTS data starts Jan-2024. Pre-holdout data only."""
import argparse, glob, os, sys
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import step3_drift_meanrev as s3

ROOT, CUT, OUT = s3.ROOT, s3.CUT, s3.OUT


def load_mts():
    fs = [f for f in sorted(glob.glob(f"{ROOT}/data/nccpl/mts_open/*.csv")) if os.path.getsize(f) > 0]
    M = pd.concat(pd.read_csv(f, usecols=["symbol", "date", "net_open_mts_amt", "mts_open_pct"]) for f in fs)
    M["date"] = pd.to_datetime(M.date)
    return M[M.date < CUT].drop_duplicates(["symbol", "date"], keep="last")


def q5(s):
    return pd.qcut(s.rank(method="first"), 5, labels=["Q1 low", "Q2", "Q3", "Q4", "Q5 high"])


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True); D = ap.parse_args(argv).data
    px, k, R, B, bm, fipi, mts_tot, ev = s3.load(D)
    book = s3.Book(px, k)
    M = load_mts().sort_values(["symbol", "date"])
    g = M.groupby("symbol")
    M["chg10"] = g.net_open_mts_amt.transform(lambda s: s / s.shift(10) - 1)
    M["pct_rank"] = M.groupby("date").mts_open_pct.rank(pct=True)
    P = px[["symbol", "date", "close", "low", "ret"]].copy().sort_values(["symbol", "date"])
    gp = P.groupby("symbol")
    P["f20"] = gp.close.transform(lambda s: s.shift(-20) / s - 1)
    P["mdd20"] = gp.low.transform(lambda s: s[::-1].rolling(20, min_periods=5).min()[::-1].shift(-1)) / P.close - 1
    P["r10"] = gp.close.transform(lambda s: s / s.shift(10) - 1)
    kc = k.close; kf20 = (kc.shift(-20) / kc - 1)
    X = M.merge(P, on=["symbol", "date"], how="inner")
    X["kf20"] = kf20.reindex(X.date).values; X["ex20"] = X.f20 - X.kf20
    X = X.dropna(subset=["f20"])
    # independence: sample every 20th session per stock
    X["ix"] = X.groupby("symbol").cumcount(); Xi = X[X.ix % 20 == 0]
    L = ["# Step 4 (reduced): S3 margin trading (MTS) study", "",
         f"MTS open positions (NCCPL), {M.date.min().date()} .. {M.date.max().date()}, {M.symbol.nunique()} MTS-eligible stocks, pre-holdout only. "
         "MTS share = mts_open_pct (MTS position as % of the stock's free float, as reported by NCCPL). Independent cases = one observation per stock "
         "every 20 sessions. Shock events (S6) skipped by your decision; the events list stays an informational tag only. "
         "data/manual/ not present, so the MPC study stays off.", ""]

    def tbl(title, df, col, labs=None):
        L.extend(["", f"### {title}", "", "| Group | Obs / independent | Fwd 20d vs KSE | Fwd 20d up | Max drawdown within 20d (mean) | P(drawdown <= -15%) | Note |", "|---|---|---|---|---|---|---|"])
        for v in (labs or sorted(df[col].dropna().unique())):
            y = df[df[col] == v]; yi = Xi[Xi.index.isin(y.index)]
            n = len(yi); note = "insufficient (n<30 independent)" if n < 30 else ""
            if len(y) == 0: continue
            L.append(f"| {v} | {len(y)} / {n} | {y.ex20.mean()*100:+.2f}% | {(y.f20>0).mean()*100:.0f}% | {y.mdd20.mean()*100:.1f}% | {(y.mdd20<=-.15).mean()*100:.0f}% | {note} |")

    # 1. crowding before drawdowns
    X["crowd"] = q5(X.pct_rank)
    tbl("1a. Crowding level: cross-sectional rank of MTS share (Q5 = most margin-financed)", X, "crowd", ["Q1 low", "Q2", "Q3", "Q4", "Q5 high"])
    X["build"] = np.select([X.chg10 >= 0.5, X.chg10 >= 0.15, X.chg10 <= -0.3], ["MTS +50% in 10d", "MTS +15..50%", "MTS -30% or more"], "flat (-30..+15%)")
    tbl("1b. Crowding build-up: 10-day change in MTS amount", X, "build", ["MTS +50% in 10d", "MTS +15..50%", "flat (-30..+15%)", "MTS -30% or more"])
    X["hotcrowd"] = np.where((X.crowd == "Q5 high") & (X.r10 >= 0.15), "Top-quintile MTS + price +15% in 10d",
                             np.where(X.r10 >= 0.15, "Price +15% in 10d, MTS not top", "other"))
    tbl("1c. Crowded rallies", X, "hotcrowd", ["Top-quintile MTS + price +15% in 10d", "Price +15% in 10d, MTS not top", "other"])
    # 2. unwinding at bottoms
    X["unwind"] = np.where((X.chg10 <= -0.3) & (X.r10 <= -0.10), "MTS -30% and price -10% in 10d (forced unwind)",
                           np.where(X.r10 <= -0.10, "Price -10% in 10d, no unwind", "other"))
    tbl("2a. Stock-level unwinding after a fall", X, "unwind", ["MTS -30% and price -10% in 10d (forced unwind)", "Price -10% in 10d, no unwind", "other"])
    mt = mts_tot[mts_tot.index < CUT]; m5 = mt / mt.shift(5) - 1
    f5 = (kc.shift(-5) / kc - 1).reindex(mt.index); f20 = kf20.reindex(mt.index)
    L.extend(["", "### 2b. Market-level MTS book (sum over stocks): 5-day change vs KSE forward", "",
              "| MTS book 5d change | Days | Episodes | KSE +5d | KSE +20d | +20d up | Note |", "|---|---|---|---|---|---|---|"])
    for lab, m in (("down > 5% (unwind)", m5 < -.05), ("down 0..5%", (m5 >= -.05) & (m5 < 0)), ("up 0..5%", (m5 >= 0) & (m5 < .05)), ("up > 5% (build)", m5 >= .05)):
        dd = mt.index[m.fillna(False)]
        ep = 0 if len(dd) == 0 else 1 + int((np.diff(np.searchsorted(mt.index, dd)) > 5).sum())
        L.append(f"| {lab} | {len(dd)} | {ep} | {f5[m].mean()*100:+.2f}% | {f20[m].mean()*100:+.2f}% | {(f20[m]>0).mean()*100:.0f}% | {'insufficient (<30 episodes)' if ep < 30 else ''} |")

    # 3. MTS as a filter on the 4 candidates
    E = pd.read_pickle(f"{D}/s2_events.pkl")
    E = E.dropna(subset=["net10"]).assign(net=lambda d: d.net10, kse=lambda d: d.kse10)
    cands = {"S2-A Bull + YoY >+25%": E[(E.regime == "Bull") & (E.yoy == ">+25%")],
             "S2-B Follower + YoY >+25%": E[(E.bucket == "FOLLOWER") & (E.yoy == ">+25%")],
             "S2-C QoQ turn to profit": E[E.qoq == "turn to profit"]}
    # S5-Q trades
    px["r3"] = px.groupby("symbol").close.transform(lambda s: s / s.shift(3) - 1)
    px["r5"] = px.groupby("symbol").close.transform(lambda s: s / s.shift(5) - 1)
    px["reg"] = R.regime.reindex(px.date).values
    bmk = {(r.symbol, r.meeting_date + pd.Timedelta(days=d)) for r in bm.itertuples() for d in range(3)}
    px["news"] = [(s, d) in bmk for s, d in zip(px.symbol, px.date)]
    px["excl5"] = (px.ex_day | px.event_day).groupby(px.symbol).transform(lambda s: s.rolling(5, min_periods=1).max().astype(bool))
    m = (~px.excl5) & (px.to20 >= 5e6) & px.reg.isin(["Bull", "Neutral"]) & ~px.news & ~px.dn_lock_hist & (px.rvol < 2) & \
        ((px.ret <= -.07) | (px.r3 <= -.10) | (px.r5 <= -.15))
    rows = []
    for r in px[m].itertuples():
        a = book.s[r.symbol]; i = a["idx"].get(np.datetime64(r.date))
        if i is None or i + 1 >= len(a["d"]): continue
        look = 1 if r.ret <= -.07 else 3 if r.r3 <= -.10 else 5
        hi = a["c"][max(0, i - look)]; tp = r.close + 0.5 * (hi - r.close)
        t = book.trade(r.symbol, i + 1, 5, stop=None, tgt_px=tp)
        if t: rows.append(dict(symbol=r.symbol, sig=r.date, entry=pd.Timestamp(a["d"][i + 1]), net=t[0], kse=t[1]))
    Q = pd.DataFrame(rows); cands["S5-Q quiet drop"] = Q
    Q.to_pickle(f"{D}/s5q_trades.pkl")
    Mi = M[["symbol", "date", "pct_rank", "chg10"]].rename(columns={"date": "sig"}).sort_values("sig")
    L.extend(["", "## 3. MTS as a filter on the 4 candidates (signals from Jan-2024 in MTS-eligible stocks)", "",
              "| Candidate | MTS state at signal | Trades / independent | Win rate | Expectancy | Profit factor | W3 | W4 | Note |", "|---|---|---|---|---|---|---|---|---|"])
    for name, C in cands.items():
        C = C[C.sig >= M.date.min()].sort_values("sig")
        if not len(C): continue
        C = pd.merge_asof(C, Mi, on="sig", by="symbol", direction="backward", tolerance=pd.Timedelta(days=5))
        hold = 5 if name.startswith("S5") else 10
        C["ind"] = s3.independent(C, hold); C["win"] = [s3.window_of(d) for d in C.entry]
        states = {"not MTS-eligible": C.pct_rank.isna(), "MTS top 40% (crowded)": C.pct_rank >= .6,
                  "MTS bottom 60%": C.pct_rank < .6, "MTS building (+15% in 10d)": C.chg10 >= .15, "MTS unwinding (-30% in 10d)": C.chg10 <= -.3}
        for st, mm in states.items():
            y = C[mm]
            if not len(y): continue
            r = y.net.values; pf = r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.inf
            ni = int(y.ind.sum())
            w = lambda wn: "" if not (y.win == wn).any() else f"{y[y.win==wn].net.mean()*100:+.1f}% ({(y.win==wn).sum()})"
            L.append(f"| {name} | {st} | {len(y)} / {ni} | {(r>0).mean()*100:.0f}% | {r.mean()*100:+.2f}% | {pf:.2f} | {w('W3')} | {w('W4')} | {'insufficient (n<30 independent)' if ni < 30 else ''} |")
    open(f"{ROOT}/research/psx/step4_mts.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
