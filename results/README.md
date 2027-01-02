# NHL Player Props — 2027-01-02

Conservative research output only; not a betting instruction. Official NHL games: 14; locked games: 0; exact Odds API fixtures: 14; archived quote snapshots added: 869; final grades recorded: 617.

## TOP PRIORITY Props (75.0%+ Win %)

| ET | Team (Game) | Player | Pick / Odds | Proj / L10 | Win % | Mkt % | Edge | Decision | Reason |
|---|---|---|---|---|---|---|---|---|---|
| 7:00 PM | CAR (NSH @ CAR) | Jackson Blake | O0.5 Pts (-180) | 0.87 / 7/10 | 78.5% | 64.3% | +14.3% | TOP PRIORITY (69.9) | PP1 usage; strong scoring rate supports projection |
| 10:00 PM | COL (COL @ VGK) | Artturi Lehkonen | O1.5 SOG (-146) | 2.47 / 8/10 | 75.6% | 59.4% | +16.3% | TOP PRIORITY (69.4) | Top line usage; modest shot volume tempers projection |
| 10:00 PM | UTA (VAN @ UTA) | Mikhail Sergachev | O1.5 SOG (-165) | 1.99 / 8/10 | 75.0% | 62.3% | +12.7% | TOP PRIORITY (68.6) | PP1 usage; modest shot volume tempers projection |
| 7:00 PM | WSH (OTT @ WSH) | Cole Hutson | O1.5 SOG (-188) | 2.44 / 8/10 | 75.0% | 65.3% | +9.7% | TOP PRIORITY (67.2) | PP1 usage; modest shot volume tempers projection |

## STRONG LEAN Props (70.0%–74.9% Win % — Selective)

| ET | Team (Game) | Player | Pick / Odds | Proj / L10 | Win % | Mkt % | Edge | Decision | Reason |
|---|---|---|---|---|---|---|---|---|---|
| 7:00 PM | NSH (NSH @ CAR) | Filip Forsberg | O0.5 Pts (-156) | 0.87 / 7/10 | 72.0% | 60.9% | +11.2% | STRONG LEAN (66.8) | PP1 usage; strong scoring rate supports projection |
| 7:00 PM | BUF (BUF @ TBL) | Zach Benson | O0.5 Pts (-162) | 1.21 / 9/10 | 70.0% | 61.8% | +8.2% | STRONG LEAN (66.5) | PP1 usage; strong scoring rate supports projection |
| 7:00 PM | NSH (NSH @ CAR) | Steven Stamkos | O0.5 Pts (-146) | 0.69 / 6/10 | 72.0% | 59.4% | +12.7% | STRONG LEAN (66.3) | PP1 usage; strong scoring rate supports projection |
| 3:30 PM | EDM (EDM @ DET) | Leon Draisaitl | O2.5 SOG (-220) | 3.56 / 7/10 | 72.7% | 68.8% | +4.0% | STRONG LEAN (65.3) | PP1 usage; strong shot volume supports projection |
| 10:00 PM | COL (COL @ VGK) | Nazem Kadri | O1.5 SOG (-188) | 2.31 / 6/10 | 73.1% | 65.3% | +7.9% | STRONG LEAN (65.0) | PP1 usage; modest shot volume tempers projection |
| 7:00 PM | CGY (CGY @ WPG) | Mikael Backlund | O1.5 SOG (-210) | 2.59 / 9/10 | 73.1% | 67.7% | +5.4% | STRONG LEAN (64.3) | Top line usage; strong shot volume supports projection |

## Live Odds & API Credit Audit

- Odds API key configured: **yes**; live odds requests bypass cache.
- Odds markets are restricted to FanDuel prices, exact permitted keys, and `regions=us`.
- Main and alternate quotes worse than -220 are excluded; Over-only alternate lines are eligible.
- Automatic slate selection prioritizes any games today, including already-started games; otherwise it searches official schedule weeks up to 400 days and fails without overwriting outputs if no slate is found.
- Latest Odds API response headers:
  - `x-requests-remaining`: `18742`
  - `x-requests-used`: `1258`
  - `x-requests-last`: `2`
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
