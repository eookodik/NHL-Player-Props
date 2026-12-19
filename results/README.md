# NHL Player Props — 2026-12-19

Conservative research output only; not a betting instruction. Official NHL games: 9; locked games: 3; exact Odds API fixtures: 6; archived quote snapshots added: 279; final grades recorded: 0.

## Parlays

No 3–7 leg tickets met the eligibility and tier rules.

Up to three tickets are formed; Ticket 1 uses TOP PRIORITY only, later tickets may also use STRONG LEAN. Each ticket has 3–7 legs, at most two selections per player team, and no player is reused across tickets. Combined probability assumes independence and is illustrative, not a forecast.

## Top individual plays

| Label | Puck drop (ET) | Player | Game | Market | Over line | FanDuel price | Cushion | Model probability | No-vig market | Raw projection edge | Sample |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| STRONG LEAN | 2026-12-19 19:00 EST | Jimmy Snuggerud | STL vs WSH | player_points_alternate | 0.5 | -154 | 0.41 | 54.3% | N/A | 81.9% | 33 |
| STRONG LEAN | 2026-12-19 19:00 EST | Alex Laferriere | LAK vs CBJ | player_points_alternate | 0.5 | -130 | 0.41 | 50.0% | N/A | 82.0% | 32 |
| TOP PRIORITY | 2026-12-19 19:00 EST | Nick Suzuki | MTL vs MIN | player_points_alternate | 0.5 | -184 | 0.61 | 65.6% | N/A | 121.9% | 30 |
| STRONG LEAN | 2026-12-19 19:00 EST | Wyatt Johnston | DAL vs WPG | player_shots_on_goal | 2.5 | -130 | 0.82 | 57.6% | 53.1% | 32.7% | 31 |
| STRONG LEAN | 2026-12-19 19:00 EST | Jason Robertson | DAL vs WPG | player_shots_on_goal_alternate | 2.5 | -170 | 0.90 | 74.3% | N/A | 35.9% | 33 |

## Live Odds & API Credit Audit

- Odds API key configured: **yes**; live odds requests bypass cache.
- Odds markets are restricted to FanDuel prices, exact permitted keys, and `regions=us`.
- Over-only alternate lines are eligible; without an Under quote, no-vig market probability is unavailable rather than a reason to drop the Over.
- Automatic slate selection prioritizes any games today, including already-started games; otherwise it searches official schedule weeks up to 400 days and fails without overwriting outputs if no slate is found.
- Latest Odds API response headers:
  - `x-requests-remaining`: `18769`
  - `x-requests-used`: `1231`
  - `x-requests-last`: `3`
- Schedule and Odds API fixtures are isolated by `commence_time` converted to America/New_York, plus exact home/away matchup and start-time proximity.
- Only NHL games in explicit `FUT` state with future `startTimeUTC` are unlocked. Missing or stale times are locked.
- Projections blend season and last-seven-game averages 60/40, then adjust points/assists by current standings goals against per game relative to the league, capped at ±15%. Shots use a neutral defensive factor. A 1.03 home / 0.97 away factor also applies.
- Guardrails: season-average TOI ≥15.5 minutes for forwards (including C/L/R/LW/RW) or ≥19.5 for defensemen; offered SOG line and projection ≥2.5; SOG cushion ≥0.75 STRONG / ≥1.15 TOP; points/assists cushion ≥0.35 STRONG / ≥0.50 TOP and season average ≥0.85/0.60. Main price floor -135; alternate floor -185.
- Labels use raw cushion. Individual plays retain the highest `(projection - line) / line` per player and canonical stat, then sort by puck drop ET.
- Injury status and current PP1 assignment are unavailable; roster membership and recent play are not medical clearance. Points/assists do not require PP1 confirmation. PP TOI fields are left blank.
- Quotes retain their retrieval timestamp and distinct price snapshots. Grading occurs only when the official NHL schedule marks a game `FINAL` or `OFF`; each saved quote receives the result.
- `data/daily_props_log.csv` contains the complete archived quotes and grades.
- No upstream or data-quality warnings.
