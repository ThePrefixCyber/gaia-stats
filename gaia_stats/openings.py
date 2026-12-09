"""Round-one state and compact, privacy-preserving cohort signatures."""
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3

from .analysis import QIC_MODES, variant_included
from .chart_groups import STRUCTURE_ORDER, opening_configuration, technology_id
from .identifiers import url_segment, valid_slug

OPENING_REVISION = 1
DIMENSIONS = ('buildings', 'basic', 'advanced', 'tracks', 'ships', 'federations')
TRACKS = ('terra', 'nav', 'int', 'gaia', 'eco', 'sci')
SHIPS = frozenset(('twilight', 'rebellion', 'tfmars', 'eclipse'))
TOKEN = re.compile(r'(?:fed[1-6]|gleens|ship-fed-[a-z]+)\Z')
FACTION = re.compile(r'[a-z][a-z-]{0,39}\Z')
ANNOTATION = re.compile(r'\((\d+)\s*(?:⇒|->)\s*(\d+)\)')
ALLOWED = {'ruleset', 'player_count', 'faction', 'min_elo', 'lf_2p_4qic_mode', 'include_bga'}
MAX_FALLBACK_GAMES = 512
MAX_FALLBACK_BYTES = 64 * 1024 * 1024


def lost_fleet_starting_ships(faction):
    """Faction-board setup, not a paid Explore action."""
    return ('tfmars',) if faction == 'moweyds' else ()


