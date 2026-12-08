import sys
import types
from datetime import date

import pandas as pd

from fire_engine import report_events as rev

S = date(2026, 12, 7)


def test_calendar_upcoming_and_recent_meetings():
    m = [{"meeting_date": "2026-12-12", "period": "1Q27"}, {"meeting_date": "2026-12-01", "period": "FY26", "ex_date": "2026-12-15"},
         {"meeting_date": "2026-10-01", "period": "FY25"}]
    c = rev.cell(rev.meeting_events(m, S), [])
    assert "BM 12 Dec (upcoming)" in c and "BM FY26 01 Dec" in c and "ex-date 15 Dec (upcoming)" in c
    assert "FY25" not in c


def test_announcements_recent_and_announced_meeting():
    anns = [{"type": "Material Information", "date": "2026-11-30", "description": "Disclosure of material information"},
            {"type": "Board Meetings", "date": "2026-11-19", "description": "Board Meeting at 08-Dec-2026"},
            {"type": "Shareholder Meetings", "date": "2026-11-06", "description": "Notice of AGM"}]
    c = rev.cell([], rev.announcement_events(anns, S))
    assert c == "Material info 30 Nov"  # 19 Nov notice is outside the window; its 08-Dec date is not trusted


def test_same_meeting_from_both_sources_shown_once():
    c = rev.cell(rev.meeting_events([{"meeting_date": "2026-12-08"}], S),
                 rev.announcement_events([{"type": "Board Meetings", "date": "2026-11-19",
                                           "description": "Board Meeting at 08-Dec-2026"}], S))
    assert c == "BM 08 Dec (upcoming)"


def test_nothing_found_and_unavailable():
    assert rev.cell(rev.meeting_events([{"meeting_date": "2026-09-01"}], S), []) == rev.NONE
    assert rev.cell(None, None) == rev.NA
    assert rev.events_for(["X"], S, fetch=lambda s: None, fetch_ann=lambda s: None, pause=0) == {"X": rev.NA}


def test_fetch_failure_is_na():
    def boom(s):
        raise RuntimeError
    assert rev.events_for(["X"], S, fetch=boom, pause=0) == {"X": rev.NA}


def test_snapshot_parser():
    html = ('<table id="ContentPlaceHolder1_GridView1"><tr><th>Ann Type</th></tr><tr>\n<td>Material Information</td>'
            '<td>06-Oct-2026</td><td>Name changed to Noventra &amp; Co</td><td><a>View</a></td></tr></table>')
    sys.path.insert(0, "backend")
    import scs_announcements as sa
    fake = types.SimpleNamespace(get=lambda *a, **k: types.SimpleNamespace(text=html, raise_for_status=lambda: None))
    orig, sa.requests = sa.requests, fake
    try:
        assert sa.fetch_recent_announcements("X") == [{"type": "Material Information", "date": "2026-10-06",
                                                       "description": "Name changed to Noventra & Co"}]
    finally:
        sa.requests = orig


def test_name_override():
    sys.path.insert(0, "backend")
    import names
    m = names._apply_overrides({"LOTCHEM": {"name": "Lotte Chemical Pakistan Limited", "sector": "CHEMICAL"}})
    assert m["LOTCHEM"]["name"].startswith("Noventra") and m["LOTCHEM"]["sector"] == "CHEMICAL"


def test_lotchem_alias_for_both_scs_reads(monkeypatch):
    from fire_engine import report_tags as rt
    seen = []
    fake = types.SimpleNamespace(
        fetch_board_meetings=lambda s: (seen.append(s), pd.DataFrame([{"meeting_date": "2026-10-15"}]))[1],
        fetch_recent_announcements=lambda s: (seen.append(s), [])[1])
    monkeypatch.setitem(sys.modules, "scs_announcements", fake)
    monkeypatch.setenv("SUPPORT_SETUPS_NETWORK", "1")
    rt.fetch_meetings("LOTCHEM")
    rt.fetch_announcements("LOTCHEM")
    assert seen == ["NOVENTRA", "NOVENTRA"]


def test_upcoming_list_adds_non_results_meeting():
    ev = rev.events_for(["LOADS", "OGDC"], S, fetch=lambda s: [], fetch_ann=lambda s: [], pause=0,
                        upcoming={"LOADS": ["2026-12-15", "2026-11-01"]})
    assert ev == {"LOADS": "BM 15 Dec (upcoming)", "OGDC": rev.NONE}
