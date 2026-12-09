"""Validate sanitized, explicitly supplied BGA observations. No site access."""
import json
from pathlib import Path
import re
from threading import Lock

from .chart_groups import STRUCTURE_ORDER
from .openings import DIMENSIONS, SHIPS, lost_fleet_starting_ships

MAX_BYTES = 16 * 1024 * 1024
# Bulk extraction is the working mode; the cap is only a runaway-growth
# guard. The full Lost Fleet universe is hundreds of tables and grows
# slowly, so keep the ceiling far above it.
MAX_GAMES = 5000
FACTIONS = frozenset('ambas baltaks bescods darkanians firaks geodens gleens hadsch-hallas itars ivits lantids moweyds nevlas space-giants taklons terrans tinkeroids xenos'.split())
TABLE = re.compile(r'[1-9][0-9]{5,11}\Z')
KEYS = frozenset('charging ship-entry round-bonus federation-token pass-booster pass-technology other technology final-1 final-2 research resources auction income'.split())
# BGA IDs, verified against the BGA replay client's getFedTokenTooltip.
BGA_FEDERATIONS = {
    1: 'fed1', 2: 'fed2', 3: 'fed3', 4: 'fed4', 5: 'fed5', 6: 'fed6', 7: 'gleens',
    10: 'ship-fed-vp', 11: 'ship-fed-tech', 12: 'ship-fed-range', 13: 'ship-fed-terraform',
    14: 'ship-fed-orequic', 15: 'ship-fed-credit', 16: 'ship-fed-knowledge', 17: 'ship-fed-power',
}
FEDERATIONS = frozenset(BGA_FEDERATIONS.values())
# BGA tech IDs from the replay client's getTechTooltip (gpj-bonusTiles.js),
# cross-validated against observed in-log effects: immediate resource/VP grants
# (IDs 1, 2, 3, 42), per-structure VP/ore formulas (IDs 13, 14, 15, 16, 17, 18,
# 30, 31) and recurring research/build grants (IDs 22, 23, 24). The numeric
# order is NOT the canonical tile order; never map by number alone.
BGA_TECHNOLOGIES = {
    1: 'tech1', 2: 'tech2', 3: 'tech4', 4: 'tech7', 5: 'tech3',
    6: 'tech5', 7: 'tech6', 8: 'tech8', 9: 'tech9',
    10: 'advtech3', 11: 'advtech11', 12: 'advtech13', 13: 'advtech4',
    14: 'advtech6', 15: 'advtech10', 16: 'advtech8', 17: 'advtech12',
    18: 'advtech9', 19: 'advtech1', 20: 'advtech5', 21: 'advtech7',
    22: 'advtech2', 23: 'advtech14', 24: 'advtech15',
    30: 'advtech-big', 31: 'advtech-deep', 32: 'advtech-deeppass',
    33: 'advtech-asteroidpass', 34: 'advtech-terra', 35: 'advtech-qaction',
    40: 'ship-tech-terraform', 41: 'ship-tech-range', 42: 'ship-tech-resource',
}
BASIC_TILES = frozenset(t for i, t in BGA_TECHNOLOGIES.items() if 1 <= i <= 9 or 40 <= i <= 42)
ADVANCED_TILES = frozenset(t for i, t in BGA_TECHNOLOGIES.items() if 10 <= i <= 39)


def opted_in(filters):
    return (filters.get('include_bga') == '1' and
            filters.get('ruleset', 'lost-fleet') == 'lost-fleet' and
            not filters.get('min_elo') and
            filters.get('player_count') in (None, '', '2', '3', '4'))


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _counts(value):
    return (isinstance(value, list) and len(value) == len(STRUCTURE_ORDER)
            and all(type(n) is int and 0 <= n <= 24 for n in value) and sum(value) > 0)


