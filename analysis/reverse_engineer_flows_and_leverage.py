"""Offline research: do NCCPL leverage (MTS/MFS) and investor flows (FIPI/LIPI) add an edge?

Inputs (auto-discovered; any missing layer is skipped and reported):
  data/nccpl/mts_open/*.csv, mfs_open/*.csv, fipi_lipi/*.csv   (scripts/fetch_nccpl_research_data.py)
  daily OHLCV  --prices CSV (symbol,date,open,high,low,close,volume) or Turso research_archive 'prices_daily_5y'
  hourly bars  --hourly pickle/CSV (symbol, ts, o,h,l,c,v)     or research_archive 'prices_hourly_2y'
  KSE-100      --indices CSV                                     or research_archive 'indices_daily_5y'
  calendar     --meetings CSV (SCS board meetings, incl. sector) or research_archive 'scs_board_meetings'
  announcements --titles CSV (symbol,date,title,category)        or research_archive 'investify_announcement_titles'
  scanners     --signals CSV (analysis/scanner_signals.py output, for Wyckoff READY/EXTREME)  [optional]

Execution: entry at t+1 open (skip if locked at +10% upper circuit); exit at the close of t+h;
net = gross - 0.35% round trip - MTS carry for leveraged cohorts: (weighted_avg/100) * (h/365) * 0.85.
Horizons: 3, 5, 10, 14 (before NCCPL's 15-day 25% auto-release), 20, 30, 55 (before 60-day expiry).
Max drawdown = lowest low between entry and exit vs entry. One event per symbol per cohort per 10 sessions.

FIPI/LIPI is sector x participant: each symbol is mapped to its PSX sector (SCS calendar) and then to one of the
NCCPL FIPI sectors (Cement, Commercial Banks, Fertilizer, Food & Personal Care, E&P, OMC, Power, Technology,
Textile Composite, else 'All other Sectors'). Values are USD mn (SCS publishes sector flows in USD only).
  Smart_Money_Net       = MUTUAL FUNDS + INSURANCE COMPANIES + OTHER ORGANIZATION + COMPANIES + FIPI (total foreign;
                          the sector table does not split foreign corporates/individuals)
  Retail_Individual_Net = INDIVIDUALS
  Broker_Prop_Net       = BROKER PROPRIETARY TRADING
"""
import argparse
import glob
import os
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

HORIZONS = [3, 5, 10, 14, 20, 30, 55]
COST = 0.0035
SPLIT = pd.Timestamp("2025-01-01")
FIPI_SECTOR_MAP = [("CEMENT", "Cement"), ("COMMERCIAL BANK", "Commercial Banks"), ("FERTILIZER", "Fertilizer"),
                   ("FOOD", "Food and Personal Care Products"), ("EXPLORATION", "Oil and Gas Exploration Companies"),
                   ("MARKETING", "Oil and Gas Marketing Companies"), ("POWER", "Power Generation and Distribution"),
                   ("TECHNOLOGY", "Technology and Communication"), ("TEXTILE COMPOSITE", "Textile Composite")]
SMART = {"MUTUAL FUNDS", "INSURANCE COMPANIES", "OTHER ORGANIZATION", "COMPANIES", "FIPI"}


# ------------------------------------------------------------------------------------------- loading
def _archive(name, tmp):
    try:
        import research_archive as ra
        p = os.path.join(tmp, name + ".csv.gz")
        ra.load(name, p)
        return p
    except BaseException as e:  # noqa: BLE001  (load() may sys.exit)
        print(f"  [skip] research_archive {name}: {e}")
        return None


