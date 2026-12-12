import numpy as np, pandas as pd
from sklearn.feature_selection import mutual_info_regression
from sklearn.ensemble import HistGradientBoostingRegressor
from common import build, split, FEATS
long, W = build()
dev, val, leg = split(long)
print("rows total", len(long), "DEV", len(dev), "VAL", len(val))
sub = dev.sample(min(len(dev), 60000), random_state=1)
mi = pd.Series(mutual_info_regression(sub[FEATS].values, sub["y"].values, n_neighbors=5, random_state=1), index=FEATS).sort_values(ascending=False)
print(mi.round(5).to_dict())
top3 = list(mi.index[:3]); print("top3", top3)
hgb = HistGradientBoostingRegressor(max_depth=3, max_iter=200, learning_rate=0.05, random_state=1).fit(dev[top3].values, dev["y"].values)
def spread(df, score):
    out = []
    for d, x in df.assign(s=score).groupby(level=0):
        if len(x) < 30: continue
        r = x["s"].rank(pct=True)
        out.append(x.loc[r >= 0.9, "y"].mean() - x.loc[r <= 0.1, "y"].mean())
    return float(np.mean(out))
print("VAL spread reproduced", spread(val, hgb.predict(val[top3].values)))
