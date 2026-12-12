"""Step 3: S2 post-announcement drift + S5 mean reversion after sharp drops, plus loosened profit-taking vs
deterioration test, foreign-flow overlay per out-of-sample window, and a stop x target x volume grid.
Uses adjusted prices (Step 2 px_adj.pkl). Nothing on/after HOLD - 35d is used (holdout untouched)."""
import argparse, glob, os
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HOLD = pd.Timestamp("2025-12-01"); CUT = HOLD - pd.Timedelta(days=35); OUT = f"{ROOT}/results/psx"
COST = 0.003                                   # 0.15% per side round trip
WINDOWS = [("2023-09-20", "2024-03-20"), ("2024-03-20", "2024-09-20"), ("2024-09-20", "2025-03-20"), ("2025-03-20", "2025-09-20")]
MIN_N = 30
rng = np.random.default_rng(7)


# ---------------------------------------------------------------- data
def load(D):
    px = pd.read_pickle(f"{D}/px_adj.pkl").sort_values(["symbol", "date"]).reset_index(drop=True)
    px = px[px.date < CUT].copy()
    g = px.groupby("symbol")
    px["to"] = px.close * px.volume
    px["to20"] = g.to.transform(lambda s: s.rolling(20, min_periods=10).mean().shift(1))
    px["v20"] = g.volume.transform(lambda s: s.rolling(20, min_periods=10).mean().shift(1))
    px["rvol"] = px.volume / px.v20
    px["liq"] = pd.cut(px.to20, [0, 10e6, 50e6, np.inf], labels=["Low <10m", "Mid 10-50m", "High >50m"])
    k = pd.read_csv(f"{D}/indices.csv", parse_dates=["date"]); k = k[k.symbol == "KSE 100"].set_index("date").sort_index()
    R = pd.read_csv(f"{OUT}/regime_daily.csv", parse_dates=["date"]).set_index("date")
    B = pd.read_csv(f"{OUT}/buckets_rolling.csv", parse_dates=["valid_from"])
    bm = pd.read_csv(f"{D}/board_meetings.csv", parse_dates=["meeting_date"])
    bm = bm[(bm.meeting_date >= "2021-01-01")]
    T = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(f"{ROOT}/data/nccpl/fipi_lipi_totals/*.csv")) if os.path.getsize(f) > 0)
    T["date"] = pd.to_datetime(T.date); T["mk"] = T.market.astype(str).str.upper()
    fipi = T[(T.side == "FIPI") & T.mk.isin(["REG", "REGULAR"])].groupby("date").net_value_pkr.sum().sort_index()
    M = []
    for f in sorted(glob.glob(f"{ROOT}/data/nccpl/mts_open/*.csv")):
        if os.path.getsize(f) == 0: continue
        x = pd.read_csv(f, usecols=["date", "net_open_mts_amt"]); M.append((x.date.iloc[0], x.net_open_mts_amt.sum()))
    mts = pd.Series(dict(M)); mts.index = pd.to_datetime(mts.index); mts = mts.sort_index()
    ev = pd.read_csv(f"{ROOT}/research/psx/events.csv", parse_dates=["date", "usable_from"])
    return px, k, R, B, bm, fipi, mts, ev


def window_of(d):
    for i, (a, b) in enumerate(WINDOWS):
        if pd.Timestamp(a) <= d < pd.Timestamp(b): return f"W{i+1}"
    return ""


