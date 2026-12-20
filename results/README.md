# NHL Player Props — 2026-12-20

Conservative research output only; not a betting instruction. Official NHL games: 9; locked games: 2; exact Odds API fixtures: 7; archived quote snapshots added: 324; final grades recorded: 54.

## Zero-Overlap NHL Player Prop Parlays

### 4-Leg Core

Listed combined decimal odds: 6.14; illustrative independent-leg hit estimate: 26.0%.

| Start ET | Matchup | Player | Prop | Odds | Projection | Edge | Hit Estimate | Tier |
|---|---|---|---|---:|---:|---:|---:|---|
| 2026-12-20 17:00 EST | TBL @ DET | Moritz Seider (DET) | 2+ Shots on Goal | -165 | 2.98 | 98.9% | 64.9% | TOP PRIORITY |
| 2026-12-20 19:00 EST | NSH @ NJD | Steven Stamkos (NSH) | 1+ Points | -174 | 1.01 | 101.2% | 75.7% | TOP PRIORITY |
| 2026-12-20 19:00 EST | ANA @ EDM | Leon Draisaitl (EDM) | 3+ Shots on Goal | -178 | 3.66 | 46.3% | 72.5% | TOP PRIORITY |
| 2026-12-20 19:00 EST | NSH @ NJD | Filip Forsberg (NSH) | 1+ Points | -180 | 1.07 | 113.9% | 73.0% | TOP PRIORITY |

### 5-Leg Matchup

Not available: insufficient eligible, non-overlapping players.

### 6-Leg Max Payout

Not available: insufficient eligible, non-overlapping players.

Each player appears on at most one ticket; each ticket has at most two players per team. Hit estimates are Laplace-smoothed historical hit rates, not projection-derived probabilities. Combined estimates assume independence; same-game legs can be correlated.

## Top Individual NHL Player Prop Plays

| Start ET | Matchup | Player | Prop | Odds | Projection | Edge | Hit Estimate | Tier |
|---|---|---|---|---:|---:|---:|---:|---|
| 2026-12-20 18:00 EST | LAK @ BUF | Alex Laferriere (LAK) | 1+ Points | -128 | 1.15 | 130.4% | 51.4% | TOP PRIORITY |
| 2026-12-20 18:00 EST | LAK @ BUF | Alex Laferriere (LAK) | 3+ Shots on Goal | -128 | 3.25 | 30.1% | 60.0% | STRONG LEAN |
| 2026-12-20 19:00 EST | NSH @ NJD | Filip Forsberg (NSH) | 1+ Points | -180 | 1.07 | 113.9% | 73.0% | TOP PRIORITY |
| 2026-12-20 19:00 EST | NSH @ NJD | Steven Stamkos (NSH) | 1+ Points | -174 | 1.01 | 101.2% | 75.7% | TOP PRIORITY |
| 2026-12-20 19:00 EST | NSH @ NJD | Ryan O'Reilly (NSH) | 1+ Points | -170 | 0.91 | 82.8% | 64.9% | STRONG LEAN |
| 2026-12-20 19:00 EST | NSH @ NJD | Roman Josi (NSH) | 1+ Points | -162 | 0.96 | 92.5% | 64.9% | STRONG LEAN |
| 2026-12-20 19:00 EST | NSH @ NJD | Connor Brown (NJD) | 1+ Points | -140 | 0.92 | 84.3% | 60.0% | STRONG LEAN |
| 2026-12-20 19:00 EST | NSH @ NJD | Arseny Gritsyuk (NJD) | 1+ Points | -132 | 1.31 | 161.2% | 65.8% | TOP PRIORITY |
| 2026-12-20 19:00 EST | NSH @ NJD | Filip Forsberg (NSH) | 3+ Shots on Goal | -138 | 3.30 | 32.1% | 56.8% | STRONG LEAN |
| 2026-12-20 19:00 EST | NYR @ NYI | Mika Zibanejad (NYR) | 1+ Points | -142 | 0.89 | 77.8% | 64.9% | STRONG LEAN |
| 2026-12-20 19:00 EST | NYR @ NYI | Alexis Lafrenière (NYR) | 1+ Points | -125 | 0.92 | 83.9% | 52.6% | STRONG LEAN |
| 2026-12-20 19:00 EST | ANA @ EDM | Beckett Sennecke (ANA) | 1+ Points | -172 | 0.92 | 84.1% | 68.6% | STRONG LEAN |
| 2026-12-20 19:00 EST | ANA @ EDM | Connor McDavid (EDM) | 2+ Points | -140 | 2.38 | 58.4% | 60.0% | TOP PRIORITY |
| 2026-12-20 19:00 EST | ANA @ EDM | Leon Draisaitl (EDM) | 2+ Points | -102 | 2.11 | 40.9% | 55.0% | TOP PRIORITY |
| 2026-12-20 19:00 EST | ANA @ EDM | Leon Draisaitl (EDM) | 3+ Shots on Goal | -178 | 3.66 | 46.3% | 72.5% | TOP PRIORITY |

