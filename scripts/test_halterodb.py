import json
import re
import unittest
from pathlib import Path

from generate_halterodb import generate

ROOT = Path(__file__).resolve().parents[1]
CONCORDIA = "2026-fap-nacional-concordia"


def athlete(key, country="Chile", sex="F"):
    return dict(id=key, country=country, sex=sex)


def result(key, person, meet, year=2026, country="Chile", snatch=(50, -55, 55), jerk=(70, 75, None), club=None):
    return dict(id=key, athlete=person, meet=meet, year=year, country=country, date=f"{year}-05-01",
                weight=60, home=country, club=club, snatch_attempts=list(snatch), clean_jerk_attempts=list(jerk))


class HalteroDBTests(unittest.TestCase):
    def setUp(self):
        self.athletes = [athlete(1), athlete(2, sex="M"), athlete(3, "Uruguay", "M"), athlete(4, "Argentina", None)]
        self.results = [
            result("a", 1, "cl-open"), result("b", 1, "cl-master"), result("c", 2, "cl-old", 1990),
            result("d", 3, CONCORDIA + "-uy", country="Uruguay"), result("e", 4, CONCORDIA, country="Argentina"),
            result("f", 3, "international-cup", country="Uruguay", snatch=(), jerk=())]

    def stats(self):
        return {s["id"]: s for s in generate(self.athletes, self.results)["stats"]}

    def test_counts(self):
        stats = self.stats()
        self.assertEqual(stats["athletes"]["value"], 4)
        self.assertEqual(stats["participation"]["context"], {"women": 1, "men": 2, "unknown": 1})
        self.assertIn("1 atletas sin", stats["participation"]["headline"])
        self.assertEqual(stats["active"]["value"], 3)
        self.assertEqual(stats["countries"]["context"]["groups"][0], {"name": "Chile", "count": 2})
        self.assertEqual((stats["results"]["value"], stats["results"]["context"]["currentYear"]), (6, 5))
        self.assertEqual((stats["history"]["value"], stats["history"]["context"]["yearsWithResults"]), (36, 2))

    def test_profiles_of_one_person_count_once(self):
        report = generate(self.athletes, self.results, [[3, 4, 999]])
        stats = {s["id"]: s for s in report["stats"]}
        self.assertEqual((stats["athletes"]["value"], stats["athletes"]["context"]["repeated"]), (3, 1))
        self.assertEqual(stats["participation"]["context"], {"women": 1, "men": 2, "unknown": 0})
        self.assertEqual(stats["active"]["value"], 2)
        self.assertEqual({g["name"]: g["count"] for g in stats["countries"]["context"]["groups"]},
                         {"Chile": 2, "Uruguay": 1})
        self.assertEqual(stats["results"]["value"], 6)
        with self.assertRaises(ValueError):
            generate(self.athletes, self.results, [[1, 2], [2, 3]])

    def test_competition_stored_twice_counts_once(self):
        stat = self.stats()["competitions"]
        self.assertEqual((stat["value"], stat["context"]["records"]), (4, 5))
        self.assertEqual({g["name"]: g["count"] for g in stat["context"]["groups"]},
                         {"Chile": 2, "Argentina": 1, "Internacionales": 1})
        self.results = [r for r in self.results if r["meet"] != CONCORDIA]
        with self.assertRaises(ValueError):
            self.stats()

    def test_clubs_merge_spellings_and_second_teams(self):
        clubs = [("Chile", "ASOC. DYNAMIS"), ("Chile", "Dynamis"), ("Chile", "N/A"), ("Chile", None),
                 ("Brasil", "IMF"), ("Brasil", "IMF - B"), ("Uruguay", "Dynamis")]
        self.results += [result(f"k{i}", 1, "cl-open", country=home, club=club)
                         for i, (home, club) in enumerate(clubs)]
        self.results.append(result("old", 1, "cl-old", 1990, club="ANCLA"))
        stat = self.stats()["clubs"]
        self.assertEqual((stat["value"], stat["scope"], stat["context"]["publishedNames"]), (3, "year", 6))
        self.assertEqual({g["name"]: g["count"] for g in stat["context"]["groups"]},
                         {"Chile": 1, "Brasil": 1, "Uruguay": 1})

    def test_repeated_performance_does_not_repeat_attempts(self):
        stat = self.stats()["attempts"]
        self.assertEqual(stat["value"], 4 * 5)
        self.assertEqual(stat["context"], {"made": 16, "missed": 4})

    def test_published_file_and_page_agree(self):
        report = json.loads((ROOT / "data/halterodb-wrapped-2026.json").read_text(encoding="utf-8"))
        page = (ROOT / "halterodb/index.html").read_text(encoding="utf-8")
        labels = page[page.index("const labels="):].split("\n", 1)[0]
        stats = {s["id"]: s for s in report["stats"]}
        self.assertEqual(len(stats), 9)
        for key, stat in stats.items():
            self.assertRegex(labels, rf"\b{key}:")
            self.assertIn(stat["scope"], report["scopes"])
            if stat["scope"] == "year":
                self.assertIn("2026", stat["headline"])
        for key in ("competitions", "countries", "clubs"):
            total = stats["athletes" if key == "countries" else key]["value"]
            self.assertEqual(sum(g["count"] for g in stats[key]["context"]["groups"]), total)
        published = {g["name"]: g["count"] for g in stats["clubs"]["context"]["groups"]}
        for name in ("Chile", "Uruguay"):
            country = json.loads((ROOT / f"data/{name.lower()}-wrapped-2026.json").read_text(encoding="utf-8"))
            self.assertEqual(published[name], next(s["value"] for s in country["stats"] if s["id"] == "clubs"))
        self.assertEqual(sum(stats["participation"]["context"].values()), stats["athletes"]["value"])
        self.assertNotRegex(page, re.compile(r"uruguay|chile|vuelve a|volvé", re.I))


if __name__ == "__main__":
    unittest.main()
