import json
import unittest
from urllib.parse import urlencode

from tools.bga_replay_pilot import parse_setup, build_report


def fixture():
    seats = ['Terrans', 'Firacs', 'Geodens', 'Nevlas']
    query = [('p','4'),('lf','1')]
    for key, size in {'std':9,'adv':7,'shp':3,'shf':4,'rnd':6,'fin':2}.items():
        query.extend((key,f'{i}:{i+1}') for i in range(size))
    steps = [{'round':r,'changes':[]} for r in range(7)]
    steps[0]['changes'] = [{'hex':str(i),'structures':[{'playerId':i,'buildingId':4}]} for i in range(1,5)]
    steps[1]['changes'] = [{'hex':'1','structures':[{'playerId':1,'buildingId':5}]}]
    steps[2]['changes'] = [{'hex':'1','structures':[{'playerId':1,'buildingId':6}]}]
    data = {'tableId':123, 'timelinePlayers':[
        {'playerId':i,'raceName':faction,'playerName':f'private{i}'}
        for i,faction in enumerate(seats,1)],'timeline':{'steps':steps}}
    html = '<a href="https://boardgamearena.com/table?table=123"></a><a href="/builder?'+urlencode(query)+'"></a>'
    return html+'<script>self.__next_f.push('+json.dumps([1,json.dumps(data)])+')</script>'


class BGAPilot(unittest.TestCase):
    def test_preview_uses_r1_not_r2_and_does_not_publish_scores(self):
        score = ('<meta property="og:url" content="https://boardgamearena.com/table?table=123">'
                 '<meta property="og:description" content="1st private1 (180 pts) 2nd private2 '
                 '(160 pts) 3rd private3 (150 pts) 4th private4 (149 pts)">')
        out = parse_setup(fixture(),123,score)
        self.assertEqual(out['seats']['terrans'], (0,1,0,0,0,0))
        self.assertEqual(out['displayed_final_vp']['firaks'],160)
        self.assertNotIn('private',json.dumps(out))
        payload = build_report(out,dict(ruleset='lost-fleet',player_count='4'))
        self.assertEqual(payload['samples'],4)
        self.assertEqual(payload['coverage']['buildings'],4)
        self.assertEqual(payload['coverage']['basic'],0)
        self.assertTrue(all(row[-2:] == (0,0) for row in payload['rows']))
        self.assertEqual(build_report(out,dict(ruleset='lost-fleet',faction='firaks'))['samples'],1)
        self.assertEqual(build_report(out,dict(ruleset='lost-fleet',min_elo='1'))['samples'],0)

    def test_wrong_or_incomplete_inputs_fail_closed(self):
        with self.assertRaises(ValueError):
            parse_setup(fixture(),124)
        with self.assertRaisesRegex(ValueError,'Incomplete'):
            parse_setup(fixture().replace(r'\"round\": 6',r'\"round\": 5'),123)
        with self.assertRaisesRegex(ValueError,'structure type'):
            parse_setup(fixture().replace(r'\"buildingId\": 5',r'\"buildingId\": 999'),123)
        with self.assertRaises(ValueError):
            parse_setup(fixture(),123,'<meta property="og:url" content="https://boardgamearena.com/table?table=124">')


if __name__ == '__main__':
    unittest.main()