# ---------------------------------------------------------------- trade simulation
class Book:
    """Per-symbol numpy arrays for fast exit simulation."""
    def __init__(self, px, k):
        self.s = {}
        kc = k.close
        for sym, x in px.groupby("symbol", sort=False):
            self.s[sym] = dict(d=x.date.values, o=x.open.values, h=x.high.values, l=x.low.values, c=x.close.values,
                               lk=(x.high.values == x.low.values), idx={d: i for i, d in enumerate(x.date.values)},
                               k=kc.reindex(x.date).ffill().values)

    def trade(self, sym, i0, hold, stop=None, target=None, low_ref=None, tgt_px=None, side_long=True):
        """Enter at open of bar i0 (skip if upper-locked and long). stop: fraction below entry, or 'low' (below low_ref).
        target: fraction above entry, or absolute tgt_px. Exit on a locked bar is deferred to next open (circuit trap).
        Returns (net_ret, kse_ret, days, trapped)."""
        a = self.s[sym]; n = len(a["o"])
        if i0 >= n: return None
        if a["lk"][i0] and a["c"][i0] >= a["o"][i0] and a["h"][i0] > 0 and i0 > 0 and a["c"][i0] > a["c"][i0 - 1]: return None
        e = a["o"][i0]
        if not e or e <= 0: return None
        sp = None
        if stop == "low" and low_ref is not None: sp = low_ref * 0.995
        elif isinstance(stop, float): sp = e * (1 - stop)
        tp = tgt_px if tgt_px is not None else (e * (1 + target) if target else None)
        trapped = False; ex = None; j = i0
        last = min(i0 + hold - 1, n - 1)
        for j in range(i0, last + 1):
            if sp is not None and a["l"][j] <= sp:
                if a["lk"][j] and j + 1 < n:             # locked down: cannot sell until next open
                    ex = a["o"][j + 1]; trapped = True; j = j + 1
                else:
                    ex = min(sp, a["o"][j]) if j > i0 else min(sp, e)
                break
            if tp is not None and a["h"][j] >= tp:
                ex = max(tp, a["o"][j]) if j > i0 else tp; break
        if ex is None:
            j = last; ex = a["c"][j]
            if a["lk"][j] and a["c"][j] < a["c"][j - 1] and j + 1 < n:
                ex = a["o"][j + 1]; trapped = True; j += 1
        kr = a["k"][j] / a["k"][i0 - 1] - 1 if i0 > 0 and a["k"][i0 - 1] else np.nan
        return ex / e - 1 - COST, kr, j - i0 + 1, trapped


def independent(df, hold):
    """Count overlapping windows from the same stock once: greedy per symbol."""
    keep = np.zeros(len(df), bool); last = {}
    order = np.argsort(df.entry.values, kind="stable")
    ent = df.entry.values; sy = df.symbol.values
    for i in order:
        s = sy[i]
        if s in last and (ent[i] - last[s]) / np.timedelta64(1, "D") < hold * 1.45: continue
        keep[i] = True; last[s] = ent[i]
    return keep


def stats(x, rnd=None, hint=False):
    """x: trades with net, kse, ind, win(dow). rnd: array of random-entry net returns (same rule)."""
    n = len(x); ni = int(x.ind.sum()) if n else 0
    if n == 0: return dict(trades=0, ind=0)
    r = x.net.values; w = (r > 0).mean(); exp = r.mean()
    pf = r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.inf
    bh = r.mean() - x.kse.mean()
    out = dict(trades=n, ind=ni, win=w, exp=exp, pf=pf, alpha=bh, beat_bh=bh > 0)
    if rnd is not None and len(rnd) > 50:
        draws = np.array([rng.choice(rnd, size=min(n, len(rnd))).mean() for _ in range(400)])
        out["rand_exp"] = rnd.mean(); out["pct_beaten"] = (exp > draws).mean(); out["beat_rand"] = out["pct_beaten"] >= 0.95
    for wn, _ in [(f"W{i+1}", 0) for i in range(len(WINDOWS))]:
        y = x[x.win == wn]
        out[wn] = (y.net.mean(), len(y), int(y.ind.sum())) if len(y) else (np.nan, 0, 0)
    out["note"] = ("hint only; " if hint else "") + ("insufficient (n<30 independent)" if ni < MIN_N else "")
    return out


