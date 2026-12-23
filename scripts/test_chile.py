import json
import re
import unittest
from decimal import Decimal
from pathlib import Path

import generate_chile as chile

ROOT = Path(__file__).resolve().parents[1]
SUB17 = "cl-2026-campeonato-nacional-sub-17"
CLUBS = "cl-2026-campeonato-nacional-de-clubes"
MASTER = "cl-2026-campeonato-nacional-master"

RECORDS = dict(source="FECHIPE", marks=[
    dict(sex="M", ageGroup=g, category="75", lift=lift, kg=kg, athlete=name, birthYear=2000,
         club="Club", place="Lugar", date="01-02-2026")
    for g, lift, kg, name in [("Adulto", "Arranque", 900, "A"), ("Adulto", "Total", 990, "A"),
                              ("Adulto", "Envión", 950, "B"), ("Juvenil", "Total", 800, "C"),
                              ("Juvenil", "Envión", 700, "D")]])


def row(athlete, meet=SUB17, sex="F", snatch=(50, 55, 60), jerk=(70, 75, 80), weight=60, **extra):
    best = [max([kg for kg in lift if kg and kg > 0], default=None) for lift in (snatch, jerk)]
    return dict(dict(
        id=f"{meet}:{athlete}", meet=meet, date="2026-10-22", athlete=athlete, name=f"Atleta {athlete}",
        birth_year=2000, sex=sex, weight=weight, snatch=best[0], clean_jerk=best[1],
        total=sum(best) if all(best) else None, snatch_attempts=list(snatch),
        clean_jerk_attempts=list(jerk), club_id=1, club="CLUB ALFA"), **extra)


