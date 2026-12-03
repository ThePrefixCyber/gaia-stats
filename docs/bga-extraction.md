# Extract Board Game Arena Lost Fleet games for Gaia Stats

The supported path is the **automated extractor**: it pulls finished two-, three- and four-player
Gaia Project Lost Fleet tables, reconstructs every seat from the BGA game log,
and refuses any game whose ledger does not reconcile to the official final
score. The manual workflow further down is the verification method the
extraction rules were derived from; keep it as the reference for auditing a
single table. The output belongs in the ignored `data/` directory, never in
Git. Game data is only published on the site with the project owner's explicit
decision; the importer itself never reaches the network.

## 1. Run the extractor

```sh
BGA_USER=... BGA_PASSWORD=... python3 tools/bga_lost_fleet_extract.py \
  --out data/bga-lost-fleet.json --report data/bga-lost-fleet-report.json
```

Credentials are read from the environment only; the BGA session cookie jar is
cached at `data/bga-cookies.txt`. Everything is native Board Game Arena:

- **Discovery**: the lobby table feed (`tablemanager/.../tableinfos.html`)
  lists every open Gaia Project table with its options; tables with the Lost
  Fleet option (option 107) enabled are recorded and followed until they
  finish.
- **Status and official results**: the per-table info endpoint reports the
  table status, the official final score and rank of every seat, and the
  end-game reason (conceded or abnormal endings are rejected).
- **Replay data**: finished tables keep their full notification log in cold
  storage; `requestTableArchive` restores it on demand and the complete
  event stream is replayed.

Per game the extractor reconstructs, from the raw log:

- faction (from the faction-selection events), official final score and
  winning auction bid, with the immediate-spend and deferred settlement
  variants plus the auction compensation grant at setup,
- the signed VP ledger (charging, ship-entry, round-bonus, federation-token,
  pass-booster, pass-technology, technology, other, income, final-1, final-2,
  research, resources, auction),
- starting buildings, Round 1 buildings (state-aware upgrade chains: some
  faction boards upgrade a trading station directly to an academy or a lab
  directly to the planetary institute), Round 1 research levels (faction
  board starting levels plus the observed moves), explored ships, and owned
  basic/advanced tiles and federation tokens at the Round 1 boundary.

Every seat must satisfy `10 + sum(vp) == official final score` from the
table's official results; the game is skipped and reported otherwise, never
guessed. Tables whose replay was never restored fail closed with the archive
reason. The report JSON records one row per table with its status. Use
`--retry` to re-attempt tables previously skipped as unavailable: the
archive restore usually recovers them. The rules were validated by
reproducing every published game field-for-field before bulk runs.

### 2.1 Pick and verify the tables