def load_inputs(a):
    tmp = tempfile.mkdtemp(prefix="nccpl_re_")
    got = {}
    def pick(arg, name):
        return arg if arg and os.path.exists(arg) else _archive(name, tmp)
    p = pick(a.prices, "prices_daily_5y")
    got["daily"] = pd.read_csv(p, parse_dates=["date"]) if p else None
    p = pick(a.indices, "indices_daily_5y")
    if p:
        I = pd.read_csv(p, parse_dates=["date"]); I["symbol"] = I.symbol.str.strip()
        got["kse"] = I[I.symbol == "KSE 100"].set_index("date").close.sort_index()
    p = pick(a.meetings, "scs_board_meetings")
    got["meetings"] = pd.read_csv(p, parse_dates=["meeting_date", "ex_date"]) if p else None
    p = pick(a.titles, "investify_announcement_titles")
    got["titles"] = pd.read_csv(p, parse_dates=["date"]) if p else None
    if a.hourly and os.path.exists(a.hourly):
        got["hourly"] = pd.read_pickle(a.hourly) if a.hourly.endswith(".pkl") else pd.read_csv(a.hourly)
    else:
        p = _archive("prices_hourly_2y", tmp)
        got["hourly"] = pd.read_csv(p) if p else None
    if got.get("hourly") is not None and "ts" in got["hourly"]:
        got["hourly"]["ts"] = pd.to_datetime(got["hourly"]["ts"])
    got["signals"] = pd.read_csv(a.signals, parse_dates=["date"]) if a.signals and os.path.exists(a.signals) else None
    def stack(folder):
        fs = sorted(glob.glob(os.path.join(a.nccpl_dir, folder, "*.csv")))
        return pd.concat([pd.read_csv(f) for f in fs if os.path.getsize(f) > 0], ignore_index=True) if fs else None
    got["mts"], got["mfs"], got["fipi"] = stack("mts_open"), stack("mfs_open"), stack("fipi_lipi")
    for k in ("mts", "mfs", "fipi"):
        if got[k] is not None:
            got[k]["date"] = pd.to_datetime(got[k]["date"])
    return got


# ------------------------------------------------------------------------------------------- features
def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def mts_features(mts):
    m = mts.copy().sort_values(["symbol", "date"])
    active = m[m.new_mts_vol > 0]
    med = active.groupby("date").weighted_avg_rate.median()
    m["mkt_median_rate"] = m.date.map(med)
    m["rate_spread_bps"] = np.where(m.new_mts_vol > 0, (m.weighted_avg_rate - m.mkt_median_rate) * 100, np.nan)
    prev_open = m.groupby("symbol").net_open_mts_vol.shift(1)
    m["fresh_ratio"] = m.new_mts_vol / prev_open.replace(0, np.nan)
    m["net_flow"] = m.new_mts_vol - m.release_vol
    m["net_flow_ratio"] = m.net_flow / prev_open.replace(0, np.nan)
    m["mts_chg_1d"] = m.net_open_mts_vol / prev_open.replace(0, np.nan) - 1
    m["mts_chg_3d"] = m.net_open_mts_vol / m.groupby("symbol").net_open_mts_vol.shift(3).replace(0, np.nan) - 1
    m["release_x_new"] = m.release_vol / m.new_mts_vol.replace(0, np.nan)
    m.loc[(m.new_mts_vol == 0) & (m.release_vol > 0), "release_x_new"] = np.inf
    m["release_spike"] = m.release_vol > 3 * m.groupby("symbol").release_vol.transform(
        lambda s: s.shift(1).rolling(20, min_periods=5).median())
    return m


def mfs_features(mfs):
    f = mfs.copy().sort_values(["symbol", "date"])
    prev = f.groupby("symbol").net_open_mfs_vol.shift(1)
    f["mfs_chg_1d"] = f.net_open_mfs_vol / prev.replace(0, np.nan) - 1
    f["mfs_chg_5d"] = f.net_open_mfs_vol / f.groupby("symbol").net_open_mfs_vol.shift(5).replace(0, np.nan) - 1
    return f[["symbol", "date", "net_open_mfs_vol", "mfs_chg_1d", "mfs_chg_5d", "markup_weighted_avg"]]


def fipi_features(fipi):
    x = fipi.copy()
    x["bucket"] = np.select([x.participant.isin(SMART), x.participant == "INDIVIDUALS",
                             x.participant == "BROKER PROPRIETARY TRADING"], ["smart", "retail", "broker"], "other")
    p = x.pivot_table(index=["sector", "date"], columns="bucket", values="net_value_usd_mn", aggfunc="sum").fillna(0)
    p = p.reset_index().sort_values(["sector", "date"])
    out = p[["sector", "date"]].copy()
    for b, name in (("smart", "smart_net"), ("retail", "retail_net"), ("broker", "broker_net")):
        if b not in p:
            p[b] = 0.0
        for w in (1, 3, 5):
            out[f"{name}_{w}d"] = p.groupby("sector")[b].transform(lambda s: s.rolling(w, min_periods=1).sum())
    return out


def fipi_sector_of(psx_sector):
    s = str(psx_sector or "").upper()
    for key, name in FIPI_SECTOR_MAP:
        if key in s:
            return name
    return "All other Sectors"


