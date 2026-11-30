"""spring_ignition_scanner.py -- 3-stage "Spring Ignition" scanner on PSX daily bars.

Fully vectorized indicator layer (pandas + NumPy) with a small per-symbol state
machine on top:

  Stage 1  PRE_IGNITION_COIL   2 core gates (tight stderr + MA pinch; OBV or PVT slope
                               >= 0) AND a composite coil score >= 3 of 5.
  Stage 2  IGNITION_BREAKOUT   a Stage 1 coil 1-7 sessions earlier AND 2 core gates
                               (Keltner-upper + 1D cloud breakout; Vol_Osc > 25 with
                               PKR 5m liquidity) AND a composite expansion score >= 1 of 2.
                               VPVR overhead volume is exposed as vpvr_quality (not a gate).
  Stage 3  TRAILING_EXIT       first close after a Stage 2 entry that loses the
                               Keltner upper band and the Kijun-26 with RVI < 40.

No lookahead: every indicator at bar t uses bars <= t only. Ichimoku clouds are
the values computed 26 bars earlier (shift(+26) projection, i.e. what is visible
on bar t), and the weekly cloud is taken from the completed prior week
(weekly series .shift(1) before it is aligned to daily bars).

Only SELECT access is used here (ReadOnlyDB refuses anything else).

Caveat: this is a pattern signal, not a probability of profit. Its performance
on PSX data is measured by analysis/spring_backtest.py, not assumed.
"""
import numpy as np
import pandas as pd

SIGNAL_COIL = "PRE_IGNITION_COIL"
SIGNAL_IGNITION = "IGNITION_BREAKOUT"
SIGNAL_EXIT = "TRAILING_EXIT"

LIQ_MIN_PKR = 5_000_000
VPVR_BARS = 60
VPVR_BINS = 24
CLOUD_SHIFT = 26

_RENAME = {"trade_date": "date", "Date": "date", "date": "date",
           "Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume",
           "open": "open", "high": "high", "low": "low", "close": "close", "volume": "volume"}


class ReadOnlyDB:
    """Wraps a DB connection; only SELECT/PRAGMA statements are executed."""

    def __init__(self, conn):
        self.conn = conn
        self.writes_refused = 0
        self.reads = 0

    def query(self, sql, params=()):
        head = sql.strip().split(None, 1)[0].upper() if sql.strip() else ""
        if head not in ("SELECT", "PRAGMA"):
            self.writes_refused += 1
            raise RuntimeError("non-read statement refused by read-only scanner")
        self.reads += 1
        return [dict(r) for r in self.conn.execute(sql, params).fetchall()]


