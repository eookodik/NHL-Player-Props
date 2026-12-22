# NHL Player Props — 2026-12-22

Conservative research output only; not a betting instruction. Official NHL games: 11; locked games: 0; exact Odds API fixtures: 11; archived quote snapshots added: 523; final grades recorded: 363.

## Zero-Overlap NHL Player Prop Parlays

### 4-Leg Core

Listed combined decimal odds: 6.89; illustrative independent-leg hit estimate: 21.5%.

| Start ET | Matchup | Player | Prop | Odds | Player Proj | Team Proj Goals | Edge | Hit Estimate | Tier |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 2026-12-22 19:00 EST | BUF @ PIT | Erik Karlsson (PIT) | 1+ Points | -170 | 1.05 | 3.19 | 110.9% | 63.2% | TOP PRIORITY |
| 2026-12-22 19:00 EST | STL @ TBL | Robert Thomas (STL) | 1+ Points | -150 | 1.22 | 3.22 | 143.1% | 63.2% | TOP PRIORITY |
| 2026-12-22 20:00 EST | CGY @ DAL | Joel Farabee (CGY) | 2+ Shots on Goal | -160 | 2.75 | 2.60 | 83.5% | 74.4% | TOP PRIORITY |
| 2026-12-22 21:30 EST | VGK @ ANA | Jackson LaCombe (ANA) | 1+ Points | -166 | 0.99 | 3.30 | 98.0% | 72.5% | STRONG LEAN |

### 5-Leg Matchup

Not available: insufficient eligible, non-overlapping players.

### 6-Leg Max Payout

Not available: insufficient eligible, non-overlapping players.

Each player appears on at most one ticket; each ticket has at most two players per team. Hit estimates are Laplace-smoothed historical hit rates, not projection-derived probabilities. Combined estimates assume independence; same-game legs can be correlated.

## Top Individual NHL Player Prop Plays

| Start ET | Matchup | Player | Prop | Odds | Player Proj | Team Proj Goals | Edge | Hit Estimate | Tier |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 2026-12-22 19:00 EST | STL @ TBL | Robert Thomas (STL) | 1+ Points | -150 | 1.22 | 3.22 | 143.1% | 63.2% | TOP PRIORITY |
| 2026-12-22 19:00 EST | BUF @ PIT | Erik Karlsson (PIT) | 1+ Points | -170 | 1.05 | 3.19 | 110.9% | 63.2% | TOP PRIORITY |
| 2026-12-22 21:30 EST | VGK @ ANA | Jackson LaCombe (ANA) | 1+ Points | -166 | 0.99 | 3.30 | 98.0% | 72.5% | STRONG LEAN |

## Live Odds & API Credit Audit

- Odds API key configured: **yes**; live odds requests bypass cache.
- Odds markets are restricted to FanDuel prices, exact permitted keys, and `regions=us`.
- Over-only alternate lines are eligible; without an Under quote, no-vig market probability is unavailable rather than a reason to drop the Over.
- Automatic slate selection prioritizes any games today, including already-started games; otherwise it searches official schedule weeks up to 400 days and fails without overwriting outputs if no slate is found.
- Latest Odds API response headers:
  - `x-requests-remaining`: `17037`
  - `x-requests-used`: `2963`
  - `x-requests-last`: `3`
- Schedule and Odds API fixtures are isolated by `commence_time` converted to America/New_York, plus exact home/away matchup and start-time proximity.
- Only NHL games in explicit `FUT` state with future `startTimeUTC` are unlocked. Missing or stale times are locked.
- Projections blend season and last-seven-game averages 60/40, then adjust points/assists by current standings goals against per game relative to the league, capped at ±15%. Shots use a neutral defensive factor. A 1.03 home / 0.97 away factor also applies.
- Guardrails: season-average TOI ≥15.5 minutes for forwards (including C/L/R/LW/RW) or ≥19.5 for defensemen; offered SOG line and projection ≥2.5; SOG cushion ≥0.75 STRONG / ≥1.15 TOP; points/assists cushion ≥0.35 STRONG / ≥0.50 TOP and season average ≥0.85/0.60. Main price floor -135; alternate floor -185.
- 1+ Point (all points props) additionally require team projected goals ≥3.15 (proxy: mean of the team's goals-for/game and the opponent's goals-against/game; moneyline/total not fetched), season TOI ≥18.5 min/game as a Line 1/PP1 proxy, and season points/game ≥0.85. Team Proj Goals is shown beside Player Proj.
- 3+ SOG (and higher shot milestones) require an unrounded season average ≥4.10 SOG/game in both individual plays and parlays, independent of recent form or home advantage. Scorers below that threshold can still qualify for offered 1+ point or parlay-only 2+ SOG alternatives under existing guardrails. Team moneylines are unavailable; no separate heavy-home-favorite adjustment is inferred.
- Labels use raw cushion. Individual plays retain the highest `(projection - line) / line` per player and canonical stat, then sort by puck drop ET.
- Parlay candidates require a hit estimate ≥62%, 1+ points or 2+/3+ shots, a prior NHL regular season with more than 25 games, and season/recent TOI ≥17/16 minutes for forwards or ≥22/20 for defensemen. TOI is a role proxy, not verified top-six or PP1 status.
- Beckett Sennecke and Jimmy Snuggerud are explicitly excluded from parlays.
- Parlay ranking adds a capped ±5 percentage-point adjustment to the historical hit estimate based on both teams' goals-against rates relative to league average. This is a game-environment proxy, not a sportsbook total; the displayed hit estimate is unadjusted.
- Primary assists are unavailable in these feeds; total assists in individual plays are not primary-assist props. The experience filter is conservative but does not prove current lineup or injury status.
- Injury status and current PP1 assignment are unavailable; roster membership and recent play are not medical clearance. Points props use the TOI/team-goals proxies above rather than confirmed PP1 status; assists do not require it. PP TOI fields are left blank.
- Quotes retain their retrieval timestamp and distinct price snapshots. Grading occurs only when the official NHL schedule marks a game `FINAL` or `OFF`; each saved quote receives the result.
- `data/daily_props_log.csv` contains the complete archived quotes and grades.
- No upstream or data-quality warnings.