def hourly_features(h):
    """Per symbol-session: close vs session VWAP, first-hour volume ratio, gap-and-fade flag."""
    h = h.copy(); h["d"] = h.ts.dt.normalize()
    h["tpv"] = (h.h + h.l + h.c) / 3 * h.v
    g = h.sort_values("ts").groupby(["symbol", "d"])
    day = g.agg(o=("o", "first"), hi=("h", "max"), lo=("l", "min"), c=("c", "last"), v=("v", "sum"),
                tpv=("tpv", "sum"), h1_v=("v", "first"), h1_c=("c", "first")).reset_index()
    day["vwap"] = day.tpv / day.v.replace(0, np.nan)
    day["h1_close_above_vwap"] = day.c > day.vwap
    day = day.sort_values(["symbol", "d"])
    day["h1_first_hour_vol_ratio"] = day.h1_v / day.groupby("symbol").h1_v.transform(
        lambda s: s.shift(1).rolling(20, min_periods=5).mean())
    prev_c = day.groupby("symbol").c.shift(1)
    rng = (day.hi - day.lo).replace(0, np.nan)
    day["h1_gap_and_fade_flag"] = (day.h1_c / prev_c - 1 > 0.03) & ((day.c - day.lo) / rng <= 0.30)
    return day.rename(columns={"d": "date"})[["symbol", "date", "h1_close_above_vwap", "h1_first_hour_vol_ratio",
                                               "h1_gap_and_fade_flag"]]


def event_flags(base, meetings, titles):
    """results <=7d ahead, ex-date <=28d ahead (announced), inquiry <=30d back, catalyst -5..0d (titles, Jul-2025+)."""
    res = np.zeros(len(base), bool); exd = np.zeros(len(base), bool)
    inq = np.zeros(len(base), bool); cat = np.zeros(len(base), bool)
    if meetings is not None:
        mg = {s: g for s, g in meetings.groupby("symbol")}
        for i, (s, d) in enumerate(zip(base.symbol.values, base.date.values)):
            b = mg.get(s)
            if b is None:
                continue
            d = pd.Timestamp(d)
            res[i] = ((b.meeting_date > d) & (b.meeting_date <= d + pd.Timedelta(days=7))).any()
            exd[i] = ((b.meeting_date <= d) & (b.ex_date > d) & (b.ex_date <= d + pd.Timedelta(days=28)) &
                      ((b.dividend.fillna(0) > 0) | (b.bonus.fillna(0) > 0) | (b.right.fillna(0) > 0))).any()
    if titles is not None and len(titles):
        t = titles.copy()
        t["cat"] = t.get("category", pd.Series("", index=t.index)).fillna("")
        t["inq"] = t.title.str.contains("unusual|movement", case=False, na=False) | (t.cat == "INQUIRY")
        t["catalyst"] = t.cat.isin(["MATERIAL", "CORPORATE"]) | t.title.str.contains(
            "buy ?back|merger|amalgamation|corporate briefing|material information", case=False, na=False)
        tg = {s: g for s, g in t.groupby("symbol")}
        for i, (s, d) in enumerate(zip(base.symbol.values, base.date.values)):
            g = tg.get(s)
            if g is None:
                continue
            d = pd.Timestamp(d)
            inq[i] = (g.inq & (g.date <= d) & (g.date > d - pd.Timedelta(days=30))).any()
            cat[i] = (g.catalyst & (g.date <= d) & (g.date >= d - pd.Timedelta(days=5))).any()
    base["ev_results_7d"], base["ev_exdate_28d"], base["ev_inquiry_30d"], base["ev_catalyst_5d"] = res, exd, inq, cat
    base["kill_switch"] = base.ev_results_7d | base.ev_exdate_28d | base.ev_inquiry_30d
    return base


