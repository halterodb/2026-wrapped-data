"""Build the 2026 Wrapped progress section offline from PostgreSQL."""
import json
import os
import subprocess
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP, localcontext
from pathlib import Path
from urllib.parse import urlsplit, unquote, parse_qs

REPORT = Path(__file__).resolve().parents[1] / "data/uruguay-wrapped-2026.json"
COEFFICIENTS = {
    "M": (Decimal("0.700767819"), Decimal("201.159")),
    "F": (Decimal("0.674107991"), Decimal("163.918")),
}
QUERY = """
SELECT row_to_json(t) FROM (
 SELECT r.country_id AS country, r.gender AS sex, r.athlete_id AS athlete,
        c.year, a.name, r.id, r.competition_id AS meet,
        r.total_kg AS total, r.body_weight_kg AS weight,
        r.club_id AS club_id, NULLIF(trim(cl.name), '') AS club
 FROM results r
 JOIN competitions c ON c.id = r.competition_id
 JOIN athletes a ON a.id = r.athlete_id
 LEFT JOIN clubs cl ON cl.id = r.club_id
 WHERE r.country_id = 'UY' AND c.year IN (2025, 2026) AND r.gender IN ('M','F')
 ORDER BY r.country_id, r.athlete_id, r.id
) t
"""


def read_results():
    url = urlsplit(os.environ["DATABASE_URL"])
    env = dict(os.environ, PGHOST=url.hostname, PGPORT=str(url.port or 5432),
               PGDATABASE=unquote(url.path[1:]), PGUSER=unquote(url.username),
               PGPASSWORD=unquote(url.password or ""), PGCLIENTENCODING="UTF8",
               PGOPTIONS="-c default_transaction_read_only=on",
               PGSSLMODE=parse_qs(url.query).get("sslmode", ["require"])[0])
    result = subprocess.run(["psql", "-X", "-w", "-At", "-v", "ON_ERROR_STOP=1",
                             "-c", QUERY], env=env, check=True, capture_output=True)
    return [json.loads(line, parse_float=Decimal) for line in result.stdout.splitlines()]


def sinclair(sex, total, weight):
    a, limit = COEFFICIENTS[sex]
    if weight >= limit:
        return Decimal(total)
    return Decimal(total) * Decimal(10) ** (a * (Decimal(weight) / limit).log10() ** 2)


def display(number):
    return float(number.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def performance(score, row):
    return dict(score=display(score), totalKg=float(row["total"]),
                bodyWeightKg=float(row["weight"]), competitionId=row["meet"])


def generate(rows):
    with localcontext() as ctx:
        ctx.prec = 40
        best = defaultdict(dict)
        countries = {}
        clubs = defaultdict(set)
        for r in rows:
            country, sex = r["country"], r["sex"]
            if country != "UY":
                continue
            countries.setdefault(country, {})
            if r["year"] == 2026 and r["club"]:
                clubs[country, sex, r["athlete"]].add(r["club"])
            if (r["total"] or 0) <= 0 or (r["weight"] or 0) <= 0:
                continue
            scores = best[country, sex, r["athlete"]]
            year = r["year"]
            score = sinclair(sex, r["total"], r["weight"])
            if year not in scores or score > scores[year][0]:
                scores[year] = (score, r)

        for country in countries:
            for sex in COEFFICIENTS:
                entrants = []
                comparable = 0
                for (nation, gender, athlete), years in best.items():
                    if (nation, gender) != (country, sex) or not {2025, 2026} <= years.keys():
                        continue
                    comparable += 1
                    old, previous = years[2025]
                    new, current = years[2026]
                    gain = new - old
                    if gain <= 0:
                        continue
                    percent = gain / old * 100
                    known = clubs[nation, gender, athlete]
                    club = current["club"] or (next(iter(known)) if len(known) == 1 else None)
                    entry = dict(name=current["name"], club=club,
                                 previous=performance(old, previous), current=performance(new, current),
                                 percent=display(percent), points=display(gain))
                    entrants.append((percent, gain, str(athlete), entry))
                rankings = dict(comparable=comparable, improved=len(entrants))
                for index, metric in enumerate(("percent", "points")):
                    ordered = sorted(entrants, key=lambda x: (-x[index], x[2]))
                    rankings[metric] = [dict(position=i, **x[3])
                                        for i, x in enumerate(ordered[:3], 1)]
                countries[country][sex] = rankings
    return countries


def update_participation(report, rows):
    season = report["scopes"]["season"]
    groups = {"F": set(), "M": set()}
    for row in rows:
        if row["country"] == "UY" and row["year"] == 2026 and row["meet"] in season:
            if row["athlete"] is None or row["sex"] not in groups:
                raise ValueError("Missing athlete or sex in season results")
            groups[row["sex"]].add(row["athlete"])
    stats = [s for s in report["stats"] if s["id"] != "participation"]
    index = next(i for i, s in enumerate(stats) if s["id"] == "athletes")
    total = stats[index]["value"]
    women, men = groups["F"], groups["M"]
    if not total or women & men or len(women | men) != total:
        raise ValueError("Participation breakdown disagrees with athlete count")
    stats.insert(index + 1, {
        "id": "participation",
        "headline": "Cada atleta cuenta una sola vez, aunque haya competido en varios torneos.",
        "value": total,
        "unit": "athletes",
        "scope": "season",
        "context": {"women": len(women), "men": len(men)},
    })
    report["stats"] = stats


def update_clubs(report, rows):
    season = report["scopes"]["season"]
    members = defaultdict(set)
    meets = defaultdict(set)
    represented = defaultdict(set)
    names = {}
    for row in rows:
        if row["country"] != "UY" or row["year"] != 2026 or row["meet"] not in season:
            continue
        club, athlete = row["club_id"], row["athlete"]
        if club is None or athlete is None or not row["club"]:
            continue
        names[club] = row["club"]
        members[club].add(athlete)
        meets[club].add(row["meet"])
        represented[athlete].add(club)
    if not members:
        raise ValueError("No 2026 Uruguay club entries")
    chart = next(stat for stat in report["stats"] if stat["id"] == "clubs")
    chart["value"] = len(members)
    chart["context"] = {
        "uniqueAthletes": len(represented),
        "multipleClubs": sum(len(ids) > 1 for ids in represented.values()),
        "clubs": [
            dict(name=names[k], athletes=len(members[k]),
                 competitionIds=[meet for meet in season if meet in meets[k]])
            for k in sorted(members, key=lambda k: (-len(members[k]), names[k]))
        ],
    }


if __name__ == "__main__":
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    rows = read_results()
    countries = generate(rows)
    update_participation(report, rows)
    update_clubs(report, rows)
    if report["country"] != "UY" or set(countries) != {"UY"}:
        raise SystemExit("Missing country in results")
    report["progress"] = {
        "title": "El progreso del año",
        "edition": "2025–2028",
        "method": "El rendimiento se compara teniendo en cuenta el peso corporal de cada atleta, para permitir una comparación más justa entre distintas categorías.",
        "awards": {
            "percent": {"title": "Revelaciones del año", "description": "Los atletas que más crecieron respecto a su propio rendimiento del año anterior."},
            "points": {"title": "Grandes avances del año", "description": "Los atletas que lograron el mayor aumento en su rendimiento deportivo."}
        },
        "countries": countries,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for country, sections in countries.items():
        for sex, section in sections.items():
            print(country, sex, section["comparable"], section["improved"])
            for metric in ("percent", "points"):
                print(metric, [(e["name"], e["club"], e[metric]) for e in section[metric]])
