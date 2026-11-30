# Laufzeit ca. 2 Tage
from pylib.utils import measure_runtime
import pylib.wiki_api as wiki
import pylib.config as cfg
import traceback
import json

BATCH_SIZE = 50
last_title = ""
last_article_length = 0
INPUT_JSONL = cfg.PERSONS_WITH_LOCATION_FILE


def get_single_entity_id(claims, property_id):
    try:
        return claims[property_id][0]["mainsnak"]["datavalue"]["value"]["id"]
    except (KeyError, IndexError, TypeError):
        return None


def get_year(claims, property_id):
    try:
        time_value = claims[property_id][0]["mainsnak"]["datavalue"]["value"]["time"]
    except (KeyError, IndexError, TypeError):
        return None
    if not time_value:
        return None
    import re

    match = re.match(r"^([+-]?\d+)", time_value)
    if not match:
        return None
    return int(match.group(1))


def get_entity_ids(claims, property_id):
    values = claims.get(property_id, [])
    result = []
    for item in values:
        try:
            qid = item["mainsnak"]["datavalue"]["value"]["id"]
            if qid:
                result.append(qid)
        except (KeyError, TypeError):
            pass
    return result


def get_entity_ids_with_refcount(claims, property_id):
    values = claims.get(property_id, [])
    result = []
    for item in values:
        try:
            qid = item["mainsnak"]["datavalue"]["value"]["id"]
            result.append(
                {
                    "id": qid,
                    "references": len(item.get("references", [])),
                    "rank": item.get("rank", "normal"),
                }
            )
        except (KeyError, TypeError):
            pass
    return result


def process_batch(batch, stats):
    global last_title, last_article_length
    qids = [item["wikidataId"] for item in batch]
    while True:
        entities = wiki.wdata_load_entities(qids)
        if not isinstance(entities, dict):
            raise RuntimeError("Keine gültigen Entities erhalten")
        break
    humans = []
    for item in batch:
        entity = entities.get(item["wikidataId"])
        if not entity:
            print(f"Entity fehlt: {item['wikidataId']}")
            continue
        claims = entity.get("claims", {})
        p31 = claims.get("P31", [])
        birth_year = get_year(
            claims,
            wiki.P_BIRTH_YEAR,
        )
        death_year = get_year(
            claims,
            wiki.P_DEATH_YEAR,
        )
        if (birth_year is None) and (
            death_year is None
        ):  # humans must have at lease a birthday or a deathday, otherwise they are not humans
            continue
        nationality_ids = get_entity_ids(
            claims,
            wiki.P_NATIONALITIES,
        )
        occupation_ids = get_entity_ids_with_refcount(
            claims,
            wiki.P_OCCUPATIONS,
        )
        positions_held = get_entity_ids_with_refcount(
            claims,
            wiki.P_POSITION_HELD,
        )
        given_name_ids = get_entity_ids(
            claims,
            wiki.P_GIVEN_NAMES,
        )
        family_name_ids = get_entity_ids(
            claims,
            wiki.P_FAMILY_NAMES,
        )
        birth_place_id = get_single_entity_id(
            claims,
            wiki.P_BIRTH_PLACE,
        )
        is_human = False
        for claim in p31:
            try:
                type_id = claim["mainsnak"]["datavalue"]["value"]["id"]
            except (KeyError, TypeError):
                continue
            stats[type_id] = stats.get(type_id, 0) + 1
            if type_id == "Q5":
                is_human = True
        last_article_length = item["articleLength"]
        if is_human:
            last_title = item["title"]
            humans.append(
                {
                    "pageid": item["pageid"],
                    "ns": item["ns"],
                    "title": item["title"],
                    "wikidataId": item["wikidataId"],
                    "articleLength": item["articleLength"],
                    "birthYear": birth_year,
                    "deathYear": death_year,
                    "nationalityIds": nationality_ids,
                    "occupationIds": occupation_ids,
                    "positionsHeld": positions_held,
                    "givenNameIds": given_name_ids,
                    "familyNameIds": family_name_ids,
                    "birthPlaceId": birth_place_id,
                }
            )
    return humans


@measure_runtime
def run():
    batch = []
    stats = {}
    humans = 0
    processed = 0
    # TODO abfrage auf namen wenn name mit "Liste " beginnt überspringen (mehrere 10k skippen)
    wikiid = "Q11697"
    pageid = ("188441",)
    batch.append(
        {
            "wikidataId": wikiid,
            "articleLength": 1000,
            "title": "andreas hofer",
            "pageid": pageid,
            "ns": 5,
        }
    )  # andreas hofer eintragen
    # Q30242234 ist freiheitskämpfer
    try:
        results = process_batch(
            batch,
            stats,
        )
        humans += len(results)

        processed += len(batch)
        if results:
            print(results)
        batch = []
    except Exception as err:
        response = getattr(
            err,
            "response",
            None,
        )
        print(str(err))
        error_trace = traceback.format_exc()
        print(error_trace)
    print("Human-Filter beendet.")
    print("-----------------------------")
    with open(INPUT_JSONL, "r", encoding="utf-8") as fin:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            person = json.loads(line)
            if person.get("wikidataId") == wikiid:
                print(person)
                break


if __name__ == "__main__":
    run()
