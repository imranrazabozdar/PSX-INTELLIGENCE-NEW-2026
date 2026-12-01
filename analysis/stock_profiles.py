"""Per-stock behaviour profiles (5y daily) with event noise removed.

For every liquid stock:
  INDEX     beta & correlation to KSE-100, share of KSE down-days (<=-1%) it closed up
  SECTOR    correlation of its market-excess return with its PSX sector's excess return
  RESULTS   mean |abnormal move| on results days vs normal days; how often the reaction
            sign agrees with EPS vs last year
  TECHNICAL follow-through of standard signals on CLEAN days only (no results meeting /
            ex-date within +-5 trading days, KSE-100 not in bear regime):
              trend:      close>20d high, EMA9xEMA21 up, 5%+ up-day with strong close
              reversion:  RSI<35, 3-day drop >8%
            measured as 10-day return in excess of KSE-100 after the signal
  PATTERNS  per-stock results of the 5 integrated fingerprints (net, realistic)
Outputs a CSV with one row per stock + class labels.
"""
import argparse, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from fingerprint_miner import signs_for_symbol


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prices", required=True); ap.add_argument("--indices", required=True)
    ap.add_argument("--meetings", required=True); ap.add_argument("--trades", required=True)
    ap.add_argument("--watchlist"); ap.add_argument("--out", required=True)
    ap.add_argument("--min-bars", type=int, default=500)
    a = ap.parse_args()
    px = pd.read_csv(a.prices, parse_dates=["date"]).sort_values(["symbol", "date"])
    I = pd.read_csv(a.indices, parse_dates=["date"]); I["symbol"] = I.symbol.str.strip()
    k = I[I.symbol == "KSE 100"].set_index("date").close
    kr = k.pct_change(); e50, e200 = k.ewm(span=50).mean(), k.ewm(span=200).mean()
    bear = (k < e50) & (e50 < e200)
    k10 = k.shift(-10) / k - 1
    bm = pd.read_csv(a.meetings, parse_dates=["meeting_date", "ex_date"])
    sec = bm.dropna(subset=["sector"]).groupby("symbol").sector.agg(lambda s: s.mode()[0])

    px["ret"] = px.groupby("symbol").close.pct_change().clip(-.15, .15)
    px["kr"] = px.date.map(kr); px["ex"] = px.ret - px.kr
    px["sector"] = px.symbol.map(sec)
    secx = px.dropna(subset=["sector"]).groupby(["sector", "date"]).ex.median()
    px["secx"] = [secx.get((s, d), np.nan) for s, d in zip(px.sector, px.date)]
    px["turn"] = px.close * px.volume

    ev = {}
    for s, b in bm.groupby("symbol"):
        ev[s] = (set(b.meeting_date.dropna().dt.normalize()), set(b.ex_date.dropna().dt.normalize()))

    T = pd.read_csv(a.trades, parse_dates=["date"])
    wl = set(open(a.watchlist).read().split()) if a.watchlist else set()
    rows = []
    for s, g in px.groupby("symbol"):
        g = g.reset_index(drop=True)
        if len(g) < a.min_bars or g.turn.tail(250).median() < 2e6:
            continue
        d = g.dropna(subset=["ret", "kr"])
        beta = np.cov(d.ret, d.kr)[0, 1] / d.kr.var(); rho = d.ret.corr(d.kr)
        dn = d[d.kr <= -0.01]; up_on_down = (dn.ret > 0).mean()
        sx = d.dropna(subset=["secx"]); sec_rho = sx.ex.corr(sx.secx) if len(sx) > 200 and sec.get(s) else np.nan
        # event days (+-5 trading days)
        meet, exd = ev.get(s, (set(), set()))
        dates = g.date.dt.normalize()
        is_meet = dates.isin(meet); is_ex = dates.isin(exd)
        near = (is_meet | is_ex).astype(int).rolling(11, center=True, min_periods=1).max().astype(bool)
        # results reaction (2-day window from meeting day)
        rx = []
        bms = bm[bm.symbol == s]
        for m in bms.itertuples():
            i = g.date.searchsorted(m.meeting_date)
            if 1 <= i < len(g) - 2:
                rx.append((g.ex.iloc[i:i + 2].sum(), m.eps_cum, m.period))
        rr = pd.DataFrame(rx, columns=["abn", "eps", "period"])
        normal_abs = d.ex.abs().mean() * 2
        res_abs = rr.abn.abs().mean() if len(rr) else np.nan
        # technical follow-through on clean days
        f = signs_for_symbol(g[["symbol", "date", "open", "high", "low", "close", "volume"]])
        fwd = g.close.shift(-10) / g.close - 1 - g.date.map(k10)
        clean = (~near.values.astype(bool)) & (~g.date.map(bear).fillna(False).astype(bool).values) & fwd.notna().values
        sig = {"trend_brk20": f.brk_hi20.values, "trend_emaX": f.ema9_x_up.values,
               "trend_bigday": (f.big_up_day & f.strong_close).values,
               "rev_rsi35": f.rsi_lt35.values, "rev_drop3": (g.close / g.close.shift(3) - 1 < -0.08).values}
        out = dict(symbol=s, sector=sec.get(s, ""), watchlist=s in wl, beta=beta, rho_kse=rho,
                   up_on_kse_down=up_on_down, sector_rho=sec_rho,
                   results_n=len(rr), results_move=res_abs, results_x_normal=res_abs / normal_abs if normal_abs else np.nan)
        base = fwd[clean].mean()
        for name, m in sig.items():
            mm = m & clean
            x = fwd[mm]
            out[name + "_n"] = int(mm.sum()); out[name + "_edge"] = (x.mean() - base) * 100 if len(x) >= 5 else np.nan
            out[name + "_hit"] = (x > 0).mean() if len(x) >= 5 else np.nan
        tr = [out[c] for c in ("trend_brk20_edge", "trend_emaX_edge", "trend_bigday_edge") if pd.notna(out[c])]
        rv = [out[c] for c in ("rev_rsi35_edge", "rev_drop3_edge") if pd.notna(out[c])]
        out["trend_score"] = np.mean(tr) if tr else np.nan
        out["reversion_score"] = np.mean(rv) if rv else np.nan
        t = T[T.symbol == s]
        tc = t[t.no_results & t.no_exdate & t.kse_ok]
        out["pattern_trades"] = len(tc); out["pattern_win"] = (tc.net > 0).mean() if len(tc) else np.nan
        out["pattern_avg"] = tc.net.mean() * 100 if len(tc) else np.nan
        if len(tc):
            br = tc.groupby("rule").net.agg(["count", "mean"]); br = br[br["count"] >= 2]
            out["best_pattern"] = f"{br['mean'].idxmax()} ({br['mean'].max()*100:+.1f}%, n={int(br.loc[br['mean'].idxmax(),'count'])})" if len(br) else ""
        rows.append(out)
    P = pd.DataFrame(rows)
    P["index_class"] = np.select([P.rho_kse >= 0.6, P.rho_kse < 0.25], ["INDEX-FOLLOWER", "INDEPENDENT"], "PARTIAL")
    P.loc[P.up_on_kse_down >= 0.35, "index_class"] = "COUNTER-INDEX"
    P["sector_class"] = np.select([P.sector_rho >= 0.35, P.sector_rho < 0.15], ["SECTOR-FOLLOWER", "OWN-PATH"], "LOOSE")
    P.loc[P.sector_rho.isna(), "sector_class"] = "NO-SECTOR-DATA"
    P["results_class"] = np.select([P.results_x_normal >= 2.5, P.results_x_normal < 1.5], ["RESULTS-DRIVEN", "RESULTS-QUIET"], "RESULTS-MODERATE")
    P["tech_class"] = np.select([(P.trend_score >= 1.0) & (P.reversion_score < 1.0), (P.reversion_score >= 1.0) & (P.trend_score < 0),
                                 (P.trend_score < 0) & (P.reversion_score < 0)],
                                ["TREND-FOLLOWER", "MEAN-REVERTER", "TECH-RESISTANT"], "MIXED")
    P.to_csv(a.out, index=False)
    print(f"profiles: {len(P)} stocks -> {a.out}")


if __name__ == "__main__":
    main()
