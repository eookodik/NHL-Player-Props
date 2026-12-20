# NHL Player Props — 2026-12-20

Conservative research output only; not a betting instruction. Official NHL games: 9; locked games: 1; exact Odds API fixtures: 8; archived quote snapshots added: 379; final grades recorded: 556.

**Archived snapshot:** The tables below predate the zero-overlap generator. Live odds, player experience, and current game status were not refreshed for this update; do not treat these historical individual plays as current picks.

## Zero-Overlap NHL Player Prop Parlays

### 4-Leg Core

Not available: a fresh run is required.

### 5-Leg Matchup

Not available: a fresh run is required.

### 6-Leg Max Payout

Not available: a fresh run is required.

Tickets use a ≥62% historical hit estimate, conservative prior-experience and ice-time filters, and a team goals-against environment proxy. Beckett Sennecke and Jimmy Snuggerud are explicitly excluded. Ice time does not verify top-six or PP1 status, and the proxy is not a quoted game total. Primary-assist props are unavailable. A fresh run requires `ODDS_API_KEY`; see `NHL_PROPS_INSTRUCTIONS.md`.

## Top Individual NHL Player Prop Plays

| Label | Puck drop (ET) | Player | Game | Market | Over line | FanDuel price | Cushion | Model probability | No-vig market | Raw projection edge | Sample |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| STRONG LEAN | 2026-12-20 13:00 EST | Morgan Geekie | BOS vs PHI | player_points_alternate | 0.5 | -156 | 0.44 | 59.5% | N/A | 88.4% | 35 |
| TOP PRIORITY | 2026-12-20 17:00 EST | Kyle Connor | WPG vs DAL | player_shots_on_goal_alternate | 2.5 | -184 | 1.59 | 69.2% | N/A | 63.8% | 37 |
| TOP PRIORITY | 2026-12-20 18:00 EST | Alex Laferriere | LAK vs BUF | player_points_alternate | 0.5 | -120 | 0.65 | 51.4% | N/A | 130.4% | 33 |
| STRONG LEAN | 2026-12-20 18:00 EST | Alex Laferriere | LAK vs BUF | player_shots_on_goal_alternate | 2.5 | -122 | 0.75 | 60.0% | N/A | 30.1% | 33 |
| TOP PRIORITY | 2026-12-20 19:00 EST | Steven Stamkos | NSH vs NJD | player_points_alternate | 0.5 | -166 | 0.51 | 75.7% | N/A | 101.2% | 35 |
| TOP PRIORITY | 2026-12-20 19:00 EST | Filip Forsberg | NSH vs NJD | player_points_alternate | 0.5 | -172 | 0.57 | 73.0% | N/A | 113.9% | 35 |
| STRONG LEAN | 2026-12-20 19:00 EST | Ryan O'Reilly | NSH vs NJD | player_points_alternate | 0.5 | -162 | 0.41 | 64.9% | N/A | 82.7% | 35 |
| STRONG LEAN | 2026-12-20 19:00 EST | Roman Josi | NSH vs NJD | player_points_alternate | 0.5 | -158 | 0.46 | 64.9% | N/A | 92.5% | 35 |
| STRONG LEAN | 2026-12-20 19:00 EST | Connor Brown | NJD vs NSH | player_points_alternate | 0.5 | -140 | 0.42 | 60.0% | N/A | 84.3% | 28 |
| TOP PRIORITY | 2026-12-20 19:00 EST | Arseny Gritsyuk | NJD vs NSH | player_points_alternate | 0.5 | -132 | 0.81 | 65.8% | N/A | 161.2% | 36 |
| STRONG LEAN | 2026-12-20 19:00 EST | Filip Forsberg | NSH vs NJD | player_shots_on_goal_alternate | 2.5 | -138 | 0.80 | 56.8% | N/A | 32.1% | 35 |
| STRONG LEAN | 2026-12-20 19:00 EST | Mika Zibanejad | NYR vs NYI | player_points_alternate | 0.5 | -146 | 0.39 | 64.9% | N/A | 77.7% | 35 |
| STRONG LEAN | 2026-12-20 19:00 EST | Alexis Lafrenière | NYR vs NYI | player_points_alternate | 0.5 | -128 | 0.42 | 52.6% | N/A | 83.9% | 36 |
| STRONG LEAN | 2026-12-20 19:00 EST | Beckett Sennecke | ANA vs EDM | player_points_alternate | 0.5 | -172 | 0.42 | 68.6% | N/A | 84.1% | 33 |
| TOP PRIORITY | 2026-12-20 19:00 EST | Connor McDavid | EDM vs ANA | player_points_alternate | 1.5 | -140 | 0.88 | 60.0% | N/A | 58.4% | 38 |
| TOP PRIORITY | 2026-12-20 19:00 EST | Leon Draisaitl | EDM vs ANA | player_points_alternate | 1.5 | -102 | 0.61 | 55.0% | N/A | 40.9% | 38 |
| TOP PRIORITY | 2026-12-20 19:00 EST | Leon Draisaitl | EDM vs ANA | player_shots_on_goal_alternate | 2.5 | -178 | 1.16 | 72.5% | N/A | 46.3% | 38 |

## Live Odds & API Credit Audit

- Odds API key configured: **yes**; live odds requests bypass cache.
- Odds markets are restricted to FanDuel prices, exact permitted keys, and `regions=us`.
- Over-only alternate lines are eligible; without an Under quote, no-vig market probability is unavailable rather than a reason to drop the Over.
- Automatic slate selection prioritizes any games today, including already-started games; otherwise it searches official schedule weeks up to 400 days and fails without overwriting outputs if no slate is found.
- Latest Odds API response headers:
  - `x-requests-remaining`: `18387`
  - `x-requests-used`: `1613`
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
