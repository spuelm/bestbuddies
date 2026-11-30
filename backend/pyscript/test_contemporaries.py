import json
from pylib.utils import measure_runtime
from pylib.jsonl_writer import ensure_all_directories
import pylib.config as cfg
from collections import defaultdict

INPUT_FILE = cfg.RESULT_PHASE_6_FILE
INDEX_FILE = cfg.CENTURY_INDEX_FILE
PEOPLE_FILE = INPUT_FILE
ROOT_PERSON_QID = "Q5879"  # Goethe


# ROOT_PERSON_QID = "Q37030"  # Thomas Mann
def overlap_years(person_a, person_b):
    start = max(person_a["birthYear"], person_b["birthYear"])
    end = min(person_a["deathYear"], person_b["deathYear"])
    return end - start


def find_contemporaries(target_qid, people_by_qid, century_index, options=None):
    if options is None:
        options = {}
    target = people_by_qid.get(target_qid)
    if not target:
        raise ValueError(f"Person {target_qid} nicht gefunden")
    target_age = target["deathYear"] - target["birthYear"]
    min_overlap = options.get("minOverlapYears", 10)
    candidate_ids = set()
    for century in target.get("centuries", []):
        candidates = century_index.get(str(century), [])
        for qid in candidates:
            candidate_ids.add(qid)
    result = []
    for qid in candidate_ids:
        if qid == target_qid:
            continue
        person = people_by_qid.get(qid)
        if not person:
            continue
        if person.get("birthYear") is None:
            continue
        if person.get("deathYear") is None:
            continue
        overlap = overlap_years(target, person)
        if overlap < min_overlap:
            continue
        result.append(
            {
                "qid": qid,
                "pageid": str(person["pageid"]),
                "wikidataId": person["wikidataId"],
                "title": person["title"],
                "birthYear": person["birthYear"],
                "deathYear": person["deathYear"],
                "overlapYears": overlap,
                "isOlder": (person["birthYear"] < target["birthYear"]),
                "articleLength": person.get("articleLength"),
                "linkScore": person.get("linkScore"),
                "occupation": person.get("mainOccupationGroup"),
                "continent": person.get("continentName"),
            }
        )
    max_article_length = max((item["articleLength"] or 0 for item in result), default=0)
    result.sort(
        key=lambda x: (-(x.get("linkScore") or 0), -(x.get("articleLength") or 0))
    )
    return result


def load_people():
    people_by_qid = {}
    with open(PEOPLE_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            person = json.loads(line)
            people_by_qid[person["wikidataId"]] = person
    return people_by_qid


@measure_runtime
def run():
    print(f"Inputfile:  {INPUT_FILE}")
    print(f"Indexfile:  {INDEX_FILE}")
    people_by_qid = load_people()
    target_person = people_by_qid[ROOT_PERSON_QID]
    print(target_person["title"])
    with open(INDEX_FILE, "r", encoding="utf-8") as f:
        century_index = json.load(f)

    result = find_contemporaries(
        target_person["wikidataId"],
        people_by_qid,
        century_index,
    )
    display_length = 50
    #  print(json.dumps(result[:display_length], indent=2, ensure_ascii=False))
    print(f"Gefundene Zeitgenossen: {result.__len__():,}".replace(",", "."))
    #  print(f"Angezeigt werden die ersten " f"{min(display_length, len(result))} Treffer")

    groups = defaultdict(list)

    for person in result:
        occupation = person.get("occupation") or "Unbekannt"
        groups[occupation].append(person)

    for occupation, persons in sorted(groups.items()):
        persons.sort(
            key=lambda x: (
                -(x.get("linkScore") or 0),
                -(x.get("articleLength") or 0),
            )
        )

        print()
        print("=" * 80)
        print(f"{occupation} ({len(persons):,} Personen)")
        print("=" * 80)

        for p in persons[:10]:
            print(
                f"{p['title']:<40}"
                f"{p['birthYear']}-{p['deathYear']} "
                f"<{p['overlapYears']} Jahre>"
                f" ({p["wikidataId"]})"
            )


if __name__ == "__main__":
    run()
