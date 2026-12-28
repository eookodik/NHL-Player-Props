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
- `roster/{team}/current` for current player and goalie identity;
- `gamecenter/{game_id}/landing` to cross-check the official fixture;
- `club-schedule-season/{team}/{season}` for completed team games and B2Bs;
- `player/{id}/game-log/{season}/{game_type}` for skater and goalie statistics;
- `standings/now` for scoring-environment projections.

No HTML scraping or ESPN dependency is used. Schedules, rosters, game-center
and player game logs bypass cache during collection. Historical grading and
standings can use cache.

**Official API limitation:** a roster is not injury clearance or a verified
Top-6/PP1 assignment. The public NHL web feeds do not provide a universal
current IR/OUT/DTD list, morning-skate expected starter, GSAx/60 leaderboard or
team shot-suppression leaderboard. Do not invent these fields or infer them
from TOI, roster membership or the first goalie in a comparison.

Set `NHL_CONTEXT_URL` to a trusted, structured morning-skate JSON provider
under your control. The endpoint must use HTTPS, match the requested date,
and have a UTC `updated_at` no more than six hours old (not in the future).
The application fetches it fresh, never scrapes a website. Missing, malformed
or stale evidence means **PASS**, not an assumed healthy player.

The normalized provider contract is:

```json
{
  "date": "2026-12-28",
  "updated_at": "2026-12-28T20:00:00Z",
  "players": {
    "8478402": {
      "player": "Connor McDavid",
      "status": "ACTIVE",
      "top6_ev": true,
      "pp1": true,
      "icf60_team_rank": 1
    }
  },
  "teams": {
    "WSH": {
      "shots_against_per_game": 28.4,
      "shot_suppression_rank": 18
    }
  },
  "games": {
    "2026020001": {
      "home_goalie": {
        "player_id": 8475831,
        "status": "expected",
        "gsax_per_60": -0.12,
        "gsax_rank": 24
      }
    }
  }
}
```

Numbers above illustrate the contract, not live observations. Key players and
games by NHL IDs; `home_goalie`/`away_goalie` identify fixture sides, not the
prop's team. Goalie status must be `expected` or `confirmed`. Rankings are
one-based: GSAx rank 1 is best; shot-suppression rank 1 allows the fewest SOG.
`icf60_team_rank` is optional when complete teammate L10 SOG logs prove a
Top-2 shot rank. Only literal boolean `true` verifies deployment.

The expected starter must match the opposing official goalie roster. The
application computes season SV% from official goalie game-log shots/goals
against, overriding any supplemental SV% claim. GSAx/60 and its league rank
come from the provider. Official or supplemental injury statuses other than
explicit `ACTIVE`/`AVAILABLE` block selection, including IR, OUT and DTD.
Provider failures appear in the audit. An official game-center fixture failure
invalidates that game's supplemental goalie evidence.

## Qualification and market discipline

Every offered Over remains in the evaluated output, even when player identity,
logs, availability or price fails. Unknown identities use `UNKNOWN` team with
the full official matchup and cannot qualify. No fuzzy name matching.

A player must have positive recorded TOI in at least one of their team's last
three completed regular-season/playoff games. Windows can cross seasons and
game types. Postponed, cancelled, unfinished and future games do not count;
three verifiable completed team games are required. Last-ten average TOI must
reach 17:00 for points or 16:30 for SOG. Top-6 EV and PP1 are mandatory.

For **O0.5 points**, all of these are required:

- Actual (unsmoothed) L10 hit rate >=7/10 and season hit rate >=65%.
- Confirmed/expected opposing starter with verified official SV% below .920
  and GSAx/60 outside the top 10.
- Projected game total >=5.65, before rounding.
- Odds -210 or better for straights. Prices -215 through -275 require >=8/10
  L10 and are `PARLAY_ONLY`. The gap -211 through -214 is blocked.

For **O2.5/O3.5/O4.5 SOG**, require Top-2 team L10 SOG/game or verified team
iCF/60 rank, >=3.2 actual L10 SOG/game, >=9.5 L10 SOG/60, and the deployment/
TOI checks above. SOG/60 is total L10 shots divided by total L10 TOI times 60.
Incomplete teammate logs cannot prove a SOG rank. Pass-first/low-volume
players receive `BLOCKED_PASS_FIRST_OR_LOW_VOLUME` and actual volume/rank in
Reason. A top-5 defense allowing <=25.5 SOG/game receives
`BLOCKED_SHOT_SUPPRESSION`. Missing defense evidence also blocks SOG.
Lower SOG lines are never promoted to bypass these guards.

Alternate quotes -200 through -275 are strictly `PARLAY_ONLY`, regardless of
projection tier. Every quote worse than -275 is `PASS`, not discarded.
All markets must pass availability, deployment and goalie/environment checks.

The model still blends season and last-seven averages 60/40. Points/assists
use a standings goals-against defensive multiplier capped at +/-15%; shots
use a neutral multiplier. Home/away factors remain 1.03/0.97. The projected
game total is the sum of both teams' goals-for/opponent-goals-against means,
not a sportsbook total. SOG cushion is >=0.75 (>=1.15 TOP); points/assists
cushion is >=0.35 (>=0.50 TOP). Assists still require >=0.60 season assists/game.
The old 4.10 season-SOG screen and points TOI-as-PP1 proxy are superseded.

Existing B2B safeguards remain: team scoring is blended with completed B2B
scoring at weight N/(N+5), with a 0.35 road trim. Confirmed B2Bs require team
projection >=3.15, season points/game >=0.90, season TOI >=19:00 and personal
B2B points/game >=0.75. Missing splits block confirmed B2Bs; undetermined B2B
status retains the previous warned non-B2B behavior.

## Outputs and parlays

`results/README.md` shows every evaluated quote in this seven-column format:

`Start ET | Team (Matchup) | Player | Pick / Odds | Proj / L10 | Decision | Reason`

Examples: `EDM (EDM @ WSH)`, `O0.5 Pts (-145)`, `1.38 | 8/10 L10`.
All tables sort by actual start timestamp, not formatted time or ranking.
Reasons state the first decisive block or active deployment, L10 and edge.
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
Set repository secret `ODDS_API_KEY` and repository variable `NHL_CONTEXT_URL`.
It commits Markdown, JSON and CSV, then dispatches `model-updated` to
`eookodik/Cross-Sport-Parlay-Builder`. Configure `GH_PAT` with access to that
repository; configured-token failures fail the workflow, while an unusable
default workflow token emits a warning.

Run offline tests with `python -m unittest discover -s tests -q`. Fixtures
replace feed clients; unit tests do not require live API credentials or network.
Projections are research estimates, not guarantees or medical clearance.