## Live Odds & API Credit Audit

- Odds API key configured: **yes**; live odds requests bypass cache.
- Odds markets are restricted to FanDuel prices, exact permitted keys, and `regions=us`.
- Over-only alternate lines are eligible; without an Under quote, no-vig market probability is unavailable rather than a reason to drop the Over.
- Automatic slate selection prioritizes any games today, including already-started games; otherwise it searches official schedule weeks up to 400 days and fails without overwriting outputs if no slate is found.
- Latest Odds API response headers:
  - `x-requests-remaining`: `17916`
  - `x-requests-used`: `2084`
  - `x-requests-last`: `3`
- Schedule and Odds API fixtures are isolated by `commence_time` converted to America/New_York, plus exact home/away matchup and start-time proximity.
- Only NHL games in explicit `FUT` state with future `startTimeUTC` are unlocked. Missing or stale times are locked.
- Projections blend season and last-seven-game averages 60/40, then adjust points/assists by current standings goals against per game relative to the league, capped at ±15%. Shots use a neutral defensive factor. A 1.03 home / 0.97 away factor also applies.
- Guardrails: season-average TOI ≥15.5 minutes for forwards (including C/L/R/LW/RW) or ≥19.5 for defensemen; offered SOG line and projection ≥2.5; SOG cushion ≥0.75 STRONG / ≥1.15 TOP; points/assists cushion ≥0.35 STRONG / ≥0.50 TOP and season average ≥0.85/0.60. Main price floor -135; alternate floor -185.
- Labels use raw cushion. Individual plays retain the highest `(projection - line) / line` per player and canonical stat, then sort by puck drop ET.
- Parlay candidates require a hit estimate ≥62%, 1+ points or 2+/3+ shots, a prior NHL regular season with more than 25 games, and season/recent TOI ≥17/16 minutes for forwards or ≥22/20 for defensemen. TOI is a role proxy, not verified top-six or PP1 status.
- Beckett Sennecke and Jimmy Snuggerud are explicitly excluded from parlays.
- Parlay ranking adds a capped ±5 percentage-point adjustment to the historical hit estimate based on both teams' goals-against rates relative to league average. This is a game-environment proxy, not a sportsbook total; the displayed hit estimate is unadjusted.
- Primary assists are unavailable in these feeds; total assists in individual plays are not primary-assist props. The experience filter is conservative but does not prove current lineup or injury status.
- Injury status and current PP1 assignment are unavailable; roster membership and recent play are not medical clearance. Points/assists do not require PP1 confirmation. PP TOI fields are left blank.
- Quotes retain their retrieval timestamp and distinct price snapshots. Grading occurs only when the official NHL schedule marks a game `FINAL` or `OFF`; each saved quote receives the result.
- `data/daily_props_log.csv` contains the complete archived quotes and grades.
- No upstream or data-quality warnings.
