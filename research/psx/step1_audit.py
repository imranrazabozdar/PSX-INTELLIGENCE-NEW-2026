"""Step 1: data inventory, corporate-action adjustment check, survivorship check, rolling (past-only)
follower / partial / contrarian buckets. Prints a short summary; writes research/psx/data_inventory.md and
results/psx/buckets_rolling.csv, results/psx/corp_action_check.csv."""
import argparse, glob, os
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True, help="scratchpad data dir")
    a = ap.parse_args(argv); D = a.data
    px = pd.read_csv(f"{D}/prices_5y.csv", parse_dates=["date"]).sort_values(["symbol", "date"])
    ix = pd.read_csv(f"{D}/indices.csv", parse_dates=["date"])
    bm = pd.read_csv(f"{D}/board_meetings.csv", parse_dates=["meeting_date", "ex_date"])
    an = pd.read_csv(f"{D}/inv/ann_urls.csv", parse_dates=["date"]); at = pd.read_csv(f"{D}/inv/ann_titles.csv")
    nc = os.path.join(ROOT, "data", "nccpl")
    def rng(sub):
        fs = sorted(glob.glob(f"{nc}/{sub}/*.csv")); return len(fs), fs[0][-14:-4], fs[-1][-14:-4]
    mts = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(f"{nc}/mts_open/*.csv"))[-260:])
    inv = [
        ("Daily OHLCV", "scratchpad/prices_5y.csv (SCS chart feed)", "symbol,date,OHLCV", f"{px.date.min().date()}..{px.date.max().date()}",
         f"{px.symbol.nunique()} symbols, median {px.groupby('symbol').size().median():.0f} days", "date"),
        ("KSE-100 / KMI-30 / KSE-ALL", "scratchpad/indices.csv", "symbol,date,OHLCV", f"{ix.date.min().date()}..{ix.date.max().date()}", "3 indices", "date"),
        ("5-min bars", "scratchpad/m5/*.pkl", "ts(PKT, bar open),OHLCV", "2024-06-20..2026-12-02", "216 symbols", "5 min"),
        ("Board meetings / results / payouts", "scratchpad/board_meetings.csv (SCS calendar)", "symbol,sector,meeting_date,period,eps_q,eps_cum,dividend,bonus,right,ex_date,pdf",
         f"{bm.meeting_date.min().date()}..{bm.meeting_date.max().date()}", f"{bm.symbol.nunique()} symbols, {len(bm)} rows", "date only"),
        ("Announcement index", "scratchpad/inv/ann_urls.csv (Investify sitemap)", "loc,lastmod,symbol,date", f"{an.date.min().date()}..{an.date.max().date()}",
         f"{an.symbol.nunique()} symbols, {len(an)} items", "date only"),
        ("Announcement titles+category", "scratchpad/inv/ann_titles.csv", "loc,symbol,date,title,category", f"{at.date.min()}..{at.date.max()}",
         f"{len(at)} items (signal-window sample only)", "date only"),
        ("MTS open positions (NCCPL via KHistocks)", "data/nccpl/mts_open/", "symbol,date,...,net_open_mts_vol,weighted_avg_rate", "%s files %s..%s" % rng("mts_open"),
         f"~{mts.symbol.nunique()} MTS-eligible symbols", "date (published next day)"),
        ("MFS open positions", "data/nccpl/mfs_open/", "per symbol", "%s files %s..%s" % rng("mfs_open"), "MFS symbols", "date"),
        ("FIPI/LIPI by sector & participant", "data/nccpl/fipi_lipi/ (SCS)", "date,sector,participant,buy/sell", "%s files %s..%s" % rng("fipi_lipi"), "market/sector level", "date"),
        ("FIPI/LIPI totals incl. off-market", "data/nccpl/fipi_lipi_totals/", "date,side,participant,market(REG/FUT/OMKT/OFF-MARKET)", "%s files %s..%s" % rng("fipi_lipi_totals"),
         "MARKET-LEVEL only - no per-stock block deals", "date"),
        ("Major events (war/IMF/politics)", "none as a dataset (dates were hard-coded in earlier ad-hoc studies)", "-", "-", "MISSING", "-"),
        ("Follower/contrarian classification", "analysis/premium_setups.profiles() / index_links()", "computed on demand", "last 250 sessions at run time", "live only", "-"),
    ]
    I = pd.DataFrame(inv, columns=["dataset", "location", "schema", "range", "coverage", "time precision"])
    # corporate action adjustment check: open/prev close on bonus / right ex-dates
    k = bm.dropna(subset=["ex_date"]); k = k[(k.bonus.fillna(0) > 0) | (k.right.fillna(0) > 0)]
    px["prev"] = px.groupby("symbol").close.shift(1); px["gap"] = px.open / px.prev - 1
    m = k.merge(px[["symbol", "date", "gap", "close", "prev"]], left_on=["symbol", "ex_date"], right_on=["symbol", "date"], how="inner")
    m["bonus_pct"] = m.bonus.fillna(0); m["expected_unadj_gap"] = 1 / (1 + m.bonus_pct / 100) - 1
    m["looks_unadjusted"] = (m.bonus_pct >= 5) & (m.gap < m.expected_unadj_gap * 0.6)
    m[["symbol", "ex_date", "bonus", "right", "gap", "expected_unadj_gap", "looks_unadjusted"]].to_csv(f"{ROOT}/results/psx/corp_action_check.csv", index=False)
    px["ret"] = px.close / px.prev - 1
    big = px[(px.ret.abs() > 0.11)]                     # beyond the 10% circuit
    # survivorship
    last = px.groupby("symbol").date.max(); end = px.date.max()
    dead = last[last < end - pd.Timedelta(days=30)]
    first = px.groupby("symbol").date.min(); late = first[first > px.date.min() + pd.Timedelta(days=30)]
    # rolling buckets (monthly, 250-day past-only)
    k100 = ix[ix.symbol == "KSE 100"].set_index("date").close.sort_index(); kr = k100.pct_change()
    R = px.pivot(index="date", columns="symbol", values="ret").reindex(kr.index)
    months = pd.date_range(R.index.min() + pd.Timedelta(days=370), R.index.max(), freq="MS")
    rows = []
    for mstart in months:
        hist = R[R.index < mstart].tail(250); kh = kr.loc[hist.index]
        down = kh <= -0.01
        for s in hist.columns:
            x = hist[s]; ok = x.notna() & kh.notna()
            if ok.sum() < 150: continue
            corr = x[ok].corr(kh[ok]); beta = np.cov(x[ok], kh[ok])[0, 1] / kh[ok].var()
            up_on_down = (x[down & ok] > 0).mean() if (down & ok).sum() >= 10 else np.nan
            b = "FOLLOWER" if corr >= 0.6 else "CONTRARIAN" if (up_on_down == up_on_down and up_on_down >= 0.35) else "INDEPENDENT" if corr < 0.25 else "PARTIAL"
            rows.append((mstart.date(), s, round(corr, 3), round(beta, 3), up_on_down, b))
    B = pd.DataFrame(rows, columns=["valid_from", "symbol", "corr250", "beta250", "up_on_kse_down", "bucket"])
    B.to_csv(f"{ROOT}/results/psx/buckets_rolling.csv", index=False)
    # static (full-period) version for comparison = what a full-sample classification would say
    st = {}
    for s in R.columns:
        x = R[s]; ok = x.notna() & kr.notna()
        if ok.sum() < 150: continue
        c = x[ok].corr(kr[ok]); dn = kr <= -0.01; u = (x[dn & ok] > 0).mean()
        st[s] = "FOLLOWER" if c >= 0.6 else "CONTRARIAN" if u >= 0.35 else "INDEPENDENT" if c < 0.25 else "PARTIAL"
    lastB = B[B.valid_from == B.valid_from.max()].set_index("symbol").bucket
    agree = np.mean([st.get(s) == b for s, b in lastB.items() if s in st])
    flips = B.sort_values("valid_from").groupby("symbol").bucket.apply(lambda x: (x != x.shift()).sum() - 1)
    md = ["# PSX research - data inventory (step 1)", "", I.to_markdown(index=False), "",
          "## Corporate actions", f"- Bonus/right ex-dates matched to prices: {len(m)}; with bonus >= 5%: {(m.bonus_pct >= 5).sum()}; "
          f"open gap looks UNADJUSTED (gap < 60% of the theoretical bonus drop): {int(m.looks_unadjusted.sum())}.",
          f"- Daily moves beyond +-11% (outside the circuit): {len(big)} in {big.symbol.nunique()} symbols - candidates for unadjusted actions or data gaps.",
          "", "## Survivorship", f"- Universe = {px.symbol.nunique()} symbols. {len(dead)} stop trading >30 days before {end.date()} (delisted/suspended/feed gaps): "
          f"{', '.join(dead.index[:30])}{' ...' if len(dead) > 30 else ''}.",
          f"- {len(late)} symbols start later than the first date (new listings / feed coverage).",
          "- The list was built from currently-covered symbols, so defaulted/delisted companies before 2026 are largely missing: results carry survivorship bias.",
          "", "## Follower / contrarian buckets", "- Existing classification (premium_setups.index_links) uses the last 250 sessions at run time: past-only when used live, "
          "but any backtest that applied today's label to past dates would leak. Recomputed monthly on past-only 250-day windows.",
          f"- Latest rolling bucket counts: {lastB.value_counts().to_dict()}.",
          f"- Agreement between full-period (leaky) and latest rolling label: {agree*100:.0f}%. Median bucket changes per stock over the period: {flips.median():.0f} (max {flips.max()})."]
    open(f"{ROOT}/research/psx/data_inventory.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md[-12:]))
    print(B.groupby("valid_from").bucket.value_counts().unstack().tail(3).to_string())


if __name__ == "__main__":
    main()
