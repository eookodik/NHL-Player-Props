#!/usr/bin/env python3
"""Build a cautious NHL player-prop report from structured JSON feeds only."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional
from urllib.parse import urlparse

import requests
import pytz


NHL_WEB_API = "https://api-web.nhle.com/v1"
ODDS_API = "https://api.the-odds-api.com/v4"
EASTERN = pytz.timezone("America/New_York")
LOG_FIELDS = [
    "date", "game_id", "event_id", "player_id", "player", "team", "opponent",
    "puck_drop", "puck_drop_et", "market", "point", "side", "sportsbook",
    "american_odds", "decimal_odds",
    "odds_retrieved_at", "odds_source",
    "model_projection", "season_average", "recent_average", "average_toi_minutes",
    "pp_toi_per_game_minutes", "pp_toi_raw",
    "cushion", "model_probability", "market_probability", "edge", "recommendation",
    "gate_reason", "team_proj_goals", "is_b2b", "team_b2b_games", "team_b2b_goals_per_game",
    "player_b2b_games", "player_b2b_points_per_game", "availability_status", "pp1_status", "sample_games", "actual", "grade",
    "graded_at", "updated_at",
]

MARKETS = {
    "player_shots_on_goal": "shots",
    "player_points": "points",
    "player_assists": "assists",
}
ALTERNATE_MARKETS = {
    f"{market}_alternate": stat for market, stat in MARKETS.items()
    if market in ("player_shots_on_goal", "player_points")
}
ALLOWED_MARKETS = {
    "player_shots_on_goal", "player_points", "player_assists",
    "player_shots_on_goal_alternate", "player_points_alternate",
}
CUSHION_MINIMUMS = {
    "shots_strong": 0.75,
    "shots_top": 1.15,
    "points_strong": 0.35,
    "points_top": 0.50,
}
MIN_PROJECTIONS = {
    "player_shots_on_goal": 2.5,
    "player_points": 0.35,
    "player_points_alternate": 0.35,
    "player_assists": 0.50,
}
MIN_SEASON_AVERAGES = {
    "player_points": 0.85,
    "player_points_alternate": 0.85,
    "player_assists": 0.60,
}
MIN_TEAM_PROJ_GOALS = 3.15
MIN_B2B_POINTS_PER_GAME = 0.75
MIN_B2B_SEASON_POINTS_PER_GAME = 0.90
MIN_B2B_TOI = 19.0
ROAD_B2B_GOALS_TRIM = 0.35
B2B_PRIOR_GAMES = 5
MIN_POINT_TOI = 17.0
PARLAY_MIN_TOI = {"F": 16.5, "D": 16.5}
PARLAY_MIN_RECENT_TOI = {"F": 16.5, "D": 16.5}
PARLAY_EXCLUDED_PLAYERS = {"beckett sennecke", "jimmy snuggerud"}
PARLAY_MIN_TEAM_PROJ_GOALS = 3.10
PARLAY_MIN_CAREER_GAMES = 25
HOME_AWAY_MULTIPLIER = {"home": 1.03, "away": 0.97}
TEAM_ALIASES = {
    "utah hockey club": "utah mammoth",
    "arizona coyotes": "utah mammoth",
    "vegas golden knights": "vegas golden knights",
    "montréal canadiens": "montreal canadiens",
    "st louis blues": "st louis blues",
    "new jersey devils": "new jersey devils",
    "los angeles kings": "los angeles kings",
    "san jose sharks": "san jose sharks",
    "tampa bay lightning": "tampa bay lightning",
    "columbus blue jackets": "columbus blue jackets",
    "new york islanders": "new york islanders",
    "new york rangers": "new york rangers",
    "carolina hurricanes": "carolina hurricanes",
    "florida panthers": "florida panthers",
    "washington capitals": "washington capitals",
    "pittsburgh penguins": "pittsburgh penguins",
    "philadelphia flyers": "philadelphia flyers",
    "toronto maple leafs": "toronto maple leafs",
    "boston bruins": "boston bruins",
    "buffalo sabres": "buffalo sabres",
    "detroit red wings": "detroit red wings",
    "ottawa senators": "ottawa senators",
    "montreal canadiens": "montreal canadiens",
    "chicago blackhawks": "chicago blackhawks",
    "nashville predators": "nashville predators",
    "winnipeg jets": "winnipeg jets",
    "minnesota wild": "minnesota wild",
    "dallas stars": "dallas stars",
    "colorado avalanche": "colorado avalanche",
    "edmonton oilers": "edmonton oilers",
    "calgary flames": "calgary flames",
    "vancouver canucks": "vancouver canucks",
    "seattle kraken": "seattle kraken",
    "anaheim ducks": "anaheim ducks",
}


class PipelineError(RuntimeError):
    """A safe-to-report upstream or data-format failure."""


def _nested_default(value: Any) -> str:
    if isinstance(value, Mapping):
        return str(value.get("default") or next(iter(value.values()), ""))
    return str(value or "")


def _clean_team(value: Any) -> str:
    ascii_name = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii")
    normalized = re.sub(r"[^a-z0-9 ]", "", ascii_name.lower())
    normalized = " ".join(normalized.split())
    return TEAM_ALIASES.get(normalized, normalized)


def _parse_utc(value: Any) -> Optional[datetime]:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def _eastern_display(value: Any) -> str:
    parsed = _parse_utc(value)
    if not parsed:
        return ""
    return parsed.astimezone(EASTERN).strftime("%Y-%m-%d %H:%M %Z")


def _as_int(value: Any) -> Optional[int]:
    try:
        if value is None or value == "":
            return None
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return None


def _finite_number(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


def _row_start(row: Mapping[str, Any]) -> datetime:
    return _parse_utc(row.get("puck_drop")) or datetime.max.replace(tzinfo=timezone.utc)


def _concise_reason(value: Any) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= 180 else text[:177].rsplit(" ", 1)[0] + "..."


def _rank(value: Any) -> Optional[int]:
    number = _finite_number(value)
    return int(number) if number is not None and number >= 1 and number.is_integer() else None


def _american_to_decimal(price: Any) -> Optional[float]:
    try:
        odds = float(price)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(odds) or odds == 0:
        return None
    return 1.0 + (odds / 100.0 if odds > 0 else 100.0 / abs(odds))


def _implied_probability(price: Any) -> Optional[float]:
    decimal = _american_to_decimal(price)
    return 1.0 / decimal if decimal else None


def _season_for_date(game_date: date) -> int:
    start_year = game_date.year if game_date.month >= 7 else game_date.year - 1
    return int(f"{start_year}{start_year + 1}")


def _game_type(game_id: Any) -> int:
    digits = re.sub(r"\D", "", str(game_id))
    if len(digits) >= 6 and digits[4:6].isdigit():
        return int(digits[4:6])
    return 2


def _extract_games(payload: Mapping[str, Any]) -> list[dict[str, Any]]:
    games: list[dict[str, Any]] = []
    direct_games = payload.get("games")
    if isinstance(direct_games, list):
        games.extend(game for game in direct_games if isinstance(game, dict))
    for day in payload.get("gameWeek", []) or []:
        if isinstance(day, dict):
            games.extend(
                game for game in (day.get("games") or [])
                if isinstance(game, dict)
            )
    seen: set[str] = set()
    result = []
    for game in games:
        game_id = str(game.get("id") or game.get("gameId") or "")
        if game_id and game_id not in seen:
            seen.add(game_id)
            result.append(game)
    return result


def _official_et_date(game: Mapping[str, Any]) -> Optional[date]:
    start = _parse_utc(game.get("startTimeUTC") or game.get("startTimeUtc"))
    if start:
        return start.astimezone(EASTERN).date()
    try:
        return date.fromisoformat(str(game.get("gameDate") or "")[:10])
    except ValueError:
        return None


def _schedule_date(game: Mapping[str, Any]) -> date:
    value = str(game.get("gameDate") or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    elif value:
        parsed = _parse_utc(value)
        if parsed:
            try:
                return parsed.astimezone(EASTERN).date()
            except (OverflowError, ValueError):
                pass
    start = _parse_utc(game.get("startTimeUTC") or game.get("startTimeUtc"))
    if start:
        try:
            return start.astimezone(EASTERN).date()
        except (OverflowError, ValueError):
            pass
    raise PipelineError("team schedule contains a missing or invalid game date")


def _team_info(team: Any) -> tuple[str, str, str]:
    if not isinstance(team, Mapping):
        return "", "", ""
    name = " ".join(
        part for part in (_nested_default(team.get("placeName")),
                          _nested_default(team.get("commonName"))) if part
    )
    return str(team.get("id") or ""), str(team.get("abbrev") or ""), name


def _is_unstarted(game: Mapping[str, Any], now: Optional[datetime] = None) -> bool:
    # FUT alone is insufficient: stale cached schedules can retain FUT after
    # puck drop. Missing/invalid times are locked rather than guessed.
    if str(game.get("gameState") or game.get("game_state") or "").upper() != "FUT":
        return False
    start = _parse_utc(game.get("startTimeUTC") or game.get("startTimeUtc"))
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return bool(start and start > current.astimezone(timezone.utc))


def _player_name(player: Mapping[str, Any]) -> str:
    first = _nested_default(player.get("firstName") or player.get("first_name"))
    last = _nested_default(player.get("lastName") or player.get("last_name"))
    return " ".join(part for part in (first, last) if part).strip()


def _stat_value(log: Mapping[str, Any], stat: str) -> Optional[float]:
    if stat == "points":
        goals = _as_int(log.get("goals"))
        assists = _as_int(log.get("assists"))
        points = _as_int(log.get("points"))
        if points is not None and points >= 0:
            return float(points)
        if goals is not None and assists is not None and goals >= 0 and assists >= 0:
            return float(goals + assists)
        return None
    keys = {"shots": ("shots", "shotsOnGoal"), "goals": ("goals",),
            "assists": ("assists",)}
    for key in keys.get(stat, ()):
        value = log.get(key)
        number = _finite_number(value)
        if number is not None and number >= 0:
            return number
    return None


def _toi_minutes(log: Mapping[str, Any]) -> Optional[float]:
    value = (
        log.get("toi") or log.get("timeOnIce") or log.get("timeOnIcePerGame")
    )
    if isinstance(value, (int, float)):
        # Game logs generally expose MM:SS. Numeric values are accepted only as
        # seconds, which is the common NHL API representation for raw duration.
        number = _finite_number(value)
        return (number / 60.0 if number > 60 else number) if number is not None and number >= 0 else None
    if isinstance(value, str) and ":" in value:
        try:
            minutes, seconds = value.split(":", 1)
            minutes, seconds = int(minutes), int(seconds)
            return minutes + seconds / 60.0 if minutes >= 0 and 0 <= seconds < 60 else None
        except (ValueError, TypeError):
            return None
    return None


def _position_group(position: Any) -> Optional[str]:
    value = str(position or "").upper()
    if value in {"F", "C", "L", "R", "LW", "RW"}:
        return "F"
    if value == "D":
        return "D"
    return None


def _empirical_probability(values: Iterable[float], point: float, side: str) -> tuple[float, int]:
    observed = list(values)
    if not observed:
        return 0.5, 0
    wins = sum(v > point if side == "Over" else v < point for v in observed)
    # Laplace smoothing limits small-sample certainty. Ties are not wins either way.
    return (wins + 1.0) / (len(observed) + 2.0), len(observed)


def _has_prior_experience(profile: Any, target: date) -> bool:
    """True with at least 25 career NHL regular-season games, current season included."""
    totals = profile.get("seasonTotals", []) if isinstance(profile, Mapping) else []
    if not isinstance(totals, list):
        return False
    season = _season_for_date(target)
    games = sum(
        _as_int(entry.get("gamesPlayed")) or 0
        for entry in totals
        if isinstance(entry, Mapping)
        and entry.get("leagueAbbrev") == "NHL"
        and _as_int(entry.get("gameTypeId")) == 2
        and (_as_int(entry.get("season")) or season) <= season
    )
    return games >= PARLAY_MIN_CAREER_GAMES


def _parse_odds_outcomes(
    event: Mapping[str, Any],
    valid_markets: Optional[set[str]] = None,
) -> dict[tuple[str, str, float], dict[str, list[dict[str, Any]]]]:
    """Collect player markets by (player, market, line), retaining book prices."""
    grouped: dict[tuple[str, str, float], dict[str, list[dict[str, Any]]]] = defaultdict(
        lambda: {"Over": [], "Under": []}
    )
    for bookmaker in event.get("bookmakers") or []:
        if not isinstance(bookmaker, Mapping):
            continue
        bookmaker_name = str(bookmaker.get("title") or bookmaker.get("key") or "unknown")
        for market_obj in bookmaker.get("markets") or []:
            if not isinstance(market_obj, Mapping):
                continue
            market_key = str(market_obj.get("key") or "")
            if market_key not in ALLOWED_MARKETS:
                continue
            if valid_markets is not None and market_key not in valid_markets:
                continue
            market = market_key
            for outcome in market_obj.get("outcomes") or []:
                if not isinstance(outcome, Mapping):
                    continue
                side = str(outcome.get("name") or "").title()
                name = str(outcome.get("description") or "").strip()
                if bookmaker_name.lower() != "fanduel" and str(bookmaker.get("key") or "").lower() != "fanduel":
                    continue
                point = _finite_number(outcome.get("point"))
                if point is None or point < 0:
                    continue
                price = _finite_number(outcome.get("price"))
                if side not in ("Over", "Under") or not name or not _american_to_decimal(price):
                    continue
                grouped[(name, market, point)][side].append({
                    "book": bookmaker_name,
                    "price": int(price) if price.is_integer() else price,
                    "decimal": _american_to_decimal(price),
                })
    return grouped


def _event_matches_game(
    event: Mapping[str, Any],
    game: Mapping[str, Any],
    target_date: Optional[date] = None,
) -> bool:
    _, home_abbrev, home_name = _team_info(game.get("homeTeam"))
    _, away_abbrev, away_name = _team_info(game.get("awayTeam"))
    event_home = _clean_team(event.get("home_team") or "")
    event_away = _clean_team(event.get("away_team") or "")
    if not event_home or not event_away:
        return False
    def matches(event_name: str, abbrev: str, full_name: str) -> bool:
        return event_name in {_clean_team(abbrev), _clean_team(full_name)}
    if not matches(event_home, home_abbrev, home_name):
        return False
    if not matches(event_away, away_abbrev, away_name):
        return False
    event_start = _parse_utc(event.get("commence_time"))
    game_start = _parse_utc(game.get("startTimeUTC") or game.get("startTimeUtc"))
    if event_start and game_start and abs((event_start - game_start).total_seconds()) > 6 * 3600:
        return False
    event_et_day = event_start.astimezone(EASTERN).date() if event_start else None
    expected_day = target_date or _official_et_date(game)
    if expected_day and event_et_day != expected_day:
        return False
    if event_start and game_start:
        # Official start-time proximity and exact home/away pairing are more
        # reliable than converting all venue dates through one timezone: west
        # coast games often cross UTC and Eastern calendar-day boundaries.
        return True
    if not event_start:
        return False
    return bool(event_et_day == expected_day)


def _grade(actual: Optional[float], point: Any, side: str) -> str:
    if actual is None:
        return ""
    try:
        line = float(point)
    except (TypeError, ValueError):
        return ""
    if actual == line:
        return "push"
    won = actual > line if side == "Over" else actual < line
    return "win" if won else "loss"


def _cushion_passes(market: str, cushion: float) -> bool:
    if market.removesuffix("_alternate") == "player_shots_on_goal":
        return cushion >= CUSHION_MINIMUMS["shots_strong"]
    return cushion >= CUSHION_MINIMUMS["points_strong"]


def _cushion_label(market: str, cushion: float) -> str:
    if market.removesuffix("_alternate") == "player_shots_on_goal":
        top, strong = CUSHION_MINIMUMS["shots_top"], CUSHION_MINIMUMS["shots_strong"]
    else:
        top, strong = CUSHION_MINIMUMS["points_top"], CUSHION_MINIMUMS["points_strong"]
    if cushion >= top:
        return "TOP PRIORITY"
    if cushion >= strong:
        return "STRONG LEAN"
    return ""


def _over_price_allowed(market: str, price: Any, parlay: bool = False) -> bool:
    try:
        odds = float(price)
    except (TypeError, ValueError):
        return False
    if not math.isfinite(odds) or odds == 0 or odds < -275:
        return False
    if parlay:
        return True
    floor = -200 if market.endswith("_alternate") else -210
    return odds > floor if market.endswith("_alternate") else odds >= floor


def _defense_multiplier(opponent_value: Optional[float], league_value: Optional[float]) -> float:
    if opponent_value is None or league_value is None or opponent_value < 0 or league_value <= 0:
        return 1.0
    return max(0.85, min(1.15, opponent_value / league_value))


def _team_defense_context(payload: Any, requested_teams: set[str]) -> dict[str, dict[str, float]]:
    data = payload.get("standings", []) if isinstance(payload, Mapping) else []
    rates = {}
    for_rates = {}
    for row in data if isinstance(data, list) else []:
        if not isinstance(row, Mapping):
            continue
        abbrev = _nested_default(row.get("teamAbbrev"))
        try:
            goals = float(row["goalAgainst"])
            goals_for = float(row.get("goalFor", math.nan))
            games = float(row["gamesPlayed"])
        except (KeyError, TypeError, ValueError):
            continue
        if abbrev and math.isfinite(goals) and goals >= 0 and math.isfinite(games) and games > 0:
            rates[abbrev] = goals / games
            if math.isfinite(goals_for) and goals_for >= 0:
                for_rates[abbrev] = goals_for / games
    if not rates:
        return {}
    league_rate = sum(rates.values()) / len(rates)
    return {
        team: {
            "goalsAgainstPerGame": rate,
            "league_goalsAgainstPerGame": league_rate,
            **({"goalsForPerGame": for_rates[team]} if team in for_rates else {}),
        }
        for team, rate in rates.items() if team in requested_teams
    }


class JsonCache:
    def __init__(self, directory: Path):
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)

    def key_path(self, url: str, params: Mapping[str, Any]) -> Path:
        safe_params = {key: value for key, value in params.items() if key.lower() not in ("key", "apikey", "api_key")}
        key = json.dumps([url, safe_params], sort_keys=True, default=str)
        return self.directory / f"{hashlib.sha256(key.encode()).hexdigest()}.json"

    def get(self, url: str, params: Mapping[str, Any], max_age: int) -> Optional[Any]:
        path = self.key_path(url, params)
        try:
            cached = json.loads(path.read_text(encoding="utf-8"))
            fetched = float(cached["fetched_at"])
            if datetime.now(timezone.utc).timestamp() - fetched <= max_age:
                return cached["payload"]
        except (OSError, ValueError, KeyError, TypeError):
            return None
        return None

    def put(self, url: str, params: Mapping[str, Any], payload: Any) -> None:
        path = self.key_path(url, params)
        temporary = path.with_suffix(".writing")
        try:
            temporary.write_text(json.dumps({
                "fetched_at": datetime.now(timezone.utc).timestamp(),
                "payload": payload,
            }), encoding="utf-8")
            temporary.replace(path)
        except (OSError, TypeError, ValueError):
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


class ApiClient:
    def __init__(self, cache: JsonCache, timeout: float = 15.0):
        self.cache = cache
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "nhl-player-props-research/1.0"})
        self.usage_metrics: dict[str, Optional[str]] = {
            "x-requests-remaining": None,
            "x-requests-used": None,
            "x-requests-last": None,
        }

    def get_json(
        self,
        url: str,
        params: Optional[Mapping[str, Any]] = None,
        *,
        cache_seconds: int = 900,
        fresh: bool = False,
    ) -> Any:
        params = dict(params or {})
        if not fresh:
            result = self.cache.get(url, params, cache_seconds)
            if result is not None:
                return result
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
        except requests.RequestException as exc:
            raise PipelineError(f"Network error requesting {urlparse(url).path}: {exc.__class__.__name__}") from None
        if url.startswith(ODDS_API):
            self.usage_metrics = {
                name: response.headers.get(name)
                for name in (
                    "x-requests-remaining",
                    "x-requests-used",
                    "x-requests-last",
                )
            }
        if response.status_code < 200 or response.status_code >= 300:
            raise PipelineError(f"HTTP {response.status_code} requesting {urlparse(url).path}")
        try:
            payload = response.json()
        except (ValueError, json.JSONDecodeError):
            raise PipelineError(f"Invalid JSON from {urlparse(url).path}") from None
        self.cache.put(url, params, payload)
        return payload

    def nhl(self, path: str, *, cache_seconds: int = 900, fresh: bool = False) -> Any:
        return self.get_json(f"{NHL_WEB_API}/{path.lstrip('/')}", cache_seconds=cache_seconds, fresh=fresh)

    def odds(
        self,
        path: str,
        params: Mapping[str, Any],
        *,
        cache_seconds: int = 180,
        fresh: bool = False,
    ) -> Any:
        return self.get_json(
            f"{ODDS_API}/{path.lstrip('/')}",
            params,
            cache_seconds=cache_seconds,
            fresh=fresh,
        )


@dataclass
class RunResult:
    game_count: int
    locked_games: int
    matched_events: int
    recommendations: list[dict[str, Any]]
    tickets: list[list[dict[str, Any]]]
    warnings: list[str]
    odds_api_metrics: dict[str, Optional[str]]
    lines_added: int
    graded: int
    availability_exclusions: Optional[list[dict[str, str]]] = None
    evaluated_props: Optional[list[dict[str, Any]]] = None


class NHLPropsPipeline:
    def __init__(
        self,
        root: Path,
        api: ApiClient,
        odds_api_key: Optional[str],
        *,
        minimum_sample: int = 8,
    ):
        self.root = root
        self.api = api
        self.odds_api_key = odds_api_key
        self.minimum_sample = minimum_sample
        self.warnings: list[str] = []
        self.log_path = root / "data" / "daily_props_log.csv"
        self.team_schedules: dict[tuple[str, int], Optional[list[dict[str, Any]]]] = {}
        self.availability_exclusions: dict[tuple[str, str], dict[str, str]] = {}
        self.availability_games: dict[tuple[str, str], tuple[list[dict[str, Any]], str]] = {}
        self.availability_logs: dict[tuple[int, int, int], Optional[set[str]]] = {}
        self.live_context: dict[str, Any] = {}
        self.participation_counts: dict[int, int] = {}

    def _injury_index(self) -> dict[str, set[str]]:
        """Use explicit structured statuses; absence is never medical clearance."""
        index: dict[str, set[str]] = defaultdict(set)
        for entry in self.live_context.get("players", {}).values():
            name, status = entry.get("player"), entry.get("status")
            if name and status and str(status).upper() not in {"ACTIVE", "AVAILABLE"}:
                index[_clean_team(name)].add(str(status))
        return dict(index)

    def _load_live_context(self, target: date) -> None:
        self.live_context = {}
        url = os.environ.get("NHL_CONTEXT_URL", "").strip()
        if not url:
            self._warn("Structured morning-skate context unavailable",
                       PipelineError("NHL_CONTEXT_URL unset; injury clearance, EV/PP1 and starter/GSAx cannot be inferred from NHL rosters"))
            return
        if urlparse(url).scheme != "https":
            raise PipelineError("NHL_CONTEXT_URL must use HTTPS")
        try:
            payload = self.api.get_json(url, fresh=True)
            if not isinstance(payload, Mapping) or payload.get("date") != target.isoformat():
                raise PipelineError("context must identify the selected slate date")
            updated = _parse_utc(payload.get("updated_at"))
            age = (datetime.now(timezone.utc) - updated).total_seconds() if updated else math.inf
            if not 0 <= age <= 21600:
                raise PipelineError("context timestamp missing, future, or older than six hours")
            if not all(isinstance(payload.get(key), dict) for key in ("players", "teams", "games")):
                raise PipelineError("context requires players, teams and games objects")
            if not all(isinstance(row, Mapping) for key in ("players", "teams", "games")
                       for row in payload[key].values()):
                raise PipelineError("context contains malformed rows")
            self.live_context = dict(payload)
        except PipelineError as exc:
            self._warn("Structured morning-skate context unavailable; affected props PASS", exc)

    def _recent_team_games(
        self, team: str, target: date, game: Mapping[str, Any],
    ) -> tuple[list[dict[str, Any]], str]:
        key = (team, str(game.get("id") or game.get("gameId") or ""))
        if key in self.availability_games:
            return self.availability_games[key]
        cutoff = _parse_utc(game.get("startTimeUTC") or game.get("startTimeUtc"))
        cutoff = min(cutoff, datetime.now(timezone.utc)) if cutoff else None
        if cutoff is None:
            return [], "current game start time unavailable"
        season = _season_for_date(target)
        games: dict[str, dict[str, Any]] = {}
        try:
            for current_season in (season, season - 10001):
                payload = self.api.nhl(f"club-schedule-season/{team}/{current_season}", fresh=True)
                if not isinstance(payload, Mapping) or not isinstance(payload.get("games"), list):
                    raise PipelineError("team schedule has no games list")
                for past in payload["games"]:
                    if not isinstance(past, dict):
                        raise PipelineError("team schedule contains a malformed game")
                    state = str(past.get("gameState") or "").upper()
                    if not state:
                        raise PipelineError("team schedule contains a game without a state")
                    if str(past.get("gameScheduleState") or "").upper() in {
                        "PPD", "POSTPONED", "CNCL", "CANCELLED", "CANCELED",
                    }:
                        continue
                    if state not in {"FINAL", "OFF"}:
                        continue
                    game_id = str(past.get("id") or past.get("gameId") or "")
                    if not re.fullmatch(r"\d{10}", game_id):
                        raise PipelineError("completed team game has invalid ID")
                    if _game_type(game_id) not in (2, 3):
                        continue
                    if team not in (_team_info(past.get("homeTeam"))[1], _team_info(past.get("awayTeam"))[1]):
                        raise PipelineError("completed game does not identify the team")
                    game_date = _schedule_date(past)
                    start = _parse_utc(past.get("startTimeUTC") or past.get("startTimeUtc"))
                    if start is None:
                        raise PipelineError("completed game has no valid start time")
                    if game_date > target or start >= cutoff:
                        continue
                    games[game_id] = past
                if len(games) >= 3:
                    break
            ordered = sorted(
                games.values(),
                key=lambda g: (_schedule_date(g), _parse_utc(g.get("startTimeUTC") or g.get("startTimeUtc"))
                               or datetime.min.replace(tzinfo=timezone.utc), str(g.get("id") or g.get("gameId"))),
                reverse=True,
            )
            if len(ordered) < 3:
                raise PipelineError("fewer than three completed team games available")
            result = (ordered[:3], "")
        except PipelineError as exc:
            self._warn(f"Recent participation unavailable for {team}", exc)
            result = ([], str(exc))
        self.availability_games[key] = result
        return result

    def _participation_reason(
        self, player_id: int, team: str, target: date, game: Mapping[str, Any],
    ) -> str:
        games, error = self._recent_team_games(team, target, game)
        if error:
            return f"participation unverified: {error}"
        played: set[str] = set()
        for season, game_type in {
            (int(str(g.get("id") or g.get("gameId"))[:4]) * 10001 + 1,
             _game_type(g.get("id") or g.get("gameId")))
            for g in games
        }:
            key = (player_id, season, game_type)
            if key not in self.availability_logs:
                try:
                    payload = self.api.nhl(f"player/{player_id}/game-log/{season}/{game_type}", fresh=True)
                    if not isinstance(payload, Mapping) or not isinstance(payload.get("gameLog"), list):
                        raise PipelineError("player game log has no gameLog list")
                    ids = set()
                    for row in payload["gameLog"]:
                        if not isinstance(row, Mapping) or not (row.get("gameId") or row.get("id")):
                            raise PipelineError("player game log contains an invalid game ID")
                        toi = _toi_minutes(row)
                        if toi is not None and toi > 0:
                            ids.add(str(row.get("gameId") or row.get("id")))
                    self.availability_logs[key] = ids
                except PipelineError as exc:
                    self._warn(f"Recent participation unavailable for player {player_id}", exc)
                    self.availability_logs[key] = None
            ids = self.availability_logs[key]
            if ids is None:
                return "participation unverified: NHL player game log unavailable or malformed"
            played.update(ids)
        recent_ids = [str(g.get("id") or g.get("gameId")) for g in games]
        last_three = sum(game_id in played for game_id in recent_ids[:3])
        self.participation_counts[player_id] = last_three
        if last_three < 1:
            return f"inactive: {last_three}/3 team games skated"
        return ""

    def _eligible_rosters(
        self, target: date, game: Mapping[str, Any], event: Mapping[str, Any],
        rosters: Mapping[str, dict[str, dict[str, Any]]],
        injuries: Optional[dict[str, set[str]]],
    ) -> dict[str, dict[str, dict[str, Any]]]:
        teams = [_team_info(game.get(side))[1] for side in ("homeTeam", "awayTeam")]
        eligible: dict[str, dict[str, dict[str, Any]]] = {team: {} for team in teams}
        names = {name for name, _, _ in _parse_odds_outcomes(event)}
        for name in sorted(names):
            normalized = _clean_team(name)
            matches = [(team, rosters.get(team, {}).get(normalized)) for team in teams]
            matches = [(team, player) for team, player in matches if player is not None]
            team, player = matches[0] if len(matches) == 1 else ("unknown", None)
            if injuries is None:
                reason = "injury status unverified: structured feed unavailable or malformed"
            elif normalized in injuries:
                reason = "injury status: " + ", ".join(sorted(injuries[normalized]))
            elif player is None:
                reason = "availability unverified: player not uniquely matched to an NHL roster"
            else:
                player_id = _as_int(player.get("id") or player.get("playerId"))
                evidence = self.live_context.get("players", {}).get(str(player_id), {})
                if str(evidence.get("status") or "").upper() not in {"ACTIVE", "AVAILABLE"}:
                    reason = "injury status unverified or not active"
                else:
                    reason = self._participation_reason(player_id, team, target, game) if player_id is not None else "player ID unavailable"
            if reason:
                key = (str(game.get("id") or game.get("gameId") or ""), normalized)
                self.availability_exclusions[key] = {"player": name, "team": team, "reason": reason}
            else:
                eligible[team][normalized] = player
        return eligible

    def _warn(self, context: str, error: Exception) -> None:
        message = f"{context}: {error}"
        if message not in self.warnings:
            self.warnings.append(message)

    def get_schedule(self, target: date) -> list[dict[str, Any]]:
        payload = self.api.nhl(f"schedule/{target.isoformat()}", fresh=True)
        if not isinstance(payload, Mapping) or not any(
            isinstance(payload.get(key), list) for key in ("gameWeek", "games")
        ):
            raise PipelineError("Official NHL schedule has no gameWeek or games list")
        games = _extract_games(payload if isinstance(payload, Mapping) else {})
        return [
            game for game in games
            if _official_et_date(game) == target
        ]

    def next_slate_date(
        self,
        reference: date,
        horizon_days: int = 400,
    ) -> tuple[date, list[dict[str, Any]]]:
        """Find the nearest scheduled Eastern-date slate, searching weekly up to 400 days."""
        offset = 0
        while offset <= horizon_days:
            candidate = reference + timedelta(days=offset)
            try:
                payload = self.api.nhl(f"schedule/{candidate.isoformat()}")
            except PipelineError as exc:
                raise PipelineError(
                    f"Official NHL schedule unavailable during next-slate search: {exc}"
                ) from None
            games = _extract_games(payload if isinstance(payload, Mapping) else {})
            upcoming_by_date: dict[date, list[dict[str, Any]]] = defaultdict(list)
            for game in games:
                game_date = _official_et_date(game)
                if game_date and reference <= game_date <= reference + timedelta(days=horizon_days):
                    upcoming_by_date[game_date].append(game)
            if upcoming_by_date:
                selected = min(upcoming_by_date)
                return selected, upcoming_by_date[selected]
            offset += 6
        raise PipelineError(
            f"No official NHL games found within the {horizon_days}-day next-slate search."
        )

    def _get_roster(self, team_abbrev: str) -> list[dict[str, Any]]:
        payload = self.api.nhl(f"roster/{team_abbrev}/current", fresh=True)
        players: list[dict[str, Any]] = []
        if isinstance(payload, list):
            players = [p for p in payload if isinstance(p, dict)]
        elif isinstance(payload, Mapping):
            for position in ("forwards", "defensemen", "goalies"):
                players.extend(p for p in payload.get(position, []) or [] if isinstance(p, dict))
            if not players:
                players.extend(p for p in payload.get("roster", []) or [] if isinstance(p, dict))
        return players

    def _get_player_logs(self, player_id: int, target: date, game_type: int) -> list[dict[str, Any]]:
        season = _season_for_date(target)
        payload = self.api.nhl(
            f"player/{player_id}/game-log/{season}/{game_type}",
            fresh=True,
        )
        logs = payload.get("gameLog", []) if isinstance(payload, Mapping) else []
        if not isinstance(logs, list):
            return []
        eligible = []
        for row in logs:
            if not isinstance(row, dict):
                raise PipelineError(f"Player {player_id} game log contains a malformed row")
            log_date = str(row.get("gameDate") or "")[:10]
            try:
                parsed_date = date.fromisoformat(log_date)
            except ValueError:
                raise PipelineError(f"Player {player_id} game log contains an invalid gameDate") from None
            if parsed_date < target:
                eligible.append(row)
        eligible.sort(key=lambda row: str(row.get("gameDate") or ""), reverse=True)
        return eligible[:82]

    def _event_list(self, target: date) -> list[dict[str, Any]]:
        if not self.odds_api_key:
            return []
        params = {
            "apiKey": self.odds_api_key,
            "dateFormat": "iso",
        }
        payload = self.api.odds(
            "sports/icehockey_nhl/events", params, cache_seconds=180, fresh=True,
        )
        return [event for event in payload if isinstance(event, dict)] if isinstance(payload, list) else []

    def _event_odds(self, event_id: str) -> dict[str, Any]:
        assert self.odds_api_key
        params = {
            "apiKey": self.odds_api_key,
            "regions": "us",
            "bookmakers": "fanduel",
            "markets": ",".join(sorted(ALLOWED_MARKETS)),
            "oddsFormat": "american",
            "dateFormat": "iso",
        }
        payload = self.api.odds(
            f"sports/icehockey_nhl/events/{event_id}/odds",
            params,
            cache_seconds=180,
            fresh=True,
        )
        if not isinstance(payload, Mapping):
            raise PipelineError(f"Unexpected odds response for event {event_id}")
        return dict(payload)

    def _get_team_context(self, team_abbrevs: set[str]) -> dict[str, dict[str, float]]:
        try:
            payload = self.api.nhl("standings/now", cache_seconds=21600)
        except PipelineError as exc:
            self._warn("NHL team defensive rates unavailable; neutral factor used", exc)
            return {}
        result = _team_defense_context(payload, team_abbrevs)
        missing = team_abbrevs - result.keys()
        if missing:
            self._warn(
                "NHL team defensive rates unavailable; neutral factor used",
                PipelineError(f"no usable standings rows for {', '.join(sorted(missing))}"),
            )
        return result

    def _team_schedule(self, team: str, target: date) -> Optional[list[dict[str, Any]]]:
        key = (team, _season_for_date(target))
        if key not in self.team_schedules:
            try:
                payload = self.api.nhl(f"club-schedule-season/{team}/{key[1]}", cache_seconds=3600)
                if not isinstance(payload, Mapping) or not isinstance(payload.get("games"), list):
                    raise PipelineError("team season schedule has no games list")
                games = []
                skipped = 0
                for game in payload["games"]:
                    if (not isinstance(game, dict)
                            or not (game.get("id") or game.get("gameId"))
                            or not isinstance(game.get("homeTeam"), Mapping)
                            or not isinstance(game.get("awayTeam"), Mapping)
                            or team not in (_team_info(game.get("homeTeam"))[1], _team_info(game.get("awayTeam"))[1])):
                        skipped += 1
                        continue
                    try:
                        _schedule_date(game)
                    except PipelineError:
                        skipped += 1
                        continue
                    games.append(game)
                if skipped:
                    self._warn(f"B2B schedule for {team} has skipped rows",
                               PipelineError(f"{skipped} malformed or undated games"))
                if not games:
                    raise PipelineError("team season schedule is empty or malformed")
                self.team_schedules[key] = games
            except PipelineError as exc:
                self._warn(f"B2B schedule unavailable for {team}", exc)
                self.team_schedules[key] = None
        return self.team_schedules[key]

    @staticmethod
    def _b2b_game_ids(games: list[dict[str, Any]]) -> set[str]:
        active = [
            game for game in games
            if not any(
                str(game.get(field) or "").upper() in {"PPD", "POSTPONED", "CNCL", "CANCELLED", "CANCELED"}
                for field in ("gameState", "gameScheduleState")
            )
        ]
        days = {_schedule_date(game) for game in active}
        return {
            str(game.get("id") or game.get("gameId"))
            for game in active if _schedule_date(game) - timedelta(days=1) in days
        }

    def _b2b_context(
        self, team: str, target: date, game: Mapping[str, Any], logs: list[dict[str, Any]],
    ) -> tuple[bool, Optional[float], int, Optional[float], int]:
        games = self._team_schedule(team, target)
        game_id = str(game.get("id") or game.get("gameId") or "")
        matching = next((g for g in games or [] if str(g.get("id") or g.get("gameId")) == game_id), None)
        if matching is None:
            self._warn(f"B2B status unavailable for {team}; assuming non-B2B",
                       PipelineError("current game missing from team schedule"))
            return False, None, 0, None, 0
        try:
            current_date = _schedule_date(game)
            if _schedule_date(matching) != current_date:
                raise PipelineError("current game date differs from team schedule")
        except PipelineError as exc:
            self._warn(f"B2B status unavailable for {team}; assuming non-B2B", exc)
            return False, None, 0, None, 0
        b2b_ids = self._b2b_game_ids(games)
        if game_id not in b2b_ids:
            return False, None, 0, None, 0

        scores = []
        for past in games:
            past_id = str(past.get("id") or past.get("gameId"))
            if (past_id not in b2b_ids or _schedule_date(past) >= current_date
                    or _game_type(past_id) != _game_type(game_id)
                    or str(past.get("gameState") or "").upper() not in {"FINAL", "OFF"}):
                continue
            side = past["homeTeam"] if _team_info(past["homeTeam"])[1] == team else past["awayTeam"]
            score = _as_int(side.get("score"))
            if score is None or score < 0:
                self._warn(f"B2B scoring split unavailable for {team}",
                           PipelineError("completed game has no valid score"))
                return True, None, 0, None, 0
            scores.append(score)

        team_rate = sum(scores) / len(scores) if scores else None
        player_values = []
        ids_by_team = {team: b2b_ids}
        games_by_team = {team: {str(g.get("id") or g.get("gameId")) for g in games}}
        for log in logs:
            try:
                if _schedule_date(log) >= current_date:
                    continue
            except PipelineError as exc:
                self._warn(f"Player B2B split unavailable for {team}", exc)
                return True, team_rate, len(scores), None, 0
            log_id = str(log.get("gameId") or log.get("id") or "")
            log_team = str(log.get("teamAbbrev") or team)
            if log_team not in ids_by_team:
                other_games = self._team_schedule(log_team, target)
                if other_games is None:
                    return True, team_rate, len(scores), None, 0
                ids_by_team[log_team] = self._b2b_game_ids(other_games)
                games_by_team[log_team] = {str(g.get("id") or g.get("gameId")) for g in other_games}
            if not log_id or log_id not in games_by_team[log_team]:
                self._warn(f"Player B2B split unavailable for {team}",
                           PipelineError("player game missing from team schedule"))
                return True, team_rate, len(scores), None, 0
            if log_id in ids_by_team[log_team]:
                points = _stat_value(log, "points")
                if points is None or not math.isfinite(points) or points < 0:
                    self._warn(f"Player B2B split unavailable for {team}",
                               PipelineError("B2B game has no valid points"))
                    return True, team_rate, len(scores), None, 0
                player_values.append(points)
        player_rate = sum(player_values) / len(player_values) if player_values else None
        return True, team_rate, len(scores), player_rate, len(player_values)

    @staticmethod
    def _roster_index(roster: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for player in roster:
            if _player_name(player) and _as_int(player.get("id") or player.get("playerId")) is not None:
                grouped[_clean_team(_player_name(player))].append(player)
        return {name: players[0] for name, players in grouped.items() if len(players) == 1}

    def _make_rows(
        self,
        target: date,
        game: Mapping[str, Any],
        event: Mapping[str, Any],
        roster_by_team: Mapping[str, dict[str, dict[str, Any]]],
        logs_by_player: dict[int, list[dict[str, Any]]],
        team_context: Mapping[str, Mapping[str, float]],
    ) -> list[dict[str, Any]]:
        game_id = str(game.get("id") or game.get("gameId") or "")
        _, home_abbrev, _ = _team_info(game.get("homeTeam"))
        _, away_abbrev, _ = _team_info(game.get("awayTeam"))
        home_players = roster_by_team.get(home_abbrev, {})
        away_players = roster_by_team.get(away_abbrev, {})
        grouped = _parse_odds_outcomes(event)
        rows = []
        b2b_by_player: dict[int, tuple[bool, Optional[float], int, Optional[float], int]] = {}
        for (outcome_name, market, point), sides in grouped.items():
            canonical_market = market.removesuffix("_alternate")
            player = home_players.get(_clean_team(outcome_name)) or away_players.get(_clean_team(outcome_name))
            if player is None:
                # Do not fuzzy-match names: ambiguous identity could attach a
                # market to the wrong skater.
                continue
            player_id = _as_int(player.get("id") or player.get("playerId"))
            if player_id is None:
                continue
            team_abbrev = home_abbrev if player in home_players.values() else away_abbrev
            opponent = away_abbrev if team_abbrev == home_abbrev else home_abbrev
            logs = logs_by_player.get(player_id)
            if logs is None:
                try:
                    logs = self._get_player_logs(player_id, target, _game_type(game_id))
                except PipelineError as exc:
                    self._warn(f"Player log unavailable for {player_id}", exc)
                    logs = []
                logs_by_player[player_id] = logs
            recent_dates = [str(log.get("gameDate") or "")[:10] for log in logs]
            valid_recent = [
                log for log in logs
                if _stat_value(log, MARKETS[canonical_market]) is not None
                and log.get("gameDate")
                and 0 <= (target - date.fromisoformat(str(log["gameDate"])[:10])).days <= 365
            ]
            if not recent_dates or not recent_dates[0]:
                continue
            try:
                last_played = date.fromisoformat(recent_dates[0])
            except ValueError:
                continue
            if (target - last_played).days > 14:
                # Keep the quote in the archive, but it cannot be selected.
                stale_participation = True
            else:
                stale_participation = False
            values = [_stat_value(log, MARKETS[canonical_market]) for log in valid_recent]
            values = [value for value in values if value is not None]
            if len(values) < self.minimum_sample:
                continue
            recent_values = values[:7]
            season_average = sum(values) / len(values)
            recent_average = sum(recent_values) / len(recent_values)
            projection = 0.60 * season_average + 0.40 * recent_average
            toi_values = [_toi_minutes(log) for log in valid_recent]
            toi_values = [value for value in toi_values if value is not None]
            season_average_toi = sum(toi_values) / len(toi_values) if toi_values else None
            recent_toi_values = [_toi_minutes(log) for log in valid_recent[:7]]
            recent_toi_values = [value for value in recent_toi_values if value is not None]
            average_toi = (
                sum(recent_toi_values) / len(recent_toi_values)
                if recent_toi_values else None
            )
            position = _position_group(player.get("positionCode"))
            defense_field = (
                "shotsAgainstPerGame"
                if canonical_market == "player_shots_on_goal"
                else "goalsAgainstPerGame"
            )
            opponent_stats = team_context.get(opponent, {})
            defense_factor = _defense_multiplier(
                opponent_stats.get(defense_field),
                opponent_stats.get(f"league_{defense_field}"),
            )
            home_away = "home" if team_abbrev == home_abbrev else "away"
            # Moneylines/totals are not fetched; proxy = average of the team's
            # goals for and the opponent's goals against per game.
            team_goals_for = team_context.get(team_abbrev, {}).get("goalsForPerGame")
            opp_goals_against = opponent_stats.get("goalsAgainstPerGame")
            team_proj_goals = (
                (team_goals_for + opp_goals_against) / 2
                if team_goals_for is not None and opp_goals_against is not None
                else None
            )
            if player_id not in b2b_by_player:
                b2b_by_player[player_id] = self._b2b_context(team_abbrev, target, game, logs)
            is_b2b, team_b2b_rate, team_b2b_games, player_b2b_rate, player_b2b_games = b2b_by_player[player_id]
            if is_b2b:
                if team_proj_goals is not None and team_b2b_rate is not None:
                    weight = team_b2b_games / (team_b2b_games + B2B_PRIOR_GAMES)
                    team_proj_goals = (1 - weight) * team_proj_goals + weight * team_b2b_rate
                    if home_away == "away":
                        team_proj_goals -= ROAD_B2B_GOALS_TRIM
                else:
                    team_proj_goals = None
            season_points = [_stat_value(log, "points") for log in logs]
            b2b_toi_values = [_toi_minutes(log) for log in logs]
            b2b_season_toi = (
                sum(value for value in b2b_toi_values if value is not None) / len(b2b_toi_values)
                if b2b_toi_values and all(
                    value is not None and math.isfinite(value) and value >= 0
                    for value in b2b_toi_values
                ) else None
            )
            season_points_rate = (
                sum(value for value in season_points if value is not None) / len(season_points)
                if season_points and all(
                    value is not None and math.isfinite(value) and value >= 0
                    for value in season_points
                ) else None
            )
            adjusted_projection = projection * defense_factor * HOME_AWAY_MULTIPLIER[home_away]
            for side in ("Over",):
                prices = sides[side]
                other_prices = sides["Under"]
                if not prices:
                    continue
                market_prob: Optional[float] = None
                if other_prices:
                    median_implied = sorted(_implied_probability(p["price"]) for p in prices)
                    other_implied = sorted(_implied_probability(p["price"]) for p in other_prices)
                    median_side = median_implied[len(median_implied) // 2]
                    median_other = other_implied[len(other_implied) // 2]
                    if median_side is not None and median_other is not None:
                        market_prob = median_side / (median_side + median_other)
                model_prob, sample = _empirical_probability(values, point, side)
                best = max(prices, key=lambda p: p["decimal"])
                cushion = adjusted_projection - point
                edge = cushion / point if point > 0 else 0.0
                canonical_market = market.removesuffix("_alternate")
                minimum_cushion = (
                    CUSHION_MINIMUMS["shots_strong"]
                    if canonical_market == "player_shots_on_goal"
                    else CUSHION_MINIMUMS["points_strong"]
                )
                gate_reasons = []
                if is_b2b:
                    if team_proj_goals is None or team_proj_goals < MIN_TEAM_PROJ_GOALS:
                        gate_reasons.append(
                            f"B2B adjusted team projected goals unavailable or below {MIN_TEAM_PROJ_GOALS:.2f}"
                        )
                    if season_points_rate is None or season_points_rate < MIN_B2B_SEASON_POINTS_PER_GAME:
                        gate_reasons.append(
                            f"B2B requires season points/game >= {MIN_B2B_SEASON_POINTS_PER_GAME:.2f}"
                        )
                    if b2b_season_toi is None or b2b_season_toi < MIN_B2B_TOI:
                        gate_reasons.append(f"B2B requires season TOI >= {MIN_B2B_TOI:.2f} min/game")
                    if player_b2b_rate is None or player_b2b_rate < MIN_B2B_POINTS_PER_GAME:
                        gate_reasons.append(
                            f"B2B player points/game unavailable or below {MIN_B2B_POINTS_PER_GAME:.2f}"
                        )
                if stale_participation:
                    gate_reasons.append("no appearance in last 14 days")
                if not _cushion_passes(market, cushion):
                    gate_reasons.append(f"projection cushion below {minimum_cushion:g}")
                minimum_projection = MIN_PROJECTIONS.get(canonical_market)
                if minimum_projection is not None and adjusted_projection < minimum_projection:
                    gate_reasons.append(f"projection below {minimum_projection:g}")
                if (
                    canonical_market == "player_shots_on_goal"
                    and point < MIN_PROJECTIONS["player_shots_on_goal"]
                ):
                    gate_reasons.append("offered SOG line below 2.5")
                minimum_season_average = (
                    MIN_SEASON_AVERAGES.get(canonical_market)
                    if canonical_market == "player_assists" else None
                )
                if (
                    minimum_season_average is not None
                    and season_average < minimum_season_average
                ):
                    gate_reasons.append(f"season average below {minimum_season_average:g}")
                label = _cushion_label(market, cushion)
                if not label:
                    gate_reasons.append(f"projection cushion below {minimum_cushion:g}")
                if edge <= 0:
                    gate_reasons.append("no positive raw projection edge")
                rows.append({
                    "date": target.isoformat(),
                    "game_id": game_id,
                    "event_id": str(event.get("id") or ""),
                    "player_id": str(player_id),
                    "player": _player_name(player),
                    "team": team_abbrev,
                    "opponent": opponent,
                    "away_team": away_abbrev,
                    "home_team": home_abbrev,
                    "puck_drop": str(game.get("startTimeUTC") or game.get("startTimeUtc") or ""),
                    "puck_drop_et": _eastern_display(
                        game.get("startTimeUTC") or game.get("startTimeUtc")
                    ),
                    "odds_retrieved_at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
                    "odds_source": "live Odds API response; cache bypassed",
                    "market": market,
                    "point": point,
                    "side": side,
                    "sportsbook": best["book"],
                    "american_odds": best["price"],
                    "decimal_odds": round(best["decimal"], 4),
                    "model_projection": round(adjusted_projection, 3),
                    "season_average": round(season_average, 3),
                    "recent_average": round(recent_average, 3),
                    "average_toi_minutes": round(season_average_toi, 2) if season_average_toi is not None else "",
                    "recent_toi_minutes": round(average_toi, 2) if average_toi is not None else "",
                    "position_group": position,
                    "game_environment": (
                        team_context[team_abbrev]["goalsAgainstPerGame"]
                        + team_context[opponent]["goalsAgainstPerGame"]
                        - 2 * team_context[opponent]["league_goalsAgainstPerGame"]
                        if team_abbrev in team_context and opponent in team_context
                        and all(key in team_context[opponent] for key in
                                ("goalsAgainstPerGame", "league_goalsAgainstPerGame"))
                        and "goalsAgainstPerGame" in team_context[team_abbrev]
                        else None
                    ),
                    "team_proj_goals": round(team_proj_goals, 2) if team_proj_goals is not None else "",
                    "is_b2b": is_b2b if is_b2b is not None else "",
                    "team_b2b_games": team_b2b_games if is_b2b else "",
                    "team_b2b_goals_per_game": round(team_b2b_rate, 3) if team_b2b_rate is not None else "",
                    "player_b2b_games": player_b2b_games if is_b2b else "",
                    "player_b2b_points_per_game": round(player_b2b_rate, 3) if player_b2b_rate is not None else "",
                    "pp_toi_per_game_minutes": "",
                    "pp_toi_raw": "",
                    "cushion": round(cushion, 3),
                    "model_probability": round(model_prob, 4),
                    "market_probability": round(market_prob, 4) if market_prob is not None else "",
                    "edge": round(edge, 4),
                    "recommendation": label if not gate_reasons else "gated",
                    "gate_reason": "; ".join(gate_reasons),
                    "availability_status": "",
                    "pp1_status": "",
                    "sample_games": sample,
                    "actual": "",
                    "grade": "",
                    "graded_at": "",
                    "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                })
        for row in rows:
            self._discipline(row, logs_by_player.get(int(row["player_id"]), []),
                             roster_by_team, logs_by_player, game, team_context)
        return rows

    def _discipline(
        self, row: dict[str, Any], logs: list[dict[str, Any]],
        rosters: Mapping[str, dict[str, dict[str, Any]]],
        logs_by_player: Mapping[int, list[dict[str, Any]]],
        game: Mapping[str, Any], team_context: Mapping[str, Mapping[str, float]],
    ) -> None:
        market = row["market"].removesuffix("_alternate")
        stat = MARKETS[market]
        values = [_stat_value(log, stat) for log in logs[:10]]
        hits = sum(value > row["point"] for value in values if value is not None)
        l10 = hits / 10 if len(values) == 10 and all(v is not None for v in values) else None
        season = [_stat_value(log, stat) for log in logs]
        season_hit = (sum(v > row["point"] for v in season if v is not None) / len(season)
                      if season and all(v is not None for v in season) else None)
        row.update(l10_hit_rate=l10, l10_hits=hits, season_hit_rate=season_hit)
        evidence = self.live_context.get("players", {}).get(row["player_id"], {})
        status = str(evidence.get("status") or "").upper()
        roster_player = rosters.get(row["team"], {}).get(_clean_team(row["player"]), {})
        official_status = str(roster_player.get("injuryStatus") or roster_player.get("status") or "").upper()
        reasons = []
        exclusion = self.availability_exclusions.get((row["game_id"], _clean_team(row["player"])))
        if exclusion:
            reasons.append(exclusion["reason"])
        if official_status and official_status not in {"ACTIVE", "AVAILABLE"}:
            reasons.append(f"official status {official_status}")
        if status not in {"ACTIVE", "AVAILABLE"}:
            reasons.append(f"injury status {status or 'unverified'}")
        count = self.participation_counts.get(int(row["player_id"]))
        if count is None or count < 1:
            reasons.append(f"active skating unverified ({count or 0}/3 L3)")
        toi_values = [_toi_minutes(log) for log in logs[:10]]
        toi = (sum(v for v in toi_values if v is not None) / len(toi_values)
               if toi_values and all(v is not None for v in toi_values) else None)
        floor = MIN_POINT_TOI if market == "player_points" else 16.5
        if toi is None or toi < floor:
            reasons.append(f"TOI below {int(floor):02d}:{int(floor % 1 * 60):02d} or unverified")
        if evidence.get("top6_ev") is not True or evidence.get("pp1") is not True:
            reasons.append("Top-6 EV + PP1 unverified")
        goalie = self.live_context.get("games", {}).get(row["game_id"], {}).get(
            f"{'away' if row['team'] == row['home_team'] else 'home'}_goalie", {})
        if not isinstance(goalie, Mapping):
            goalie = {}
        sv = _finite_number(goalie.get("save_pct"))
        gsax_rank = _rank(goalie.get("gsax_rank"))
        gsax = _finite_number(goalie.get("gsax_per_60"))
        if (goalie.get("status") not in {"confirmed", "expected"}
                or goalie.get("official_stats_verified") is not True
                or sv is None or not 0 <= sv <= 1):
            reasons.append("opposing starter/SV% unverified")
        elif sv >= .920:
            reasons.append(f"elite opposing goalie ({sv:.3f} SV%)")
        if gsax is None or gsax_rank is None or gsax_rank < 1:
            reasons.append("opposing goalie GSAx/60 rank unverified")
        elif gsax_rank <= 10:
            reasons.append("opposing goalie top-10 GSAx/60")
        home = team_context.get(row["home_team"], {})
        away = team_context.get(row["away_team"], {})
        rates = [home.get("goalsForPerGame"), away.get("goalsAgainstPerGame"),
                 away.get("goalsForPerGame"), home.get("goalsAgainstPerGame")]
        total = sum(rates) / 2 if all(_finite_number(v) is not None for v in rates) else None
        row["projected_total"] = total
        if total is None or total < 5.65:
            reasons.append("projected total below 5.65 or unverified")
        if market == "player_points" and row["point"] == .5:
            if l10 is None or l10 < .7:
                reasons.append(f"points L10 {hits}/10 below 7/10 or incomplete")
            if season_hit is None or season_hit < .65:
                reasons.append("season points hit rate below 65% or unverified")
        if market == "player_shots_on_goal":
            shots = [_stat_value(log, "shots") for log in logs[:10]]
            shot_rate = sum(shots) / 10 if len(shots) == 10 and all(v is not None for v in shots) else None
            shot60 = (sum(shots) * 60 / sum(toi_values)
                      if shot_rate is not None and toi is not None and toi > 0 else None)
            team_rates = {}
            for teammate in rosters.get(row["team"], {}).values():
                pid = _as_int(teammate.get("id") or teammate.get("playerId"))
                sample = logs_by_player.get(pid, [])[:10]
                numbers = [_stat_value(log, "shots") for log in sample]
                if len(numbers) == 10 and all(v is not None for v in numbers):
                    team_rates[pid] = sum(numbers) / 10
            complete_team = all(
                _as_int(p.get("id") or p.get("playerId")) in team_rates
                for p in rosters.get(row["team"], {}).values()
                if _position_group(p.get("positionCode")) is not None
            )
            shot_rank = (1 + sum(rate > shot_rate for rate in team_rates.values())
                         if shot_rate is not None and complete_team else None)
            icf_rank = _rank(evidence.get("icf60_team_rank"))
            primary = (shot_rank is not None and shot_rank <= 2) or (icf_rank is not None and icf_rank <= 2)
            row.update(sog_per_game=shot_rate, sog_per_60=shot60, team_shot_rank=shot_rank)
            if not primary or shot_rate is None or shot_rate < 3.2 or shot60 is None or shot60 < 9.5:
                volume = f"{shot_rate:.1f}" if shot_rate is not None else "?"
                per60 = f"{shot60:.1f}" if shot60 is not None else "?"
                rank = str(shot_rank) if shot_rank is not None else "?"
                reasons.insert(0, f"Pass-first/low volume ({volume} SOG/g, {per60} SOG/60, #{rank} on team); below 3.2/9.5 or Top-2 unverified")
                row["block_code"] = "BLOCKED_PASS_FIRST_OR_LOW_VOLUME"
            defense = self.live_context.get("teams", {}).get(row["opponent"], {})
            allowed = _finite_number(defense.get("shots_against_per_game"))
            defense_rank = _rank(defense.get("shot_suppression_rank"))
            if allowed is None or allowed < 0 or defense_rank is None or defense_rank > 32:
                reasons.append("opponent shot suppression unverified")
            elif allowed <= 25.5 and defense_rank <= 5:
                reasons.insert(0, "Shot suppression: top-5 defense allows <=25.5 SOG/g")
                row["block_code"] = "BLOCKED_SHOT_SUPPRESSION"
            if row["point"] not in (1.5, 2.5, 3.5, 4.5):
                reasons.append("unsupported SOG line")
        odds = row["american_odds"]
        parlay_only = (row["market"].endswith("_alternate") and odds <= -200) or odds < -210
        if odds < -275:
            reasons.insert(0, "odds worse than -275")
        if market == "player_points" and row["point"] == .5 and odds < -210:
            if odds > -215 or l10 is None or l10 < .8:
                reasons.append("heavy-favorite points require -215..-275 and >=8/10 L10")
        previous = str(row.get("gate_reason") or "")
        if previous:
            reasons.append(previous)
        row["gate_reason"] = "; ".join(reasons)
        row["decision"] = "PASS" if reasons else "PLAY"
        row["tier"] = "PASS" if reasons else ("PARLAY_ONLY" if parlay_only else row["recommendation"])
        row["recommendation"] = "gated" if reasons else row["tier"]
        row["availability_status"] = status or "unverified"
        row["pp1_status"] = "PP1" if evidence.get("pp1") is True else "unverified"
        if reasons:
            row["reason"] = "Blocked: " + reasons[0]
        else:
            minutes, seconds = divmod(round(toi * 60), 60)
            row["reason"] = (f"Active ({count}/3 L3, {minutes}:{seconds:02d} TOI, PP1) vs "
                             f"{row['opponent']} ({sv:.3f} SV%) / Play: {hits}/10 L10, {row['edge']:+.1%} edge.")
        if row.get("is_b2b") is True:
            row["reason"] += " B2B caution."
        row["reason"] = _concise_reason(row["reason"])

    def _official_goalies(
        self, game: Mapping[str, Any], target: date,
        rosters: Mapping[str, dict[str, dict[str, Any]]],
    ) -> None:
        context = self.live_context.get("games", {}).get(str(game["id"]), {})
        for side in ("home", "away"):
            goalie = context.get(side + "_goalie")
            if not isinstance(goalie, dict):
                continue
            goalie["official_stats_verified"] = False
            pid = _as_int(goalie.get("player_id"))
            team = _team_info(game[side + "Team"])[1]
            if pid is None or not any(
                _as_int(p.get("id") or p.get("playerId")) == pid
                and p.get("positionCode") == "G" for p in rosters.get(team, {}).values()
            ):
                self._warn(f"Opposing starter identity unverified for {team}",
                           PipelineError("expected/confirmed goalie must match the official goalie roster"))
                continue
            try:
                logs = self._get_player_logs(pid, target, _game_type(game["id"]))
                shots = [_finite_number(log.get("shotsAgainst")) for log in logs]
                goals = [_finite_number(log.get("goalsAgainst")) for log in logs]
                if (not shots or any(s is None or g is None or s < 0 or not 0 <= g <= s
                                     for s, g in zip(shots, goals)) or sum(shots) <= 0):
                    raise PipelineError("official goalie game logs lack usable shots/goals against")
                goalie["save_pct"] = 1 - sum(goals) / sum(shots)
                goalie["official_stats_verified"] = True
            except PipelineError as exc:
                self._warn(f"Official goalie statistics unavailable for {pid}", exc)

    def _load_log(self) -> list[dict[str, str]]:
        try:
            if not self.log_path.exists():
                return []
            with self.log_path.open(newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                required = {
                    "date", "game_id", "player_id", "market", "point",
                    "side", "american_odds",
                }
                if not reader.fieldnames or not required.issubset(reader.fieldnames):
                    raise csv.Error("archive header is missing required columns")
                rows = []
                for row in reader:
                    if None in row:
                        raise csv.Error("archive row has extra columns")
                    rows.append(dict(row))
                return rows
        except (OSError, csv.Error) as exc:
            raise PipelineError(
                f"Could not read existing daily prop log: {exc.__class__.__name__}"
            ) from None

    def _grade_archives(self, rows: list[dict[str, str]], today: date) -> int:
        by_player: dict[tuple[str, int, int], list[dict[str, Any]]] = {}
        final_status: dict[str, bool] = {}
        graded_count = 0
        for row in rows:
            if row.get("grade") in ("win", "loss", "push") or not row.get("player_id"):
                continue
            try:
                game_date = date.fromisoformat(row["date"])
                if game_date > today:
                    continue
                game_id = row["game_id"]
                if game_id not in final_status:
                    schedule = self.api.nhl(f"schedule/{game_date.isoformat()}")
                    schedule_games = _extract_games(schedule if isinstance(schedule, Mapping) else {})
                    archived_game = next(
                        (game for game in schedule_games
                         if str(game.get("id") or game.get("gameId") or "") == str(game_id)),
                        None,
                    )
                    final_status[game_id] = bool(
                        archived_game
                        and str(archived_game.get("gameState") or "").upper() in ("FINAL", "OFF")
                    )
                if not final_status[game_id]:
                    continue
                season = _season_for_date(game_date)
                game_type = _game_type(game_id)
                key = (row["player_id"], season, game_type)
                if key not in by_player:
                    payload = self.api.nhl(
                        f"player/{key[0]}/game-log/{season}/{game_type}",
                        cache_seconds=3600,
                    )
                    logs = payload.get("gameLog", []) if isinstance(payload, Mapping) else []
                    by_player[key] = [log for log in logs if isinstance(log, Mapping)]
                game_log = next(
                    (log for log in by_player[key]
                     if str(log.get("gameId") or log.get("id") or "") == str(game_id)),
                    None,
                )
                if game_log is None:
                    continue
                stat = MARKETS.get(str(row.get("market", "")).removesuffix("_alternate"))
                actual = _stat_value(game_log, stat) if stat else None
                if actual is None:
                    continue
                row["actual"] = str(int(actual) if actual.is_integer() else actual)
                row["grade"] = _grade(actual, row.get("point"), row.get("side", ""))
                row["graded_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                graded_count += 1
            except (PipelineError, ValueError, TypeError, KeyError) as exc:
                self._warn(f"Could not grade archived row {row.get('game_id', '')}", exc)
        return graded_count

    def _save_log(self, existing: list[dict[str, str]], new_rows: list[dict[str, Any]]) -> int:
        # Include the line and sportsbook in the key: a later price/alternate
        # cannot replace the original archived quote.
        keyed: dict[tuple[str, ...], dict[str, Any]] = {}
        for row in existing:
            key = tuple(str(row.get(field, "")) for field in
                        (
                            "date", "game_id", "player_id", "market", "point",
                            "side", "sportsbook", "american_odds", "odds_retrieved_at",
                        ))
            keyed[key] = row
        added = 0
        for row in new_rows:
            key = tuple(str(row.get(field, "")) for field in
                        (
                            "date", "game_id", "player_id", "market", "point",
                            "side", "sportsbook", "american_odds", "odds_retrieved_at",
                        ))
            if key not in keyed:
                keyed[key] = row
                added += 1
            # Existing quotes are immutable by design; grading may update only
            # result columns on existing rows.
        temporary_path = self.log_path.with_name(self.log_path.name + ".writing")
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with temporary_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=LOG_FIELDS, extrasaction="ignore")
                writer.writeheader()
                for row in keyed.values():
                    writer.writerow({field: row.get(field, "") for field in LOG_FIELDS})
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary_path, self.log_path)
        except Exception as exc:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass
            raise PipelineError(f"Could not write {self.log_path}: {exc.__class__.__name__}") from None
        return added

    def run(self, target: date) -> RunResult:
        self.availability_exclusions.clear()
        self.availability_games.clear()
        self.availability_logs.clear()
        self.participation_counts.clear()
        games = self.get_schedule(target)
        existing = self._load_log()
        graded = self._grade_archives(existing, target)
        all_new_rows: list[dict[str, Any]] = []
        matched_events = 0
        locked = sum(not _is_unstarted(game) for game in games)
        if not self.odds_api_key:
            self._warn("ODDS_API_KEY is unset; odds and current prop candidates were not fetched", PipelineError("configuration unavailable"))
        elif any(_is_unstarted(game) for game in games):
            self._load_live_context(target)
            try:
                injuries = self._injury_index()
            except PipelineError as exc:
                self._warn("Structured injury feed unavailable; all candidates excluded", exc)
                injuries = None
            try:
                events = self._event_list(target)
            except PipelineError as exc:
                self._warn("Odds API event list unavailable", exc)
                events = []
            teams: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for game in games:
                if _is_unstarted(game):
                    for abbrev in (_team_info(game.get("homeTeam"))[1],
                                   _team_info(game.get("awayTeam"))[1]):
                        if abbrev:
                            teams[abbrev].append(game)
            roster_by_team: dict[str, dict[str, dict[str, Any]]] = {}
            for abbrev in teams:
                try:
                    roster_by_team[abbrev] = self._roster_index(self._get_roster(abbrev))
                except PipelineError as exc:
                    self._warn(f"Official roster unavailable for {abbrev}", exc)
                    roster_by_team[abbrev] = {}
            logs_by_player: dict[int, list[dict[str, Any]]] = {}
            participating_teams = {
                abbrev
                for game in games if _is_unstarted(game)
                for abbrev in (_team_info(game.get("homeTeam"))[1],
                               _team_info(game.get("awayTeam"))[1])
                if abbrev
            }
            team_context = self._get_team_context(participating_teams)
            for game in games:
                if not _is_unstarted(game):
                    continue
                matching = [
                    event for event in events
                    if _event_matches_game(event, game, target)
                ]
                if len(matching) != 1:
                    label = str(game.get("id") or game.get("gameId") or "unknown")
                    self._warn(
                        f"Odds event mapping for game {label} was {'ambiguous' if matching else 'not found'}; skipped",
                        PipelineError("no exact fixture match"),
                    )
                    continue
                try:
                    event = self._event_odds(str(matching[0].get("id") or ""))
                except PipelineError as exc:
                    self._warn(f"Odds unavailable for game {game.get('id', '')}", exc)
                    continue
                # Never trust a response solely because it was fetched by id.
                if not _event_matches_game(event, game, target):
                    self._warn(f"Odds response did not match official game {game.get('id', '')}", PipelineError("fixture mismatch"))
                    continue
                matched_events += 1
                try:
                    landing = self.api.nhl(f"gamecenter/{game['id']}/landing", fresh=True)
                    if not isinstance(landing, Mapping) or str(landing.get("id")) != str(game["id"]):
                        raise PipelineError("game-center response does not identify the fixture")
                except PipelineError as exc:
                    self._warn(f"Official game-center unavailable for {game['id']}", exc)
                    # Never allow supplemental context to override a failed official fixture check.
                    self.live_context.get("games", {}).pop(str(game["id"]), None)
                self._eligible_rosters(
                    target, game, event, roster_by_team, injuries,
                )
                self._official_goalies(game, target, roster_by_team)
                for team in (_team_info(game["homeTeam"])[1], _team_info(game["awayTeam"])[1]):
                    for player in roster_by_team.get(team, {}).values():
                        pid = _as_int(player.get("id") or player.get("playerId"))
                        if pid is None or _position_group(player.get("positionCode")) is None or pid in logs_by_player:
                            continue
                        try:
                            logs_by_player[pid] = self._get_player_logs(pid, target, _game_type(game["id"]))
                        except PipelineError as exc:
                            self._warn(f"Player log unavailable for {pid}", exc)
                            logs_by_player[pid] = []
                game_rows = self._make_rows(
                    target, game, event, roster_by_team, logs_by_player,
                    team_context,
                )
                self._retain_unmodeled(game_rows, game, event, roster_by_team, target)
                all_new_rows.extend(game_rows)
        lines_added = self._save_log(existing, all_new_rows)
        recommendations = self._qualifying_plays(all_new_rows)
        parlay_rows = []
        experienced: dict[str, bool] = {}
        for row in all_new_rows:
            if not self._parlay_eligible(row):
                continue
            player_id = row["player_id"]
            if player_id not in experienced:
                try:
                    profile = self.api.nhl(f"player/{player_id}/landing", cache_seconds=21600)
                    if not isinstance(profile, Mapping) or not isinstance(profile.get("seasonTotals"), list):
                        raise PipelineError("player profile has no season totals")
                    experienced[player_id] = _has_prior_experience(profile, target)
                except PipelineError as exc:
                    self._warn(f"Prior NHL experience unavailable for {player_id}", exc)
                    experienced[player_id] = False
            if experienced[player_id]:
                parlay_rows.append(row)
        tickets = self._build_tickets(parlay_rows)
        return RunResult(
            game_count=len(games),
            locked_games=locked,
            matched_events=matched_events,
            recommendations=recommendations,
            tickets=tickets,
            warnings=self.warnings.copy(),
            odds_api_metrics=dict(getattr(self.api, "usage_metrics", {}) or {}),
            lines_added=lines_added,
            graded=graded,
            availability_exclusions=list(self.availability_exclusions.values()),
            evaluated_props=all_new_rows,
        )

    def _retain_unmodeled(
        self, rows: list[dict[str, Any]], game: Mapping[str, Any], event: Mapping[str, Any],
        rosters: Mapping[str, dict[str, dict[str, Any]]], target: date,
    ) -> None:
        evaluated = {(_clean_team(r["player"]), r["market"], r["point"]) for r in rows}
        home, away = _team_info(game["homeTeam"])[1], _team_info(game["awayTeam"])[1]
        for (name, market, point), sides in _parse_odds_outcomes(event).items():
            if not sides["Over"] or (_clean_team(name), market, point) in evaluated:
                continue
            teams = [team for team in (home, away) if _clean_team(name) in rosters.get(team, {})]
            # Unidentified players still retain the full fixture; do not guess their team.
            team = teams[0] if len(teams) == 1 else "UNKNOWN"
            exclusion = self.availability_exclusions.get((str(game["id"]), _clean_team(name)), {})
            reason = exclusion.get("reason") or (
                "insufficient or malformed NHL game logs" if team != "UNKNOWN"
                else "player team/identity unverified")
            best = max(sides["Over"], key=lambda price: price["decimal"])
            rows.append({
                "date": target.isoformat(), "game_id": str(game["id"]), "player_id": "",
                "player": name, "team": team, "away_team": away, "home_team": home,
                "puck_drop": game["startTimeUTC"], "puck_drop_et": _eastern_display(game["startTimeUTC"]),
                "market": market, "point": point, "side": "Over",
                "american_odds": best["price"], "decimal_odds": best["decimal"],
                "model_projection": None, "l10_hit_rate": None, "edge": None,
                "decision": "PASS", "tier": "PASS", "recommendation": "gated",
                "gate_reason": reason, "reason": _concise_reason("Blocked: " + reason),
                "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            })

    @staticmethod
    def _parlay_eligible(row: Mapping[str, Any]) -> bool:
        if row.get("decision") != "PLAY" or row.get("gate_reason"):
            return False
        if "american_odds" in row and not _over_price_allowed(
            str(row.get("market") or ""), row["american_odds"], parlay=True
        ):
            return False
        position = row.get("position_group")
        try:
            probability = float(row["model_probability"])
            season_toi = float(row["average_toi_minutes"])
            recent_toi = float(row["recent_toi_minutes"])
            point = float(row["point"])
        except (KeyError, TypeError, ValueError):
            return False
        market = str(row.get("market") or "").removesuffix("_alternate")
        try:
            team_goals = float(row["team_proj_goals"])
        except (KeyError, TypeError, ValueError):
            return False
        if not math.isfinite(team_goals) or team_goals < PARLAY_MIN_TEAM_PROJ_GOALS:
            return False
        return (
            position in PARLAY_MIN_TOI and math.isfinite(probability)
            and probability >= 0.62 and math.isfinite(season_toi)
            and season_toi >= PARLAY_MIN_TOI[position] and math.isfinite(recent_toi)
            and recent_toi >= PARLAY_MIN_RECENT_TOI[position]
            and _clean_team(row.get("player") or "") not in PARLAY_EXCLUDED_PLAYERS
            and row.get("side") == "Over"
            and ((market == "player_points" and point == 0.5)
                 or (market == "player_shots_on_goal" and point in (2.5, 3.5, 4.5)))
        )

    @staticmethod
    def _build_tickets(rows: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
        ranked = sorted(
            (row for row in rows if NHLPropsPipeline._parlay_eligible(row)),
            key=lambda row: (
                float(row["model_probability"]) + max(-0.05, min(0.05,
                    float(row.get("game_environment") or 0) * 0.05)),
                float(row["model_probability"]),
                float(row.get("cushion") or 0),
            ),
            reverse=True,
        )
        tickets: list[list[dict[str, Any]]] = []
        used_players: set[str] = set()
        for size in (4, 5, 6):
            ticket: list[dict[str, Any]] = []
            in_ticket_players: set[str] = set()
            team_counts: dict[str, int] = defaultdict(int)
            for row in ranked:
                player_id = str(row.get("player_id") or "")
                team = str(row.get("team") or "")
                if not player_id or player_id in used_players or player_id in in_ticket_players:
                    continue
                if team_counts[team] >= 2:
                    continue
                ticket.append(row)
                in_ticket_players.add(player_id)
                team_counts[team] += 1
                if len(ticket) == size:
                    break
            if len(ticket) == size:
                tickets.append(sorted(ticket, key=_row_start))
                used_players.update(in_ticket_players)
            else:
                tickets.append([])
        if not tickets[0]:
            distinct = {str(row.get("player_id") or "") for row in ranked} - {""}
            if len(distinct) < 4:
                for size in (3, 2):
                    fallback = NHLPropsPipeline._fill_ticket(ranked, size, set())
                    if fallback:
                        tickets[0] = fallback
                        break
        return tickets

    @staticmethod
    def _fill_ticket(ranked: list[dict[str, Any]], size: int, used: set[str]) -> list[dict[str, Any]]:
        ticket: list[dict[str, Any]] = []
        players: set[str] = set()
        team_counts: dict[str, int] = defaultdict(int)
        for row in ranked:
            player_id = str(row.get("player_id") or "")
            team = str(row.get("team") or "")
            if not player_id or player_id in used or player_id in players or team_counts[team] >= 2:
                continue
            ticket.append(row)
            players.add(player_id)
            team_counts[team] += 1
            if len(ticket) == size:
                return sorted(ticket, key=_row_start)
        return []

    @staticmethod
    def _qualifying_plays(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        best_by_player_stat: dict[tuple[str, str], dict[str, Any]] = {}
        for row in rows:
            if (
                row.get("recommendation") not in ("TOP PRIORITY", "STRONG LEAN")
                or row.get("gate_reason")
                or row.get("tier") == "PARLAY_ONLY"
                or ("american_odds" in row and not _over_price_allowed(
                    str(row.get("market") or ""), row["american_odds"]))
            ):
                continue
            key = (
                str(row.get("player_id") or ""),
                str(row.get("market") or "").removesuffix("_alternate"),
            )
            previous = best_by_player_stat.get(key)
            if previous is None or (
                float(row.get("edge") or 0),
                float(row.get("cushion") or 0),
            ) > (
                float(previous.get("edge") or 0),
                float(previous.get("cushion") or 0),
            ):
                best_by_player_stat[key] = row
        plays = list(best_by_player_stat.values())
        return sorted(
            plays,
            key=lambda row: _parse_utc(row.get("puck_drop"))
            or datetime.max.replace(tzinfo=timezone.utc),
        )


def _write_report(path: Path, target: date, result: RunResult, odds_configured: bool) -> None:
    def cell(value: Any) -> str:
        return str(value).replace("|", "&#124;").replace("\n", " ").replace("\r", " ")

    def prop_name(row: Mapping[str, Any]) -> str:
        market = str(row.get("market") or "").removesuffix("_alternate")
        stat = {"player_points": "Pts", "player_shots_on_goal": "SOG",
                "player_assists": "Ast"}.get(market, market)
        return f"O{float(row['point']):g} {stat}"

    def table(rows: list[dict[str, Any]], ticket: bool = False) -> list[str]:
        output = (["| Start ET | Team (Matchup) | Player | Pick | Odds |",
                   "|---|---|---|---|---|"] if ticket else
                  ["| Start ET | Team (Matchup) | Player | Pick / Odds | Proj / L10 | Decision | Reason |",
                   "|---|---|---|---|---|---|---|"])
        for row in sorted(rows, key=_row_start):
            start = _parse_utc(row.get("puck_drop"))
            time = start.astimezone(EASTERN).strftime("%H:%M") if start else "N/A"
            team = f"{row.get('team') or 'UNKNOWN'} ({row.get('away_team') or '?'} @ {row.get('home_team') or '?'})"
            prefix = [time, team, row["player"]]
            odds = f"{row['american_odds']:+}"
            if ticket:
                columns = prefix + [prop_name(row), odds]
            else:
                projection = _finite_number(row.get("model_projection"))
                projection_text = f"{projection:.2f}" if projection is not None else "N/A"
                l10 = row.get("l10_hit_rate")
                hit_text = f"{round(l10 * 10)}/10 L10" if l10 is not None else "N/A L10"
                decision = row.get("tier") if row.get("tier") == "PARLAY_ONLY" else row.get("decision", "PLAY")
                columns = prefix + [f"{prop_name(row)} ({odds})",
                                    f"{projection_text} | {hit_text}", decision,
                                    _concise_reason(row.get("reason") or "Blocked: evidence unavailable")]
            output.append("| " + " | ".join(cell(column) for column in columns) + " |")
        return output

    lines = [
        f"# NHL Player Props — {target.isoformat()}",
        "",
        "Conservative research output only; not a betting instruction. "
        f"Official NHL games: {result.game_count}; locked games: {result.locked_games}; "
        f"exact Odds API fixtures: {result.matched_events}; archived quote snapshots added: "
        f"{result.lines_added}; final grades recorded: {result.graded}.",
        "",
    ]
    lines.extend(["## Zero-Overlap NHL Player Prop Parlays", ""])
    for index, title in enumerate(("4-Leg Core", "5-Leg Matchup", "6-Leg Max Payout")):
        ticket = result.tickets[index] if index < len(result.tickets) else []
        if index == 0 and ticket and len(ticket) < 4:
            title = f"{len(ticket)}-Leg Fallback"
        lines.extend([f"### {title}", ""])
        if ticket:
            combined_decimal = math.prod(float(row.get("decimal_odds") or 1) for row in ticket)
            combined_probability = math.prod(float(row.get("model_probability") or 0) for row in ticket)
            lines.append(
                f"Listed combined decimal odds: {combined_decimal:.2f}; illustrative "
                f"independent-leg hit estimate: {combined_probability:.1%}."
            )
            lines.append("")
            lines.extend(table(ticket, ticket=True))
            lines.append("")
        else:
            lines.extend(["Not available: insufficient eligible, non-overlapping players.", ""])
    lines.append(
        "Each player appears on at most one ticket; each ticket has at most two players "
        "per team. Hit estimates are Laplace-smoothed historical hit rates, not "
        "projection-derived probabilities. Combined estimates assume independence; "
        "same-game legs can be correlated."
    )
    lines.extend(["", "## Top Individual NHL Player Prop Plays", ""])
    if result.recommendations:
        lines.extend(table(result.recommendations))
        lines.append("")
    else:
        lines.extend(["No qualifying individual plays for this run.", ""])
    lines.extend(["## Every Evaluated Prop", ""])
    if result.evaluated_props:
        lines.extend(table(result.evaluated_props))
        lines.append("")
    else:
        lines.extend(["No offered props evaluated.", ""])
    lines.extend(["## Live Odds & API Credit Audit", ""])
    lines.append(
        f"- Odds API key configured: **{'yes' if odds_configured else 'no'}**; live odds requests bypass cache."
    )
    lines.append("- Odds markets are restricted to FanDuel prices, exact permitted keys, and `regions=us`.")
    lines.append("- Over-only alternate lines are eligible; without an Under quote, no-vig market probability is unavailable rather than a reason to drop the Over.")
    lines.append("- Automatic slate selection prioritizes any games today, including already-started games; otherwise it searches official schedule weeks up to 400 days and fails without overwriting outputs if no slate is found.")
    lines.append("- Latest Odds API response headers:")
    for name in ("x-requests-remaining", "x-requests-used", "x-requests-last"):
        lines.append(f"  - `{name}`: `{(result.odds_api_metrics or {}).get(name) or 'not returned'}`")
    lines.append("- Availability exclusions (offered players; injury, inactivity, or unverifiable data):")
    if result.availability_exclusions:
        for entry in result.availability_exclusions:
            lines.append(f"  - {entry['player']} ({entry['team']}): {entry['reason']}")
    else:
        lines.append("  - None recorded.")
    lines.extend([
        "- Structured JSON only: official NHL schedules, rosters, game-center and player game logs; no HTML scraping or ESPN injury dependency.",
        "- Missing injury clearance, Top-6 EV/PP1, recent skating, opposing starter/GSAx or shot-defense evidence means PASS. See NHL_PROPS_INSTRUCTIONS.md for the morning-skate JSON contract and feed limitations.",
        "- Points O0.5: >=7/10 L10 and >=65% season hits, >=17:00 TOI. SOG: Top-2 team shots/iCF rank, >=3.2 L10 SOG/g, >=9.5 SOG/60, >=16:30 TOI.",
        "- Projected game total must reach 5.65. Elite goalies and top-5 shot-suppressing defenses are blocked. Existing projection cushion, B2B and experience safeguards remain.",
        "- Alternates -200 through -275 are PARLAY_ONLY; all odds worse than -275 are PASS. Points shorter than -210 require -215..-275 and >=8/10 L10, parlay only.",
        "- Tables use Eastern start order. Unknown identities remain PASS with UNKNOWN team, never an inferred affiliation.",
        "- daily_slate.json includes every evaluated Over quote, including blocked and unmodeled players. Quotes remain archived for official final-game grading.",
        "- GitHub Markdown controls table layout: seven compact columns reduce width but cannot guarantee no horizontal scrolling or two rendered lines on every mobile viewport.",
    ])
    if result.warnings:
        lines.extend(f"- {warning}" for warning in result.warnings)
    else:
        lines.append("- No upstream or data-quality warnings.")
    lines.append("")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines), encoding="utf-8")
        export = [{
            "sport": "NHL", "start_et": row.get("puck_drop_et") or "",
            "team": row.get("team") or "UNKNOWN",
            "matchup": f"{row.get('away_team') or '?'} @ {row.get('home_team') or '?'}",
            "player": row["player"], "market": row["market"], "line": row["point"],
            "projection": row.get("model_projection"), "l10_hit_rate": row.get("l10_hit_rate"),
            "edge": row.get("edge"), "odds": row["american_odds"],
            "decision": row.get("decision", "PASS"), "tier": row.get("tier", "PASS"),
            "reason": _concise_reason(row.get("reason") or "Blocked: evidence unavailable"),
            "updated_at": row["updated_at"],
        } for row in sorted(result.evaluated_props or [], key=_row_start)]
        temporary = path.parent / "daily_slate.json.writing"
        temporary.write_text(json.dumps(export, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        temporary.replace(path.parent / "daily_slate.json")
    except OSError as exc:
        raise PipelineError(f"Could not write report {path}: {exc.__class__.__name__}") from None


def _parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", help="Eastern slate date YYYY-MM-DD (default: nearest scheduled slate; today first)")
    parser.add_argument("--output-dir", type=Path, help="repository/output root (default: project root)")
    parser.add_argument("--cache-dir", type=Path, help="JSON cache directory (default: <root>/data/.cache)")
    parser.add_argument("--timeout", type=float, default=15.0, help="HTTP timeout seconds")
    parser.add_argument("--minimum-sample", type=int, default=8, help="minimum recent games to assess a line")
    return parser.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = _parse_args(argv)
    try:
        target = date.fromisoformat(args.date) if args.date else datetime.now(EASTERN).date()
    except ValueError:
        print("Invalid --date; expected YYYY-MM-DD.", file=sys.stderr)
        return 2
    odds_api_key = os.environ.get("ODDS_API_KEY", "").strip()
    if not odds_api_key:
        print("ERROR: ODDS_API_KEY is required; no report or CSV was written.", file=sys.stderr)
        return 2
    root = args.output_dir or Path(__file__).resolve().parents[1]
    cache_dir = args.cache_dir or (root / "data" / ".cache")
    api = ApiClient(JsonCache(cache_dir), timeout=args.timeout)
    pipeline = NHLPropsPipeline(
        root, api, odds_api_key,
        minimum_sample=max(1, args.minimum_sample),
    )
    try:
        if not args.date:
            target, _ = pipeline.next_slate_date(datetime.now(EASTERN).date())
        result = pipeline.run(target)
        result.warnings = pipeline.warnings.copy()
        _write_report(root / "results" / "README.md", target, result, True)
    except PipelineError as exc:
        print(f"Pipeline failed: {exc}", file=sys.stderr)
        return 1
    print(
        f"{target}: {result.game_count} games, {result.matched_events} matched events, "
        f"{len(result.recommendations)} candidates, {result.graded} grades; "
        f"report={root / 'results' / 'README.md'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
