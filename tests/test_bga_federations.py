import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.error import HTTPError
from unittest.mock import patch

from gaia_stats.bga import normalize
from test_bga_supplement import fixture
from tools.bga_lost_fleet_extract import (
    FEDERATION_BACKFILL_PREFIX, LOGS, OPENING_BACKFILL_PREFIX, ReplayLimit, Session,
    enrich_federations, federation_backfill_queue, main, needs_federations, taken_federations,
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

    def test_archive_migration_batch_is_bounded_and_does_not_repeat(self):
        games = [{**fixture()['games'][0], 'table': str(i)} for i in range(123456, 123465)]
        state = {FEDERATION_BACKFILL_PREFIX + '123464': 'checked'}
        self.assertEqual(federation_backfill_queue(games, state), [123463, 123462, 123461, 123460])

    def test_scheduled_migration_stops_on_limit_and_keeps_old_table_retryable(self):
        with TemporaryDirectory() as folder:
            folder = Path(folder)
            out, report, state = (folder / f'{name}.json' for name in ('out', 'report', 'state'))
            old = fixture()
            out.write_text(json.dumps(old))
            enriched = copy.deepcopy(old['games'][1])
            enriched['seats'][1]['federations'] = ['fed4']
            argv = ['extract', '--retry', '--out', str(out), '--state', str(state),
                    '--report', str(report), '--delay', '0']
            module = 'tools.bga_lost_fleet_extract'
            with (patch('sys.argv', argv), patch(module + '.Session') as session,
                  patch(module + '.official_scores'), patch(module + '.extract', return_value=enriched)):
                client = session.return_value
                client.lobby.return_value = {}
                client.fetch_log.side_effect = [{}, ReplayLimit('limited')]
                main()
            self.assertEqual(client.fetch_log.call_count, 2)
            self.assertTrue(state.with_suffix('.cooldown').exists())
            self.assertEqual(json.loads(state.read_text()), {OPENING_BACKFILL_PREFIX + '654321': 'checked'})
            self.assertEqual(json.loads(report.read_text())['games'][-1]['status'], 'postponed')
            old['games'][1] = enriched
            self.assertEqual(json.loads(out.read_text()), old)
