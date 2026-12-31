# NHL Player Props — 2026-12-31

Conservative research output only; not a betting instruction. Official NHL games: 8; locked games: 5; exact Odds API fixtures: 3; archived quote snapshots added: 217; final grades recorded: 0.

## TOP PRIORITY Props (75.0%+ Win %)

| ET | Team (Game) | Player | Pick / Odds | Proj / L10 | Win % | Mkt % | Edge | Decision | Reason |
|---|---|---|---|---|---|---|---|---|---|
| 6:00 PM | COL (COL @ UTA) | Artturi Lehkonen | O1.5 SOG (-168) | 2.53 / 8/10 | 75.0% | 62.7% | +12.3% | TOP PRIORITY (67.8) | Top line usage; modest shot volume tempers projection |
| 6:00 PM | COL (COL @ UTA) | Nazem Kadri | O1.5 SOG (-174) | 2.44 / 7/10 | 75.0% | 63.5% | +11.5% | TOP PRIORITY (67.6) | PP1 usage; modest shot volume tempers projection |

## STRONG LEAN Props (70.0%–74.9% Win % — Selective)

| ET | Team (Game) | Player | Pick / Odds | Proj / L10 | Win % | Mkt % | Edge | Decision | Reason |
|---|---|---|---|---|---|---|---|---|---|
| 6:00 PM | UTA (COL @ UTA) | Mikhail Sergachev | O1.5 SOG (-138) | 1.99 / 7/10 | 74.2% | 58.0% | +16.3% | STRONG LEAN (69.4) | PP1 usage; modest shot volume tempers projection |
| 6:00 PM | UTA (COL @ UTA) | Logan Cooley | O0.5 Pts (-184) | 0.95 / 7/10 | 71.0% | 64.8% | +6.3% | STRONG LEAN (64.2) | PP1 usage; strong scoring rate supports projection |

## Live Odds & API Credit Audit

- Odds API key configured: **yes**; live odds requests bypass cache.
- Odds markets are restricted to FanDuel prices, exact permitted keys, and `regions=us`.
- Main and alternate quotes worse than -220 are excluded; Over-only alternate lines are eligible.
- Automatic slate selection prioritizes any games today, including already-started games; otherwise it searches official schedule weeks up to 400 days and fails without overwriting outputs if no slate is found.
- Latest Odds API response headers:
  - `x-requests-remaining`: `11321`
  - `x-requests-used`: `8679`
  - `x-requests-last`: `3`
- Availability exclusions (offered players; injury, inactivity, or unverifiable data):
  - None recorded.
- Structured JSON only: official NHL schedules, rosters, game-center and player game logs; no HTML scraping or ESPN injury dependency.
- Availability: official active roster/scratches, >=1 of the team's last 3 games skated, and an active Odds API prop. PP1/top-line usage is inferred, not confirmed. Starting goalies are not evaluated.
- Win % is the Laplace-smoothed historical hit rate, not a projection-derived probability. Mkt % is the selected quote's implied probability; Edge is Win % minus Mkt %.
- Composite: win probability 40%, probability edge 25%, usage and defensive context 20%, and price value 15%. Optional missing context is neutral.
- This new ranking has not been validated against historical tracker results.
- Ranked by composite without individual PLAY/PASS gates, with one prop per player across both tiers. Legacy gates remain in the full JSON and parlay calculations.
- daily_slate.json includes every evaluated Over quote, including blocked and unmodeled players. Quotes remain archived for official final-game grading.
- GitHub controls table layout; narrow screens may scroll.
- No upstream or data-quality warnings.
