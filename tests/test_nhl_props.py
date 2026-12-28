import contextlib
import io
import os
import shutil
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import nhl_props as props


ROOT = Path(__file__).resolve().parents[1]
TEST_OUTPUT = ROOT / ".nhl_props_test_output"


def nhl_game(game_id="2026020001", state="FUT", start="2026-03-08T03:30:00Z"):
    return {
        "id": int(game_id),
        "gameDate": "2026-03-07",
        "startTimeUTC": start,
        "gameState": state,
        "homeTeam": {
            "id": 10, "abbrev": "TOR",
            "placeName": {"default": "Toronto"},
            "commonName": {"default": "Maple Leafs"},
        },
        "awayTeam": {
            "id": 20, "abbrev": "MTL",
            "placeName": {"default": "Montreal"},
            "commonName": {"default": "Canadiens"},
        },
    }


def odds_event():
    return {
        "id": "odds-1",
        "home_team": "Toronto Maple Leafs",
        "away_team": "Montreal Canadiens",
        "commence_time": "2026-03-08T03:30:00Z",
    }


HIGH_SCORING_CONTEXT = {
    team: {"goalsForPerGame": 3.4, "goalsAgainstPerGame": 3.2, "league_goalsAgainstPerGame": 3.0}
    for team in ("TOR", "MTL")
}

def clearance(pipeline, player_id=101, game=None):
    game = game or nhl_game()
    pipeline.participation_counts[player_id] = 3
    pipeline.live_context = {
        "players": {str(player_id): {"player": "Alex Forward", "status": "ACTIVE",
                                    "top6_ev": True, "pp1": True}},
        "teams": {team: {"shots_against_per_game": 30, "shot_suppression_rank": 20}
                  for team in ("TOR", "MTL")},
        "games": {str(game["id"]): {
            side + "_goalie": {"status": "expected", "save_pct": .898,
                              "gsax_per_60": -.2, "gsax_rank": 25,
                              "official_stats_verified": True}
            for side in ("home", "away")}},
    }


class FakeApi:
    def __init__(self, schedules=None, game_logs=None, team_schedules=None):
        self.schedules = schedules or {}
        self.game_logs = game_logs or {}
        self.team_schedules = team_schedules
        self.odds_calls = []
        self.odds_requests = []
        self.nhl_calls = []

    def get_json(self, url, **kwargs):
        return {"injuries": []}

    def nhl(self, path, **kwargs):
        self.nhl_calls.append(path)
        if path.startswith("schedule/"):
            target = path.split("/", 1)[1]
            return self.schedules.get(target, {"gameWeek": []})
        if path.startswith("club-schedule-season/"):
            team = path.split("/")[1]
            return {"games": self.team_schedules.get(team, []) if self.team_schedules is not None else [nhl_game()]}
        if path.startswith("player/"):
            player_id = path.split("/")[1]
            return {"gameLog": self.game_logs.get(player_id, [])}
        if path.startswith("roster/"):
            return {"forwards": [], "defensemen": [], "goalies": []}
        return {}

    def odds(self, path, params, **kwargs):
        self.odds_calls.append(path)
        self.odds_requests.append((path, params, kwargs))
        if path == "sports/icehockey_nhl/events":
            return []
        return {}


