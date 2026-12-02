# Board Game Arena opt-in pilot

This is an explicitly supplied supplement, not a crawler or refresh source: the site never fetches Board Game Arena on its own. Two-, three- and four-player, six-round Lost Fleet games extracted by `tools/bga_lost_fleet_extract.py` (see `docs/bga-extraction.md`) are in scope, each with a ledger reconciled to the official final score. Board Gamers Space, Classic, health counts and normal refreshes remain unchanged. No actual BGA exports or account data are in this repository.

## Validate locally

The JSON contract is `{"schema_version":1,"games":[...]}`. Each game has `table` (string), `ruleset`, `finished`, `rounds`, and exactly four sanitized `seats`. See the synthetic fixture in `tests/test_bga_supplement.py` for a full example. For each game, check the official finished table and expansion, reconcile the complete replay's signed scoring events to all four official final scores (including standard initial 10 VP, charging, ship entry, and auction), and match the last gameplay state of Round 1 to the graphical replay. Do not record player accounts, cookies, bids that did not win, or replay logs.

Set `GAIA_BGA_SUPPLEMENT` to a path on the **local** server outside the release tree and bind to loopback. The file is read-only and independent of the release pointer. Use atomic replacement. Invalid or unavailable files fail closed. Unset the variable (or remove the file) to disable the supplement. Do not configure a public server unless public reuse of the supplied data is confirmed.

The checkbox is off by default and available only in Lost Fleet, with two to four players or Any, and no minimum Elo or 2-player-only variant. Site scores and rankings use the existing official final net VP convention, including bids; opted-in CSVs separately expose the pre-bid score for BGA observations. The ≥100 VP eligibility check uses pre-bid VP. Network ratings are not combined. Missing tile identities and incomparable scoring breakdowns are marked unavailable, not zero; the Round 1 Explorer shows the verified buildings, research levels and explored ships, and known empty tile/token groups. Exact setup and ownership charts are not inferred from provider-specific IDs.

Run `python -m unittest discover -s tests -p test_bga_supplement.py` and `npm run test:client` for validation, caching, filtering, CSV, and both checkbox surfaces.
