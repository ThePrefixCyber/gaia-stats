# Local BGA one-game pilot

This offline reader accepts the saved HTML of one public four-player Lost Fleet
Game Setup page from Nublo's Gaia Project Search. Optionally supply the matching
public BGA table-results HTML. It is not a crawler, logs into nothing, and never
writes the live dataset.

```sh
python tools/bga_replay_pilot.py --table TABLE --setup-html setup.html \
  --results-html results.html --serve 8765
```

Omit `--serve` for anonymized JSON. In preview mode visit
`http://127.0.0.1:8765/cohort/opening-explorer`, the regular Explorer client
pointed at a loopback endpoint with exactly four seats. Setup tile codes are
provider IDs, not declared equivalent to BGS IDs. The map timeline provides
end-of-Round-1 building counts; no acquired tech, research levels, ship
occupancy, or federation-token types are inferred. BGA's official displayed
final VP is matched to each seat when its results card is supplied, but never
used as standardized or net VP without the auction and scoring ledger. Names
and player IDs do not appear in output. Case-specific schema errors fail closed.
