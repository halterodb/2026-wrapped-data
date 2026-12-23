"""Build data/chile-wrapped-2026.json from PostgreSQL. Read-only; every figure is computed here."""
import json
import os
import re
import subprocess
import unicodedata
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from generate_progress import sinclair

DATA = Path(__file__).resolve().parents[1] / "data"
REPORT = DATA / "chile-wrapped-2026.json"
# Transcribed by hand from the FECHIPE record sheets: the only figures not taken from the database.
RECORDS = DATA / "chile-records-2026.json"
# Reviewed groups of profiles of the same person, main profile first; see docs/halterodb-wrapped-2026.md.
SAME_ATHLETES = RECORDS.with_name("halterodb-same-athletes.json")
YEAR = 2026
MONTHS = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre "
          "noviembre diciembre").split()

# The 2026 meets with Chilean results. A new meet in the database stops the generator
# until its name and place in the scopes have been reviewed.
MEETS = {
    "cl-2026-campeonato-nacional-open-zona-centro-somos-la-fuerza-de-chile": "Open Zona Centro",
    "cl-2026-open-puerto-montt": "Open Puerto Montt",
    "cl-2026-campeonato-nacional-ii-open-zona-sur-somos-la-fuerza-de-chile": "Open Zona Sur",
    "cl-2026-campeonato-nacional-iii-open-zona-norte-somos-la-fuerza-de-chile": "Open Zona Norte",
    "cl-2026-campeonato-nacional-sub-17": "Nacional Sub-17",
    "cl-2026-campeonato-nacional-de-clubes": "Nacional de Clubes",
    "cl-2026-campeonato-nacional-master": "Nacional Máster",
    "cl-2026-campeonato-guerreros-sakura": "Guerreros Sakura",
}

# Highest published estimate for the largest moai; see docs/chile-wrapped-2026.md.
MOAI = {
    "moai": "El Gigante",
    "moaiKg": 182000,
    "reference": "https://www.pbs.org/wgbh/nova/easter/civilization/giants.html",
}

# Reviewed spellings of the same club, keyed by the result of club_key().
CLUB_ALIASES = {
    "cautin": "el cautin",
    "halteros pto": "halteros puerto montt",
    "halteros pto montt": "halteros puerto montt",
    "gaman nunoa": "gaman",
    "chihuahual": "chicahual",
    "sportlive carahue": "carahue sport live",
    "halterofilia melipilla": "melipilla",
    "northern wolves equipo a": "northern wolves",
    "northern wolves equipo b": "northern wolves",
    "luis cruz martinez iquique": "lcm iquique",
    "kutral box": "kutral",
    "bullbox fit": "bullbox",
    "bullbox lift club": "bullbox",
    "bullbox lift box": "bullbox",
    "sakura box": "sakura fitness box",
}
NO_CLUB = {"independiente", "indep", "n a", "no aplica"}
CLUB_NAMES = {
    "el cautin": "El Cautín",
    "halteros puerto montt": "Halteros Puerto Montt",
    "gaman": "Gaman",
    "chicahual": "Chicahual",
    "carahue sport live": "Carahue Sport Live",
    "melipilla": "Melipilla",
    "northern wolves": "Northern Wolves",
    "lcm iquique": "LCM Iquique",
    "kutral": "Kutral",
    "bullbox": "Bullbox",
    "sakura fitness box": "Sakura Fitness Box",
    "valparaiso": "Valparaíso",
}
ACRONYMS = {"LP", "PR", "LCM", "UNAP", "AYC", "ATC", "DNT", "FYF", "CF", "J.G.", "IND"}
CLUB_PREFIX = re.compile(r"^(asociaci[oó]n|asoc\.?|club de|club|c\.) (?=\w)", re.I)

