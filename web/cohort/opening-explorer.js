'use strict';
(()=>{
const $=id=>document.getElementById(id);
const names={buildings:'Buildings',basic:'Basic tech tiles',advanced:'Advanced tech tiles',tracks:'Research tracks',ships:'Ships',federations:'Federations'};
const keys=Object.keys(names), params=new URLSearchParams(location.search), form=$('filters');
const label=cell=>window.GaiaExplorerIcons.groupLabel(cell,faction);
let tableSort=null, revealGroups=false;
const number=new Intl.NumberFormat(), scoreFormat=new Intl.NumberFormat(undefined,{minimumFractionDigits:1,maximumFractionDigits:1});
const counter=v=>number.format(v), mean=g=>g.scoreN?g.scoreSum/g.scoreN:null;
const format=g=>mean(g)===null?'—':scoreFormat.format(mean(g));
let saved={};try{saved=JSON.parse(sessionStorage.getItem('gaia-opening-controls')||'{}')||{};}catch{}
let order=Array.isArray(saved.order)&&saved.order.length===6&&new Set(saved.order).size===6&&saved.order.every(key=>keys.includes(key))?saved.order:keys.slice();
let enabled=new Set(Array.isArray(saved.enabled)?saved.enabled.filter(key=>keys.includes(key)):keys), path=[], page=0;
let token=0, request=0, catalogToken=0, catalogController, metadata=null, view=null, worker;
let bgaAvailable=false;
let faction='', mode='lost-fleet', filtersUsed='', drag=null;
const viewKeys=()=>order.filter(key=>enabled.has(key));
function remember(){try{sessionStorage.setItem('gaia-opening-controls',JSON.stringify({order,enabled:[...enabled]}));}catch{}}
function text(tag,value){const n=document.createElement(tag);n.textContent=value;return n;}
function button(value,func,name){const node=text('button',value);node.type='button';if(name)node.setAttribute('aria-label',name);node.onclick=func;return node;}
function nodeFor(key){return [...$('dimensions').children].find(n=>n.dataset.key===key);}
function changed(focusKey){
 remember();if(path.length)resetGames();path=[];page=0;controls();
 if(focusKey)nodeFor(focusKey)?.querySelector('input')?.focus();
 refreshView();
}
function reorder(start,end){
 if(start===end||start<0||end<0||end>=order.length)return;
 const [key]=order.splice(start,1);order.splice(end,0,key);changed(key);
}
function finishDrag(event,cancelled=false){
 if(!drag||event.pointerId!==drag.pointer)return;
 const from=drag.index,to=drag.target;drag=null;
 for(const n of $('dimensions').children)delete n.dataset.target;
 if(!cancelled&&to!==null)reorder(from,to);
}
function controls(){
 const list=$('dimensions');
 list.replaceChildren(...order.map((key,index)=>{
  const item=text('li','');item.className='dimension';item.dataset.key=key;item.dataset.enabled=String(enabled.has(key));
  const grip=button('⠿',()=>{},'Drag '+names[key]);grip.className='grip';grip.tabIndex=-1;
  grip.onpointerdown=event=>{
   if(!event.isPrimary||event.button!==0)return;
   grip.setPointerCapture(event.pointerId);drag={index,pointer:event.pointerId,target:null};
  };
  grip.onpointermove=event=>{
   if(!drag||event.pointerId!==drag.pointer)return;
   const hit=document.elementFromPoint(event.clientX,event.clientY)?.closest('.dimension');
   if(hit?.parentElement!==list)return;
   drag.target=order.indexOf(hit.dataset.key);
   for(const n of list.children)n.dataset.target=String(n===hit);
  };
  grip.onpointerup=event=>finishDrag(event);
  grip.onpointercancel=event=>finishDrag(event,true);
  grip.onlostpointercapture=event=>finishDrag(event,true);
  const label=text('label','');const check=document.createElement('input');check.type='checkbox';check.checked=enabled.has(key);
  check.onchange=()=>{if(check.checked)enabled.add(key);else enabled.delete(key);changed(key);};
  label.append(check,document.createTextNode(names[key]));
  const up=button('←',()=>reorder(index,index-1),'Move '+names[key]+' earlier');
  const down=button('→',()=>reorder(index,index+1),'Move '+names[key]+' later');
  up.className=down.className='arrow';up.disabled=index===0;down.disabled=index===order.length-1;
  item.append(grip,label,up,down);return item;
 }));
}
function prettyFaction(f){return f==='baltaks'?'Bal T’aks':f.replaceAll('-',' ').replace(/\b\w/g,c=>c.toUpperCase());}
async function catalog(preserve=''){
 const seq=++catalogToken,field=form.elements.faction;
 catalogController?.abort();catalogController=new AbortController();
 field.replaceChildren(new Option('All factions',''));
 if(preserve)field.add(new Option(prettyFaction(preserve),preserve,true,true));
 field.disabled=true;
 try{
  const response=await fetch('/cohort/api/catalog?ruleset='+form.elements.ruleset.value+(form.elements.ruleset.value==='lost-fleet'?'&include_bga=1':''),{signal:catalogController.signal});
  if(!response.ok)throw Error('Faction list unavailable');
  const data=await response.json();
  if(seq!==catalogToken)return;
  bgaAvailable=data.bga_available===true;syncBga();
  field.replaceChildren(new Option('All factions',''),...(data.faction||[]).map(f=>new Option(prettyFaction(f),f)));
  field.value=preserve;
  if(field.selectedIndex<0){field.value='';if(preserve)load();}
 }catch(error){if(error.name!=='AbortError'&&seq===catalogToken)$('coverage').textContent='Could not load the faction list. You can still use the selected faction or all factions.';}
 finally{if(seq===catalogToken)field.disabled=false;}
}
function getWorker(){
 if(worker)return worker;
 worker=new Worker('/cohort/opening-explorer-worker.js?v=hierarchy-2');
 worker.onmessage=({data:m})=>{
  if(m.token!==token||m.request!==undefined&&m.request!==request)return;
  if(m.type==='loaded'){metadata=m;refreshView();return;}
  if(m.type==='result'){view=m.view;page=view.page;
   $('plot').dataset.workerMs=m.computeMs.toFixed(2);updateScreen();return;}
  if(m.type==='error'){showError(m.message);}
 };
 worker.onerror=()=>{
  worker.terminate();worker=null;showError('The opening chart could not be loaded. Apply filters to retry.');
 };
 return worker;
}
function showError(message){resetGames();$('game-list').hidden=true;metadata=null;view=null;$('plot').setAttribute('aria-busy','false');$('status').textContent=message;$('details').hidden=true;$('coverage').textContent='';$('breadcrumbs').replaceChildren();queuePaint();}
function syncVariant(){
 const field=form.elements.lf_2p_4qic_mode;
 const visible=form.elements.ruleset.value==='lost-fleet'&&['','2'].includes(form.elements.player_count.value);
 field.disabled=!visible;$('variant-label').hidden=!visible;
}
function syncBga(){const field=form.elements.include_bga;if(!field)return;const lf=form.elements.ruleset.value==='lost-fleet',eligible=['','2','3','4'].includes(form.elements.player_count.value)&&!form.elements.min_elo.value&&form.elements.lf_2p_4qic_mode.value!=='variant-only';$('bga-label').hidden=!lf;field.disabled=!lf||!eligible||!bgaAvailable;$('bga-help').textContent=!bgaAvailable?'No BGA games are published.':!eligible?'Choose two to four players or Any, with no Elo cutoff or 2-player-only variant.':'Lost Fleet games from Board Game Arena. BGA Elo is not used.';}
function query(){
 syncVariant();syncBga();
 const q=new URLSearchParams();
 for(const key of ['ruleset','player_count','faction','min_elo','lf_2p_4qic_mode']){
  const field=form.elements[key];
  if(field.value&&(!field.disabled||key==='faction'))q.set(key,field.value);
 }
 const bga=form.elements.include_bga;if(bga?.checked&&!bga.disabled)q.set('include_bga','1');
 return q;
}
function load(){
 if(!form.reportValidity())return;
 try{
  const q=query(),serialized=q.toString();
  if(metadata&&filtersUsed===serialized)return;
  resetGames();$('game-list').hidden=true;
  filtersUsed=serialized;faction=q.get('faction')||'';mode=q.get('ruleset');metadata=null;view=null;path=[];page=0;
  const url=new URL(location.href);
  for(const key of ['ruleset','player_count','faction','min_elo','lf_2p_4qic_mode','include_bga'])url.searchParams.delete(key);
  for(const key of ['ruleset','faction','min_elo','lf_2p_4qic_mode','include_bga'])if(q.has(key))url.searchParams.set(key,q.get(key));
  url.searchParams.set('player_count',q.get('player_count')||'any');
  history.replaceState(null,'',url);
  $('back').href='/?ruleset='+mode+(q.has('include_bga')?'&include_bga=1':'');
  $('plot').setAttribute('aria-busy','true');$('status').textContent='Loading opening data…';
  $('details').hidden=true;$('breadcrumbs').replaceChildren();$('coverage').textContent='';queuePaint();
  getWorker().postMessage({type:'load',token:++token,query:serialized});
 }catch(error){showError(error.message);}
}
function refreshView(){
 if(!metadata)return;
 $('plot').setAttribute('aria-busy','true');hideTooltip();
 getWorker().postMessage({type:'view',token,request:++request,order:viewKeys(),path,page,tableSort,faction});
}
function drill(id){return drillPath([id]);}
function showGroups(){
 $('details').scrollIntoView({block:'nearest'});
 $('groups').querySelector('button')?.focus({preventScroll:true});
}
function drillPath(ids){
 if(!ids.length)return;
 if(ids.at(-1)===null){
  if(ids.length===1)return showGroups();
  ids=ids.slice(0,-1);
  revealGroups=true;
 }
 resetGames();path.push(...ids);page=0;refreshView();
}
function retreat(depth){resetGames();path=path.slice(0,depth);page=0;refreshView();}
const shortBuildingNames=['Mine','TS','RL','PI','AC1','AC2'];
const buildingSummary=value=>value?.map((n,i)=>({n,i})).reverse()
 .filter(({n})=>n>0).map(({n,i})=>n+' '+(i===0&&n!==1?'Mines':shortBuildingNames[i])).join(', ')||'No buildings';
function tooltipLabel(cell,parts){
 const tail=parts.at(-1);
 if(cell.other)return label(cell);
 const exact=parts.findLast(c=>c.exactBuildings)?.exactBuildings;
 if(exact)return cell.dimension==='buildings'?buildingSummary(exact):
  label(cell)+' · '+buildingSummary(exact);
 if(cell.dimension==='buildings'&&cell.value!==null){
  const prefix=[0,0,0,0,0,0];
  for(const c of parts)if(c.dimension==='buildings'&&c.kind==='building'&&c.value)
   c.value.forEach((n,i)=>prefix[i]+=n);
  if(tail.family!==undefined)return label(cell)+' · building group';
  if(prefix.some(Boolean))return buildingSummary(prefix)+(cell.end?'':' · building group');
 }
 return label(cell);
}
function groupTitle(key,kind){
 if(kind==='identity'&&key==='tracks')return 'Levels by research track';
 if(kind==='identity'&&key==='federations')return 'Federation tiles';
 return names[key];
}
function sortTable(key){
 const reverse=key==='label'?1:-1;
 tableSort={key,direction:tableSort?.key===key?-tableSort.direction:reverse};
 page=0;refreshView();
}
for(const heading of document.querySelectorAll('th[data-sort]'))
 heading.querySelector('button').onclick=()=>sortTable(heading.dataset.sort);
const GAME_PAGE=50;
let gameOffset=0, gameKey='', gameController, gameTimer;
function resetGames(){
 gameController?.abort();clearTimeout(gameTimer);gameOffset=0;gameKey='';
 $('game-table').hidden=true;$('game-paging').hidden=true;
 $('game-rows').replaceChildren();$('game-status').textContent='Loading games…';
}
function gameScope(crumbs){
 return crumbs.map(c=>{
  const dim=c.dimension;
  if(c.value===null)return [dim,'missing',null];
  if(dim==='buildings'){
   if(c.family!==undefined)return [dim,'family',c.family];
   if(c.end)return [dim,'end',null];
   if(!c.value.length)return [dim,'empty',null];
   const slot=c.value.findIndex(n=>n>0);
   return [dim,'piece',[slot,c.value[slot]]];
  }
  return c.kind==='count'?[dim,'count',c.count]:[dim,'identity',c.value];
 });
}
function updateGames(focus=false){
 $('game-list').hidden=!view?.total.samples;
 if($('game-list').hidden){resetGames();return;}
 const q=new URLSearchParams(filtersUsed);
 if(view.crumbs.length)q.set('game_path',JSON.stringify(gameScope(view.crumbs)));
 if(gameOffset)q.set('offset',gameOffset);
 const key=q.toString();
 if(gameKey===key)return;
 gameKey=key;clearTimeout(gameTimer);gameController?.abort();
 const controller=gameController=new AbortController(),offset=gameOffset;
 // Keep the chart and its controls off the game-list fetch path.
 gameTimer=setTimeout(async()=>{
  try{
   const response=await fetch('/cohort/api/opening-games?'+key,{signal:controller.signal});
   if(!response.ok)throw Error('Game list unavailable');
   const {items,more}=await response.json();
   if(controller.signal.aborted)return;
   $('game-rows').replaceChildren(...items.map(game=>{
    const tr=text('tr',''), td=text('td',''), link=text('a',game.source+' · '+game.label);
    link.href=game.url;link.target='_blank';link.rel='noopener noreferrer';td.append(link);
    tr.append(td,text('td',prettyFaction(game.faction)),text('td',counter(game.score)));
    return tr;
   }));
   $('game-table').hidden=!items.length;
   $('game-status').textContent=items.length?'Games '+counter(offset+1)+'–'+counter(offset+items.length):'No game links in this view.';
   $('game-paging').hidden=!offset&&!more;
   $('game-previous').disabled=!offset;$('game-next').disabled=!more;
   if(focus)$('game-list-title').focus();
  }catch(error){
   if(controller.signal.aborted)return;
   gameKey='';$('game-status').textContent='Could not load game links. ';
   $('game-status').append(button('Retry',()=>updateGames()));
  }
 },65);
}
for(const [id,change] of [['game-previous',-GAME_PAGE],['game-next',GAME_PAGE]]){
 $(id).onclick=()=>{
  gameOffset=Math.max(0,gameOffset+change);
  $('game-status').textContent='Loading games…';
  $('game-previous').disabled=true;$('game-next').disabled=true;
  updateGames(true);
 };
}
function updateScreen(){
 const {total,items,groupCount}=view, nav=$('breadcrumbs'), active=viewKeys();
 nav.replaceChildren(path.length?button('All openings',()=>retreat(0)):text('strong','All openings'));
 view.crumbs.forEach((cell,i)=>{
  const name=label(cell);
  nav.append(text('span','›'),i+1===path.length?Object.assign(text('span',name),{className:'current'}):button(name,()=>retreat(i+1)));
 });
 const stats=counter(total.samples)+' player-game observations' +(total.scoreN?' · '+format(total)+' average final VP':'');
 $('status').textContent=!total.samples?'No observations match these filters.':stats+(view.dimension?' · '+groupTitle(view.dimension,view.kind):'');
 const coverage=active.map(key=>names[key]+': '+counter(metadata.coverage?.[key]??0)+' / '+counter(metadata.total));
 $('coverage').textContent=coverage.length?'Recorded in this cohort · '+coverage.join(' · '):'Enable a category to compare openings.';
 $('details').hidden=!groupCount;
 $('dimension-heading').textContent=groupTitle(view.dimension,view.kind)||'Opening';
 for(const heading of document.querySelectorAll('th[data-sort]')){
  if(heading.dataset.sort===tableSort?.key)heading.setAttribute('aria-sort',tableSort.direction===1?'ascending':'descending');
  else heading.removeAttribute('aria-sort');
 }
 $('page-info').textContent=groupCount?('Groups '+counter(page*50+1)+'–'+counter(page*50+items.length)+' of '+counter(groupCount)):'';
 $('groups').replaceChildren(...items.map(cell=>{
  const tr=text('tr',''), td=text('td','');td.append(button(label(cell),()=>drill(cell.id)));
  tr.append(td,text('td',counter(cell.samples)),text('td',format(cell)));return tr;
 }));
 $('previous').disabled=page<=0;$('next').disabled=page>=view.lastPage;
 if(revealGroups){revealGroups=false;showGroups();}
 $('plot').setAttribute('aria-busy','false');queuePaint();updateGames();
}
$('previous').onclick=()=>{page--;refreshView();};
$('next').onclick=()=>{page++;refreshView();};
form.onsubmit=event=>{event.preventDefault();load();};
form.elements.ruleset.onchange=()=>{bgaAvailable=false;catalog().then(load);};
form.elements.faction.onchange=load;
form.elements.player_count.onchange=()=>{syncVariant();syncBga();};
form.elements.min_elo.addEventListener('input',syncBga);
form.elements.lf_2p_4qic_mode.addEventListener('change',syncBga);
if(form.elements.include_bga){form.elements.include_bga.checked=params.get('include_bga')==='1';form.elements.include_bga.onchange=load;}
const startMode=params.get('ruleset'),startPlayer=params.get('player_count'),startFaction=params.get('faction');
if(startMode==='base')form.elements.ruleset.value='base';
if(['2','3','4','any'].includes(startPlayer))form.elements.player_count.value=startPlayer==='any'?'':startPlayer;
const initialVariant=params.get('lf_2p_4qic_mode');
if(['standard-only','include-both','variant-only'].includes(initialVariant))form.elements.lf_2p_4qic_mode.value=initialVariant;
if(/^0*[1-9][0-9]*$/.test(params.get('min_elo')||''))form.elements.min_elo.value=params.get('min_elo');
const canvas=$('mosaic'),ctx=canvas.getContext('2d'),imageCache=new Map();
let pendingFrame=0,tiles=[];
const colorStops=[[0,'#ff3b30'],[100,'#d1d5db'],[150,'#5b8ac6'],[200,'#081d58'],[225,'#166534'],[300,'#22c55e']];
// Canvas and legend use the same stops and the same VP-to-position scale.
const legend=$('legend'),legendPosition=vp=>100*vp/300+'%';
legend.querySelector('i').style.background='linear-gradient(90deg,'+
 colorStops.map(([vp,hex])=>hex+' '+legendPosition(vp)).join(',')+')';
for(const vp of [0,100,200,300]){
 const tick=text('span',vp===300?'300 VP':vp);tick.style.left=legendPosition(vp);
 legend.querySelector('.legend-ticks').append(tick);
}
const rgb=hex=>[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16));
function color(score){
 if(score==null)return '#e8edf3';
 let lo,hi,fraction;
 if(score<0){lo=colorStops[0][1];hi='#7f1d1d';fraction=1-100/(100-score);}
 else if(score>300){lo=colorStops.at(-1)[1];hi='#bbf7d0';fraction=1-100/(score-200);}
 else{
  const i=Math.max(1,colorStops.findIndex(([n])=>n>=score)),[a,b]=[colorStops[i-1],colorStops[i]];
  lo=a[1];hi=b[1];fraction=(score-a[0])/(b[0]-a[0]);
 }
 const ends=rgb(hi);
 return 'rgb('+rgb(lo).map((x,i)=>Math.round(x+(ends[i]-x)*fraction)).join(',')+')';
}
// Balanced binary tiling, with each rectangle's area proportional to count.
function partition(groups,x,y,w,h){
 if(!groups.length||w<=0||h<=0)return [];
 const cumulative=[0];
 for(const g of groups)cumulative.push(cumulative.at(-1)+g.samples);
 const rectangles=[];
 function split(a,b,x,y,w,h){
  if(b-a===1){rectangles.push({cell:groups[a],x,y,w,h});return;}
  const total=cumulative[b]-cumulative[a];let m=a+1;
  while(m<b-1&&cumulative[m+1]-cumulative[a]<total/2)m++;
  if(m<b-1&&Math.abs(cumulative[m+1]-cumulative[a]-total/2)<Math.abs(cumulative[m]-cumulative[a]-total/2))m++;
  const ratio=(cumulative[m]-cumulative[a])/total;
  if(w>=h){const cut=w*ratio;split(a,m,x,y,cut,h);split(m,b,x+cut,y,w-cut,h);}
  else {const cut=h*ratio;split(a,m,x,y,w,cut);split(m,b,x,y+cut,w,h-cut);}
 }
 split(0,groups.length,x,y,w,h);
 return rectangles;
}
function queuePaint(){if(!pendingFrame)pendingFrame=requestAnimationFrame(paint);}
function loadedImage(src){
 let image=imageCache.get(src);
 if(!image){
  image=new Image();image.onload=queuePaint;image.src=src;
  if(imageCache.size>=512)imageCache.delete(imageCache.keys().next().value);
  imageCache.set(src,image);
 }
 return image.complete&&image.naturalWidth?image:null;
}
function ink(text,x,y){
 ctx.strokeStyle='#152537';ctx.fillStyle='#fff';ctx.lineWidth=2.6;ctx.lineJoin='round';
 ctx.strokeText(text,x,y);ctx.fillText(text,x,y);
}
function truncate(label,width){
 if(ctx.measureText(label).width<=width)return label;
 let lo=0,hi=label.length;
 while(lo+1<hi){
  const mid=(lo+hi)>>1;
  if(ctx.measureText(label.slice(0,mid)+'…').width<=width)lo=mid;else hi=mid;
 }
 return lo?label.slice(0,lo)+'…':'';
}
function drawLabel(cell,x,y,w,h,canScore,leaf=false){
 if(w<15||h<10)return;
 const badges=cell.other||!cell.dimension?[]:
  (window.GaiaExplorerIcons?.badges(cell.dimension,leaf?(cell.exactBuildings??cell.value):cell.value,faction)||[]);
 const score=canScore&&cell.scoreN&&h>=40&&w>=45?format(cell)+' VP':'';
 ctx.save();ctx.beginPath();ctx.rect(x+1,y+1,w-2,h-2);ctx.clip();
 ctx.textAlign='center';ctx.textBaseline='middle';
 const room=h-(score?15:0)-4;
 if(badges.length){
  const maxIcons=12, all=badges.slice(0,maxIcons);
  const candidates=Array.from({length:all.length},(_,i)=>i+1);
  const weighted=all.map(b=>b.count>1?1.52:1.1);
  const widths=(cols,i)=>weighted.slice(i,i+cols).reduce((a,b)=>a+b,0);
  let fit={size:0};
  for(const cols of candidates){
   const rows=Math.ceil(all.length/cols), widest=Math.max(...Array.from({length:rows},(_,i)=>widths(cols,i*cols)));
   const size=Math.min(30,(w-6)/widest,room/(rows*1.12));
   if(size>=fit.size)fit={size,cols,rows};
  }
  if(fit.size>=8){
   const {size,cols,rows}=fit, cy=y+2+(room-rows*size*1.12)/2;
   for(let row=0;row<rows;row++){
    let left=x+(w-widths(cols,row*cols)*size)/2;
    const top=cy+row*1.12*size;
    all.slice(row*cols,(row+1)*cols).forEach((badge,i)=>{
     const img=loadedImage(badge.src);
     if(img)ctx.drawImage(img,left,top,size,size);
     if(badge.count>1){ctx.font='700 '+Math.max(8,Math.min(12,size*.55))+'px system-ui';ink('×'+badge.count,left+size*1.25,top+size*.58);}
     left+=weighted[row*cols+i]*size;
    });
   }
  }
 }else if(w>=24){
  ctx.font='650 '+(h>=27?12:9)+'px system-ui';
  const labelText=label(cell);
  const short=truncate(labelText,w-8);
  if(short)ink(short,x+w/2,y+(h-(score?14:0))/2);
 }
 if(score){ctx.font='700 11px system-ui';if(ctx.measureText(score).width<w-6)ink(score,x+w/2,y+h-9);}
 ctx.restore();
}
function fill(rect){
 const {x,y,w,h,cell}=rect;
 ctx.fillStyle=color(mean(cell));ctx.fillRect(x+.6,y+.6,Math.max(0,w-1.2),Math.max(0,h-1.2));
}
function paint(){
 pendingFrame=0;tiles=[];
 if(!ctx)return;
 const bounds=canvas.getBoundingClientRect(),w=bounds.width,h=bounds.height;
 const scale=Math.min(2,window.devicePixelRatio||1);
 if(!w||!h)return;
 if(canvas.width!==Math.round(w*scale)||canvas.height!==Math.round(h*scale)){
  canvas.width=Math.round(w*scale);canvas.height=Math.round(h*scale);
 }
 ctx.setTransform(scale,0,0,scale,0,0);ctx.clearRect(0,0,w,h);
 if(!view?.total.samples)return;
 const {chart,dimension,total,crumbs}=view;
 if(!dimension){
  fill({cell:total,x:0,y:0,w,h});
  let selected=crumbs.at(-1);
  if(selected?.dimension==='buildings'&&selected.value!==null){
   const value=crumbs.findLast(c=>c.exactBuildings)?.exactBuildings??[0,0,0,0,0,0];
   // Exact terminal paths can include an explicit stop or skip it.
   if(!value.some(Boolean))
    for(const c of crumbs)if(c.dimension==='buildings'&&c.value)c.value.forEach((n,i)=>value[i]+=n);
   selected={dimension:'buildings',value,exactBuildings:value};
  }
  const cell={...total,...selected};
  tiles=[{cell,x:0,y:0,w,h,ids:[],parts:[]}];
  drawLabel(cell,0,0,w,h,true,true);
  return;
 }
 // Sibling gutters separate groups; a parent's caption bar and visible frame
 // surround all of its children even when their score colors match.
 function draw(rect,ids=[],parts=[]){
  const {cell}=rect,depth=ids.length,gap=depth===0?3:1.5;
  if(rect.w<=gap*2||rect.h<=gap*2)return;
  const x=rect.x+gap,y=rect.y+gap,w=rect.w-gap*2,h=rect.h-gap*2;
  const nextIds=[...ids,cell.id],nextParts=[...parts,cell];
  tiles.push({cell,x,y,w,h,ids:nextIds,parts:nextParts});
  if(cell.children?.length&&w>=50&&h>=57){
   const band=Math.min(32,Math.max(22,h*.12)), rim=depth===0?4:2.5;
   ctx.fillStyle=color(mean(cell));ctx.fillRect(x,y,w,h);
   drawLabel(cell,x+rim,y,w-rim*2,band,false);
   ctx.fillStyle='#e7eef5';ctx.fillRect(x+rim,y+band,w-rim*2,h-band-rim);
   for(const child of partition(cell.children,x+rim,y+band,w-rim*2,h-band-rim))
    draw(child,nextIds,nextParts);
  }else{
   fill({cell,x,y,w,h});
   drawLabel(cell,x,y,w,h,true,true);
  }
 }
 for(const rect of partition(chart,0,0,w,h))draw(rect);
}
const host=$('canvas-host'),tip=$('tooltip'),outline=$('hover-outline');
function hideTooltip(){tip.hidden=true;outline.hidden=true;}
function hit(event){
 const rect=canvas.getBoundingClientRect(),x=event.clientX-rect.left,y=event.clientY-rect.top;
 return {x,y,entry:tiles.findLast(t=>x>=t.x&&x<t.x+t.w&&y>=t.y&&y<t.y+t.h)};
}
canvas.onpointermove=event=>{
 if(!view||$('plot').getAttribute('aria-busy')==='true')return;
 const {x,y,entry}=hit(event);
 if(!entry){hideTooltip();return;}
 const group=entry.cell;
 tip.textContent=tooltipLabel(group,[...view.crumbs,...entry.parts])+' · '+counter(group.samples)+' observations'+(group.scoreN?' · '+format(group)+' avg. final VP':'');
 tip.hidden=false;
 Object.assign(outline.style,{left:entry.x+'px',top:entry.y+'px',width:entry.w+'px',height:entry.h+'px'});
 outline.hidden=false;
 tip.style.left=Math.max(0,Math.min(x+8,host.clientWidth-tip.offsetWidth-4))+'px';
 tip.style.top=Math.max(0,Math.min(y+9,host.clientHeight-tip.offsetHeight-4))+'px';
};
canvas.onpointerleave=hideTooltip;
canvas.onclick=event=>{if($('plot').getAttribute('aria-busy')==='true')return;const {entry}=hit(event);if(entry)drillPath(entry.ids);};
if(window.ResizeObserver)new ResizeObserver(queuePaint).observe(canvas);
else window.addEventListener('resize',queuePaint);
controls();
if(form.elements.include_bga?.checked)catalog(startFaction).then(load);else{catalog(startFaction);load();}
})();
