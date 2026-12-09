import copy
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import urlencode

from gaia_stats.bga import normalize, Supplement
from gaia_stats.cohort import PLOTS, enrich
from gaia_stats.analysis import normalize as normalize_bgs
from gaia_stats.wsgi import Application
from tools.bga_lost_fleet_extract import RACE_ID, extract


def fixture():
    def game(number, factions, scores, bids):
        return {'table': str(number), 'ruleset': 'lost-fleet', 'finished': True, 'rounds': 6, 'seats': [
            {'faction': name, 'final_vp': score-bid, 'bid_vp': bid, 'vp': {'other': score-5, 'ship-entry': -5, 'auction': -bid},
             'starting': [2,0,0,0,0,0], 'buildings': [i+1,1,0,0,0,0], 'tracks': [1,0,0,0,0,0],
             'ships': ['eclipse'], 'basic_count': 1, 'advanced_count': 0, 'federation_count': i % 2}
            for i, (name, score, bid) in enumerate(zip(factions, scores, bids))]}
    return {'schema_version': 1, 'games': [
        game(123456, ['hadsch-hallas','nevlas','space-giants','bescods'], [140, 145, 130, 120], [0, 5, 0, 0]),
        game(654321, ['hadsch-hallas','nevlas','space-giants','bescods'], [140, 145, 130, 120], [0, 5, 0, 0]),
        game(222222, ['taklons','ivits'], [140, 130], [0, 0]),
        game(333333, ['terrans','geodens','xenos'], [140, 145, 130], [0, 5, 0]),
    ]}


class BgaSupplementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        path = Path(self.tmp.name)
        raw = json.loads((Path(__file__).parent / 'fixtures/cohort/Admirable-falcon-401.json').read_text())
        dataset = path / 'dataset.json'
        self.bgs = enrich(raw, normalize_bgs(raw))
        dataset.write_text(json.dumps({'schema_version':1, 'rows':self.bgs}))
        self.bga = path / 'allowed.json'
        self.bga.write_text(json.dumps(fixture()))
        self.app = Application(dataset, bga_supplement=Supplement(self.bga), code_commit=None)

    def request(self, name, **qs):
        status = []
        path = '/healthz' if name == 'healthz' else '/cohort/api/' + name
        payload = b''.join(self.app({'REQUEST_METHOD':'GET','PATH_INFO':path,
                                   'QUERY_STRING':urlencode({'ruleset':'lost-fleet', **qs})},
                                   lambda s,h: status.append(s)))
        return status[0], payload

    def body(self, name, **kwargs):
        status, body = self.request(name, **kwargs)
        self.assertEqual(status, '200 OK', body)
        return json.loads(body)

    def test_inclusion_summary_export_explorer_and_health(self):
        baseline = self.body('stats', plot='round-one-structures')
        mix = self.body('stats', plot='round-one-structures', include_bga='1')
        self.assertEqual((mix['games']-baseline['games'],mix['samples']-baseline['samples'],mix['bga_games']), (4,13,4))
        off = self.body('openings')
        on = self.body('openings', include_bga='1')
        self.assertEqual(on['samples']-off['samples'], 13)
        for dimension in ('buildings','ships','advanced','tracks'):
            self.assertEqual(on['coverage'][dimension]-off['coverage'][dimension], 13)
        self.assertEqual(on['coverage']['basic'], off['coverage']['basic'])
        self.assertEqual(on['coverage']['federations']-off['coverage']['federations'], 7)
        self.assertEqual(self.body('healthz')['games'], baseline['games'])
        for flag, expected in (({'player_count':'2'}, 1), ({'player_count':'3'}, 1),
                              ({'player_count':'4'}, 2), ({'min_elo':'100'}, 0),
                              ({'lf_2p_4qic_mode':'variant-only'}, 0)):
            self.assertEqual(self.body('stats', include_bga='1', plot='round-one-structures', **flag)['bga_games'], expected)
        self.assertEqual(self.body('stats', include_bga='1', faction='nevlas', plot='round-one-structures')['bga_games'], 2)
        status, body = self.request('export', include_bga='1')
        self.assertEqual(status, '200 OK')
        csv_rows = list(csv.DictReader(io.StringIO(body.decode())))
        new = [r for r in csv_rows if r['source']=='bga']
        self.assertEqual(len(new), 13)
        n = next(r for r in new if r['faction']=='nevlas')
        self.assertEqual((n['score'],n['score_before_bid'],n['rank'],n['win_share']), ('140','145','1','0.5'))
        self.assertNotIn(b'score_before_bid', self.request('export')[1])

    def test_game_links_respect_bga_opt_in_faction_and_player_count(self):
        scope = {'player_count': '4', 'faction': 'nevlas',
                 'game_path': '[["tracks","count",1],["tracks","identity",[1,0,0,0,0,0]]]'}
        off = self.body('opening-games', **scope)['items']
        on = self.body('opening-games', include_bga='1', **scope)['items']
        self.assertFalse(any(r['source'] == 'BGA' for r in off))
        self.assertEqual([r['label'] for r in on if r['source'] == 'BGA'], ['123456', '654321'])
        self.assertTrue(all(r['faction'] == 'nevlas' for r in on))
        self.assertEqual([r['score'] for r in on], sorted((r['score'] for r in on), reverse=True))
        for filter_name, value in (('min_elo', '100'), ('player_count', '3')):
            changed = {**scope, filter_name: value}
            self.assertFalse(any(r['source'] == 'BGA' for r in
                                 self.body('opening-games', include_bga='1', **changed)['items']))

    def test_old_moweyds_openings_gain_setup_ship_without_rescoring(self):
        payload = fixture()
        for game, other_ships in zip(payload['games'], ([], ['twilight'], ['tfmars'])):
            game['seats'][0].update(faction='moweyds', ships=other_ships)
            game['seats'][1]['ships'] = []
        before = copy.deepcopy(payload)
        self.bga.write_text(json.dumps(payload))
        modeled = [r for r in normalize(payload) if r['faction'] == 'moweyds']
        self.assertEqual([r['round_one_opening']['ships'] for r in modeled],
                         [['tfmars'], ['tfmars', 'twilight'], ['tfmars']])
        self.assertEqual([r['score'] for r in modeled], [140, 140, 140])
        self.assertEqual(payload, before)
        opening = self.body('openings', include_bga='1', faction='moweyds')
        self.assertEqual(opening['samples'], 3)
        self.assertEqual(opening['coverage']['ships'], 3)
        no_ship = self.body('opening-games', include_bga='1', faction='moweyds',
                            game_path='[["ships","count",0]]')
        mars_only = self.body('opening-games', include_bga='1', faction='moweyds',
                              game_path='[["ships","count",1],["ships","identity",["tfmars"]]]')
        self.assertEqual(no_ship['items'], [])
        self.assertEqual({r['label'] for r in mars_only['items']}, {'123456', '222222'})
        self.assertEqual(normalize(payload)[1]['round_one_opening']['ships'], [])

    def test_new_replay_seeds_moweyds_before_explore_events(self):
        def event(kind, log='', **args):
            return {'type': kind, 'log': log, 'args': args}
        events = []
        for name, race in [('Seat A', 'Moweyds'), ('Seat B', 'Terrans')]:
            events.extend([
                event('notifyChooseRace', raceId=RACE_ID[race], player_name=name),
                event('notifyBuild', '${player_name} places a starting [BUILDING', player_name=name, buildingId=4),
                event('notifyScore', 'Research:', player_name=name, vp=120),
            ])
        events.extend([
            event('notifyExplore', '${player_name} to explore [SHIP', player_name='Seat A', shipType=18),
            event('end', 'Round ${roundNum} has ended', roundNum=1),
            event('notifyExplore', '${player_name} to explore [SHIP', player_name='Seat A', shipType=17),
            event('end', 'Round ${roundNum} has ended', roundNum=6),
        ])
        log = {'players': [{'id': 1, 'name': 'Seat A'}, {'id': 2, 'name': 'Seat B'}],
               'logs': [{'data': events}]}
        infos = {'options': {'107': '2'}, 'result': {'player': [
            {'player_id': 1, 'score': 130}, {'player_id': 2, 'score': 130},
        ]}}
        moweyds, terrans = extract('123456', log, infos)['seats']
        self.assertEqual(moweyds['ships'], ['tfmars', 'twilight'])
        self.assertEqual(terrans['ships'], [])
        self.assertNotIn('ship-entry', moweyds['vp'])

    def test_unknown_evidence_does_not_become_zero_or_match_setup_filters(self):
        for plot in PLOTS:
            result = self.body('stats', include_bga='1', plot=plot)
            chart = result['plots'][plot]
            if plot == 'final-scoring':
                self.assertTrue(all(len(c['tiles']) == 2 for c in chart['cells']))
            if plot == 'round-scoring':
                self.assertTrue(all(c['y'] for c in chart['cells']))
        for extra in ({'round1':'score1'}, {'final_scoring':'final1'}, {'adv-terra':'adv1'}):
            self.assertEqual(self.body('stats', include_bga='1', plot='round-one-structures', **extra)['bga_games'], 0)

    def test_fail_closed_and_reload_cached_queries_after_replacement(self):
        before = self.body('stats', plot='round-one-structures')
        self.assertTrue(self.body('catalog', include_bga='1')['bga_available'])
        self.assertEqual(self.body('stats', plot='round-one-structures', include_bga='1')['bga_games'], 4)
        self.assertEqual(self.request('stats', include_bga='maybe')[0], '400 Bad Request')
        self.bga.write_text('invalid')
        self.assertFalse(self.body('catalog', include_bga='1')['bga_available'])
        self.assertEqual(self.body('stats', plot='round-one-structures', include_bga='1')['bga_games'], 0)
        self.assertEqual(self.body('stats', plot='round-one-structures'), before)
        self.bga.write_text(json.dumps(fixture()))
        self.assertEqual(self.body('stats', plot='round-one-structures', include_bga='1')['bga_games'], 4)
        self.bga.unlink()
        self.assertEqual(self.body('openings', include_bga='1'), self.body('openings'))

    def test_reject_invalid_game_and_ledger(self):
        for mutate in (lambda p:p['games'][0].update(ruleset='base'),
                       lambda p:p['games'][0].update(finished=False),
                       lambda p:p['games'][0].update(rounds=5),
                       lambda p:p['games'][0].update(seats=p['games'][0]['seats'][:1]),
                       lambda p:p['games'][0]['seats'][0].update(final_vp=180),
                       lambda p:p['games'][0]['seats'][0].update(player='removed'),
                       lambda p:p['games'][0]['seats'][0].update(tracks=[-1]*6),
                       lambda p:p['games'].append(copy.deepcopy(p['games'][0]))):
            p=fixture()
            mutate(p)
            with self.assertRaises(ValueError):
                normalize(p)
