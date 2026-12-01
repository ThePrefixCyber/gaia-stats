'use strict';
// Scan only matching signatures and aggregate bounded previews of deeper levels.
// Never materialize a Cartesian product or rebuild the entire hierarchy.
const DIMS=['buildings','basic','advanced','tracks','ships','federations'];
const PAGE_SIZE=50, CHART_LIMIT=24, PREVIEW_LIMIT=7;

function prepare(data){
 if(data.version!==1||!Array.isArray(data.rows)||
    !DIMS.every((key,i)=>data.dimensions[i]===key&&Array.isArray(data.dictionaries[key])))throw Error('Unsupported opening dataset');
 const len=data.rows.length;
 const cols=Array.from({length:6},()=>new Uint32Array(len));
 const samples=new Uint32Array(len),scoreN=new Uint32Array(len),scoreSum=new Float64Array(len);
 data.rows.forEach((row,i)=>{
  for(let j=0;j<6;j++)cols[j][i]=row[j];
  samples[i]=row[6];scoreN[i]=row[7];scoreSum[i]=row[8];
 });
 return {cols,samples,scoreN,scoreSum,len,dictionaries:data.dictionaries,coverage:data.coverage,
  ruleset:data.ruleset,total:data.samples,source:data.source};
}
const bucket=id=>({id,samples:0,scoreN:0,scoreSum:0});
function add(target,n,rated,sum){
 target.samples+=n;target.scoreN+=rated;target.scoreSum+=sum;
}
function get(map,id){
 let cell=map.get(id);
 if(!cell){cell=bucket(id);map.set(id,cell);}
 return cell;
}
const sorted=map=>[...map.values()].sort((a,b)=>b.samples-a.samples||a.id-b.id);
function limit(values,max){
 if(values.length<=max)return values;
 const remaining={...bucket(null),other:values.length-max+1};
 for(let i=max-1;i<values.length;i++)add(remaining,values[i].samples,values[i].scoreN,values[i].scoreSum);
 return [...values.slice(0,max-1),remaining];
}
function summarize(dataset,order,path,page=0){
 const {cols,samples,scoreN,scoreSum,len}=dataset;
 if(!Array.isArray(order)||order.length>6||new Set(order).size!==order.length||
    order.some(key=>!DIMS.includes(key))||!Array.isArray(path)||path.length>order.length||
    path.some(i=>!Number.isSafeInteger(i)||i<0))throw Error('Invalid nesting request');
 const indices=order.map(key=>DIMS.indexOf(key)), current=cols[indices[path.length]], next=cols[indices[path.length+1]];
 const predicates=path.map((key,i)=>[cols[indices[i]],key]);
 const first=new Map(),total=bucket(null);
 function matches(i){
  for(const [col,key] of predicates)if(col[i]!==key)return false;
  return true;
 }
 for(let i=0;i<len;i++){
  if(!matches(i))continue;
  add(total,samples[i],scoreN[i],scoreSum[i]);
  if(current)add(get(first,current[i]),samples[i],scoreN[i],scoreSum[i]);
 }
 const groups=sorted(first), chart=limit(groups,CHART_LIMIT);
 if(current&&next){
  // Preview only the largest branches at each level. Deeper branches below
  // ~3% of the current view are too small for another readable subdivision.
  // Drill-down still computes their complete exact distribution on demand.
  const root=new Map(chart.filter(c=>c.id!==null).map(c=>[c.id,{cell:c}]));
  let frontier=[...root.values()];
  for(let depth=path.length+1;depth<indices.length&&frontier.length;depth++){
   for(const branch of frontier)branch.groups=new Map();
   const col=cols[indices[depth]];
   for(let i=0;i<len;i++){
    let branch=root.get(current[i]);
    for(let step=path.length+1;step<depth&&branch;step++)branch=branch.tree?.get(cols[indices[step]][i]);
    if(branch?.groups&&matches(i))add(get(branch.groups,col[i]),samples[i],scoreN[i],scoreSum[i]);
   }
   const queue=[];
   for(const branch of frontier){
    branch.cell.children=limit(sorted(branch.groups),PREVIEW_LIMIT);
    branch.groups=null;branch.tree=new Map();
    for(const cell of branch.cell.children){
     if(cell.id!==null&&cell.samples>=total.samples*.03){
      const child={cell};branch.tree.set(cell.id,child);queue.push(child);
     }
    }
   }
   frontier=queue.sort((a,b)=>b.cell.samples-a.cell.samples).slice(0,CHART_LIMIT);
  }
 }
 const lastPage=Math.max(0,Math.ceil(groups.length/PAGE_SIZE)-1);
 page=Math.min(lastPage,Math.max(0,Number.isSafeInteger(page)?page:0));
 return {total,chart,items:groups.slice(page*PAGE_SIZE,(page+1)*PAGE_SIZE),page,lastPage,
  groupCount:groups.length,dimension:order[path.length],previewDimension:order[path.length+1]};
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
    const {dictionaries,coverage,ruleset,total,source}=dataset;
    self.postMessage({type:'loaded',token,dictionaries,coverage,ruleset,total,source});
    return;
   }
   if(type==='view'&&dataset&&activeLoad===token){
    const start=performance.now(),view=summarize(dataset,message.order,message.path,message.page);
    self.postMessage({type:'result',token,request,view,computeMs:performance.now()-start});
   }
  }catch(err){
   if(err.name!=='AbortError'&&activeLoad===token)self.postMessage({type:'error',token,request,message:err.message});
  }
 };
}
