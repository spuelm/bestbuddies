import json
import pylib.config as cfg

continents = {}

with open(cfg.CONTINENT_CACHE_FILE, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue

        entry = json.loads(line)

        continent_id = entry.get("continentId")
        continent_name = entry.get("continentName")

        if continent_id and continent_name:
            continents[continent_id] = continent_name

print("\nBekannte Kontinente:")
for continent_id, continent_name in sorted(continents.items(), key=lambda x: x[1]):
    print(f"{continent_id}: {continent_name}")

print(f"\nAnzahl Kontinente: {len(continents)}")


import json
from collections import Counter, defaultdict

occupation_counts = defaultdict(Counter)

with open(cfg.RESULT_PHASE_4_FILE, "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)

        for occupation in data.get("occupationIds", []):
            rank = occupation.get("rank", "unknown")
            qid = occupation.get("id")

            if qid:
                occupation_counts[rank][qid] += 1

# Ausgabe

for rank in sorted(occupation_counts):
    print(f"\nRank: {rank}")
# for qid, count in occupation_counts[rank].most_common():
#    print(f"  {qid}: {count}")

import json

count_empty = 0
count_not_empty = 0

with open(cfg.RESULT_PHASE_5_FILE, "r", encoding="utf-8") as f:
    for line in f:
        data = json.loads(line)

        if data.get("positionsHeld") == []:
            count_empty += 1
        else:
            count_not_empty += 1

print(f"positionsHeld == [] : {count_empty:,}")
print(f"positionsHeld != [] : {count_not_empty:,}")
