# Board Game Arena opt-in pilot

This is an explicitly supplied supplement, not a crawler or refresh source: the site never fetches Board Game Arena on its own. Two-, three- and four-player, six-round Lost Fleet games extracted by `tools/bga_lost_fleet_extract.py` (see `docs/bga-extraction.md`) are in scope, each with a ledger reconciled to the official final score. Board Gamers Space, Classic, health counts and normal refreshes remain unchanged. No actual BGA exports or account data are in this repository.

## Validate locally

The JSON contract is `{"schema_version":1,"games":[...]}`. Each game has `table` (string), `ruleset`, `finished`, `rounds`, and two to four sanitized `seats`. See the synthetic fixture in `tests/test_bga_supplement.py` for a full example. For each game, check the official finished table and expansion, reconcile the complete replay's signed scoring events to all four official final scores (including standard initial 10 VP, charging, ship entry, and auction), and match the last gameplay state of Round 1 to the graphical replay. Do not record player accounts, cookies, bids that did not win, or replay logs.

Set `GAIA_BGA_SUPPLEMENT` to a path on the **local** server outside the release tree and bind to loopback. The file is read-only and independent of the release pointer. Use atomic replacement. Invalid or unavailable files fail closed. Unset the variable (or remove the file) to disable the supplement. Do not configure a public server unless public reuse of the supplied data is confirmed.

The checkbox is off by default and available only in Lost Fleet, with two to four players or Any, and no minimum Elo or 2-player-only variant. Site scores and rankings use the existing official final net VP convention, including bids; opted-in CSVs separately expose the pre-bid score for BGA observations. The ≥100 VP eligibility check uses pre-bid VP. Network ratings are not combined. Missing tile identities and incomparable scoring breakdowns are marked unavailable, not zero; the Round 1 Explorer shows the verified buildings, research levels and explored ships, and known empty tile/token groups. Verified federation identities are shown when present. Exact setup and ownership charts are not inferred from provider-specific IDs.

Run `python -m unittest discover -s tests -p test_bga_supplement.py` and `npm run test:client` for validation, caching, filtering, CSV, and both checkbox surfaces.

## Round 1 ship occupancy

The Moweyds' faction setup places a shuttle on T F Mars before any Explore
action. New BGA imports start with that placement, and the normalizer adds it
to older BGA rows on read. Both preserve any additional logged ship visits
and leave the score ledger untouched. No replay re-fetch or supplement
rewrite is required to correct the Explorer.

## Round 1 federation evidence

The extractor reads `notifyTakeFedToken` before the Round 1 boundary. Its
`playerId` and `fedTokenId` identify the new holding. It does not treat repeat
payouts, flips, or an equal VP reward as proof of an acquisition. BGA IDs are
mapped by the replay client's tooltip data, not by assuming BGA and BGS
number their tiles alike. In particular, the gray and green 12 VP tiles are
different, and BGA tile 11 is the Lost Fleet tech-tile reward (verified on
Hadsch Hallas's faction board in replay 951470167).

The optional `federations` list contains the exact known tokens, including
any repeated type. Older rows without identities still load. If only a
count or a partial list is corroborated, the importer preserves the existing
unknown category rather than guessing the token.

The normal retry-enabled collector also migrates at most four published
tables per cycle, after newly finished games and before old discovery retries.
It only revisits games with missing federation evidence, records each archive
attempt, and uses the same replay-rate cooldown as the live collector. A quota
refusal does not count as a completed attempt.

To audit old data, copy the published supplement to a separate candidate
file and use `tools/bga_lost_fleet_extract.py --backfill-federations` with
`--out` pointing to that copy and a separate `--state` and `--report`. Start
with `--tables 951470167 --limit 1` and compare the output against the original.
The backfill only considers already published tables with missing evidence,
requires agreement on factions, scores and Round 1 buildings, and updates
only federation fields. It stops immediately if BGA rejects a replay request
for rate limiting; do not retry the batch until the quota is available.
Do not write the candidate over a supplement that the live collector may be
updating. Any later publication must preserve rows added since the snapshot.
