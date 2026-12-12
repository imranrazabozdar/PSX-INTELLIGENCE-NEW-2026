"""Experiment 3 execution forensics. Frozen rule unchanged: HGB(top3) fit DEV, scored VAL.
Fillability: a BUY at open t+1 is impossible if the stock opened at the upper circuit (gap >= +9.5%).
A SELL at close t+5 is impossible if day t+5 closed at the lower circuit (return <= -9.5%).
Lower-circuit buys and upper-circuit sells are treated as fillable (conservative in the other direction is reported too)."""
import json
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from common import build, split, FEATS
long, W = build()
dev, val, leg = split(long)
TOP3 = ["ret5", "amihud", "compress"]
m = HistGradientBoostingRegressor(max_depth=3, max_iter=200, learning_rate=0.05, random_state=1).fit(dev[TOP3].values, dev["y"].values)
out = {}
def run(df, score, mask, cost_extra=0.0):
    d = df[mask].assign(_s=score[mask], yy=df["y"][mask] - cost_extra)
    top, univ, days = [], [], 0
    for _, x in d.groupby(level=0):
        if len(x) < 30: continue
        r = x["_s"].rank(pct=True)
        top.append(x.loc[r >= 0.9, "yy"].mean()); univ.append(x["yy"].mean()); days += 1
    return dict(top_net=float(np.nanmean(top)), universe_net=float(np.nanmean(univ)), excess=float(np.nanmean(np.array(top) - np.array(univ))), days=days, rows=int(len(d)))
for name, df in [("DEV", dev), ("VAL", val)]:
    sc = m.predict(df[TOP3].values) if name == "VAL" else HistGradientBoostingRegressor(max_depth=3, max_iter=200, learning_rate=0.05, random_state=1).fit(dev[TOP3].values, dev["y"].values).predict(df[TOP3].values)
    sc = pd.Series(sc, index=df.index)
    up_entry = df.entry_gap >= 0.095
    lo_exit = df.exit_day_ret <= -0.095
    allm = pd.Series(True, index=df.index)
    res = {}
    res["all_cost0.5"] = run(df, sc, allm)
    res["cost1.0"] = run(df, sc, allm, 0.005)
    res["cost1.5"] = run(df, sc, allm, 0.010)
    res["excl_upper_locked_buy"] = run(df, sc, ~up_entry)
    res["excl_lower_locked_sell"] = run(df, sc, ~lo_exit)
    res["excl_both_unfillable"] = run(df, sc, ~(up_entry | lo_exit))
    res["share_top_decile_upper_locked_buy"] = float(up_entry[sc.groupby(level=0).rank(pct=True) >= 0.9].mean())
    res["share_top_decile_lower_locked_sell"] = float(lo_exit[sc.groupby(level=0).rank(pct=True) >= 0.9].mean())
    out[name] = res
json.dump(out, open("forensic_exec_results.json", "w"), indent=2)
print(json.dumps(out, indent=1))

# ---- check: which lock direction drives the old collapse? (entry gap-down buys are fillable; test both directions)
extra = {}
for name, df in [("DEV", dev), ("VAL", val)]:
    sc = pd.Series(HistGradientBoostingRegressor(max_depth=3, max_iter=200, learning_rate=0.05, random_state=1).fit(dev[TOP3].values, dev["y"].values).predict(df[TOP3].values), index=df.index)
    down_entry = df.entry_gap <= -0.095
    up_entry = df.entry_gap >= 0.095
    lo_exit = df.exit_day_ret <= -0.095
    allm = pd.Series(True, index=df.index)
    extra[name] = {
        "excl_gap_down_entries_both_fillable_check": run(df, sc, ~down_entry),
        "excl_gap_either_direction_entry": run(df, sc, ~(down_entry | up_entry)),
        "top_decile_share_gap_down_entry": float(down_entry[sc.groupby(level=0).rank(pct=True) >= 0.9].mean()),
        "top_decile_mean_fwd_when_gap_down_entry": float(df.y[(sc.groupby(level=0).rank(pct=True) >= 0.9) & down_entry].mean()),
        "top_decile_mean_fwd_when_not_gap_down": float(df.y[(sc.groupby(level=0).rank(pct=True) >= 0.9) & ~down_entry].mean()),
    }
json.dump(extra, open("forensic_exec_lockcheck.json", "w"), indent=2)
print(json.dumps(extra, indent=1))
