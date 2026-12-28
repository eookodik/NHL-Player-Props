import sys
import os
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import nhl_props as props


TARGET = date(2026, 3, 7)
GAME = {
    "id": 2025020999, "gameDate": TARGET.isoformat(),
    "startTimeUTC": "2026-03-08T00:00:00Z", "gameState": "FUT",
    "homeTeam": {"abbrev": "TOR", "placeName": {"default": "Toronto"},
                 "commonName": {"default": "Maple Leafs"}},
    "awayTeam": {"abbrev": "MTL", "placeName": {"default": "Montreal"},
                 "commonName": {"default": "Canadiens"}},
}
PAST = [{
    **GAME, "id": 2025020100 - i, "gameState": "FINAL",
    "gameDate": (TARGET - timedelta(days=i + 1)).isoformat(),
    "startTimeUTC": (datetime(2026, 3, 6, 19, tzinfo=timezone.utc) - timedelta(days=i)).isoformat(),
} for i in range(10)]


def player(name, player_id):
    first, last = name.split()
    return {"id": player_id, "firstName": {"default": first},
            "lastName": {"default": last}, "positionCode": "C"}


def logs(games):
    return [{"gameId": g["id"], "gameDate": g["gameDate"], "goals": 1,
             "assists": 1, "shots": 5, "toi": "22:00"} for g in games]


class AvailabilityApi:
    def __init__(self):
        self.payload = {
            "date": TARGET.isoformat(), "updated_at": datetime.now(timezone.utc).isoformat(),
            "players": {str(i): {"player": f"{name} Player", "status": "DTD" if i == 1 else "ACTIVE",
                                "top6_ev": True, "pp1": True}
                        for i, name in enumerate(("Injured", "Inactive", "Active", "Second"), 1)},
            "teams": {},
            "games": {str(GAME["id"]): {
                side + "_goalie": {"status": "expected", "save_pct": .898,
                                  "gsax_per_60": -.2, "gsax_rank": 25,
                                  "player_id": 90 if side == "home" else 91}
                for side in ("home", "away")}},
        }
        self.players = [player("Injured Player", 1), player("Inactive Player", 2),
                        player("Active Player", 3), player("Second Player", 4)]
        self.player_logs = {"1": logs(PAST), "2": logs(PAST[3:]),
                            "3": logs(PAST), "4": logs(PAST),
                            "90": [{**log, "shotsAgainst": 100, "goalsAgainst": 10} for log in logs(PAST)],
                            "91": [{**log, "shotsAgainst": 100, "goalsAgainst": 10} for log in logs(PAST)]}
        self.calls = []
        self.usage_metrics = {}

    def get_json(self, url, **kwargs):
        self.calls.append((url, kwargs))
        if isinstance(self.payload, Exception):
            raise self.payload
        return self.payload

    def nhl(self, path, **kwargs):
        self.calls.append((path, kwargs))
        if path.startswith("schedule/"):
            return {"gameWeek": [{"games": [GAME]}]}
        if path.startswith("gamecenter/"):
            return {"id": GAME["id"]}
        if path.startswith("club-schedule-season/"):
            return {"games": PAST + [GAME]}
        if path.startswith("roster/TOR/"):
            return {"forwards": self.players, "goalies": [{**player("Home Goalie", 90), "positionCode": "G"}]}
        if path.startswith("roster/"):
            return {"forwards": [], "goalies": [{**player("Away Goalie", 91), "positionCode": "G"}]}
        if path.endswith("/landing"):
            return {"seasonTotals": [{"leagueAbbrev": "NHL", "gameTypeId": 2,
                                      "season": 20252026, "gamesPlayed": 30}]}
        if "/game-log/" in path:
            return {"gameLog": self.player_logs[path.split("/")[1]]}
        return {}


class AvailabilityTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.api = AvailabilityApi()
        self.pipeline = props.NHLPropsPipeline(Path(self.temp.name), self.api, "key")
        self.env = patch.dict(os.environ, {"NHL_CONTEXT_URL": "https://example.test/context"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_injury_statuses_and_invalid_feed(self):
        for status in ("Out", "IR", "LTIR", "Injured Reserve", "Day-To-Day",
                       "Scratched", "Questionable"):
            with self.subTest(status=status):
                self.api.payload["players"]["1"]["status"] = status
                self.pipeline._load_live_context(TARGET)
                self.assertIn("injured player", self.pipeline._injury_index())
        self.api.payload["players"]["1"]["status"] = "Active"
        self.pipeline._load_live_context(TARGET)
        self.assertNotIn("injured player", self.pipeline._injury_index())
        self.assertTrue(all(call[1]["fresh"] for call in self.api.calls))
        for payload in ({}, {"injuries": [{}]}, {"injuries": [{"injuries": [
            {"athlete": {"displayName": "Player"}}
        ]}]}):
            self.api.payload = payload
            self.pipeline._load_live_context(TARGET)
            self.assertEqual(self.pipeline.live_context, {})

    def test_recency_thresholds_and_missing_data_fail_closed(self):
        for selected, allowed in (([0, 4], True), ([2, 4], True), ([3, 4], False),
                                  ([0], True), ([], False)):
            with self.subTest(selected=selected):
                self.pipeline.availability_logs.clear()
                self.api.player_logs["3"] = logs([PAST[i] for i in selected])
                reason = self.pipeline._participation_reason(3, "TOR", TARGET, GAME)
                self.assertEqual(not reason, allowed)
        self.pipeline.availability_games.clear()
        self.pipeline.availability_logs.clear()
        self.api.player_logs["3"] = [{"gameDate": "2026-03-06"}]
        self.assertIn("unverified", self.pipeline._participation_reason(3, "TOR", TARGET, GAME))
        self.assertTrue(any(kwargs.get("fresh") for path, kwargs in self.api.calls
                            if path.startswith("club-schedule-season/")))
        self.pipeline.availability_logs.clear()
        self.api.player_logs["3"] = [{**log, "toi": "00:00"} for log in logs(PAST)]
        self.assertIn("0/3", self.pipeline._participation_reason(3, "TOR", TARGET, GAME))

    def test_context_requires_fresh_timestamp_and_selected_slate(self):
        for change in ({"updated_at": "2000-01-01T00:00:00Z"},
                       {"updated_at": "2099-01-01T00:00:00Z"},
                       {"date": "2000-01-01"}, {"teams": []},
                       {"players": {"3": []}}):
            original = self.api.payload
            self.api.payload = {**original, **change}
            self.pipeline._load_live_context(TARGET)
            self.assertEqual(self.pipeline.live_context, {})
            self.assertTrue(self.pipeline.warnings)
            self.api.payload = original

    def test_team_window_spans_seasons_and_game_types(self):
        target = date(2026, 10, 10)
        game = {**GAME, "id": 2026020999, "gameDate": target.isoformat(),
                "startTimeUTC": "2026-10-11T00:00:00Z"}
        current = [{**GAME, "id": 2026020001, "gameDate": "2026-10-08",
                    "startTimeUTC": "2026-10-08T23:00:00Z", "gameState": "OFF"}]
        previous = [
            {**GAME, "id": 2025030001 + i, "gameDate": f"2026-05-0{5 - i}",
             "startTimeUTC": f"2026-05-0{5 - i}T23:00:00Z", "gameState": "OFF"}
            for i in range(4)
        ]
        postponed = {**current[0], "id": 2026020002, "gameDate": "2026-10-09",
                     "gameScheduleState": "PPD"}

        def nhl(path, **kwargs):
            if "club-schedule-season" in path:
                return {"games": current + [postponed, game] if path.endswith("20262027") else previous}
            if "/game-log/20262027/2" in path:
                return {"gameLog": logs(current)}
            if "/game-log/20252026/3" in path:
                return {"gameLog": logs(previous[-1:])}
            raise AssertionError(path)

        with patch.object(self.api, "nhl", side_effect=nhl):
            self.assertEqual(self.pipeline._participation_reason(3, "TOR", target, game), "")
            window, error = self.pipeline._recent_team_games("TOR", target, game)
        self.assertEqual(error, "")
        self.assertEqual([g["id"] for g in window], [current[0]["id"]] + [g["id"] for g in previous[:2]])

    def test_schedule_and_feed_failures_exclude(self):
        with patch.object(self.api, "nhl", return_value={"games": PAST[:2]}):
            reason = self.pipeline._participation_reason(3, "TOR", TARGET, GAME)
        self.assertIn("fewer than three", reason)
        self.pipeline.availability_games.clear()
        with patch.object(self.api, "nhl", return_value={"games": PAST + [{"id": 123}]}):
            reason = self.pipeline._participation_reason(3, "TOR", TARGET, GAME)
        self.assertIn("without a state", reason)

    def test_end_to_end_excludes_from_both_outputs_and_audits(self):
        event = {
            "id": "event", "home_team": "Toronto Maple Leafs", "away_team": "Montreal Canadiens",
            "commence_time": GAME["startTimeUTC"],
            "bookmakers": [{"key": "fanduel", "markets": [{
                "key": "player_points_alternate",
                "outcomes": [{"name": "Over", "description": f"{first} Player",
                              "point": 0.5, "price": -120}
                             for first in ("Injured", "Inactive", "Active", "Second")],
            }]}],
        }
        context = {team: {"goalsForPerGame": 3.4, "goalsAgainstPerGame": 3.2,
                          "league_goalsAgainstPerGame": 3.0} for team in ("TOR", "MTL")}
        with patch.object(self.pipeline, "_event_list", return_value=[event]), \
             patch.object(self.pipeline, "_event_odds", return_value=event), \
             patch.object(self.pipeline, "_get_team_context", return_value=context), \
             patch.object(self.pipeline, "_b2b_context", return_value=(False, None, 0, None, 0)), \
             patch("nhl_props._is_unstarted", return_value=True):
            result = self.pipeline.run(TARGET)
        self.assertEqual({row["player"] for row in result.recommendations},
                         {"Active Player", "Second Player"})
        self.assertEqual({row["player"] for ticket in result.tickets for row in ticket},
                         {"Active Player", "Second Player"})
        excluded = {item["player"]: item["reason"] for item in result.availability_exclusions}
        self.assertIn("DTD", excluded["Injured Player"])
        self.assertIn("0/3", excluded["Inactive Player"])
        report = Path(self.temp.name) / "results" / "README.md"
        props._write_report(report, TARGET, result, True)
        audit = report.read_text().split("## Live Odds & API Credit Audit")[1]
        self.assertIn("Injured Player", audit)
        self.assertIn("Inactive Player", audit)

        self.api.payload = props.PipelineError("offline")
        with patch.object(self.pipeline, "_event_list", return_value=[event]), \
             patch.object(self.pipeline, "_event_odds", return_value=event), \
             patch.object(self.pipeline, "_get_team_context", return_value=context), \
             patch("nhl_props._is_unstarted", return_value=True):
            failed = self.pipeline.run(TARGET)
        self.assertEqual(failed.recommendations, [])
        self.assertFalse(any(failed.tickets))
        self.assertEqual(len(failed.availability_exclusions), 4)
        self.assertTrue(all("unverified" in entry["reason"] for entry in failed.availability_exclusions))


if __name__ == "__main__":
    unittest.main()