def reconstruct(data, factions, lost_fleet):
    """Read confirmed commands; use final state only to verify or roll back.

    Tile IDs come from position maps and retained tile history (ship tiles
    disappear from supply). Subtract later research upgrades from final levels
    to retain setup levels and variant differences. Missing evidence is null.
    """
    slots = {}
    for name in ('techs', 'spaceshipTechs'):
        supply = data.get('tiles', {}).get(name, {})
        slots.update({pos: tile['tile'] for pos, tile in supply.items()
                      if isinstance(tile, dict) and isinstance(tile.get('tile'), str)})
    history = data.get('moveHistory', [])
    timeline = {faction: [] for faction in factions}
    rounds, seen = set(), set()
    later_move = len(history)
    rnd = 0
    for entry in data.get('advancedLog', ()):
        if 'round' in entry:
            rnd = entry['round']
            rounds.add(rnd)
        if entry.get('phase') == 'endGame':
            rnd = 7
        idx = entry.get('move')
        if type(idx) is not int or idx in seen or not 0 <= idx < len(history):
            continue
        seen.add(idx)
        if rnd > 1:
            later_move = min(later_move, idx)
        move = history[idx]
        if not isinstance(move, str):
            continue
        actor, _, tail = move.partition(' ')
        if actor in timeline:
            timeline[actor].extend((rnd, c.strip()) for c in tail.split('.') if c.strip())

    missing_opening = set()
    missing_history = set()
    for i, move in enumerate(history):
        if i in seen or not isinstance(move, str):
            continue
        actor = move.partition(' ')[0]
        if actor in timeline:
            missing_history.add(actor)
            if i < later_move:
                missing_opening.add(actor)

    states = {p['faction']: p.get('data', {}) for p in data['players']}
    result = {}
    for faction in factions:
        dims = dict.fromkeys(DIMENSIONS)
        result[faction] = dims
        if not {1, 2} <= rounds or faction in missing_opening:
            continue
        state = states.get(faction, {})
        places, active = {}, {}
        ships = set(lost_fleet_starting_ships(faction)) if lost_fleet else set()
        known = {dim: True for dim in ('buildings', 'basic', 'advanced', 'ships', 'federations')}
        learned = defaultdict(set)
        final_tiles = state.get('tiles', {}).get('techs')
        if isinstance(final_tiles, list):
            for tile in final_tiles:
                if isinstance(tile.get('pos'), str) and isinstance(tile.get('tile'), str):
                    learned[tile['pos']].add(tile['tile'])
        upgrades = defaultdict(list)
        fed_by_round = []
        gleens_placed = False
        for rnd, command in timeline[faction]:
            word, *args = command.split()
            if word == 'up' and args and not args[0].startswith('('):
                track = args[0]
                if track in TRACKS:
                    ann = ANNOTATION.search(command)
                    upgrades[track].append((rnd, tuple(map(int, ann.groups())) if ann else None))
                elif track != 'dip':
                    upgrades['?'].append((rnd, None))
            if word == 'federation':
                tile = args[1] if len(args) >= 2 else ''
                if TOKEN.fullmatch(tile):
                    fed_by_round.append((rnd, tile))
                elif rnd <= 1:
                    known['federations'] = False
            # Gleens' PI grants a tile implicitly. Later rescoring never adds one.
            if faction == 'gleens' and word == 'build' and args[:1] == ['PI'] and not gleens_placed:
                fed_by_round.append((rnd, 'gleens'))
                gleens_placed = True
            if rnd > 1:
                continue
            if word == 'build':
                if len(args) < 2:
                    known['buildings'] = False
                elif args[0] in STRUCTURE_ORDER or args[0] in ('gf', 'sp'):
                    places[args[1]] = args[0]
                else:
                    known['buildings'] = False
            elif word == 'lostPlanet':
                if not args:
                    known['buildings'] = False
                else:
                    places[args[0]] = 'm'
            elif word == 'swap-PI':
                institutes = [pos for pos, kind in places.items() if kind == 'PI']
                if not args or len(institutes) != 1 or places.get(args[0]) != 'm':
                    known['buildings'] = False
                else:
                    places[institutes[0]], places[args[0]] = 'm', 'PI'
            elif word == 'tech':
                pos = args[0] if args else ''
                advanced = pos.startswith('adv-')
                tile = slots.get(pos)
                if tile is None and len(learned[pos]) == 1:
                    tile = next(iter(learned[pos]))
                if not tile or (learned[pos] and tile not in learned[pos]):
                    known['advanced' if advanced else 'basic'] = False
                    if not pos:
                        known['advanced'] = False
                else:
                    active[pos] = technology_id(tile, advanced)
            elif word == 'cover':
                if not args or args[0] not in active:
                    known['basic'] = False
                else:
                    active.pop(args[0])
            elif word == 'explore':
                if not args or args[0] not in SHIPS:
                    known['ships'] = False
                else:
                    ships.add(args[0])
        if places and known['buildings']:
            counter = Counter(places.values())
            dims['buildings'] = [counter[k] for k in STRUCTURE_ORDER]
        # A tile covered in a later round is still face-up in R1.
        for dim in ('basic', 'advanced'):
            if known[dim]:
                dims[dim] = sorted(tile for slot, tile in active.items()
                                   if slot.startswith('adv-') == (dim == 'advanced'))
        # Occupancy never decreases. The round-one set must remain present
        # in the end-state if a version of the export includes that field.
        final_ships = state.get('explorationShips')
        if isinstance(final_ships, dict) and not ships <= final_ships.keys():
            known['ships'] = False
        if known['ships']:
            dims['ships'] = sorted(ships)
        final_research = state.get('research', {})
        levels = []
        terra_five_round = None
        for track in TRACKS:
            final = final_research.get(track)
            advances = upgrades[track]
            if type(final) is not int or not 0 <= final <= 5 or final < len(advances) or upgrades['?']:
                break
            level = final - len(advances)
            round_one = level
            for rnd, evidence in advances:
                if evidence is not None and evidence != (level, level + 1):
                    break
                level += 1
                if rnd <= 1:
                    round_one = level
                if track == 'terra' and level == 5:
                    terra_five_round = rnd
            else:
                levels.append(round_one)
                continue
            break
        if len(levels) == len(TRACKS) and faction not in missing_history and later_move < len(history):
            dims['tracks'] = levels
        end_feds = state.get('tiles', {}).get('federations')
        end_ship_feds = state.get('spaceshipFederations')
        if known['federations'] and faction not in missing_history:
            verified = isinstance(end_feds, list)
            if verified:
                final_tokens = Counter(x.get('tile') for x in end_feds + (end_ship_feds or []))
                explicit = Counter(tile for _, tile in fed_by_round)
                remainder = final_tokens - explicit
                if explicit - final_tokens:
                    known['federations'] = False
                elif sum(remainder.values()) == 1 and terra_five_round is not None:
                    tile = next(iter(remainder))
                    if tile and TOKEN.fullmatch(tile):
                        fed_by_round.append((terra_five_round, tile))
                    else:
                        known['federations'] = False
                elif remainder:
                    known['federations'] = False
            if not verified and terra_five_round is not None and terra_five_round <= 1:
                known['federations'] = False
            if known['federations']:
                dims['federations'] = sorted(tile for rnd, tile in fed_by_round if rnd <= 1)
    return result


