# Round 1 explorer badges

The explorer badges adapt the vector pieces, condition glyphs and Lost Fleet
ship emblems in the MIT-licensed [Board Gamers Space Gaia Project viewer][bgs]
at `265ff1a7617fc3e1167cd46bb6312d850e63f165`. They are local, static vectors;
opening the explorer makes no request to BGS.

- Buildings and resource glyphs: `viewer/src/assets/buildings`,
  `viewer/src/assets/conditions`, and `viewer/src/assets/resources`. Faction
  colors and Academy accents follow `stylesheets/planets.css` and
  `components/Resources/RichTextView.vue`.
- Standard and advanced tiles: reduced-size layouts use the effect grammar
  in `engine/src/tiles/{techs,spaceship-techs}.ts`, with the artwork conventions
  of `TechTile.vue`, `TechContent.vue`, `Condition.vue`, and `Resource.vue`.
- Ships: `SpaceshipEmblem.vue` and `SpaceshipEmblem.reference.md`. These
  are the BGS hand-drawn interpretations, not publisher vector assets.
- Federations: `FederationTile.vue` and the engine's
  `tiles/{federations,spaceship-federations}.ts`. Token identity uses the
  original gray/green distinction, not inferred current spend status.
- Track badge colors match `planets.css`; the compact symbol-plus-level
  arrangement is specific to Gaia Stats. The level is the observed end-of-round
  level, not an inferred count of paid advances.

MIT notice for the source artwork and code adaptations:
[Board Gamers Space artwork attribution and license](boardgamers-opening-icons.md).

[bgs]: https://github.com/boardgamers/gaia-project/tree/265ff1a7617fc3e1167cd46bb6312d850e63f165/viewer
