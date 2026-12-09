"""Reconstruction, versioned framing, cutoffs, and cold/warm API integration."""
from collections import Counter
from copy import deepcopy
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
import sqlite3
import tempfile
import unittest

from gaia_stats.analysis import normalize
from gaia_stats.base_cohort import build
from gaia_stats.cohort import enrich
from gaia_stats.openings import (
    DIMENSIONS, accepted_lf_fallback, game_page, reconstruct, report,
)
from gaia_stats.opening_sidecar import build as derive_sidecar
from gaia_stats.releases import insert_game
from gaia_stats.refresh import run as run_refresh
from gaia_stats.wsgi import Application
from test_corrected_plots import game as wide_game

FIXTURES = Path(__file__).parent / 'fixtures'


def fixture(slug):
    return json.loads((FIXTURES / (slug + '.json')).read_text())


def enriched(game):
    return {r['faction']: r['round_one_opening'] for r in enrich(game, normalize(game))}


class ReconstructionTests(unittest.TestCase):
    def test_lost_fleet_early_ship_purchase_and_setup_occupancy(self):
        rows = enriched(fixture('Jubilant-rover-3041'))
        self.assertEqual(rows['moweyds']['ships'], ['tfmars'])
        self.assertEqual(rows['xenos']['ships'], ['tfmars', 'twilight'])
        self.assertEqual(rows['hadsch-hallas']['ships'], ['rebellion'])
        self.assertEqual(rows['hadsch-hallas']['basic'], ['ship-tech-terraform', 'tech1', 'tech9'])
        self.assertEqual(rows['hadsch-hallas']['tracks'], [0, 1, 0, 0, 4, 0])
        self.assertEqual(rows['tinkeroids']['buildings'], [1, 0, 1, 1, 0, 0])
        self.assertEqual(rows['tinkeroids']['tracks'], [0, 0, 0, 1, 1, 1])
        self.assertEqual(rows['hadsch-hallas']['advanced'], [])
        self.assertEqual(rows['hadsch-hallas']['federations'], [])

    def test_later_tech_cover_and_later_ship_feds_do_not_leak(self):
        rows = enriched(fixture('Comfy-snail-3333'))
        self.assertIn('ship-tech-terraform', rows['space-giants']['basic'])
        self.assertEqual(rows['space-giants']['federations'], ['ship-fed-knowledge'])
        self.assertEqual(rows['firaks']['buildings'], [0, 1, 0, 1, 0, 0])

    def test_base_variant_setup_track_and_no_ships(self):
        rows = enriched(fixture('Modern-riddle-1723'))
        self.assertEqual(rows['lantids']['tracks'], [0, 0, 0, 0, 3, 0])
        self.assertEqual(rows['lantids']['ships'], [])
        self.assertEqual(rows['taklons']['buildings'], [2, 0, 0, 0, 0, 1])

    def test_swap_cover_terra_five_and_duplicate_feds(self):
        data = {'tiles': {'techs': {'eco': {'tile': 'tech4'}, 'adv-terra': {'tile': 'advtech9'}}},
                'players': [{'faction': 'ambas', 'data': {
                    'research': dict(terra=5, eco=0, sci=0, nav=0, gaia=0, int=0),
                    'tiles': {'federations': [{'tile': 'fed3'}, {'tile': 'fed3'}, {'tile': 'fed2'}]},
                }}],
                'moveHistory': [
                    'ambas build PI 3A0', 'ambas build m 3A1', 'ambas build m 3A2',
                    'ambas swap-PI 3A1 (from 3A0). build ts 3A0.',
                    'ambas federation 3A0,3A1 fed3.', 'ambas federation 3A0,3A2 fed3.',
                    'ambas tech eco. up terra (4 ⇒ 5). tech adv-terra. cover eco.',
                    'ambas fedtile fed3.',
                ],
                'advancedLog': [
                    *({'player': 0, 'move': i} for i in range(3)), {'round': 1},
                    *({'player': 0, 'move': i} for i in range(3, 7)), {'round': 2},
                    {'player': 0, 'move': 7},
                ]}
        opening = reconstruct(data, ('ambas',), False)['ambas']
        self.assertEqual(opening['buildings'], [1, 1, 0, 1, 0, 0])
        self.assertEqual(opening['basic'], [])
        self.assertEqual(opening['advanced'], ['advtech9'])
        self.assertEqual(opening['federations'], ['fed2', 'fed3', 'fed3'])
        self.assertEqual(opening['tracks'][0], 5)

    def test_bad_marker_or_unlogged_opening_is_unknown_not_zero(self):
        raw = fixture('Jubilant-rover-3041')['data']
        factions = tuple(p['faction'] for p in raw['players'])
        data = deepcopy(raw)
        data['advancedLog'] = [entry for entry in data['advancedLog'] if entry.get('round') != 2]
        self.assertTrue(all(v is None for v in reconstruct(data, factions, True)['xenos'].values()))
        data = deepcopy(raw)
        opening_move = next(i for i, move in enumerate(data['moveHistory'])
                            if move.startswith('xenos explore twilight'))
        data['advancedLog'] = [event for event in data['advancedLog'] if event.get('move') != opening_move]
        self.assertTrue(all(v is None for v in reconstruct(data, factions, True)['xenos'].values()))


class ApiTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        raw = fixture('Jubilant-rover-3041')
        self.raw = raw
        rows = list(normalize(raw))  # old release, without the new evidence
        self.lf = self.path / 'lf.json'
        self.lf.write_text(json.dumps({'schema_version': 1, 'rows': rows}))
        self.rows = rows
        csv_path = self.path / 'base.csv'
        wide = wide_game()
        with csv_path.open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=wide)
            writer.writeheader()
            writer.writerow(wide)
        self.base = self.path / 'base.sqlite'
        build({2: csv_path}, self.base)
        self.archive = self.path / 'archive'
        raw_dir = self.archive / 'lost-fleet' / 'raw'
        raw_dir.mkdir(parents=True)
        raw_file = raw_dir / (raw['slug'] + '.json')
        raw_file.write_text(json.dumps(raw))
        with sqlite3.connect(self.archive / 'archive.sqlite3') as db:
            db.execute('CREATE TABLE exports (mode, status, slug, sha256)')
            db.execute('INSERT INTO exports VALUES (?,?,?,?)',
                       ('lost-fleet', 'accepted', raw['slug'], hashlib.sha256(raw_file.read_bytes()).hexdigest()))
        self.app = Application(self.lf, base_cohort=self.base, seed_missing=False, opening_archive=self.archive)

    def get(self, query, status=200, endpoint='openings'):
        actual = []
        payload = b''.join(self.app({'REQUEST_METHOD': 'GET', 'PATH_INFO': '/cohort/api/' + endpoint,
                                    'QUERY_STRING': query}, lambda result, headers: actual.append(result)))
        self.assertEqual(actual[0].split()[0], str(status))
        return json.loads(payload)

    def test_game_links_follow_real_chart_filters_and_fallback(self):
        def links(**kwargs):
            return self.get(urlencode({'ruleset': 'lost-fleet', **kwargs}), endpoint='opening-games')['items']
        xenos = links(player_count=4, faction='xenos', game_path=json.dumps([
            ['ships', 'count', 2], ['ships', 'identity', ['tfmars', 'twilight']],
        ]))
        self.assertEqual(len(xenos), 1)
        self.assertEqual(xenos[0]['url'], 'https://www.boardgamers.space/game/Jubilant-rover-3041')
        self.assertEqual(xenos[0]['faction'], 'xenos')
        self.assertEqual(links(player_count=3), [])
        self.assertEqual(links(faction='xenos', min_elo=99999), [])
        self.assertEqual(links(faction='xenos', game_path='[["ships","count",0]]'), [])
        self.assertEqual(len(links()), 1)  # four seats in one game
        self.assertEqual(len(links(ruleset='base', game_path='[["tracks","missing",null]]')), 1)
        self.assertEqual(links(ruleset='base', game_path='[["tracks","count",0]]'), [])
        self.get(urlencode({'ruleset': 'base', 'game_path': '[["ships","identity",[{}]]]'}),
                 400, 'opening-games')

    def test_game_page_keeps_best_matching_seat_and_paginates_by_score(self):
        def sig(buildings):
            return (buildings, None, (), (), (), ())
        rows = [
            ('excluded', 'itars', 300, sig((2, 1, 0, 0, 0, 0))),
            ('bga:938816665', 'space-giants', 228, sig((2, 0, 2, 0, 0, 0))),
            ('bga:938816665', 'itars', 220, sig((2, 0, 2, 0, 0, 0))),
            ('valid-[old]', 'terrans', 210, sig((2, 0, 2, 0, 0, 0))),
            *((f'game-{i}', 'xenos', 200-i, sig((2, 0, 2, 0, 0, 0))) for i in range(60)),
        ]
        path = [['buildings', 'family', 2], ['buildings', 'piece', [2, 2]],
                ['buildings', 'piece', [0, 2]], ['buildings', 'end', None]]
        first, last = game_page(rows, path, 0), game_page(rows, path, 50)
        self.assertTrue(first['more'])
        self.assertFalse(last['more'])
        merged = first['items'] + last['items']
        self.assertEqual(len(merged), 62)
        self.assertEqual([r['score'] for r in merged], [228, 210, *range(200, 140, -1)])
        self.assertEqual(merged[0]['url'], 'https://boardgamearena.com/table?table=938816665')
        self.assertTrue(merged[1]['url'].endswith('valid-%5Bold%5D'))

    def test_fixture_fallback_is_bounded_cached_and_aggregated(self):
        result = self.get('ruleset=lost-fleet&player_count=4')
        self.assertEqual(result['samples'], 4)
        self.assertEqual(result['coverage'], dict.fromkeys(DIMENSIONS, 4))
        self.assertEqual(sum(row[-1] for row in result['rows']), sum(r['score'] for r in self.rows))
        self.assertIsNotNone(self.app.opening_fallback)
        self.assertEqual(result, self.get('ruleset=lost-fleet&player_count=4'))
        self.assertEqual(self.get('ruleset=lost-fleet&player_count=3')['samples'], 0)
        self.assertEqual(self.get('ruleset=lost-fleet&faction=xenos')['samples'], 1)
        self.assertEqual(self.get('ruleset=lost-fleet&min_elo=99999')['samples'], 0)
        self.assertFalse(accepted_lf_fallback(self.archive, self.rows[1:]))
        self.assertNotIn('slug', json.dumps(result))
        self.assertNotIn('moves', json.dumps(result))

    def test_base_missing_fields_are_not_final_values_and_raw_observations_merge(self):
        before = self.get('ruleset=base&player_count=2')
        self.assertEqual(before['samples'], 2)
        self.assertEqual(before['coverage']['basic'], 0)
        self.assertEqual(before['coverage']['tracks'], 0)
        self.assertEqual(before['coverage']['federations'], 0)
        self.assertEqual(before['dictionaries']['basic'], [None])
        self.assertEqual(before['dictionaries']['ships'], [None, []])
        raw = fixture('Modern-riddle-1723')
        with sqlite3.connect(self.base) as db:
            insert_game(db, raw['slug'], enrich(raw, normalize(raw)))
        after = self.get('ruleset=base')
        self.assertEqual(after['samples'], 6)
        self.assertEqual(after['coverage']['tracks'], 4)
        self.assertEqual(after['coverage']['basic'], 4)
        self.assertEqual(after['coverage']['ships'], 6)
        self.assertEqual(self.get('ruleset=base&player_count=4&faction=firaks')['samples'], 1)

    def test_offline_sidecar_pins_exact_base_snapshot_and_invalidates_api_cache(self):
        from unittest.mock import patch
        root = self.path / 'store'
        release = root / 'releases' / 'release-fixture'
        release.mkdir(parents=True)
        base_copy = release / 'base.sqlite'
        base_copy.write_bytes(self.base.read_bytes())
        raw = fixture('Modern-riddle-1723')
        with sqlite3.connect(base_copy) as db:
            insert_game(db, raw['slug'], enrich(raw, normalize(raw)))
            # Simulate old release with no native profiles.
            db.execute("UPDATE observations SET payload=json_remove(payload,'$.round_one_opening')")
        base_sha = hashlib.sha256(base_copy.read_bytes()).hexdigest()
        manifest = release/'manifest.json'
        manifest.write_text(json.dumps({'sha256': {'base.sqlite': base_sha}}))
        (root/'current.json').write_text(json.dumps({'release': release.name}))
        archive_file = self.archive/'base'/'raw'/(raw['slug']+'.json')
        archive_file.parent.mkdir(parents=True)
        archive_file.write_text(json.dumps(raw))
        with sqlite3.connect(self.archive/'archive.sqlite3') as db:
            db.execute('INSERT INTO exports VALUES (?,?,?,?)', (
                'base', 'accepted', raw['slug'], hashlib.sha256(archive_file.read_bytes()).hexdigest()))
        sidecar = root/'round-one-cache.sqlite3'
        self.app = Application(self.lf, base_cohort=base_copy, seed_missing=False,
                               opening_sidecar=sidecar, opening_identity=release.name+':'+base_sha+':1')
        before = self.get('ruleset=base')
        self.assertEqual(before['coverage']['tracks'], 0)
        self.assertEqual(derive_sidecar(root, release, self.archive, budget=0)['state'], 'building')
        self.assertFalse(sidecar.exists())
        # Backfill has to run even if Board Gamers Space throttles the scheduled refresh.
        with patch('gaia_stats.refresh.collect', return_value={'listing_error':'HTTP 429', 'retry':0}):
            with self.assertRaisesRegex(ValueError, 'head scan'):
                run_refresh(root, self.base, self.archive, max_seconds=30)
        after = self.get('ruleset=base')
        self.assertEqual(after['samples'], before['samples'])
        self.assertEqual(after['coverage']['tracks'], 4)
        self.assertEqual(after['coverage']['basic'], 4)
        self.assertEqual(derive_sidecar(root, release, self.archive), {'state': 'ready'})
        self.assertEqual(hashlib.sha256(base_copy.read_bytes()).hexdigest(), base_sha)
        self.assertEqual(json.loads((root/'current.json').read_text())['release'], release.name)
        self.app.opening_identity = 'different release'
        self.assertEqual(self.get('ruleset=base')['coverage']['tracks'], 0)

    def test_validation_and_exact_aggregation(self):
        for bad in ('ruleset=typo', 'ruleset=base&player_count=9', 'ruleset=base&min_elo=2.5',
                    'ruleset=base&bogus=x', 'ruleset=base&faction=%3Cscript%3E'):
            self.get(bad, 400)
        report_data = report([((None, (), None, None, (), ()), 3, 2, 349.125),
                              ((None, (), None, None, (), ()), 1, 1, 200.25)], 'base')
        self.assertEqual(len(report_data['rows']), 1)
        self.assertEqual(report_data['rows'][0][-3:], (4, 3, 549.375))
        self.assertEqual(Counter(report_data['coverage']), Counter(
            {'buildings': 0, 'basic': 4, 'advanced': 0, 'tracks': 0, 'ships': 4, 'federations': 4}))
