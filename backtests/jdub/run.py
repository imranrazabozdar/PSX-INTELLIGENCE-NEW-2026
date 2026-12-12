"""Event-driven backtest of Jdub Strategy A (3-bar) and Strategy B (entry models 1-3) on PSX 5-minute data.
Usage: python -m backtests.jdub.run --m5-dir DIR --prices CSV --indices CSV --kse-m5 PKL [--tol 0.25 --window 20 --k 2] --out trades.parquet
"""
import argparse, glob, os, sys
from multiprocessing import Pool
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from data import load_m5, resample                      # noqa: E402
from levels import pivots, trend, old_swings            # noqa: E402
from signals import find_break, three_bar, two_bar, rejection, confirmation, limit_fill   # noqa: E402
from execution import simulate                          # noqa: E402

TICK = 0.01
STACKS = {"A1": (15, 60), "A2": (5, 15)}                 # exec minutes, location minutes (A3 needs 1m data: not available)
G = {}


def mirror(df):
    m = df.copy()
    m["open"], m["close"] = -df.open, -df.close
    m["high"], m["low"] = -df.low, -df.high
    return m


def daily_trend_map(D, k, look=30):
    out = {}
    h, l = D.high.values, D.low.values
    for i in range(1, len(D)):
        a = max(0, i - look)
        out[D.date.iloc[i]] = trend(h[a:i], l[a:i], k) if i - a > 2 * k + 2 else "neutral"
    return out