class ChileTests(unittest.TestCase):
    def setUp(self):
        self.saved = chile.MEETS, chile.MOAI
        chile.MEETS = {SUB17: "Sub-17", CLUBS: "Clubes", MASTER: "Máster"}

    def tearDown(self):
        chile.MEETS, chile.MOAI = self.saved

    def report(self, rows, history=(), margin=1):
        volume = sum(kg for r in chile.performances(rows) for kg in chile.attempts(r) if kg and kg > 0)
        chile.MOAI = dict(moai="Moái", moaiKg=volume - margin, reference="")
        known = {h["athlete"] for h in history}
        history = list(history) + [
            dict(athlete=a, name=f"Nueva {a}", birth_year=2000, sex="F", first_year=2026)
            for a in {r["athlete"] for r in rows} - known]
        result = chile.generate(rows, history, RECORDS)
        return result, {s["id"]: s for s in result["stats"]}

    def test_same_performance_in_two_championships_counts_once(self):
        rows = [row(1, CLUBS), row(1, MASTER), row(2, SUB17, "M", (-90, -90, 90), (100, -110, None)),
                row(3, SUB17, "M", (-90, -90, -90), (None, None, None))]
        report, stats = self.report(rows)
        self.assertEqual(report["repeatedPerformances"], 1)
        self.assertEqual(stats["athletes"]["value"], 3)
        self.assertEqual(stats["perfect"]["value"], 1)
        self.assertEqual(stats["third_try"]["value"], 1)
        self.assertEqual(stats["success_rate"]["context"], {"made": 8, "known": 14})
        self.assertEqual(stats["volume"]["value"], 390 + 90 + 100)
        self.assertEqual(stats["combined_total"]["value"], 140 + 190)
        self.assertEqual(stats["double_bodyweight"]["context"]["eligible"], 2)

    def test_volume_must_exceed_the_moai(self):
        rows = [row(1), row(2, CLUBS, "M"), row(3, MASTER)]
        self.assertEqual(self.report(rows)[1]["volume"]["value"], 1170)
        for margin in (0, -1):
            with self.assertRaises(ValueError):
                self.report(rows, margin=margin)

    def test_unweighed_results_stay_out_of_body_weight_cards(self):
        rows = [row(1), row(2, CLUBS, "M"), row(3, MASTER, "M", jerk=(150, 160, 200), weight=None)]
        report, stats = self.report(rows)
        self.assertEqual(report["scopes"]["weighed"], [CLUBS, SUB17])
        self.assertEqual(stats["top_m"]["value"], 260)
        self.assertEqual([p["totalKg"] for p in stats["sinclair_m"]["context"]["podium"]], [140])

    def test_rejects_unreviewed_or_inconsistent_rows(self):
        rows = [row(1), row(2, CLUBS, "M"), row(3, MASTER)]
        for bad in (rows[:2], rows + [row(4, "other")], rows + [row(4, sex=None)],
                    rows + [row(1)], rows + [row(1, CLUBS, "M")]):
            with self.assertRaises(ValueError):
                self.report(bad)

    def test_clubs_group_spellings_and_skip_missing_clubs(self):
        rows = [row(1, club="CAUTIN"), row(1, CLUBS, club="ASOCIACION EL CAUTIN", weight=61),
                row(2, MASTER, "M", club="N/A"), row(3, club="INDEP."), row(4, club="ÑUBLE")]
        clubs = self.report(rows)[1]["clubs"]
        self.assertEqual([(c["name"], c["athletes"]) for c in clubs["context"]["clubs"]],
                         [("El Cautín", 1), ("Ñuble", 1)])
        self.assertEqual(clubs["context"]["withoutClub"], 2)

    def test_profiles_of_one_person_are_unified(self):
        profile = lambda key, year: dict(athlete=key, name=f"Persona {key}", birth_year=1980 + key, sex="F", first_year=year)
        history = [profile(1, 2026), profile(4, 2023), profile(2, 2026), profile(3, 2026)]
        rows = [row(1), row(4, CLUBS, birth_year=1984, weight=59), row(2, CLUBS, "M"), row(3, MASTER)]
        rows, history = chile.unify(rows, history, [[1, 4, 999]])
        self.assertEqual({h["athlete"]: h["first_year"] for h in history}, {1: 2023, 2: 2026, 3: 2026})
        stats = self.report(rows, history)[1]
        self.assertEqual(stats["athletes"]["value"], 3)
        self.assertEqual(stats["first_appearance"]["context"]["newProfiles"], 2)
        self.assertEqual(stats["generation_gap"]["context"]["youngestBirthYear"], 1983)
        self.assertEqual(len(stats["sinclair_f"]["context"]["podium"]), 2)
        with self.assertRaises(ValueError):
            self.report(rows + [row(1, CLUBS)], history)

    def test_likely_known_athlete_is_not_new(self):
        old = dict(athlete=9, name="PEREZ SOTO Ana Maria", birth_year=2001, sex="F", first_year=2024)
        new = dict(athlete=1, name="Ana Pérez", birth_year=2000, sex="F", first_year=2026)
        rows = [row(1), row(2, CLUBS, "M"), row(3, MASTER)]
        first = self.report(rows, [old, new])[1]["first_appearance"]
        self.assertEqual((first["value"], first["context"]["likelyKnown"]), (2, 1))
        self.assertFalse(chile.same_person(new, dict(old, birth_year=1990)))
        self.assertFalse(chile.same_person(new, dict(old, sex="M")))
        self.assertTrue(chile.same_person(dict(new, name="Giuliana NAVARRO MC FARLAN"),
                                          dict(old, name="Navarro Mc-Farlan Guilliana")))

    def test_records_stay_apart_from_results(self):
        stats = self.report([row(1), row(2, CLUBS, "M"), row(3, MASTER)])[1]
        self.assertEqual(stats["top_m"]["value"], 140)
        self.assertEqual((stats["records_summary"]["value"],
                          stats["records_summary"]["context"]["athletes"]), (5, 4))
        self.assertIn("adulto y juvenil", stats["records_summary"]["headline"])
        self.assertNotIn("records_f1", stats)
        first = stats["records_m1"]["context"]
        self.assertEqual(first["division"], "Masculino · 1/2")
        self.assertEqual([len(line["results"]) for line in first["holders"][0]["lines"]], [2])
        for bad in (RECORDS["marks"][:1] * 2, [dict(RECORDS["marks"][0], date="01-02-2025")]):
            with self.assertRaises(ValueError):
                chile.record_stats(dict(RECORDS, marks=bad))

    def test_text_formats(self):
        self.assertEqual(chile.number(185227), "185.227")
        self.assertEqual(chile.number(Decimal("65.30")), "65,3")
        self.assertEqual(chile.number(Decimal("100")), "100")
        self.assertEqual(chile.title("Valeria SILVA de la CRUZ-ROJAS"), "Valeria Silva de La Cruz-Rojas")
        self.assertEqual(chile.listing(["a", "b", "c"]), "a, b y c")

    def test_published_file_and_page_agree(self):
        report = json.loads((ROOT / "data/chile-wrapped-2026.json").read_text(encoding="utf-8"))
        page = (ROOT / "chile/index.html").read_text(encoding="utf-8")
        labels = page[page.index("const labels="):].split("\n", 1)[0]
        stats = {s["id"]: s for s in report["stats"]}
        for key, stat in stats.items():
            if "holders" not in stat["context"]:
                self.assertRegex(labels, rf"\b{key}\b")
            self.assertIn(stat["scope"], report["scopes"])
        self.assertEqual(set(report["meets"]), set(report["scopes"]["season"]))
        split = stats["participation"]["context"]
        self.assertEqual(split["women"] + split["men"], stats["athletes"]["value"])
        for sex in "fm":
            scores = [p["score"] for p in stats[f"sinclair_{sex}"]["context"]["podium"]]
            self.assertEqual(scores, sorted(scores, reverse=True))
            self.assertEqual(stats[f"sinclair_{sex}"]["value"], scores[0])
        self.assertNotRegex(page + json.dumps(report), re.compile("uruguay|es-UY|FUP|avión|boeing|aircraft", re.I))


if __name__ == "__main__":
    unittest.main()
