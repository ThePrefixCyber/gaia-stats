"""Bulk-extract finished two-, three- and four-player Lost Fleet games from Board Game Arena.

Everything is native Board Game Arena; no third-party index is involved.

  - Discovery: the lobby table feed lists every open Gaia Project table with
    its options; tables with the Lost Fleet option enabled are tracked from
    creation until they finish.
  - Status and official results: the per-table info endpoint reports the
    table status, the official final score and rank of every player, and the
    end-game reason.
  - Replay data: finished tables keep their full notification log in cold
    storage; it is restored on demand and every seat's signed VP ledger is
    reconstructed from the raw events.

A game is only published when the reconstructed ledger reconciles to the
official final score for every seat. Anything else is skipped and reported,
never guessed.

Usage:
  BGA_USER=... BGA_PASSWORD=... python3 tools/bga_lost_fleet_extract.py \
      --out data/bga-lost-fleet.json --report data/bga-lost-fleet-report.json

Credentials are only read from the environment; the session cookie jar is
cached at --cookies (outside the repository).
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
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gaia_stats.bga import BGA_FEDERATIONS, BGA_TECHNOLOGIES, FACTIONS, normalize
from gaia_stats.openings import lost_fleet_starting_ships

BGA = "https://en.boardgamearena.com"
ACCOUNT = BGA + "/account"
LOGIN = BGA + "/account/auth/loginUserWithPassword.html"
LOBBY = BGA + "/tablemanager/tablemanager/tableinfos.html"
TABLEINFO = BGA + "/table/table/tableinfos.html"
REQUEST_ARCHIVE = BGA + "/gamereview/gamereview/requestTableArchive.html"
ARCHIVE_READY = BGA + "/gamereview/gamereview/checkTableArchiveReady.html"
LOGS = BGA + "/archive/archive/logs.html"
GAME_ID = 1495  # Gaia Project
LOST_FLEET_OPTION = '107'
LOST_FLEET_ON = '2'

RACES = ('Terrans', 'Lantids', 'Xenos', 'Gleens', 'Taklons', 'Ambas',
         'Hadsch Hallas', 'Ivits', 'Geodens', "Bal T'aks", 'Firacs', 'Bescods',
         'Nevlas', 'Itars', 'Tinkeroids', 'Darkanians', 'Moweyds', 'Space Giants')
RACE_ID = {name: i + 1 for i, name in enumerate(RACES)}
SLUGS = {'Terrans': 'terrans', 'Lantids': 'lantids', 'Xenos': 'xenos', 'Gleens': 'gleens',
         'Taklons': 'taklons', 'Ambas': 'ambas', 'Hadsch Hallas': 'hadsch-hallas',
         'Ivits': 'ivits', 'Geodens': 'geodens', "Bal T'aks": 'baltaks', 'Firacs': 'firaks',
         'Bescods': 'bescods', 'Nevlas': 'nevlas', 'Itars': 'itars', 'Tinkeroids': 'tinkeroids',
         'Darkanians': 'darkanians', 'Moweyds': 'moweyds', 'Space Giants': 'space-giants'}
# Starting research levels per faction, order Terraforming, Navigation, AI,
# Gaia Project, Economy, Science; derived from the first player state of real
# game logs (the values printed on the faction boards).
INITIAL_RESEARCH = {
    'terrans': [0, 0, 0, 1, 0, 0], 'lantids': [0, 0, 0, 0, 0, 0],
    'xenos': [0, 0, 1, 0, 0, 0], 'gleens': [0, 1, 0, 0, 0, 0],
    'taklons': [0, 0, 0, 0, 0, 0], 'ambas': [0, 1, 0, 0, 0, 0],
    'hadsch-hallas': [0, 0, 0, 0, 1, 0], 'ivits': [0, 0, 0, 0, 0, 0],
    'geodens': [1, 0, 0, 0, 0, 0], 'baltaks': [0, 0, 0, 1, 0, 0],
    'firaks': [0, 0, 0, 0, 0, 0], 'bescods': [0, 0, 0, 0, 0, 0],
    'nevlas': [0, 0, 0, 0, 0, 1], 'itars': [0, 0, 0, 0, 0, 0],
    'tinkeroids': [0, 0, 0, 0, 0, 1], 'darkanians': [0, 1, 0, 0, 1, 0],
    'moweyds': [0, 0, 0, 1, 0, 0], 'space-giants': [0, 1, 0, 0, 0, 0],
}
BUILDING = {4: 0, 5: 1, 6: 2, 9: 3, 7: 4, 8: 5}  # mine, TS, lab, PI, academy L, academy R
UPGRADE_FROM = {5: 4, 6: 5, 9: 5, 7: 6, 8: 6}
SHIP = {15: 'eclipse', 16: 'tfmars', 17: 'rebellion', 18: 'twilight'}
BGA_FEDERATION_STRINGS = {str(i): tile for i, tile in BGA_FEDERATIONS.items()}
FEDERATION_BACKFILL_BATCH = 4
FEDERATION_BACKFILL_PREFIX = 'r1-federation-v1:'
OPENING_BACKFILL_PREFIX = 'r1-opening-v1:'


def http(url, data=None, headers=None, cookies=None, timeout=60):
    body = urlencode(data).encode() if data else None
    head = dict(headers or {})
    if cookies:
        head['Cookie'] = cookies
    if body:
        head['Content-Type'] = 'application/x-www-form-urlencoded'
    with urlopen(Request(url, body, head), timeout=timeout) as r:
        return r.status, r.getheaders(), r.read()


def replay_limited(result):
    message = str(result.get('error') or '').lower()
    return any(phrase in message for phrase in ('reached a limit', 'rate limit', 'too many requests'))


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
            rows[cookie_name] = '\t'.join(('.boardgamearena.com', 'FALSE', '/',
                                           'TRUE' if 'secure' in attrs else 'FALSE',
                                           'Thu, 01 Jan 2026 00:00:00 GMT',
                                           cookie_name, cookie_value))
            changed = True
        if changed:
            self.jar.parent.mkdir(parents=True, exist_ok=True)
            self.jar.write_text("\n".join(rows.values()) + "\n")
        return changed

    def _refresh_token(self):
        status, headers, raw = http(ACCOUNT, cookies=self._load() or None,
                                    headers={'User-Agent': 'gaia-stats-extractor/1.0'})
        m = re.search(r"requestToken: '([^']+)'", raw.decode('utf-8', 'replace'))
        if not m:
            raise RuntimeError('No BGA request token on the account page')
        self.token = m.group(1)
        self._absorb(headers)

    def ensure(self):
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

    def call(self, url, data, attempt=0):
        cookies = self.ensure()
        payload = dict(data, request_token=self.token)
        status, headers, raw = (None, [], b'')
        try:
            status, headers, raw = http(url, data=payload, cookies=cookies)
        except HTTPError as error:
            if error.code == 429 and url in (REQUEST_ARCHIVE, ARCHIVE_READY, LOGS):
                raise ReplayLimit('BGA replay rate limit reached') from error
            status = error.code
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
            return self.call(url, data, attempt + 1)
        raise RuntimeError(f'BGA request failed for {url} (HTTP {status})')

    def fetch_json(self, url, data):
        raw = self.call(url, data)
        result = json.loads(raw.decode('utf-8', 'replace'))
        if str(result.get('status')) != '1':
            raise RuntimeError('BGA refused ' + url.split('/')[-1] + ': '
                               + str(result.get('error'))[:120])
        return result['data']

    def lobby(self):
        """Open Gaia Project tables with the Lost Fleet option enabled."""
        seen = {}
        for mode in ('async_open', 'realtime_open'):
            data = self.fetch_json(LOBBY, {'status': mode, 'games': str(GAME_ID)})
            for table in (data.get('tables') or {}).values():
                options = table.get('options') or {}
                value = options.get(LOST_FLEET_OPTION)
                if isinstance(value, dict):
                    value = value.get('value')
                if str(value) == LOST_FLEET_ON:
                    seen[int(table['id'])] = {'id': int(table['id']),
                                               'max_player': int(table.get('max_player') or 0)}
            time.sleep(0.5)
        return seen

    def table_info(self, table):
        return self.fetch_json(TABLEINFO, {'id': str(table)})

    def fetch_log(self, table, attempts=2):
        """Restore the cold archive of a finished table on demand."""
        raw = self.call(REQUEST_ARCHIVE, {'table': str(table)})
        result = json.loads(raw.decode('utf-8', 'replace'))
        if replay_limited(result):
            raise ReplayLimit('BGA replay generation limit reached')
        for _ in range(4):
            ready = self.call(ARCHIVE_READY, {'table': str(table)})
            if replay_limited(json.loads(ready.decode('utf-8', 'replace'))):
                raise ReplayLimit('BGA replay generation limit reached')
            if b'"data":true' in ready.replace(b' ', b''):
                break
            time.sleep(2)
        raw = self.call(LOGS, {'table': str(table), 'translated': 'true'})
        result = json.loads(raw.decode('utf-8', 'replace'))
        if str(result.get('status')) != '1':
            error = str(result.get('error') or '')
            if replay_limited(result):
                raise ReplayLimit('BGA replay generation limit reached')
            raise RuntimeError('archive log unavailable: ' + error[:80])
        return result['data']


class ReplayLimit(Exception):
    """BGA throttles on-demand replay generation; wait and resume later."""


def notifs(log):
    for packet in log['logs']:
        for item in packet.get('data', []):
            if isinstance(item, dict):
                yield item


def taken_federations(events, roster):
    """Collect actual holdings additions, not payouts or token flips.

    The BGA replay client pushes on notifyTakeFedToken(args.playerId,
    args.fedTokenId). Duplicate tile types are legitimate. A null token
    records an acquisition whose identity cannot safely be translated.
    """
    result = {name: [] for name in roster.values()}
    for event in events:
        if event.get('type') != 'notifyTakeFedToken':
            continue
        args = event.get('args')
        if not isinstance(args, dict):
            continue
        name = roster.get(str(args.get('playerId')))
        if name is None and isinstance(args.get('player_name'), str) and args['player_name'] in result:
            name = args['player_name']
        if name is None:
            continue
        token = args.get('fedTokenId')
        result[name].append(BGA_FEDERATIONS.get(token) if type(token) is int else
                            BGA_FEDERATION_STRINGS.get(token) if isinstance(token, str) else None)
    return result


def bump(ledger, key, value):
    if value:
        ledger[key] = ledger.get(key, 0) + value


def taken_technologies(events, roster):
    """Round 1 tech holdings from actual acquisition events, per seat.

    The BGA replay client pushes notifyGainTech(args.playerId, args.techId);
    args.coverupTechId names the basic tile an advanced tile covers. A basic
    tile covered before the boundary is not face-up, so it leaves the basic
    list and increments the seat's cover count. Unknown IDs, duplicate basic
    tiles (rules forbid owning two copies) or a cover of an unowned tile make
    the affected list incomplete: it is reported as None, never guessed.
    """
    result = {name: {'basic': [], 'advanced': [], 'covers': 0,
                     'ok_basic': True, 'ok_advanced': True} for name in roster.values()}
    for event in events:
        if event.get('type') != 'notifyGainTech':
            continue
        args = event.get('args')
        if not isinstance(args, dict):
            continue
        name = roster.get(str(args.get('playerId')))
        if name is None and isinstance(args.get('player_name'), str) and args['player_name'] in result:
            name = args['player_name']
        if name is None:
            continue
        seat = result[name]
        tech = args.get('techId')
        cover = args.get('coverupTechId') or 0
        canonical = BGA_TECHNOLOGIES.get(tech) if type(tech) is int else None
        basic = type(tech) is int and (1 <= tech <= 9 or 40 <= tech <= 42)
        if canonical is None:
            seat['ok_basic' if basic else 'ok_advanced'] = False
            continue
        if basic:
            if canonical in seat['basic']:
                seat['ok_basic'] = False
            else:
                seat['basic'].append(canonical)
        else:
            seat['advanced'].append(canonical)
        if cover:
            covered = BGA_TECHNOLOGIES.get(cover) if type(cover) is int else None
            if covered not in seat['basic']:
                seat['ok_basic'] = False
            else:
                seat['basic'].remove(covered)
                seat['covers'] += 1
    return result


def option_value(infos, option_id):
    value = (infos.get('options') or {}).get(option_id)
    return str(value.get('value') if isinstance(value, dict) else value)


def official_scores(infos):
    result = infos.get('result') or {}
    if result.get('concede') not in (None, '0', 0):
        raise ValueError('table was conceded')
    if result.get('endgame_reason') not in (None, 'normal_end'):
        raise ValueError('abnormal end of game: ' + str(result.get('endgame_reason')))
    scores = {}
    for player in result.get('player') or []:
        if player.get('score') is not None:
            scores[str(player.get('player_id'))] = int(player['score'])
    if not scores:
        raise ValueError('no official scores published for this table')
    return scores


def extract(table, log, infos):
    """Build one supplement game from the raw archive log and official results."""
    roster = {str(p['id']): p['name'] for p in log['players']}
    scores = official_scores(infos)
    if option_value(infos, LOST_FLEET_OPTION) != LOST_FLEET_ON:
        raise ValueError('Lost Fleet option not enabled on this table')
    if len(roster) not in (2, 3, 4):
        raise ValueError(f'{len(roster)} seats, expected two to four')
    events = list(notifs(log))
    r1_end, rounds = None, 0
    race_of = {}
    for position, n in enumerate(events):
        if n.get('type') == 'notifyChooseRace':
            a = n.get('args') or {}
            race = RACES[a['raceId'] - 1] if isinstance(a.get('raceId'), int) else None
            if race is None or a.get('player_name') not in roster.values():
                raise ValueError('unrecognised faction selection event')
            race_of[a['player_name']] = SLUGS[race]
        if (n.get('log') or '') == 'Round ${roundNum} has ended':
            rounds = max(rounds, (n.get('args') or {}).get('roundNum') or 0)
            if (n.get('args') or {}).get('roundNum') == 1:
                r1_end = position
    if len(race_of) != len(roster) or len(set(race_of.values())) != len(roster):
        raise ValueError('faction selection missing or duplicated')
    if rounds != 6 or r1_end is None:
        raise ValueError(f'{rounds} rounds; no round-one boundary')
    slug_of = {pid: race_of[name] for pid, name in roster.items()}
    if set(slug_of) != set(scores):
        raise ValueError('official results do not cover every seat')
    seats = {roster[pid]: {'faction': slug_of[pid], 'final_vp': scores[pid], 'bid_vp': 0,
                           'starting': None, 'buildings': None, 'tracks': None, 'ships': [],
                           'basic_count': 0, 'advanced_count': 0, 'federation_count': 0,
                           'vp': {}} for pid in roster}
    replay = {name: {'start': Counter(), 'bld': Counter(),
                     'ships': set(lost_fleet_starting_ships(seat['faction'])),
                     'moves': Counter(), 'first_state': None, 'first_move': None}
              for name, seat in seats.items()}

    for position, n in enumerate(events[:r1_end + 1]):
        a = n.get('args') or {}
        if not isinstance(a, dict):
            continue
        name = a.get('player_name')
        log_text = n.get('log') or ''
        if name not in seats:
            continue
        seat, state = seats[name], replay[name]
        if n.get('type') == 'notifyResearch' and isinstance(a.get('whichResearch'), int):
            if state['first_move'] is None:
                state['first_move'] = position
            if 1 <= a['whichResearch'] <= 6:
                state['moves'][a['whichResearch'] - 1] += 1
        bid = a.get('buildingId')
        if 'places a starting' in log_text and bid in BUILDING:
            kind = BUILDING[bid]
            state['start'][kind] += 1
            state['bld'][kind] += 1
        elif ('to build a [BUILDING' in log_text or 'builds a [BUILDING' in log_text
                or 'to place a [BUILDING' in log_text):
            if bid in BUILDING:
                state['bld'][BUILDING[bid]] += 1
        elif 'to upgrade to a [BUILDING' in log_text and bid in BUILDING:
            # The log names only the new building. Standard Gaia Project
            # chains are mine -> TS -> lab/PI and lab -> academy, but some
            # faction boards (Bescods) upgrade a trading station directly
            # to an academy, or a lab directly to the planetary institute:
            # consume whichever legal predecessor the seat actually owns.
            if bid == 5:
                source = 4
            elif bid == 6:
                source = 5
            elif bid == 9:
                source = 5 if state['bld'][BUILDING[5]] > 0 else 6
            else:
                source = 6 if state['bld'][BUILDING[6]] > 0 else 5
            if state['bld'][BUILDING[source]] <= 0:
                raise ValueError(f"upgrade to {bid} without an owned {source}")
            state['bld'][BUILDING[source]] -= 1
            state['bld'][BUILDING[bid]] += 1
        elif 'downgrades a [BUILDING' in log_text and bid in BUILDING:
            state['bld'][2] -= 1
            state['bld'][BUILDING[bid]] += 1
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
        pl = a.get('player')
        if isinstance(pl, dict) and pl.get('research') and state['first_state'] is None:
            state['first_state'] = (position, list(pl['research'][1:7]))

    finals = {name: [] for name in seats}
    for n in events:
        a = n.get('args') or {}
        if not isinstance(a, dict):
            continue
        name = a.get('player_name')
        log_text = n.get('log') or ''
        if 'All players receive' in log_text and 'at least 10 VP' in log_text:
            for seat in seats.values():
                bump(seat['vp'], 'income', a.get('vp') or 0)
            continue
        if 'wins the auction' in log_text:
            if 'when the game ends' in log_text:
                continue
            if name in seats and (a.get('vp') or 0) > 0:
                if seats[name]['bid_vp']:
                    raise ValueError('duplicate auction settlement for ' + str(name))
                seats[name]['bid_vp'] = a['vp']
                bump(seats[name]['vp'], 'auction', -a['vp'])
            continue
        if name not in seats and n.get('type') != 'notifyScore':
            continue
        if 'to explore [SHIP' in log_text and name in seats:
            m = re.search(r"\[VP(-?\d+)\]", a.get('payStr') or '')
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
            m = re.search(r"\[VP(-?\d+)\]", a.get('gainStr') or '')
            if not m:
                continue
            value = int(m.group(1))
            prefix = a.get('prefix') or ''
            if 'Federation token' in log_text:
                bump(seats[name]['vp'], 'federation-token', value)
            elif prefix.startswith('Round bonus'):
                bump(seats[name]['vp'], 'round-bonus', value)
            elif prefix.startswith('Technology'):
                bump(seats[name]['vp'], 'technology', value)
            elif prefix.startswith(('Income', 'Faction bonus')):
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
                    raise ValueError('duplicate auction settlement for ' + str(name))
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
        state = replay[name]
        seat['starting'] = [state['start'][i] for i in range(6)]
        seat['buildings'] = [state['bld'][i] for i in range(6)]
        initial = list(INITIAL_RESEARCH[seat['faction']])
        if (state['first_state'] and (state['first_move'] is None
                                     or state['first_state'][0] < state['first_move'])
                and state['first_state'][1] != initial):
            raise ValueError(seat['faction'] + ' starting research differs from the faction board')
        seat['tracks'] = [initial[i] + state['moves'][i] for i in range(6)]
        total = 10 + sum(seat['vp'].values())
        if total != seat['final_vp']:
            raise ValueError(f"{seat['faction']} ledger {total} != official {seat['final_vp']}")
        if seat['starting'] and sum(seat['starting']) <= 0:
            raise ValueError(seat['faction'] + ' has no starting buildings')
        if sum(seat['buildings']) <= 0:
            raise ValueError(seat['faction'] + ' has no round-one buildings')
        for i, value in enumerate(seat['tracks']):
            if not 0 <= value <= 5:
                raise ValueError(f"{seat['faction']} research level out of range")
        if 100 > seat['final_vp'] + seat['bid_vp'] or seat['final_vp'] + seat['bid_vp'] > 500:
            raise ValueError(seat['faction'] + ' pre-bid score outside accepted range')

    federation_tiles = taken_federations(events[:r1_end + 1], roster)
    for name, seat in seats.items():
        tiles = federation_tiles[name]
        # Older exports may have only human-readable formation/research lines.
        # Keep their recorded count, but don't label partial holdings as exact.
        if seat['faction'] == 'gleens' and seat['buildings'][3] and 'gleens' not in tiles:
            seat['federation_count'] = max(1, seat['federation_count'])
            gleens_missing = True
        else:
            gleens_missing = False
        seat['federation_count'] = max(seat['federation_count'], len(tiles))
        if len(tiles) == seat['federation_count'] and None not in tiles and not gleens_missing:
            seat['federations'] = sorted(tiles)

    tech_tiles = taken_technologies(events[:r1_end + 1], roster)
    for name, seat in seats.items():
        evidence = tech_tiles[name]
        # Every advanced acquisition is counted, so the exact list must
        # reconcile with the recorded count before it may be published.
        if evidence['ok_advanced'] and len(evidence['advanced']) == seat['advanced_count']:
            seat['advanced'] = sorted(evidence['advanced'])
        # basic_count counts round-one acquisitions; a tile covered by an
        # advanced tile within round one is not face-up at the boundary.
        if (evidence['ok_basic']
                and len(evidence['basic']) + evidence['covers'] == seat['basic_count']):
            seat['basic'] = sorted(evidence['basic'])

    game = {'table': str(table), 'ruleset': 'lost-fleet', 'finished': True,
            'rounds': 6, 'seats': []}
    for seat in seats.values():
        evidence = {k: seat[k] for k in (
            'faction', 'final_vp', 'bid_vp', 'vp', 'starting', 'buildings',
            'tracks', 'ships', 'basic_count', 'advanced_count', 'federation_count')}
        for dim in ('federations', 'basic', 'advanced'):
            if dim in seat:
                evidence[dim] = seat[dim]
        game['seats'].append(evidence)
    return game


def polite_sleep(base):
    time.sleep(base + random.random() * base / 2)


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(text)
    os.replace(tmp, path)


def needs_federations(game):
    return any('federations' not in s and
               (s['federation_count'] or (s['faction'] == 'gleens' and s['buildings'][3]))
               for s in game['seats'])


def federation_backfill_queue(games, state):
    """Small migration batch, without rechecking already attempted archives."""
    return sorted((int(g['table']) for g in games if needs_federations(g) and
                   FEDERATION_BACKFILL_PREFIX + g['table'] not in state),
                  reverse=True)[:FEDERATION_BACKFILL_BATCH]


def enrich_federations(original, replay):
    """Apply only exact new tile evidence; never replace gameplay or scoring."""
    if any(original[k] != replay[k] for k in ('table', 'ruleset', 'finished', 'rounds')):
        raise ValueError('replay does not match published table')
    seats = {s['faction']: s for s in replay['seats']}
    if set(seats) != {s['faction'] for s in original['seats']}:
        raise ValueError('replay factions do not match published seats')
    output = []
    for old in original['seats']:
        new = seats[old['faction']]
        if any(old[k] != new[k] for k in ('final_vp', 'buildings')):
            raise ValueError('replay does not match published scores or Round 1 buildings')
        if ('federations' not in old and 'federations' in new and
                new['federation_count'] >= old['federation_count']):
            old = {**old, 'federation_count': new['federation_count'], 'federations': new['federations']}
        output.append(old)
    return {**original, 'seats': output}


def needs_technologies(game):
    return any('basic' not in s or 'advanced' not in s for s in game['seats'])


def opening_backfill_queue(games, state):
    """One combined replay fetch fills every missing Round 1 opening identity.

    Covers both federation tokens and tech tiles, so a table is never fetched
    twice for separate evidence passes. Each table is attempted at most once
    per evidence version; a quota refusal never records an attempt.
    """
    return sorted((int(g['table']) for g in games
                   if (needs_federations(g) or needs_technologies(g)) and
                   OPENING_BACKFILL_PREFIX + g['table'] not in state),
                  reverse=True)[:FEDERATION_BACKFILL_BATCH]


def enrich_opening(original, replay):
    """Apply every newly verified Round 1 identity; preserve everything else."""
    enriched = enrich_federations(original, replay)
    replay_seats = {s['faction']: s for s in replay['seats']}
    output = []
    for old in enriched['seats']:
        new = replay_seats[old['faction']]
        for dim, field in (('basic', 'basic_count'), ('advanced', 'advanced_count')):
            if old[field] != new[field]:
                raise ValueError('replay does not match published tile counts')
            if dim not in old and dim in new:
                old = {**old, dim: new[dim]}
        output.append(old)
    return {**enriched, 'seats': output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path('data/bga-lost-fleet.json'))
    parser.add_argument('--report', type=Path, default=Path('data/bga-lost-fleet-report.json'))
    parser.add_argument('--state', type=Path, default=Path('data/bga-lost-fleet-state.json'))
    parser.add_argument('--tables', help='comma-separated subset of table ids')
    parser.add_argument('--retry', action='store_true',
                        help='re-attempt tables previously skipped as unavailable')
    parser.add_argument('--delay', type=float, default=3.0)
    parser.add_argument('--cookies', type=Path, default=Path('data/bga-cookies.txt'))
    parser.add_argument('--limit', type=int, help='extract at most N games (newest first)')
    parser.add_argument('--backfill-federations', action='store_true',
                        help='enrich only existing tables in an isolated copy of the supplement')
    parser.add_argument('--backfill-openings', action='store_true',
                        help='enrich all missing Round 1 identities (federations and tech tiles)')
    args = parser.parse_args()

    session = Session(args.cookies, os.environ.get('BGA_USER'), os.environ.get('BGA_PASSWORD'))
    existing, state = [], {}
    if args.out.exists():
        existing = json.loads(args.out.read_text()).get('games', [])
    if args.state.exists():
        state = json.loads(args.state.read_text())
    original = {game['table']: game for game in existing}
    migration = set()
    if args.backfill_federations or args.backfill_openings:
        if not existing:
            parser.error('backfill requires a copy of an existing supplement in --out')
        wanted = {int(t) for t in args.tables.split(',')} if args.tables else None
        meta_games = sorted((int(g['table']) for g in existing
                             if (args.backfill_openings and needs_technologies(g)) or needs_federations(g)),
                            reverse=True)
        meta_games = [t for t in meta_games if wanted is None or t in wanted]
    elif args.tables:
        wanted = {int(t) for t in args.tables.split(',')}
        meta_games = sorted(wanted, reverse=True)
    else:
        # Watch every open Lost Fleet table, newest discovery first, then
        # settle any tracked table that has since finished.
        watching = session.lobby()
        for table, info in watching.items():
            if info['max_player'] in (2, 3, 4) or not info['max_player']:
                state.setdefault(str(table), 'watching')
            else:
                state.pop(str(table), None)
        meta_games = []
        # Tables left 'settling' by an interrupted or throttled run are
        # unfinished business: re-check them alongside watched tables.
        for table in sorted((int(k) for k, v in state.items()
                             if v in ('watching', 'settling')), reverse=True):
            infos = session.table_info(table)
            status = str(infos.get('table_status') or infos.get('status') or '')
            if status in ('archive', 'finished', 'gameover'):
                state[str(table)] = 'settling'
                meta_games.append(table)
            elif status in ('open', 'asyncopen', 'realtimeopen', 'playing', 'started'):
                continue
            else:
                # Unknown status: keep watching instead of permanently
                # dropping a table that may still become a valid game.
                # Dataset admission is still gated downstream by a normal
                # end, official scores and a reconciled ledger, so nothing
                # unqualified can be published merely by waiting longer.
                continue
        candidates = [t for t, v in state.items()
                      if v.startswith('skipped:archive log unavailable')]
        if args.retry:
            retry_ids = sorted((int(t) for t in candidates), reverse=True)
            # Give already finished live games priority over the migration,
            # and the small migration priority over historical discovery retries.
            if args.limit is None:
                migration = set(opening_backfill_queue(existing, state))
            live = {t for t in meta_games if str(t) not in original}
            retries = {t for t in retry_ids if str(t) not in original} - live
            meta_games = sorted(live, reverse=True) + sorted(migration, reverse=True) + sorted(retries, reverse=True)
        print(f'watching {sum(1 for v in state.values() if v == "watching")} open tables; '
              f'{len(meta_games)} tables to try this run', flush=True)
    # BGA enforces a daily replay quota. After a refusal, no archive/log
    # calls are made for six hours; lobby and table-info watching continues
    # because those endpoints are not replay-limited.
    cooldown_path = args.state.with_suffix('.cooldown')
    try:
        cooling_until = float(cooldown_path.read_text().strip())
    except (OSError, ValueError):
        cooling_until = 0.0
    if cooling_until > time.time() and meta_games:
        print('replay-limit cooldown until '
              + time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(cooling_until))
              + f'; skipping archive work for {len(meta_games)} tables', flush=True)
        meta_games = []

    have = {game['table'] for game in existing}
    if args.limit:
        meta_games = meta_games[:args.limit]

    games, report, failures = [], [], 0

    def persist():
        """Publish after every table: long recovery runs stay incremental,
        and a kill or crash never discards finished work."""
        merged = {game['table']: game for game in existing}
        for game in games:
            if (args.backfill_federations or args.backfill_openings or int(game['table']) in migration):
                merged[game['table']] = game
            else:
                merged.setdefault(game['table'], game)
        payload = {'schema_version': 1, 'games': list(merged.values())}
        if payload['games']:
            normalize(payload)  # fail closed: the published file always validates
        atomic_write(args.out, json.dumps(payload, indent=1))
        atomic_write(args.state, json.dumps(state, indent=1))
        atomic_write(args.report, json.dumps({
            'extracted': len(games), 'skipped': failures,
            'checked_at': time.strftime('%Y-%m-%dT%H:%M:%S'),
            'games': report}, indent=1))
        return len(payload['games'])

    for index, table in enumerate(meta_games):
        entry = {'table': table, 'status': 'ok'}
        # Newly watched tables must stay retryable on hosts that run without
        # --retry; bulk-recovery tables keep their retryable skip marking.
        previous = state.get(str(table))
        watched = previous in ('watching', 'settling')
        enriching = args.backfill_federations or args.backfill_openings or table in migration
        try:
            infos = session.table_info(table)
            # Reject tables that never produced a game from their official
            # metadata, BEFORE any archive call. Tables that never started
            # (didntstart_*) or ended abnormally have no gamenotifs log on
            # BGA at all: every archive attempt is a guaranteed permanent
            # failure, so retrying them only wastes calls. The error is a
            # permanent skip here, which removes the table from all retry
            # sets. A just-finished watched table whose scores are not
            # published yet stays retryable instead (see below).
            official_scores(infos)
            log = session.fetch_log(table)
            game = extract(table, log, infos)
            # Validate each game on its own: a game the batch publish would
            # reject becomes an ordinary skip here instead of crash-looping
            # the run and burning fresh replay quota on it every cycle.
            normalize({'schema_version': 1, 'games': [game]})
            if enriching:
                enriched = enrich_opening(original[game['table']], game)
                if enriched == original[game['table']]:
                    entry['status'] = 'skipped'
                    entry['reason'] = 'no new verified opening identities'
                else:
                    games.append(enriched)
                if table in migration:
                    state[OPENING_BACKFILL_PREFIX + str(table)] = 'checked'
            elif game['table'] in have:
                entry['status'] = 'skipped'
                entry['reason'] = 'already published'
            else:
                games.append(game)
                state[str(table)] = 'ok'
        except ReplayLimit:
            # BGA applies a daily replay quota. Do not retry within the run:
            # refused calls help nobody, so stop archive work immediately
            # and stay off the limited endpoints for six hours. The state
            # file keeps every unfinished table re-attemptable.
            entry['status'] = 'postponed'
            entry['reason'] = 'BGA replay limit'
            if not enriching:
                state[str(table)] = ('settling' if watched
                                     else 'skipped:archive log unavailable: replay limit')
            until = time.time() + 6 * 3600
            atomic_write(cooldown_path, str(until))
            print(f'[{index + 1}/{len(meta_games)}] {table} replay limit; '
                  f'pausing archive work for 6 hours', flush=True)
            report.append(entry)
            persist()
            break
        except Exception as error:
            entry['status'] = 'skipped'
            entry['reason'] = str(error)[:200]
            transient = watched and (str(error).startswith('archive log unavailable')
                                     or str(error).startswith('no official scores'))
            if table in migration:
                state[OPENING_BACKFILL_PREFIX + str(table)] = 'checked'
            if not enriching:
                state[str(table)] = ('settling' if transient
                                     else 'skipped:' + entry['reason'][:120])
            failures += 1
        report.append(entry)
        done = index + 1
        print(f"[{done}/{len(meta_games)}] {table} {entry['status']}"
              + (' ' + entry['reason'] if 'reason' in entry else ''), flush=True)
        persist()
        if done < len(meta_games):
            polite_sleep(args.delay)

    published = persist()
    print(f"done: {len(games)} games validated, {failures} skipped, "
          f"{published} published", flush=True)


if __name__ == '__main__':
    main()
