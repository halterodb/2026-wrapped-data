import unittest
from generate_progress import generate, sinclair, update_clubs, update_participation


class ProgressTests(unittest.TestCase):
    def test_unique_season_participation(self):
        report = {"scopes": {"season": ["a", "b"]}, "stats": [{"id": "athletes", "value": 2}]}
        row = dict(country="UY", year=2026, meet="a", athlete=1, sex="F")
        rows = [row, dict(row, meet="b"), dict(row, athlete=2, sex="M"),
                dict(row, athlete=3, year=2025), dict(row, athlete=4, meet="other")]
        for _ in range(2):
            update_participation(report, rows)
        self.assertEqual(len(report["stats"]), 2)
        self.assertEqual(report["stats"][1]["context"], {"women": 1, "men": 1})
        with self.assertRaises(ValueError):
            update_participation(report, rows + [dict(row, sex="M")])

    def test_only_2026_season_clubs(self):
        report = {"scopes": {"season": ["a", "b"]}, "stats": [{"id": "clubs"}]}
        row = dict(country="UY", year=2026, meet="a", athlete=1, club_id=10, club="A")
        update_clubs(report, [row, row, dict(row, meet="b"), dict(row, athlete=2),
                              dict(row, year=2025, club_id=11, club="Old"),
                              dict(row, country="AR", club_id=12, club="Foreign"),
                              dict(row, meet="other", club_id=13, club="Other")])
        chart = report["stats"][0]
        self.assertEqual(chart["value"], 1)
        self.assertEqual(chart["context"]["clubs"], [
            dict(name="A", athletes=2, competitionIds=["a", "b"])])

    def test_selection_and_ranking(self):
        rows = []
        def result(name, year, total, sex="M", weight=210, country="UY"):
            rows.append(dict(name=name, athlete=name, year=year, total=total,
                             sex=sex, weight=weight, country=country, club="Club", meet="Test"))

        for name, old, new in [("A", 100, 120), ("B", 200, 230), ("C", 90, 90),
                               ("D", 100, 95), ("E", 0, 80)]:
            result(name, 2025, old)
            result(name, 2026, new)
        result("A", 2026, 115)
        result("A", 2026, 500, weight=None)
        result("B", 2026, 500, country="AR")
        result("Missing", 2026, 300)
        result("F", 2025, 100, "F", 60)
        result("F", 2026, 105, "F", 60)
        result("F", 2026, 110, "F", 85)
        rankings = generate(rows)
        self.assertEqual(list(rankings), ["UY"])
        men = rankings["UY"]["M"]
        self.assertEqual([x["name"] for x in men["percent"]], ["A", "B"])
        self.assertEqual([x["name"] for x in men["points"]], ["B", "A"])
        self.assertEqual(men["points"][0]["points"], 30)
        women = rankings["UY"]["F"]["percent"]
        self.assertEqual(len(women), 1)
        self.assertEqual(women[0]["current"]["totalKg"], 105)
        self.assertEqual(women[0]["percent"], 5)

    def test_unrounded_order_and_cap(self):
        rows = [dict(name=str(i), athlete=i, year=y, total=100 if y==2025 else 110+i/100,
                     sex="F", weight=170, country="UY", club=None, meet="Test")
                for i in range(4) for y in (2025, 2026)]
        top = generate(rows)["UY"]["F"]["points"]
        self.assertEqual([e["name"] for e in top], ["3", "2", "1"])
        self.assertEqual([e["points"] for e in top], [10, 10, 10])
        self.assertEqual(round(float(sinclair("M",261,64.8)),2),385.70)
        self.assertEqual(round(float(sinclair("F",190,68.48)),2),237.47)