def build_panel(inp):
    d = inp["daily"].copy()
    for c in ("open", "high", "low", "close", "volume"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.dropna(subset=["close"]).sort_values(["symbol", "date"]).reset_index(drop=True)
    g = d.groupby("symbol")
    d["ema20"] = g.close.transform(lambda s: ema(s, 20)); d["ema50"] = g.close.transform(lambda s: ema(s, 50))
    d["ret1"] = g.close.pct_change()
    tr = pd.concat([d.high - d.low, (d.high - g.close.shift(1)).abs(), (d.low - g.close.shift(1)).abs()], axis=1).max(axis=1)
    d["atr14"] = tr.groupby(d.symbol).transform(lambda s: s.rolling(14).mean())
    hi40 = g.high.transform(lambda s: s.shift(1).rolling(40).max())
    d["setup_squeeze"] = (d.atr14 < 0.8 * g.atr14.shift(10)) & (d.close > hi40) & (d.ret1 >= 0.05)
    d["setup_ema50_reclaim"] = (d.close > d.ema50) & (g.close.shift(1) <= g.ema50.shift(1))
    d["setup_wyckoff"] = False
    if inp.get("signals") is not None:
        w = inp["signals"]
        w = w[w.scanner.str.startswith("Wyckoff 1.0 READY") | w.scanner.str.startswith("Wyckoff 1.0 EXTREME")]
        keys = set(zip(w.symbol, w.date.dt.normalize()))
        d["setup_wyckoff"] = [(s, t) in keys for s, t in zip(d.symbol, d.date)]
        d["setup_wyckoff"] = d.groupby("symbol").setup_wyckoff.transform(lambda s: s.rolling(5, min_periods=1).max().astype(bool))
    d["tech_setup"] = d.setup_squeeze | d.setup_ema50_reclaim | d.setup_wyckoff
    d["turn20"] = (d.close * d.volume).groupby(d.symbol).transform(lambda s: s.shift(1).rolling(20).median())
    if inp.get("kse") is not None:
        k = inp["kse"]; e50, e200 = ema(k, 50), ema(k, 200)
        reg = pd.Series(np.select([(k > e50) & (e50 > e200), (k < e50) & (e50 < e200)], ["BULL", "BEAR"], "CHOP"), index=k.index)
        d["kse_regime"] = d.date.map(reg).fillna("UNKNOWN")
        kret = {h: (k.shift(-h) / k - 1) for h in HORIZONS}
    else:
        d["kse_regime"] = "UNKNOWN"; kret = None
    if inp.get("mts") is not None:
        d = d.merge(mts_features(inp["mts"]), on=["symbol", "date"], how="left")
    if inp.get("mfs") is not None:
        d = d.merge(mfs_features(inp["mfs"]), on=["symbol", "date"], how="left")
    if inp.get("fipi") is not None and inp.get("meetings") is not None:
        sec = inp["meetings"].dropna(subset=["sector"]).groupby("symbol").sector.agg(lambda s: s.mode()[0])
        d["psx_sector"] = d.symbol.map(sec)
        d["fipi_sector"] = d.psx_sector.map(fipi_sector_of)
        d = d.merge(fipi_features(inp["fipi"]).rename(columns={"sector": "fipi_sector"}), on=["fipi_sector", "date"], how="left")
    if inp.get("hourly") is not None:
        d = d.merge(hourly_features(inp["hourly"]), on=["symbol", "date"], how="left")
    return d, kret


# ------------------------------------------------------------------------------------------- outcomes
def outcomes(panel, ev, kret, leveraged):
    P = {s: g.reset_index(drop=True) for s, g in panel.groupby("symbol")}
    rows = []
    for r in ev.itertuples():
        g = P[r.symbol]; i = int(g.date.searchsorted(r.date))
        if i + 2 >= len(g):
            continue
        o, h1, pc = g.open[i + 1], g.high[i + 1], g.close[i]
        if not o > 0 or (o >= h1 and o >= pc * 1.095):
            continue
        rate = getattr(r, "weighted_avg_rate", np.nan)
        if not (rate == rate and rate > 0):
            rate = getattr(r, "mkt_median_rate", np.nan)
        rec = {"symbol": r.symbol, "date": r.date, "cohort": r.cohort, "entry": o}
        for h in HORIZONS:
            j = i + h
            if j >= len(g):
                rec[f"net_t{h}"] = np.nan; rec[f"mdd_t{h}"] = np.nan; continue
            gross = g.close[j] / o - 1
            carry = (rate / 100) * (h / 365) * 0.85 if (leveraged and rate == rate) else 0.0
            rec[f"net_t{h}"] = gross - COST - carry
            rec[f"mdd_t{h}"] = g.low[i + 1:j + 1].min() / o - 1
            if kret is not None:
                kx = kret[h].get(r.date, np.nan)
                rec[f"vsKSE_t{h}"] = gross - kx if kx == kx else np.nan
        rows.append(rec)
    return pd.DataFrame(rows)


def dedupe(ev, days=14):
    """Keep an event only if it is more than `days` after the last KEPT event of the same cohort+symbol."""
    ev = ev.sort_values(["cohort", "symbol", "date"]).reset_index(drop=True)
    keep = np.zeros(len(ev), bool); last = {}
    gap = np.timedelta64(days, "D")
    for i, (c, s, d) in enumerate(zip(ev.cohort.values, ev.symbol.values, ev.date.values)):
        k = (c, s)
        if k not in last or d - last[k] > gap:
            keep[i] = True; last[k] = d
    return ev[keep]


def define_cohorts(p):
    has_mts = "weighted_avg_rate" in p
    has_fipi = "smart_net_3d" in p
    has_h1 = "h1_close_above_vwap" in p
    liq = p.turn20 >= 5e5
    C = {}
    C["BASE_all_liquid_days(sample)"] = liq & (p.date.dt.dayofweek == 2)             # weekly sample of every stock
    C["TECH_setup_raw"] = liq & p.tech_setup
    if has_mts:
        mts_on = p.net_open_mts_vol > 0
        C["HighRate_Aggressive_Open"] = mts_on & (p.rate_spread_bps >= 300) & (p.fresh_ratio >= 0.08) & (p.net_flow > 0)
        C["LowRate_Clean_Open"] = mts_on & (p.rate_spread_bps <= 50) & (p.net_flow_ratio >= 0.05)
        C["Forced_Release_Unwind"] = mts_on & (p.release_x_new > 2) & (p.close < p.ema20) & (p.ret1 < 0)
        C["Release_Spike_Pressure(t-1..t+2 proxy)"] = mts_on & p.release_spike
        C["MTS_book_present_any_day(sample)"] = mts_on & (p.date.dt.dayofweek == 2)
    if has_fipi:
        mts_flat = (p.mts_chg_3d <= 0) if has_mts else True
        mts_surge = (p.mts_chg_1d >= 0.05) if has_mts else False
        C["H1_Institutional_Absorption"] = liq & p.tech_setup & (p.smart_net_3d > 0) & mts_flat
        C["H1_Retail_Margin_Trap"] = liq & p.tech_setup & (p.retail_net_3d > 0) & mts_surge
        if "mfs_chg_5d" in p:
            C["Broker_Retail_Crowding(proxy)"] = liq & (p.retail_net_3d > 0) & (p.broker_net_3d > 0) & (p.mfs_chg_5d >= 0.10)
    if has_h1 and has_fipi:
        clean = (p.smart_net_3d > 0) & ~((p.retail_net_3d > 0) & ((p.mts_chg_1d >= 0.05) if has_mts else False))
        C["FourKey_Confluence"] = liq & p.tech_setup & (p.h1_close_above_vwap == True) & clean & ~p.kill_switch  # noqa: E712
        C["TECH_setup_with_KillSwitch"] = liq & p.tech_setup & p.kill_switch
    if has_mts:
        for nm in ("HighRate_Aggressive_Open", "LowRate_Clean_Open"):
            C[f"{nm}+TECH"] = C[nm] & p.tech_setup
            C[f"{nm}-noTECH"] = C[nm] & ~p.tech_setup
    return C


LEVERAGED = {"HighRate_Aggressive_Open", "LowRate_Clean_Open", "HighRate_Aggressive_Open+TECH", "HighRate_Aggressive_Open-noTECH",
             "LowRate_Clean_Open+TECH", "LowRate_Clean_Open-noTECH", "H1_Retail_Margin_Trap", "Broker_Retail_Crowding(proxy)"}


def summarise(T):
    rows = []
    def add(keys, g):
        for h in HORIZONS:
            x = g[f"net_t{h}"].dropna()
            if not len(x):
                continue
            rows.append(dict(**keys, horizon=f"t+{h}", n=len(x), win_rate=(x > 0).mean(), mean_net=x.mean(),
                             median_net=x.median(), avg_max_dd=g[f"mdd_t{h}"].dropna().mean(),
                             vs_kse=g[f"vsKSE_t{h}"].dropna().mean() if f"vsKSE_t{h}" in g else np.nan))
    for c, g in T.groupby("cohort"):
        add({"cohort": c, "split": "ALL"}, g)
        add({"cohort": c, "split": "2024"}, g[g.date < SPLIT])
        add({"cohort": c, "split": "2025-26"}, g[g.date >= SPLIT])
        for reg in ("BULL", "BEAR", "CHOP"):
            gg = g[g.kse_regime == reg]
            if len(gg):
                add({"cohort": c, "split": f"KSE {reg}"}, gg)
    return pd.DataFrame(rows)


def report(S, T, coverage, out_md, NE=None):
    def pivot(split, metric):
        x = S[S.split == split].pivot_table(index="cohort", columns="horizon", values=metric)
        cols = [f"t+{h}" for h in HORIZONS if f"t+{h}" in x.columns]
        return x[cols]
    fmt_pct = lambda v: "" if v != v else f"{v*100:+.1f}%"
    fmt_win = lambda v: "" if v != v else f"{v*100:.0f}%"
    def md(df, f):
        if df.empty:
            return "_no data_\n"
        hdr = "| Cohort | " + " | ".join(df.columns) + " |\n|---|" + "---|" * len(df.columns) + "\n"
        return hdr + "".join("| " + i + " | " + " | ".join(f(v) for v in r) + " |\n" for i, r in zip(df.index, df.values))
    nn = S[(S.split == "ALL") & (S.horizon == "t+14")].set_index("cohort").n
    L = ["# NCCPL leverage (MTS/MFS) + FIPI/LIPI reverse-engineering backtest", "",
         "Offline research. Entry t+1 open, 0.35% round trip, MTS carry `(rate/100)*(h/365)*0.85` on leveraged cohorts, "
         "exit at the close of t+h. One event per symbol per cohort per 14 days. Out-of-sample split 2024 vs 2025-26.", "",
         "## Data coverage", ""] + [f"- {k}: {v}" for k, v in coverage.items()] + ["",
         "## Events per cohort (t+14)", "", "| Cohort | Events |", "|---|---|"] + \
        [f"| {c} | {int(v)} |" for c, v in nn.sort_values(ascending=False).items()] + [""]
    for split in ("ALL", "2024", "2025-26", "KSE BULL", "KSE BEAR"):
        if (S.split == split).any():
            L += [f"## Median net return - {split}", "", md(pivot(split, "median_net"), fmt_pct),
                  f"## Win rate - {split}", "", md(pivot(split, "win_rate"), fmt_win)]
    L += noise_md(NE)
    L += ["## Mean net return - ALL", "", md(pivot("ALL", "mean_net"), fmt_pct),
          "## Average max drawdown - ALL", "", md(pivot("ALL", "avg_max_dd"), fmt_pct),
          "## Mean return vs KSE-100 (gross) - ALL", "", md(pivot("ALL", "vs_kse"), fmt_pct)]
    # actionable rules: cohort vs its baseline at t+14, consistent in both periods
    base_all = S[(S.cohort == "BASE_all_liquid_days(sample)") & (S.horizon == "t+14")].set_index("split").median_net
    base_mts = S[(S.cohort == "MTS_book_present_any_day(sample)") & (S.horizon == "t+14")].set_index("split").median_net
    mts_cohorts = ("HighRate", "LowRate", "Forced_Release", "Release_Spike")
    rules = []
    for c in S.cohort.unique():
        if c.startswith("BASE") or c.startswith("MTS_book_present"):
            continue
        base = base_mts if (c.startswith(mts_cohorts) and len(base_mts)) else base_all
        r = S[(S.cohort == c) & (S.horizon == "t+14")].set_index("split")
        if not {"2024", "2025-26"} <= set(r.index) or r.loc["ALL", "n"] < 15:
            continue
        e24 = r.loc["2024", "median_net"] - base.get("2024", 0); e25 = r.loc["2025-26", "median_net"] - base.get("2025-26", 0)
        verdict = ("FAVOURABLE (beats baseline by >=0.5pt in both periods)" if e24 >= 0.005 and e25 >= 0.005 else
                   "UNFAVOURABLE (trails baseline by >=0.5pt in both periods)" if e24 <= -0.005 and e25 <= -0.005 else
                   "MIXED / not stable")
        rules.append((c, int(r.loc["ALL", "n"]), r.loc["ALL", "win_rate"], r.loc["ALL", "median_net"], e24, e25, verdict))
    L += ["## Filter verdicts at t+14 (median net vs baseline, both periods)", "",
          "Baseline = weekly sample of MTS-eligible stocks for MTS cohorts, of all liquid stocks otherwise.", "",
          "| Cohort | n | Win | Median net | Edge 2024 | Edge 2025-26 | Verdict |", "|---|---|---|---|---|---|---|"]
    L += [f"| {c} | {n} | {w*100:.0f}% | {m*100:+.1f}% | {a*100:+.1f}% | {b*100:+.1f}% | {v} |" for c, n, w, m, a, b, v in
          sorted(rules, key=lambda x: -(x[4] + x[5]))]
    L += ["", "Notes: VAR margins, Top-15 financees and NCCPL's separate Force Release report are not available "
          "(NCCPL site blocked); 'Release_Spike_Pressure' uses MTS release volume > 3x its 20-day median as a proxy, and "
          "'Broker_Retail_Crowding' uses sector broker-prop + retail net buying with a 10% 5-day MFS surge as a proxy. "
          "FIPI/LIPI is sector-level (USD mn). Results are historical tendencies, not guarantees."]
    os.makedirs(os.path.dirname(out_md), exist_ok=True)
    open(out_md, "w").write("\n".join(L) + "\n")


def noise_conditions(p):
    """Leverage / flow states that may knock a technical setup off course (each evaluated as a 'skip if TRUE' filter)."""
    N = {}
    if "net_open_mts_vol" in p:
        N["mts_crowded (>= 2% of market-wide MTS book)"] = p.mts_open_pct.fillna(0) >= 2
        N["mts_release_spike (release > 3x 20d median)"] = p.release_spike.fillna(False).astype(bool)
        N["mts_forced_unwind (release > 2x new MTS)"] = p.release_x_new.fillna(0) > 2
        N["mts_expensive (rate >= +300bps over median)"] = p.rate_spread_bps.fillna(-1e9) >= 300
        N["mts_surge_1d (open MTS +5% d/d)"] = p.mts_chg_1d.fillna(0) >= 0.05
        N["mts_shrinking_3d (open MTS -5% in 3d)"] = p.mts_chg_3d.fillna(0) <= -0.05
    if "mfs_chg_5d" in p:
        N["mfs_surge_5d (+10%)"] = p.mfs_chg_5d.fillna(0) >= 0.10
    if "smart_net_3d" in p:
        N["sector_smart_money_selling_3d"] = p.smart_net_3d.fillna(0) < 0
        N["sector_retail_buying_3d (retail net > 0)"] = p.retail_net_3d.fillna(0) > 0
        N["sector_broker_prop_buying_3d"] = p.broker_net_3d.fillna(0) > 0
        N["sector_smart_selling_and_retail_buying"] = (p.smart_net_3d.fillna(0) < 0) & (p.retail_net_3d.fillna(0) > 0)
    return N


def noise_eval(panel, kret, horizon=14):
    """For technical setups only: compare trades where each noise condition was TRUE vs FALSE, per period."""
    base = panel[(panel.turn20 >= 5e5) & panel.tech_setup].copy()
    if base.empty:
        return pd.DataFrame()
    base["cohort"] = "TECH"
    base = dedupe(base)
    o = outcomes(panel, base, kret, leveraged=False)
    o = o.merge(base.drop(columns=["cohort"]), on=["symbol", "date"], how="left", suffixes=("", "_p"))
    N = noise_conditions(o)
    col = f"net_t{horizon}"
    rows = []
    eligible = o.get("net_open_mts_vol", pd.Series(0, index=o.index)).fillna(0) > 0
    for name, m in N.items():
        m = m.fillna(False).astype(bool) if hasattr(m, "fillna") else m
        # leverage conditions are compared only inside the MTS/MFS-eligible universe (like with like)
        uni = eligible if name.startswith(("mts_", "mfs_")) else o.date.notna()
        for per, pm in (("ALL", uni), ("2024", uni & (o.date < SPLIT)), ("2025-26", uni & (o.date >= SPLIT))):
            a, b = o.loc[pm & m, col].dropna(), o.loc[pm & ~m, col].dropna()
            rows.append(dict(condition=name, period=per, n_true=len(a), n_false=len(b),
                             win_true=(a > 0).mean() if len(a) else np.nan, win_false=(b > 0).mean() if len(b) else np.nan,
                             median_true=a.median() if len(a) else np.nan, median_false=b.median() if len(b) else np.nan,
                             mean_true=a.mean() if len(a) else np.nan, mean_false=b.mean() if len(b) else np.nan))
    return pd.DataFrame(rows)


def noise_md(NE, horizon=14):
    if NE is None or NE.empty:
        return ["## Leverage & flows as noise", "", "_insufficient data_", ""]
    L = ["## Leverage & flows as NOISE on technical setups (t+%d, net)" % horizon, "",
         "Each row: technical-setup trades taken while the condition was TRUE vs FALSE. "
         "Verdict needs a median gap of at least 0.5 percentage points in the same direction in BOTH 2024 and 2025-26. MTS/MFS conditions are compared only among stocks with an open MTS book (like with like); flow conditions use all liquid stocks.", "",
         "| Condition | n TRUE / FALSE | Win TRUE / FALSE | Median TRUE / FALSE | 2024 gap | 2025-26 gap | Verdict |",
         "|---|---|---|---|---|---|---|"]
    for c, g in NE.groupby("condition", sort=False):
        g = g.set_index("period")
        if "ALL" not in g.index:
            continue
        al = g.loc["ALL"]
        gap = lambda per: (g.loc[per, "median_true"] - g.loc[per, "median_false"]) if per in g.index else np.nan
        g24, g25 = gap("2024"), gap("2025-26")
        ok = al.n_true >= 15
        verdict = ("insufficient (n<15)" if not ok else "SKIP when TRUE (noise)" if (g24 <= -0.005 and g25 <= -0.005) else
                   "FAVOURABLE when TRUE" if (g24 >= 0.005 and g25 >= 0.005) else "no clear effect")
        f = lambda v: "" if v != v else f"{v*100:+.1f}%"
        w = lambda v: "" if v != v else f"{v*100:.0f}%"
        L.append(f"| {c} | {int(al.n_true)} / {int(al.n_false)} | {w(al.win_true)} / {w(al.win_false)} | "
                 f"{f(al.median_true)} / {f(al.median_false)} | {f(g24)} | {f(g25)} | {verdict} |")
    return L + [""]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nccpl-dir", default=os.path.join(ROOT, "data", "nccpl"))
    for k in ("prices", "hourly", "indices", "meetings", "titles", "signals"):
        ap.add_argument("--" + k)
    ap.add_argument("--start", default="2024-01-01")
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "data", "backtest_results"))
    ap.add_argument("--report", default=os.path.join(ROOT, "docs", "nccpl_fipi_mts_backtest_report.md"))
    a = ap.parse_args(argv)
    inp = load_inputs(a)
    if inp["daily"] is None:
        sys.exit("no daily prices available")
    coverage = {k: ("missing" if v is None else f"{len(v):,} rows" + (f", {v['date'].min().date()}..{v['date'].max().date()}"
                    if hasattr(v, "columns") and "date" in getattr(v, "columns", []) else ""))
                for k, v in inp.items() if k != "kse"}
    print("coverage:", coverage)
    panel, kret = build_panel(inp)
    panel = panel[panel.date >= pd.Timestamp(a.start)].reset_index(drop=True)
    # announcement kill-switch on technical-setup rows (needed by the 4-key confluence cohort)
    for c in ("ev_results_7d", "ev_exdate_28d", "ev_inquiry_30d", "ev_catalyst_5d", "kill_switch"):
        panel[c] = False
    idx = panel.index[panel.tech_setup & (panel.turn20 >= 5e5)]
    if len(idx):
        fl = event_flags(panel.loc[idx, ["symbol", "date"]].copy(), inp.get("meetings"), inp.get("titles"))
        for c in ("ev_results_7d", "ev_exdate_28d", "ev_inquiry_30d", "ev_catalyst_5d", "kill_switch"):
            panel.loc[idx, c] = fl[c].values
    C = define_cohorts(panel)
    ev = pd.concat([panel[m.fillna(False).astype(bool)].assign(cohort=c) for c, m in C.items()], ignore_index=True)
    ev = dedupe(ev)
    keep = ["symbol", "date", "cohort", "kse_regime", "weighted_avg_rate", "mkt_median_rate", "rate_spread_bps", "fresh_ratio",
            "net_flow_ratio", "release_x_new", "mts_chg_1d", "mfs_chg_5d", "smart_net_3d", "retail_net_3d", "broker_net_3d",
            "h1_close_above_vwap", "h1_gap_and_fade_flag", "tech_setup", "kill_switch"]
    ev = event_flags(ev, inp.get("meetings"), inp.get("titles"))
    parts = []
    for c, g in ev.groupby("cohort"):
        o = outcomes(panel, g, kret, leveraged=c in LEVERAGED)
        if len(o):
            o = o.merge(g[[k for k in keep if k in g.columns]], on=["symbol", "date", "cohort"], how="left")
            parts.append(o)
    T = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    S = summarise(T)
    os.makedirs(a.out_dir, exist_ok=True)
    S.to_csv(os.path.join(a.out_dir, "nccpl_cohort_summary.csv"), index=False)
    T.to_csv(os.path.join(a.out_dir, "nccpl_trade_level_events.csv"), index=False)
    NE = noise_eval(panel, kret)
    if len(NE):
        NE.to_csv(os.path.join(a.out_dir, "nccpl_noise_filters.csv"), index=False)
    report(S, T, coverage, a.report, NE)
    pd.set_option("display.width", 250)
    for metric in ("n", "win_rate", "median_net"):
        x = S[S.split == "ALL"].pivot_table(index="cohort", columns="horizon", values=metric)
        x = x[[f"t+{h}" for h in HORIZONS if f"t+{h}" in x.columns]]
        print(f"\n=== {metric} (ALL) ===")
        print((x * (1 if metric == "n" else 100)).round(1).to_string())
    print(f"\nreport -> {a.report}")


if __name__ == "__main__":
    main()
