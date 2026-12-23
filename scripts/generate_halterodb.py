"""Build data/halterodb-wrapped-2026.json, the site-wide Wrapped. Read-only; every figure is computed."""
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

from generate_chile import SAME_ATHLETES, attempts, club_key, kilos, listing, merge, number, performances, plain, query

DATA = Path(__file__).resolve().parents[1] / "data"
REPORT = DATA / "halterodb-wrapped-2026.json"
YEAR = 2026

# One competition stored once per country: the second record counts as the first.
SAME_COMPETITION = {"2026-fap-nacional-concordia-uy": "2026-fap-nacional-concordia"}
INTERNATIONAL = ("international-", "iwf-")
SECOND_TEAM = re.compile(r" - B$")
ELEPHANT_KG = 6000  # Average adult male African savanna elephant; source in the doc.
# Age reached in 2026. Same limits as the categories published by the sources; Máster starts at 35.
AGES = [("Sub-15", "hasta 15", 0), ("Sub-17", "16–17", 16), ("Juvenil", "18–20", 18), ("Adulto", "21–34", 21),
        ("Máster", "35+", 35)]
ORDER = ["athletes", "countries", "participation", "ages", "clubs", "competitions", "results", "attempts", "kilos",
         "compare"]

ATHLETES = """
SELECT row_to_json(t) FROM (
 SELECT a.id, k.name AS country, a.birth_year,
        CASE WHEN a.gender IN ('F', 'Women') THEN 'F' WHEN a.gender IN ('M', 'Men') THEN 'M' END AS sex
 FROM athletes a JOIN countries k ON k.id = a.country_id ORDER BY a.id
) t
"""
RESULTS = """
SELECT row_to_json(t) FROM (
 SELECT r.id, r.athlete_id AS athlete, r.competition_id AS meet, c.name AS title, c.year, k.name AS country,
        coalesce(c.competition_date::text, c.id) AS date, r.body_weight_kg AS weight, r.total_kg AS total,
        r.snatch_attempts, r.clean_jerk_attempts, o.name AS home, NULLIF(trim(cl.name), '') AS club
 FROM results r
 JOIN competitions c ON c.id = r.competition_id
 JOIN countries k ON k.id = c.country_id
 JOIN countries o ON o.id = r.country_id
 LEFT JOIN clubs cl ON cl.id = r.club_id
 WHERE c.year <= 2026
 ORDER BY r.id
) t
"""


def ranking(counter):
    return [dict(name=name, count=count) for name, count in
            sorted(counter.items(), key=lambda item: (-item[1], item[0]))]


def birth_years(athletes, person):
    """The year in the main profile or, if it has none, in another profile of the same person."""
    years = {}
    for a in sorted(athletes, key=lambda a: person[a["id"]] != a["id"]):
        if a["birth_year"]:
            years.setdefault(person[a["id"]], a["birth_year"])
    return years


def competitions(results):
    """Competitions per country, or «Internacionales», counting once an event stored for several countries."""
    meets = {}
    for r in results:
        if r["meet"].startswith(INTERNATIONAL):
            meets[r["date"], plain(r["title"])] = "Internacionales"
        elif r["meet"] not in SAME_COMPETITION:
            meets[r["meet"]] = r["country"]
    if any(SAME_COMPETITION.get(r["meet"], r["meet"]) not in meets for r in results
           if not r["meet"].startswith(INTERNATIONAL)):
        raise ValueError("A repeated competition has lost its main record")
    return ranking(Counter(meets.values()))


def elephants(volume):
    """Tens of elephants that weigh less than the kilos lifted."""
    count = int(volume / ELEPHANT_KG) // 10 * 10
    if count < 10 or count * ELEPHANT_KG >= volume:
        raise ValueError("The kilos no longer exceed the elephants: choose another comparison")
    return count


