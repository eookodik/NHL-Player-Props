# NHL Player Props — 2026-12-26

Conservative research output only; not a betting instruction. Official NHL games: 11; locked games: 0; exact Odds API fixtures: 11; archived quote snapshots added: 643; final grades recorded: 0.

## Zero-Overlap NHL Player Prop Parlays

### 4-Leg Core

Not available: insufficient eligible, non-overlapping players.

### 5-Leg Matchup

Not available: insufficient eligible, non-overlapping players.

### 6-Leg Max Payout

Not available: insufficient eligible, non-overlapping players.

Each player appears on at most one ticket; each ticket has at most two players per team. Hit estimates are Laplace-smoothed historical hit rates, not projection-derived probabilities. Combined estimates assume independence; same-game legs can be correlated.

## Top Individual NHL Player Prop Plays

No qualifying individual plays for this run.

## Live Odds & API Credit Audit

- Odds API key configured: **yes**; live odds requests bypass cache.
- Odds markets are restricted to FanDuel prices, exact permitted keys, and `regions=us`.
- Over-only alternate lines are eligible; without an Under quote, no-vig market probability is unavailable rather than a reason to drop the Over.
- Automatic slate selection prioritizes any games today, including already-started games; otherwise it searches official schedule weeks up to 400 days and fails without overwriting outputs if no slate is found.
- Latest Odds API response headers:
  - `x-requests-remaining`: `15233`
  - `x-requests-used`: `4767`
  - `x-requests-last`: `3`
- Schedule and Odds API fixtures are isolated by `commence_time` converted to America/New_York, plus exact home/away matchup and start-time proximity.
- Only NHL games in explicit `FUT` state with future `startTimeUTC` are unlocked. Missing or stale times are locked.
- Projections blend season and last-seven-game averages 60/40, then adjust points/assists by current standings goals against per game relative to the league, capped at ±15%. Shots use a neutral defensive factor. A 1.03 home / 0.97 away factor also applies.
- Guardrails: season-average TOI ≥15.5 minutes for forwards (including C/L/R/LW/RW) or ≥19.5 for defensemen; offered SOG line and projection ≥2.5; SOG cushion ≥0.75 STRONG / ≥1.15 TOP; points/assists cushion ≥0.35 STRONG / ≥0.50 TOP and season average ≥0.85/0.60. Main price floor -135; alternate floor -185.
- 1+ Point (all points props) additionally require team projected goals ≥3.15 (proxy: mean of the team's goals-for/game and the opponent's goals-against/game; moneyline/total not fetched), season TOI ≥18.5 min/game as a Line 1/PP1 proxy, and season points/game ≥0.85. Team Proj Goals is shown beside Player Proj.
- **B2B caution:** Zero rest is based on consecutive NHL team schedule game dates, not consecutive player appearances. For every market, B2B candidates require season points/game ≥0.90, season TOI ≥19:00, personal B2B points/game ≥0.75, and adjusted team projected goals ≥3.15. Role is a proxy, not confirmed Line 1/PP1. Missing schedule or B2B splits gate candidates.
- B2B team goals blend the baseline with the team's completed same-season, same-game-type B2B goals/game at weight N/(N+5); road B2Bs then subtract 0.35 goals. Player B2B splits use their actual appearances on team B2B dates, including previous teams. Splits exclude the current game and require at least one usable B2B game; no future results are used.
- 3+ SOG (and higher shot milestones) require an unrounded season average ≥4.10 SOG/game in both individual plays and parlays, independent of recent form or home advantage. Scorers below that threshold can still qualify for offered 1+ point or parlay-only 2+ SOG alternatives under existing guardrails. Team moneylines are unavailable; no separate heavy-home-favorite adjustment is inferred.
- Labels use raw cushion. Individual plays retain the highest `(projection - line) / line` per player and canonical stat, then sort by puck drop ET.
- Parlay candidates require a hit estimate ≥62%, 1+ points or 2+/3+ shots, at least 25 career NHL regular-season games (current season included), team projected goals ≥3.10, and season/recent TOI ≥17.5/16 minutes for forwards or ≥21/20 for defensemen. Parlay legs may use alternate prices down to -275; individual plays keep the -135 main / -185 alternate floors. If fewer than 4 distinct players qualify, a 3- or 2-leg fallback parlay replaces the 4-leg ticket. TOI is a role proxy, not verified top-six or PP1 status.
- Beckett Sennecke and Jimmy Snuggerud are explicitly excluded from parlays.
- Parlay ranking adds a capped ±5 percentage-point adjustment to the historical hit estimate based on both teams' goals-against rates relative to league average. This is a game-environment proxy, not a sportsbook total; the displayed hit estimate is unadjusted.
- Primary assists are unavailable in these feeds; total assists in individual plays are not primary-assist props. The experience filter is conservative but does not prove current lineup or injury status.
- Injury status and current PP1 assignment are unavailable; roster membership and recent play are not medical clearance. Points props use the TOI/team-goals proxies above rather than confirmed PP1 status; assists do not require it. PP TOI fields are left blank.
- Quotes retain their retrieval timestamp and distinct price snapshots. Grading occurs only when the official NHL schedule marks a game `FINAL` or `OFF`; each saved quote receives the result.
- `data/daily_props_log.csv` contains the complete archived quotes and grades.
- B2B status unavailable for TBL; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for FLA; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for BOS; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for NYI; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for NJD; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for BUF; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for TOR; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for MTL; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for CAR; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for PIT; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for NSH; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for DET; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for MIN; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for WPG; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for WSH; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for CBJ; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for CGY; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for VAN; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for UTA; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for LAK; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for VGK; candidates gated: team schedule contains a missing or invalid game date
- B2B status unavailable for SJS; candidates gated: team schedule contains a missing or invalid game date