def fmt_row(lab, s):
    if s.get("trades", 0) == 0: return f"| {lab} | 0 | | | | | | | | | | | |"
    pf = "inf" if not np.isfinite(s["pf"]) else f"{s['pf']:.2f}"
    br = "" if "beat_rand" not in s else ("yes" if s["beat_rand"] else "no") + f" ({s['pct_beaten']*100:.0f}%)"
    ws = " | ".join("" if not s[w][1] else f"{s[w][0]*100:+.1f}% ({s[w][2]})" for w in ("W1", "W2", "W3", "W4"))
    return (f"| {lab} | {s['trades']} / {s['ind']} | {s['win']*100:.0f}% | {s['exp']*100:+.2f}% | {pf} | "
            f"{'yes' if s['beat_bh'] else 'no'} ({s['alpha']*100:+.2f}%) | {br} | {ws} | {s['note']} |")


HDR = ["| Group | Trades / independent | Win rate | Expectancy (net) | Profit factor | Beat buy-and-hold KSE? (alpha) | Beat random? (% of random draws beaten) | W1 | W2 | W3 | W4 | Note |",
       "|---|---|---|---|---|---|---|---|---|---|---|---|"]


def table(L, title, rows):
    L += ["", f"### {title}", ""] + HDR + [fmt_row(a, b) for a, b in rows]


# ---------------------------------------------------------------- S2 surprise definitions
def prev_period(p):
    try: return p[:-2] + f"{int(p[-2:]) - 1:02d}"
    except Exception: return None


def surprises(bm):
    b = bm.dropna(subset=["eps_q"]).sort_values(["symbol", "meeting_date"]).drop_duplicates(["symbol", "period"], keep="last").copy()
    key = b.set_index(["symbol", "period"])
    b["pp"] = b.period.map(prev_period)
    ly = key.reindex(pd.MultiIndex.from_arrays([b.symbol, b.pp]))
    b["eps_ly"] = ly.eps_q.values; b["div_ly"] = ly.dividend.values
    b["eps_pq"] = b.groupby("symbol").eps_q.shift(1)

    def growth(cur, base):
        if pd.isna(base) or pd.isna(cur): return "n/a"
        if base <= 0 and cur > 0: return "turn to profit"
        if base > 0 and cur <= 0: return "turn to loss"
        if base <= 0 and cur <= 0: return "loss both"
        g = cur / base - 1
        return ">+25%" if g > .25 else "0..+25%" if g >= 0 else "-25..0%" if g >= -.25 else "<-25%"
    b["yoy"] = [growth(c, x) for c, x in zip(b.eps_q, b.eps_ly)]
    b["qoq"] = [growth(c, x) for c, x in zip(b.eps_q, b.eps_pq)]

    def dv(cur, ly):
        cur = 0 if pd.isna(cur) else cur; lyv = 0 if pd.isna(ly) else ly
        if pd.isna(ly) and cur == 0: return "none both/unknown"
        if lyv > 0 and cur == 0: return "omission"
        if lyv == 0 and cur > 0: return "initiation"
        if cur > lyv: return "increase"
        if cur < lyv: return "cut"
        return "same" if cur > 0 else "none both/unknown"
    b["div"] = [dv(c, x) for c, x in zip(b.dividend, b.div_ly)]
    return b


