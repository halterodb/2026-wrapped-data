import unittest
from generate_progress import generate, sinclair


class ProgressTests(unittest.TestCase):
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
