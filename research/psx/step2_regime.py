"""Step 2: corporate-action back-adjustment, circuit model, regime layer, profit-taking vs deterioration,
foreign/off-market flow test, bucket-by-regime table. All statistics use dates BEFORE the holdout (2025-12-01)."""
import argparse, glob, os, time
import numpy as np, pandas as pd, requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HOLD = pd.Timestamp("2025-12-01"); OUT = f"{ROOT}/results/psx"; UA = {"User-Agent": "Mozilla/5.0 (compatible; PSX-NEWS-INTELLIGENCE research bot, contact owner)"}
DELISTED = ["PMPK", "PHDL", "GLPL", "SCL"]          # PSX delisted/winding-up names with SCS history


def band(d):
    """PSX security-wise circuit band: 7.5% to 26-May-2024, then +0.5% fortnightly to 10% on 22-Jul-2024 (PSX notice 20-May-2024)."""
    steps = [("2024-05-27", .08), ("2024-06-10", .085), ("2024-06-24", .09), ("2024-07-08", .095), ("2024-07-22", .10)]
    b = .075
    for s, v in steps:
        if d >= pd.Timestamp(s): b = v
    return b


def fetch_delisted(px):
    now = int(time.time()); add = []
    for s in DELISTED:
        if s in set(px.symbol): continue
        r = requests.get("https://chart.scstrade.com/history", params={"symbol": s, "resolution": "D", "from": now - 86400 * 1900, "to": now}, headers=UA, timeout=60).json()
        if r.get("s") != "ok": continue
        add.append(pd.DataFrame({"date": pd.to_datetime(r["t"], unit="s").normalize(), "symbol": s, "open": r["o"], "high": r["h"], "low": r["l"], "close": r["c"], "volume": r["v"]}))
        time.sleep(0.5)
    return pd.concat([px] + add, ignore_index=True) if add else px


def adjust(px, bm):
    """Back-adjust bonus / rights on ex-dates whose open gap shows the unadjusted drop. Rights assumed at par Rs10
    (subscription price not in the calendar). Returns adjusted prices + per-ex-date audit."""
    px = px.sort_values(["symbol", "date"]).reset_index(drop=True)
    px["prev"] = px.groupby("symbol").close.shift(1)
    ex = bm.dropna(subset=["ex_date"]).copy()
    ex["bonus"] = ex.bonus.fillna(0); ex["right"] = ex.right.fillna(0); ex["dividend"] = ex.dividend.fillna(0)
    m = ex.merge(px[["symbol", "date", "open", "close", "prev"]], left_on=["symbol", "ex_date"], right_on=["symbol", "date"], how="inner")
    rf = lambda r: (r.prev + r.right / 100 * 10.0) / (r.prev * (1 + r.right / 100)) if r.right > 0 and r.prev > 10 else 1.0
    m["factor"] = [(1 / (1 + b / 100)) * rf(r) for b, r in zip(m.bonus, m.itertuples())]
    m["gap"] = m.open / m.prev - 1; m["exp_gap"] = m.factor - 1
    m["unadjusted"] = (m.factor < 0.97) & (m.gap < m.exp_gap * 0.6)
    px["adj"] = 1.0
    for r in m[m.unadjusted].itertuples():
        sel = (px.symbol == r.symbol) & (px.date < r.ex_date)
        px.loc[sel, "adj"] *= r.factor
    for c in ("open", "high", "low", "close"): px[c] = px[c] * px.adj
    px["volume"] = px.volume / px.adj
    px["prev"] = px.groupby("symbol").close.shift(1); px["ret"] = px.close / px.prev - 1
    # after-adjustment check
    m2 = m[["symbol", "ex_date", "bonus", "right", "dividend", "factor", "gap", "exp_gap", "unadjusted"]].merge(
        px[["symbol", "date", "ret"]], left_on=["symbol", "ex_date"], right_on=["symbol", "date"], how="left")
    px["ex_day"] = px.set_index(["symbol", "date"]).index.isin(pd.MultiIndex.from_frame(ex[["symbol", "ex_date"]].rename(columns={"ex_date": "date"})))
    px["div_ex_day"] = px.set_index(["symbol", "date"]).index.isin(pd.MultiIndex.from_frame(ex[ex.dividend > 0][["symbol", "ex_date"]].rename(columns={"ex_date": "date"})))
    return px.drop(columns="adj"), m2


