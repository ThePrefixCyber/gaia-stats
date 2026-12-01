"""Merge the manually verified pilot game(s) into the bulk extraction output.

Tables that Nublo does not index (the second pilot table) are not enumerated
by the extractor; their committed, manually verified entries are merged here.
Every game is re-validated through normalize() before the file is replaced.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gaia_stats.bga import normalize

ROOT = Path(__file__).resolve().parents[1]
BULK = ROOT / 'data/bga-lost-fleet.json'
PILOT = ROOT / 'data/bga-lost-fleet-two-game-pilot.json'

bulk = json.loads(BULK.read_text())
pilot = json.loads(PILOT.read_text())
have = {game['table'] for game in bulk['games']}
added = 0
for game in pilot['games']:
    if game['table'] in have:
        continue
    candidate = {'schema_version': 1, 'games': [game]}
    normalize(candidate)  # fail closed on any single invalid game
    bulk['games'].append(game)
    added += 1
normalize(bulk)
tmp = BULK.with_suffix('.json.tmp')
tmp.write_text(json.dumps(bulk, indent=1))
os.replace(tmp, BULK)
print(f"merged {added} pilot game(s); total games: {len(bulk['games'])}; seats: "
      f"{sum(len(g['seats']) for g in bulk['games'])}")
