'use strict';
const assert=require('node:assert/strict'),{test}=require('node:test'),{performance}=require('node:perf_hooks');
const {makeOpeningFixture}=require('./opening-fixture.cjs');
const {prepare,summarize,DIMS}=require('../../web/cohort/opening-explorer-worker.js');
const total=rows=>rows.reduce((a,row)=>[a[0]+row[6],a[1]+row[7],a[2]+row[8]],[0,0,0]);
function equal(actual,expected){
 assert.equal(actual.samples,expected[0]);assert.equal(actual.scoreN,expected[1]);
 assert.ok(Math.abs(actual.scoreSum-expected[2])<1e-5);
}
function walk(data,order,...matchers){
 const path=[];
 for(const accepts of matchers){
  const {items}=summarize(data,order,path);
  const entry=items.find(accepts);
  assert.ok(entry,JSON.stringify(items));
  path.push(entry.id);
 }
 return summarize(data,order,path);
}
const count=n=>c=>c.count===n, piece=(slot,n=1)=>c=>c.value?.[slot]===n;
const missing=c=>c.value===null;
test('federation count → chosen tiles → ranked building prefixes → exact final score',()=>{
 const fixture={
  version:1,dimensions:DIMS,
  dictionaries:{
   buildings:[null,[3,1,0,1,0,1],[2,0,1,1,0,1],[2,0,0,0,1,0],[1,0,0,0,0,1],[0,0,0,0,0,1]],
   basic:[null,[],['tech1','tech2']],advanced:[null,[],['advtech4']],
   tracks:[null,[0,0,0,0,0,0],[0,1,0,2,0,0]],ships:[null,[],['twilight']],
   federations:[null,[],['fed1'],['fed2'],['fed1','fed2'],['fed1','fed1']]
  },
  rows:[[1,2,1,2,2,2,3,2,300],[2,2,0,2,1,2,5,5,1000],[3,1,1,1,0,3,1,1,125],
   [4,1,2,1,1,1,2,2,390],[0,0,1,0,0,0,1,0,0],[1,2,1,2,1,4,1,1,180],
   [1,2,1,2,1,5,1,1,220],[5,2,1,2,1,2,1,1,190]]
 };
 const d=prepare(fixture), order=['federations','buildings','basic'];
 const root=summarize(d,order,[]);
 equal(root.total,total(fixture.rows));
 assert.deepEqual(root.items.map(c=>c.count),[0,1,2,undefined]);
 equal(root.items[0],total([fixture.rows[3]]));
 equal(root.items.at(-1),total([fixture.rows[4]]));
 assert.equal(walk(d,order,count(0)).dimension,'buildings');
 assert.equal(walk(d,order,missing).dimension,'buildings');
 const single=walk(d,order,count(1));
 assert.deepEqual(single.items.map(c=>c.value),[['fed1'],['fed2']]);
 const two=walk(d,order,count(2));
 assert.deepEqual(two.items.map(c=>c.value),[['fed1','fed2'],['fed1','fed1']]);
 const choice=c=>c.value?.join()==='fed1';
 const ac2=walk(d,order,count(1),choice);
 assert.equal(ac2.items.length,1);assert.equal(ac2.items[0].value[5],1);
 const pi=walk(d,order,count(1),choice,piece(5));
 assert.equal(pi.items[0].value[3],1);
 assert.ok(pi.items[1].end);
 const next=walk(d,order,count(1),choice,piece(5),piece(3));
 assert.deepEqual(next.items.map(c=>c.value),[[0,0,1,0,0,0],[0,1,0,0,0,0]]);
 const knownExact=walk(d,order,count(1),choice,piece(5),piece(3),piece(1),piece(0,3));
 assert.equal(knownExact.dimension,'basic'); assert.equal(knownExact.items[0].count,2);
 const exact=walk(d,order,count(1),choice,piece(5),piece(3),piece(1),piece(0,3),count(2),c=>c.value?.length===2);
 assert.equal(exact.dimension,undefined); assert.equal(exact.chart.length,0);
 equal(exact.total,total([fixture.rows[0]]));
 assert.deepEqual(exact.crumbs.map(c=>c.dimension),['federations','federations','buildings','buildings','buildings','buildings','basic','basic']);
 const tracks=walk(d,['tracks'],count(3));
 assert.deepEqual(tracks.items.map(c=>c.value),[[0,1,0,2,0,0]]);
 const reordered=summarize(d,['buildings','federations'],[]);
 assert.deepEqual(reordered.items.map(c=>c.value),[[0,0,0,0,0,1],[0,0,0,0,1,0],null]);
 const limited=summarize(prepare({...fixture,rows:fixture.rows.slice(0,5)}),['federations'],[]);
 assert.deepEqual(limited.items.map(c=>c.count),[0,1,undefined]);
});
test('weighted totals, deep previews, after-count pagination and exact access to the tail',()=>{
 const fixture=makeOpeningFixture(12500),d=prepare(fixture);
 const order=['basic','tracks','ships','advanced','federations','buildings'];
 const root=summarize(d,order,[]),parent=root.items.find(count(2));
 const v=summarize(d,order,[parent.id]);
 const rows=fixture.rows.filter(row=>fixture.dictionaries.basic[row[1]]?.length===2);
 equal(v.total,total(rows));assert.equal(v.chart.length,24);assert.ok(v.chart.at(-1).other>0);
 function check(cells,parent){
  equal(parent,cells.reduce(([n,s,v],c)=>[n+c.samples,s+c.scoreN,v+c.scoreSum],[0,0,0]));
  for(const c of cells)if(c.children)check(c.children,c);
 }
 check(v.chart,v.total);
 const pages=Array.from({length:v.lastPage+1},(_,i)=>summarize(d,order,[parent.id],i).items).flat();
 assert.equal(pages.length,v.groupCount);assert.equal(new Set(pages.map(c=>c.id)).size,v.groupCount);
 const tail=pages.at(-1);
 equal(summarize(d,order,[parent.id,tail.id]).total,total(rows.filter(r=>r[1]===tail.id)));
});
test('unavailable data, zero toggles, complete paths and invalid requests',()=>{
 const f=makeOpeningFixture(51,false),d=prepare(f);
 assert.equal(summarize(d,['advanced'],[]).items.length,1);
 assert.equal(summarize(d,['advanced'],[]).items[0].value,null);
 assert.equal(summarize(d,[],[]).chart.length,0);
 equal(summarize(d,[],[]).total,total(f.rows));
 assert.throws(()=>summarize(d,['ships','ships'],[]));
 assert.throws(()=>summarize(d,DIMS,[0,1,-1]));
 const path=[];
 while(summarize(d,DIMS,path).groupCount)path.push(summarize(d,DIMS,path).items[0].id);
 const leaf=summarize(d,DIMS,path);
 assert.equal(leaf.chart.length,0);
 assert.equal(leaf.total.samples,summarize(d,DIMS,path.slice(0,-1)).items[0].samples);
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