def regimes(k, br, ev):
    """k: KSE-100 daily (close, volume). br: breadth % above own 50d. ev: event usable dates. Labels use close of t (apply from t+1)."""
    R = pd.DataFrame(index=k.index); c = k.close
    R["ma50"], R["ma200"] = c.rolling(50).mean(), c.rolling(200).mean()
    R["slope50"] = R.ma50 / R.ma50.shift(10) - 1
    R["r5"] = c / c.shift(5) - 1; R["r20p"] = c.shift(5) / c.shift(25) - 1
    vol = c.pct_change().rolling(20).std()
    R["volpct"] = vol.rolling(250, min_periods=120).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)
    R["breadth"] = br.reindex(R.index); R["breadth_chg5"] = R.breadth - R.breadth.shift(5)
    unsched = pd.DatetimeIndex(ev[ev.type == "unscheduled"].usable_from)
    R["event5"] = [bool(((unsched <= d) & (unsched > d - pd.Timedelta(days=7))).any()) for d in R.index]
    stress = (R.r5 < -0.05) | (R.volpct > 0.90) | R.event5
    bull = (c > R.ma50) & (R.ma50 > R.ma200) & (R.slope50 > 0) & (R.breadth > 50)
    corr = (c < R.ma50)
    R["regime"] = np.where(stress, "Stress", np.where(bull, "Bull", np.where(corr, "Correction", "Neutral")))
    R.loc[R.ma200.isna(), "regime"] = "NA"
    return R


