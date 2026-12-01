'use strict';
const assert=require('node:assert/strict'),{test}=require('node:test'),{performance}=require('node:perf_hooks');
const {makeOpeningFixture}=require('./opening-fixture.cjs');
const {prepare,summarize,DIMS}=require('../../web/cohort/opening-explorer-worker.js');
const exactCount=(f,order,path)=>f.rows.filter(row=>path.every((id,i)=>row[DIMS.indexOf(order[i])]===id));
const total=rows=>rows.reduce((a,row)=>[a[0]+row[6],a[1]+row[7],a[2]+row[8]],[0,0,0]);
function equal(actual,expected){
 assert.equal(actual.samples,expected[0]);assert.equal(actual.scoreN,expected[1]);
 assert.ok(Math.abs(actual.scoreSum-expected[2])<1e-5);
}
test('weighted score/frequency, missing versus none, preview conservation, exact access to tail',()=>{
 const fixture=makeOpeningFixture(12500),d=prepare(fixture);
 const order=['tracks','ships','basic','advanced','federations','buildings'];
 const v=summarize(d,order,[]);
 equal(v.total,total(fixture.rows));
 assert.equal(v.chart.length,24);assert.ok(v.chart.at(-1).other>0);
 assert.equal(v.chart.reduce((n,c)=>n+c.samples,0),v.total.samples);
 assert.equal(v.chart.reduce((n,c)=>n+c.scoreN,0),v.total.scoreN);
 for(const c of v.chart.filter(c=>!c.other)){
  equal(c,total(exactCount(fixture,order,[c.id])));
  assert.equal(c.children.reduce((n,g)=>n+g.samples,0),c.samples);
  for(const g of c.children.filter(c=>!c.other))equal(g,total(exactCount(fixture,order,[c.id,g.id])));
 }
 const itemPages=Array.from({length:v.lastPage+1},(_,i)=>summarize(d,order,[],i).items).flat();
 assert.equal(itemPages.length,v.groupCount);assert.equal(new Set(itemPages.map(c=>c.id)).size,v.groupCount);
 const tail=itemPages.at(-1), v2=summarize(d,order,[tail.id]);equal(v2.total,total(exactCount(fixture,order,[tail.id])));
 const unknown=summarize(d,['ships'],[0]),knownNone=summarize(d,['ships'],[1]);
 assert.ok(unknown.total.samples>0&&knownNone.total.samples>0);
 assert.notEqual(fixture.dictionaries.ships[0],fixture.dictionaries.ships[1]);
});
test('unavailable data, zero toggles, complete paths and invalid requests',()=>{
 const f=makeOpeningFixture(51,false),d=prepare(f);
 assert.equal(summarize(d,['advanced'],[]).items.length,1);
 assert.equal(summarize(d,['advanced'],[]).items[0].id,0);
 assert.equal(summarize(d,[],[]).chart.length,0);
 equal(summarize(d,[],[]).total,total(f.rows));
 assert.throws(()=>summarize(d,['ships','ships'],[]));
 assert.throws(()=>summarize(d,DIMS,[0,1,-1]));
 let path=[];
 for(let i=0;i<6;i++)path.push(summarize(d,DIMS,path).items[0].id);
 const leaf=summarize(d,DIMS,path);
 assert.equal(leaf.chart.length,0);equal(leaf.total,total(exactCount(f,DIMS,path)));
 assert.equal(summarize(d,DIMS,[1000000]).total.samples,0);
});
function* permutations(list,prefix=[]){
 if(!list.length){yield prefix;return;}
 for(let i=0;i<list.length;i++)yield* permutations([...list.slice(0,i),...list.slice(i+1)],[...prefix,list[i]]);
}
test('85k signatures: all 720 dimension permutations stay bounded and aggregate exactly',()=>{
 const fixture=makeOpeningFixture(),start=performance.now(),d=prepare(fixture),prepared=performance.now()-start;
 const timings=[];
 for(const order of permutations(DIMS)){
  const started=performance.now(),v=summarize(d,order,[]);
  timings.push(performance.now()-started);
  assert.equal(v.total.samples,fixture.samples);
  assert.equal(v.chart.reduce((s,c)=>s+c.samples,0),fixture.samples);
  assert.ok(v.chart.length<=24&&v.items.length<=50);
  assert.ok(v.chart.every(c=>!c.children||c.children.length<=7));
 }
 timings.sort((a,b)=>a-b);
 const p95=timings[Math.floor(timings.length*.95)];
 console.log(`85k signatures, ${timings.length} permutations: prepare ${prepared.toFixed(1)} ms, group p95 ${p95.toFixed(1)} ms, max ${timings.at(-1).toFixed(1)} ms`);
 assert.ok(prepared<2000&&p95<120,`preparation ${prepared}, p95 ${p95}`);
});
