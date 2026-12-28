# NHL player props

## Setup and structured sources

Use Python 3.12, install `python -m pip install -r requirements.txt`, set
`ODDS_API_KEY`, then run `python scripts/nhl_props.py`. Optional `--date YYYY-MM-DD`
selects an Eastern slate. Without it, today's games take precedence, even if
started; otherwise the official schedule is searched for the nearest slate.
Only future games in `FUT` state are evaluated. An absent odds key or failed
slate search leaves existing outputs intact.

The pipeline requests JSON directly from `https://api-web.nhle.com/v1/`:

- `schedule/{date}` for daily fixtures;
- `roster/{team}/current` for active roster identity;
- `gamecenter/{game_id}/right-rail` for posted scratches;
- `club-stats/{team}/now` for teammate shots, games and average TOI;
- `club-schedule-season/{team}/{season}` for completed team games and B2Bs;
- `player/{id}/game-log/{season}/{game_type}` for skater statistics;
- `standings/now` for scoring-environment projections.

No HTML scraping, ESPN dependency or external context feed is used.

## Availability and usage

A skater is available when matched to the official current roster, not marked
IR/out or listed as a scratch, has positive TOI in at least one of the team's
last three completed games, and has an active FanDuel prop. A skater with none
is `Blocked: Inactive / 0 games skated L3`. Windows can cross seasons and game
types; postponed, cancelled, unfinished and future games do not count. If the
API cannot supply three completed games or the player log, participation stays
unverified and the prop is PASS.

The public API has no line charts, so usage is **inferred**: `PP1` is a top-five
team rank in power-play points (game logs, falling back to `club-stats`);
`top line` is top six forwards or top four defensemen by average TOI. Neither
is a confirmed deployment. Scratch lists may not be posted before collection.
Opposing starting goalies, GSAx and shot suppression are not evaluated.

## Qualification and market discipline

Every offered Over remains in the evaluated output, even when player identity,
logs, availability or price fails. Unknown identities use `UNKNOWN` team with
the full official matchup and cannot qualify. No fuzzy name matching.

All props require average TOI >=16:30 over the last ten games and a projected
game total >=5.65.

For **O0.5 points**:

- Inferred PP1 or top-line usage.
- Actual (unsmoothed) L10 hit rate >=7/10 and season hit rate >=65%.
- Odds -210 or better for straights. Prices -215 through -275 require >=8/10
  L10 and are `PARLAY_ONLY`. The gap -211 through -214 is blocked.

For **SOG Overs** (O2.5/O3.5/O4.5):

- Top two on the team in season SOG/game **or** SOG/60. Ranks come from
  `club-stats`, falling back to game logs; teammates need three games.
- >=3.2 L10 SOG/game, >=9.5 L10 SOG/60 and >=6/10 L10 hits.
- Odds -210 or better; -215 through -275 require >=8/10 L10 and are
  `PARLAY_ONLY`. The gap -211 through -214 is blocked.
- No projection-cushion or positive-edge requirement.

Every quote worse than -275 is `PASS`, not discarded. Points alternate quotes
-200 through -275 are `PARLAY_ONLY`.

The model blends season and last-seven averages 60/40. Points/assists use a
standings goals-against defensive multiplier capped at +/-15%; shots use a
neutral multiplier. Home/away factors are 1.03/0.97. The projected game total
is the sum of both teams' goals-for/opponent-goals-against means, not a
sportsbook total. Points/assists cushion is >=0.35 (>=0.50 TOP). Assists still
require >=0.60 season assists/game.

B2B safeguards remain: team scoring is blended with completed B2B scoring at
weight N/(N+5), with a 0.35 road trim. Confirmed B2Bs require team projection
>=3.15, season points/game >=0.90, season TOI >=19:00 and personal B2B
points/game >=0.75. Missing splits block confirmed B2Bs.

## Outputs and parlays

`results/README.md` shows every evaluated quote in this seven-column format:

`Start ET | Team (Matchup) | Player | Pick / Odds | Proj / L10 | Decision | Reason`

Examples: `7:00 PM`, `EDM (EDM @ WSH)`, `O0.5 Pts (-145)`, `1.38 | 8/10 L10`.
All tables sort by actual start timestamp, not formatted time or ranking.
Reasons state the first decisive block or active usage, L10 and edge.
They use one logical text line capped at 180 characters; GitHub controls wrapping. **Seven columns
cannot guarantee zero horizontal scrolling or at most two rendered lines
on every phone in GitHub Markdown.**

`results/daily_slate.json` is a chronologically sorted array of every evaluated
quote with `sport`, `start_et`, `team`, `matchup`, `player`, `market`, `line`,
`projection`, `l10_hit_rate`, `edge`, `odds`, `decision`, `tier`, `reason`,
`updated_at`. Rates/edges are fractions; missing statistics are JSON `null`,
never fabricated zeros. `decision` is PLAY/PASS; `tier` is TOP PRIORITY,
STRONG LEAN, PARLAY_ONLY or PASS. JSON is replaced atomically.
`data/daily_props_log.csv` preserves quote snapshots and final-game grading.

Tickets have `Start ET | Team (Matchup) | Player | Pick | Odds`, chronologically
sorted, with no repeated player within or across tickets and at most two
players per team per ticket. Four-, five- and six-leg tickets are filled in
order without relaxing any gate; a two-/three-leg fallback is allowed when
fewer than four distinct players qualify. Parlay candidates also require
>=62% smoothed historical hits, >=25 career NHL regular-season games, team
projection >=3.10 and season/recent TOI >=16:30. Only O0.5 points and
O2.5/O3.5/O4.5 SOG are supported. Beckett Sennecke and Jimmy Snuggerud remain
excluded. Ranking includes the existing capped scoring-environment adjustment;
combined hit estimates assume independence and are illustrative.

The workflow runs at 11:13 AM, 5:13 PM and 8:15 PM Eastern with DST guards.
Set repository secret `ODDS_API_KEY`.
It commits Markdown, JSON and CSV, then dispatches `model-updated` to
`eookodik/Cross-Sport-Parlay-Builder`. Configure `GH_PAT` with access to that
repository; configured-token failures fail the workflow, while an unusable
default workflow token emits a warning.

Run offline tests with `python -m unittest discover -s tests -q`. Fixtures
replace feed clients; unit tests do not require live API credentials or network.
Projections are research estimates, not guarantees or medical clearance.
