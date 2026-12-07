import copy
import unittest
from urllib.error import HTTPError
from unittest.mock import patch

from gaia_stats.bga import normalize
from test_bga_supplement import fixture
from tools.bga_lost_fleet_extract import (
    LOGS, ReplayLimit, Session, enrich_federations, needs_federations, taken_federations,
)


class BgaFederationTests(unittest.TestCase):
    def test_matching_replay_client_acquisition_event(self):
        # Table 951470167's rendered R1 holdings corroborated BGA tile 11.
        # Names and account IDs in this fixture are synthetic.
        def event(kind, token, player='101'):
            return {'type': kind, 'args': {'playerId': player, 'fedTokenId': token}}
        events = [event('notifyFormFederation', 11), event('notifyTakeFedToken', '11'),
                  event('notifyGainResource', 11), event('notifyResearch', 11),
                  event('notifyTakeFedToken', 1), event('notifyTakeFedToken', 10),
                  event('notifyTakeFedToken', 10), event('notifyTakeFedToken', 28, '102')]
        self.assertEqual(taken_federations(events, {'101': 'seat A', '102': 'seat B'}),
                         {'seat A': ['ship-fed-tech', 'fed1', 'ship-fed-vp', 'ship-fed-vp'],
                          'seat B': [None]})

    def test_old_rows_coexist_with_new_and_validation_fails_closed(self):
        payload = fixture()
        seat = payload['games'][0]['seats'][1]
        seat['federations'] = ['ship-fed-tech']
        rows = normalize(payload)
        self.assertEqual(rows[1]['round_one_opening']['federations'], ['ship-fed-tech'])
        self.assertIsNone(rows[5]['round_one_opening']['federations'])
        seat['federations'] = ['fed99']
        with self.assertRaisesRegex(ValueError, 'federation tile'):
            normalize(payload)
        seat['federations'] = []
        with self.assertRaisesRegex(ValueError, 'federation tile'):
            normalize(payload)

    def test_backfill_preserves_every_unrelated_field(self):
        original = fixture()['games'][0]
        replay = copy.deepcopy(original)
        self.assertTrue(needs_federations(original))
        replay['seats'][1]['federations'] = ['ship-fed-tech']
        replay['seats'][1]['basic_count'] = 2
        newer = enrich_federations(original, replay)
        self.assertEqual(newer['seats'][1]['federations'], ['ship-fed-tech'])
        self.assertEqual(newer['seats'][1]['basic_count'], original['seats'][1]['basic_count'])
        self.assertNotIn('federations', original['seats'][1])
        replay['seats'][1]['final_vp'] += 1
        with self.assertRaisesRegex(ValueError, 'published scores'):
            enrich_federations(original, replay)

    def test_http_429_stops_at_the_first_call(self):
        with patch('tools.bga_lost_fleet_extract.http', side_effect=HTTPError(LOGS, 429, '', {}, None)) as http:
            session = Session('/nonexistent')
            session.token = 'test'
            with self.assertRaises(ReplayLimit):
                session.call(LOGS, {'table': '123456'})
            self.assertEqual(http.call_count, 1)
