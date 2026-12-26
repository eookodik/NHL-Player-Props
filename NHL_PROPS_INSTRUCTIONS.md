# NHL player props

## Setup

Use Python 3.12 and install the dependencies with
`python -m pip install -r requirements.txt`. Set `ODDS_API_KEY` to a valid
[The Odds API](https://the-odds-api.com/) key and run
`python scripts/nhl_props.py` from the repository root.

For automation, add `ODDS_API_KEY` as a GitHub Actions repository secret and
enable workflow write access. The workflow runs at 11:13 AM, 5:13 PM, and
8:15 PM Eastern, including daylight saving time, and can also be started
manually. Off-peak scheduling reduces contention but GitHub may still delay
scheduled runs. Each run updates `results/README.md` and the persistent
`data/daily_props_log.csv`; keep the CSV when rerunning so completed games can
be graded.

After publishing, the workflow dispatches `model-updated` to
`eookodik/Cross-Sport-Parlay-Builder`. Configure `GH_PAT` as a repository
secret with Contents write access to that repository. Without a usable
cross-repository token, the workflow warns if the default `GITHUB_TOKEN`
cannot dispatch. A configured `GH_PAT` dispatch failure fails the workflow.

## Interpretation

The model starts with 60% season average per game and 40% average over the last
seven games. For points and assists, opponent goals allowed per game from the
current NHL standings, relative to the league average of team rates, adjusts
the projection, capped at 15% in either direction. Shots use a neutral
defensive factor because the standings do not provide shots allowed. A home
multiplier of 1.03 or away multiplier of 0.97 is then applied. The model
requires at least eight recorded games by default. A cushion is the projected
stat minus the offered over line; percentage edge expresses that difference
relative to the line. An alternate 3+ shots milestone corresponds to over 2.5
shots. Prices and lines can change after collection.

The shot guardrail requires an over line of at least 2.5 and a raw cushion of
at least 0.75 shots. A cushion of at least 1.15 is **TOP PRIORITY**, otherwise
the qualifying play is a **STRONG LEAN**. Points and assists require at least
0.35 projected units of cushion (0.50 for **TOP PRIORITY**), a season average
of at least 0.85 points or 0.60 assists per game. Forwards need at least 15.5
minutes average ice time and defensemen 19.5. Already-started games are excluded.
Standard prices must be at least -135; alternate prices must be at least -185.
These floors apply to individual straight bets only; parlay legs may use
alternate prices as low as -275 (see the parlay rules below).
The best qualifying edge per player and stat is selected; an unqualified leg
is never promoted to fill a ticket.

Every offered player must pass a mandatory availability screen before either
individual or parlay selection. The ESPN NHL injuries feed is fetched live;
any reported status other than explicitly Active or Available, including Out,
IR, LTIR, Day-to-Day, Questionable, and Scratched, excludes the player. Names
are matched conservatively against the feed and the NHL roster. A player must
also appear by game ID in the NHL game-log feed in at least one of their
current team's last three completed regular-season or playoff games and at
least two of its last five. The five-game window can span seasons and game
types, and includes games missed before a trade. Postponed, unfinished, and
future games are not counted. Fewer than five verifiable completed games,
ambiguous identity, or an unavailable or malformed injury feed, schedule, or
game log excludes affected candidates. Exclusions and their reasons appear in
the Live Odds & API Credit Audit. The checks use current injury and roster
information even for a historical `--date`.

For both individual plays and parlays, **3+ SOG and higher shot milestones
require a season average of at least 4.10 SOG/game**, evaluated before rounding,
recent-form blending, or the home/away adjustment. This is a volume screen,
not a player-name whitelist: even established stars must meet the threshold.
Scorers and playmakers averaging 3.0–4.09 SOG/game are instead considered for
offered 1+ point (only when team projected goals ≥3.15) or parlay-only 2+ SOG lines that pass the existing eligibility
rules. No lower line is fabricated or promoted past a failed guardrail.
1+ Point props (all points lines) additionally require team_proj_goals ≥3.15
(mean of the team's goals-for/game and the opponent's goals-against/game from
standings; moneyline/total are not fetched), season TOI ≥18.5 min/game as a
Line 1/PP1 proxy, and season points/game ≥0.85. results/README.md shows
Team Proj Goals beside Player Proj.
This strict screen also applies to heavy home favorites (-155 or shorter);
team moneylines and verified top-six assignments are unavailable in these
feeds, so no additional favorite-specific or lineup adjustment is inferred.

For every market, a team is on a back-to-back (B2B) when its NHL schedule
has games on consecutive official game dates. Postponed and cancelled games
do not count. The current-season team B2B goals/game uses completed B2B games
of the same game type before the current game. Its weight in team projected
goals is N/(N+5), where N is the number of those games; the remainder is
the normal team-goals proxy. Road B2Bs then subtract 0.35 goals. The 3.15
floor applies to this unrounded adjusted value.

B2B candidates must also average at least 0.90 season points/game, 19:00
season TOI, and 0.75 points/game in their own actual B2B appearances, including
appearances with prior teams this season. The 0.90/19:00 screen is a prime-role
proxy, not verification of Line 1 or PP1. At least one completed team and
player B2B game with usable data is required; incomplete splits gate confirmed
B2B candidates. Malformed schedule rows are skipped, and an undetermined B2B
status defaults to non-B2B with a warning. Qualifying plays
and parlay legs carry a **B2B caution** tag in the report. B2B game counts and
rates are archived with each new quote. Existing non-B2B rules still apply.

The dedicated parlay generator makes 4-, 5-, and 6-leg tickets in that order.
It never reuses a player and allows at most two players per team per ticket.
Each ticket is omitted if it cannot be filled without relaxing the rules.
Candidates must have a smoothed historical hit estimate of at least 62%,
a 1+ points or 2+/3+ shots line, team projected goals of at least 3.10, and
at least 25 career NHL regular-season games (current season included, so
second-year/breakout players can qualify). Players with missing experience
are excluded. Parlay alternate prices may be as low as -275. If fewer than 4
distinct players qualify, a 3-leg (or else 2-leg) fallback replaces the 4-leg
ticket. This
conservative experience screen can also exclude established players; it
does not identify every possible low-floor skater. Beckett Sennecke and
Jimmy Snuggerud are explicitly excluded from parlays. Season and recent
average ice time must respectively reach 17.5 and 16 minutes for forwards or
21 and 20 minutes for defensemen. These are proxies, not verified top-six
or PP1 assignments, so bottom-six players cannot be categorically excluded.
Existing price, projection, cushion, participation, and availability-data
guardrails still apply; the 2+ shots line is permitted for parlays only.

Ticket ranking combines the hit estimate with a capped ±5 percentage-point
adjustment from both teams' goals-against rates relative to the league.
That is a scoring-environment proxy, not a quoted game total. The displayed
hit estimate remains the unadjusted historical rate and is not a
projection-derived probability. The independent-leg combined estimate is
illustrative, especially for correlated same-game selections. The feed
offers total assists, not primary-assist props; the generator does not
mislabel one as the other.

The report uses `America/New_York` dates and times; parlay and individual
tables list games chronologically, show the away @ home matchup, and identify
each player's team. It also shows the odds and credit information returned by
the API. Only the selected game date is queried
for event-level odds. Injury reports can lag and scratches may not be reported
before publication; passing the screen does not confirm the starting lineup or
constitute medical clearance. Current PP1 membership is unavailable. PP1 confirmation is not required for
points or assists, and power-play TOI fields are left blank. Standings are
current, including when analyzing a past date. Check injuries, line combinations,
and current odds independently.
Projections are estimates, not guarantees.
