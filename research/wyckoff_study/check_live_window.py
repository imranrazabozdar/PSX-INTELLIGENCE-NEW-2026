"""Agreement of the full-history daily-only score with the live scanner's 90-calendar-day window (500 random liquid stock-days, seed 42)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "."); from fire_engine.wyckoff_detector import WyckoffDetector
P = pd.read_pickle(sys.argv[1]); P["date"] = pd.to_datetime(P.date); det = WyckoffDetector()
s = P[(P.v50 >= 1e5) & (P.date >= "2022-06-01")].sample(500, random_state=42); ok = 0; sc = 0
for r in s.itertuples():
    g = P[(P.symbol == r.symbol) & (P.date <= r.date) & (P.date > r.date - pd.Timedelta(days=90))].set_index("date")
    a = det.detect_stealth_accumulation(g[["open", "high", "low", "close", "volume"]], None).iloc[-1]
    ok += {"NO_SIGNAL": 0, "WATCH": 1, "READY": 2, "EXTREME": 3}[a.signal_type] == r.tier_d; sc += a.accumulation_score == r.score_d
print(f"tier agreement {ok/len(s):.3f}, score agreement {sc/len(s):.3f}, n={len(s)}")
