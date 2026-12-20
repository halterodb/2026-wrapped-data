"""Generate Uruguay's GAMX Total podiums from the OSF Senior workbook."""
import json
import math
import sys
from decimal import Decimal, ROUND_HALF_UP
from statistics import NormalDist
from xml.etree import ElementTree
from zipfile import ZipFile

from generate_progress import REPORT, read_results

SOURCE = "https://osf.io/download/96hav/"


def parameters(path):
    tables = {}
    with ZipFile(path) as book:
        for sex, sheet in (("M", 2), ("F", 3)):
            xml = ElementTree.fromstring(book.read(f"xl/worksheets/sheet{sheet}.xml"))
            tables[sex] = {}
            for row in xml.findall(".//{*}row")[1:]:
                weight, *params = [c.findtext("{*}v") for c in row.findall("{*}c")[:4]]
                tables[sex][Decimal(weight).quantize(Decimal("0.1"))] = tuple(map(float, params))
    return tables


def gamx(total, params):
    mu, sigma, nu = params
    ratio = float(total) / mu
    if not nu:
        return 1000 + 100 * math.log(ratio) / sigma
    z = (ratio ** nu - 1) / (nu * sigma)
    limit = 1 / (sigma * abs(nu))
    normal = NormalDist()
    lower = normal.cdf(-limit) if nu > 0 else 0
    probability = (normal.cdf(z) - lower) / normal.cdf(limit)
    return 1000 + 100 * normal.inv_cdf(probability)


def podiums(rows, tables):
    best = {"F": {}, "M": {}}
    meets = {}
    for row in rows:
        if row["country"] != "UY" or row["year"] != 2026:
            continue
        key = row["athlete"], row["meet"]
        # read_results orders tied performances by ascending result ID.
        if key not in meets or (row["total"] or 0) > (meets[key]["total"] or 0):
            meets[key] = row
    count = 0
    for row in meets.values():
        if (row["total"] or 0) <= 0 or (row["weight"] or 0) <= 0:
            continue
        sex, athlete = row["sex"], row["athlete"]
        weight = Decimal(str(row["weight"])).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
        score = gamx(row["total"], tables[sex][weight])
        count += 1
        if athlete not in best[sex] or score > best[sex][athlete][0]:
            best[sex][athlete] = score, row
    print("Eligible rows:", count)
    for sex, entries in best.items():
        ranking = sorted(entries.values(), key=lambda item: -item[0])[:3]
        podium = [dict(name=r["name"], bodyWeightKg=float(r["weight"]),
                       totalKg=int(r["total"]), score=round(score, 2), competitionId=r["meet"])
                  for score, r in ranking]
        if podium:
            yield dict(id="gamx_" + sex.lower(),
                       headline="El mejor puntaje de cada atleta según su total y su peso corporal.",
                       value=podium[0]["score"], unit="gamx", scope="weighed",
                       context=dict(edition="Senior", sourceUrl=SOURCE, podium=podium))


if __name__ == "__main__":
    tables = parameters(sys.argv[1])
    # Cached reference results in cells I2 and I4 of the official calculator.
    for sex, weight, total, expected in (("M", "75", 350, 1130.769847149),
                                         ("F", "77.3", 200, 893.457380364)):
        if not math.isclose(gamx(total, tables[sex][Decimal(weight)]), expected, abs_tol=1e-6):
            raise ValueError("Unexpected GAMX workbook or scoring formula")
    cards = list(podiums(read_results(), tables))
    if len(cards) != 2:
        raise ValueError("Missing GAMX podium")
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    stats = [s for s in report["stats"] if not s["id"].startswith("gamx_")]
    index = next(i for i, s in enumerate(stats) if s["id"] == "sinclair_m") + 1
    stats[index:index] = cards
    report["stats"] = stats
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for card in cards:
        print([(r["name"], r["score"]) for r in card["context"]["podium"]])
