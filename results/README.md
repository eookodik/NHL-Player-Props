# NHL Player Props — 2026-12-19

Conservative research output only; not a betting instruction. Official NHL games: 9; locked games: 3; exact Odds API fixtures: 0; archived quote snapshots added: 0; final grades recorded: 0.

## Parlays

No 3–7 leg tickets met the eligibility and tier rules.

Up to three tickets are formed; Ticket 1 uses TOP PRIORITY only, later tickets may also use STRONG LEAN. Each ticket has 3–7 legs, at most two selections per player team, and no player is reused across tickets. Combined probability assumes independence and is illustrative, not a forecast.

## Top individual plays

No qualifying individual plays for this run.

## Live Odds & API Credit Audit

- Odds API key configured: **yes**; live odds requests bypass cache.
- Odds markets are restricted to FanDuel prices, exact permitted keys, and `regions=us`.
- Over-only alternate lines are eligible; without an Under quote, no-vig market probability is unavailable rather than a reason to drop the Over.
- Automatic slate selection prioritizes any games today, including already-started games; otherwise it searches official schedule weeks up to 400 days and fails without overwriting outputs if no slate is found.
- Latest Odds API response headers:
  - `x-requests-remaining`: `18805`
  - `x-requests-used`: `1195`
  - `x-requests-last`: `0`
- Schedule and Odds API fixtures are isolated by `commence_time` converted to America/New_York, plus exact home/away matchup and start-time proximity.
- Only NHL games in explicit `FUT` state with future `startTimeUTC` are unlocked. Missing or stale times are locked.
- Projections blend season and last-seven-game averages 60/40, then adjust by opponent defensive rates capped at ±15% and a 1.03 home / 0.97 away factor.
- Guardrails: season-average TOI ≥15.5 minutes for forwards (including C/L/R/LW/RW) or ≥19.5 for defensemen; offered SOG line and projection ≥2.5; SOG cushion ≥0.75 STRONG / ≥1.15 TOP; points/assists cushion ≥0.35 STRONG / ≥0.50 TOP and season average ≥0.85/0.60. Main price floor -135; alternate floor -185.
- Labels use raw cushion. Individual plays retain the highest `(projection - line) / line` per player and canonical stat, then sort by puck drop ET.
- Injury status is not exposed by the used NHL data: roster membership and recent play are not medical clearance. A best-effort official `skater/powerplay` season lookup records PP TOI only when the explicit `powerPlayTimeOnIcePerGame` field is present; response-field semantics are not independently validated here, and absent/unrecognized values stay blank. PP TOI does not establish current PP1 assignment, so points/assists remain gated.
- Quotes retain their retrieval timestamp and distinct price snapshots. Grading occurs only when the official NHL schedule marks a game `FINAL` or `OFF`; each saved quote receives the result.
- `data/daily_props_log.csv` contains the complete archived quotes and grades.
- Odds API event list unavailable: HTTP 422 requesting /v4/sports/icehockey_nhl/events
- NHL team defensive rates unavailable; neutral factor used: HTTP 400 requesting /stats/rest/en/team/summary
- NHL skater power-play TOI unavailable; no PP1 inference made: HTTP 400 requesting /stats/rest/en/skater/powerplay
- Odds event mapping for game 2026020570 was not found; skipped: no exact fixture match
- Odds event mapping for game 2026020571 was not found; skipped: no exact fixture match
- Odds event mapping for game 2026020572 was not found; skipped: no exact fixture match
- Odds event mapping for game 2026020573 was not found; skipped: no exact fixture match
- Odds event mapping for game 2026020574 was not found; skipped: no exact fixture match
- Odds event mapping for game 2026020575 was not found; skipped: no exact fixture match
