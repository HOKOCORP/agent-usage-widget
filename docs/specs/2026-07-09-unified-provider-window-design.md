# Unified provider window: one OSD showing Claude + Codex

**Date:** 2026-07-09
**Status:** Approved design — ready for implementation plan
**Supersedes:** the Phase 1 render decision ("one overlay window per provider", branch `codex-support`, now merged to `main`). The provider spine, `collect_providers`, and the Codex collector from Phase 1 are kept as-is; only the *rendering* changes.

## Goal

Show all enabled providers (Claude + Codex) in **one always-on OSD window**, as stacked labeled sections, rendered in the user's active skin (the user runs `terminal`). Replaces the two separate floating overlay windows, which were visually confusing (both painted as "CLAUDE" under a skin).

## Requirements (agreed)

1. **One window, N sections.** A single `UsageOverlay` renders one section per enabled provider (`config["providers"]` order), each with a section title and its own rows. No more one-window-per-provider.
2. **Dynamic rows — show only the limits currently reported.** A rate-limit row renders iff that window is present in the latest data; absent windows are not drawn (no zero-height/empty rows). Rows also **clear when a limit disappears** between refreshes (no stale label/value).
   - Claude: `session`, `weekly` — shown whenever present, **including at 100%** (being capped is the signal).
   - Codex: whatever windows the rollup reports — today a `30d` monthly row; a `5h` row auto-appears on Plus/Pro (Free reports none). Labeled by `window_minutes` (`window_label`: 300→"5h", 10080→"7d", 43200→"30d"). Codex windows also stay visible at 100%.
3. **Fable (Claude scoped) row — hide when irrelevant.** Show the scoped/Fable row **only if** it is present in the plan **and not used up** (`scoped_label != ""` AND `scoped_utilization < 1.0`). Hidden if not in plan or at/over 100%. (Accepted tradeoff: a maxed Fable cap is not shown.)
4. **Codex named by model — like Fable.** The Codex section is titled with the model's **display name** from `~/.codex/models_cache.json` (`models[].slug == model → display_name`, e.g. `GPT-5.5`), falling back to the raw slug (`gpt-5.5`) when the cache lacks it. Mirrors how Fable appears as a named limit rather than a generic row.
5. **Skin-aware.** The active skin painter (`terminal` in scope; ideally all skins) must render N provider sections with per-section titles and the conditional rows above. This pulls the Phase-3 skin-provider-awareness work forward for the unified layout.

## Architecture

Phase 1 left the render as: `widget` builds one `UsageOverlay` per provider; `_apply_stats` routes each provider's `UsageStats` to its overlay. This spec changes that to:

- `widget` builds **one** `UsageOverlay`. `_apply_stats` passes it the **ordered list** of `(provider_title, model_name, UsageStats)` for all enabled providers.
- `UsageOverlay` holds a `list` of provider snapshots (not a single one) and sizes/paints one section per snapshot.
- The skin data projection (`skins/_adapter.from_usage_stats`) gains a per-section notion: a `SkinData` carries an ordered list of provider sections, each with `title` and a list of **present** rows `(label, fraction, reset_ts)`. Row presence is decided here (the visibility rules above), so every skin painter just draws whatever rows it's handed.
- Skin painters (`skins/terminal.py` first) iterate sections × rows instead of hardcoding session/weekly/scoped.

### Row model (the projection's output)
```
ProviderSection:
  title: str                 # "CLAUDE" or model display name "GPT-5.5"
  rows: list[Row]            # only rows to display, in order
Row:
  label: str                 # "session" | "weekly" | "Fable" | "5h" | "30d"
  fraction: float            # 0..1 utilization
  reset_ts: int              # unix seconds, 0 = no reset shown
```
Row assembly per provider:
- Claude: session (if `session_reset` or `session_utilization` reported), weekly (same), Fable (`scoped_label` and `scoped_utilization < 1.0`).
- Codex: one row per reported rate-limit window, labeled via `window_label(window_minutes)`.

## Model display-name lookup

New helper (in `providers/codex.py`): read `<codex_dir>/models_cache.json` once, build `{slug: display_name}`; `codex_model_display_name(codex_dir, slug) -> str` returns the display name or the slug unchanged if absent/unreadable. `CodexProvider.collect` records the active model slug on the returned `UsageStats` (new field `model_label: str`) so the widget can title the section without re-reading rollups.

## Out of scope (unchanged from before)

- Codex cost / per-project / forecast / analytics parity, and the click-to-expand detail popup fan-out (still primary-only) — later phases.
- Renaming the `claude_usage` package / `claude-usage` command (never, per downstream-fork policy).
- Making every non-terminal skin provider-aware is a nice-to-have; `terminal` (the user's skin) is the must; the default bars renderer already handles it from Phase 1. Other skins can follow the same pattern.

## Testing

- Projection unit tests (headless, no Qt): given a Claude `UsageStats` and a Codex `UsageStats`, `from_usage_stats`-equivalent produces the right ordered sections/rows — Fable hidden when `scoped_utilization >= 1.0` or `scoped_label == ""`; Codex row present/absent per reported windows; a window that vanishes between two projections drops its row.
- `codex_model_display_name`: known slug → display name; unknown slug → slug; missing/corrupt cache → slug (no crash).
- `window_label` reuse (already tested).
- Render smoke: offscreen-render the terminal skin with two sections and assert non-empty grab + (where feasible) that the painted section count matches. Final visual confirmation by the controller: offscreen PNG of the terminal skin showing CLAUDE + GPT-5.5 sections.
