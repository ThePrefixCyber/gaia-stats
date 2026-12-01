# Extract Board Game Arena Lost Fleet games for Gaia Stats

This is a **manual replay-to-JSON workflow**. The importer validates a file you prepare; it does not download BGA games. Work on one or two completed, four-player **Gaia Project: The Lost Fleet** tables at a time. Do not run bulk collection or publish data unless public reuse has been cleared. The output belongs in the ignored `data/` directory, never in Git.

## 1. Pick and verify the tables

1. Find a completed four-player Lost Fleet game in BGA game history, or use [Nublo's Gaia Project Search](https://gaia-project-search.vercel.app/) with **Lost fleet** and **4 players** selected to discover candidates.
2. Open the official BGA table. Confirm **Game has ended**, **Lost Fleet expansion enabled**, and exactly four factions in the results. Record the table number from the URL and each faction's official final VP and winning bid (the **VP cost for faction** row in Statistics when shown).
3. Open **View game replay** and select **Choose this player** for any seat. The graphical replay shows all four factions' boards. Use its **Replay log**, which renders the ships, resources and VP icons. Confirm the game completed all six rounds. Match each replay seat to the faction shown in the official results; use only the faction in the export.

## 2. Collect the opening state

- **Starting buildings:** count only the setup placements, before Round 1 actions start. Use the chronological log and setup board rather than assuming every faction starts with two mines.
- **Round 1 buildings and research:** in the graphical Replay log select the move with **Round 1 has ended**. Wait for the displayed move counter to catch up; jumping can take a while. Check the log immediately around that move and capture the state after the last Round 1 actions, before any Round 2 action changes the board. Count on-map buildings by faction, including co-located buildings where applicable, not the pieces still on the faction board. Exclude Gaiaformers, satellites, and shuttles. Read the six levels from the research board, including setup levels.
- **Raid ships and tiles:** record each ship a faction has explored by the cutoff. Check the faction's shuttles and the Round 1 log. Count owned basic tech tiles, advanced tech tiles, and federation tokens from the faction boards at the cutoff. Use zero only for verified absence, not unreadable evidence. Do not translate BGA tile IDs into Board Gamers Space IDs by number. The importer distinguishes known empty groups from holdings whose exact identities are unavailable.
- If the map is ambiguous, a browser inspection of the **rendered** replay board can help cross-check it: on-map building markers have IDs beginning `gpj-building-`; the six research markers are children of `gpj-researchSlot-<track>-<level>` elements; player holdings appear under `gpj-playerGoodies…`. These are optional UI cues, not stable APIs. Keep player identifiers out of the output.

## 3. Reconcile every final score

For each faction, read the entire graphical log through **End of game**. Sum only actual **VP** changes, not other resource numbers. Keep the signed subtotals in `vp`: +10 starting VP is implicit and is not a key, passive charging costs and ship entry costs are negative (usually −5 VP per paid ship entry), and the end-game winning bid is `auction: -bid_vp`. Record the winning bid as a nonnegative `bid_vp`. Don't count the earlier winning-bid announcement again. Count actual artifact payouts, not VP numbers in an artifact description if the payout is also logged. Count combined pass bonuses once.

Verify that `10 + sum(vp.values()) == final_vp` for **every** seat against the official result. The pre-bid score is `final_vp + bid_vp`; the importer requires it to be at least 100. Don't invent a balancing entry when the ledger doesn't reconcile. The site uses the official net VP for charts and ranks; the opted-in CSV also gives the pre-bid score.

## 4. Write and validate the supplement

Save to `data/bga-lost-fleet-two-game-pilot.json` (or choose another ignored filename and adjust the commands). Use `{"schema_version": 1, "games": [...]}`. Each game is:

```json
{"table":"123456","ruleset":"lost-fleet","finished":true,"rounds":6,"seats":[]}
```

Replace the example table number and populate `seats` with exactly four distinct factions. An example **single seat** is:

```json
{
  "faction": "hadsch-hallas",
  "final_vp": 140,
  "bid_vp": 5,
  "vp": {"other": 140, "ship-entry": -5, "auction": -5},
  "starting": [2, 0, 0, 0, 0, 0],
  "buildings": [2, 1, 1, 0, 0, 0],
  "tracks": [1, 0, 0, 0, 0, 0],
  "ships": ["eclipse"],
  "basic_count": 1,
  "advanced_count": 0,
  "federation_count": 0
}
```

- Building array order: **Mine, Trading Station, Research Lab, Planetary Institute, Academy Left (knowledge), Academy Right (QIC/credits)**.
- Track array order: **Terraforming, Navigation, Artificial Intelligence, Gaia Project, Economy, Science**. Use the actual board levels from 0 to 5.
- Ship IDs: `twilight`, `rebellion`, `tfmars`, `eclipse`. List each at most once.
- Allowed VP keys: `charging`, `ship-entry`, `round-bonus`, `federation-token`, `pass-booster`, `pass-technology`, `other`, `technology`, `final-1`, `final-2`, `research`, `resources`, `auction`, `income`. Use `other` only for actual observed VP you cannot map to a narrower category.
- Use the faction slugs from `gaia_stats/bga.py`. File must not contain player names, account IDs, screenshots, or raw replay logs.

Run from the repository root:

```sh
python3 - <<'PY'
import json
from pathlib import Path
from gaia_stats.bga import normalize

p = Path("data/bga-lost-fleet-two-game-pilot.json")
rows = normalize(json.loads(p.read_text()))
print(f"Validated {len({r['game_id'] for r in rows})} games / {len(rows)} seats")
PY
git check-ignore data/bga-lost-fleet-two-game-pilot.json
python3 -m unittest discover -s tests -p 'test_bga*.py'
```

## 5. Try it locally

This starts the real Gaia Stats application on loopback, with a separate empty baseline so the added rows are easy to verify. It does not touch your normal dataset.

```sh
env -u GAIA_RELEASE_ROOT -u GAIA_BASE_COHORT -u GAIA_CLASSIC_CACHE \
  GAIA_BGA_SUPPLEMENT="$PWD/data/bga-lost-fleet-two-game-pilot.json" \
  python3 - <<'PY'
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from wsgiref.simple_server import make_server
from gaia_stats.wsgi import create_app

with TemporaryDirectory() as tmp:
    baseline = Path(tmp) / "baseline.json"
    baseline.write_text('{"schema_version":1,"rows":[]}')
    os.environ["GAIA_DATASET"] = str(baseline)
    with make_server("127.0.0.1", 8767, create_app()) as server:
        print("Round 1 Explorer: http://127.0.0.1:8767/cohort/opening-explorer", flush=True)
        server.serve_forever()
PY
```

In **Round 1 Explorer**, keep **Lost Fleet**, **4 players**, and no Elo cutoff. Toggle **Include BGA games**: you should see four player observations per imported game when on, and none when off. Stop the server with Ctrl-C. Leave `GAIA_BGA_SUPPLEMENT` unset on any server that should not serve these rows.
