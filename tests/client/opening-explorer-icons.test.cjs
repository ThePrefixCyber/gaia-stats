'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {test}=require('node:test');
const {JSDOM}=require('jsdom');
const html=new JSDOM('',{runScripts:'outside-only'});
const {window:w}=html;
const registry=fs.readFileSync('web/cohort/tile-labels.json','utf8');
w.eval(fs.readFileSync('web/cohort/tile-labels.js','utf8').replace('__TILE_REGISTRY__',registry));
w.eval(fs.readFileSync('web/cohort/opening-explorer-icons.js','utf8'));
const {describe,badges}=w.GaiaExplorerIcons;
const readSvg=src=>new w.DOMParser().parseFromString(decodeURIComponent(src.split(',')[1]),'image/svg+xml');
const one=(dimension,id)=>badges(dimension,[id])[0];

test('BGS explorer vectors cover every registered tile and token without external assets',()=>{
 const tiles=JSON.parse(registry);
 const cases={
  basic:Object.keys(tiles.basic),advanced:Object.keys(tiles.advanced),
  ships:['rebellion','tfmars','eclipse','twilight'],
  federations:['fed1','fed2','fed3','fed4','fed5','fed6','gleens',
   ...['credit','knowledge','orequic','power','range','tech','terraform','vp'].map(k=>'ship-fed-'+k)]
 };
 for(const [dimension,ids] of Object.entries(cases)){
  const distinct=new Set();
  for(const id of ids){
   const {src,label}=one(dimension,id);
   assert.doesNotMatch(label,/^Unknown/);
   assert.equal(src.startsWith('data:image/svg+xml,'),true);
   const svg=readSvg(src);
   assert.equal(svg.documentElement.localName,'svg',id);
   assert.equal(svg.querySelector('image,[href],[src],script'),null,id);
   const svgIDs=Array.from(svg.querySelectorAll('[id]'),n=>n.id);
   assert.equal(svgIDs.length,new Set(svgIDs).size,id);
   distinct.add(src);
  }
  assert.equal(distinct.size,ids.length,dimension);
 }
});
test('icons preserve faction and resource distinctions, level counts, absence and aliases',()=>{
 const building=[3,0,0,0,1,1];
 const sprites=[null,'itars','baltaks','terrans'].map(f=>badges('buildings',building,f));
 assert.equal(sprites[0][0].src,sprites[1][0].src);
 assert.notEqual(sprites[0][0].src,sprites[3][0].src);
 assert.equal(new Set(sprites.map(items=>items[2].src)).size,4);
 assert.equal(sprites[0][0].count,3);
 assert.match(describe('buildings',building,'baltaks'),/Academy 2 · Credits/);
 assert.match(describe('tracks',[0,2,0,1,0,3]),/Terraforming: 0, Navigation: 2/);
 assert.equal(badges('tracks',[0,2,0,1,0,3]).length,3);
 assert.equal(readSvg(badges('tracks',[0,2,0,1,0,3])[0].src).querySelector('text').textContent,'2');
 assert.equal(describe('ships',null),'Not recorded');
 assert.equal(describe('ships',[]),'No ships explored');
 assert.equal(badges('federations',['fed2','fed2'])[0].count,2);
 assert.equal(one('basic','1q_1o').src,one('basic','tech1').src);
 assert.equal(one('advanced','3vp_per_fed_pass').src,one('advanced','advtech1').src);
 assert.equal(one('ships','__proto__').label,'Unknown ship');
});
