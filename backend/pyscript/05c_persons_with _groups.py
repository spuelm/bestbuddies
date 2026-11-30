import json
from pylib.utils import measure_runtime
from pylib.jsonl_writer import ensure_all_directories
import pylib.config as cfg
from pylib.occ_group import TARGET_GROUPS

INPUT_JSONL = cfg.PERSONS_WITH_LOCATION_FILE
LOOKUP_JSON = cfg.OCCUPATION_GROUP_CACHE_FILE
OUTPUT_JSONL = cfg.PERSONS_WITH_OCCUPATION_FILE


def get_primary_qid(person):
    occupation_ids = person.get("occupationIds") or []
    if occupation_ids:
        return occupation_ids[0]

    positions_held = person.get("positionsHeld") or []
    if positions_held:
        return positions_held[0]

    return None


def getMostRelevantOccupation(person, lookup):
    raw_occupation_ids = person.get("occupationIds") or []
    raw_position_held = person.get("positionsHeld") or []
    occupation_ids = []
    if len(raw_position_held) > len(raw_occupation_ids):
        occupation_ids = raw_position_held + raw_occupation_ids
    else:
        occupation_ids = raw_occupation_ids + raw_position_held

    occupation_ids = raw_position_held + raw_occupation_ids
    if not occupation_ids:
        return None

    # find best fitting occupation
    # rank=deprecated ignorieren
    # rank prefered occupation mit max Reference merken
    # über alle ocupations die mit max reference merken

    all_occu_max_ref_index = 0
    all_occu_max_ref = -1
    pref_occu_max_ref_index = -1
    pref_occu_max_ref = -1

    for index, occupation in enumerate(occupation_ids):
        qid = occupation.get("id")
        rank = occupation.get("rank")
        references = occupation.get("references")
        if rank == "deprecated":
            continue
        is_main = False
        if qid and qid in lookup:
            is_main = lookup[qid].get("isMain")
        if is_main:
            return occupation.get("id")
        if all_occu_max_ref < references:
            all_occu_max_ref = references
            all_occu_max_ref_index = index
        if rank == "preferred" and pref_occu_max_ref < references:
            pref_occu_max_ref = references
            pref_occu_max_ref_index = index

    if pref_occu_max_ref_index > 0:
        return occupation_ids[pref_occu_max_ref_index].get("id")
    else:
        return occupation_ids[all_occu_max_ref_index].get("id")


@measure_runtime
def run():
    print(f"Inputfile:  {INPUT_JSONL}")
    print(f"Lookupfile: {LOOKUP_JSON}")
    print(f"Outputfile: {OUTPUT_JSONL}")
    ensure_all_directories()
    # Lookup-Datei laden
    with open(LOOKUP_JSON, "r", encoding="utf-8") as f:
        lookup = json.load(f)

    processed = 0
    matched = 0

    with open(INPUT_JSONL, "r", encoding="utf-8") as fin, open(
        OUTPUT_JSONL, "w", encoding="utf-8"
    ) as fout:

        for line in fin:
            line = line.strip()
            if not line:
                continue

            person = json.loads(line)

            qid = getMostRelevantOccupation(person, lookup)
            if qid and qid in lookup:
                #    person["occupationInfo"] = lookup[qid]
                person["mainOccupationName"] = lookup[qid].get("clearname")
                person["mainOccupationGroup"] = lookup[qid].get("group")
                matched += 1
            else:
                #  person["occupationInfo"] = None
                person["mainOccupationName"] = None
                person["mainOccupationGroup"] = None

            fout.write(json.dumps(person, ensure_ascii=False) + "\n")

            processed += 1

            if processed % 100000 == 0:
                print(f"{processed:,} verarbeitet")

    print(f"Fertig. {processed:,} Datensätze verarbeitet.")
    print(f"Treffer: {matched:,}")


if __name__ == "__main__":
    run()