ROWS = """
SELECT row_to_json(t) FROM (
 SELECT r.id, r.competition_id AS meet, c.competition_date AS date,
        r.athlete_id AS athlete, r.full_name AS name, a.birth_year, r.gender AS sex,
        r.body_weight_kg AS weight, r.snatch_kg AS snatch, r.clean_jerk_kg AS clean_jerk,
        r.total_kg AS total, r.snatch_attempts, r.clean_jerk_attempts,
        r.club_id, NULLIF(trim(cl.name), '') AS club
 FROM results r
 JOIN competitions c ON c.id = r.competition_id
 JOIN athletes a ON a.id = r.athlete_id
 LEFT JOIN clubs cl ON cl.id = r.club_id
 WHERE r.country_id = 'CL' AND c.year = 2026
 ORDER BY c.competition_date, r.competition_id, r.id
) t
"""
HISTORY = """
SELECT row_to_json(t) FROM (
 SELECT a.id AS athlete, a.name, a.birth_year,
        CASE min(r.gender) WHEN 'Women' THEN 'F' WHEN 'Men' THEN 'M' ELSE min(r.gender) END AS sex,
        min(c.year) AS first_year
 FROM results r
 JOIN competitions c ON c.id = r.competition_id
 JOIN athletes a ON a.id = r.athlete_id
 WHERE r.country_id = 'CL' AND c.year <= 2026
 GROUP BY a.id
 ORDER BY a.id
) t
"""


def query(sql):
    url = urlsplit(os.environ["DATABASE_URL"])
    env = dict(os.environ, PGHOST=url.hostname, PGPORT=str(url.port or 5432),
               PGDATABASE=unquote(url.path[1:]), PGUSER=unquote(url.username),
               PGPASSWORD=unquote(url.password or ""), PGCLIENTENCODING="UTF8",
               PGSSLMODE=parse_qs(url.query).get("sslmode", ["require"])[0])
    # A connection pooler can ignore PGOPTIONS, so the transaction itself is read-only.
    result = subprocess.run(["psql", "-X", "-w", "-q", "-At", "-v", "ON_ERROR_STOP=1",
                             "-c", "BEGIN TRANSACTION READ ONLY", "-c", sql, "-c", "ROLLBACK"],
                            env=env, check=True, capture_output=True)
    return [json.loads(line, parse_float=Decimal) for line in result.stdout.splitlines()]


def plain(text):
    text = unicodedata.normalize("NFD", text.lower()).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def club_key(name):
    """Comparison key for a published club name, or None when there is no club."""
    key = plain(CLUB_PREFIX.sub("", name))
    key = CLUB_ALIASES.get(key, key)
    return None if key in NO_CLUB else key


def title(name):
    def word(match):
        text = match[0]
        if match.start() and text.lower() in ("de", "del"):
            return text.lower()
        return text.upper() if text.upper() in ACRONYMS else text[:1].upper() + text[1:].lower()
    return re.sub(r"[^\s/\-]+", word, name)


def club_name(key, published):
    if key in CLUB_NAMES:
        return CLUB_NAMES[key]
    name = CLUB_PREFIX.sub("", min(published, key=lambda n: (len(n), n)))
    return title(name) if name == name.upper() else name


def same_person(a, b):
    """Whether two profiles look like one person. Used only to avoid calling a known athlete new."""
    if a["sex"] != b["sex"]:
        return False
    if a["birth_year"] and b["birth_year"] and abs(a["birth_year"] - b["birth_year"]) > 1:
        return False
    first, second = sorted(plain(a["name"]).split()), sorted(plain(b["name"]).split())
    left, right = set(first), set(second)
    if len(left & right) >= 2 and (left <= right or right <= left):
        return True
    pair = SequenceMatcher(None, "".join(first), "".join(second))
    return pair.real_quick_ratio() > .86 and pair.quick_ratio() > .86 and pair.ratio() > .86


def merge(athletes, groups):
    """Return one profile per person and the person behind every profile. Ids that no longer exist are skipped."""
    ids = {a["id"] for a in athletes}
    listed = [i for group in groups for i in group]
    if len(set(listed)) != len(listed):
        raise ValueError("A profile is in two groups")
    person = {i: i for i in ids}
    for group in groups:
        group = [i for i in group if i in ids]
        person.update((i, group[0]) for i in group)
    return [a for a in athletes if person[a["id"]] == a["id"]], person