def legacy_dimensions(structures, ruleset):
    config = opening_configuration(structures)
    return [tuple(config[2].values()) if config else None, None, None, None,
            () if ruleset == 'base' else None, None]


def dimensions(values, structures, ruleset):
    legacy = legacy_dimensions(structures, ruleset)
    if not isinstance(values, dict):
        return legacy
    return [tuple(value) if isinstance(value, list) else None if key in values else legacy[i]
            for i, key in enumerate(DIMENSIONS) for value in (values.get(key),)]


def checked_filters(filters):
    if set(filters) - ALLOWED:
        raise ValueError('Unsupported Round 1 filter')
    if filters.get('ruleset') not in ('base', 'lost-fleet'):
        raise ValueError('Choose Base Game or Lost Fleet')
    if filters.get('player_count') not in (None, '', '2', '3', '4'):
        raise ValueError('Choose 2, 3 or 4 players')
    if filters.get('faction') and not FACTION.fullmatch(filters['faction']):
        raise ValueError('Invalid faction')
    elo = filters.get('min_elo')
    if elo and (not re.fullmatch(r'[0-9]{1,6}', elo) or int(elo) <= 0):
        raise ValueError('Enter a positive whole-number Elo')
    if filters.get('lf_2p_4qic_mode', 'standard-only') not in QIC_MODES:
        raise ValueError('Invalid Lost Fleet setup variant')
    return int(elo) if elo else None


def report(signatures, ruleset):
    """Intern values with 0=unknown, preserving weighted score/count exactly."""
    dictionaries = {key: [None] for key in DIMENSIONS}
    ids = [{None: 0} for _ in DIMENSIONS]
    coverage = dict.fromkeys(DIMENSIONS, 0)
    groups = {}
    samples = 0
    for signature, count, score_n, score_sum in signatures:
        samples += count
        index = []
        for key, mapping, value in zip(DIMENSIONS, ids, signature):
            if value not in mapping:
                mapping[value] = len(dictionaries[key])
                dictionaries[key].append(value)
            index.append(mapping[value])
            if value is not None:
                coverage[key] += count
        existing = groups.setdefault(tuple(index), [0, 0, 0])
        existing[0] += count
        existing[1] += score_n
        existing[2] += score_sum
    return {'version': 1, 'ruleset': ruleset, 'samples': samples, 'dimensions': DIMENSIONS,
            'coverage': coverage, 'dictionaries': dictionaries,
            'rows': [(*index, *aggregate) for index, aggregate in groups.items()]}


def lf_signatures(rows, filters, elo, fallback, *, games=False):
    for row in rows:
        if row['ruleset'] != 'lost-fleet' or not row.get('score_verified') or not variant_included(row, filters):
            continue
        if filters.get('player_count') and int(filters['player_count']) != row['player_count']:
            continue
        if filters.get('faction') and filters['faction'] != row['faction']:
            continue
        if elo is not None and (row.get('elo') is None or row['elo'] < elo):
            continue
        state = row.get('round_one_opening') or fallback.get((row['game_id'], row['faction']))
        score = row.get('score')
        scored = isinstance(score, (float, int)) and math.isfinite(score)
        signature = dimensions(state, row.get('round_one_structures'), 'lost-fleet')
        if games:
            if scored:
                yield row['game_id'], row['faction'], score, signature
        else:
            yield signature, 1, int(scored), score if scored else 0


