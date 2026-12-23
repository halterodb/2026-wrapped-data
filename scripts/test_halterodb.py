import json
import re
import unittest
from pathlib import Path

from generate_halterodb import elephants, generate

ROOT = Path(__file__).resolve().parents[1]
CONCORDIA = "2026-fap-nacional-concordia"


def athlete(key, country="Chile", sex="F", born=2000):
    return dict(id=key, country=country, sex=sex, birth_year=born)


def result(key, person, meet, year=2026, country="Chile", snatch=(50, -55, 55), jerk=(70, 75, None), club=None,
           title="Torneo", total=130):
    return dict(id=key, athlete=person, meet=meet, title=title, year=year, total=total, country=country, date=f"{year}-05-01",
                weight=60, home=country, club=club, snatch_attempts=list(snatch), clean_jerk_attempts=list(jerk))


class HalteroDBTests(unittest.TestCase):
    def setUp(self):
        self.athletes = [athlete(1), athlete(2, sex="M"), athlete(3, "Uruguay", "M"), athlete(4, "Argentina", None)]
        self.results = [
            result("a", 1, "cl-open"), result("b", 1, "cl-master"), result("c", 2, "cl-old", 1990),
            result("d", 3, CONCORDIA + "-uy", country="Uruguay"), result("e", 4, CONCORDIA, country="Argentina"),
            result("f", 3, "international-cup", country="Uruguay", snatch=(), jerk=())]

    def setUpKilos(self):
        """Enough kilos in both periods for the comparison with elephants."""
        self.results += [result(f"big{year}", 2, f"cl-big-{year}", year, snatch=(60001,), jerk=()) for year in (1995, 2026)]

    def stats(self, same=()):
        """One entry per card and period, such as «countries.year»."""
        if not any(r["id"].startswith("big") for r in self.results):
            self.setUpKilos()
        found = {}
        for s in generate(self.athletes, self.results, same)["stats"]:
            found[s["id"]] = s
            found.update({f"{s['id']}.{period}": data for period, data in s.get("periods", {}).items()})
        return found

    def test_counts_in_both_periods(self):
        self.athletes.append(athlete(5, "Brasil", "F"))
        self.results.append(result("g", 5, "br-old", 1990, "Brasil"))
        stats = self.stats()
        self.assertEqual((stats["athletes"]["value"], stats["athletes"]["context"]["activeThisYear"]), (5, 4))
        self.assertEqual(stats["participation.allTime"]["context"], {"women": 2, "men": 2, "unknown": 1})
        self.assertEqual(stats["participation.year"]["context"], {"women": 1, "men": 2, "unknown": 1})
        self.assertEqual((stats["countries.year"]["value"], stats["countries.allTime"]["value"]), (3, 4))
        self.assertEqual(stats["countries.allTime"]["context"]["groups"][0], {"name": "Chile", "count": 2})
        self.assertEqual((stats["results.year"]["value"], stats["results.allTime"]["value"]), (6, 9))

    def test_profiles_of_one_person_count_once(self):
        stats = self.stats([[3, 4, 999]])
        self.assertEqual((stats["athletes"]["value"], stats["athletes"]["context"]["repeated"]), (3, 1))
        self.assertEqual(stats["participation.allTime"]["context"], {"women": 1, "men": 2, "unknown": 0})
        self.assertEqual(stats["athletes"]["context"]["activeThisYear"], 3)
        self.assertEqual({g["name"]: g["count"] for g in stats["countries.year"]["context"]["groups"]},
                         {"Chile": 2, "Uruguay": 1})
        self.assertEqual(stats["results.allTime"]["value"], 8)
        with self.assertRaises(ValueError):
            self.stats([[1, 2], [2, 3]])

    def test_performance_stored_under_two_profiles_counts_once(self):
        self.athletes.append(athlete(5))
        self.results.append(result("again", 5, "cl-open"))
        before, after = self.stats(), self.stats([[1, 5]])
        self.assertEqual(before["attempts.year"]["value"] - after["attempts.year"]["value"], 5)
        self.assertEqual(before["kilos.year"]["value"] - after["kilos.year"]["value"], 250)

    def test_competition_stored_twice_counts_once(self):
        for home in "ar", "cl":
            self.results.append(result(home, 2, f"iwf-{home}-1990-games", 1990, title="Pan-American GAMES"))
        self.results.append(result("other", 2, "iwf-cl-1990-open", 1990, title="Open"))
        stats = self.stats()
        year, every = stats["competitions.year"], stats["competitions.allTime"]
        self.assertEqual((year["value"], year["context"]["records"]), (5, 6))
        self.assertEqual({g["name"]: g["count"] for g in year["context"]["groups"]},
                         {"Chile": 3, "Argentina": 1, "Internacionales": 1})
        self.assertEqual({g["name"]: g["count"] for g in every["context"]["groups"]},
                         {"Chile": 5, "Argentina": 1, "Internacionales": 3})
        self.results = [r for r in self.results if r["meet"] != CONCORDIA]
        with self.assertRaises(ValueError):
            self.stats()

    def test_age_groups(self):
        born = [2016, 2011, 2010, 2009, 2008, 2006, 2005, 1992, 1991, 1947, None]
        self.athletes = [athlete(i, born=year) for i, year in enumerate(born)] + [athlete(99, born=2012)]
        self.results = [result(str(i), i, "cl-open") for i in range(len(born))]
        self.results.append(result("old", 99, "cl-old", 1990))
        self.athletes.append(athlete(100, born=1950))
        stat = self.stats([[10, 100]])["ages"]
        self.assertEqual([g["count"] for g in stat["context"]["groups"]], [2, 2, 2, 2, 3])
        self.assertEqual((stat["value"], stat["context"]["unknown"], stat["scope"]), (11, 0, "year"))
        self.assertIn("de 10 a 79 años", stat["headline"])
        self.assertEqual(self.stats()["ages"]["context"]["unknown"], 1)
        self.assertEqual(self.stats([[1, 9]])["ages"]["value"], 9)

    def test_totals_keep_the_best_of_each_person_this_year(self):
        self.athletes.append(athlete(5, sex="M"))
        self.results = [result("a", 1, "cl-open", total=100), result("b", 1, "cl-master", total=110.5),
                        result("c", 1, "cl-old", 1990, total=300), result("d", 2, "cl-open", total=150),
                        result("e", 5, "cl-master", total=140), result("f", 3, "cl-open", total=150),
                        result("g", 4, "cl-open", total=-1), result("h", 4, "cl-master", total=None),
                        result("i", 4, "cl-master", total=120)]
        stat = self.stats([[2, 5]])["compare"]
        self.assertEqual(stat["context"]["totals"], {"F": {"110.5": 1}, "M": {"150": 2}})
        self.assertEqual((stat["value"], stat["scope"]), (3, "year"))

    def test_elephants_never_weigh_more_than_the_kilos(self):
        self.assertEqual([elephants(kg) for kg in (60001, 119999, 120001, 377473)], [10, 10, 20, 60])
        for kg in 0, 59999, 60000:
            with self.assertRaises(ValueError):
                elephants(kg)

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

    def test_repeated_performance_does_not_repeat_attempts_or_kilos(self):
        stats = self.stats()
        self.assertEqual(stats["attempts.year"]["context"], {"made": 13, "missed": 3})
        self.assertEqual(stats["attempts.allTime"]["context"], {"made": 18, "missed": 4})
        self.assertEqual(stats["attempts.allTime"]["value"], 22)
        self.assertEqual((stats["kilos.year"]["value"], stats["kilos.allTime"]["value"]),
                         (3 * 250 + 60001, 4 * 250 + 2 * 60001))

    def test_published_file_and_page_agree(self):
        report = json.loads((ROOT / "data/halterodb-wrapped-2026.json").read_text(encoding="utf-8"))
        page = (ROOT / "halterodb/index.html").read_text(encoding="utf-8")
        labels = page[page.index("const labels="):].split("\n", 1)[0]
        stats = {s["id"]: s for s in report["stats"]}
        self.assertEqual(list(stats), ["athletes", "countries", "participation", "ages", "clubs", "competitions",
                                       "results", "attempts", "kilos", "compare"])
        self.assertEqual([key for key, stat in stats.items() if "periods" in stat],
                         ["countries", "participation", "competitions", "results", "attempts", "kilos"])
        views = []
        for key, stat in stats.items():
            self.assertRegex(labels, rf"\b{key}:")
            if "periods" in stat:
                self.assertEqual(list(stat["periods"]), ["year", "allTime"])
                year, every = stat["periods"].values()
                self.assertLessEqual(year["value"], every["value"])
                self.assertNotEqual(year["headline"], every["headline"])
            else:
                self.assertIn(stat["scope"], report["scopes"])
            views += [(key, period, data) for period, data in stat.get("periods", {stat["scope"]: stat}).items()]
        people = {"year": stats["athletes"]["context"]["activeThisYear"], "allTime": stats["athletes"]["value"]}
        for key, period, data in views:
            # The method belongs in the doc, not on the cards.
            self.assertNotRegex(data["headline"].lower(),
                                "perfil|repetid|duplicad|estima|descont|filtr|sin este dato|la base")
            if key in ("countries", "competitions", "clubs", "ages"):
                self.assertEqual(sum(g["count"] for g in data["context"]["groups"]),
                                 people[period] if key == "countries" else data["value"])
            if key == "participation":
                self.assertEqual(data["value"], people[period])
                self.assertEqual(sum(data["context"].values()), people[period])
            if key == "compare":
                self.assertEqual(set(data["context"]["totals"]), {"F", "M"})
                self.assertEqual(sum(n for group in data["context"]["totals"].values() for n in group.values()), data["value"])
                self.assertLessEqual(data["value"], people["year"])
            if key == "attempts":
                self.assertEqual(data["context"]["made"] + data["context"]["missed"], data["value"])
            if key == "kilos":
                self.assertGreater(data["value"], data["context"]["elephants"] * data["context"]["elephantKg"])
        self.assertEqual(stats["ages"]["value"] + stats["ages"]["context"]["unknown"], people["year"])
        published = {g["name"]: g["count"] for g in stats["clubs"]["context"]["groups"]}
        for name in ("Chile", "Uruguay"):
            country = json.loads((ROOT / f"data/{name.lower()}-wrapped-2026.json").read_text(encoding="utf-8"))
            self.assertEqual(published[name], next(s["value"] for s in country["stats"] if s["id"] == "clubs"))
        self.assertNotRegex(page, re.compile(r"uruguay|chile|vuelve a|volvé", re.I))


if __name__ == "__main__":
    unittest.main()
