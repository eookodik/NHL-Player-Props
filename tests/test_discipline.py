import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from test_nhl_props import FakeApi, HIGH_SCORING_CONTEXT, clearance, nhl_game, odds_event, props


class DisciplineTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.pipeline = props.NHLPropsPipeline(Path(self.temp.name), FakeApi(), "key")
        clearance(self.pipeline)
        self.target = date(2026, 3, 7)
        self.player = {"id": 101, "firstName": {"default": "Alex"},
                       "lastName": {"default": "Forward"}, "positionCode": "C"}

    def evaluate(self, market="player_points", odds=-145, point=.5,
                 points=None, shots=None, toi="20:00", teammates=(), context=None):
        points = points if points is not None else [1] * 16 + [0] * 4
        shots = shots if shots is not None else [4] * len(points)
        logs = [{"gameDate": (self.target - timedelta(days=i + 1)).isoformat(),
                 "points": value, "assists": value, "shots": shots[i], "toi": toi}
                for i, value in enumerate(points)]
        roster = self.pipeline._roster_index([self.player] + [p for p, _ in teammates])
        log_index = {101: logs, **{p["id"]: history for p, history in teammates}}
        event = {**odds_event(), "bookmakers": [{"key": "fanduel", "markets": [{
            "key": market, "outcomes": [{"name": "Over", "description": "Alex Forward",
                                       "point": point, "price": odds}],
        }]}]}
        rosters = {"TOR": roster, "MTL": {}}
        rows = self.pipeline._make_rows(
            self.target, nhl_game(), event, rosters,
            log_index, context or HIGH_SCORING_CONTEXT,
        )
        self.pipeline._retain_unmodeled(rows, nhl_game(), event, rosters, self.target)
        return rows[0]

    def test_points_actual_hit_and_heavy_price_boundaries(self):
        for hits, odds, expected in ((7, -210, "PLAY"), (6, -145, "PASS"),
                                     (7, -215, "PASS"), (8, -215, "PLAY"),
                                     (8, -275, "PLAY"), (10, -276, "PASS"),
                                     (10, -211, "PASS"), (10, -214, "PASS")):
            with self.subTest(hits=hits, odds=odds):
                row = self.evaluate(points=[1] * hits + [0] * (10 - hits) + [1] * 10, odds=odds)
                self.assertEqual(row["decision"], expected)
                self.assertEqual(row["l10_hit_rate"], hits / 10)
                if expected == "PLAY" and odds < -210:
                    self.assertEqual(row["tier"], "PARLAY_ONLY")
                    self.assertEqual(self.pipeline._qualifying_plays([row]), [])
        self.assertEqual(self.evaluate(points=[1] * 10 + [0] * 10)["decision"], "PASS")
        self.assertEqual(self.evaluate(points=[1] * 13 + [0] * 7)["decision"], "PLAY")
        self.assertEqual(self.evaluate(points=[1] * 12 + [0] * 8)["decision"], "PASS")
        self.assertEqual(self.evaluate(points=[1] * 9)["decision"], "PASS")

    def test_availability_role_and_toi_are_mandatory(self):
        for status in ("IR", "OUT", "DTD", "QUESTIONABLE", ""):
            self.pipeline.live_context["players"]["101"]["status"] = status
            self.assertEqual(self.evaluate()["decision"], "PASS")
        self.pipeline.live_context["players"]["101"]["status"] = "ACTIVE"
        self.assertEqual(self.evaluate(toi="17:00")["decision"], "PLAY")
        self.assertEqual(self.evaluate(toi="16:59")["decision"], "PASS")
        self.pipeline.participation_counts[101] = 0
        self.assertEqual(self.evaluate()["decision"], "PASS")
        self.pipeline.participation_counts[101] = 1
        for key in ("top6_ev", "pp1"):
            self.pipeline.live_context["players"]["101"][key] = False
            self.assertEqual(self.evaluate()["decision"], "PASS")
            self.pipeline.live_context["players"]["101"][key] = True
        self.player["injuryStatus"] = "OUT"
        self.assertEqual(self.evaluate()["decision"], "PASS")

    def test_goalie_environment_and_alternate_price_discipline(self):
        goalie = self.pipeline.live_context["games"][str(nhl_game()["id"])]["away_goalie"]
        goalie["save_pct"] = .91999
        self.assertEqual(self.evaluate()["decision"], "PLAY")
        for key, value in (("save_pct", .920), ("gsax_rank", 10), ("status", "unknown"),
                           ("gsax_per_60", None), ("official_stats_verified", False)):
            original = goalie[key]
            goalie[key] = value
            self.assertEqual(self.evaluate()["decision"], "PASS")
            goalie[key] = original
        for total, expected in ((5.65, "PLAY"), (5.6499, "PASS")):
            context = {team: {"goalsForPerGame": total / 2, "goalsAgainstPerGame": total / 2,
                              "league_goalsAgainstPerGame": total / 2}
                       for team in ("TOR", "MTL")}
            self.assertEqual(self.evaluate(context=context)["decision"], expected)
        for odds, tier in ((-199, "STRONG LEAN"), (-200, "PARLAY_ONLY"), (-210, "PARLAY_ONLY"),
                           (-275, "PARLAY_ONLY"), (-276, "PASS")):
            self.assertEqual(self.evaluate(market="player_points_alternate", odds=odds)["tier"], tier)

    def test_sog_volume_rank_and_defense(self):
        self.assertEqual(self.evaluate(market="player_shots_on_goal", point=2.5,
                                      toi="16:30")["decision"], "PLAY")
        self.assertEqual(self.evaluate(market="player_shots_on_goal", point=2.5,
                                      toi="16:29")["decision"], "PASS")
        row = self.evaluate(market="player_shots_on_goal", point=2.5,
                            shots=[4] * 2 + [3] * 18, toi="20:12")
        self.assertEqual(row["decision"], "PLAY")
        self.assertEqual(row["sog_per_game"], 3.2)
        self.assertEqual(self.evaluate(market="player_shots_on_goal", point=2.5,
                                      shots=[4] * 2 + [3] * 18, toi="20:13")["decision"], "PASS")
        row = self.evaluate(market="player_shots_on_goal", point=2.5, shots=[2] * 20)
        self.assertEqual(row["block_code"], "BLOCKED_PASS_FIRST_OR_LOW_VOLUME")
        self.assertIn("Pass-first/low volume", row["reason"])
        self.assertIn("6.0 SOG/60", row["reason"])
        self.assertIn("#1 on team", row["reason"])
        teammates = [(dict(self.player, id=i, firstName={"default": str(i)}),
                      [{"shots": 5}] * 10) for i in (102, 103)]
        row = self.evaluate(market="player_shots_on_goal", point=2.5, teammates=teammates)
        self.assertEqual(row["decision"], "PASS")
        self.assertIn("#3 on team", row["reason"])
        self.pipeline.live_context["players"]["101"]["icf60_team_rank"] = 2
        self.assertEqual(self.evaluate(market="player_shots_on_goal", point=2.5,
                                      teammates=teammates)["decision"], "PLAY")
        defense = self.pipeline.live_context["teams"]["MTL"]
        defense.update(shots_against_per_game=25.5, shot_suppression_rank=5)
        self.assertEqual("BLOCKED_SHOT_SUPPRESSION", self.evaluate(
            market="player_shots_on_goal", point=2.5)["block_code"])
        defense["shots_against_per_game"] = 25.5001
        self.assertEqual(self.evaluate(market="player_shots_on_goal", point=2.5)["decision"], "PLAY")
        defense.update(shots_against_per_game=25.5, shot_suppression_rank=6)
        self.assertEqual(self.evaluate(market="player_shots_on_goal", point=2.5)["decision"], "PLAY")

    def test_invalid_game_logs_fail_closed_without_nonfinite_json(self):
        for shots, toi in (([float("nan")] * 20, "20:00"),
                           ([float("inf")] * 20, "20:00"),
                           ([4] * 20, "16:99"), ([4] * 20, "-1:00")):
            row = self.evaluate(market="player_shots_on_goal", point=2.5, shots=shots, toi=toi)
            self.assertEqual(row["decision"], "PASS")
            result = props.RunResult(1, 0, 1, [], [], [], {}, 1, 0, evaluated_props=[row])
            path = Path(self.temp.name) / "results" / "README.md"
            props._write_report(path, self.target, result, True)
            export = json.loads(path.with_name("daily_slate.json").read_text())
            self.assertEqual(export[0]["decision"], "PASS")
            self.assertNotIn("NaN", path.with_name("daily_slate.json").read_text())

    def test_report_json_retains_pass_and_sorts_every_ticket(self):
        play = self.evaluate()
        blocked = self.evaluate(odds=-276)
        blocked.update(player="Blocked | Player", puck_drop="2026-03-07T23:00:00Z")
        result = props.RunResult(1, 0, 1, [play], [[play, blocked]], [], {}, 2, 0,
                                 evaluated_props=[play, blocked])
        path = Path(self.temp.name) / "results" / "README.md"
        props._write_report(path, self.target, result, True)
        export = json.loads(path.with_name("daily_slate.json").read_text())
        self.assertEqual([row["decision"] for row in export], ["PASS", "PLAY"])
        self.assertEqual(set(export[0]), {
            "sport", "start_et", "team", "matchup", "player", "market", "line",
            "projection", "l10_hit_rate", "edge", "odds", "decision", "tier", "reason", "updated_at"})
        tables = [line for line in path.read_text().splitlines() if line.startswith("| ")]
        self.assertTrue(any("Team (Matchup)" in line and "Reason" in line for line in tables))
        self.assertTrue(all(line.count("|") == (6 if " O0.5 Pts |" in line or "Pick | Odds" in line else 8)
                            for line in tables))
        self.assertIn("TOR (MTL @ TOR)", path.read_text())
        self.assertIn("Blocked &#124; Player", path.read_text())
        self.assertTrue(all(len(row["reason"]) <= 180 and "\n" not in row["reason"] for row in export))

    def test_official_goalie_stats_override_supplemental_claim(self):
        game = nhl_game()
        context = self.pipeline.live_context["games"][str(game["id"])]
        context.pop("home_goalie")
        context["away_goalie"].update(player_id=90, save_pct=.800)
        goalie = dict(self.player, id=90, positionCode="G")
        with patch.object(self.pipeline, "_get_player_logs", return_value=[
            {"shotsAgainst": 100, "goalsAgainst": 8}]):
            self.pipeline._official_goalies(game, self.target, {"MTL": {"goalie": goalie}})
        self.assertAlmostEqual(context["away_goalie"]["save_pct"], .920)
        self.assertEqual(self.evaluate()["decision"], "PASS")
        with patch.object(self.pipeline, "_get_player_logs", return_value=[]):
            self.pipeline._official_goalies(game, self.target, {"MTL": {"goalie": goalie}})
        self.assertFalse(context["away_goalie"]["official_stats_verified"])


if __name__ == "__main__":
    unittest.main()