def unify(rows, history, groups):
    """Give every result to the person behind its profile and join the history of that person."""
    people, person = merge([dict(h, id=h["athlete"]) for h in history], groups)
    people = {p["id"]: p for p in people}
    for h in history:
        main = people[person[h["athlete"]]]
        main["first_year"] = min(main["first_year"], h["first_year"])
    rows = [dict(r, athlete=person[r["athlete"]], birth_year=people[person[r["athlete"]]]["birth_year"]) for r in rows]
    return rows, list(people.values())


def attempts(row):
    return (row["snatch_attempts"] or []) + (row["clean_jerk_attempts"] or [])


def performances(rows):
    """Drop a performance published again in a second championship held on the same dates."""
    seen, unique = set(), []
    for row in rows:
        key = (row["athlete"], row["date"], row["weight"], tuple(row["snatch_attempts"] or ()),
               tuple(row["clean_jerk_attempts"] or ()))
        if any(attempts(row)):
            if key in seen:
                continue
            seen.add(key)
        unique.append(row)
    return unique


def rounded(value, places):
    return float(Decimal(value).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def number(value):
    """Number with Chilean separators, such as 1.234,5."""
    text = f"{value:,}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text.translate(str.maketrans(",.", ".,"))


def listing(names):
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " y " + names[-1]


def kilos(value):
    return int(value) if value == int(value) else float(value)


def record_stats(records):
    """Summary and holder cards. Records never feed the figures calculated from results."""
    marks = records["marks"]
    titles = {(m["sex"], m["ageGroup"], m["category"], m["lift"]) for m in marks}
    if len(titles) != len(marks) or any(not m["date"].endswith(f"-{YEAR}") for m in marks):
        raise ValueError("Repeated record or record from another year")
    groups = list(dict.fromkeys(m["ageGroup"] for m in marks))
    athletes = {(m["athlete"], m["birthYear"]) for m in marks}
    stats = [dict(id="records_summary", headline=f"{len(athletes)} atletas lograron {len(marks)} récords "
                  f"nacionales en {YEAR}. Incluye solo las categorías {listing(g.lower() for g in groups)}.",
                  value=len(marks), unit="records", scope="records",
                  context=dict(athletes=len(athletes), ageGroups=groups, source=records["source"]))]
    for sex, division in (("F", "Femenino"), ("M", "Masculino")):
        # One card per sex, or one per age group when a single card would not fit the holders.
        own = [m for m in marks if m["sex"] == sex]
        parts = [own] if len({m["athlete"] for m in own}) <= 3 else [
            [m for m in own if m["ageGroup"] == g] for g in groups]
        parts = [p for p in parts if p]
        for index, part in enumerate(parts, 1):
            holders = {}
            for m in part:
                lines = holders.setdefault(m["athlete"], {})
                line = lines.setdefault((m["ageGroup"], m["category"], m["place"], m["date"]), [])
                line.append(dict(lift=m["lift"], kg=m["kg"]))
            stats.append(dict(
                id=f"records_{sex.lower()}{index}", headline=f"{len(part)} récords nacionales · {division.lower()}.",
                value=len(part), unit="records", scope="records", context=dict(
                    division=division + (f" · {index}/{len(parts)}" if len(parts) > 1 else ""), gender=sex,
                    holders=[dict(name=name, lines=[
                        dict(ageGroup=g, category=c, place=p, date=d, results=results)
                        for (g, c, p, d), results in lines.items()]) for name, lines in holders.items()])))
    return stats


def generate(rows, history, records):
    if {r["meet"] for r in rows} != set(MEETS):
        raise ValueError("The 2026 meets in the database differ from the reviewed list")
    if any(r["sex"] not in ("F", "M") for r in rows):
        raise ValueError("Missing sex in results")
    if len({(r["meet"], r["athlete"]) for r in rows}) != len(rows):
        raise ValueError("An athlete appears twice in a meet")
    dates = {r["meet"]: date.fromisoformat(r["date"]) for r in rows}
    season = sorted(MEETS, key=lambda m: (dates[m], m))
    with_weight = {r["meet"] for r in rows if (r["weight"] or 0) > 0}
    unique = performances(rows)
    valid = [r for r in unique if (r["total"] or 0) > 0]
    weighed = [r for r in valid if (r["weight"] or 0) > 0]
    athletes = {r["athlete"]: r for r in rows}
    total = len(athletes)
    stats = []

    def add(key, headline, value, unit, scope, **context):
        stats.append(dict(id=key, headline=headline, value=value, unit=unit, scope=scope, context=context))

    first, last = dates[season[0]], dates[season[-1]]
    add("athletes", f"Compitieron en {len(season)} torneos realizados en Chile, de "
        f"{MONTHS[first.month - 1]} a {MONTHS[last.month - 1]}.", total, "athletes", "season",
        entries=len(rows))

    women = {r["athlete"] for r in rows if r["sex"] == "F"}
    men = {r["athlete"] for r in rows if r["sex"] == "M"}
    if women & men:
        raise ValueError("An athlete has results in both divisions")
    add("participation", "Cada atleta cuenta una sola vez, aunque haya competido en varios torneos.",
        total, "athletes", "season", women=len(women), men=len(men))

    members, meets, published = defaultdict(set), defaultdict(set), defaultdict(set)
    represented = defaultdict(set)
    for r in rows:
        key = club_key(r["club"]) if r["club"] else None
        if key is None:
            continue
        members[key].add(r["athlete"])
        meets[key].add(r["meet"])
        published[key].add(r["club"])
        represented[r["athlete"]].add(key)
    clubs = [dict(name=club_name(k, published[k]), athletes=len(members[k]),
                  competitionIds=[m for m in season if m in meets[k]], publishedNames=sorted(published[k]))
             for k in members]
    clubs.sort(key=lambda c: (-c["athletes"], plain(c["name"])))
    if len({c["name"] for c in clubs}) != len(clubs):
        raise ValueError("Two clubs share a display name")
    add("clubs", f"Atletas por club · {YEAR}", len(clubs), "clubs", "season",
        uniqueAthletes=len(represented), withoutClub=total - len(represented),
        multipleClubs=sum(len(c) > 1 for c in represented.values()), clubs=clubs)

    profiles = {h["athlete"]: h for h in history}
    earlier = [h for h in history if h["first_year"] < YEAR]
    new = [profiles[a] for a in athletes if profiles[a]["first_year"] == YEAR]
    known = [p for p in new if any(same_person(p, h) for h in earlier)]
    fresh = len(new) - len(known)
    add("first_appearance", f"De los {number(total)} atletas de {YEAR}, {number(fresh)} aparecen por "
        "primera vez en nuestros registros.", fresh, "athletes", "season", participants=total,
        earliestRecordedYear=min(h["first_year"] for h in history),
        newProfiles=len(new), likelyKnown=len(known))

    births = [r["birth_year"] for r in athletes.values() if r["birth_year"]]
    add("generation_gap", f"La persona de mayor edad nació en {min(births)} y la más joven, en "
        f"{max(births)}. Ambas compitieron en {YEAR}.", max(births) - min(births), "years", "season",
        oldestBirthYear=min(births), youngestBirthYear=max(births), unknownBirthYear=total - len(births))

    for sex in "FM":
        best = max((r for r in valid if r["sex"] == sex), key=lambda r: r["total"])
        add(f"top_{sex.lower()}", f"{title(best['name'])} sumó {number(best['snatch'])} kg de arranque y "
            f"{number(best['clean_jerk'])} kg de envión en el {MEETS[best['meet']]}. "
            f"Es el mayor total de los {len(season)} torneos incluidos.", kilos(best["total"]),
            "kg", "allMeets", resultId=best["id"], competitionId=best["meet"],
            snatchKg=kilos(best["snatch"]), cleanJerkKg=kilos(best["clean_jerk"]))

    lifts = [kg for r in unique for kg in attempts(r) if kg]
    made = [kg for kg in lifts if kg > 0]
    add("success_rate", f"De {number(len(lifts))} intentos con resultado conocido, {number(len(made))} "
        "fueron válidos.", rounded(Decimal(100 * len(made)) / len(lifts), 1), "percent", "attempts",
        made=len(made), known=len(lifts))

    series = [s for r in unique for s in (r["snatch_attempts"], r["clean_jerk_attempts"]) if s and all(s)]
    third = sum(s[0] < 0 and s[1] < 0 and s[2] > 0 for s in series)
    add("third_try", f"En {number(third)} ocasiones, tras dos fallos, el tercer intento fue válido.",
        third, "lifts", "attempts")
    perfect = sum(len(attempts(r)) == 6 and all(kg and kg > 0 for kg in attempts(r)) for r in unique)
    add("perfect", f"En {number(perfect)} participaciones se lograron los seis levantamientos.",
        perfect, "starts", "attempts")

    double = sum(r["total"] >= 2 * r["weight"] for r in weighed)
    add("double_bodyweight", f"En {number(double)} de las {number(len(weighed))} participaciones con total y "
        "pesaje registrados se alcanzó al menos el doble del peso corporal.", double, "starts", "weighed",
        eligible=len(weighed))
    strong = max(weighed, key=lambda r: Decimal(r["total"]) / Decimal(r["weight"]))
    ratio = Decimal(strong["total"]) / Decimal(strong["weight"])
    add("relative_total", f"{title(strong['name'])} pesó {number(strong['weight'])} kg y sumó "
        f"{number(strong['total'])} kg. ¡Más de {int(ratio)} veces su peso!", rounded(ratio, 2),
        "multiple", "weighed", resultId=strong["id"], competitionId=strong["meet"],
        totalKg=kilos(strong["total"]), bodyWeightKg=float(strong["weight"]))

    with localcontext() as ctx:
        ctx.prec = 40
        for sex in "FM":
            best = {}
            for r in weighed:
                if r["sex"] == sex:
                    score = sinclair(sex, r["total"], r["weight"])
                    if r["athlete"] not in best or score > best[r["athlete"]][0]:
                        best[r["athlete"]] = (score, r)
            podium = sorted(best.values(), key=lambda x: (-x[0], x[1]["athlete"]))[:3]
            add(f"sinclair_{sex.lower()}", f"Las mejores marcas de los {len(with_weight)} torneos incluidos con pesaje.",
                rounded(podium[0][0], 2), "points", "weighed", edition="2025–2028",
                podium=[dict(name=title(r["name"]), bodyWeightKg=float(r["weight"]), totalKg=kilos(r["total"]),
                             score=rounded(s, 2), competitionId=r["meet"], resultId=r["id"]) for s, r in podium])

    stats += record_stats(records)
    combined = kilos(sum(r["total"] for r in valid))
    bars, rest = divmod(combined, 20)
    add("combined_total", f"Los {number(len(valid))} totales válidos equivalen a {number(bars)} barras de 20 kg"
        + (f" y {number(rest)} kg más." if rest else "."), combined, "kg", "allMeets", validTotals=len(valid))
    volume = kilos(sum(made))
    if volume <= MOAI["moaiKg"]:
        raise ValueError("The kilos no longer exceed the moai: choose another comparison")
    add("volume", f"Levantamos más que {MOAI['moai']}, el moái más grande de Rapa Nui, que pesaría hasta "
        f"{number(MOAI['moaiKg'] // 1000)} toneladas.", volume, "kg", "allMeets",
        recordedSuccesses=len(made), **MOAI)

    return {
        "schemaVersion": 1, "country": "CL", "year": YEAR,
        "source": "PostgreSQL de HalteroDB, con resultados publicados por FECHIPE y los organizadores",
        "scopes": {"season": season, "attempts": season, "allMeets": season,
                   "weighed": [m for m in season if m in with_weight], "records": []},
        "recordSource": records["source"],
        "meets": {m: MEETS[m] for m in season},
        "repeatedPerformances": len(rows) - len(unique),
        "stats": stats,
    }


if __name__ == "__main__":
    rows, history = unify(query(ROWS), query(HISTORY), json.loads(SAME_ATHLETES.read_text(encoding="utf-8")))
    report = generate(rows, history, json.loads(RECORDS.read_text(encoding="utf-8")))
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    for stat in report["stats"]:
        print(stat["id"], stat["value"], stat["unit"], "|", stat["headline"])
