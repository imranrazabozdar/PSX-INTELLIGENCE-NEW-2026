"""Fingerprint miner: reverse-engineer the pre-move "signs" of big PSX moves.

Pipeline
  1. Label every (symbol, day) by what happened NEXT: did price reach +TARGET
     within HORIZON bars (entry = next open)?  (--side down: fall by TARGET.)
  2. Compute a library of boolean "signs" using only data up to that day
     (volatility, volume, structure, trend, momentum, candles, context).
  3. Search all combinations of 1..MAX_K signs on the TRAIN period; keep those
     whose hit-rate clearly beats the base rate with enough distinct symbols.
  4. Walk-forward: re-score the survivors on the later TEST period they never
     saw, with a realistic trade (stop-loss, horizon exit). Only rules that
     still beat the base rate out-of-sample are reported as fingerprints.

Usage
  python analysis/fingerprint_miner.py prices.csv            # symbol,date,open,high,low,close,volume
  python analysis/fingerprint_miner.py prices.csv --side down --target 0.2
Money-flow oscillators (CMF/MFI/EFI) are intentionally not used as signs.
"""
import argparse, itertools
import numpy as np, pandas as pd


# ---------------------------------------------------------------- signs
def signs_for_symbol(g):
    g = g.sort_values("date").reset_index(drop=True)
    o, h, l, c, v = g.open, g.high, g.low, g.close, g.volume
    S = {}
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean()
    ma20, sd20 = c.rolling(20).mean(), c.rolling(20).std()
    bbw = 4 * sd20 / ma20
    kc_w = 3 * atr / ma20
    medv = v.shift(1).rolling(20).median().replace(0, np.nan)
    rvol = v / medv
    rng = (h - l).replace(0, np.nan)
    clv = ((c - l) / rng).fillna(0.5)
    ret1 = c / pc - 1
    hi20, lo20 = h.shift(1).rolling(20).max(), l.shift(1).rolling(20).min()
    hi40, lo40 = h.shift(1).rolling(40).max(), l.shift(1).rolling(40).min()
    ema9, ema21, ema50 = (c.ewm(span=s, adjust=False).mean() for s in (9, 21, 50))
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1/14).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/14).mean()
    rsi = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    obv = (np.sign(d).fillna(0) * v).cumsum()
    def recent(x, n): return x.astype(float).shift(1).rolling(n).max().fillna(0).astype(bool)

    # volatility / compression
    bbq = bbw.rolling(40, min_periods=40).rank(pct=True)
    S["sqz_bb_now"] = bbq <= 0.2
    S["sqz_bb_recent10"] = recent(bbq <= 0.2, 10)
    S["sqz_bb_in_kc"] = (bbw < kc_w)
    S["atr_contracting"] = atr < atr.shift(10) * 0.8
    S["range20_tight"] = (hi20 / lo20 - 1) <= 0.12
    S["range40_tight"] = (hi40 / lo40 - 1) <= 0.25
    # volume
    for k in (2, 5, 10, 20):
        S[f"rvol_ge{k}"] = rvol >= k
    S["vol_dryup_recent"] = recent(rvol <= 0.4, 10)
    S["vol_rising5"] = v.rolling(5).mean() > 1.5 * v.shift(5).rolling(20).mean()
    S["updown_vol_bull"] = (v.where(d > 0, 0).rolling(20).sum() > 1.5 * v.where(d < 0, 0).rolling(20).sum())
    S["obv_up_price_flat"] = (obv > obv.shift(20)) & ((c / c.shift(20) - 1).abs() < 0.05)
    # structure
    S["brk_hi20"] = c > hi20
    S["brk_hi40"] = c > hi40
    S["near_hi40"] = (c >= hi40 * 0.97) & (c <= hi40)
    S["spring_recent15"] = recent((l < lo40) & (c > lo40), 15)
    S["undercut_lo20_today"] = (l < lo20) & (c > lo20)
    S["higher_low"] = l.rolling(10).min() > l.shift(10).rolling(10).min()
    S["off_52w_low_lt20"] = c <= l.rolling(250, min_periods=60).min() * 1.2
    S["gap_up"] = o > h.shift(1)
    # trend
    S["ema_stack_bull"] = (ema9 > ema21) & (ema21 > ema50)
    S["above_ema50"] = c > ema50
    S["ema9_x_up"] = (ema9 > ema21) & (ema9.shift(1) <= ema21.shift(1))
    S["downtrend_60"] = c < c.shift(60) * 0.85
    # momentum
    S["rsi_lt35"] = rsi < 35
    S["rsi_50_65"] = (rsi >= 50) & (rsi <= 65)
    S["rsi_gt70"] = rsi > 70
    S["rsi_x50_up"] = (rsi > 50) & (rsi.shift(1) <= 50)
    S["roc5_gt10"] = c / c.shift(5) - 1 > 0.10
    # candles
    S["strong_close"] = clv >= 0.75
    S["big_up_day"] = ret1 >= 0.05
    S["circuit_up"] = ret1 >= 0.095
    S["bull_engulf"] = (c > o) & (c.shift(1) < o.shift(1)) & (c >= o.shift(1)) & (o <= c.shift(1))
    S["hammer"] = ((np.minimum(o, c) - l) >= 2 * (c - o).abs()) & (clv >= 0.6)
    S["inside_day"] = (h < h.shift(1)) & (l > l.shift(1))
    # price level
    S["px_lt10"] = c < 10
    S["px_10_50"] = (c >= 10) & (c < 50)
    S["px_ge50"] = c >= 50

    out = pd.DataFrame({k: s.fillna(False).astype(bool) for k, s in S.items()})
    out["symbol"], out["date"] = g.symbol.values, g.date.values
    out["turn20"] = (c * v).shift(1).rolling(20).median().values
    out["ret1"] = ret1.values
    # forward outcome: entry next open
    ent = o.shift(-1)
    out["entry"] = ent.values
    out["_h"], out["_l"], out["_c"] = h.values, l.values, c.values
    out["valid"] = (np.arange(len(g)) >= 60)
    return out