# ---------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True); D = ap.parse_args(argv).data
    px, k, R, B, bm, fipi, mts, ev = load(D)
    book = Book(px, k)
    reg = R.regime
    B = B.sort_values("valid_from")
    L = ["# Step 3: post-announcement drift (S2), mean reversion (S5), profit-taking vs deterioration", "",
         f"Data: adjusted daily prices to {CUT.date()} (holdout from {HOLD.date()} untouched). Costs 0.15% per side. "
         "Independent case = overlapping holding windows from the same stock counted once; groups under 30 independent cases are "
         "marked insufficient and no conclusion is drawn. Out-of-sample windows (2y train / 6m test): "
         + ", ".join(f"W{i+1} {a}..{b}" for i, (a, b) in enumerate(WINDOWS)) + ". Window cells show expectancy (independent cases).",
         "Beat buy-and-hold = mean trade return above the KSE-100 return over the same days. Beat random = expectancy above 95% of "
         "400 random draws of the same size from random entry days in the same stocks/regimes using the same exit rule.", ""]

    # ------------------------------------------------ 0. SBP dates
    mpc = ev[ev.category == "mpc"]
    L += ["## 0. SBP MPC dates and the surprise proxy", "",
          f"- sbp.org.pk (monetary-policy page, press-release index, KIBOR and T-bill pages) returns HTTP 403 to every automated route "
          "from this environment, and Business Recorder also refused. Per your rule, MPC dates that could not be checked against SBP are dropped.",
          f"- MPC rows: {len(mpc)}; marked verified: {int(mpc.verified.sum())}; verified and before the holdout cut: "
          f"{int((mpc.verified & (mpc.date < CUT)).sum())}. That is too few to test, so **no MPC event study is run in Step 3**, and MPC rows "
          "no longer feed the Stress regime or the deterioration event leg.",
          "- Surprise proxy (policy-rate change vs KIBOR/T-bill move in the prior week): **blocked**: no KIBOR or T-bill series was reachable. "
          "Not computed; labelled as missing rather than estimated.",
          "- The non-MPC events (IMF, budgets, elections, political shocks, May-2025 war) are also unverified against primary sources; they are "
          "used below only as a labelled sensitivity leg.", ""]

    # ------------------------------------------------ 1. profit-taking vs deterioration
    kc = k.close; kv = k.volume
    r5 = kc / kc.shift(5) - 1
    rally = kc.shift(5) / kc.shift(5).rolling(40).min() - 1
    volhi = kv.rolling(5).mean() > kv.rolling(20).mean()
    br = R.breadth.reindex(kc.index); brc = R.breadth_chg5.reindex(kc.index)
    mts5 = (mts / mts.shift(5) - 1).reindex(kc.index)
    mts_stress = mts5 < -0.05                                   # forced unwind of margin financing (MTS leg; 2024+ only)
    neg = ev[(ev.category != "mpc") & (ev.type == "unscheduled")]
    evd = pd.Series(False, index=kc.index)
    for d in neg.usable_from:
        evd |= (kc.index >= d) & (kc.index <= d + pd.Timedelta(days=7))
    dec = r5 <= -0.03
    pt = dec & (rally >= 0.10) & (br > 50) & volhi
    det_core = dec & ((br < 40) | (brc <= -15) | mts_stress.fillna(False))
    det = det_core | (dec & evd)
    f5 = kc.shift(-5) / kc - 1; f20 = kc.shift(-20) / kc - 1
    L += ["## 1. Index falls: profit-taking vs deterioration (loosened definitions)", "",
          "Profit-taking: KSE 5d <= -3% after a >= 10% rally over the prior 40 days, breadth > 50%, 5d volume above 20d average. "
          "Deterioration: same decline with breadth < 40% or breadth down >= 15 pts in 5 days, or MTS book down > 5% in 5 days (2024+), "
          "or an unscheduled negative event in the past 5 sessions (unverified list, sensitivity). Episodes = runs of signal days separated by > 5 sessions.", "",
          "| Signature | Signal days | Episodes (independent) | KSE +5d | +5d up | KSE +20d | +20d up | Verdict |", "|---|---|---|---|---|---|---|---|"]
    for lab, m in (("Profit-taking", pt), ("Deterioration (breadth/MTS only)", det_core), ("Deterioration incl. event leg", det),
                   ("Both flags same day", pt & det), ("All 5d <= -3% falls", dec)):
        m = m.fillna(False) & (kc.index < CUT)
        dd = kc.index[m]
        ep = 0 if len(dd) == 0 else 1 + int((np.diff(np.searchsorted(kc.index, dd)) > 5).sum())
        verdict = "insufficient evidence (<15 episodes)" if ep < 15 else ""
        L.append(f"| {lab} | {m.sum()} | {ep} | {f5[m].mean()*100:+.2f}% | {(f5[m]>0).mean()*100:.0f}% | {f20[m].mean()*100:+.2f}% | {(f20[m]>0).mean()*100:.0f}% | {verdict} |")

    # ------------------------------------------------ common context
    fs5 = fipi.rolling(5).sum()
    kret5 = (kc / kc.shift(5) - 1)

    def flow_flag(d, train_end):
        """Heavy foreign selling (5d sum in bottom quintile of training data) + local absorption (KSE 5d >= -1%), known at d."""
        hist = fs5[fs5.index < train_end].dropna()
        x = fs5[fs5.index <= d].dropna()
        if len(hist) < 60 or not len(x) or (d - x.index[-1]).days > 5: return np.nan
        q = hist.quantile(0.2)
        kk = kret5[kret5.index <= d]
        return bool(x.iloc[-1] <= q and kk.iloc[-1] >= -0.01)

    def bucket_of(sym, d):
        x = B[(B.symbol == sym) & (B.valid_from <= d)]
        return x.bucket.iloc[-1] if len(x) else "unlabelled"

    def ctx(df):
        df["regime"] = reg.reindex(df.sig).values
        df["win"] = [window_of(d) for d in df.entry]
        df = df.sort_values("sig")
        m = pd.merge_asof(df[["sig", "symbol"]].reset_index(), B.rename(columns={"valid_from": "sig"})[["sig", "symbol", "bucket"]].sort_values("sig"),
                          on="sig", by="symbol", direction="backward").set_index("index")
        df["bucket"] = m.bucket.reindex(df.index).fillna("unlabelled")
        ff = []
        for d, w in zip(df.sig, df.win):
            if w: ff.append(flow_flag(d, pd.Timestamp(WINDOWS[int(w[1]) - 1][0])))
            else: ff.append(np.nan)
        df["flow"] = ff
        return df

    # ------------------------------------------------ 2. S2 drift
    S = surprises(bm)
    pxi = px.set_index(["symbol", "date"])
    rows = []
    for r in S.itertuples():
        a = book.s.get(r.symbol)
        if a is None: continue
        i = np.searchsorted(a["d"], np.datetime64(r.meeting_date), side="right")   # first bar after meeting date
        if i >= len(a["d"]) or i < 11: continue
        sig = pd.Timestamp(a["d"][i - 1]); ent = pd.Timestamp(a["d"][i])
        if ent >= CUT or (ent - r.meeting_date).days > 7: continue
        try: q = pxi.loc[(r.symbol, sig)]
        except KeyError: continue
        if pd.isna(q.to20) or q.to20 < 2e6 or q.event_day: continue
        pre = a["c"][i - 1] / a["c"][i - 11] - 1 - (a["k"][i - 1] / a["k"][i - 11] - 1)
        rec = dict(symbol=r.symbol, sig=sig, entry=ent, i=i, yoy=r.yoy, qoq=r.qoq, div=r.div, liq=str(q.liq), rvol=q.rvol, pre10=pre)
        for h in (5, 10, 20):
            t = book.trade(r.symbol, i, h)
            rec[f"net{h}"], rec[f"kse{h}"] = (t[0], t[1]) if t else (np.nan, np.nan)
        rows.append(rec)
    E = ctx(pd.DataFrame(rows))
    E.to_pickle(f"{D}/s2_events.pkl")
    # random entries for S2: same stocks, random days (pool)
    def rand_pool(syms, hold, n=4000, regimes=None, rule=None):
        out = []; syms = list(syms)
        for _ in range(n * 3):
            s = syms[rng.integers(len(syms))]; a = book.s[s]
            if len(a["d"]) < 60: continue
            i = int(rng.integers(30, len(a["d"]) - 1))
            if pd.Timestamp(a["d"][i]) >= CUT: continue
            if regimes is not None and reg.get(pd.Timestamp(a["d"][i - 1])) not in regimes: continue
            t = rule(s, i) if rule else book.trade(s, i, hold)
            if t: out.append(t[0])
            if len(out) >= n: break
        return np.array(out)

    L += ["", "## 2. S2 post-announcement drift (enter t+1 open after board meeting; hold 5/10/20 days)", "",
          f"Announcements with prices (turnover >= PKR 2m/day, not an event day, entry before {CUT.date()}): {len(E)}. "
          "Surprise without consensus: (a) YoY EPS growth vs same quarter last year, (b) QoQ EPS change, (c) dividend vs same period last year."]
    pools = {h: rand_pool(E.symbol.unique(), h) for h in (5, 10, 20)}
    for h in (5, 10, 20):
        X = E.dropna(subset=[f"net{h}"]).copy(); X["net"] = X[f"net{h}"]; X["kse"] = X[f"kse{h}"]
        X["ind"] = independent(X, h)
        for col, title in (("yoy", "YoY EPS growth"), ("qoq", "QoQ EPS change"), ("div", "Dividend vs last year")):
            if col != "yoy" and h != 10: continue
            rws = [(f"{v}", stats(X[X[col] == v], pools[h])) for v in sorted(X[col].unique())]
            rws.append(("All announcements", stats(X, pools[h])))
            table(L, f"S2 by {title}: hold {h} days", rws)
    # by regime / liquidity / bucket for hold 10, best and worst YoY categories
    X = E.dropna(subset=["net10"]).copy(); X["net"] = X.net10; X["kse"] = X.kse10; X["ind"] = independent(X, 10)
    for col, title in (("regime", "regime"), ("liq", "liquidity bucket"), ("bucket", "stock bucket")):
        rws = []
        for v in sorted(X[col].dropna().astype(str).unique()):
            for cat in (">+25%", "turn to profit", "<-25%", "turn to loss"):
                y = X[(X[col].astype(str) == v) & (X.yoy == cat)]
                rws.append((f"{v} · YoY {cat}", stats(y, pools[10], hint=(v == "CONTRARIAN"))))
        table(L, f"S2 (hold 10d) by {title} x YoY surprise", rws)
    # pre-announcement run-up
    L += ["", "### Pre-announcement run-up (10 sessions before the meeting, return vs KSE)", "",
          "| YoY category | n | Mean run-up vs KSE | Post 10d net (run-up > +5%) | n | Post 10d net (run-up < -5%) | n |", "|---|---|---|---|---|---|---|"]
    for cat in sorted(X.yoy.unique()):
        y = X[X.yoy == cat]; up = y[y.pre10 > .05]; dn = y[y.pre10 < -.05]
        L.append(f"| {cat} | {len(y)} | {y.pre10.mean()*100:+.2f}% | {up.net.mean()*100:+.2f}% | {len(up)} | {dn.net.mean()*100:+.2f}% | {len(dn)} |")
    cc = X[["pre10", "net"]].dropna().rank().corr().iloc[0, 1]
    L.append(f"- Rank correlation run-up vs post-10d return: {cc:+.3f}.")
    # flow overlay
    L += ["", "### Foreign-flow overlay on S2 (heavy foreign selling + local absorption at signal; thresholds from each training window)", "",
          "| Window | All S2 (YoY >+25% or turn to profit) exp / n | With flow flag exp / n | Without flag exp / n |", "|---|---|---|---|"]
    good = X[X.yoy.isin([">+25%", "turn to profit"])]
    for w in ("W1", "W2", "W3", "W4"):
        y = good[good.win == w]; f = y[y.flow == True]; nf = y[y.flow == False]
        L.append(f"| {w} | {y.net.mean()*100:+.2f}% / {len(y)} | {f.net.mean()*100:+.2f}% / {len(f)} | {nf.net.mean()*100:+.2f}% / {len(nf)} |")

    # S2 grid: stop x target x volume (hold 10)
    L += ["", "### S2 grid (YoY >+25% or turn to profit; 10-day time stop): stop x target x signal-day volume", ""] + HDR
    gi = good.reset_index(drop=True)
    for stop in (None, 0.05, 0.08):
        for tgt in (None, 0.05, 0.10):
            for vol in ("any", "rvol>=1.5"):
                sub = gi if vol == "any" else gi[gi.rvol >= 1.5]
                res = [book.trade(s, i, 10, stop=stop, target=tgt) for s, i in zip(sub.symbol, sub.i)]
                Y = sub.assign(net=[t[0] if t else np.nan for t in res], kse=[t[1] if t else np.nan for t in res]).dropna(subset=["net"])
                Y["ind"] = independent(Y, 10)
                rp = rand_pool(E.symbol.unique(), 10, n=1500, rule=lambda s, i: book.trade(s, i, 10, stop=stop, target=tgt))
                L.append(fmt_row(f"stop {stop or 'none'} · target {tgt or 'none'} · {vol}", stats(Y, rp)))

    # ------------------------------------------------ 3. S5 mean reversion
    px["r3"] = px.groupby("symbol").close.transform(lambda s: s / s.shift(3) - 1)
    px["r5"] = px.groupby("symbol").close.transform(lambda s: s / s.shift(5) - 1)
    px["reg"] = reg.reindex(px.date).values
    px["news"] = False
    bmk = set()
    for r in bm.itertuples():
        for dd in range(0, 3): bmk.add((r.symbol, r.meeting_date + pd.Timedelta(days=dd)))
    px["news"] = [(s, d) in bmk for s, d in zip(px.symbol, px.date)]
    excl = px.ex_day | px.event_day
    # any ex/event day in the 5d drop window -> exclude
    px["excl5"] = excl.groupby(px.symbol).transform(lambda s: s.rolling(5, min_periods=1).max().astype(bool))
    base = (~px.excl5) & (px.to20 >= 5e6) & px.reg.isin(["Bull", "Neutral"])
    sigs = {"1d <= -7%": base & (px.ret <= -0.07) & ~px.dn_lock_hist,
            "3d <= -10%": base & (px.r3 <= -0.10) & ~px.dn_lock_hist,
            "5d <= -15%": base & (px.r5 <= -0.15) & ~px.dn_lock_hist,
            "Lower-circuit lock day": base & px.dn_lock_hist}
    L += ["", "## 3. S5 mean reversion after sharp drops (Bull/Neutral regimes; ex-days, bonus/rights, dividend and flagged +-30% days excluded)", "",
          "Entry next open. Base exit: 50% retrace of the drop (target), stop below the signal-day low, 5-day time stop. "
          "News proxy = board meeting in the 3 days to the signal (Investify titles only cover Jul-2025+, so not used pre-holdout). "
          "Circuit-lock drops are separate; an exit falling on a locked-down bar fills at the next open (trap counted)."]
    S5 = []
    for lab, m in sigs.items():
        x = px[m]
        for r in x.itertuples():
            a = book.s[r.symbol]; i = a["idx"].get(np.datetime64(r.date))
            if i is None or i + 1 >= len(a["d"]): continue
            look = {"1d <= -7%": 1, "3d <= -10%": 3, "5d <= -15%": 5, "Lower-circuit lock day": 1}[lab]
            hi = a["c"][max(0, i - look)]
            S5.append(dict(sig_type=lab, symbol=r.symbol, sig=r.date, entry=pd.Timestamp(a["d"][i + 1]), i=i + 1, drop_hi=hi, low=a["l"][i],
                           close=a["c"][i], news=r.news, rvol=r.rvol, liq=str(r.liq)))
    F = ctx(pd.DataFrame(S5))

    def s5_rule(r, tgt_frac, stop_mode, hold=5):
        tp = r.close + tgt_frac * (r.drop_hi - r.close) if tgt_frac else None
        return book.trade(r.symbol, r.i, hold, stop=stop_mode, low_ref=r.low, tgt_px=tp)

    def s5_run(sub, tgt=0.5, stop="low"):
        res = [s5_rule(r, tgt, stop) for r in sub.itertuples()]
        Y = sub.assign(net=[t[0] if t else np.nan for t in res], kse=[t[1] if t else np.nan for t in res],
                       trap=[t[3] if t else False for t in res]).dropna(subset=["net"])
        Y["ind"] = independent(Y, 5); return Y

    def s5_rand(tgt, stop, n=1500):
        out = []
        syms = F.symbol.unique()
        while len(out) < n:
            s = syms[rng.integers(len(syms))]; a = book.s[s]
            if len(a["d"]) < 40: continue
            i = int(rng.integers(10, len(a["d"]) - 2))
            if pd.Timestamp(a["d"][i]) >= CUT or reg.get(pd.Timestamp(a["d"][i])) not in ("Bull", "Neutral"): continue
            hi = a["c"][i - 1]; cl = a["c"][i]; tp = cl + tgt * abs(hi - cl) if tgt else None
            t = book.trade(s, i + 1, 5, stop=stop, low_ref=a["l"][i], tgt_px=tp if tp and tp > cl * 1.001 else (cl * 1.02 if tgt else None))
            if t: out.append(t[0])
        return np.array(out)

    rp = s5_rand(0.5, "low")
    base_res = s5_run(F)
    rws = []
    for lab in sigs:
        for nw, nl in ((False, "no news"), (True, "news-driven proxy")):
            y = base_res[(base_res.sig_type == lab) & (base_res.news == nw)]
            rws.append((f"{lab} · {nl}", stats(y, rp)))
    table(L, "S5 base rule by drop type", rws)
    lc = base_res[base_res.sig_type == "Lower-circuit lock day"]
    L.append(f"- Exit trapped by a lower lock: {int(lc.trap.sum())} of {len(lc)} circuit-drop trades; {int(base_res[base_res.sig_type != 'Lower-circuit lock day'].trap.sum())} of {len(base_res[base_res.sig_type != 'Lower-circuit lock day'])} other drops.")
    nn = base_res[~base_res.news]
    for col, title in (("regime", "regime"), ("liq", "liquidity"), ("bucket", "stock bucket")):
        rws = [(f"{v}", stats(nn[nn[col].astype(str) == v], rp, hint=(v == "CONTRARIAN"))) for v in sorted(nn[col].dropna().astype(str).unique())]
        table(L, f"S5 (no-news drops, all types) by {title}", rws)
    L += ["", "### Foreign-flow overlay on S5 (no-news drops)", "", "| Window | All exp / n | With flow flag exp / n | Without flag exp / n |", "|---|---|---|---|"]
    for w in ("W1", "W2", "W3", "W4"):
        y = nn[nn.win == w]; f = y[y.flow == True]; nf = y[y.flow == False]
        L.append(f"| {w} | {y.net.mean()*100:+.2f}% / {len(y)} | {f.net.mean()*100:+.2f}% / {len(f)} | {nf.net.mean()*100:+.2f}% / {len(nf)} |")
    # S5 grid
    L += ["", "### S5 grid (no-news drops, non-circuit): stop x target x signal-day volume; 5-day time stop", ""] + HDR
    nc = F[(~F.news) & (F.sig_type != "Lower-circuit lock day")].reset_index(drop=True)
    for stop, sl in ((None, "none"), ("low", "below signal low"), (0.05, "-5% from entry")):
        for tgt, tl in ((0.25, "25% retrace"), (0.5, "50% retrace"), (1.0, "100% retrace"), (None, "none (time exit)")):
            rp2 = s5_rand(tgt, stop, n=1000)
            for vol in ("any", "rvol>=2", "rvol<2"):
                sub = nc if vol == "any" else nc[nc.rvol >= 2] if vol == "rvol>=2" else nc[nc.rvol < 2]
                L.append(fmt_row(f"stop {sl} · target {tl} · {vol}", stats(s5_run(sub, tgt, stop), rp2)))

    open(f"{ROOT}/research/psx/step3_drift_meanrev.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
