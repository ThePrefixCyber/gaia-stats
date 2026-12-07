'use strict';
// Use per-dimension paths and aggregate bounded previews of deeper levels.
// Never materialize a Cartesian product or rebuild the entire hierarchy.
const DIMS=['buildings','basic','advanced','tracks','ships','federations'];
// The rendered and sortable group names share exactly the same formatter.
if(typeof importScripts==='function'){
 self.window=self;
 importScripts('/cohort/tile-labels.js','/cohort/opening-explorer-icons.js?v=hierarchy-2');
}
const formattedLabel=typeof module!=='undefined'?require('./opening-explorer-icons.js').groupLabel:self.GaiaExplorerIcons.groupLabel;
const collator=new Intl.Collator(undefined,{numeric:true,sensitivity:'base'});
const PAGE_SIZE=50, CHART_LIMIT=24, PREVIEW_LIMIT=7;

const buildingOrder=[5,4,3,2,1,0]; // AC2, AC1, PI, RL, TS, mine
const END=0, MISSING=1, EMPTY=2, STRIDE=256;
const rank=id=>Math.floor((id-3)/STRIDE);
function codes(key,value,id){
 if(key==='buildings'){
  if(!Array.isArray(value))return [MISSING];
  const pieces=buildingOrder.flatMap((slot,r)=>value[slot]>0?[3+r*STRIDE+value[slot]]:[]);
  return pieces.length?[3+rank(pieces[0]),...pieces,END]:[EMPTY];
 }
 if(!Array.isArray(value))return [0];
 const n=key==='tracks'?value.reduce((sum,x)=>sum+x,0):value.length;
 return n>0?[n+1,id]:[1];
}
function prepare(data){
 if(data.version!==1||!Array.isArray(data.rows)||
    !DIMS.every((key,i)=>data.dimensions[i]===key&&Array.isArray(data.dictionaries[key])))throw Error('Unsupported opening dataset');
 const len=data.rows.length,dimensions={};
 for(const [dim,key] of DIMS.entries()){
  const values=data.dictionaries[key],paths=values.map((v,id)=>codes(key,v,id));
  const cols=Array.from({length:key==='buildings'?8:2},()=>new Uint32Array(len));
  for(let i=0;i<len;i++){
   const path=paths[data.rows[i][dim]];
   for(let j=0;j<path.length;j++)cols[j][i]=path[j];
  }
  dimensions[key]={values,cols};
  if(key==='buildings')dimensions[key].identity=Uint32Array.from(data.rows,row=>row[dim]);
 }
 const samples=new Uint32Array(len),scoreN=new Uint32Array(len),scoreSum=new Float64Array(len);
 const indices=new Uint32Array(len);
 data.rows.forEach((row,i)=>{
  samples[i]=row[6];scoreN[i]=row[7];scoreSum[i]=row[8];indices[i]=i;
 });
 return {dimensions,indices,samples,scoreN,scoreSum,coverage:data.coverage,
  ruleset:data.ruleset,total:data.samples,source:data.source};
}
const bucket=id=>({id,samples:0,scoreN:0,scoreSum:0});
function add(target,n,rated,sum){
 target.samples+=n;target.scoreN+=rated;target.scoreSum+=sum;
}
const bySize=(a,b)=>b.samples-a.samples||a.id-b.id;
function compare(kind){
 if(kind==='building-family')return (a,b)=>(a.id<3)-(b.id<3)||a.id-b.id;
 if(kind==='building')return (a,b)=>(a.id<3)-(b.id<3)||
  (a.id<3?(a.id||3)-(b.id||3):rank(a.id)-rank(b.id)||b.id-a.id);
 if(kind==='count')return (a,b)=>(a.id===0)-(b.id===0)||a.id-b.id;
 return bySize;
}
function limit(groups,max,kind){
 if(groups.length<=max)return groups;
 const sorted=groups.slice().sort(bySize);
 const tail={...bucket(null),other:sorted.length-max+1,dimension:groups[0].dimension};
 for(let i=max-1;i<sorted.length;i++)add(tail,sorted[i].samples,sorted[i].scoreN,sorted[i].scoreSum);
 return [...sorted.slice(0,max-1).sort(compare(kind)),tail];
}
function detail(state,id){
 const {key,kind}=state,dim={id,dimension:key,kind};
 if(kind==='identity')return {...dim,value:state.values[id]};
 if(kind==='count')return id===0?{...dim,value:null}:{...dim,count:id-1};
 if(id===MISSING)return {...dim,value:null};
 if(id===EMPTY)return {...dim,value:[]};
 if(id===END)return {...dim,end:true};
 if(kind==='building-family')return {...dim,family:buildingOrder[id-3]};
 const value=[0,0,0,0,0,0];
 value[buildingOrder[rank(id)]]=(id-3)%STRIDE;
 return {...dim,value};
}
function advance({pos,step,kind},id){
 return ((kind==='building'||kind==='building-family')&&id>=3)||(kind==='count'&&id>=2)?[pos,step+1]:[pos+1,0];
}
function tableOrder(groups,sort,faction){
 const {key,direction}=sort??{};
 if(![-1,1].includes(direction))return groups;
 if(key==='label'){
  const keyed=groups.map(cell=>[formattedLabel(cell,faction),cell]);
  keyed.sort(([a,x],[b,y])=>direction*collator.compare(a,b)||x.id-y.id);
  return keyed.map(entry=>entry[1]);
 }
 if(key==='samples')return groups.slice().sort((a,b)=>direction*(a.samples-b.samples)||a.id-b.id);
 if(key==='vp')return groups.slice().sort((a,b)=>
  (a.scoreN===0)-(b.scoreN===0)||
  (a.scoreN&&b.scoreN?direction*(a.scoreSum/a.scoreN-b.scoreSum/b.scoreN):0)||
  a.id-b.id);
 return groups;
}
function summarize(dataset,order,path,page=0,sort=null,faction=''){
 const {dimensions,indices,samples,scoreN,scoreSum}=dataset;
 if(!Array.isArray(order)||order.length>6||new Set(order).size!==order.length||
    order.some(key=>!DIMS.includes(key))||!Array.isArray(path)||path.length>18||
    path.some(i=>!Number.isSafeInteger(i)||i<0))throw Error('Invalid nesting request');
 let rows=indices;
 const total=bucket(null),crumbs=[];
 function lookup(part,pos,step){
  while(pos<order.length){
   const key=order[pos],{cols,values}=dimensions[key],col=cols[step];
   const kind=key==='buildings'?(step===0?'building-family':'building'):step===0?'count':'identity';
   // Suppress implicit completion when nobody in this cohort built more.
   if(kind==='building'&&step>0&&part.length&&col[part[0]]===END&&part.every(i=>col[i]===END)){
    pos++;step=0;continue;
   }
   return {pos,step,key,kind,col,values};
  }
  return {pos,step};
 }
 function scan(part,state){
  const {col,kind}=state,map=new Map();
  if(!col)return [];
  for(let j=0;j<part.length;j++){
   const i=part[j],id=col[i];
   let cell=map.get(id);
   if(!cell){cell={...bucket(id),...detail(state,id)};map.set(id,cell);}
   // An unexpanded preview can be either one exact opening or a mixed group.
   // Track consensus only for building groups; do not build full subtrees.
   if(state.key==='buildings'&&cell.buildingId!==-1){
    const exact=dimensions.buildings.identity[i];
    if(cell.buildingId===undefined)cell.buildingId=exact;
    else if(cell.buildingId!==exact)cell.buildingId=-1;
   }
   add(cell,samples[i],scoreN[i],scoreSum[i]);
  }
  const groups=[...map.values()];
  if(state.key==='buildings')for(const cell of groups){
   if(cell.buildingId>0)cell.exactBuildings=dimensions.buildings.values[cell.buildingId];
   delete cell.buildingId;
  }
  return groups.sort(compare(kind));
 }
 let state=lookup(rows,0,0);
 for(const id of path){
  if(!state.col)throw Error('Invalid nesting request');
  const col=state.col;
  rows=rows.filter(i=>col[i]===id);
  if(!rows.length)return {total,crumbs,chart:[],items:[],page:0,lastPage:0,groupCount:0};
  const crumb=detail(state,id);
  if(state.key==='buildings'){
   const identity=dimensions.buildings.identity, first=identity[rows[0]];
   if(first&&rows.every(i=>identity[i]===first))crumb.exactBuildings=dimensions.buildings.values[first];
  }
  crumbs.push(crumb);state=lookup(rows,...advance(state,id));
 }
 for(let j=0;j<rows.length;j++){
  const i=rows[j];add(total,samples[i],scoreN[i],scoreSum[i]);
 }
 const groups=scan(rows,state),chart=limit(groups,CHART_LIMIT,state.kind);
 // Partition only branches large enough to draw, with a fixed preview budget.
 // Drill-down always reads the full exact distribution of the selected cohort.
 function children(part,step,cells,next){
  const selected=new Map();
  for(const cell of cells){
   if(cell.id===null||cell.samples<total.samples*.03)continue;
   const cursor=advance(step,cell.id);
   if(cursor[0]<order.length)selected.set(cell.id,{cell,cursor,rows:[]});
  }
  if(!selected.size)return;
  const col=step.col;
  for(let j=0;j<part.length;j++){
   const i=part[j];selected.get(col[i])?.rows.push(i);
  }
  for(const branch of selected.values())next.push(branch);
 }
 let frontier=[];
 children(rows,state,chart,frontier);
 while(frontier.length){
  const next=[];
  for(const {rows:part,cursor,cell} of frontier){
   const step=lookup(part,...cursor),sub=scan(part,step);
   if(!sub.length)continue;
   cell.children=limit(sub,PREVIEW_LIMIT,step.kind);
   children(part,step,cell.children,next);
  }
  frontier=next.sort((a,b)=>bySize(a.cell,b.cell)).slice(0,CHART_LIMIT);
 }
 const lastPage=Math.max(0,Math.ceil(groups.length/PAGE_SIZE)-1);
 page=Math.min(lastPage,Math.max(0,Number.isSafeInteger(page)?page:0));
 return {total,crumbs,chart,items:tableOrder(groups,sort,faction).slice(page*PAGE_SIZE,(page+1)*PAGE_SIZE),page,lastPage,
  groupCount:groups.length,dimension:state.key,kind:state.kind};
}

if(typeof module!=='undefined')module.exports={prepare,summarize,DIMS};
else {
 let dataset=null,controller=null,activeLoad=0;
 self.onmessage=async({data:message})=>{
  const {type,token,request}=message;
  try{
   if(type==='load'){
    controller?.abort();controller=new AbortController();activeLoad=token;
    dataset=null;
    const response=await fetch('/cohort/api/openings?'+message.query,{signal:controller.signal});
    const data=await response.json();
    if(!response.ok)throw Error(data.error||'Opening data could not be loaded');
    if(activeLoad!==token)return;
    dataset=prepare(data);
    const {coverage,ruleset,total,source}=dataset;
    self.postMessage({type:'loaded',token,coverage,ruleset,total,source});
    return;
   }
   if(type==='view'&&dataset&&activeLoad===token){
    const start=performance.now(),view=summarize(dataset,message.order,message.path,message.page,message.tableSort,message.faction);
    self.postMessage({type:'result',token,request,view,computeMs:performance.now()-start});
   }
  }catch(err){
   if(err.name!=='AbortError'&&activeLoad===token)self.postMessage({type:'error',token,request,message:err.message});
  }
 };
}