def fwd(c, h, entry_open=None):
    e = entry_open.shift(-1) if entry_open is not None else c
    return c.shift(-h) / e - 1


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True); a = ap.parse_args(argv); D = a.data
    px = pd.read_csv(f"{D}/prices_5y.csv", parse_dates=["date"]); px = fetch_delisted(px).drop_duplicates(["symbol", "date"], keep="last")
    bm = pd.read_csv(f"{D}/board_meetings.csv", parse_dates=["meeting_date", "ex_date"])
    px, chk = adjust(px, bm); chk.to_csv(f"{OUT}/corp_action_check_after.csv", index=False)
    rem_ex = chk[(chk.factor < 0.97) & (chk.ret < chk.exp_gap * 0.6)]
    big = px[(px.ret.abs() > 0.30) & ~px.ex_day]
    px["event_day"] = px.ex_day | (px.ret.abs() > 0.30)
    # circuit locks under both models
    px["band"] = [band(d) for d in px.date]
    for lab, b in (("hist", px.band), ("flat10", 0.10)):
        lim = np.maximum(px.prev * b, 1.0)
        px[f"up_lock_{lab}"] = (px.high == px.low) & (px.close >= px.prev + lim * 0.98)
        px[f"dn_lock_{lab}"] = (px.high == px.low) & (px.close <= px.prev - lim * 0.98)
    px.to_pickle(f"{D}/px_adj.pkl")
    # breadth from the liquid universe (adjusted)
    W = px.pivot(index="date", columns="symbol", values="close")
    br = (W > W.rolling(50).mean()).sum(axis=1) / W.rolling(50).mean().notna().sum(axis=1) * 100
    adv = (W.pct_change() > 0).sum(axis=1) - (W.pct_change() < 0).sum(axis=1); adline = adv.cumsum()
    ix = pd.read_csv(f"{D}/indices.csv", parse_dates=["date"]); k = ix[ix.symbol == "KSE 100"].set_index("date").sort_index()
    ev = pd.read_csv(f"{ROOT}/research/psx/events.csv", parse_dates=["date", "usable_from"])
    R = regimes(k, br, ev); R["adline"] = adline.reindex(R.index)
    for h in (5, 10, 20): R[f"kse_f{h}"] = fwd(k.close, h, k.open)
    R.to_csv(f"{OUT}/regime_daily.csv")
    P = R[R.index < HOLD - pd.Timedelta(days=35)]
    L = ["# Step 2 - regime layer (pre-holdout data only: to Oct-2025)", ""]
    L += ["## Corporate actions after adjustment",
          f"- Ex-dates matched: {len(chk)}; bonus/right ex-dates back-adjusted: {int(chk.unadjusted.sum())}; remaining unexplained bonus/right gaps: {len(rem_ex)}.",
          f"- Cash-dividend ex-days flagged as event days: {int(px.div_ex_day.sum())}.",
          f"- Remaining single-day moves beyond +-30% not on an ex-date: {len(big)} in {big.symbol.nunique()} symbols (flagged event_day, excluded).",
          f"- Delisted names added with history: {[s for s in DELISTED if s in set(px.symbol)]}.", "",
          "## Circuit model", f"- Locked days, historical band (7.5% -> 10% Jul-2024, or Rs1): up {int(px.up_lock_hist.sum())}, down {int(px.dn_lock_hist.sum())}; "
          f"flat 10% (or Rs1): up {int(px.up_lock_flat10.sum())}, down {int(px.dn_lock_flat10.sum())}.", ""]
    rc = P.regime.value_counts(); L += ["## Regime days and KSE-100 forward returns (entry next open)", "", "| Regime | Days | KSE +5d | KSE +10d | KSE +20d | +20d win |", "|---|---|---|---|---|---|"]
    for g, x in P.groupby("regime"):
        L.append(f"| {g} | {len(x)} | {x.kse_f5.mean()*100:+.2f}% | {x.kse_f10.mean()*100:+.2f}% | {x.kse_f20.mean()*100:+.2f}% | {(x.kse_f20>0).mean()*100:.0f}% |")
    # profit-taking vs deterioration
    mts = []
    for f in sorted(glob.glob(f"{ROOT}/data/nccpl/mts_open/*.csv")):
        try: t = pd.read_csv(f, usecols=["date", "net_open_mts_amt"])
        except Exception: continue
        mts.append((pd.Timestamp(t.date.iloc[0]), t.net_open_mts_amt.sum()))
    M = pd.Series(dict(mts)).sort_index(); M = M[M.diff() != 0]          # drop stale re-posts
    R["mts_chg5"] = (M / M.shift(5) - 1).reindex(R.index).shift(1)      # usable next day
    down = (R.r5 <= -0.03) & (k.close.pct_change() < 0)
    hv = k.volume > k.volume.rolling(20).mean().shift(1) * 1.3
    pt = down & (R.r20p >= 0.05) & hv & (R.breadth >= 45)
    det = down & ((R.breadth_chg5 <= -10) | (R.mts_chg5 >= 0.03) | R.event5) & ~pt
    L += ["", "## Index falls: profit-taking vs deterioration signature (5d KSE <= -3% on a down day)", "",
          "| Signature | Days | KSE +5d | +5d win | KSE +20d | +20d win |", "|---|---|---|---|---|---|"]
    for lab, m in (("Profit-taking (after +5% rally, high volume, breadth >= 45%)", pt), ("Deterioration (breadth -10pts / MTS rising / unscheduled event)", det), ("Other falls", down & ~pt & ~det), ("All days", R.regime != "x")):
        x = R[m & (R.index < HOLD - pd.Timedelta(days=35))]
        if len(x): L.append(f"| {lab} | {len(x)} | {x.kse_f5.mean()*100:+.2f}% | {(x.kse_f5>0).mean()*100:.0f}% | {x.kse_f20.mean()*100:+.2f}% | {(x.kse_f20>0).mean()*100:.0f}% |")
    L.append("- MTS aggregate available from Jan-2024 only, so the MTS leg covers 2024-25.")
    # flows test
    T = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(f"{ROOT}/data/nccpl/fipi_lipi_totals/*.csv")) if os.path.getsize(f) > 0)
    T["date"] = pd.to_datetime(T.date); T["mk"] = T.market.astype(str).str.upper()
    fipi = T[(T.side == "FIPI") & T.mk.isin(["REG", "REGULAR"])].groupby("date").net_value_pkr.sum()
    off = T[T.mk.str.contains("OFF|OMKT")].groupby("date").net_value_pkr.sum()
    offco = T[T.mk.str.contains("OFF|OMKT") & T.participant.str.contains("COMPAN")].groupby("date").net_value_pkr.sum()
    L += ["", "## Flows as a regime input (usable next day; quintiles of 5-day sums)", "", "| Flow | Days | Q1 (most selling) +5d / +20d | Q5 (most buying) +5d / +20d | Spearman IC +5d / +20d |", "|---|---|---|---|---|"]
    flows = {}
    for lab, s in (("Foreign net (regular mkt)", fipi), ("Off-market net (all)", off), ("Off-market net (companies)", offco)):
        f5 = s.rolling(5).sum().reindex(R.index).shift(1); flows[lab] = f5
        x = pd.DataFrame({"f": f5, "r5": R.kse_f5, "r20": R.kse_f20}).dropna(); x = x[x.index < HOLD - pd.Timedelta(days=35)]
        if len(x) < 60: continue
        q = pd.qcut(x.f.rank(method="first"), 5, labels=False)
        a1, a5 = x[q == 0], x[q == 4]
        L.append(f"| {lab} | {len(x)} | {a1.r5.mean()*100:+.2f}% / {a1.r20.mean()*100:+.2f}% | {a5.r5.mean()*100:+.2f}% / {a5.r20.mean()*100:+.2f}% | "
                 f"{x.f.rank().corr(x.r5.rank()):+.3f} / {x.f.rank().corr(x.r20.rank()):+.3f} |")
    # bucket x regime
    B = pd.read_csv(f"{OUT}/buckets_rolling.csv", parse_dates=["valid_from"])
    px = px.sort_values(["symbol", "date"]); g = px.groupby("symbol")
    for h in (5, 10, 20): px[f"f{h}"] = g.close.shift(-h) / g.open.shift(-1) - 1
    px["tv20"] = (px.close * px.volume).groupby(px.symbol).transform(lambda v: v.rolling(20).median().shift(1))
    px["month"] = px.date.dt.to_period("M").dt.to_timestamp()
    X = px.merge(B[["valid_from", "symbol", "bucket"]], left_on=["month", "symbol"], right_on=["valid_from", "symbol"], how="inner")
    X = X.merge(R[["regime", "kse_f5", "kse_f10", "kse_f20"]], left_on="date", right_index=True)
    X = X[(X.date < HOLD - pd.Timedelta(days=35)) & (X.tv20 >= 25e6) & ~X.event_day]
    L += ["", "## Bucket x regime: forward returns from next open (liquid >= PKR 25m, event days excluded, rolling past-only buckets)", "",
          "| Regime | Bucket | Stock-days | +5d | +10d | +20d | +20d vs KSE | +20d win |", "|---|---|---|---|---|---|---|---|"]
    for (rg, bk), x in X.groupby(["regime", "bucket"]):
        L.append(f"| {rg} | {bk} | {len(x)} | {x.f5.mean()*100:+.2f}% | {x.f10.mean()*100:+.2f}% | {x.f20.mean()*100:+.2f}% | {(x.f20-x.kse_f20).mean()*100:+.2f}% | {(x.f20>0).mean()*100:.0f}% |")
    tw = pd.Timestamp("2021-11-30") + pd.DateOffset(years=2); n = 0
    while tw + pd.DateOffset(months=6) <= HOLD: n += 1; tw += pd.DateOffset(months=6)
    L += ["", f"## Walk-forward plan: 2-year train / 6-month test / roll 6 months -> {n} out-of-sample windows before the holdout "
          "(Dec-2023..May-2024, Jun..Nov-2024, Dec-2024..May-2025, Jun..Nov-2025). Holdout Dec-2025..Dec-2026 untouched.",
          "", "Survivorship caveat: universe mostly survivors (4 delisted names added); results biased upward."]
    open(f"{ROOT}/research/psx/step2_regime.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
