# NHL player props

## Setup

Use Python 3.12 and install the dependencies with
`python -m pip install -r requirements.txt`. Set `ODDS_API_KEY` to a valid
[The Odds API](https://the-odds-api.com/) key and run
`python scripts/nhl_props.py` from the repository root.

For automation, add `ODDS_API_KEY` as a GitHub Actions repository secret and
enable workflow write access. The workflow runs at 11 AM and 5 PM Eastern,
including daylight saving time, and can also be started manually. GitHub may
delay scheduled runs. Each run updates `results/README.md` and the persistent
`data/daily_props_log.csv`; keep the CSV when rerunning so completed games can
be graded.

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
The best qualifying edge per player and stat is selected; an unqualified leg
is never promoted to fill a ticket.

Ticket 1 uses only **TOP PRIORITY** players. Later tickets may also use
**STRONG LEAN** players. A ticket needs at least three eligible players and
has at most seven; no player can appear twice on a ticket or on another ticket,
and no more than two players on a ticket can come from the same team. If too
few qualifying players remain, no further ticket is made.

The report uses `America/New_York` dates and times, and shows the odds and
credit information returned by the API. Only the selected game date is queried
for event-level odds. The public NHL responses used here do not reliably confirm
injury status or current PP1 membership. Roster membership and recent
participation are not medical clearance. PP1 confirmation is not required for
points or assists, and power-play TOI fields are left blank. Standings are
current, including when analyzing a past date. Check injuries, line combinations,
and current odds independently.
Projections are estimates, not guarantees.
