"""Build data/halterodb-wrapped-2026.json, the site-wide Wrapped. Read-only; every figure is computed."""
import json
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

from generate_chile import SAME_ATHLETES, attempts, club_key, merge, number, performances, query, rounded

DATA = Path(__file__).resolve().parents[1] / "data"
REPORT = DATA / "halterodb-wrapped-2026.json"
YEAR = 2026

# One competition stored once per country: the second record counts as the first.
SAME_COMPETITION = {"2026-fap-nacional-concordia-uy": "2026-fap-nacional-concordia"}
INTERNATIONAL = ("international-", "iwf-")
SECOND_TEAM = re.compile(r" - B$")

ATHLETES = """
SELECT row_to_json(t) FROM (
 SELECT a.id, k.name AS country,
        CASE WHEN a.gender IN ('F', 'Women') THEN 'F' WHEN a.gender IN ('M', 'Men') THEN 'M' END AS sex
 FROM athletes a JOIN countries k ON k.id = a.country_id ORDER BY a.id
) t
"""
RESULTS = """
SELECT row_to_json(t) FROM (
 SELECT r.id, r.athlete_id AS athlete, r.competition_id AS meet, c.year, k.name AS country,
        coalesce(c.competition_date::text, c.id) AS date, r.body_weight_kg AS weight,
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


def generate(athletes, results, same=()):
    if len({a["id"] for a in athletes}) != len(athletes):
        raise ValueError("Repeated athlete")
    profiles = len(athletes)
    athletes, person = merge(athletes, same)
    total = len(athletes)
    current = [r for r in results if r["year"] == YEAR]
    stats = []

    def add(key, headline, value, unit, scope, **context):
        stats.append(dict(id=key, headline=headline, value=value, unit=unit, scope=scope, context=context))

    countries = ranking(Counter(a["country"] for a in athletes))
    add("athletes", "Son personas distintas con resultados en HalteroDB. Ya descontamos "
        f"{number(profiles - total)} perfiles que parecen repetidos.",
        total, "athletes", "allTime", profiles=profiles, repeated=profiles - total)

    sexes = Counter(a["sex"] for a in athletes)
    unknown = sexes[None]
    add("participation", "Todos los atletas de la base." if not unknown else
        f"Hay {number(unknown)} atletas sin este dato.", total, "athletes", "allTime",
        women=sexes["F"], men=sexes["M"], unknown=unknown)

    meets = {}
    for r in current:
        meet = SAME_COMPETITION.get(r["meet"], r["meet"])
        if meet == r["meet"]:
            meets[meet] = "Internacionales" if meet.startswith(INTERNATIONAL) else r["country"]
    if {SAME_COMPETITION.get(r["meet"], r["meet"]) for r in current} != set(meets):
        raise ValueError("A repeated competition has lost its main record")
    add("competitions", f"Competencias de {YEAR} con resultados", len(meets), "competitions", "year",
        records=len({r["meet"] for r in current}), groups=ranking(Counter(meets.values())))

    active = len({person[r["athlete"]] for r in current})
    add("active", f"Compitieron al menos una vez en {YEAR}. Son el {number(rounded(Decimal(100 * active) / total, 1))} % "
        "de los atletas de la base.", active, "athletes", "year")

    add("countries", "Atletas por país", len(countries), "countries", "allTime", groups=countries)

    # Same spelling rules as the Chilean Wrapped; a club belongs to the country it is stored under.
    names = {(r["home"], r["club"]) for r in current if r["club"]}
    clubs = {(home, key) for home, name in names if (key := club_key(SECOND_TEAM.sub("", name)))}
    add("clubs", f"Clubes y asociaciones con resultados en {YEAR}", len(clubs), "clubs", "year",
        publishedNames=len(names), groups=ranking(Counter(home for home, _ in clubs)))

    add("results", f"Son los registros de atletas en competencias que guarda la base. {number(len(current))} corresponden a {YEAR}.",
        len(results), "results", "allTime", currentYear=len(current))

    lifts = [kg for r in performances(results) for kg in attempts(r) if kg]
    made = sum(kg > 0 for kg in lifts)
    add("attempts", f"Tenemos el detalle de cada uno: {number(made)} válidos y {number(len(lifts) - made)} fallidos.",
        len(lifts), "attempts", "allTime", made=made, missed=len(lifts) - made)

    first = min(r["year"] for r in results)
    add("history", f"Nuestro resultado más antiguo es de {first} y los más recientes, de {YEAR}.",
        YEAR - first, "years", "allTime", firstYear=first,
        yearsWithResults=len({r["year"] for r in results}))

    return {"schemaVersion": 1, "subject": "HalteroDB", "year": YEAR, "source": "PostgreSQL de HalteroDB",
            "scopes": {"allTime": "Todo el historial", "year": f"Solo {YEAR}"}, "stats": stats}


if __name__ == "__main__":
    report = generate(query(ATHLETES), query(RESULTS), json.loads(SAME_ATHLETES.read_text(encoding="utf-8")))
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    for stat in report["stats"]:
        print(stat["id"], stat["value"], "|", stat["headline"], "|", stat["context"])
