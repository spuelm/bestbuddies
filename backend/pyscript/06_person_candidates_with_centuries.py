import json
from datetime import datetime
from pylib.utils import measure_runtime
from pylib.jsonl_writer import ensure_all_directories
import pylib.config as cfg

INPUT_FILE = cfg.RESULT_PHASE_5_FILE
OUTPUT_FILE = cfg.PERSON_CANDIDATES_WITH_CENTURIES_FILE
INDEX_FILE = cfg.CENTURY_INDEX_FILE


def get_century(year):
    if year is None:
        return None
    if year > 0:
        return ((year - 1) // 100) + 1
    return -(((abs(year) - 1) // 100) + 1)


def get_centuries(birth_year, death_year):
    if not birth_year:
        return []
    end_year = death_year or datetime.now().year
    start_century = get_century(birth_year)
    end_century = get_century(end_year)
    result = []
    if start_century < 0 and end_century > 0:
        for c in range(start_century, 0):
            result.append(c)
        for c in range(1, end_century + 1):
            result.append(c)
        return result
    if start_century <= end_century:
        for c in range(start_century, end_century + 1):
            result.append(c)
    else:
        for c in range(start_century, end_century - 1, -1):
            result.append(c)
    return result


@measure_runtime
def run():
    print(f"Inputfile:  {INPUT_FILE}")
    print(f"Indexfile:  {INDEX_FILE}")
    print(f"Outputfile: {OUTPUT_FILE}")
    ensure_all_directories()
    century_index = {}
    processed = 0
    with (
        open(INPUT_FILE, "r", encoding="utf-8") as reader,
        open(OUTPUT_FILE, "w", encoding="utf-8") as writer,
    ):
        for line in reader:
            if not line.strip():
                continue
            person = json.loads(line)
            centuries = get_centuries(
                person.get("birthYear"),
                person.get("deathYear"),
            )
            enriched = {
                **person,
                "centuries": centuries,
            }
            # clenup
            enriched.pop("ns", None)
            enriched.pop("occupationIds", None)
            enriched.pop("positionsHeld", None)
            enriched.pop("givenNameIds", None)
            enriched.pop("familyNameIds", None)
            enriched.pop("birthPlaceId", None)
            enriched.pop("countryId", None)
            enriched.pop("countryName", None)
            enriched.pop("nationalityIds", None)

            writer.write(json.dumps(enriched, ensure_ascii=False) + "\n")
            for century in centuries:
                century_index.setdefault(century, []).append(person["wikidataId"])
            processed += 1
            if processed % 100000 == 0:
                print(f"{processed:,}".replace(",", ".") + " verarbeitet")
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(
            century_index,
            f,
            ensure_ascii=False,
            indent=2,
        )
    print("Century-Index fertig.")


if __name__ == "__main__":
    run()
