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
                                     (8, -220, "PLAY"),
                                     (10, -211, "PASS"), (10, -214, "PASS")):
            with self.subTest(hits=hits, odds=odds):
                row = self.evaluate(points=[1] * hits + [0] * (10 - hits) + [1] * 10, odds=odds)
                self.assertEqual(row["decision"], expected)
                self.assertEqual(row["l10_hit_rate"], hits / 10)
                if expected == "PLAY" and odds < -210:
                    self.assertEqual(row["tier"], "PARLAY_ONLY")
                    self.assertEqual(len(self.pipeline._qualifying_plays([row])), 1)
        self.assertEqual(self.evaluate(points=[1] * 10 + [0] * 10)["decision"], "PASS")
        self.assertEqual(self.evaluate(points=[1] * 13 + [0] * 7)["decision"], "PLAY")
        self.assertEqual(self.evaluate(points=[1] * 12 + [0] * 8)["decision"], "PASS")
        self.assertEqual(self.evaluate(points=[1] * 9)["decision"], "PASS")

    def test_availability_usage_and_toi_are_mandatory(self):
        self.assertEqual(self.evaluate()["decision"], "PLAY")
        self.assertEqual(self.evaluate(toi="16:30")["decision"], "PLAY")
        self.assertEqual(self.evaluate(toi="16:29")["decision"], "PASS")
        self.pipeline.participation_counts[101] = 0
        self.assertEqual(self.evaluate()["reason"], "Blocked: Inactive / 0 games skated L3")
        self.pipeline.participation_counts[101] = 1
        self.pipeline.scratched.add(101)
        self.assertEqual(self.evaluate()["decision"], "PASS")
        self.pipeline.scratched.clear()
        self.player["injuryStatus"] = "IR"
        self.assertEqual(self.evaluate()["decision"], "PASS")

    def test_environment_and_alternate_price_discipline(self):
        for total, expected in ((5.65, "PLAY"), (5.6499, "PASS")):
            context = {team: {"goalsForPerGame": total / 2, "goalsAgainstPerGame": total / 2,
                              "league_goalsAgainstPerGame": total / 2}
                       for team in ("TOR", "MTL")}
            self.assertEqual(self.evaluate(context=context)["decision"], expected)
        for odds, tier in ((-199, "STRONG LEAN"), (-200, "PARLAY_ONLY"), (-210, "PARLAY_ONLY"),
                           (-220, "PARLAY_ONLY")):
            self.assertEqual(self.evaluate(market="player_points_alternate", odds=odds)["tier"], tier)

    def sog(self, **kwargs):
        return self.evaluate(market=kwargs.pop("market", "player_shots_on_goal"),
                             point=kwargs.pop("point", 2.5), **kwargs)

    def test_ingestion_filters_main_and_alternate_prices_before_retaining_rows(self):
        prices = (200, -145, -220, -221, -225, -260, -520, -650, -1500, -2000)
        event = {**odds_event(), "bookmakers": [{"key": "fanduel", "markets": [
            {"key": market, "outcomes": [
                {"name": side, "description": "Unknown Player", "point": i + .5, "price": price}
                for i, price in enumerate(prices) for side in ("Over", "Under")
            ]}
            for market in ("player_points", "player_points_alternate",
                           "player_shots_on_goal", "player_shots_on_goal_alternate")
        ]}]}
        grouped = props._parse_odds_outcomes(event)
        self.assertEqual(len(grouped), 12)
        self.assertEqual({quote["price"] for sides in grouped.values()
                          for quotes in sides.values() for quote in quotes}, {200, -145, -220})
        rows = self.pipeline._make_rows(self.target, nhl_game(), event, {}, {}, {})
        self.pipeline._retain_unmodeled(rows, nhl_game(), event, {}, self.target)
        self.assertEqual(len(rows), 12)
        self.assertEqual({row["american_odds"] for row in rows}, {200, -145, -220})
        self.pipeline._save_log([], rows)
        self.assertNotIn("-225", self.pipeline.log_path.read_text())

    def test_market_probability_and_edge_use_selected_quote(self):
        for odds, expected in ((-145, 145 / 245), (200, 1 / 3), (-220, 220 / 320)):
            with self.subTest(odds=odds):
                row = self.evaluate(odds=odds)
                self.assertAlmostEqual(row["market_probability"], expected, places=4)
                self.assertAlmostEqual(row["edge"], row["model_probability"] - expected, places=4)
        row = self.evaluate(odds=-145)
        result = props.RunResult(1, 0, 1, self.pipeline._qualifying_plays([row]), [], [], {}, 1, 0,
                                 evaluated_props=[row])
        path = Path(self.temp.name) / "results" / "README.md"
        props._write_report(path, self.target, result, True)
        self.assertIn("| 59.2% | +18.1% |", path.read_text())

    def test_sog_volume_rank_hit_rate_and_odds(self):
        self.assertEqual(self.sog(toi="16:30")["decision"], "PLAY")
        self.assertEqual(self.sog(toi="16:29")["decision"], "PASS")
        # 3.3 SOG/g has no projection cushion over 3.5 but clears 6/10.
        row = self.sog(point=3.5, shots=[4] * 6 + [2] + [4] + [1] + [3] + [4] * 6 + [3] * 4)
        self.assertEqual(row["decision"], "PLAY")
        self.assertEqual(self.sog(point=3.5, shots=([4] * 5 + [3] * 5) * 2)["decision"], "PASS")
        row = self.sog(shots=[2] * 20)
        self.assertEqual(row["block_code"], "BLOCKED_PASS_FIRST_OR_LOW_VOLUME")
        self.assertIn("6.0 SOG/60, #1 on team", row["reason"])
        for market in ("player_shots_on_goal", "player_shots_on_goal_alternate"):
            row = self.sog(market=market, odds=-210)
            self.assertEqual((row["decision"], row["tier"] == "PARLAY_ONLY"), ("PLAY", False))
            self.assertEqual(len(self.pipeline._qualifying_plays([row])), 1)
            self.assertEqual(self.sog(market=market, odds=-215)["tier"], "PARLAY_ONLY")
            for odds in (-211,):
                self.assertEqual(self.sog(market=market, odds=odds)["decision"], "PASS")
        self.assertEqual(self.sog(odds=-215, shots=[4] * 7 + [2] * 3 + [4] * 10)["decision"], "PASS")

    def test_club_stats_rank_is_top_two_in_either_rate(self):
        teammates = [(dict(self.player, id=i, firstName={"default": str(i)}), []) for i in (102, 103)]

        def club(own_toi, others):
            self.pipeline.club_stats["TOR"] = {
                101: {"gamesPlayed": 10, "shots": 40, "avgTimeOnIcePerGame": own_toi},
                **{pid: {"gamesPlayed": 10, "shots": shots, "avgTimeOnIcePerGame": toi}
                   for pid, (shots, toi) in zip((102, 103), others)},
            }
            return self.sog(teammates=teammates)

        row = club(1200, [(50, 1200), (50, 1200)])
        self.assertEqual((row["team_shot_rank"], row["decision"]), (3, "PASS"))
        self.assertIn("#3 on team", row["reason"])
        # Third in SOG/game but first in SOG/60.
        row = club(1100, [(50, 1800), (50, 1800)])
        self.assertEqual((row["team_shot_rank"], row["decision"]), (1, "PLAY"))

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
        blocked = self.evaluate(odds=-211)
        blocked.update(player="Blocked | Player", puck_drop="2026-03-07T23:00:00Z")
        result = props.RunResult(1, 0, 1, self.pipeline._qualifying_plays([play]), [[play, blocked]], [], {}, 2, 0,
                                 evaluated_props=[play, blocked])
        path = Path(self.temp.name) / "results" / "README.md"
        props._write_report(path, self.target, result, True)
        export = json.loads(path.with_name("daily_slate.json").read_text())
        self.assertEqual([row["decision"] for row in export], ["PASS", "PLAY"])
        self.assertEqual(set(export[0]), {
            "sport", "start_et", "team", "matchup", "player", "market", "line",
            "projection", "l10_hit_rate", "edge", "odds", "decision", "tier", "reason", "updated_at"})
        tables = [line for line in path.read_text().splitlines() if line.startswith("| ")]
        self.assertTrue(any("Team (Game)" in line and "Reason" in line for line in tables))
        self.assertTrue(all(line.count("|") == 11 for line in tables))
        self.assertIn("TOR (MTL @ TOR)", path.read_text())
        self.assertNotIn("Blocked &#124; Player", path.read_text())
        self.assertTrue(all(len(row["reason"]) <= 180 and "\n" not in row["reason"] for row in export))
        self.assertIn("| 10:30 PM |", path.read_text())

    def test_composite_is_continuous_and_does_not_veto_playable_prices(self):
        row = self.evaluate(odds=-220)
        score = props._composite_score(row)
        self.assertIsNotNone(score)
        self.assertGreater(props._composite_score({**row, "american_odds": -219}), score)
        self.assertGreater(props._composite_score({**row, "edge": row["edge"] + .01}), score)
        self.assertGreater(props._composite_score({**row, "average_toi_minutes": 21}), score)
        self.assertTrue(0 <= score <= 100)
        strong = {**row, "model_probability": .95, "edge": 5}
        self.assertTrue(self.pipeline._qualifying_plays([strong]))
        self.assertTrue(self.pipeline._qualifying_plays([{**strong, "available_for_individual": False}]))

    def test_individual_tiers_thresholds_caps_and_unique_players(self):
        base = self.evaluate()
        def candidate(player, probability, score, **changes):
            return {**base, "player_id": str(player), "model_probability": probability,
                    "test_score": score, "inferred_top_line": True,
                    "projected_total": 5.65, **changes}

        rows = [candidate(i, .75, 75 + i / 10) for i in range(10)]
        rows += [candidate(20 + i, .70, 68 + i / 10) for i in range(8)]
        rows += [
            candidate("below", .6999, 100),
            candidate(9, .7499, 99),
        ]
        with patch.object(props, "_composite_score", side_effect=lambda row: row["test_score"]):
            plays = self.pipeline._qualifying_plays(rows)
            for probability, score, expected in (
                (.6999, 100, None), (.70, 68, "STRONG LEAN"),
                (.7499, 68, "STRONG LEAN"), (.75, 75, "TOP PRIORITY"),
                (.75, 0, "TOP PRIORITY"), (.70, 0, "STRONG LEAN"),
            ):
                selected = self.pipeline._qualifying_plays([candidate("boundary", probability, score)])
                self.assertEqual(selected[0]["tier"] if selected else None, expected)
            for changes in ({"inferred_top_line": False, "inferred_pp1": False},
                            {"projected_total": None}, {"available_for_individual": False}):
                selected = self.pipeline._qualifying_plays([candidate("no-gate", .70, 0, **changes)])
                self.assertEqual(selected[0]["tier"], "STRONG LEAN")
        top = [row for row in plays if row["tier"] == "TOP PRIORITY"]
        lean = [row for row in plays if row["tier"] == "STRONG LEAN"]
        self.assertEqual((len(top), len(lean)), (8, 6))
        self.assertEqual(len({row["player_id"] for row in plays}), 14)
        self.assertEqual(top[0]["player_id"], "9")
        self.assertTrue(all(6 <= len(row["reason"].split()) <= 10 for row in plays))


if __name__ == "__main__":
    unittest.main()
