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


def test_announcements_recent_and_scheduled_meeting():
    anns = [{"date": "2026-12-02", "title": "Board Meeting Other Than Financial Results", "event_type": "meeting_governance",
             "sub_type": "board_meeting", "meeting_at": "2026-12-12"},
            {"date": "2026-11-30", "title": "Disclosure", "event_type": "material_disclosure", "sub_type": "other",
             "meeting_at": None},
            {"date": "2026-10-22", "title": "Financial Results", "event_type": "financials", "sub_type": "financial_result",
             "meeting_at": None}]
    assert rev.cell([], rev.announcement_events(anns, S)) == "BM non-results 12 Dec (upcoming); Material info 30 Nov"


def test_same_meeting_from_both_sources_shown_once():
    c = rev.cell(rev.meeting_events([{"meeting_date": "2026-12-08"}], S),
                 rev.announcement_events([{"date": "2026-11-19", "title": "Board Meeting", "sub_type": "board_meeting",
                                           "meeting_at": "2026-12-08"}], S))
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
    monkeypatch.setitem(sys.modules, "investify_company",
                        types.SimpleNamespace(fetch_company_announcements=lambda s: (seen.append(s), [])[1]))
    monkeypatch.setitem(sys.modules, "scs_announcements", fake)
    monkeypatch.setenv("SUPPORT_SETUPS_NETWORK", "1")
    rt.fetch_meetings("LOTCHEM")
    rt.fetch_announcements("LOTCHEM")
    assert seen == ["NOVENTRA", "NOVENTRA"]


def test_upcoming_list_adds_non_results_meeting():
    ev = rev.events_for(["LOADS", "OGDC"], S, fetch=lambda s: [], fetch_ann=lambda s: [], pause=0,
                        upcoming={"LOADS": ["2026-12-15", "2026-11-01"]})
    assert ev == {"LOADS": "BM 15 Dec (upcoming)", "OGDC": rev.NONE}


def test_investify_parser_keeps_facts_only():
    import json as _j
    sys.path.insert(0, "backend")
    import investify_company as ic
    item = {"externalId": "dps:pdf:1", "symbol": "EPQL", "announcedAt": "2026-12-04T09:57:00.000Z",
            "title": "Board Meeting Other Than Financial Results", "classification": {"eventType": "meeting_governance",
            "subType": "board_meeting"}, "display": {"headline": "AI text"},
            "details": {"boardMeeting": {"meetingAt": "2026-12-14 15:00"}}}
    payload = 'xx"items":' + _j.dumps([item]) + ',"more":1'
    html = '<script>self.__next_f.push([1,' + _j.dumps(payload) + '])</script>'
    assert ic._items(html)[0]["symbol"] == "EPQL"
    assert ic.facts(ic._items(html)[0]) == {"date": "2026-12-04", "title": "Board Meeting Other Than Financial Results",
                                           "event_type": "meeting_governance", "sub_type": "board_meeting",
                                           "meeting_at": "2026-12-14"}


def test_investify_module_needs_only_requests():
    # The daily report workflow installs requests/pandas/reportlab only: no bs4/lxml.
    import ast, pathlib
    tree = ast.parse(pathlib.Path("backend/investify_company.py").read_text())
    mods = {n.names[0].name.split(".")[0] if isinstance(n, ast.Import) else (n.module or "").split(".")[0]
            for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))}
    assert mods <= {"json", "re", "datetime", "requests", "sys"}, mods