1. Find a completed two- to four-player Lost Fleet game in BGA game history (Board Game Arena's own lobby and player pages list tables), and open the official BGA table.
2. Open the official BGA table. Confirm **Game has ended**, **Lost Fleet expansion enabled**, and exactly four factions in the results. Record the table number from the URL and each faction's official final VP and winning bid (the **VP cost for faction** row in Statistics when shown).
3. Open **View game replay** and select **Choose this player** for any seat. The graphical replay shows all four factions' boards. Use its **Replay log**, which renders the ships, resources and VP icons. Confirm the game completed all six rounds. Match each replay seat to the faction shown in the official results; use only the faction in the export.

### 2.2 Collect the opening state

- **Starting buildings:** count only the setup placements, before Round 1 actions start. Use the chronological log and setup board rather than assuming every faction starts with two mines.
- **Round 1 buildings and research:** in the graphical Replay log select the move with **Round 1 has ended**. Wait for the displayed move counter to catch up; jumping can take a while. Check the log immediately around that move and capture the state after the last Round 1 actions, before any Round 2 action changes the board. Count on-map buildings by faction, including co-located buildings where applicable, not the pieces still on the faction board. Exclude Gaiaformers, satellites, and shuttles. Read the six levels from the research board, including setup levels.
- **Raid ships and tiles:** record each ship a faction has explored by the cutoff. Check the faction's shuttles and the Round 1 log. Count owned basic tech tiles, advanced tech tiles, and federation tokens from the faction boards at the cutoff. Use zero only for verified absence, not unreadable evidence. Do not translate BGA tile IDs into Board Gamers Space IDs by number. The importer distinguishes known empty groups from holdings whose exact identities are unavailable.
- If the map is ambiguous, a browser inspection of the **rendered** replay board can help cross-check it: on-map building markers have IDs beginning `gpj-building-`; the six research markers are children of `gpj-researchSlot-<track>-<level>` elements; player holdings appear under `gpj-playerGoodies…`. These are optional UI cues, not stable APIs. Keep player identifiers out of the output.

### 2.3 Reconcile every final score

For each faction, read the entire graphical log through **End of game**. Sum only actual **VP** changes, not other resource numbers. Keep the signed subtotals in `vp`: +10 starting VP is implicit and is not a key, passive charging costs and ship entry costs are negative (usually −5 VP per paid ship entry), and the end-game winning bid is `auction: -bid_vp`. Record the winning bid as a nonnegative `bid_vp`. Don't count the earlier winning-bid announcement again. Count actual artifact payouts, not VP numbers in an artifact description if the payout is also logged. Count combined pass bonuses once.

Verify that `10 + sum(vp.values()) == final_vp` for **every** seat against the official result. The pre-bid score is `final_vp + bid_vp`; the importer requires it to be at least 100. Don't invent a balancing entry when the ledger doesn't reconcile. The site uses the official net VP for charts and ranks; the opted-in CSV also gives the pre-bid score.

### 2.4 Write and validate the supplement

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

### 2.5 Try it locally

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

In **Round 1 Explorer**, keep **Lost Fleet**, any player count from two to four, and no Elo cutoff. Toggle **Include BGA games**: you should see one observation per seat for each imported game when on, and none when off. Stop the server with Ctrl-C. Leave `GAIA_BGA_SUPPLEMENT` unset on any server that should not serve these rows.

## 3. Continuous refresh (on the VPS)

`deploy/units/gaia-stats-bga-refresh.{service,timer}` keep the supplement
current. Every six hours (plus up to thirty minutes of jitter, and once after
boot) the timer runs the extractor in `--incremental` mode: it lists the
newest finished tables per player count, attempts only tables never tried
before, merges validated games into the published supplement atomically, and
records every attempt in the state file. Failed-closed by design: a run that
cannot validate leaves the previous file untouched, and the application keeps
serving the last good supplement (it re-reads the file when the inode or
mtime changes, so no restart is needed).

One-time setup as root:

```sh
install -d -m 0750 -o gaia-stats -g gaia-stats /var/lib/gaia-stats/bga-supplement
install -d -m 0750 /etc/gaia-stats
umask 077 && printf 'BGA_USER=...\nBGA_PASSWORD=...\n' > /etc/gaia-stats/bga.env
install -m 0644 deploy/units/gaia-stats-bga-refresh.service /etc/systemd/system/
install -m 0644 deploy/units/gaia-stats-bga-refresh.timer /etc/systemd/system/
systemd-analyze verify /etc/systemd/system/gaia-stats-bga-refresh.service /etc/systemd/system/gaia-stats-bga-refresh.timer
systemctl daemon-reload
systemctl enable --now gaia-stats-bga-refresh.timer
systemctl start gaia-stats-bga-refresh.service   # first cycle, then inspect
```

Seed files placed by an operator (owned by `gaia-stats`): the published
supplement, the attempted-table state, and optionally a session cookie jar;
without a jar the first cycle logs in with the environment credentials.
Each cycle's outcome is appended to
`/var/lib/gaia-stats/bga-supplement/bga-lost-fleet-report.json`. A full
re-sweep of everything ever attempted is a manual `--tables` run after
clearing the state file; retention on BGA's side rarely restores pruned logs.