def normalize(payload):
    _require(isinstance(payload, dict) and set(payload) == {'schema_version', 'games'}
             and type(payload['schema_version']) is int and payload['schema_version'] == 1, 'Invalid BGA supplement schema')
    games = payload['games']
    _require(isinstance(games, list) and 0 < len(games) <= MAX_GAMES, 'Too many BGA games in the supplement')
    ids = set()
    out = []
    for game in games:
        _require(isinstance(game, dict) and set(game) == {'table', 'ruleset', 'finished', 'rounds', 'seats'},
                 'Invalid BGA game evidence')
        table = game['table']
        _require(type(table) is str and TABLE.fullmatch(table) and table not in ids, 'Invalid or duplicate BGA table')
        ids.add(table)
        _require(game['ruleset'] == 'lost-fleet' and game['finished'] is True and type(game['rounds']) is int
                 and game['rounds'] == 6, 'Only finished six-round Lost Fleet games are supported')
        seats = game['seats']
        _require(isinstance(seats, list) and len(seats) in (2, 3, 4),
                 'BGA supplement requires two to four seats')
        factions = set()
        for seat in seats:
            _require(isinstance(seat, dict) and set(seat) - {'federations', 'basic', 'advanced'} == {
                'faction', 'final_vp', 'bid_vp', 'vp', 'starting', 'buildings', 'ships', 'tracks',
                'basic_count', 'advanced_count', 'federation_count'
            }, 'Invalid BGA seat evidence')
            faction, score, bid = (seat[key] for key in ('faction', 'final_vp', 'bid_vp'))
            _require(isinstance(faction, str) and faction in FACTIONS and faction not in factions,
                     'Invalid or duplicate BGA faction')
            factions.add(faction)
            _require(type(score) is int and type(bid) is int and 0 <= bid <= 150
                     and 100 <= score + bid <= 500, 'BGA score outside the accepted range')
            parts = seat['vp']
            _require(isinstance(parts, dict) and set(parts) <= KEYS and
                     all(type(v) is int and -500 <= v <= 500 for v in parts.values()) and
                     all(parts.get(k, 0) <= 0 for k in ('auction', 'charging', 'ship-entry')) and
                     parts.get('auction', 0) == -bid and
                     10 + sum(parts.values()) == score, 'BGA score ledger does not reconcile')
            _require(_counts(seat['starting']) and _counts(seat['buildings']), 'Invalid BGA buildings')
            tracks = seat['tracks']
            _require(isinstance(tracks, list) and len(tracks) == 6 and
                     all(type(n) is int and 0 <= n <= 5 for n in tracks), 'Invalid BGA research levels')
            for key in ('basic_count', 'advanced_count', 'federation_count'):
                _require(type(seat[key]) is int and 0 <= seat[key] <= 20, 'Invalid BGA tile count')
            if 'federations' in seat:
                tiles = seat['federations']
                _require(isinstance(tiles, list) and len(tiles) == seat['federation_count'] and
                         all(isinstance(t, str) and t in FEDERATIONS for t in tiles),
                         'Invalid BGA federation tile evidence')
            # Exact tile identities are optional; counts remain mandatory.
            # A face-up basic list can be shorter than basic_count because a
            # basic tile covered by an advanced tile is no longer face-up.
            for dim, field, known in (('basic', 'basic_count', BASIC_TILES),
                                      ('advanced', 'advanced_count', ADVANCED_TILES)):
                if dim not in seat:
                    continue
                tiles = seat[dim]
                _require(isinstance(tiles, list) and len(tiles) == len(set(tiles)) and
                         all(isinstance(t, str) and t in known for t in tiles),
                         'Invalid BGA ' + dim + ' tile evidence')
                if dim == 'advanced':
                    _require(len(tiles) == seat[field], 'Invalid BGA advanced tile evidence')
                else:
                    _require(len(tiles) <= seat[field], 'Invalid BGA basic tile evidence')
            ships = seat['ships']
            _require(isinstance(ships, list) and all(isinstance(s, str) and s in SHIPS for s in ships)
                     and len(ships) == len(set(ships)), 'Invalid BGA ship evidence')
        scores = [s['final_vp'] for s in seats]
        top_count = scores.count(max(scores))
        for seat in seats:
            score, faction, bid = seat['final_vp'], seat['faction'], seat['bid_vp']
            profile = dict.fromkeys(DIMENSIONS)
            # Old supplements recorded Explore actions only. Add guaranteed setup
            # occupancy without mutating the supplied evidence or assuming a VP cost.
            ships = sorted(set(seat['ships']).union(lost_fleet_starting_ships(faction)))
            profile.update(buildings=seat['buildings'], tracks=seat['tracks'], ships=ships)
            for dim, field in (('basic', 'basic_count'), ('advanced', 'advanced_count'),
                               ('federations', 'federation_count')):
                if not seat[field]:
                    profile[dim] = []
            if 'federations' in seat:
                profile['federations'] = sorted(seat['federations'])
            for dim in ('basic', 'advanced'):
                if dim in seat:
                    profile[dim] = sorted(seat[dim])
            out.append({
                'source': 'bga', 'game_id': 'bga:' + table, 'ruleset': 'lost-fleet',
                'player_count': len(seats),
                'faction': faction, 'opponents': sorted(factions - {faction}),
                'score': score, 'score_before_bid': score + bid, 'bid': bid,
                'rank': 1 + sum(s > score for s in scores),
                'win_share': 1 / top_count if score == max(scores) else 0,
                'score_verified': True, 'score_delta': 0,
                # Ratings from different sites are not directly comparable.
                'elo': None, 'table_elo': None, 'opponent_elo': None,
                'layout': 'unknown', 'auction': 'unknown', 'faction_variant': 'unknown',
                'lf_2p_4qic_effective': False,
                # The named map and score ledger are verified, not BGS's tile IDs or scoring categories.
                'round_scorings': [], 'final_scorings': [], 'technologies': {},
                'ship_technologies': {}, 'owned_technologies': None,
                'initial_structures': dict(zip(STRUCTURE_ORDER, seat['starting'])),
                'round_one_structures': dict(zip(STRUCTURE_ORDER, seat['buildings'])),
                'round_one_opening': profile,
                'scoring_vp': None, 'vp_ledger_complete': False, 'vp_sources': {},
                'vp_sources_raw': {'initial': 10, **seat['vp']},
            })
    return tuple(out)


class Supplement:
    """Fail closed without touching the main release; cache one file version."""
    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.lock = Lock()
        self.cached = None, ()

    def snapshot(self):
        if self.path is None:
            return None, ()
        with self.lock:
            try:
                stat = self.path.stat()
                v = stat.st_ino, stat.st_mtime_ns, stat.st_size
                if v != self.cached[0]:
                    rows = ()
                    try:
                        with self.path.open('rb') as f:
                            data = f.read(MAX_BYTES + 1)
                        _require(len(data) <= MAX_BYTES, 'BGA supplement too large')
                        rows = normalize(json.loads(data))
                    except (OSError, ValueError, TypeError):
                        pass
                    self.cached = v, rows
                return self.cached
            except OSError:
                self.cached = None, ()
                return self.cached
