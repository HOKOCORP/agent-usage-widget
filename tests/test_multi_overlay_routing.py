# tests/test_multi_overlay_routing.py
# Pure projection logic — no Qt. The unified window feeds `build_sections`
# an ordered [(title, UsageStats)] list; titles prefer the provider's
# model_label (e.g. Codex's "GPT-5.5") over its generic provider_title.
from claude_usage.collector import UsageStats
from claude_usage.skins._adapter import build_sections


def test_section_titles_prefer_model_label():
    claude = UsageStats(session_reset=1, session_utilization=0.5, weekly_reset=1, weekly_utilization=0.2)
    claude.provider_title = "CLAUDE"
    codex = UsageStats(weekly_reset=1, weekly_utilization=0.05); codex.weekly_label = "30d"
    codex.provider_title = "CODEX"; codex.model_label = "GPT-5.5"
    providers = [(claude.model_label or claude.provider_title, claude),
                 (codex.model_label or codex.provider_title, codex)]
    secs = build_sections(providers)
    assert [s.title for s in secs] == ["CLAUDE", "GPT-5.5"]