def forward_labels(f, horizon, target, side, stop):
    res = []
    for _, g in f.groupby("symbol", sort=False):
        H, L, C, E = g._h.values, g._l.values, g._c.values, g.entry.values
        n = len(g); hit = np.full(n, np.nan); tr = np.full(n, np.nan)
        for i in range(n - horizon - 1):
            e = E[i]
            if not e or np.isnan(e): continue
            hh, ll = H[i+1:i+1+horizon], L[i+1:i+1+horizon]
            if side == "up":
                hit[i] = float(hh.max() >= e * (1 + target))
                # trade: first of stop / target / horizon-close (stop assumed first if same bar)
                r = C[i+horizon] / e - 1
                for a, b in zip(hh, ll):
                    if b <= e * (1 - stop): r = -stop; break
                    if a >= e * (1 + target): r = target; break
            else:
                hit[i] = float(ll.min() <= e * (1 - target))
                r = 1 - C[i+horizon] / e
                for a, b in zip(hh, ll):
                    if a >= e * (1 + stop): r = -stop; break
                    if b <= e * (1 - target): r = target; break
            tr[i] = r
        res.append(pd.DataFrame({"hit": hit, "trade": tr}, index=g.index))
    return pd.concat(res)


# ---------------------------------------------------------------- mining
def mine(X, y, sym, names, max_k, min_sup, min_syms, base):
    Xb = X.astype(bool)
    cand = []
    sym_codes = pd.factorize(sym)[0]
    idx1 = [np.flatnonzero(Xb[:, j]) for j in range(Xb.shape[1])]
    for k in range(1, max_k + 1):
        for combo in itertools.combinations(range(Xb.shape[1]), k):
            m = Xb[:, combo[0]].copy()
            for j in combo[1:]:
                m &= Xb[:, j]
            n = int(m.sum())
            if n < min_sup: continue
            p = y[m].mean()
            if p < base * 1.5: continue
            ns = len(np.unique(sym_codes[m]))
            if ns < min_syms: continue
            # Wilson lower bound -> penalises small samples
            z = 1.96; lb = (p + z*z/(2*n) - z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))) / (1 + z*z/n)
            cand.append((lb, p, n, ns, combo))
    cand.sort(reverse=True)
    return cand


