from claude_usage.collector import UsageStats
from claude_usage.skins._adapter import build_sections

def _claude():
    s = UsageStats(session_utilization=0.52, session_reset=1, weekly_utilization=0.23, weekly_reset=1)
    return s

def test_claude_session_weekly_rows_present():
    secs = build_sections([("CLAUDE", _claude())])
    assert [r.label for r in secs[0].rows] == ["session", "weekly"]
    assert secs[0].title == "CLAUDE"

def test_fable_hidden_when_used_up():
    s = _claude(); s.scoped_label = "Fable"; s.scoped_utilization = 1.0; s.scoped_reset = 1
    labels = [r.label for r in build_sections([("CLAUDE", s)])[0].rows]
    assert "Fable" not in labels

def test_fable_shown_when_present_and_not_full():
    s = _claude(); s.scoped_label = "Fable"; s.scoped_utilization = 0.78; s.scoped_reset = 1
    labels = [r.label for r in build_sections([("CLAUDE", s)])[0].rows]
    assert labels == ["session", "weekly", "Fable"]

def test_fable_hidden_when_not_in_plan():
    s = _claude(); s.scoped_label = ""; s.scoped_utilization = 0.0
    assert [r.label for r in build_sections([("CLAUDE", s)])[0].rows] == ["session", "weekly"]

def test_codex_only_reported_windows_with_window_labels():
    # Codex free: only the 30d window (mapped to weekly_* with weekly_label "30d"), no session.
    s = UsageStats(weekly_utilization=0.05, weekly_reset=1)
    s.weekly_label = "30d"
    secs = build_sections([("GPT-5.5", s)])
    assert secs[0].title == "GPT-5.5"
    assert [r.label for r in secs[0].rows] == ["30d"]   # no session row

def test_codex_plus_shows_both_windows():
    s = UsageStats(session_utilization=0.22, session_reset=1, weekly_utilization=0.05, weekly_reset=1)
    s.session_label = "5h"; s.weekly_label = "30d"
    assert [r.label for r in build_sections([("GPT-5.5", s)])[0].rows] == ["5h", "30d"]

def test_two_providers_two_sections_in_order():
    secs = build_sections([("CLAUDE", _claude()), ("GPT-5.5", UsageStats(weekly_reset=1, weekly_utilization=0.05))])
    assert [x.title for x in secs] == ["CLAUDE", "GPT-5.5"]

def test_fraction_clamped_to_unit_interval():
    over = UsageStats(session_utilization=1.5, session_reset=1,
                      weekly_utilization=-0.3, weekly_reset=1)
    rows = build_sections([("CLAUDE", over)])[0].rows
    by = {r.label: r.fraction for r in rows}
    assert by["session"] == 1.0     # clamped down from 1.5
    assert by["weekly"] == 0.0      # clamped up from -0.3


def test_reset_ts_carried_per_row():
    s = UsageStats(session_utilization=0.5, session_reset=111,
                   weekly_utilization=0.2, weekly_reset=222)
    by = {r.label: r.reset_ts for r in build_sections([("CLAUDE", s)])[0].rows}
    assert by["session"] == 111 and by["weekly"] == 222


def test_row_shown_when_only_reset_positive_util_zero():
    # OR-semantics: reset>0 with utilization==0 still shows the row;
    # a window with both zero is hidden.
    s = UsageStats(session_utilization=0.0, session_reset=999,
                   weekly_utilization=0.0, weekly_reset=0)
    labels = [r.label for r in build_sections([("CLAUDE", s)])[0].rows]
    assert labels == ["session"]