def base_signatures(path, filters, elo, sidecar=None, release=None, *, games=False, need_profile=True):
    from .base_cohort import connect
    clauses, params = [], []
    for key in ('player_count', 'faction'):
        if filters.get(key):
            clauses.append('o.'+key+' = ?')
            params.append(filters[key])
    if elo is not None:
        clauses.append('o.elo >= ?')
        params.append(elo)
    where = ' WHERE ' + ' AND '.join(clauses) if clauses else ''
    with closing(connect(path)) as db:
        # A read transaction pins the attachment and metadata check together if
        # a refresh atomically swaps in a new supplement during this request.
        db.execute('BEGIN')
        supplemental = False
        if sidecar and release:
            try:
                db.execute('ATTACH DATABASE ? AS opening_cache',
                           (Path(sidecar).resolve().as_uri()+'?mode=ro',))
                marker = db.execute("SELECT value FROM opening_cache.meta WHERE key='ready'").fetchone()
                supplemental = marker == (release,)
            except sqlite3.Error:
                pass
        profile = "json_extract(o.payload,'$.round_one_opening')"
        join = ''
        if supplemental:
            profile = f'coalesce({profile},c.profile)'
            join = ' LEFT JOIN opening_cache.openings c ON c.game_id=o.game_id AND c.faction=o.faction'
        if games:
            opening = f"{profile}, json_extract(o.payload,'$.round_one_structures')" if need_profile else 'NULL, NULL'
            if not need_profile:
                join = ''
            sql = f"""SELECT o.game_id, o.faction, json_extract(o.payload,'$.score') AS score, {opening}
                      FROM observations o{join}{where} ORDER BY score DESC, o.game_id, o.faction"""
            for game_id, faction, score, state, structures in db.execute(sql, params):
                if score is not None:
                    signature = (dimensions(json.loads(state) if state else None,
                                            json.loads(structures) if structures else None, 'base')
                                 if need_profile else None)
                    yield game_id, faction, score, signature
            return
        sql = f"""SELECT opening, structures, count(*), count(score), coalesce(sum(score),0)
                  FROM (SELECT {profile} AS opening,
                               json_extract(o.payload,'$.round_one_structures') AS structures,
                               json_extract(o.payload,'$.score') AS score
                        FROM observations o{join}{where})
                  GROUP BY opening, structures"""
        for opening, structures, count, score_n, score_sum in db.execute(sql, params):
            yield dimensions(json.loads(opening) if opening else None,
                             json.loads(structures) if structures else None, 'base'), count, score_n, score_sum


GAME_PAGE_SIZE = 50


def game_list_filters(filters):
    """Decode the semantic breadcrumb, independent of per-response dictionary IDs."""
    filters = dict(filters)
    path_raw = filters.pop('game_path', '[]')
    offset_raw = filters.pop('offset', '0')
    elo = checked_filters(filters)
    if len(path_raw) > 4096 or not re.fullmatch(r'[0-9]{1,6}', offset_raw):
        raise ValueError('Invalid game list scope')
    try:
        path = json.loads(path_raw)
    except (ValueError, RecursionError):
        raise ValueError('Invalid game list scope') from None
    if not isinstance(path, list) or len(path) > 18:
        raise ValueError('Invalid game list scope')
    for entry in path:
        if not isinstance(entry, list) or len(entry) != 3:
            raise ValueError('Invalid game list scope')
        dim, kind, value = entry
        if dim == 'buildings':
            valid = ((kind == 'family' and type(value) is int and 0 <= value <= 5)
                     or (kind == 'piece' and isinstance(value, list) and len(value) == 2
                         and all(type(n) is int for n in value) and 0 <= value[0] <= 5 and 1 <= value[1] <= 252)
                     or (kind in ('end', 'missing', 'empty') and value is None))
        else:
            valid = (dim in DIMENSIONS and (
                (kind == 'count' and type(value) is int and 0 <= value <= 255)
                or (kind == 'missing' and value is None)
                or (kind == 'identity' and isinstance(value, list) and len(value) <= 64
                    and all((type(x) is int and 0 <= x <= 255) if dim == 'tracks'
                            else isinstance(x, str) and len(x) <= 100 for x in value))))
        if not valid:
            raise ValueError('Invalid game list scope')
    return filters, elo, path, int(offset_raw)


