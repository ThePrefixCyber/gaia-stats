import copy
import json
import unittest
from pathlib import Path

from gaia_stats.bga import BGA_TECHNOLOGIES, normalize
from test_bga_supplement import fixture
from tools.bga_lost_fleet_extract import (
    OPENING_BACKFILL_PREFIX, enrich_opening, needs_technologies,
    opening_backfill_queue, taken_technologies,
)


def gain(tech, cover=0, player='101'):
    return {'type': 'notifyGainTech',
            'args': {'playerId': player, 'techId': tech, 'coverupTechId': cover}}


class BgaTechnologyTests(unittest.TestCase):
    def test_mapping_covers_the_exact_canonical_registries(self):
        # getTechTooltip supplies every canonical tile exactly once. Numeric
        # order is not tile order: BGA 3 is the immediate 7 VP tile (tech4).
        registry = json.loads((Path(__file__).resolve().parents[1] /
                               'web/cohort/tile-labels.json').read_text())
        basic = {t for i, t in BGA_TECHNOLOGIES.items() if 1 <= i <= 9 or 40 <= i <= 42}
        advanced = {t for i, t in BGA_TECHNOLOGIES.items() if 10 <= i <= 39}
        self.assertEqual(basic, set(registry['basic']))
        self.assertEqual(advanced, set(registry['advanced']))
        self.assertEqual(BGA_TECHNOLOGIES[3], 'tech4')
        self.assertEqual(BGA_TECHNOLOGIES[5], 'tech3')
        self.assertEqual(BGA_TECHNOLOGIES[42], 'ship-tech-resource')

    def test_acquisition_cover_and_unknown_ids(self):
        events = [gain(1), gain(6), gain(13, cover=1), gain(40), gain(22), gain(99),
                  gain(5, player='102')]
        result = taken_technologies(events, {'101': 'seat A', '102': 'seat B'})
        seat = result['seat A']
        # BGA 1 (tech1) is covered by BGA 13 (advtech4): not face-up.
        self.assertEqual(seat['basic'], ['tech5', 'ship-tech-terraform'])
        self.assertEqual(seat['covers'], 1)
        self.assertEqual(seat['advanced'], ['advtech4', 'advtech2'])
        self.assertFalse(seat['ok_advanced'])  # techId 99 is unknown
        self.assertTrue(seat['ok_basic'])
        self.assertEqual(result['seat B']['basic'], ['tech3'])

    def test_duplicate_basic_tile_is_inconsistent_evidence(self):
        result = taken_technologies([gain(1), gain(1)], {'101': 'seat A'})
        self.assertFalse(result['seat A']['ok_basic'])

    def test_normalize_serves_lists_and_fails_closed(self):
        payload = fixture()
        seat = payload['games'][0]['seats'][1]
        seat['basic'] = ['tech5']
        seat['advanced'] = []
        rows = normalize(payload)
        self.assertEqual(rows[1]['round_one_opening']['basic'], ['tech5'])
        self.assertEqual(rows[1]['round_one_opening']['advanced'], [])
        seat['basic'] = ['not-a-tile']
        with self.assertRaisesRegex(ValueError, 'basic tile'):
            normalize(payload)
        seat['basic'] = ['tech5', 'tech5']
        with self.assertRaisesRegex(ValueError, 'basic tile'):
            normalize(payload)
        seat['basic'] = ['tech5', 'tech6']  # more face-up than acquired
        with self.assertRaisesRegex(ValueError, 'basic tile'):
            normalize(payload)
        seat['basic'] = ['tech5']
        seat['advanced'] = ['advtech4']  # count is zero in the fixture
        with self.assertRaisesRegex(ValueError, 'advanced tile'):
            normalize(payload)

    def test_enrich_opening_preserves_unrelated_fields(self):
        original = fixture()['games'][0]
        replay = copy.deepcopy(original)
        self.assertTrue(needs_technologies(original))
        replay['seats'][1]['basic'] = ['tech5']
        replay['seats'][1]['advanced'] = []
        replay['seats'][1]['federations'] = ['ship-fed-tech']
        newer = enrich_opening(original, replay)
        self.assertEqual(newer['seats'][1]['basic'], ['tech5'])
        self.assertEqual(newer['seats'][1]['federations'], ['ship-fed-tech'])
        self.assertNotIn('basic', original['seats'][1])
        replay['seats'][1]['basic_count'] += 1
        with self.assertRaisesRegex(ValueError, 'tile counts'):
            enrich_opening(original, replay)

    def test_opening_queue_is_bounded_and_covers_tech_only_games(self):
        complete = fixture()['games'][0]
        games = [copy.deepcopy({**complete, 'table': str(i)}) for i in range(123456, 123465)]
        games[1] = copy.deepcopy(games[1])  # fully enriched: not queued
        for seat in games[1]['seats']:
            seat['federations'] = ['fed4'] if seat['federation_count'] else []
            seat['basic'] = []
            seat['advanced'] = []
        tech_missing = copy.deepcopy(games[7])
        for seat in tech_missing['seats']:
            seat['federations'] = ['fed4'] if seat['federation_count'] else []
            seat['advanced'] = []
        games[7] = tech_missing
        state = {OPENING_BACKFILL_PREFIX + '123464': 'checked'}
        queue = opening_backfill_queue(games, state)
        self.assertEqual(queue, [123463, 123462, 123461, 123460])
        self.assertNotIn(123457, queue)
        self.assertFalse(needs_technologies(games[1]))


if __name__ == '__main__':
    unittest.main()