def generate(athletes, results, same=()):
    if len({a["id"] for a in athletes}) != len(athletes):
        raise ValueError("Repeated athlete")
    everyone, person = merge(athletes, same)
    births = birth_years(athletes, person)
    dates = {r["meet"]: r["date"] for r in results}
    results = [dict(r, athlete=person[r["athlete"]], date=dates.get(SAME_COMPETITION.get(r["meet"]), r["date"]))
               for r in results]
    current = [r for r in results if r["year"] == YEAR]
    competed = {r["athlete"] for r in current}
    active = [a for a in everyone if a["id"] in competed]
    first = min(r["year"] for r in results)
    stats = []

    def view(headline, value, **context):
        return dict(headline=headline, value=value, context=context)

    def add(key, unit, scope, *args, **context):
        stats.append(dict(id=key, unit=unit, scope=scope, **view(*args, **context)))

    def add_both(key, unit, build):
        """A card with both periods: build receives the athletes, the results and whether they are from this year."""
        stats.append(dict(id=key, unit=unit, scope="both", periods=dict(
            year=build(active, current, True), allTime=build(everyone, results, False))))

    def countries(people, _, now):
        groups = ranking(Counter(a["country"] for a in people))
        names = listing(g["name"] for g in groups)
        return view(f"{names}, en la tarima de {YEAR}." if now else f"{names}, juntos en un mismo lugar.",
                    len(groups), chart=f"{len(groups)} países", groups=groups)

    def participation(people, _, now):
        sexes = Counter(a["sex"] for a in people)
        return view(f"Mujeres y hombres que compitieron en {YEAR}." if now else
                    "Mujeres y hombres que hacen la historia de este deporte.",
                    len(people), women=sexes["F"], men=sexes["M"], unknown=sexes[None])

    def meets(_, rows, now):
        groups = competitions(rows)
        return view("Torneos nacionales e internacionales que marcaron el año." if now else
                    f"Torneos nacionales e internacionales de {first} a {YEAR}.", sum(g["count"] for g in groups),
                    chart=f"Competencias de {YEAR}" if now else f"Competencias desde {first}",
                    records=len({r["meet"] for r in rows}), groups=groups)

    def published(_, rows, now):
        return view(f"Resultados de {YEAR} para volver a encontrarlos cuando quieras." if now else
                    "Resultados guardados para volver a encontrarlos cuando quieras.", len(rows))

    def lifts(rows):
        return [kg for r in performances(rows) for kg in attempts(r) if kg]

    def tries(_, rows, now):
        every = lifts(rows)
        made = sum(kg > 0 for kg in every)
        return view(f"{number(made)} válidos y {number(len(every) - made)} fallidos: cada intento cuenta.",
                    len(every), made=made, missed=len(every) - made)

    def volume(_, rows, now):
        total = kilos(sum(Decimal(str(kg)) for kg in lifts(rows) if kg > 0))
        count = elephants(total)
        return view(f"Como levantar más de {number(count)} elefantes africanos de {ELEPHANT_KG // 1000} toneladas.",
                    total, elephants=count, elephantKg=ELEPHANT_KG)

    add("athletes", "athletes", "allTime",
        f"Atletas de {len({a['country'] for a in everyone})} países con su historia en HalteroDB.", len(everyone),
        profiles=len(athletes), repeated=len(athletes) - len(everyone), activeThisYear=len(active))
    add_both("countries", "countries", countries)
    add_both("participation", "athletes", participation)

    # Only this year: over a career, the same person goes through several groups.
    ages = [YEAR - births[a["id"]] for a in active if a["id"] in births]
    groups = Counter(next(name for name, _, start in reversed(AGES) if age >= start) for age in ages)
    add("ages", "athletes", "year", f"Atletas de {min(ages)} a {max(ages)} años compitieron en {YEAR}.", len(ages),
        chart=f"Grupos de edad en {YEAR}", unknown=len(active) - len(ages),
        groups=[dict(name=name, range=limits, count=groups[name]) for name, limits, _ in AGES])

    # Same spelling rules as the Chilean Wrapped; a club belongs to the country it is stored under.
    names = {(r["home"], r["club"]) for r in current if r["club"]}
    clubs = {(home, key) for home, name in names if (key := club_key(SECOND_TEAM.sub("", name)))}
    add("clubs", "clubs", "year", f"Los equipos detrás de los levantamientos de {YEAR}.", len(clubs),
        chart=f"Clubes y asociaciones con resultados en {YEAR}",
        publishedNames=len(names), groups=ranking(Counter(home for home, _ in clubs)))

    add_both("competitions", "competitions", meets)
    add_both("results", "results", published)
    add_both("attempts", "attempts", tries)
    add_both("kilos", "kg", volume)

    # How many athletes have each total, by sex, so that the page can place a visitor among them. No names.
    best, sex = {}, {a["id"]: a["sex"] for a in active}
    for r in current:
        if sex[r["athlete"]] and (r["total"] or 0) > 0:
            best[r["athlete"]] = max(best.get(r["athlete"], 0), kilos(Decimal(str(r["total"]))))
    totals = {}
    for key, total in sorted(best.items(), key=lambda item: item[1]):
        group = totals.setdefault(sex[key], {})
        group[str(total)] = group.get(str(total), 0) + 1
    add("compare", "athletes", "year", f"Escribe tus mejores marcas y descubre a cuántos atletas de {YEAR} superarías.",
        len(best), totals=totals)

    # From the people, to where they train and compete, to what they lift, to the visitor.
    stats.sort(key=lambda stat: ORDER.index(stat["id"]))
    return {"schemaVersion": 2, "subject": "HalteroDB", "year": YEAR, "source": "PostgreSQL de HalteroDB",
            "scopes": {"allTime": "Todo el historial", "year": f"Solo {YEAR}"}, "stats": stats}


if __name__ == "__main__":
    report = generate(query(ATHLETES), query(RESULTS), json.loads(SAME_ATHLETES.read_text(encoding="utf-8")))
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    for stat in report["stats"]:
        for period, data in stat.get("periods", {stat["scope"]: stat}).items():
            print(stat["id"], period, data["value"], "|", data["headline"], "|", data["context"])
