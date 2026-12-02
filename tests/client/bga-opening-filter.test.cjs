'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {JSDOM}=require('jsdom');
const wait=()=>new Promise(resolve=>setImmediate(resolve));

test('Explorer preserves opted-in BGA links and drops the flag on ineligible filters',async()=>{
 const dom=new JSDOM(readFileSync('web/cohort/opening-explorer.html','utf8'),{
  runScripts:'outside-only',url:'http://localhost/cohort/opening-explorer?include_bga=1',pretendToBeVisual:true
 });
 const w=dom.window, queries=[];
 w.HTMLCanvasElement.prototype.getContext=()=>({});
 w.requestAnimationFrame=()=>1;
 w.fetch=async url=>({ok:true,json:async()=>({faction:['nevlas'],bga_available:url.includes('lost-fleet')})});
 w.Worker=class{postMessage(data){if(data.type==='load')queries.push(new URLSearchParams(data.query));}};
 try{
  w.eval(readFileSync('web/cohort/opening-explorer.js','utf8'));
  await wait();await wait();
  const form=w.document.getElementById('filters'), input=form.elements.include_bga;
  assert.equal(input.checked,true);
  assert.equal(input.disabled,false);
  assert.equal(queries.at(-1).get('include_bga'),'1');
  assert.match(w.document.getElementById('back').href,/include_bga=1/);
  input.click();
  assert.equal(queries.at(-1).has('include_bga'),false);
  input.click();
  assert.equal(queries.at(-1).get('include_bga'),'1');
  form.elements.player_count.value='3';
  form.elements.player_count.dispatchEvent(new w.Event('change'));
  assert.equal(input.disabled,false);
  assert.equal(queries.at(-1).get('include_bga'),'1');
  form.elements.min_elo.value='100';
  form.elements.min_elo.dispatchEvent(new w.Event('input'));
  assert.equal(input.disabled,true);
  form.dispatchEvent(new w.Event('submit',{cancelable:true}));
  assert.equal(queries.at(-1).has('include_bga'),false);
 }finally{dom.window.close();}
});