class PipelineTest(unittest.TestCase):
    def setUp(self):
        network = patch("requests.Session.request", side_effect=AssertionError("Network forbidden in unit tests"))
        network.start()
        self.addCleanup(network.stop)
        shutil.rmtree(TEST_OUTPUT, ignore_errors=True)
        TEST_OUTPUT.mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(TEST_OUTPUT, ignore_errors=True)

    def test_schedule_schema_and_et_date_filter(self):
        game = nhl_game()
        api = FakeApi({
            "2026-03-07": {"gameWeek": [{"date": "2026-03-07", "games": [game]}]},
            "2026-03-08": {"gameWeek": [{"date": "2026-03-08", "games": [game]}]},
        })
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, api, "test-key")
        # 03:30 UTC on Mar 8 is 22:30 Eastern on Mar 7; gameDate is not used
        # as the event/schedule partition key.
        self.assertEqual(len(pipeline.get_schedule(date(2026, 3, 7))), 1)
        self.assertEqual(pipeline.get_schedule(date(2026, 3, 8)), [])
        self.assertTrue(props._event_matches_game(odds_event(), game, date(2026, 3, 7)))
        self.assertFalse(props._event_matches_game(odds_event(), game, date(2026, 3, 8)))
        self.assertEqual(props._eastern_display(game["startTimeUTC"]), "2026-03-07 22:30 EST")

    def test_next_slate_prefers_todays_scheduled_games_even_if_locked(self):
        game = nhl_game(state="FINAL")
        api = FakeApi({
            "2026-03-07": {"gameWeek": [{"date": "2026-03-07", "games": [game]}]},
            "2026-03-08": {"gameWeek": [{"date": "2026-03-08", "games": [nhl_game(
                game_id="2026020002", start="2026-03-09T03:30:00Z"
            )]}]},
        })
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, api, "test-key")
        selected, games = pipeline.next_slate_date(date(2026, 3, 7))
        self.assertEqual(selected, date(2026, 3, 7))
        self.assertEqual(len(games), 1)
        self.assertFalse(props._is_unstarted(games[0]))

    def test_next_slate_search_is_bounded_and_fails_clearly_if_empty(self):
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, FakeApi(), "test-key")
        with self.assertRaisesRegex(props.PipelineError, "10-day next-slate search"):
            pipeline.next_slate_date(date(2026, 3, 7), horizon_days=10)

    def test_fanduel_only_exact_main_and_alternate_market_keys(self):
        event = {
            "bookmakers": [
                {"key": "fanduel", "title": "FanDuel", "markets": [
                    {"key": "player_shots_on_goal", "outcomes": [
                        {"name": "Over", "description": "Alex Forward", "point": 2.5, "price": -120},
                        {"name": "Under", "description": "Alex Forward", "point": 2.5, "price": -110},
                    ]},
                    {"key": "player_points_alternate", "outcomes": [
                        {"name": "Over", "description": "Alex Forward", "point": 1.5, "price": -180},
                        {"name": "Under", "description": "Alex Forward", "point": 1.5, "price": -110},
                    ]},
                    {"key": "player_assists_alternate", "outcomes": [
                        {"name": "Over", "description": "Alex Forward", "point": 0.5, "price": -120},
                    ]},
                ]},
                {"key": "draftkings", "title": "DraftKings", "markets": [
                    {"key": "player_shots_on_goal", "outcomes": [
                        {"name": "Over", "description": "Alex Forward", "point": 2.5, "price": 105},
                    ]},
                ]},
            ]
        }
        grouped = props._parse_odds_outcomes(event)
        self.assertIn(("Alex Forward", "player_shots_on_goal", 2.5), grouped)
        self.assertIn(("Alex Forward", "player_points_alternate", 1.5), grouped)
        self.assertEqual(len(grouped[("Alex Forward", "player_shots_on_goal", 2.5)]["Over"]), 1)
        self.assertNotIn(("Alex Forward", "player_assists_alternate", 0.5), grouped)
        self.assertTrue(props._over_price_allowed("player_shots_on_goal", -135))
        self.assertFalse(props._over_price_allowed("player_shots_on_goal", -211))
        self.assertTrue(props._over_price_allowed("player_points_alternate", -199))
        self.assertFalse(props._over_price_allowed("player_points_alternate", -200))
        self.assertTrue(props._over_price_allowed("player_points_alternate", -275, parlay=True))
        self.assertFalse(props._over_price_allowed("player_points_alternate", -276, parlay=True))
        self.assertTrue(props._over_price_allowed("player_shots_on_goal", -275, parlay=True))
        self.assertFalse(props._over_price_allowed("player_points_alternate", -276))
        api = FakeApi()
        props.NHLPropsPipeline(TEST_OUTPUT, api, "test-key")._event_odds("event-42")
        requested = api.odds_requests[0]
        self.assertEqual(requested[1]["regions"], "us")
        self.assertEqual(requested[1]["bookmakers"], "fanduel")
        self.assertEqual(set(requested[1]["markets"].split(",")), props.ALLOWED_MARKETS)
        self.assertTrue(requested[2]["fresh"])

    def test_event_list_uses_only_supported_parameters(self):
        api = FakeApi()
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, api, "test-key")
        pipeline._event_list(date(2026, 3, 7))
        path, params, options = api.odds_requests[0]
        self.assertEqual(path, "sports/icehockey_nhl/events")
        self.assertEqual(params, {"apiKey": "test-key", "dateFormat": "iso"})
        self.assertTrue(options["fresh"])

    def test_raw_cushion_tier_boundaries(self):
        self.assertTrue(props._cushion_passes("player_shots_on_goal", 0.75))
        self.assertFalse(props._cushion_passes("player_shots_on_goal", 0.749))
        self.assertEqual(props._cushion_label("player_shots_on_goal", 1.15), "TOP PRIORITY")
        self.assertEqual(props._cushion_label("player_shots_on_goal_alternate", 0.75), "STRONG LEAN")
        self.assertEqual(props._cushion_label("player_points_alternate", 0.50), "TOP PRIORITY")
        self.assertEqual(props._cushion_label("player_assists", 0.35), "STRONG LEAN")
        self.assertEqual(props._cushion_label("player_points", 0.349), "")

    def test_projection_is_season_sixty_recent_seven_forty_with_schema_roster(self):
        game = nhl_game()
        player = {
            "id": 101, "firstName": {"default": "Alex"},
            "lastName": {"default": "Forward"}, "positionCode": "C",
        }
        logs = []
        for index in range(10):
            logs.append({
                "gameId": 2026020000 - index,
                "gameDate": (date(2026, 3, 6) - props.timedelta(days=index)).isoformat(),
                "shots": 4 if index < 7 else 3,
                "goals": 0, "assists": 0, "toi": "16:00",
            })
        api = FakeApi(game_logs={"101": logs})
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, api, "test-key")
        pipeline._get_player_logs = lambda player_id, target, game_type: logs
        event = {
            **odds_event(),
            "bookmakers": [{"key": "fanduel", "title": "FanDuel", "markets": [
                {"key": "player_shots_on_goal", "outcomes": [
                    {"name": "Over", "description": "Alex Forward", "point": 3.5, "price": -120},
                    {"name": "Under", "description": "Alex Forward", "point": 3.5, "price": -110},
                ]},
                {"key": "player_shots_on_goal_alternate", "outcomes": [
                    {"name": "Over", "description": "Alex Forward", "point": 2.5, "price": -180},
                ]},
                {"key": "player_shots_on_goal_alternate", "outcomes": [
                    {"name": "Over", "description": "Alex Forward", "point": 1.5, "price": -180},
                ]},
            ]}],
        }
        # Mirrors current NHL roster grouping schema returned by /roster/{team}/current.
        home_roster = pipeline._roster_index(pipeline._get_roster("TOR") + [player])
        rows = pipeline._make_rows(
            date(2026, 3, 7), game, event,
            {"TOR": home_roster, "MTL": {}}, {}, HIGH_SCORING_CONTEXT,
        )
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(
            (row["team"], row["away_team"], row["home_team"]) == ("TOR", "MTL", "TOR")
            for row in rows
        ))
        away_rows = pipeline._make_rows(
            date(2026, 3, 7), game, event,
            {"TOR": {}, "MTL": home_roster}, {}, HIGH_SCORING_CONTEXT,
        )
        self.assertTrue(all(
            (row["team"], row["away_team"], row["home_team"]) == ("MTL", "MTL", "TOR")
            for row in away_rows
        ))
        self.assertEqual(len(away_rows), 3)
        by_market = {(row["market"], row["point"]): row for row in rows}
        expected = (0.60 * 3.7 + 0.40 * 4.0) * 1.03
        self.assertAlmostEqual(by_market[("player_shots_on_goal", 3.5)]["model_projection"], expected, places=3)
        self.assertEqual(by_market[("player_shots_on_goal", 3.5)]["recommendation"], "gated")
        self.assertEqual(by_market[("player_shots_on_goal_alternate", 2.5)]["recommendation"], "gated")
        self.assertIn("TOI below 16:30",
                      by_market[("player_shots_on_goal_alternate", 2.5)]["gate_reason"])
        self.assertEqual(by_market[("player_shots_on_goal_alternate", 2.5)]["side"], "Over")
        self.assertEqual(by_market[("player_shots_on_goal_alternate", 2.5)]["average_toi_minutes"], 16.0)
        self.assertEqual(
            by_market[("player_shots_on_goal_alternate", 2.5)]["pp_toi_per_game_minutes"],
            "",
        )
        self.assertEqual(by_market[("player_shots_on_goal_alternate", 2.5)]["market_probability"], "")
        self.assertIn(
            "offered SOG line below 2.5",
            by_market[("player_shots_on_goal_alternate", 1.5)]["gate_reason"],
        )
        self.assertAlmostEqual(
            by_market[("player_shots_on_goal_alternate", 2.5)]["edge"],
            (expected - 2.5) / 2.5,
            places=3,
        )
        self.assertTrue(all(row["sportsbook"] == "FanDuel" for row in rows))
        self.assertEqual(props._position_group("LW"), "F")
        self.assertEqual(props._position_group("D"), "D")

    def test_sog_volume_gate_routes_scorers_to_offered_lower_lines(self):
        target = date(2026, 3, 7)
        player = {
            "id": 101, "firstName": {"default": "Alex"},
            "lastName": {"default": "Forward"}, "positionCode": "C",
        }
        cases = [
            ("3.0", [4] * 7 + [1, 1, 0], False),
            ("recent surge", [5] * 7 + [0] * 3, True),
            ("4.09 rounded", [5] * 4 + [4] * 41, True),
            ("just below 4.10", [5] * 8 + [4] * 73, True),
            ("exactly 4.10", [5] + [4] * 9, True),
            ("above 4.10", [5] * 2 + [4] * 8, True),
        ]
        for label, shots, allowed in cases:
            for team in ("TOR", "MTL"):
                with self.subTest(volume=label, team=team):
                    logs = [{
                        "gameDate": (target - props.timedelta(days=i + 1)).isoformat(),
                        "shots": value, "goals": 1, "assists": 0, "toi": "18:30",
                    } for i, value in enumerate(shots)]
                    api = FakeApi(game_logs={"101": logs})
                    pipeline = props.NHLPropsPipeline(TEST_OUTPUT, api, "test-key")
                    clearance(pipeline)
                    roster = pipeline._roster_index([player])
                    event = {
                        **odds_event(),
                        "bookmakers": [{"key": "fanduel", "markets": [
                            {"key": market, "outcomes": [{
                                "name": "Over", "description": "Alex Forward",
                                "point": point, "price": -120,
                            }]}
                            for market, point in (
                                ("player_shots_on_goal", 2.5),
                                ("player_shots_on_goal_alternate", 2.5),
                                ("player_shots_on_goal_alternate", 3.5),
                                ("player_shots_on_goal_alternate", 1.5),
                                ("player_points_alternate", 0.5),
                            )
                        ]}],
                    }
                    rows = pipeline._make_rows(
                        target, nhl_game(), event,
                        {"TOR": roster if team == "TOR" else {},
                         "MTL": roster if team == "MTL" else {}}, {}, HIGH_SCORING_CONTEXT,
                    )
                    self.assertEqual(len(rows), 5)
                    for row in rows:
                        if row["market"].startswith("player_shots_on_goal") and row["point"] >= 2.5:
                            self.assertEqual(
                                row.get("block_code") == "BLOCKED_PASS_FIRST_OR_LOW_VOLUME",
                                not allowed,
                            )
                            if row["point"] == 2.5:
                                self.assertEqual(pipeline._parlay_eligible(row), allowed)
                    lower_shots = next(row for row in rows if row["point"] == 1.5)
                    points = next(row for row in rows if row["market"] == "player_points_alternate")
                    self.assertFalse(pipeline._parlay_eligible(lower_shots))
                    self.assertTrue(pipeline._parlay_eligible(points))
                    plays = pipeline._qualifying_plays(rows)
                    self.assertIn(points, plays)
                    self.assertNotIn(lower_shots, plays)
                    self.assertEqual(
                        any(row["market"].startswith("player_shots_on_goal") for row in plays),
                        allowed,
                    )
                    tickets = pipeline._build_tickets([
                        {**row, "player_id": str(i), "team": f"team-{i}"}
                        for i in range(4) for row in rows
                    ])
                    self.assertEqual(len(tickets[0]), 4)
                    if not allowed:
                        self.assertTrue(all(
                            row["market"] == "player_points_alternate"
                            for row in tickets[0]
                        ))
                        higher_lines_only = [
                            row for row in rows
                            if row["market"].startswith("player_shots_on_goal") and row["point"] >= 2.5
                        ]
                        self.assertEqual(pipeline._qualifying_plays(higher_lines_only), [])
                        self.assertEqual(pipeline._build_tickets(higher_lines_only), [[], [], []])

    def test_team_defense_cap_and_home_away_multiplier(self):
        self.assertEqual(props._defense_multiplier(100, 5), 1.15)
        self.assertEqual(props._defense_multiplier(1, 5), 0.85)
        self.assertEqual(props._defense_multiplier(None, 5), 1.0)
        self.assertEqual(props.HOME_AWAY_MULTIPLIER, {"home": 1.03, "away": 0.97})

    def test_b2b_schedule_splits_include_missed_games_and_traded_players(self):
        target = date(2026, 3, 7)
        game = nhl_game()

        def historical(game_id, day, team, opponent, score, state="FINAL"):
            return {
                "id": game_id, "gameDate": day, "gameState": state,
                "homeTeam": {"abbrev": team, "score": score},
                "awayTeam": {"abbrev": opponent, "score": 2},
            }

        tor = [
            historical(2026020010, "2026-02-01", "TOR", "MTL", 5),
            historical(2026020011, "2026-02-02", "TOR", "MTL", 4),
            historical(2026020012, "2026-02-10", "TOR", "MTL", 2),
            historical(2026020013, "2026-02-11", "TOR", "MTL", 2),
            historical(2026020014, "2026-03-06", "TOR", "MTL", 3, "FUT"),
            game,
        ]
        bos = [
            historical(2026020020, "2026-01-01", "BOS", "BUF", 3),
            historical(2026020021, "2026-01-02", "BOS", "BUF", 4),
        ]
        logs = [
            {"gameId": 2026020013, "gameDate": "2026-02-11", "teamAbbrev": "TOR", "points": 0},
            {"gameId": 2026020011, "gameDate": "2026-02-02", "teamAbbrev": "TOR", "points": 1},
            {"gameId": 2026020021, "gameDate": "2026-01-02", "teamAbbrev": "BOS", "points": 2},
        ]
        api = FakeApi(team_schedules={"TOR": tor, "BOS": bos})
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, api, "test-key")
        # None of the player logs include the first night of a B2B.
        self.assertEqual(pipeline._b2b_context("TOR", target, game, logs), (True, 3.0, 2, 1.0, 3))
        pipeline._b2b_context("TOR", target, game, logs)
        self.assertEqual(api.nhl_calls.count("club-schedule-season/TOR/20252026"), 1)
        self.assertEqual(api.nhl_calls.count("club-schedule-season/BOS/20252026"), 1)
        postponed = [*tor[:-2], {**tor[-2], "gameScheduleState": "PPD"}, game]
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, FakeApi(team_schedules={"TOR": postponed}), "test-key")
        self.assertEqual(pipeline._b2b_context("TOR", target, game, logs)[0], False)
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, FakeApi(team_schedules={"TOR": tor}), "test-key")
        self.assertIsNone(pipeline._b2b_context("TOR", target, game, logs)[3])
        self.assertTrue(pipeline.warnings)
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, FakeApi(team_schedules={"TOR": tor[-2:]}), "test-key")
        self.assertEqual(pipeline._b2b_context("TOR", target, game, []), (True, None, 0, None, 0))
        invalid_score = [*tor]
        invalid_score[1] = {**invalid_score[1], "homeTeam": {"abbrev": "TOR"}}
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, FakeApi(team_schedules={"TOR": invalid_score}), "test-key")
        self.assertEqual(pipeline._b2b_context("TOR", target, game, []), (True, None, 0, None, 0))
        self.assertTrue(pipeline.warnings)

    def test_b2b_schedule_dates_ignore_invalid_rows_and_normalize_timestamps(self):
        target = date(2026, 3, 7)
        game = nhl_game()
        previous = {
            **nhl_game(game_id="2026020002"),
            "gameDate": "2026-03-07T04:30:00Z",
        }
        current = {**game, "gameDate": "", "startTimeUTC": "2026-03-08T03:30:00Z"}
        invalid = {**game, "id": 2026020003, "gameDate": "bad", "startTimeUTC": ""}
        api = FakeApi(team_schedules={"TOR": [None, invalid, previous, current]})
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, api, "test-key")
        self.assertEqual(props._schedule_date(previous), date(2026, 3, 6))
        self.assertEqual(props._schedule_date(current), target)
        self.assertEqual(props._schedule_date(game), target)
        self.assertEqual(props._schedule_date({**game, "gameDate": "2026-03-07T04:30:00+00:00"}),
                         date(2026, 3, 6))
        with self.assertRaises(props.PipelineError):
            props._schedule_date({"gameDate": "0001-01-01T00:00:00Z"})
        self.assertEqual(pipeline._b2b_context("TOR", target, game, [])[0], True)
        self.assertEqual(len(pipeline._team_schedule("TOR", target)), 2)
        self.assertTrue(any("skipped rows" in warning for warning in pipeline.warnings))

    def test_undetermined_b2b_defaults_to_non_b2b_with_warning(self):
        target = date(2026, 3, 7)
        game = nhl_game()
        for schedule, current in (
            ([], game),
            ([{**game, "gameDate": "", "startTimeUTC": ""}], game),
            ([game], {**game, "gameDate": "2026-03-08"}),
            ([game], {**game, "gameDate": "", "startTimeUTC": ""}),
        ):
            with self.subTest(schedule=schedule, current=current):
                pipeline = props.NHLPropsPipeline(
                    TEST_OUTPUT, FakeApi(team_schedules={"TOR": schedule}), "test-key"
                )
                self.assertEqual(pipeline._b2b_context("TOR", target, current, []),
                                 (False, None, 0, None, 0))
                self.assertTrue(any("assuming non-B2B" in warning for warning in pipeline.warnings))

    def test_b2b_projection_and_gates_apply_to_all_markets_and_report(self):
        target = date(2026, 3, 7)
        game = nhl_game()
        player = {"id": 101, "firstName": {"default": "Alex"},
                  "lastName": {"default": "Forward"}, "positionCode": "C"}
        history = []
        logs = []
        for i in range(8):
            day = date(2026, 2, 1) + props.timedelta(days=i * 3)
            for offset in (0, 1):
                game_id = 2026020100 + i * 2 + offset
                game_day = day + props.timedelta(days=offset)
                history.append({
                    "id": game_id, "gameDate": game_day.isoformat(), "gameState": "FINAL",
                    "homeTeam": {"abbrev": "MTL", "score": 4},
                    "awayTeam": {"abbrev": "TOR", "score": 2},
                })
                logs.append({
                    "gameId": game_id, "gameDate": game_day.isoformat(), "teamAbbrev": "MTL",
                    "points": 1, "shots": 5, "assists": 1, "toi": "19:00",
                })
        history.extend([
            {"id": 2026020200, "gameDate": "2026-03-06", "gameState": "FUT",
             "homeTeam": {"abbrev": "MTL"}, "awayTeam": {"abbrev": "TOR"}},
            game,
        ])
        logs.reverse()
        api = FakeApi(team_schedules={"MTL": history})
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, api, "test-key")
        clearance(pipeline)
        event = {**odds_event(), "bookmakers": [{"key": "fanduel", "markets": [
            {"key": market, "outcomes": [{"name": "Over", "description": "Alex Forward",
                                           "point": point, "price": -120}]}
            for market, point in (("player_points", 0.5), ("player_shots_on_goal", 2.5),
                                  ("player_assists", 0.5))
        ]}]}
        roster = {"TOR": {}, "MTL": pipeline._roster_index([player])}

        def rows(player_logs=logs, team_context=HIGH_SCORING_CONTEXT):
            return pipeline._make_rows(target, game, event, roster, {101: player_logs}, team_context)

        result = rows()
        expected = 3.3 * 5 / 13 + 4 * 8 / 13 - 0.35
        self.assertEqual(len(result), 3)
        self.assertTrue(all(row["recommendation"] != "gated" for row in result))
        self.assertTrue(all(row["team_proj_goals"] == round(expected, 2) for row in result))
        self.assertTrue(all(row["player_b2b_games"] == 8 and row["team_b2b_games"] == 8 for row in result))
        for change, reason in (
            ({"toi": "18:59"}, "B2B requires season TOI"),
            ({"points": 0}, "B2B requires season points/game"),
        ):
            self.assertTrue(all(reason in row["gate_reason"] for row in rows(
                [{**log, **change} for log in logs]
            )))
        slumping = [{**log, "points": 0 if log["gameId"] % 2 else 2} for log in logs]
        self.assertTrue(all("B2B player points/game" in row["gate_reason"] for row in rows(slumping)))
        threshold = [
            {**log, "points": (0 if log["gameId"] in (2026020101, 2026020103) else
                               2 if log["gameId"] in (2026020100, 2026020102) else 1)}
            for log in logs
        ]
        self.assertTrue(all(row["recommendation"] != "gated" for row in rows(threshold)))
        below_threshold = [
            {**log, "points": (0 if log["gameId"] in (2026020101, 2026020103, 2026020105) else
                               2 if log["gameId"] % 2 == 0 else 1)}
            for log in logs
        ]
        self.assertTrue(all("B2B player points/game" in row["gate_reason"] for row in rows(below_threshold)))
        weak = {**HIGH_SCORING_CONTEXT, "MTL": {**HIGH_SCORING_CONTEXT["MTL"], "goalsForPerGame": 1.0}}
        self.assertTrue(all("B2B adjusted team projected goals" in row["gate_reason"] for row in rows(team_context=weak)))
        for goals_for, gated in ((2.2001, False), (2.1999, True)):
            context = {**HIGH_SCORING_CONTEXT, "MTL": {
                **HIGH_SCORING_CONTEXT["MTL"], "goalsForPerGame": goals_for}}
            boundary = rows(team_context=context)
            self.assertTrue(all(row["team_proj_goals"] == 3.15 for row in boundary))
            self.assertTrue(all(
                ("B2B adjusted team projected goals" in row["gate_reason"]) == gated
                for row in boundary
            ))
        no_personal_sample = [log for log in logs if log["gameId"] % 2 == 0]
        self.assertTrue(all("B2B player points/game" in row["gate_reason"] for row in rows(no_personal_sample)))

        report_result = props.RunResult(1, 0, 1, result, [], [], {}, 0, 0)
        report_path = TEST_OUTPUT / "report.md"
        props._write_report(report_path, target, report_result, True)
        self.assertIn("B2B", report_path.read_text(encoding="utf-8"))
        pipeline._save_log([], result)
        with pipeline.log_path.open(encoding="utf-8", newline="") as handle:
            archived = list(props.csv.DictReader(handle))
        self.assertTrue(all(
            row["is_b2b"] == "True" and row["team_b2b_games"] == "8"
            and row["team_b2b_goals_per_game"] == "4.0"
            and row["player_b2b_points_per_game"] == "1.0"
            for row in archived
        ))

        missing = props.NHLPropsPipeline(TEST_OUTPUT, FakeApi(team_schedules={}), "test-key")
        clearance(missing)
        missing_rows = missing._make_rows(target, game, event, roster, {101: logs}, HIGH_SCORING_CONTEXT)
        self.assertTrue(all(row["is_b2b"] is False for row in missing_rows))
        self.assertTrue(all(row["recommendation"] != "gated" for row in missing_rows))
        self.assertTrue(any(missing._parlay_eligible(row) for row in missing_rows))
        self.assertTrue(any("assuming non-B2B" in warning for warning in missing.warnings))

        with patch.object(pipeline, "_b2b_context", return_value=(True, 4.0, 8, 0.75, 4)):
            for points, gated in (([1] * 9 + [0], False), ([1] * 8 + [0] * 2, True)):
                season = [{**log, "points": points[i]} for i, log in enumerate(logs[:10])]
                self.assertTrue(all(
                    ("B2B requires season points/game" in row["gate_reason"]) == gated
                    for row in rows(season)
                ))

        home_pipeline = props.NHLPropsPipeline(TEST_OUTPUT, FakeApi(team_schedules={"TOR": history}), "test-key")
        home_logs = [{**log, "teamAbbrev": "TOR"} for log in logs]
        home_rows = home_pipeline._make_rows(
            target, game, event, {"TOR": home_pipeline._roster_index([player]), "MTL": {}},
            {101: home_logs}, HIGH_SCORING_CONTEXT,
        )
        self.assertTrue(all(row["team_proj_goals"] == round(3.3 * 5 / 13 + 2 * 8 / 13, 2)
                            for row in home_rows))

    def test_prior_experience_rejects_rookies_and_missing_profiles(self):
        target = date(2026, 3, 7)
        prior = {"leagueAbbrev": "NHL", "gameTypeId": 2,
                 "season": 20242025, "gamesPlayed": 26}
        self.assertTrue(props._has_prior_experience({"seasonTotals": [prior]}, target))
        current = {**prior, "season": 20252026, "gamesPlayed": 10}
        self.assertTrue(props._has_prior_experience(
            {"seasonTotals": [{**prior, "gamesPlayed": 15}, current]}, target))
        self.assertTrue(props._has_prior_experience(
            {"seasonTotals": [{**current, "gamesPlayed": 25}]}, target))
        self.assertFalse(props._has_prior_experience(
            {"seasonTotals": [{**prior, "gamesPlayed": 14}, current]}, target))
        for change in ({"gamesPlayed": 24}, {"season": 20262027},
                       {"leagueAbbrev": "AHL"}, {"gameTypeId": 3}):
            self.assertFalse(props._has_prior_experience(
                {"seasonTotals": [{**prior, **change}]}, target))
        self.assertFalse(props._has_prior_experience({"seasonTotals": None}, target))
        self.assertFalse(props._has_prior_experience({}, target))

    def test_parlay_pipeline_filters_experience_and_renders_all_tickets(self):
        target = date(2026, 3, 7)
        game = nhl_game()
        event = odds_event()
        rows = [{
            "recommendation": "TOP PRIORITY", "gate_reason": "",
            "decision": "PLAY", "tier": "TOP PRIORITY", "reason": "Active / Play: 7/10 L10",
            "l10_hit_rate": .7, "updated_at": "2026-03-07T12:00:00Z",
            "player_id": str(i), "player": f"Player {i}", "team": f"team-{i % 4}",
            "away_team": "MTL", "home_team": "TOR",
            "game_id": str(game["id"]), "position_group": "F",
            "average_toi_minutes": 18, "recent_toi_minutes": 17, "team_proj_goals": 3.3,
            "market": "player_points", "point": 0.5, "side": "Over",
            "model_probability": 0.7, "model_projection": 1.1,
            "edge": 1.2, "cushion": 0.6, "american_odds": -120,
            "decimal_odds": 1.8333, "puck_drop": f"2026-03-07T{23 - i % 4:02}:00:00Z",
            "puck_drop_et": f"2026-03-07 {18 - i % 4:02}:00 EST",
        } for i in range(16)]

        class ProfileApi(FakeApi):
            def nhl(self, path, **kwargs):
                if path.startswith("gamecenter/"):
                    return {"id": game["id"]}
                if path.endswith("/landing"):
                    player_id = int(path.split("/")[1])
                    return {"seasonTotals": [{
                        "leagueAbbrev": "NHL", "gameTypeId": 2,
                        "season": 20242025, "gamesPlayed": 0 if player_id == 0 else 26,
                    }]}
                return super().nhl(path, **kwargs)

        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, ProfileApi(), "test-key")
        with patch.object(pipeline, "get_schedule", return_value=[game]), \
             patch.object(pipeline, "_event_list", return_value=[event]), \
             patch.object(pipeline, "_event_odds", return_value=event), \
             patch.object(pipeline, "_make_rows", return_value=rows), \
             patch.object(pipeline, "_get_team_context", return_value={}), \
             patch("nhl_props._is_unstarted", return_value=True):
            result = pipeline.run(target)
        self.assertEqual([len(ticket) for ticket in result.tickets], [4, 5, 6])
        self.assertNotIn("0", {row["player_id"] for ticket in result.tickets for row in ticket})
        report_path = TEST_OUTPUT / "results" / "README.md"
        props._write_report(report_path, target, result, True)
        report = report_path.read_text(encoding="utf-8")
        self.assertEqual(report.count("| Start ET | Team (Matchup) | Player | Pick | Odds |"), 3)
        self.assertIn("team-1 (MTL @ TOR)", report)
        for section, expected_count in zip(report.split("| Start ET | Team (Matchup) |")[1:], (4, 5, 6, 16, 16)):
            table_rows = [line for line in section.splitlines()[2:] if line.startswith("| ") and ":" in line.split("|")[1]]
            self.assertEqual(len(table_rows), expected_count)
            times = [line.split("|")[1].strip() for line in table_rows]
            self.assertEqual(times, sorted(times))

    def test_standings_defense_rates_use_all_valid_teams(self):
        standings = {"standings": [
            {"teamAbbrev": {"default": "TOR"}, "goalAgainst": 30, "gamesPlayed": 10},
            {"teamAbbrev": {"default": "MTL"}, "goalAgainst": 40, "gamesPlayed": 10},
            {"teamAbbrev": {"default": "BOS"}, "goalAgainst": 20, "gamesPlayed": 10},
            {"teamAbbrev": {"default": "BUF"}, "goalAgainst": 5, "gamesPlayed": 0},
            {"teamAbbrev": {"default": "OTT"}, "goalAgainst": None, "gamesPlayed": 10},
        ]}

        class StandingsApi(FakeApi):
            def nhl(self, path, **kwargs):
                self.nhl_calls.append(path)
                return standings

        api = StandingsApi()
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, api, "test-key")
        context = pipeline._get_team_context({"TOR", "MTL", "BUF"})
        self.assertEqual(api.nhl_calls, ["standings/now"])
        self.assertEqual(context["TOR"]["goalsAgainstPerGame"], 3.0)
        self.assertEqual(context["MTL"]["goalsAgainstPerGame"], 4.0)
        self.assertEqual(context["MTL"]["league_goalsAgainstPerGame"], 3.0)
        self.assertNotIn("BUF", context)
        self.assertIn("BUF", pipeline.warnings[0])
        self.assertNotIn("shotsAgainstPerGame", context["MTL"])
        self.assertEqual(props._defense_multiplier(0, 3), 0.85)

    def test_points_and_assists_require_deployment_and_actual_hit_rates(self):
        event = {
            **odds_event(),
            "bookmakers": [{"key": "fanduel", "markets": [
                {"key": market, "outcomes": [
                    {"name": "Over", "description": "Alex Forward", "point": 0.5, "price": -120},
                ]}
                for market in ("player_points", "player_points_alternate", "player_assists")
            ]}],
        }
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, FakeApi(), "test-key")
        clearance(pipeline)

        def make_rows(position, toi, goals_count=15, assists_count=16, context=None):
            player = {"id": 101, "firstName": {"default": "Alex"},
                      "lastName": {"default": "Forward"}, "positionCode": position}
            logs = [{
                "gameDate": (date(2026, 3, 6) - props.timedelta(days=i)).isoformat(),
                "goals": int(i < goals_count), "assists": 2 * int(i < assists_count),
                "toi": toi,
            } for i in range(20)]
            return {row["market"]: row for row in pipeline._make_rows(
                date(2026, 3, 7), nhl_game(), event,
                {"TOR": pipeline._roster_index([player]), "MTL": {}},
                {101: logs}, {**HIGH_SCORING_CONTEXT, **(context or {})},
            )}

        for position, toi in (("C", "18:30"), ("D", "19:30")):
            with self.subTest(position=position):
                rows = make_rows(position, toi)
                for row in rows.values():
                    self.assertNotEqual(row["recommendation"], "gated")
                    self.assertEqual(row["gate_reason"], "")
                    self.assertEqual(row["pp1_status"], "PP1")
        for position, toi in (("C", "15:29"), ("D", "16:29")):
            with self.subTest(position=position, toi=toi):
                self.assertTrue(all("TOI below" in row["gate_reason"]
                                    for row in make_rows(position, toi).values()))
        low_team = make_rows("C", "18:30", context={
            "TOR": {"goalsForPerGame": 2.6, "goalsAgainstPerGame": 3.2, "league_goalsAgainstPerGame": 3.0},
            "MTL": {"goalsAgainstPerGame": 3.2, "league_goalsAgainstPerGame": 3.0},
        })
        self.assertIn("projected total", low_team["player_points"]["gate_reason"])
        low_toi_points = make_rows("C", "16:59")
        self.assertIn("TOI below 17:00", low_toi_points["player_points"]["gate_reason"])
        low_points = make_rows("C", "18:30", goals_count=4, assists_count=6)
        self.assertIn("season points hit rate below 65%", low_points["player_points"]["gate_reason"])
        self.assertIn("season points hit rate below 65%", low_points["player_points_alternate"]["gate_reason"])
        low_assists = make_rows("C", "18:30", assists_count=5)
        self.assertIn("season average below 0.6", low_assists["player_assists"]["gate_reason"])
        neutral = make_rows("C", "18:30")
        adjusted = make_rows("C", "18:30", context={
            "MTL": {"goalsAgainstPerGame": 4.0, "league_goalsAgainstPerGame": 3.0},
        })
        self.assertGreater(adjusted["player_points"]["model_projection"],
                           neutral["player_points"]["model_projection"])
        self.assertGreater(adjusted["player_assists"]["model_projection"],
                           neutral["player_assists"]["model_projection"])

    def test_started_game_is_locked_from_event_odds(self):
        game = nhl_game(state="LIVE")
        api = FakeApi({"2026-03-07": {"gameWeek": [{"date": "2026-03-07", "games": [game]}]}})
        result = props.NHLPropsPipeline(TEST_OUTPUT, api, "test-key").run(date(2026, 3, 7))
        self.assertEqual(result.locked_games, 1)
        self.assertEqual(result.matched_events, 0)
        self.assertFalse(any(path.endswith("/odds") for path in api.odds_calls))

    def test_ticket_rules_and_individual_play_list(self):
        def candidate(index, label):
            return {
                "recommendation": label,
                "decision": "PLAY",
                "gate_reason": "",
                "edge": -0.2,  # Labels/ticket eligibility come from raw cushion, not edge.
                "cushion": 1.2 if label == "TOP PRIORITY" else 0.8,
                "sample_games": 10,
                "model_probability": 0.7,
                "average_toi_minutes": 18,
                "recent_toi_minutes": 17,
                "team_proj_goals": 3.3,
                "position_group": "F",
                "market": "player_points",
                "point": 0.5,
                "side": "Over",
                "game_id": f"game-{index}",
                "player_id": f"player-{index}",
                "team": f"team-{index % 4}",
                "opponent": "shared-opponent",
                "puck_drop": (
                    props.datetime(2026, 3, 7, 18, tzinfo=props.timezone.utc)
                    + props.timedelta(days=index)
                ).isoformat(),
            }

        two_top = [candidate(0, "TOP PRIORITY"), candidate(1, "TOP PRIORITY")]
        two_top.extend(candidate(index, "STRONG LEAN") for index in range(2, 12))
        self.assertEqual(len(props.NHLPropsPipeline._qualifying_plays(two_top)), 12)
        sorted_plays = props.NHLPropsPipeline._qualifying_plays(two_top)
        self.assertTrue(sorted_plays[0]["puck_drop"].startswith("2026-03-07T18:00:00"))
        same_player = [
            {**candidate(20, "STRONG LEAN"), "player_id": "same", "market": "player_shots_on_goal", "edge": 0.3},
            {**candidate(21, "TOP PRIORITY"), "player_id": "same", "market": "player_shots_on_goal_alternate", "edge": 0.8},
            {**candidate(22, "STRONG LEAN"), "player_id": "same", "market": "player_points", "edge": 0.2},
        ]
        deduped = props.NHLPropsPipeline._qualifying_plays(same_player)
        self.assertEqual(len(deduped), 2)
        self.assertIn("player_shots_on_goal_alternate", [row["market"] for row in deduped])
        self.assertNotIn("player_shots_on_goal", [row["market"] for row in deduped])

        few = [candidate(index, "TOP PRIORITY") for index in range(3)]
        fallback = props.NHLPropsPipeline._build_tickets(few)
        self.assertEqual([len(ticket) for ticket in fallback], [3, 0, 0])
        self.assertEqual(
            [len(t) for t in props.NHLPropsPipeline._build_tickets(few[:2])], [2, 0, 0])
        low_team = [{**row, "team_proj_goals": 3.09} for row in few]
        self.assertEqual(props.NHLPropsPipeline._build_tickets(low_team), [[], [], []])
        many = [candidate(index, "TOP PRIORITY") for index in range(15)]
        many.insert(1, {**candidate(99, "TOP PRIORITY"), "player_id": "player-0"})
        tickets = props.NHLPropsPipeline._build_tickets(many)
        self.assertEqual([len(ticket) for ticket in tickets], [4, 5, 6])
        player_sets = [{row["player_id"] for row in ticket} for ticket in tickets]
        for ticket in tickets:
            self.assertEqual(len(ticket), len({row["player_id"] for row in ticket}))
        self.assertFalse(player_sets[0] & player_sets[1])
        self.assertFalse(player_sets[0] & player_sets[2])
        self.assertFalse(player_sets[1] & player_sets[2])
        for ticket in tickets:
            teams = {}
            for row in ticket:
                teams[row["team"]] = teams.get(row["team"], 0) + 1
            self.assertLessEqual(max(teams.values()), 2)

        base = candidate(100, "TOP PRIORITY")
        for changes in ({"model_probability": 0.6199}, {"average_toi_minutes": 16.49},
                        {"recent_toi_minutes": 15.99}, {"position_group": ""},
                        {"market": "player_assists"}, {"point": 1.5},
                        {"player": "Beckett Sennecke"}, {"player": "Jimmy Snuggerud"},
                        {"gate_reason": "no appearance in last 14 days"}):
            self.assertFalse(props.NHLPropsPipeline._parlay_eligible({**base, **changes}))
        self.assertFalse(props.NHLPropsPipeline._parlay_eligible({
            **base, "market": "player_shots_on_goal_alternate", "point": 1.5,
            "gate_reason": "offered SOG line below 2.5", "model_probability": 0.62,
        }))
        ranked = [candidate(i, "TOP PRIORITY") for i in range(5)]
        ranked[0]["game_environment"] = -1
        ranked[-1]["game_environment"] = 1
        self.assertIn("player-4", [row["player_id"] for row in props.NHLPropsPipeline._build_tickets(ranked)[0]])
        self.assertEqual([row["puck_drop"] for row in props.NHLPropsPipeline._build_tickets(ranked)[0]],
                         sorted(row["puck_drop"] for row in props.NHLPropsPipeline._build_tickets(ranked)[0]))

    def test_stale_fut_is_locked_by_puck_drop_time(self):
        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone.utc)
        stale = nhl_game(state="FUT", start=(now - timedelta(minutes=1)).isoformat())
        future = nhl_game(state="FUT", start=(now + timedelta(minutes=1)).isoformat())
        self.assertFalse(props._is_unstarted(stale, now))
        self.assertTrue(props._is_unstarted(future, now))
        self.assertFalse(props._is_unstarted({**future, "startTimeUTC": ""}, now))

    def test_schedule_failure_does_not_overwrite_outputs(self):
        class BrokenSchedule(FakeApi):
            def nhl(self, path, **kwargs):
                raise props.PipelineError("HTTP 503 requesting /v1/schedule/date")

        existing = TEST_OUTPUT / "keep.csv"
        existing.write_text("prior", encoding="utf-8")
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, BrokenSchedule(), "test-key")
        with self.assertRaises(props.PipelineError):
            pipeline.run(date(2026, 3, 7))
        self.assertEqual(existing.read_text(encoding="utf-8"), "prior")
        self.assertFalse(pipeline.log_path.exists())

    def test_existing_csv_read_failure_aborts_without_replacement(self):
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, FakeApi(), "test-key")
        pipeline.log_path.parent.mkdir(parents=True, exist_ok=True)
        pipeline.log_path.write_text("old,archive\nkeep,this\n", encoding="utf-8")
        original_open = Path.open

        def fail_archive_read(path, *args, **kwargs):
            if path == pipeline.log_path:
                raise PermissionError("unreadable archive")
            return original_open(path, *args, **kwargs)

        with patch.object(Path, "open", fail_archive_read):
            with self.assertRaises(props.PipelineError):
                pipeline.run(date(2026, 3, 7))
        self.assertEqual(
            pipeline.log_path.read_text(encoding="utf-8"),
            "old,archive\nkeep,this\n",
        )

    def test_csv_write_failure_preserves_archive_and_removes_work_file(self):
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, FakeApi(), "test-key")
        pipeline.log_path.parent.mkdir(parents=True, exist_ok=True)
        pipeline.log_path.write_text("existing,archive\nmust,remain\n", encoding="utf-8")
        def fail_write(_writer, _rowdict):
            raise OSError("disk full")

        with patch.object(props.csv.DictWriter, "writerow", fail_write):
            with self.assertRaises(props.PipelineError):
                pipeline._save_log([], [])
        self.assertEqual(
            pipeline.log_path.read_text(encoding="utf-8"),
            "existing,archive\nmust,remain\n",
        )
        self.assertFalse(pipeline.log_path.with_name(
            pipeline.log_path.name + ".writing"
        ).exists())
    def test_odds_usage_headers_captured_and_cache_bypassed(self):
        class Response:
            status_code = 200
            headers = {
                "x-requests-remaining": "42",
                "x-requests-used": "8",
                "x-requests-last": "2",
            }

            @staticmethod
            def json():
                return [{"id": "live"}]

        class Session:
            headers = {}

            def __init__(self):
                self.calls = 0

            def get(self, *args, **kwargs):
                self.calls += 1
                return Response()

        cache = props.JsonCache(TEST_OUTPUT / "cache")
        client = props.ApiClient(cache)
        session = Session()
        client.session = session
        odds_url = f"{props.ODDS_API}/sports/icehockey_nhl/events"
        params = {"apiKey": "test-key", "regions": "us"}
        cache.put(odds_url, params, [{"id": "stale"}])
        payload = client.odds("sports/icehockey_nhl/events", params, fresh=True)
        self.assertEqual(payload, [{"id": "live"}])
        self.assertEqual(session.calls, 1)
        self.assertEqual(client.usage_metrics["x-requests-remaining"], "42")
        self.assertEqual(client.usage_metrics["x-requests-used"], "8")
        self.assertEqual(client.usage_metrics["x-requests-last"], "2")
        report_result = props.RunResult(
            game_count=0, locked_games=0, matched_events=0,
            recommendations=[], tickets=[], warnings=[],
            odds_api_metrics=client.usage_metrics, lines_added=0, graded=0,
        )
        report_path = TEST_OUTPUT / "results" / "README.md"
        props._write_report(report_path, date(2026, 3, 7), report_result, True)
        report_text = report_path.read_text(encoding="utf-8")
        self.assertIn("`x-requests-remaining`: `42`", report_text)
        self.assertIn("`x-requests-used`: `8`", report_text)
        self.assertIn("`x-requests-last`: `2`", report_text)
        headings = [
            report_text.index("## Zero-Overlap NHL Player Prop Parlays"),
            report_text.index("## Top Individual NHL Player Prop Plays"),
            report_text.index("## Live Odds & API Credit Audit"),
        ]
        self.assertEqual(headings, sorted(headings))
        self.assertIn("Over-only alternate lines are eligible", report_text)

    def test_final_grade_and_quote_archival(self):
        game_id = "2026020001"
        second_game_id = "2026020002"
        finished_game = nhl_game(game_id=game_id, state="FINAL")
        second_finished_game = nhl_game(game_id=second_game_id, state="OFF")
        row = {
            "date": "2026-03-07", "game_id": game_id, "player_id": "101",
            "market": "player_shots_on_goal", "point": "2.5", "side": "Over",
            "sportsbook": "FanDuel", "american_odds": "-120", "grade": "",
        }
        second_row = {
            **row, "game_id": second_game_id, "point": "2.5",
        }
        logs = [
            {"gameId": int(game_id), "shots": 3, "goals": 1, "assists": 0},
            {"gameId": int(second_game_id), "shots": 1, "goals": 0, "assists": 1},
        ]
        api = FakeApi(
            schedules={"2026-03-07": {"gameWeek": [{
                "date": "2026-03-07", "games": [finished_game, second_finished_game],
            }]}},
            game_logs={"101": logs},
        )
        pipeline = props.NHLPropsPipeline(TEST_OUTPUT, api, "test-key")
        self.assertEqual(pipeline._grade_archives([row, second_row], date(2026, 3, 8)), 2)
        self.assertEqual(row["actual"], "3")
        self.assertEqual(row["grade"], "win")
        self.assertEqual(second_row["actual"], "1")
        self.assertEqual(second_row["grade"], "loss")
        old_line = dict(row)
        new_quote = {
            **row, "american_odds": "+105", "odds_retrieved_at": "2026-03-08T12:00:00Z",
            "grade": "",
        }
        pipeline._save_log([old_line], [new_quote])
        with pipeline.log_path.open(encoding="utf-8", newline="") as handle:
            saved = list(props.csv.DictReader(handle))
        self.assertEqual(len(saved), 2)
        self.assertEqual({item["american_odds"] for item in saved}, {"-120", "+105"})
        self.assertEqual(pipeline._grade_archives(saved, date(2026, 3, 8)), 1)
        self.assertTrue(all(item["grade"] == "win" for item in saved))

    def test_missing_odds_key_fails_before_output_overwrite(self):
        output = TEST_OUTPUT / "no-key"
        output.mkdir()
        existing = output / "keep.txt"
        existing.write_text("unchanged", encoding="utf-8")
        with patch.dict(os.environ, {"ODDS_API_KEY": ""}, clear=False):
            with contextlib.redirect_stderr(io.StringIO()):
                code = props.main(["--output-dir", str(output)])
        self.assertEqual(code, 2)
        self.assertEqual(existing.read_text(encoding="utf-8"), "unchanged")
        self.assertFalse((output / "data" / "daily_props_log.csv").exists())

    def test_request_exception_does_not_expose_api_key(self):
        class BadSession:
            headers = {}

            def get(self, *args, **kwargs):
                raise requests.ConnectionError("request https://host?apiKey=secret")

        client = props.ApiClient(props.JsonCache(TEST_OUTPUT / "cache"))
        client.session = BadSession()
        with self.assertRaises(props.PipelineError) as caught:
            client.get_json("https://api.example/safe/path", {"apiKey": "secret"})
        self.assertNotIn("secret", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