# ---------------------------------------------------------------- input handling
def normalise_bars(df: pd.DataFrame) -> pd.DataFrame:
    """Accepts Date/Open/... or trade_date/open/... and returns sorted daily bars."""
    d = df.rename(columns={c: _RENAME.get(c, str(c).lower()) for c in df.columns})
    d = d[["date", "open", "high", "low", "close", "volume"]].copy()
    d["date"] = pd.to_datetime(d["date"])
    for c in ("open", "high", "low", "close", "volume"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.dropna(subset=["high", "low", "close", "volume"])
    return d.drop_duplicates("date").sort_values("date").reset_index(drop=True)


# ---------------------------------------------------------------- vectorized primitives
def _windows(a: np.ndarray, n: int) -> np.ndarray:
    return np.lib.stride_tricks.sliding_window_view(np.asarray(a, dtype=float), n)


def rolling_regression(close: np.ndarray, n: int = 14):
    """Trailing n-bar OLS of close on x = 0..n-1.

    Returns (slope, standard_error) per bar, NaN for the first n-1 bars.
    Standard error = sqrt(SSE / (n - 2)) of the residuals.
    """
    x = np.arange(n, dtype=float)
    xc = x - x.mean()
    sxx = float((xc ** 2).sum())
    w = _windows(close, n)
    ym = w.mean(axis=1)
    slope = (w @ xc) / sxx
    intercept = ym - slope * x.mean()
    resid = w - (intercept[:, None] + slope[:, None] * x[None, :])
    se = np.sqrt((resid ** 2).sum(axis=1) / (n - 2))
    pad = np.full(n - 1, np.nan)
    return np.concatenate([pad, slope]), np.concatenate([pad, se])


def _mid(high: pd.Series, low: pd.Series, n: int) -> pd.Series:
    return (high.rolling(n).max() + low.rolling(n).min()) / 2


def dorsey_rvi(close: pd.Series, period: int = 10) -> pd.Series:
    """Dorsey Relative Volatility Index, 0-100.

    Rolling sample std of close; the std is routed to an up bucket on up-closes and
    a down bucket otherwise; both are Wilder-smoothed over `period`; RVI = 100*U/(U+D).
    """
    sd = close.rolling(period).std()
    diff = close.diff()
    up = sd.where(diff > 0, 0.0)
    dn = sd.where((diff <= 0) & diff.notna(), 0.0)
    up_s = up.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    dn_s = dn.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    denom = up_s + dn_s
    return (100 * up_s / denom).where(denom > 0)


def volume_oscillator(volume: pd.Series) -> pd.Series:
    e5 = volume.ewm(span=5, adjust=False).mean()
    e10 = volume.ewm(span=10, adjust=False).mean()
    return ((e5 - e10) / e10 * 100).replace([np.inf, -np.inf], np.nan)


def mfi(high, low, close, volume, n: int = 14) -> pd.Series:
    tp = (high + low + close) / 3
    raw = tp * volume
    d = tp.diff()
    pos = raw.where(d > 0, 0.0).rolling(n).sum()
    neg = raw.where(d < 0, 0.0).rolling(n).sum()
    total = pos + neg
    # Identical to 100 - 100/(1 + pos/neg), without the division by zero.
    return (100 * pos / total).where(total > 0)


def kst(close: pd.Series):
    """KST(10,15,20,30,10,10,10,15) with a 9-period SMA signal."""
    def roc(n):
        return (close / close.shift(n) - 1) * 100
    k = (roc(10).rolling(10).mean() + 2 * roc(15).rolling(10).mean()
         + 3 * roc(20).rolling(10).mean() + 4 * roc(30).rolling(15).mean())
    return k, k.rolling(9).mean()


def keltner(close, high, low, ema_n: int = 20, atr_n: int = 20):
    mid = close.ewm(span=ema_n, adjust=False).mean()
    tr = pd.concat([high - low, (high - close.shift()).abs(), (low - close.shift()).abs()],
                   axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / atr_n, adjust=False, min_periods=atr_n).mean()
    return mid, mid + atr, mid - atr, atr


def weekly_cloud(d: pd.DataFrame):
    """Weekly (W-FRI last close) Senkou A/B projected +26 weeks, then shift(1) so a
    week only uses fully completed prior weeks. Returned indexed by week-end Friday."""
    wk = (d.set_index("date")[["high", "low", "close"]]
          .resample("W-FRI").agg({"high": "max", "low": "min", "close": "last"})
          .dropna())
    sa = (((_mid(wk["high"], wk["low"], 9) + _mid(wk["high"], wk["low"], 26)) / 2)
          .shift(CLOUD_SHIFT))
    sb = _mid(wk["high"], wk["low"], 52).shift(CLOUD_SHIFT)
    return sa.shift(1), sb.shift(1)


def align_weekly_to_daily(dates: pd.Series, weekly: pd.Series) -> np.ndarray:
    """Daily bar on date d takes the weekly value at the Friday on/after d (its own
    week's label) via an as-of backward match, so the value is the shifted one."""
    dates = pd.to_datetime(dates).reset_index(drop=True)
    label = dates + pd.to_timedelta((4 - dates.dt.weekday) % 7, unit="D")
    right = weekly.dropna().rename("v").rename_axis("wk").reset_index()
    left = pd.DataFrame({"key": label, "pos": np.arange(len(dates))}).sort_values("key")
    m = pd.merge_asof(left, right.sort_values("wk"), left_on="key", right_on="wk",
                      direction="backward").sort_values("pos")
    return m["v"].to_numpy(dtype=float)


def vpvr_poc(close: pd.Series, volume: pd.Series, n: int = VPVR_BARS, bins: int = VPVR_BINS):
    """Trailing n-bar volume profile. Returns (POC price, overhead share) arrays.

    POC = midpoint of the bin holding the most volume among `bins` equal price bins
    spanning the window's close range. overhead share = fraction of the window's
    volume transacted in the top 30% of that range.
    """
    c = _windows(close.to_numpy(), n)
    v = _windows(volume.to_numpy(), n)
    lo = c.min(axis=1)
    hi = c.max(axis=1)
    span = hi - lo
    safe = np.where(span > 0, span, 1.0)
    idx = np.clip(np.floor((c - lo[:, None]) / safe[:, None] * bins), 0, bins - 1).astype(np.int64)
    flat = (np.arange(c.shape[0])[:, None] * bins + idx).ravel()
    by_bin = np.bincount(flat, weights=v.ravel(), minlength=c.shape[0] * bins)
    best = by_bin.reshape(-1, bins).argmax(axis=1)
    poc = lo + (best + 0.5) * span / bins
    top = c >= (lo + 0.7 * span)[:, None]
    tot = v.sum(axis=1)
    share = np.where(tot > 0, (v * top).sum(axis=1) / np.where(tot > 0, tot, 1.0), np.nan)
    pad = np.full(n - 1, np.nan)
    return np.concatenate([pad, poc]), np.concatenate([pad, share])


# ---------------------------------------------------------------- indicator frame
def add_indicators(raw: pd.DataFrame) -> pd.DataFrame:
    d = normalise_bars(raw)
    c, h, l, v = d["close"], d["high"], d["low"], d["volume"]
    out = d.copy()

    out["sma20"] = c.rolling(20).mean()
    out["sma50"] = c.rolling(50).mean()
    out["ma_pinch_pct"] = (out["sma20"] - out["sma50"]).abs() / c

    slope_c, se14 = rolling_regression(c.to_numpy(), 14)
    out["stderr14"] = se14
    out["stderr_pct"] = se14 / c.to_numpy()

    out["rvi10"] = dorsey_rvi(c, 10)
    out["vol_osc"] = volume_oscillator(v)
    sign = np.sign(c.diff()).fillna(0.0)
    out["obv"] = (sign * v).cumsum()
    out["pvt"] = (c.pct_change().fillna(0.0) * v).cumsum()
    out["obv_slope30"] = rolling_regression(out["obv"].to_numpy(), 30)[0]
    out["pvt_slope30"] = rolling_regression(out["pvt"].to_numpy(), 30)[0]
    out["mfi14"] = mfi(h, l, c, v, 14)

    out["kst"], out["kst_signal"] = kst(c)

    out["kc_mid"], out["kc_upper"], out["kc_lower"], out["atr20"] = keltner(c, h, l)

    out["tenkan9"] = _mid(h, l, 9)
    out["kijun26"] = _mid(h, l, 26)
    out["senkou_a"] = ((out["tenkan9"] + out["kijun26"]) / 2).shift(CLOUD_SHIFT)
    out["senkou_b"] = _mid(h, l, 52).shift(CLOUD_SHIFT)
    out["chikou_above"] = c > c.shift(CLOUD_SHIFT)

    w_a, w_b = weekly_cloud(d)
    out["w_senkou_a"] = align_weekly_to_daily(d["date"], w_a)
    out["w_senkou_b"] = align_weekly_to_daily(d["date"], w_b)

    poc, share = vpvr_poc(c, v)
    out["vpvr_poc"] = poc
    out["overhead_vol_share"] = share
    return out


# ---------------------------------------------------------------- stage logic
# Thresholds (v2, refactor on the full 228-symbol cross-sectional distribution; they are
# NOT tuned on any single symbol, PASL included).
S1_STDERR_MAX = 0.020        # core 1a: stderr_pct
S1_PINCH_MAX = 0.035         # core 1a: ma_pinch_pct
S1_SCORE_MIN = 3             # composite coil score, out of 5
S1_RVI_MAX = 30.0            # score (b): min RVI_10 over trailing 5
S1_VOLOSC_MAX = -20.0        # score (c): min Vol_Osc over trailing 5
S1_MFI_MIN = 65.0            # score (d): max MFI_14 over trailing 50
S1_SENKOU_FLOOR = 0.95       # score (a): Close >= min(W_Senkou) * 0.95
S2_COIL_MIN_AGE = 1          # Stage 1 must be 1..S2_COIL_MAX_AGE sessions old
S2_COIL_MAX_AGE = 7
S2_VOLOSC_MIN = 25.0         # core 2b
S2_SCORE_MIN = 1             # composite expansion score, out of 2
S2_RVI_MIN = 55.0            # expansion (a): RVI_10 > 55
S2_SE_RATIO_MIN = 2.0        # expansion (b): StdErr_14 / StdErr_14.shift(2) >= 2.0


def stage1_core_gates(ind: pd.DataFrame):
    """Ordered core gates for PRE_IGNITION_COIL (each a boolean Series)."""
    return [
        ("S1 core: stderr_pct<0.020 & ma_pinch_pct<0.035",
         (ind["stderr_pct"] < S1_STDERR_MAX) & (ind["ma_pinch_pct"] < S1_PINCH_MAX)),
        ("S1 core: OBV slope30>=0 or PVT slope30>=0",
         (ind["obv_slope30"] >= 0) | (ind["pvt_slope30"] >= 0)),
    ]


def stage1_score_components(ind: pd.DataFrame) -> pd.DataFrame:
    """The five coil-score components (a)-(e), each a boolean column."""
    c = ind["close"]
    kst_d = ind["kst"].diff()
    rising3 = (kst_d > 0) & (kst_d.shift(1) > 0) & (kst_d.shift(2) > 0)
    comp = pd.DataFrame(index=ind.index)
    comp["a_senkou_floor"] = (c >= np.minimum(ind["w_senkou_a"], ind["w_senkou_b"]) * S1_SENKOU_FLOOR)
    comp["b_rvi_dip"] = ind["rvi10"].rolling(5).min() < S1_RVI_MAX
    comp["c_volosc_dip"] = ind["vol_osc"].rolling(5).min() < S1_VOLOSC_MAX
    comp["d_mfi_strength"] = ind["mfi14"].rolling(50).max() >= S1_MFI_MIN
    comp["e_kst"] = (ind["kst"] > 0) | ((ind["kst"] > ind["kst_signal"]) & rising3)
    return comp.fillna(False).astype(bool)


def stage1_score(ind: pd.DataFrame) -> pd.Series:
    return stage1_score_components(ind).sum(axis=1).astype(int)


def stage1_signal_bool(ind: pd.DataFrame) -> pd.Series:
    """PRE_IGNITION_COIL per bar: 2 core gates AND composite coil score >= 3 of 5."""
    ok = pd.Series(True, index=ind.index)
    for _, g in stage1_core_gates(ind):
        ok &= g.fillna(False).astype(bool)
    return (ok & (stage1_score(ind) >= S1_SCORE_MIN)).astype(bool)


def stage2_core_gates(ind: pd.DataFrame, s1: pd.Series):
    """Ordered core gates for IGNITION_BREAKOUT (the Stage 1 recency gate comes first)."""
    c = ind["close"]
    coil_recent = (s1.shift(1).fillna(False).astype(int)
                   .rolling(S2_COIL_MAX_AGE, min_periods=1).max().astype(bool))
    se_prev2 = ind["stderr14"].shift(2)
    se_ratio = (ind["stderr14"] / se_prev2).where(se_prev2 > 0)
    return [
        ("S2 recency: Stage 1 within prior 1..7 sessions", coil_recent),
        ("S2 core 1a: Close > KC_Upper(20,1)",
         c > ind["kc_upper"]),
        ("S2 core 1b: Close > max(1D Senkou A, 1D Senkou B)",
         c > np.maximum(ind["senkou_a"], ind["senkou_b"])),
        ("S2 core 2a: Vol_Osc > 25.0", ind["vol_osc"] > S2_VOLOSC_MIN),
        ("S2 core 2b: Close*Volume >= 5,000,000", c * ind["volume"] >= LIQ_MIN_PKR),
    ], se_ratio


def stage2_expansion_components(ind: pd.DataFrame, se_ratio: pd.Series) -> pd.DataFrame:
    comp = pd.DataFrame(index=ind.index)
    comp["a_rvi_expansion"] = ind["rvi10"] > S2_RVI_MIN
    comp["b_stderr_expansion"] = se_ratio >= S2_SE_RATIO_MIN
    return comp.fillna(False).astype(bool)


def vpvr_quality(ind: pd.DataFrame) -> pd.Series:
    """Quality column only (NOT a gate): share of trailing 60-bar volume transacted in the
    top 30% of the window's price range (overhead supply). Lower is cleaner."""
    return ind["overhead_vol_share"]


def label_stages(ind: pd.DataFrame) -> pd.DataFrame:
    s1 = stage1_signal_bool(ind)
    gates, se_ratio = stage2_core_gates(ind, s1)
    ok = pd.Series(True, index=ind.index)
    for _, g in gates:
        ok &= g.fillna(False).astype(bool)
    exp_comp = stage2_expansion_components(ind, se_ratio)
    s2 = (ok & (exp_comp.sum(axis=1) >= S2_SCORE_MIN)).astype(bool)

    c = ind["close"]
    exit_c = (
        (c < ind["kc_upper"]) & (c < ind["kijun26"]) & (ind["rvi10"] < 40)
    ).fillna(False).astype(bool)

    out = ind.copy()
    out["stage1"] = s1.to_numpy()
    out["stage1_score"] = stage1_score(ind).to_numpy()
    out["stage2"] = s2.to_numpy()
    out["stage2_score"] = exp_comp.sum(axis=1).to_numpy()
    out["vpvr_quality"] = vpvr_quality(ind).to_numpy()
    out["exit_cond"] = exit_c.to_numpy()
    out["signal"], out["in_trade"] = _run_state_machine(out["stage1"].to_numpy(),
                                                       out["stage2"].to_numpy(),
                                                       out["exit_cond"].to_numpy())
    return out


def _run_state_machine(s1, s2, ex):
    """FLAT -> (Stage 2) IN_TRADE -> (Stage 3) FLAT. Stage 2 only fires when flat;
    Stage 3 only after a Stage 2 entry. Priority on a bar: exit > breakout > coil."""
    n = len(s1)
    signal = np.full(n, "", dtype=object)
    in_trade = np.zeros(n, dtype=bool)
    trade = False
    for i in range(n):
        if trade and ex[i]:
            signal[i] = SIGNAL_EXIT
            trade = False
        elif (not trade) and s2[i]:
            signal[i] = SIGNAL_IGNITION
            trade = True
        elif s1[i]:
            signal[i] = SIGNAL_COIL
        in_trade[i] = trade
    return signal, in_trade


def extract_triggers(labelled: pd.DataFrame):
    """List of trades: entry (Stage 2) index and exit (Stage 3) index or None if open."""
    sig = labelled["signal"].to_numpy()
    trades = []
    open_i = None
    for i, s in enumerate(sig):
        if s == SIGNAL_IGNITION:
            open_i = i
            trades.append({"entry": i, "exit": None})
        elif s == SIGNAL_EXIT and open_i is not None:
            trades[-1]["exit"] = i
            open_i = None
    return trades


def scan_bars(raw: pd.DataFrame) -> pd.DataFrame:
    """Full pipeline: indicators + stage labels, one row per daily bar."""
    return label_stages(add_indicators(raw))


def latest_status(labelled: pd.DataFrame):
    """Signal on the most recent bar, or None. Used for live watchlist hits."""
    if labelled.empty:
        return None
    last = labelled.iloc[-1]
    if last["signal"] not in (SIGNAL_COIL, SIGNAL_IGNITION):
        return None
    return {
        "date": last["date"].strftime("%Y-%m-%d"),
        "signal": last["signal"],
        "close": round(float(last["close"]), 2),
        "kc_upper": round(float(last["kc_upper"]), 2),
        "rvi10": round(float(last["rvi10"]), 1),
        "vol_osc": round(float(last["vol_osc"]), 1),
        "mfi14": round(float(last["mfi14"]), 1),
        "stderr_pct": round(float(last["stderr_pct"]) * 100, 2),
        "vpvr_poc": round(float(last["vpvr_poc"]), 2),
    }


_BAR_SQL = ("SELECT trade_date, open, high, low, close, volume FROM daily_ohlc "
            "WHERE symbol = ? ORDER BY trade_date")


def load_symbol_bars(db, symbol: str) -> pd.DataFrame:
    """One ordered SELECT per symbol through a ReadOnlyDB-compatible wrapper."""
    return pd.DataFrame(db.query(_BAR_SQL, (symbol,)))


def scan_database(db, symbols=None):
    """Scan symbols (default: all symbols in daily_ohlc). Returns {symbol: labelled frame}.
    Symbols with too little history are skipped (returned as None)."""
    if symbols is None:
        rows = db.query("SELECT DISTINCT symbol FROM daily_ohlc ORDER BY symbol")
        symbols = [r["symbol"] for r in rows]
    out = {}
    for sym in symbols:
        bars = load_symbol_bars(db, sym)
        out[sym] = scan_bars(bars) if len(bars) >= 300 else None
    return out
