# NHL Player Props — 2026-12-28

Conservative research output only; not a betting instruction. Official NHL games: 7; locked games: 0; exact Odds API fixtures: 7; archived quote snapshots added: 449; final grades recorded: 719.

## Zero-Overlap NHL Player Prop Parlays

### 4-Leg Core

Listed combined decimal odds: 5.46; illustrative independent-leg hit estimate: 36.1%.

| Start ET | Matchup | Player | Prop | Odds | Player Proj | Team Proj Goals | Edge | Hit Estimate | Tier |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 2026-12-28 14:00 EST | VGK @ MIN | Quinn Hughes (MIN) | 1+ Points | -265 | 1.14 | 3.23 | 128.2% | 86.1% | TOP PRIORITY |
| 2026-12-28 14:00 EST | VGK @ MIN | Brock Faber (MIN) | 2+ Shots on Goal | -120 | 3.03 | 3.23 | 102.2% | 71.4% | TOP PRIORITY |
| 2026-12-28 19:00 EST | EDM @ WSH | Evan Bouchard (EDM) **B2B caution** | 1+ Points | -210 | 1.33 | 3.28 | 166.6% | 85.7% | TOP PRIORITY |
| 2026-12-28 19:00 EST | DET @ BUF | Zach Benson (BUF) | 1+ Points | -215 | 1.31 | 3.21 | 161.8% | 68.4% | TOP PRIORITY |

### 5-Leg Matchup

Not available: insufficient eligible, non-overlapping players.

### 6-Leg Max Payout

Not available: insufficient eligible, non-overlapping players.

Each player appears on at most one ticket; each ticket has at most two players per team. Hit estimates are Laplace-smoothed historical hit rates, not projection-derived probabilities. Combined estimates assume independence; same-game legs can be correlated.

## Top Individual NHL Player Prop Plays

| Start ET | Matchup | Player | Prop | Odds | Player Proj | Team Proj Goals | Edge | Hit Estimate | Tier |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 2026-12-28 19:00 EST | NSH @ FLA | Seth Jones (FLA) | 1+ Points | -128 | 0.94 | 3.16 | 88.8% | 67.5% | STRONG LEAN |
| 2026-12-28 19:00 EST | EDM @ WSH | Connor McDavid (EDM) **B2B caution** | 2+ Points | +112 | 2.17 | 3.28 | 44.4% | 61.9% | TOP PRIORITY |
| 2026-12-28 19:00 EST | EDM @ WSH | Leon Draisaitl (EDM) **B2B caution** | 2+ Points | +128 | 1.90 | 3.28 | 26.3% | 57.1% | STRONG LEAN |

## Live Odds & API Credit Audit

- Odds API key configured: **yes**; live odds requests bypass cache.
- Odds markets are restricted to FanDuel prices, exact permitted keys, and `regions=us`.
- Over-only alternate lines are eligible; without an Under quote, no-vig market probability is unavailable rather than a reason to drop the Over.
- Automatic slate selection prioritizes any games today, including already-started games; otherwise it searches official schedule weeks up to 400 days and fails without overwriting outputs if no slate is found.
- Latest Odds API response headers:
  - `x-requests-remaining`: `14365`
  - `x-requests-used`: `5635`
  - `x-requests-last`: `3`
- Availability exclusions (offered players; injury, inactivity, or unverifiable data):
  - None recorded.
- ESPN injury data and NHL team schedules/player game logs are fetched fresh. Players listed with an uncleared injury status or without ≥1 appearance in the last 3 and ≥2 in the last 5 completed team games are excluded from all plays and parlays. Missing or malformed availability data excludes affected candidates.
- Schedule and Odds API fixtures are isolated by `commence_time` converted to America/New_York, plus exact home/away matchup and start-time proximity.
- Only NHL games in explicit `FUT` state with future `startTimeUTC` are unlocked. Missing or stale times are locked.
- Projections blend season and last-seven-game averages 60/40, then adjust points/assists by current standings goals against per game relative to the league, capped at ±15%. Shots use a neutral defensive factor. A 1.03 home / 0.97 away factor also applies.
- Guardrails: season-average TOI ≥15.5 minutes for forwards (including C/L/R/LW/RW) or ≥19.5 for defensemen; offered SOG line and projection ≥2.5; SOG cushion ≥0.75 STRONG / ≥1.15 TOP; points/assists cushion ≥0.35 STRONG / ≥0.50 TOP and season average ≥0.85/0.60. Main price floor -135; alternate floor -185.
- 1+ Point (all points props) additionally require team projected goals ≥3.15 (proxy: mean of the team's goals-for/game and the opponent's goals-against/game; moneyline/total not fetched), season TOI ≥18.5 min/game as a Line 1/PP1 proxy, and season points/game ≥0.85. Team Proj Goals is shown beside Player Proj.
- **B2B caution:** Zero rest is based on consecutive NHL team schedule game dates, not consecutive player appearances. For every market, B2B candidates require season points/game ≥0.90, season TOI ≥19:00, personal B2B points/game ≥0.75, and adjusted team projected goals ≥3.15. Role is a proxy, not confirmed Line 1/PP1. Undetermined B2B status defaults to non-B2B with a warning; missing B2B splits still gate confirmed B2B candidates.
- B2B team goals blend the baseline with the team's completed same-season, same-game-type B2B goals/game at weight N/(N+5); road B2Bs then subtract 0.35 goals. Player B2B splits use their actual appearances on team B2B dates, including previous teams. Splits exclude the current game and require at least one usable B2B game; no future results are used.
- 3+ SOG (and higher shot milestones) require an unrounded season average ≥4.10 SOG/game in both individual plays and parlays, independent of recent form or home advantage. Scorers below that threshold can still qualify for offered 1+ point or parlay-only 2+ SOG alternatives under existing guardrails. Team moneylines are unavailable; no separate heavy-home-favorite adjustment is inferred.
- Labels use raw cushion. Individual plays retain the highest `(projection - line) / line` per player and canonical stat, then sort by puck drop ET.
- Parlay candidates require a hit estimate ≥62%, 1+ points or 2+/3+ shots, at least 25 career NHL regular-season games (current season included), team projected goals ≥3.10, and season/recent TOI ≥17.5/16 minutes for forwards or ≥21/20 for defensemen. Parlay legs may use alternate prices down to -275; individual plays keep the -135 main / -185 alternate floors. If fewer than 4 distinct players qualify, a 3- or 2-leg fallback parlay replaces the 4-leg ticket. TOI is a role proxy, not verified top-six or PP1 status.
- Beckett Sennecke and Jimmy Snuggerud are explicitly excluded from parlays.
- Parlay ranking adds a capped ±5 percentage-point adjustment to the historical hit estimate based on both teams' goals-against rates relative to league average. This is a game-environment proxy, not a sportsbook total; the displayed hit estimate is unadjusted.
- Primary assists are unavailable in these feeds; total assists in individual plays are not primary-assist props. The experience filter is conservative but does not prove current lineup or injury status.
- Injury feeds may lag and do not guarantee a current lineup or medical clearance; current PP1 assignments are unavailable. Points props use TOI/team-goals proxies rather than confirmed PP1 status; assists do not require it. PP TOI fields are left blank.
- Quotes retain their retrieval timestamp and distinct price snapshots. Grading occurs only when the official NHL schedule marks a game `FINAL` or `OFF`; each saved quote receives the result.
- `data/daily_props_log.csv` contains archived modelled quotes and grades; availability-excluded players are recorded in this audit instead.
- No upstream or data-quality warnings.
