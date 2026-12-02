"""Bulk-extract finished two-, three- and four-player Lost Fleet games from Board Game Arena.

Sources per game:
  - Nublo's Gaia Project Search (gaia-project-search.vercel.app): enumeration
    (isLostFleet, 4 players), faction names, official final scores, auction
    faction costs and per-round research levels (round 1 = the site's tracks).
  - Board Game Arena archive log (POST /archive/archive/logs.html): the signed
    VP ledger, explored ships, owned tiles, federations and starting buildings.
  - Nublo's game-setup page: the map timeline used to cross-check Round 1
    buildings; the BGA log replay is the fallback.

Every seat must reconcile: 10 + sum(vp ledger) == the official final score.
Games that fail any check are skipped and reported, never guessed.

Usage:
  BGA_USER=... BGA_PASSWORD=... python3 tools/bga_lost_fleet_extract.py \
      --out data/bga-lost-fleet.json --report data/bga-lost-fleet-report.json

The Board Game Arena credentials are only read from the environment; the
session cookie jar is cached at --cookies (outside the repository).
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import random
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gaia_stats.bga import FACTIONS, normalize

NUBLO = "https://gaia-project-search.vercel.app"
BGA = "https://en.boardgamearena.com"
SEARCH = NUBLO + "/api/search"
LOGS = BGA + "/archive/archive/logs.html"
ACCOUNT = BGA + "/account"
LOGIN = BGA + "/account/auth/loginUserWithPassword.html"
SETUP = NUBLO + "/game-setup?table="
FLIGHT = re.compile(r'self\.__next_f\.push\((\[1,.*?\])\)</script>', re.S)
VP_TOKEN = re.compile(r"\[VP(-?\d+)\]")

RACES = ('Terrans', 'Lantids', 'Xenos', 'Gleens', 'Taklons', 'Ambas',
         'Hadsch Hallas', 'Ivits', 'Geodens', "Bal T'aks", 'Firacs', 'Bescods',
         'Nevlas', 'Itars', 'Tinkeroids', 'Darkanians', 'Moweyds', 'Space Giants')
RACE_ID = {name: i + 1 for i, name in enumerate(RACES)}
SLUGS = {'Terrans': 'terrans', 'Lantids': 'lantids', 'Xenos': 'xenos', 'Gleens': 'gleens',
         'Taklons': 'taklons', 'Ambas': 'ambas', 'Hadsch Hallas': 'hadsch-hallas',
         'Ivits': 'ivits', 'Geodens': 'geodens', "Bal T'aks": 'baltaks', 'Firacs': 'firaks',
         'Bescods': 'bescods', 'Nevlas': 'nevlas', 'Itars': 'itars', 'Tinkeroids': 'tinkeroids',
         'Darkanians': 'darkanians', 'Moweyds': 'moweyds', 'Space Giants': 'space-giants'}
BUILDING = {4: 0, 5: 1, 6: 2, 9: 3, 7: 4, 8: 5}  # mine, TS, lab, PI, academy L, academy R
UPGRADE_FROM = {5: 4, 6: 5, 9: 5, 7: 6, 8: 6}
SHIP = {15: 'eclipse', 16: 'tfmars', 17: 'rebellion', 18: 'twilight'}


def http(url, data=None, headers=None, cookies=None, timeout=60):
    body = urlencode(data).encode() if data else None
    head = dict(headers or {})
    if cookies:
        head['Cookie'] = cookies
    if body:
        head['Content-Type'] = 'application/x-www-form-urlencoded'
    with urlopen(Request(url, body, head), timeout=timeout) as r:
        return r.status, r.getheaders(), r.read()


class Session:
    """Board Game Arena login held in a curl-style cookie jar file."""

    def __init__(self, jar, user=None, password=None):
        self.jar, self.user, self.password, self.token = Path(jar), user, password, None

    def _jar_rows(self):
        try:
            return [l for l in self.jar.read_text().splitlines() if "\t" in l]
        except OSError:
            return []

    def _load(self):
        pairs = []
        for line in self._jar_rows():
            fields = line.split("\t")
            if len(fields) == 7 and 'boardgamearena.com' in fields[0]:
                pairs.append(f"{fields[5]}={fields[6]}")
        return "; ".join(pairs)

    def _absorb(self, raw_headers):
        """Merge any Set-Cookie headers into the jar."""
        rows = {r.split("\t")[5]: r for r in self._jar_rows()}
        changed = False
        for name, value in raw_headers:
            if name.lower() != 'set-cookie':
                continue
            first = value.split(';', 1)[0]
            if '=' not in first:
                continue
            cookie_name, cookie_value = first.split('=', 1)
            attrs = value.lower()
            domain = '.boardgamearena.com'
            secure = 'secure' in attrs
            expires = 'Thu, 01 Jan 2026 00:00:00 GMT'
            rows[cookie_name] = '\t'.join((domain, 'FALSE', '/', 'TRUE' if secure else 'FALSE',
                                          expires, cookie_name, cookie_value))
            changed = True
        if changed:
            self.jar.parent.mkdir(parents=True, exist_ok=True)
            self.jar.write_text("\n".join(rows.values()) + "\n")
        return changed

    def _refresh_token(self):
        """Fetch a request token tied to the current cookie session."""
        status, headers, raw = http(ACCOUNT, cookies=self._load() or None,
                                    headers={'User-Agent': 'gaia-stats-extractor/1.0'})
        m = re.search(r"requestToken: '([^']+)'", raw.decode('utf-8', 'replace'))
        if not m:
            raise RuntimeError('No BGA request token on the account page')
        self.token = m.group(1)
        self._absorb(headers)

    def ensure(self):
        """Return the cookie header, refreshing the token for this session."""
        if self.token is None:
            self._refresh_token()
        return self._load()

    def login(self):
        if not (self.user and self.password):
            raise RuntimeError('BGA session expired; set BGA_USER and BGA_PASSWORD to re-login')
        self.token = None
        self._refresh_token()
        status, headers, raw = http(LOGIN, cookies=self._load() or None,
                                    data={'username': self.user, 'password': self.password,
                                          'remember_me': 'true', 'request_token': self.token})
        result = json.loads(raw.decode('utf-8', 'replace'))
        if result.get('status') != 1:
            raise RuntimeError('BGA login failed: ' + raw.decode('utf-8', 'replace')[:200])
        self._absorb(headers)
        self.token = None
        return True

    def post(self, url, data, attempt=0):
        cookies = self.ensure()
        payload = dict(data, request_token=self.token)
        status, headers, raw = (None, [], b'')
        try:
            status, headers, raw = http(url, data=payload, cookies=cookies)
        except Exception:
            status = 0
        expired = False
        if status == 200:
            self._absorb(headers)
            try:
                result = json.loads(raw.decode('utf-8', 'replace'))
                text = str(result.get('error') or '')
                expired = (str(result.get('status')) == '0' and
                           (result.get('code') == 806 or 'logged into' in text or 'log in' in text))
            except Exception:
                return raw
            if not expired:
                return raw
        if attempt < 3:
            if expired:
                self.login()
            else:
                self.token = None
            return self.post(url, data, attempt + 1)
        raise RuntimeError(f'BGA request failed for {url} (HTTP {status})')


def fetch_json(url, data):
    req = Request(url, json.dumps(data).encode(), {'Content-Type': 'application/json'})
    with urlopen(req, timeout=60) as r:
        return json.load(r)


def enumerate_games(full=True):
    """Lost Fleet games indexed by Nublo, newest first.

    The search API caps a single listing at 100. The full sweep slices each
    player count by the winner's faction (18 disjoint buckets); the recent
    enumeration used by the incremental refresh just takes the newest 100
    per player count, which always contains freshly finished tables.
    """
    seen = {}
    counts = (2, 3, 4)
    for count in counts:
        buckets = [None] if not full else [None] + list(RACES)
        for bucket in buckets:
            body = {'isLostFleet': True, 'playerCounts': [count]}
            if bucket is not None:
                body['winnerRace'] = bucket
            data = fetch_json(SEARCH, body)
            for g in data['games']:
                seen[g['tableId']] = g
            time.sleep(0.5)
    return sorted(seen.values(), key=lambda g: -g['tableId'])


def notifs(log):
    for packet in log['data']['logs']:
        for item in packet.get('data', []):
            if isinstance(item, dict):
                yield item


def flight_payload(html):
    try:
        return ''.join(json.loads(m[1])[1] for m in FLIGHT.finditer(html))
    except Exception:
        return ""


def one_field(payload, name):
    hits = list(re.finditer(r'"' + re.escape(name) + r'"\s*:\s*', payload))
    if len(hits) != 1:
        return None
    try:
        return json.JSONDecoder().raw_decode(payload[hits[0].end():])[0]
    except Exception:
        return None


def timeline_seats(setup_html):
    """Round 1 and setup building counts per faction from the setup page."""
    payload = flight_payload(setup_html)
    players = one_field(payload, 'timelinePlayers')
    timeline = one_field(payload, 'timeline')
    if not players or not timeline:
        return None, None
    faction = {}
    for row in players:
        name = re.sub(r'[^a-z]+', '-', row['raceName'].lower()).strip('-')
        faction[row['playerId']] = {'firacs': 'firaks', 'bal-t-aks': 'baltaks'}.get(name, name)
    counts = {f: Counter() for f in faction.values()}
    steps = timeline['steps'] if isinstance(timeline, dict) else timeline
    board = {}
    for step in steps:
        if step.get('round', 0) > 1:
            continue
        for delta in step.get('changes', []):
            if 'structures' in delta:
                board[delta['hex']] = delta['structures']
    for stack in board.values():
        for piece in stack:
            owner = faction.get(piece.get('playerId'))
            if owner is not None and piece.get('buildingId') in BUILDING:
                counts[owner][BUILDING[piece['buildingId']]] += 1
    seats = {f: [c[i] for i in range(6)] for f, c in counts.items()}
    return seats, sorted(faction.values())


def extract(log, meta, setup_html):
    """Build one supplement game from the archive log plus search metadata."""
    roster = {p['id']: p['name'] for p in log['data']['players']}
    seats = {}
    for player in meta['players']:
        slug = SLUGS[player['raceName']]
        if slug not in FACTIONS:
            raise ValueError('unknown faction ' + player['raceName'])
        seats[player['playerName']] = {
            'faction': slug, 'final_vp': int(player['finalScore']), 'bid_vp': 0,
            'starting': [0] * 6, 'buildings': None, 'tracks': None, 'ships': [],
            'basic_count': 0, 'advanced_count': 0, 'federation_count': 0, 'vp': {},
        }
    if len(seats) not in (2, 3, 4):
        raise ValueError(f"{len(seats)} seats, expected two to four")
    events = list(notifs(log))
    r1_end = None
    rounds = 0
    for i, n in enumerate(events):
        if (n.get('log') or '') == 'Round ${roundNum} has ended':
            rounds = max(rounds, (n.get('args') or {}).get('roundNum') or 0)
            if (n.get('args') or {}).get('roundNum') == 1:
                r1_end = i
        if n.get('type') == 'notifyUpdate':
            cfg = (n.get('args') or {}).get('board', {}).get('config')
            if cfg is not None and not cfg.get('lostFleet'):
                raise ValueError('not a Lost Fleet table')
    if rounds != 6 or r1_end is None:
        raise ValueError(f'{rounds} rounds; no round-one boundary')

    replay = {name: {'start': Counter(), 'bld': Counter(), 'ships': set()} for name in seats}
    finals = {name: [] for name in seats}
    for n in events[:r1_end + 1]:
        a = n.get('args') or {}
        if not isinstance(a, dict):
            continue
        name = a.get('player_name')
        if name not in seats:
            continue
        log_text = n.get('log') or ''
        seat, state = seats[name], replay[name]
        if 'places a starting' in log_text and a.get('buildingId') in BUILDING:
            kind = BUILDING[a['buildingId']]
            state['start'][kind] += 1
            state['bld'][kind] += 1
        elif ('to build a [BUILDING' in log_text or 'builds a [BUILDING' in log_text
                or 'to place a [BUILDING' in log_text):
            if a.get('buildingId') in BUILDING:
                state['bld'][BUILDING[a['buildingId']]] += 1
        elif 'to upgrade to a [BUILDING' in log_text and a.get('buildingId') in BUILDING:
            state['bld'][BUILDING[UPGRADE_FROM[a['buildingId']]]] -= 1
            state['bld'][BUILDING[a['buildingId']]] += 1
        elif 'downgrades a [BUILDING' in log_text and a.get('buildingId') in BUILDING:
            state['bld'][2] -= 1
            state['bld'][BUILDING[a['buildingId']]] += 1
        elif 'to explore [SHIP' in log_text:
            if a.get('shipType') in SHIP:
                state['ships'].add(SHIP[a['shipType']])
        elif 'gains a technology tile' in log_text or 'to gain a technology tile' in log_text:
            if 1 <= (a.get('techId') or 0) <= 9 or 40 <= (a.get('techId') or 0) <= 49:
                seat['basic_count'] += 1
            elif 10 <= (a.get('techId') or 0) <= 39:
                seat['advanced_count'] += 1
        elif 'to form a federation' in log_text or 'federation token from the research track' in log_text:
            seat['federation_count'] += 1

    for i, n in enumerate(events):
        a = n.get('args') or {}
        if not isinstance(a, dict):
            continue
        name = a.get('player_name')
        log_text = n.get('log') or ''
        if 'All players receive' in log_text and 'at least 10 VP' in log_text:
            # Auction compensation granted to every seat at setup.
            for seat in seats.values():
                bump(seat['vp'], 'income', a.get('vp') or 0)
            continue
        if 'wins the auction' in log_text:
            if 'when the game ends' in log_text:
                continue  # the end-of-game settlement event carries the deduction
            if name in seats and (a.get('vp') or 0) > 0:
                if seats[name]['bid_vp']:
                    raise ValueError('duplicate auction settlement for ' + name)
                seats[name]['bid_vp'] = a['vp']
                bump(seats[name]['vp'], 'auction', -a['vp'])
            continue
        if name not in seats and n.get('type') != 'notifyScore':
            continue
        if 'to explore [SHIP' in log_text and name in seats:
            m = VP_TOKEN.search(a.get('payStr') or '')
            if m:
                bump(seats[name]['vp'], 'ship-entry', -int(m.group(1)))
            continue
        if n.get('type') == 'notifyPass' and name in seats:
            value = a.get('vp') or 0
            if 'technologies' in log_text:
                bump(seats[name]['vp'], 'pass-technology', value)
            elif 'booster tile' in log_text:
                bump(seats[name]['vp'], 'pass-booster', value)
            continue
        if n.get('type') == 'notifyGainResource' and name in seats:
            m = VP_TOKEN.search(a.get('gainStr') or '')
            if not m:
                continue
            value = int(m.group(1))
            prefix = a.get('prefix') or ''
            if 'Federation token' in log_text:
                bump(seats[name]['vp'], 'federation-token', value)
            elif prefix.startswith(('Round bonus', 'Faction bonus', 'Technology')):
                if prefix.startswith('Round bonus'):
                    bump(seats[name]['vp'], 'round-bonus', value)
                elif prefix.startswith('Technology'):
                    bump(seats[name]['vp'], 'technology', value)
                else:
                    bump(seats[name]['vp'], 'income', value)
            elif prefix.startswith('Income'):
                bump(seats[name]['vp'], 'income', value)
            elif not prefix:
                bump(seats[name]['vp'], 'other', value)
            else:
                raise ValueError(f'unclassified income VP prefix {prefix!r}')
            continue
        if n.get('type') != 'notifyScore':
            continue
        value = a.get('vp') or 0
        if 'Faction bids' in log_text:
            if name in seats and (a.get('loss') or 0) > 0:
                if seats[name]['bid_vp'] and seats[name]['vp'].get('auction') == -seats[name]['bid_vp']:
                    raise ValueError('duplicate auction settlement for ' + name)
                seats[name]['bid_vp'] = a['loss']
                bump(seats[name]['vp'], 'auction', -a['loss'])
            continue
        if 'Round bonus' in log_text and name in seats:
            bump(seats[name]['vp'], 'round-bonus', value)
        elif 'Research:' in log_text and name in seats:
            bump(seats[name]['vp'], 'research', value)
        elif 'Resources/power' in log_text and name in seats:
            bump(seats[name]['vp'], 'resources', value)
        elif a.get('desc') is not None and name in seats:
            finals[name].append(value)
        elif value < 0 and name in seats:
            bump(seats[name]['vp'], 'charging', value)
        elif value and name in seats:
            raise ValueError(f'unclassified score event {log_text!r}')

    for name, seat in seats.items():
        for j, value in enumerate(finals[name][:2]):
            bump(seat['vp'], f'final-{j + 1}', value)
        seat['ships'] = sorted(replay[name]['ships'])
        seat['starting'] = [replay[name]['start'][i] for i in range(6)]
        player = next(p for p in meta['players'] if p['playerName'] == name)
        if int(player.get('factionCost') or 0) != seat['bid_vp']:
            raise ValueError(seat['faction'] + ' auction bid does not match the official faction cost')
        seat['tracks'] = list(player['researchData']['research'][0])
        total = 10 + sum(seat['vp'].values())
        if total != seat['final_vp']:
            raise ValueError(f"{seat['faction']} ledger {total} != official {seat['final_vp']}")
        if seat['starting'] and sum(seat['starting']) <= 0:
            raise ValueError(seat['faction'] + ' has no starting buildings')
        for i, value in enumerate(seat['tracks']):
            if not 0 <= value <= 5:
                raise ValueError(f"{seat['faction']} research level out of range")
        if 100 > seat['final_vp'] + seat['bid_vp'] or seat['final_vp'] + seat['bid_vp'] > 500:
            raise ValueError(seat['faction'] + ' pre-bid score outside accepted range')

    timeline, factions = timeline_seats(setup_html) if setup_html else (None, None)
    for name, seat in seats.items():
        state = replay[name]
        if timeline:
            if seat['faction'] not in timeline:
                raise ValueError('setup page factions do not match the table')
            seat['buildings'] = timeline[seat['faction']]
        else:
            seat['buildings'] = [state['bld'][i] for i in range(6)]
        if sum(seat['buildings']) <= 0:
            raise ValueError(seat['faction'] + ' has no round-one buildings')
    if timeline and factions and sorted(s['faction'] for s in seats.values()) != sorted(factions):
        raise ValueError('setup page faction set differs from the table')

    game = {'table': str(meta['tableId']), 'ruleset': 'lost-fleet', 'finished': True,
            'rounds': 6, 'seats': []}
    for seat in seats.values():
        game['seats'].append({k: seat[k] for k in (
            'faction', 'final_vp', 'bid_vp', 'vp', 'starting', 'buildings',
            'tracks', 'ships', 'basic_count', 'advanced_count', 'federation_count')})
    return game


def bump(ledger, key, value):
    if value:
        ledger[key] = ledger.get(key, 0) + value


def polite_sleep(base):
    time.sleep(base + random.random() * base / 2)


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(text)
    os.replace(tmp, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path('data/bga-lost-fleet.json'))
    parser.add_argument('--report', type=Path, default=Path('data/bga-lost-fleet-report.json'))
    parser.add_argument('--state', type=Path, default=Path('data/bga-lost-fleet-state.json'),
                        help='attempted-table record used by --incremental')
    parser.add_argument('--incremental', action='store_true',
                        help='only attempt tables new since the last run, merging into --out')
    parser.add_argument('--enumeration', type=Path, help='saved enumeration JSON to reuse')
    parser.add_argument('--tables', help='comma-separated subset of table ids')
    parser.add_argument('--delay', type=float, default=3.0)
    parser.add_argument('--cookies', type=Path, default=Path('data/bga-cookies.txt'))
    parser.add_argument('--limit', type=int, help='extract at most N games (newest first)')
    args = parser.parse_args()

    session = Session(args.cookies, os.environ.get('BGA_USER'), os.environ.get('BGA_PASSWORD'))
    existing, state = [], {}
    if args.incremental:
        if args.out.exists():
            existing = json.loads(args.out.read_text()).get('games', [])
        if args.state.exists():
            state = json.loads(args.state.read_text())
        meta_games = enumerate_games(full=False)
        have = {game['table'] for game in existing}
        meta_games = [g for g in meta_games
                      if str(g['tableId']) not in have and str(g['tableId']) not in state]
        print(f'incremental: {len(existing)} games published, {len(meta_games)} new tables to try',
              flush=True)
    elif args.enumeration and args.enumeration.exists():
        meta_games = json.loads(args.enumeration.read_text())
        meta_games.sort(key=lambda g: -g['tableId'])
        print(f'reusing enumeration of {len(meta_games)} games', flush=True)
    else:
        meta_games = enumerate_games()
        Path('data').mkdir(exist_ok=True)
        Path('data/bga-enumeration.json').write_text(json.dumps(meta_games))
        print(f'enumerated {len(meta_games)} Lost Fleet games (two to four players)', flush=True)
    if args.tables:
        wanted = {int(t) for t in args.tables.split(',')}
        meta_games = [g for g in meta_games if g['tableId'] in wanted]
    if args.limit:
        meta_games = meta_games[:args.limit]

    games, report, failures = [], [], 0
    for index, meta in enumerate(meta_games):
        table = meta['tableId']
        entry = {'table': table, 'status': 'ok'}
        try:
            log = json.loads(session.post(LOGS, {'table': table, 'translated': 'true'}))
            if log.get('status') != 1:
                raise ValueError('archive log unavailable')
            setup_html = None
            try:
                status, _, raw = http(SETUP + str(table), timeout=30)
                if status == 200 and FLIGHT.search(raw.decode('utf-8', 'replace')):
                    setup_html = raw.decode('utf-8', 'replace')
            except Exception:
                setup_html = None
            games.append(extract(log, meta, setup_html))
        except Exception as error:
            entry['status'] = 'skipped'
            entry['reason'] = str(error)[:200]
            failures += 1
        if args.incremental:
            state[str(table)] = entry['status'] + (':' + entry['reason'] if 'reason' in entry else '')
        report.append(entry)
        done = index + 1
        print(f"[{done}/{len(meta_games)}] {table} {entry['status']}"
              + (' ' + entry['reason'] if 'reason' in entry else ''), flush=True)
        if done < len(meta_games):
            polite_sleep(args.delay)

    if args.incremental:
        merged = {game['table']: game for game in existing}
        for game in games:
            merged.setdefault(game['table'], game)
        payload = {'schema_version': 1, 'games': list(merged.values())}
    else:
        payload = {'schema_version': 1, 'games': games}
    if payload['games']:
        normalize(payload)  # fail closed: the published file always validates
    atomic_write(args.out, json.dumps(payload, indent=1))
    if args.incremental:
        atomic_write(args.state, json.dumps(state, indent=1))
    atomic_write(args.report, json.dumps({
        'extracted': len(games), 'skipped': failures, 'checked_at': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'games': report}, indent=1))
    print(f"done: {len(games)} games validated, {failures} skipped, "
          f"{len(payload['games'])} published", flush=True)


if __name__ == '__main__':
    main()
