"""Read saved public Nublo pages for ONE BGA table; serve an opt-in local preview."""
import argparse
from collections import Counter
from html import unescape
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlsplit
from wsgiref.simple_server import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gaia_stats.chart_groups import STRUCTURE_ORDER
from gaia_stats.cohort import OPENING_EXPLORER_ASSETS, response
from gaia_stats.openings import DIMENSIONS, checked_filters, report

BUILDINGS = dict(zip((4, 5, 6, 9, 7, 8), STRUCTURE_ORDER))
OTHER = {1, 2, 50}  # Satellite, Gaiaformer, Shuttle: not the six opening building types.
FACTIONS = {'firacs': 'firaks', 'bal-t-aks': 'baltaks', 'bal-taks': 'baltaks'}
BOUNDED = 2 * 1024 * 1024
FLIGHT = re.compile(r'self\.__next_f\.push\((\[1,.*?\])\)</script>', re.S)


def read(path):
    with open(path, 'rb') as source:
        data = source.read(BOUNDED + 1)
    if len(data) > BOUNDED:
        raise ValueError('Input too large; save only the single setup page.')
    return data.decode('utf-8')


def field(payload, name):
    positions = list(re.finditer(r'"'+re.escape(name)+r'"\s*:\s*', payload))
    if len(positions) != 1:
        raise ValueError('Missing or ambiguous replay field: '+name)
    return json.JSONDecoder().raw_decode(payload[positions[0].end():])[0]


def official_scores(html, table, names):
    """Match the public results card to the same four seats, not score components."""
    urls = re.findall(r'<meta property="og:url"\s+content="([^"]+)"', html)
    if len(urls) != 1:
        raise ValueError('No verified BGA results URL')
    url = urlsplit(unescape(urls[0]))
    if (url.scheme != 'https' or url.hostname not in ('boardgamearena.com', 'en.boardgamearena.com')
            or url.path != '/table' or parse_qs(url.query).get('table') != [str(table)]):
        raise ValueError('Wrong BGA scoreboard table')
    lines = re.findall(r'<meta property="og:description"\s+content="([^"]+)"', html)
    if len(lines) != 1:
        raise ValueError('No public scoreboard metadata')
    entries = re.findall(r'\d+(?:st|nd|rd|th) (.+?) \((-?\d+) pts\)', unescape(lines[0]))
    if len(entries) != 4 or {name for name, _ in entries} != set(names):
        raise ValueError('BGA scoreboard does not match all four replay seats')
    return {names[name]:int(score) for name,score in entries}


def parse_setup(html, table, results_html=None):
    """Return sanitized board counts and raw provider setup codes (not BGS IDs)."""
    payload = ''.join(json.loads(m[1])[1] for m in FLIGHT.finditer(html))
    if field(payload, 'tableId') != table:
        raise ValueError('Wrong table')
    players = field(payload, 'timelinePlayers')
    official = unescape(re.search(r'href="(https://boardgamearena\.com/table\?table=\d+)"', html)[1])
    if parse_qs(urlsplit(official).query).get('table') != [str(table)]:
        raise ValueError('Wrong linked BGA table')
    slots = re.search(r'href="(/builder\?[^"]+)"', html)
    query = parse_qs(urlsplit(unescape(slots[1])).query) if slots else {}
    if query.get('lf') != ['1'] or query.get('p') != ['4'] or len(players) != 4:
        raise ValueError('Pilot accepts one four-seat Lost Fleet setup')
    faction_by_player = {}
    for row in players:
        name = re.sub(r'[^a-z]+', '-', row['raceName'].lower()).strip('-')
        faction_by_player[row['playerId']] = FACTIONS.get(name, name)
    if len(faction_by_player) != 4 or len(set(faction_by_player.values())) != 4:
        raise ValueError('Expected four distinct seats and factions')
    setup = {}
    for field_name, count in {'std':9, 'adv':7, 'shp':3, 'shf':4, 'rnd':6, 'fin':2}.items():
        raw = query.get(field_name, [])
        if len(raw) != count or any(not re.fullmatch(r'\d+:\d+', s) for s in raw):
            raise ValueError('Malformed setup: '+field_name)
        slots = {int(s.split(':')[0]): int(s.split(':')[1]) for s in raw}
        if set(slots) != set(range(count)):
            raise ValueError('Non-unique setup slots: '+field_name)
        setup[field_name] = slots
    board = {}
    rounds = []
    for step in field(payload, 'timeline')['steps']:
        rnd = step['round']
        if type(rnd) is not int or not 0 <= rnd <= 6 or (rounds and rnd < rounds[-1]):
            raise ValueError('Invalid round sequence')
        rounds.append(rnd)
        if rnd > 1:
            continue
        for delta in step['changes']:
            if 'structures' not in delta:
                continue
            if not isinstance(delta['structures'], list):
                raise ValueError('Unknown structure delta')
            board[delta['hex']] = delta['structures']
    if set(rounds) != set(range(7)):
        raise ValueError('Incomplete map timeline')
    counts = {p:Counter() for p in faction_by_player}
    for stack in board.values():
        for piece in stack:
            owner, kind = piece['playerId'], piece['buildingId']
            if owner not in counts or kind not in BUILDINGS.keys() | OTHER:
                raise ValueError('Unknown owner or structure type')
            if kind in BUILDINGS:
                counts[owner][BUILDINGS[kind]] += 1
    seated = {faction:tuple(counts[p][k] for k in STRUCTURE_ORDER)
              for p, faction in faction_by_player.items()}
    if not all(sum(b) for b in seated.values()):
        raise ValueError('Missing Round 1 buildings for a seat')
    reported = None
    if results_html is not None:
        names = {row['playerName']:faction_by_player[row['playerId']] for row in players}
        reported = official_scores(results_html, table, names)
    return {'table':table, 'setup_codes':setup, 'seats':seated, 'round_one_map_steps':rounds.count(1),
            'displayed_final_vp':reported}


