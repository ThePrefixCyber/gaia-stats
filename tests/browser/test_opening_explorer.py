"""Browser integration and performance tests on deterministic replay signatures.

Run with Playwright and Chromium:
    CHROMIUM_EXECUTABLE=/path/to/chrome python tests/browser/test_opening_explorer.py -v
No live API or data are used. The fixture streams 85k high-cardinality signatures.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import statistics
import subprocess
from threading import Thread
import time
import unittest
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright

from gaia_stats.openings import game_list_filters, game_page

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / 'web' / 'cohort'
URL_PATH = '/cohort/opening-explorer'
DIMS = ['buildings', 'basic', 'advanced', 'tracks', 'ships', 'federations']


class OpeningExplorerBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = ['node', str(ROOT / 'tests/client/opening-fixture.cjs')]
        cls.rich = subprocess.check_output(fixture + ['85000'])
        cls.base = subprocess.check_output(fixture + ['27000', 'base'])
        cls.runner = sync_playwright().start()
        cls.browser = cls.runner.chromium.launch(
            executable_path=os.environ.get('CHROMIUM_EXECUTABLE', '/usr/bin/chromium'),
            headless=True, args=['--no-sandbox'])

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.runner.stop()

    def setUp(self):
        self.api_calls = []
        fixture = self
        valid = {'opening-explorer.html', 'opening-explorer.css', 'opening-explorer.js',
                 'opening-explorer-worker.js', 'opening-explorer-icons.js', 'tile-labels.js'}

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                route = urlsplit(self.path)
                query = parse_qs(route.query)
                pathname = route.path
                status = 200
                if pathname == '/cohort/api/catalog':
                    body = b'{"faction":["baltaks","terrans","itars"]}'
                    content_type = 'application/json'
                elif pathname == '/cohort/api/opening-games':
                    _, _, scope, offset = game_list_filters({key: val[0] for key, val in query.items()})
                    rows = [
                        ('PI-game', 'xenos', 244, ((2,0,0,1,0,0), None, None, None, None, ())),
                        ('bga:938816665', 'space-giants', 228, ((2,0,2,0,0,0), None, None, None, None, ())),
                        ('labs-two-mines', 'terrans', 200, ((2,0,2,0,0,0), None, None, None, None, ())),
                        ('labs-three-mines', 'itars', 177, ((3,0,2,0,0,0), None, None, None, None, ())),
                    ]
                    body = json.dumps(game_page(rows, scope, offset)).encode()
                    content_type = 'application/json'
                elif pathname == '/cohort/api/openings':
                    fixture.api_calls.append(query)
                    mode = query.get('ruleset', ['lost-fleet'])[0]
                    if query.get('min_elo') == ['66']:
                        dictionaries = dict.fromkeys(DIMS, [None])
                        dictionaries['buildings'] = [None, [2,0,2,0,0,0], [3,0,2,0,0,0],
                                                     [1,1,1,0,0,0], [2,0,0,1,0,0]]
                        rows = [[idx,0,0,0,0,0,n,n,n*vp]
                                for idx,n,vp in [(1,2,151),(2,3,175),(3,1,148),(4,2,162)]]
                        body = json.dumps(dict(version=1, dimensions=DIMS, dictionaries=dictionaries,
                                               samples=8, coverage={'buildings':8}, rows=rows,
                                               ruleset=mode)).encode()
                    elif query.get('min_elo') == ['99']:
                        status, body = 503, b'{"error":"Fixture replay service unavailable"}'
                    elif query.get('min_elo') == ['88']:
                        time.sleep(0.65)
                        body = fixture.rich
                    elif query.get('min_elo') == ['77']:
                        result = json.loads(fixture.base)
                        result.update(samples=0, rows=[], coverage={d: 0 for d in DIMS})
                        body = json.dumps(result).encode()
                    else:
                        body = fixture.base if mode == 'base' else fixture.rich
                    content_type = 'application/json'
                else:
                    name = 'opening-explorer.html' if pathname == URL_PATH else pathname.removeprefix('/cohort/')
                    if name not in valid:
                        self.send_error(404)
                        return
                    body = (WEB / name).read_bytes()
                    if name == 'tile-labels.js':
                        body = body.replace(b'__TILE_REGISTRY__', (WEB / 'tile-labels.json').read_bytes())
                    content_type = mimetypes.guess_type(name)[0] or 'text/javascript'
                self.send_response(status)
                self.send_header('Content-Type', content_type)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}{URL_PATH}'
        self.page = self.browser.new_page(viewport={'width': 1360, 'height': 940})
        self.errors = []
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))

    def tearDown(self):
        self.page.close()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.assertEqual(self.errors, [])

    def ready(self):
        self.page.wait_for_function("document.querySelector('#plot').getAttribute('aria-busy')==='false'")

    def open(self, query=''):
        self.page.goto(self.url + query, wait_until='domcontentloaded')
        self.ready()

    def order(self):
        return self.page.locator('.dimension').evaluate_all('nodes=>nodes.map(n=>n.dataset.key)')

    def test_large_first_render_drag_all_levels_paging_and_perf(self):
        started = time.perf_counter()
        self.open('?ruleset=lost-fleet&player_count=any')
        cold = 1000 * (time.perf_counter() - started)
        self.assertIn('119,000 player-game observations', self.page.locator('#status').inner_text())
        self.assertEqual(self.page.locator('#dimension-heading').inner_text(), 'Buildings')
        self.assertNotIn('player_count', self.api_calls[-1])
        self.assertGreater(self.page.locator('#mosaic').evaluate(
            "c=>c.getContext('2d').getImageData(30,40,1,1).data[3]"), 0)
        # Native pointer drag from a real grip, followed by a keyboard alternative.
        start = self.page.locator('[data-key=tracks] .grip').bounding_box()
        target = self.page.locator('[data-key=buildings]').bounding_box()
        self.page.mouse.move(start['x']+10,start['y']+14)
        self.page.mouse.down()
        self.page.mouse.move(target['x']+20,target['y']+14,steps=12)
        self.page.mouse.up()
        self.ready()
        self.assertEqual(self.order()[0], 'tracks')
        self.assertEqual(self.page.locator('#dimension-heading').inner_text(), 'Research tracks')
        self.page.get_by_role('button', name='5 total research levels').click(); self.ready()
        self.assertEqual(self.page.locator('#dimension-heading').inner_text(), 'Levels by research track')
        self.assertIn('of 48', self.page.locator('#page-info').inner_text())
        self.page.get_by_role('button', name='All openings').click(); self.ready()
        self.page.get_by_role('button', name='Move Basic tech tiles earlier').click(); self.ready()
        self.page.get_by_role('button', name='Move Basic tech tiles earlier').click(); self.ready()
        self.page.get_by_role('button', name='2 basic tech tiles', exact=True).click(); self.ready()
        self.assertIn('of 81', self.page.locator('#page-info').inner_text())
        self.page.locator('#next').click(); self.ready()
        self.assertIn('Groups 51–81', self.page.locator('#page-info').inner_text())
        self.page.locator('#groups button').last.click(); self.ready()
        self.assertTrue(self.page.locator('#breadcrumbs .current').inner_text())
        for _ in range(18):
            if self.page.locator('#details').is_hidden():
                break
            self.page.locator('#groups button').first.click(); self.ready()
        self.assertTrue(self.page.locator('#details').is_hidden())
        self.assertIn('average final VP', self.page.locator('#status').inner_text())
        self.page.get_by_role('button', name='All openings').click(); self.ready()
        self.page.locator('#mosaic').scroll_into_view_if_needed()
        self.page.evaluate('new Promise(requestAnimationFrame)')
        point=self.page.evaluate("""() => {
          const c=document.querySelector('#mosaic'), b=c.getBoundingClientRect(), tip=document.querySelector('#tooltip');
          for(let x=10;x<b.width-10;x+=8){
            c.dispatchEvent(new PointerEvent('pointermove',{clientX:b.left+x,clientY:b.top+10}));
            if(!tip.hidden)return [b.left+x,b.top+10];
          }
          return null;
        }""")
        self.assertIsNotNone(point)
        self.assertIn('observations', self.page.locator('#tooltip').inner_text())
        self.page.mouse.click(*point); self.ready()
        self.assertEqual(self.page.locator('#breadcrumbs .current').count(),1)
        # Dispatch rapid real toggles; observe time to applicable result and ensure no new API calls.
        results=self.page.evaluate("""async () => {
           const done=[];const section=document.querySelector('#plot');
           for(let i=0;i<30;i++){
             const start=performance.now();
             document.querySelector('[data-key=advanced] input').click();
             await new Promise(resolve=>{
               if(section.getAttribute('aria-busy')==='false')return resolve();
               const n=new MutationObserver(()=>{
                 if(section.getAttribute('aria-busy')==='false'){n.disconnect();resolve();}
               });n.observe(section,{attributes:true,attributeFilter:['aria-busy']});
             });
             await new Promise(requestAnimationFrame);
             done.push(performance.now()-start);
           }
           return done;
        }""")
        p95=statistics.quantiles(results,n=20)[18]
        print(f'\nChromium 85k signatures: first open {cold:.0f} ms, toggle-to-frame p95 {p95:.0f} ms')
        self.assertLess(cold, 5000)
        self.assertLess(p95, 250)
        self.assertEqual(len(self.api_calls), 1)
        self.page.reload(); self.ready()
        self.assertEqual(self.order()[0], 'basic')
        screenshot=os.environ.get('EXPLORER_DESKTOP_SCREENSHOT')
        if screenshot:
            self.page.screenshot(path=screenshot,full_page=False)

    def test_deepest_hit_building_family_and_sort_controls(self):
        self.open('?min_elo=66')
        for key in DIMS[1:]:
            self.page.locator(f'[data-key={key}] input').uncheck(); self.ready()
        groups=self.page.locator('#groups button')
        self.assertEqual(groups.all_inner_texts(), ['Planetary Institute','Research Labs'])
        canvas=self.page.locator('#mosaic')
        canvas.scroll_into_view_if_needed()
        self.page.evaluate('new Promise(requestAnimationFrame)')
        bounds=canvas.bounding_box()
        # With 2 PI and 6 RL observations, labs occupy the rightmost 3/4.
        # The top strip is the RL family, not the adjacent PI group.
        x=bounds['x']+bounds['width']*.46
        self.page.mouse.move(x,bounds['y']+10)
        tip=self.page.locator('#tooltip')
        self.assertIn('Research Labs · building group · 6 observations',tip.inner_text())
        self.assertEqual(canvas.evaluate("""(c,x)=>{
            const d=c.getBoundingClientRect();
            return [...c.getContext('2d').getImageData((x-d.left+35)*c.width/d.width,6,1,1).data];
        }""", x), [70,111,171,255])  # RL group's 162.5 average VP
        legend = self.page.locator('#legend')
        positions = legend.evaluate("""el=>{
          const bar=el.querySelector('i').getBoundingClientRect();
          const ticks=[...el.querySelectorAll('.legend-ticks span')].map(t=>{
            const b=t.getBoundingClientRect();
            return [(b.x+b.width/2-bar.x)/bar.width,b.y-bar.bottom];
          });
          return ticks;
        }""")
        for i, (fraction, gap) in enumerate(positions):
            self.assertAlmostEqual(fraction, i/3, delta=.005)
            self.assertGreater(gap, 0)
        self.page.locator('#game-rows a').first.wait_for()
        self.assertIn('PI-game', self.page.locator('#game-rows a').first.inner_text())
        # Within 2 RL, locate the exact 2-mine subgroup. Test the actual hit
        # area rather than assuming a particular orientation from the tiler.
        point=self.page.evaluate("""() => {
          const c=document.querySelector('#mosaic'), b=c.getBoundingClientRect();
          for(let y=45;y<b.height-12;y+=9)for(let x=b.width*.25+10;x<b.width-12;x+=11){
            c.dispatchEvent(new PointerEvent('pointermove',{clientX:b.left+x,clientY:b.top+y}));
            if(document.querySelector('#tooltip').textContent.startsWith('2 RL, 2 Mines · 2 observations'))
              return [b.left+x,b.top+y];
          }
          return null;
        }""")
        self.assertIsNotNone(point)
        self.assertIn('151.0 avg. final VP',tip.inner_text())
        self.assertFalse(self.page.locator('#hover-outline').is_hidden())
        self.page.mouse.click(*point); self.ready()
        crumbs=self.page.locator('#breadcrumbs').inner_text()
        self.assertIn('Research Labs',crumbs)
        self.assertIn('2 × Research lab',crumbs)
        self.assertIn('2 × Mine',crumbs)
        self.assertIn('2 player-game observations',self.page.locator('#status').inner_text())
        game_links=self.page.locator('#game-rows a')
        self.page.wait_for_function("document.querySelector('#game-rows a')?.href.endsWith('938816665')")
        self.assertEqual(game_links.all_inner_texts(), ['BGA · 938816665', 'BGS · labs-two-mines'])
        self.assertEqual(self.page.locator('#game-rows td:last-child').all_inner_texts(), ['228', '200'])
        self.assertEqual(game_links.nth(1).get_attribute('href'),
                         'https://www.boardgamers.space/game/labs-two-mines')

        self.page.get_by_role('button',name='All openings').click(); self.ready()
        for name,direction,expected in [
            ('Observations','descending','Research Labs'),
            ('Observations','ascending','Planetary Institute'),
            ('Avg. VP','descending','Research Labs'),
            ('Avg. VP','ascending','Planetary Institute'),
            ('Buildings','ascending','Planetary Institute'),
            ('Buildings','descending','Research Labs'),
        ]:
            btn=self.page.get_by_role('button',name=name,exact=True)
            btn.press('Enter'); self.ready()
            self.assertEqual(groups.first.inner_text(),expected)
            self.assertEqual(btn.locator('..').get_attribute('aria-sort'),direction)
        shot=os.environ.get('EXPLORER_HIERARCHY_SCREENSHOT')
        if shot:
            self.page.screenshot(path=shot)

    def test_federation_counts_preserve_unknown_and_skip_zero(self):
        self.open('?ruleset=lost-fleet')
        for dimension in ('basic','advanced','tracks','ships'):
            self.page.locator(f'[data-key={dimension}] input').uncheck();self.ready()
        for _ in range(5):
            self.page.get_by_role('button', name='Move Federations earlier').click();self.ready()
        self.assertEqual(self.page.locator('#groups button').all_inner_texts(),
                         ['0 federations','1 federation','2 federations','Not recorded'])
        self.page.get_by_role('button', name='0 federations', exact=True).click();self.ready()
        self.assertEqual(self.page.locator('#dimension-heading').inner_text(), 'Buildings')
        self.page.get_by_role('button', name='All openings').click();self.ready()
        self.page.get_by_role('button', name='2 federations', exact=True).click();self.ready()
        self.assertEqual(self.page.locator('#dimension-heading').inner_text(), 'Federation tiles')
        self.page.locator('#groups button').first.click();self.ready()
        self.assertEqual(self.page.locator('#dimension-heading').inner_text(), 'Buildings')
        self.assertEqual(self.page.locator('#breadcrumbs span.current').count(), 1)
        self.assertNotIn('Not recorded', self.page.locator('#breadcrumbs').inner_text())

    def test_phone_touch_drag_moves_a_category(self):
        context = self.browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True,
                                           is_mobile=True, device_scale_factor=2)
        page = context.new_page()
        try:
            page.goto(self.url + '?ruleset=base',wait_until='domcontentloaded')
            page.wait_for_function("document.querySelector('#plot').getAttribute('aria-busy')==='false'")
            grip = page.locator('[data-key=advanced] .grip')
            grip.scroll_into_view_if_needed()
            start, target = grip.bounding_box(), page.locator('[data-key=buildings]').bounding_box()
            client = context.new_cdp_session(page)
            x1,y1 = start['x']+8,start['y']+12
            x2,y2 = target['x']+12,target['y']+12
            client.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x1,'y':y1}]})
            for n in range(1,8):
                client.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[
                    {'x':x1+(x2-x1)*n/7,'y':y1+(y2-y1)*n/7}]})
            client.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
            page.wait_for_function("document.querySelector('.dimension').dataset.key==='advanced'")
        finally:
            context.close()

    def test_mobile_filters_unknown_error_retry_and_stale_response(self):
        self.page.set_viewport_size({'width': 390, 'height': 844})
        self.open('?ruleset=base&faction=baltaks&player_count=2')
        self.assertIn('Ships: 0 /',self.page.locator('#coverage').inner_text())
        self.assertEqual(self.api_calls[-1].get('faction'), ['baltaks'])
        for key in ('buildings','basic','advanced','tracks'):
            self.page.locator(f'[data-key={key}] input').uncheck();self.ready()
        self.assertIn('Not recorded', self.page.locator('#groups button').first.inner_text())
        self.page.get_by_role('button', name='Move Federations earlier').click(); self.ready()
        self.assertEqual(self.page.locator('#dimension-heading').inner_text(), 'Federations')
        screenshot=os.environ.get('EXPLORER_MOBILE_SCREENSHOT')
        if screenshot:
            self.page.screenshot(path=screenshot,full_page=False)
        self.page.locator('[name=min_elo]').fill('88'); self.page.get_by_text('Apply filters').click()
        self.page.locator('[name=min_elo]').fill('77'); self.page.get_by_text('Apply filters').click(); self.ready()
        self.page.wait_for_timeout(750)
        self.assertIn('No observations match', self.page.locator('#status').inner_text())
        self.page.locator('[name=min_elo]').fill('99'); self.page.get_by_text('Apply filters').click(); self.ready()
        self.assertIn('Fixture replay service unavailable', self.page.locator('#status').inner_text())
        self.page.locator('[name=min_elo]').fill(''); self.page.get_by_text('Apply filters').click();self.ready()
        self.assertIn('player-game observations',self.page.locator('#status').inner_text())
        self.assertTrue(self.page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
        for key in ('ships','federations'):
            self.page.locator(f'[data-key={key}] input').uncheck(); self.ready()
        self.assertTrue(self.page.locator('#details').is_hidden())
        self.assertIn('Enable a category',self.page.locator('#coverage').inner_text())


if __name__ == '__main__':
    unittest.main()