def dedupe_trades(sub, cooldown):
    sub = sub.sort_values(["symbol", "date"])
    keep, last = [], {}
    for i, (s, d) in enumerate(zip(sub.symbol.values, sub.date.values)):
        if s in last and (d - last[s]) < np.timedelta64(cooldown, "D"): continue
        last[s] = d; keep.append(i)
    return sub.iloc[keep]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--side", choices=["up", "down"], default="up")
    ap.add_argument("--target", type=float, default=0.20)
    ap.add_argument("--horizon", type=int, default=20)
    ap.add_argument("--stop", type=float, default=0.10)
    ap.add_argument("--max-k", type=int, default=3)
    ap.add_argument("--train-frac", type=float, default=0.6)
    ap.add_argument("--min-sup", type=int, default=15)
    ap.add_argument("--min-syms", type=int, default=5)
    ap.add_argument("--min-turnover", type=float, default=5e5)
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--out", default="fingerprints.csv")
    a = ap.parse_args()

    df = pd.read_csv(a.csv, parse_dates=["date"])
    for col in "open high low close volume".split(): df[col] = pd.to_numeric(df[col])
    f = pd.concat([signs_for_symbol(g) for _, g in df.groupby("symbol")], ignore_index=True)
    f = f.join(forward_labels(f, a.horizon, a.target, a.side, a.stop))
    f = f[f.valid & f.hit.notna() & (f.turn20 >= a.min_turnover)].reset_index(drop=True)
    names = [c for c in f.columns if f[c].dtype == bool and c != "valid"]

    dates = np.sort(f.date.unique()); cut = dates[int(len(dates) * a.train_frac)]
    tr, te = f[f.date < cut], f[f.date >= cut]
    base_tr, base_te = tr.hit.mean(), te.hit.mean()
    print(f"rows={len(f)} symbols={f.symbol.nunique()} train<{str(cut)[:10]}<=test")
    print(f"base hit-rate ({a.side} {a.target:.0%} in {a.horizon}d): train {base_tr:.3f}  test {base_te:.3f}")
    print(f"train events={int(tr.hit.sum())}  test events={int(te.hit.sum())}  signs={len(names)}")

    cand = mine(tr[names].values, tr.hit.values, tr.symbol.values, names,
                a.max_k, a.min_sup, a.min_syms, base_tr)
    print(f"candidate rules passing train filters: {len(cand)}")

    rows, seen = [], []
    for lb, p, n, ns, combo in cand:
        # skip near-duplicates (rule whose signal set is a superset of an already kept one)
        if any(set(s) <= set(combo) for s in seen): continue
        m_te = np.ones(len(te), bool)
        for j in combo: m_te &= te[names[j]].values
        sub = te[m_te]
        trades = dedupe_trades(sub, a.horizon)
        rows.append(dict(rule=" & ".join(names[j] for j in combo), k=len(combo),
            train_n=n, train_syms=ns, train_hit=p, train_lift=p / base_tr,
            test_n=len(sub), test_syms=sub.symbol.nunique(),
            test_hit=sub.hit.mean() if len(sub) else np.nan,
            test_lift=(sub.hit.mean() / base_te) if len(sub) and base_te else np.nan,
            test_trades=len(trades), test_avg_trade=trades.trade.mean() if len(trades) else np.nan,
            test_win=(trades.trade > 0).mean() if len(trades) else np.nan,
            examples=", ".join(f"{s}@{str(d)[:10]}" for s, d in
                               trades[trades.hit == 1][["symbol", "date"]].head(4).values)))
        seen.append(combo)
        if len(rows) >= a.top * 4: break
    R = pd.DataFrame(rows)
    if R.empty:
        print("no rules survived the train filters"); return
    R["survives"] = (R.test_lift >= 1.5) & (R.test_trades >= 5) & (R.test_avg_trade > 0)
    R = R.sort_values(["survives", "test_lift"], ascending=False)
    R.to_csv(a.out, index=False)
    pd.set_option("display.width", 250, "display.max_colwidth", 70)
    print(f"\n=== TOP RULES (train-mined, test-checked) -> {a.out} ===")
    print(R.head(a.top).round(3).drop(columns=["examples"]).to_string(index=False))
    print("\n=== examples of surviving fingerprints (test-period hits) ===")
    for _, r in R[R.survives].head(10).iterrows():
        print(f"- {r.rule}\n    {r.examples}")
    print(f"\nsurvivors: {int(R.survives.sum())} / {len(R)} evaluated")


if __name__ == "__main__":
    main()
