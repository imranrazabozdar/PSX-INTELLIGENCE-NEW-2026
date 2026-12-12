"""Remaining checks: executable vs universe, non-overlapping events, stock-clustered SE, sectors, capacity."""
import json
import numpy as np, pandas as pd
R = json.load(open("heavy_selling_results.json"))
X = pd.read_pickle("_heavy_long.pkl").reset_index()  # columns date, symbol
out = {}
for sp in ["DEV", "VAL", "LEG"]:
    m = X[X.split == sp]
    ev = m[m.ev3].sort_values(["symbol", "date"]).copy()
    # executable: event minus universe absolute net (same days, same cost)
    uni = m.exec5.mean()
    out.setdefault(sp, {})
    out[sp]["exec5_events_net_cost0.5"] = float(ev.exec5.mean())
    out[sp]["exec5_universe_net_cost0.5"] = float(uni)
    out[sp]["exec5_event_minus_universe"] = float(ev.exec5.mean() - uni)
    out[sp]["exec5_events_n_fillable"] = int(ev.exec5.notna().sum())
    out[sp]["exec5_events_net_cost1.0"] = float((ev.exec5 - 0.005).mean())
    out[sp]["exec5_universe_net_cost1.0"] = float(uni - 0.005)
    # non-overlapping: keep first event per stock, skip events within 20 sessions of previous kept event for same stock
    keep = []
    for s, g in ev.groupby("symbol"):
        last = None
        dates = sorted(g.date.unique())
        idx = {d: i for i, d in enumerate(sorted(m.date.unique()))}
        last_i = -999
        for _, r in g.iterrows():
            i = idx[r.date]
            if i - last_i >= 20:
                keep.append(r.name); last_i = i
    nov = ev.loc[keep]
    out[sp]["nonoverlap_n"] = int(len(nov))
    out[sp]["nonoverlap_fex5_mean"] = float(nov.fex5.mean())
    out[sp]["nonoverlap_fex5_excl_top10_stocks"] = float(nov[~nov.symbol.isin(ev.groupby("symbol").size().nlargest(10).index)].fex5.mean())
    # stock-clustered SE on event fex5
    g = ev.groupby("symbol").fex5
    mean = ev.fex5.mean(); e = ev.fex5 - mean
    rs = e.groupby(ev.symbol).sum(); G = len(rs)
    out[sp]["fex5_mean_stock_clustered_se"] = float(np.sqrt((rs ** 2).sum() * G / (G - 1)) / len(ev))
    out[sp]["fex5_mean"] = float(mean)
    # sector counts and means (sectors with >=30 DEV events)
    out[sp]["sectors"] = ev.groupby("sector").fex5.agg(["mean", "size"]).round(5).sort_values("size", ascending=False).head(12).to_dict("index")
json.dump(out, open("extra_checks_results.json", "w"), indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
for sp in out:
    print("==", sp, {k: round(v, 5) if isinstance(v, float) else v for k, v in out[sp].items() if k != "sectors"})
    print("   sectors", {k: (round(v["mean"] * 100, 2), v["size"]) for k, v in out[sp]["sectors"].items()})