def matches_game_scope(signature, path):
    """Mirror the chart: building family then descending pieces, or count then identity."""
    pieces = None
    depth = 0
    for dim, kind, wanted in path:
        value = signature[DIMENSIONS.index(dim)]
        if kind == 'missing':
            if value is not None:
                return False
        elif value is None:
            return False
        elif dim == 'buildings':
            if pieces is None:
                pieces = [(i, value[i]) for i in range(5, -1, -1) if value[i]]
            if kind == 'empty' and pieces:
                return False
            if kind == 'family' and (not pieces or pieces[0][0] != wanted):
                return False
            if kind == 'piece':
                if depth >= len(pieces) or pieces[depth] != tuple(wanted):
                    return False
                depth += 1
            if kind == 'end' and depth != len(pieces):
                return False
        elif kind == 'count':
            if (sum(value) if dim == 'tracks' else len(value)) != wanted:
                return False
        elif value != tuple(wanted):
            return False
    return True


def game_page(observations, path, offset):
    """Input is score-ordered. Keep only the highest matching seat per game."""
    from .bga import TABLE
    seen, items = set(), []
    for game_id, faction, score, signature in observations:
        if game_id in seen or not matches_game_scope(signature, path):
            continue
        if game_id.startswith('bga:') and TABLE.fullmatch(game_id[4:]):
            source, label = 'BGA', game_id[4:]
            url = 'https://boardgamearena.com/table?table=' + label
        elif valid_slug(game_id):
            source, label = 'BGS', game_id
            url = 'https://www.boardgamers.space/game/' + url_segment(label)
        else:
            continue
        seen.add(game_id)
        if len(seen) <= offset:
            continue
        if len(items) == GAME_PAGE_SIZE:
            return {'items': items, 'more': True}
        items.append({'url': url, 'source': source, 'label': label, 'faction': faction, 'score': score})
    return {'items': items, 'more': False}


def accepted_lf_fallback(archive, rows):
    """Read exact published LF game/seat/score matches, bounded once per release."""
    expected = defaultdict(dict)
    for row in rows:
        if row.get('ruleset') == 'lost-fleet' and not isinstance(row.get('round_one_opening'), dict):
            expected[row['game_id']][row['faction']] = row['score']
    if not expected or len(expected) > MAX_FALLBACK_GAMES:
        return {}
    archive = Path(archive)
    db_path = archive / 'archive.sqlite3'
    if not db_path.is_file():
        return {}
    result = {}
    bytes_read = 0
    try:
        with closing(sqlite3.connect(db_path.resolve().as_uri()+'?mode=ro',uri=True, timeout=.25)) as db:
            for slug, sha in db.execute('SELECT slug,sha256 FROM exports WHERE mode=? AND status=?',
                                        ('lost-fleet', 'accepted')):
                if slug not in expected or not valid_slug(slug):
                    continue
                try:
                    path = archive / 'lost-fleet' / 'raw' / (slug + '.json')
                    with path.open('rb') as stream:
                        remaining = MAX_FALLBACK_BYTES - bytes_read
                        raw = stream.read(min(2 * 1024 * 1024, remaining) + 1)
                    bytes_read += len(raw)
                    if bytes_read > MAX_FALLBACK_BYTES:
                        break
                    if len(raw) > 2 * 1024 * 1024 or hashlib.sha256(raw).hexdigest() != sha:
                        continue
                    game = json.loads(raw)
                    players = {p['faction']: p['score'] for p in game['players']}
                    if game.get('slug') != slug or players != expected[slug] or game.get('status') != 'ended':
                        continue
                    decoded = reconstruct(game['data'], tuple(players), True)
                    result.update({(slug, faction): state for faction, state in decoded.items()})
                except (OSError, TypeError, ValueError, KeyError, AttributeError):
                    continue
    except sqlite3.Error:
        pass
    return result


def sidecar_version(path, release):
    """Only an atomically completed supplement for this exact release is visible."""
    if not path or not release:
        return None
    try:
        info = Path(path).stat()
        with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro', uri=True)) as db:
            ready = db.execute("SELECT value FROM meta WHERE key='ready'").fetchone()
        if ready and ready[0] == release:
            return info.st_mtime_ns, info.st_size, info.st_ino
    except (OSError, sqlite3.Error):
        pass
    return None