def build_report(pilot, filters):
    elo = checked_filters(filters)
    faction = filters.get('faction')
    applicable = (filters['ruleset'] == 'lost-fleet' and
                  filters.get('player_count') in (None, '', '4') and
                  filters.get('lf_2p_4qic_mode') != 'variant-only' and elo is None)
    # This is a map reconstruction, not a validated competitive score feed.
    signatures = (((buildings,) + (None,) * (len(DIMENSIONS)-1), 1, 0, 0)
                  for name, buildings in pilot['seats'].items()
                  if applicable and (not faction or name == faction))
    return report(signatures, filters['ruleset'])


def application(pilot):
    def app(environ, respond):
        path = environ['PATH_INFO']
        query = {key:values[-1] for key,values in parse_qs(environ.get('QUERY_STRING', '')).items()}
        status, kind = '200 OK', 'application/json'
        try:
            if environ.get('REQUEST_METHOD') != 'GET':
                status, output = '405 Method Not Allowed', b'{"error":"Read only"}'
            elif path == '/cohort/api/openings':
                output = json.dumps(build_report(pilot, query)).encode()
            elif path == '/cohort/api/catalog':
                output = json.dumps({'faction':sorted(pilot['seats']) if query.get('ruleset') == 'lost-fleet' else []}).encode()
            elif path in OPENING_EXPLORER_ASSETS or path == '/cohort/tile-labels.js':
                output, kind = response(None, path, {})
                if output.startswith(b'<!doctype html'):
                    output = output.replace(b'<h1>Round 1 explorer</h1>', b'<h1>BGA one-game pilot</h1>', 1).replace(
                        b'<p class="kicker">Opening analysis</p>',
                        b'<p class="kicker">Local preview only. Map evidence; no verified scores or acquisitions.</p>', 1)
            else:
                status, output = '404 Not Found', b'{"error":"Preview only"}'
        except (KeyError, ValueError):
            status, output = '400 Bad Request', b'{"error":"Unsupported preview query"}'
        respond(status, [('Content-Type',kind), ('Cache-Control','no-store')])
        return [output]
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--table', required=True, type=int)
    parser.add_argument('--setup-html', required=True)
    parser.add_argument('--results-html', help='Optional saved official public results page')
    parser.add_argument('--serve', type=int, metavar='PORT')
    args = parser.parse_args()
    pilot = parse_setup(read(args.setup_html), args.table, read(args.results_html) if args.results_html else None)
    if args.serve:
        with make_server('127.0.0.1', args.serve, application(pilot)) as server:
            print(f'Local pilot: http://127.0.0.1:{args.serve}/cohort/opening-explorer', flush=True)
            server.serve_forever()
    else:
        print(json.dumps({**pilot, 'opening_report':build_report(pilot, {'ruleset':'lost-fleet'})}, indent=2))


if __name__ == '__main__':
    main()
