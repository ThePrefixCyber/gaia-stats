# Round 1 explorer

The existing cohort chart keeps its exact building configurations. Larger
leaves now display the same sample mean below the building row; hidden labels
on small tiles are still available in hover. The separate explorer is at
`/cohort/opening-explorer`.

## Semantics

- The frequency denominator is the selected player-game cohort. Each
  observation contributes to exactly one group per visible nesting level.
- Each level is an exact end-of-Round-1 state: building counts, face-up basic
  and advanced technologies, research levels (including setup levels), ship
  occupancy, or acquired federation tokens. Basic and advanced tech are
  separate switches so they can be placed at different depths.
- Area is proportional to sample count and score is weighted using the exact
  number of scored observations, not the mean of group means. Observed mean
  final net VP is descriptive.
- Unknown is not absence. Older CSVs can establish buildings but cannot
  establish Round 1 holdings from final-state fields. Lost Fleet ships are not
  part of Base Game rules.
- Exact table rows are always available even when small branches are combined
  into “More” for display. Faction filtering changes building-piece colors,
  not the fixed score palette.

## Performance design

The API returns only aggregate signatures, dictionaries for repeated values,
and score counts/sums. The browser worker fetches and parses that data without
blocking rendering and converts it to numeric columns. On toggle, reorder or
drill-down it scans only the active prefix and materializes a bounded preview of
descendant branches. It does not construct a full Cartesian cube, refetch data
on interaction, or attach a DOM node per observation. The chart uses canvas
with at most 24 outer tiles and seven children per preview, and a paginated exact
table with at most 50 rows.

## Reproducible verification

From the repository root:

```sh
node --test tests/client/opening-explorer*.test.cjs
CHROMIUM_EXECUTABLE=/path/to/chromium python tests/browser/test_opening_explorer.py -v
```

The seeded fixture has 85,000 high-cardinality signatures (119,000 weighted
player-game observations), including unknowns and unscored observations.
Worker tests validate all 720 nesting permutations and compare weighted
drill-down with an independent raw-row oracle. Browser tests check cold paint,
pointer and touch drag, keyboard-accessible order buttons, full-depth drill-down,
pagination, resize, unknown data, filter races and errors; warm toggle-to-frame
timings use 30 iterations without network refetches. Wall-time assertions are
broad regression budgets, not claims about a live network or a phone's CPU.
