import sqlite3
from datetime import date

from fire_engine import report_events as rev

S = date(2026, 12, 7)


def test_upcoming_and_recent_meetings():
    m = [{"meeting_date": "2026-12-12", "period": "1Q27"}, {"meeting_date": "2026-12-01", "period": "FY26", "ex_date": "2026-12-15"},
         {"meeting_date": "2026-10-01", "period": "FY25"}]
    c = rev.cell(rev.meeting_events(m, S), [])
    assert "BM 1Q27 12 Dec (upcoming)" in c and "BM FY26 01 Dec" in c and "ex-date 15 Dec (upcoming)" in c
    assert "FY25" not in c


def test_nothing_found_and_unavailable():
    assert rev.cell(rev.meeting_events([{"meeting_date": "2026-09-01"}], S), []) == rev.NONE
    assert rev.cell(rev.meeting_events(None, S), []) == rev.NA


def test_stored_announcements_window_and_missing_table():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    assert rev.stored_announcements(c, S) == {}  # no table -> skipped, no error
    c.execute("create table source_items (event_date text, title text, source_metadata_json text, document_type text)")
    c.executemany("insert into source_items values (?,?,?, 'announcement')", [
        ("2026-12-03", "Disclosure of material information", '{"ticker": "LOTCHEM", "category": "Material Information"}'),
        ("2026-11-01", "Old notice", '{"ticker": "LOTCHEM", "category": "Notice"}')])
    ev = rev.events_for(["LOTCHEM", "OGDC"], S, conn=c, fetch=lambda s: [], pause=0)
    assert ev["LOTCHEM"] == "Material Information 03 Dec"
    assert ev["OGDC"] == rev.NONE


def test_fetch_failure_is_na():
    def boom(s):
        raise RuntimeError
    assert rev.events_for(["X"], S, fetch=boom, pause=0) == {"X": rev.NA}


def test_name_override():
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
    import names
    m = names._apply_overrides({"LOTCHEM": {"name": "Lotte Chemical Pakistan Limited", "sector": "CHEMICAL"}})
    assert m["LOTCHEM"]["name"].startswith("Noventra") and m["LOTCHEM"]["sector"] == "CHEMICAL"


def test_lotchem_calendar_alias(monkeypatch):
    import sys, os, types
    from fire_engine import report_tags as rt
    seen = []
    fake = types.SimpleNamespace(fetch_board_meetings=lambda s: (seen.append(s), __import__("pandas").DataFrame([{"meeting_date": "2026-10-15"}]))[1])
    monkeypatch.setitem(sys.modules, "scs_announcements", fake)
    monkeypatch.setenv("SUPPORT_SETUPS_NETWORK", "1")
    assert rt.fetch_meetings("LOTCHEM") and seen == ["NOVENTRA"]
