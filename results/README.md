# NHL Player Props — 2026-12-31

Conservative research output only; not a betting instruction. Official NHL games: 8; locked games: 0; exact Odds API fixtures: 8; archived quote snapshots added: 521; final grades recorded: 1317.

## TOP PRIORITY Props (75.0%+ Win %)

| ET | Team (Game) | Player | Pick / Odds | Proj / L10 | Win % | Mkt % | Edge | Decision | Reason |
|---|---|---|---|---|---|---|---|---|---|
| 2:00 PM | CAR (CAR @ DET) | Jackson Blake | O0.5 Pts (-180) | 1.09 / 8/10 | 80.4% | 64.3% | +16.2% | TOP PRIORITY (72.0) | PP1 usage; strong scoring rate supports projection |
| 6:00 PM | COL (COL @ UTA) | Artturi Lehkonen | O1.5 SOG (-160) | 2.53 / 8/10 | 75.0% | 61.5% | +13.5% | TOP PRIORITY (68.2) | Top line usage; modest shot volume tempers projection |
| 6:00 PM | COL (COL @ UTA) | Nazem Kadri | O1.5 SOG (-176) | 2.44 / 7/10 | 75.0% | 63.8% | +11.2% | TOP PRIORITY (67.5) | PP1 usage; modest shot volume tempers projection |

## STRONG LEAN Props (70.0%–74.9% Win % — Selective)

| ET | Team (Game) | Player | Pick / Odds | Proj / L10 | Win % | Mkt % | Edge | Decision | Reason |
|---|---|---|---|---|---|---|---|---|---|
| 6:00 PM | UTA (COL @ UTA) | Mikhail Sergachev | O1.5 SOG (-164) | 1.99 / 7/10 | 74.2% | 62.1% | +12.2% | STRONG LEAN (68.0) | PP1 usage; modest shot volume tempers projection |
| 2:00 PM | WSH (WSH @ CBJ) | Cole Hutson | O1.5 SOG (-184) | 2.41 / 8/10 | 74.3% | 64.8% | +9.6% | STRONG LEAN (67.2) | PP1 usage; modest shot volume tempers projection |
| 6:00 PM | UTA (COL @ UTA) | Logan Cooley | O0.5 Pts (-170) | 0.96 / 7/10 | 71.0% | 63.0% | +8.1% | STRONG LEAN (65.0) | PP1 usage; strong scoring rate supports projection |
| 2:00 PM | MTL (MTL @ TBL) | Nick Suzuki | O1.5 SOG (-182) | 1.92 / 5/10 | 70.2% | 64.5% | +5.7% | STRONG LEAN (62.9) | PP1 usage; modest shot volume tempers projection |

## Live Odds & API Credit Audit

- Odds API key configured: **yes**; live odds requests bypass cache.
- Odds markets are restricted to FanDuel prices, exact permitted keys, and `regions=us`.
- Main and alternate quotes worse than -220 are excluded; Over-only alternate lines are eligible.
- Automatic slate selection prioritizes any games today, including already-started games; otherwise it searches official schedule weeks up to 400 days and fails without overwriting outputs if no slate is found.
- Latest Odds API response headers:
  - `x-requests-remaining`: `11786`
  - `x-requests-used`: `8214`
  - `x-requests-last`: `3`
- Availability exclusions (offered players; injury, inactivity, or unverifiable data):
  - Zack Bolduc (unknown): availability unverified: player not uniquely matched to an NHL roster
- Structured JSON only: official NHL schedules, rosters, game-center and player game logs; no HTML scraping or ESPN injury dependency.
- Availability: official active roster/scratches, >=1 of the team's last 3 games skated, and an active Odds API prop. PP1/top-line usage is inferred, not confirmed. Starting goalies are not evaluated.
- Win % is the Laplace-smoothed historical hit rate, not a projection-derived probability. Mkt % is the selected quote's implied probability; Edge is Win % minus Mkt %.
- Composite: win probability 40%, probability edge 25%, usage and defensive context 20%, and price value 15%. Optional missing context is neutral.
- This new ranking has not been validated against historical tracker results.
- Ranked by composite without individual PLAY/PASS gates, with one prop per player across both tiers. Legacy gates remain in the full JSON and parlay calculations.
- daily_slate.json includes every evaluated Over quote, including blocked and unmodeled players. Quotes remain archived for official final-game grading.
- GitHub controls table layout; narrow screens may scroll.
- No upstream or data-quality warnings.