def process(sym):
    P = G["P"]
    b = load_m5(os.path.join(P["m5_dir"], sym + ".pkl"))
    b = b[(b.ts.dt.time >= pd.Timestamp("09:15").time())]          # regular session only (feed has no pre-open bars)
    D = G["px"].get(sym)
    if D is None or len(b) < 500: return []
    D = D.copy(); D["tv20"] = (D.close * D.volume).rolling(20).mean().shift(1)
    D["v20"] = D.volume.rolling(20).mean().shift(1)
    D["e9"], D["e21"] = D.close.ewm(span=9).mean(), D.close.ewm(span=21).mean()
    D["agg_ema"] = ((D.close > D.e9) & (D.close > D.e21) & (D.e9 > D.e9.shift(1)) & (D.e21 > D.e21.shift(1))).shift(1)
    dctx = D.set_index("date")[["tv20", "v20", "agg_ema"]]
    idx = G["kse_chg"]; reg = G["regime"]
    rows = []
    for side in ("long", "short"):
        sgn = 1 if side == "long" else -1
        bb = b if side == "long" else mirror(b)
        DD = D if side == "long" else mirror(D)
        dtr = daily_trend_map(DD.reset_index(drop=True), P["k"])
        h1 = resample(bb, 60)
        for stack, (em, lm) in STACKS.items():
            E = bb.copy() if em == 5 else resample(bb, em)
            if em == 5: E["end"] = E.ts + pd.Timedelta(minutes=5)
            E = E.reset_index(drop=True)
            Lc = resample(bb, lm)
            o, h, l, c = (E[x].values.astype(float) for x in ("open", "high", "low", "close"))
            vol = E.volume.values.astype(float)
            pc = np.r_[c[0], c[:-1]]
            tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
            atr = pd.Series(tr).rolling(14, min_periods=5).mean().values
            body = abs(c - o); avgb = pd.Series(body).rolling(20, min_periods=10).mean().shift(1).values
            days = E.date.values; uniq, day_id = np.unique(days, return_inverse=True)
            first = np.r_[0, np.flatnonzero(np.diff(day_id)) + 1]; lastp = np.r_[first[1:], len(E)]
            run_hi = np.empty_like(h); run_lo = np.empty_like(l); cumv = np.empty_like(vol)
            for a, z in zip(first, lastp):
                run_hi[a:z] = np.maximum.accumulate(h[a:z]); run_lo[a:z] = np.minimum.accumulate(l[a:z])
                cumv[a:z] = np.cumsum(vol[a:z])
            # circuit: +-10% of previous session close (original price space), locked bar = no range at the limit
            prevc = np.zeros(len(E))
            for di, (a, z) in enumerate(zip(first, lastp)):
                prevc[a:z] = abs(c[first[di - 1]:lastp[di - 1]][-1]) if di else np.nan
            ac = abs(c); lock_hi = (h == l) & (ac >= prevc * 1.099); lock_lo = (h == l) & (ac <= prevc * 0.901)
            lock_up, lock_dn = (lock_hi, lock_lo) if side == "long" else (lock_lo, lock_hi)
            _, epl = pivots(h, l, P["k"])
            for di in range(1, len(uniq)):
                a, z = first[di], lastp[di]
                if z - a < 6: continue
                d = pd.Timestamp(uniq[di]); s0t = E.ts.iloc[a]
                pa, pz = first[di - 1], lastp[di - 1]
                PDH, PDL, PDC = h[pa:pz].max(), l[pa:pz].min(), c[pz - 1]
                td = dtr.get(d, "neutral")
                t1h = trend(*(lambda x: (x.high.values, x.low.values))(h1[h1.end <= s0t].tail(30)), P["k"])
                if td == "up": dmode = "clear"
                elif td == "neutral" and t1h == "up": dmode = "fallback"
                else: continue
                ctx = dctx.loc[d] if d in dctx.index else None
                tv20 = float(ctx.tv20) if ctx is not None and ctx.tv20 == ctx.tv20 else np.nan
                if not (tv20 >= P["min_liq"]): continue
                swings = old_swings(Lc, s0t, P["k"], 60)
                lv = [("PDH", PDH), ("PDL", PDL), ("PDC", PDC), ("OP", o[a])] + swings
                for orm in (5, 15, 30):
                    ob = E[(E.index >= a) & (E.index < z) & (E.ts < s0t + pd.Timedelta(minutes=orm))]
                    if len(ob) and (E.end.iloc[ob.index[-1]] - s0t) <= pd.Timedelta(minutes=max(orm, em)):
                        lv += [(f"OR{orm}_H", ob.high.max()), (f"OR{orm}_L", ob.low.min())]
                allpx = sorted(set(round(x, 4) for _, x in lv))
                for name, L in lv:
                    if name.startswith("OR"):
                        orm = int(name[2:].split("_")[0]); s = a + int(((E.ts.iloc[a:z] - s0t) < pd.Timedelta(minutes=max(orm, em))).sum())
                    elif name == "OP": s = a + 1
                    else: s = a
                    if s >= z - 2: continue
                    bi = find_break(c, L, s, z, c[s - 1])
                    if bi is None: continue
                    tol = P["tol"] * atr[bi]; wend = min(bi + 1 + P["window"], z)
                    base = dict(symbol=sym, side=side, stack=stack, dmode=dmode, level=name, level_px=L * sgn, date=d.date(),
                                break_ts=E.ts.iloc[bi], disp=float(body[bi] / avgb[bi]) if avgb[bi] > 0 else np.nan,
                                tv20=tv20, year=d.year, regime=reg.get(d, "NA"),
                                agg_ema=bool(ctx.agg_ema) if ctx is not None and ctx.agg_ema == ctx.agg_ema else False,
                                v20=float(ctx.v20) if ctx is not None else np.nan)

                    def go(strat, var, j, entry, stop, same, extra, tgt_set):
                        if j is None or lock_up[j]: return
                        if P["stop_pct"]: stop = entry - abs(entry) * P["stop_pct"]      # fixed-% stop variant
                        if entry <= stop: return
                        R = entry - stop; hod = run_hi[j]
                        mins = int((E.ts.iloc[j] - s0t).total_seconds() // 60)
                        ret_open = (abs(c[j]) / abs(o[a]) - 1) * sgn
                        kc = idx.get((d, E.end.iloc[j] - pd.Timedelta(minutes=5)), np.nan)
                        tags = dict(rs=bool(ret_open * sgn > (kc if sgn == 1 else -kc)) if kc == kc else None,
                                    highvol=bool(cumv[j] > base["v20"]) if base["v20"] == base["v20"] else False,
                                    inside=bool(run_hi[j] <= PDH and run_lo[j] >= PDL), rr_hod=(hod - entry) / R)
                        for tname, (tgt, half) in tgt_set(entry, R, hod).items():
                            for hold in (1, 5):
                                px, jx, why, locks = simulate(o, h, l, c, day_id, lock_dn, j, entry, stop, tgt, same, hold, half)
                                rows.append(dict(base, strat=strat, var=var, target=tname, hold=hold, entry_ts=E.ts.iloc[j],
                                                 entry_min=mins, entry=entry * sgn, stop=stop * sgn, R_px=R,
                                                 tgt_px=(tgt * sgn if tgt is not None else np.nan), exit=px * sgn,
                                                 exit_ts=E.ts.iloc[jx], reason=why, locks=locks, R_gross=(px - entry) / R,
                                                 ent_abs=abs(entry), ex_abs=abs(px), slip_e=extra.get("slip_e", 1),
                                                 slip_x=0 if why == "TARGET" else 1, **tags, **{k_: v for k_, v in extra.items() if k_ != "slip_e"}))

                    def tA(entry, R, hod):
                        nxt = [x for x in allpx if x > entry + 0.05 * R]
                        return {"T1_2R": (entry + 2 * R, None), "T2_HOD": (None, hod if hod > entry else None),
                                "T3_NEXT": (nxt[0] if nxt else None, None)}

                    def tB(entry, R, hod):
                        return {"2R": (entry + 2 * R, None), "HOD": (hod if hod > entry else None, None)}

                    if name in ("PDH", "PDL", "PDC", "OP") or name.startswith("SWING"):
                        pt = three_bar(o, h, l, c, L, tol, bi, wend, run_lo)
                        if pt:
                            j1, j2, j3 = pt["j1"], pt["j2"], pt["j3"]
                            ex = dict(very=pt["very"], big_bar1=bool(body[j1] > 1.5 * avgb[j1]) if avgb[j1] > 0 else False,
                                      **{f"b{n}_{f}": float(arr[jj]) * (sgn if f != "x" else 1)
                                         for n, jj in ((1, j1), (2, j2), (3, j3)) for f, arr in (("o", o), ("h", h), ("l", l), ("c", c))})
                            if sgn == -1:   # mirrored H/L swap back to real prices
                                for n in (1, 2, 3): ex[f"b{n}_h"], ex[f"b{n}_l"] = ex[f"b{n}_l"], ex[f"b{n}_h"]
                            st3 = min(l[j1], l[j2], l[j3]) - TICK; st2 = min(l[j1], l[j2]) - TICK
                            if c[j3] >= run_hi[j3] - 0.1 * atr[j3]:
                                if j3 + 1 < z and c[j3 + 1] > h[j3]: go("A", "E1", j3 + 1, c[j3 + 1], st3, False, ex, tA)
                            else:
                                go("A", "E1", j3, c[j3], st3, False, ex, tA)
                        tb = two_bar(h, l, c, L, tol, bi, wend)
                        if tb:
                            k1, k2 = tb; st2 = min(l[k1], l[k2]) - TICK
                            ex2 = dict(big_bar1=bool(body[k1] > 1.5 * avgb[k1]) if avgb[k1] > 0 else False)
                            go("A", "E2", k2, c[k2], st2, False, ex2, tA)
                            if dmode == "clear" and name in ("PDH", "PDL") and k2 + 1 < z:
                                trig = h[k2] + TICK
                                if h[k2 + 1] >= trig: go("A", "E3", k2 + 1, max(trig, o[k2 + 1]), st2, True, dict(ex2), tA)
                    if P["strats"] != "A" and (name in ("PDH", "PDL") or name.startswith("OR") or name.startswith("SWING")):
                        tagc = dict(no_disp=bool(base["disp"] < P["disp"]) if base["disp"] == base["disp"] else True)
                        f = limit_fill(l, L, bi, wend)
                        if f is not None:
                            sl = [p for p in epl if p + P["k"] <= bi]
                            if sl and l[sl[-1]] - TICK < L:
                                go("B", "M1", f, min(L, o[f]), l[sl[-1]] - TICK, True, dict(tagc, slip_e=0), tB)
                        r = rejection(o, h, l, c, L, tol, bi, wend)
                        if r is not None:
                            go("B", "M2", r, c[r], l[r] - TICK, False, tagc, tB)
                            jc = confirmation(h, c, r, z)
                            if jc is not None:
                                go("B", "M3", jc, c[jc], l[jc - 1] - TICK, False, tagc, tB)
    return rows


def init(P, px, kse_chg, regime):
    G.update(P=P, px=px, kse_chg=kse_chg, regime=regime)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--m5-dir", required=True); ap.add_argument("--prices", required=True)
    ap.add_argument("--indices", required=True); ap.add_argument("--kse-m5", required=True)
    ap.add_argument("--tol", type=float, default=0.25); ap.add_argument("--window", type=int, default=20)
    ap.add_argument("--k", type=int, default=2); ap.add_argument("--disp", type=float, default=1.5)
    ap.add_argument("--min-liq", type=float, default=0.0, help="pre-filter (PKR); 0 = keep all, filter later")
    ap.add_argument("--strats", default="AB"); ap.add_argument("--stop-pct", type=float, default=0.0); ap.add_argument("--symbols", default=""); ap.add_argument("--out", required=True); ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args(argv)
    px = pd.read_csv(a.prices, parse_dates=["date"]).sort_values(["symbol", "date"])
    pxd = {s: g.reset_index(drop=True) for s, g in px.groupby("symbol")}
    ix = pd.read_csv(a.indices, parse_dates=["date"]); k = ix[ix.symbol == "KSE 100"].set_index("date").close.sort_index()
    regime = (k > k.rolling(200).mean()).map({True: "KSE>SMA200", False: "KSE<SMA200"}).shift(1).dropna().to_dict()
    km = pd.read_pickle(a.kse_m5); km["date"] = km.ts.dt.normalize()
    km["chg"] = km.c / km.groupby("date").o.transform("first") - 1
    kse_chg = {(d, t): v for d, t, v in zip(km.date, km.ts, km.chg)}
    syms = a.symbols.split(",") if a.symbols else sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(a.m5_dir, "*.pkl")))
    P = dict(m5_dir=a.m5_dir, tol=a.tol, window=a.window, k=a.k, disp=a.disp, min_liq=a.min_liq, strats=a.strats, stop_pct=a.stop_pct)
    with Pool(a.procs, initializer=init, initargs=(P, pxd, kse_chg, regime)) as pool:
        out = []
        for i, r in enumerate(pool.imap_unordered(process, syms)):
            out += r
            if (i + 1) % 25 == 0: print(f"{i+1}/{len(syms)} symbols, {len(out):,} trade rows", flush=True)
    T = pd.DataFrame(out); T.to_pickle(a.out); print("saved", len(T), a.out)


if __name__ == "__main__":
    main()
