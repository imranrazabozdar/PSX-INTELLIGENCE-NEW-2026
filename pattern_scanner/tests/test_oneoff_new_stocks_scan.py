"""Unit tests for analysis/oneoff_new_stocks_scan.py pure helpers (synthetic data only, no DB)."""
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from analysis import oneoff_new_stocks_scan as S  # noqa: E402


def test_filter_keeps_only_target_date_rows():
    rows = [
        {"symbol": "A", "signal_date": "2026-11-27", "state": "CONFIRMED"},
        {"symbol": "B", "signal_date": "2026-11-26", "state": "CONFIRMED"},
        {"symbol": "C", "signal_date": "2026-11-27", "state": "FORMING"},
        {"symbol": "D", "signal_date": "2026-11-28", "state": "FORMING"},
        {"symbol": "E", "signal_date": "2026-11-27T00:00:00", "state": "FORMING"},
    ]
    kept = S.filter_to_target(rows)
    assert [r["symbol"] for r in kept] == ["A", "C", "E"]


def test_filter_handles_missing_key():
    assert S.filter_to_target([{"symbol": "A"}]) == []


def test_chunk_query_is_select_only_and_caps_window():
    sql = S.chunk_query(3)
    assert sql.strip().upper().startswith("SELECT")
    for bad in ("INSERT", "UPDATE", "DELETE", "CREATE", "DROP", "REPLACE", "ALTER"):
        assert not re.search(rf"\b{bad}\b", sql, re.I), bad
    assert "ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY trade_date DESC)" in sql
    assert "rn <= ?" in sql
    assert "trade_date <= ?" in sql
    assert "trade_date >= ?" in sql


def test_chunk_params_match_placeholders():
    syms = ["AAA", "BBB", "CCC"]
    sql = S.chunk_query(len(syms))
    params = S.chunk_params(syms)
    assert sql.count("?") == len(params)
    assert params[:3] == ("AAA", "BBB", "CCC")
    assert params[3] == S.floor_date()
    assert params[4] == "2026-11-27"
    assert params[5] == S.MAX_BARS == 400


def test_chunks_size_25():
    syms = [f"S{i}" for i in range(60)]
    parts = list(S.chunks(syms))
    assert [len(p) for p in parts] == [25, 25, 10]
    assert sum(parts, []) == syms


def test_assert_read_only_rejects_writes():
    with pytest.raises(ValueError):
        S.assert_read_only("INSERT INTO daily_ohlc VALUES (1)")
    with pytest.raises(ValueError):
        S.assert_read_only("SELECT 1; DELETE FROM daily_ohlc")
    assert S.assert_read_only("SELECT 1") == "SELECT 1"


def test_nml_rule_uses_first_bar():
    assert S.keep_nml("2025-06-01") is True
    assert S.keep_nml("2025-01-01") is False
    assert S.keep_nml("2024-12-31") is False
    assert S.keep_nml(None) is False


def test_select_symbols_applies_nml_rule_and_universe():
    universe = [s for s in S.NEW_SYMBOLS if s != "NCL"] + ["OTHER"]
    lookup = {"NML": "2023-03-01"}
    syms, skipped = S.select_symbols(universe, lambda s: lookup.get(s))
    assert "NML" not in syms
    assert "NCL" in skipped[0][0] or any(s == "NCL" for s, _ in skipped)
    assert all(s in universe for s in syms)
    syms2, _ = S.select_symbols(universe, lambda s: "2026-01-15")
    assert "NML" in syms2


def test_write_pdf_creates_pdf_header_from_synthetic_input(tmp_path):
    bulk = [{"symbol": "AAA", "pattern": "Double Bottom", "state": "CONFIRMED",
             "signal_date": "2026-11-27"}]
    wyck = [{"symbol": "BBB", "accumulation_score": 3.5, "signal_type": "ACCUMULATION"}]
    obv = [{"symbol": "CCC", "close": 12.34}]
    meta = {"symbols": ["AAA", "BBB", "CCC"], "skipped": ["NML (first bar 2024-01-01)"],
            "rows_read": 10, "symbols_with_bars": 3}
    path = S.write_pdf(str(tmp_path), wyck, bulk, obv, meta)
    assert path.endswith("oneoff_new_stocks_0127.pdf")
    with open(path, "rb") as f:
        assert f.read(5) == b"%PDF-"


def test_write_pdf_handles_empty_sections(tmp_path):
    meta = {"symbols": [], "skipped": [], "rows_read": 0, "symbols_with_bars": 0}
    path = S.write_pdf(str(tmp_path), [], [], [], meta)
    with open(path, "rb") as f:
        assert f.read(5) == b"%PDF-"
