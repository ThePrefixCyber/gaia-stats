'use strict';
/* Building and QIC SVGs adapted from the MIT-licensed Board Gamers Space viewer.
 * Source, attribution, and license: docs/boardgamers-opening-icons.md. */
window.GaiaOpeningIcons=(()=>{
const artwork={
 m:`<svg viewBox="-6 -6 412 475" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M187.698 263.636V456.017L3 341.204V169.522L80.8579 108.141L187.698 263.636Z" fill="#D1D1D6" stroke="#010101" stroke-width="12" stroke-miterlimit="10"/><path d="M395.724 136.361V300.164L187.698 456.017V263.636L395.724 136.361Z" fill="#E5E5EA" stroke="#010101" stroke-width="12" stroke-miterlimit="10"/><path d="M395.724 136.361L187.698 263.636L80.8579 108.141L304.771 4L395.724 136.361Z" fill="#F2F2F7" stroke="#010101" stroke-width="12" stroke-miterlimit="10"/></svg>`,
 ts:`<svg viewBox="-6 -6 516 679" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M184 432.6V663.1L14.6 542.2L3.29999 336L184 432.6Z" fill="#D1D1D6" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/><path d="M184 432.5V432.6L3.29999 336L184 432.5Z" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/><path d="M500.9 119.8L492.7 424.4L342.4 542L184 663.1V432.6L362.3 335V181.1L440.9 43.9001L500.9 119.8Z" fill="#E5E5EA" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/><path d="M362.3 181.1V335V181.2V181.1Z" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/><path d="M362.3 181.1V181.2V335L179.2 262.3V123.7L362.3 180.5V181.1Z" fill="#D1D1D6" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/><path d="M362.3 181.1V335V181.2V181.1Z" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/><path d="M184 432.6V432.5L3.29999 336L179.2 262.3L362.3 335L184 432.6Z" fill="#F2F2F7" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/><path d="M184 432.5V432.6L3.29999 336L184 432.5Z" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/><path d="M440.9 43.9L362.3 180.5L179.2 123.7L255.7 3.30005L440.9 43.9Z" fill="#F2F2F7" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/></svg>`,
 lab:`<svg viewBox="-6 -6 523 534" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M506 331.328C506 351.779 504.52 371.738 501.756 391.205C500.275 401.726 495.34 411.46 487.839 419.03C427.534 479.989 345.712 517.45 255.5 517.45C165.288 517.45 83.3676 479.989 23.1608 419.03C15.5609 411.263 10.6259 401.332 9.14539 390.615C6.48049 371.443 5 351.582 5 331.426C5 151.105 117.123 5.00005 255.5 5.00005C393.877 4.90173 506 151.007 506 331.328Z" fill="url(#paint0_linear)" stroke="#010101" stroke-width="12" stroke-miterlimit="10"/><defs><linearGradient id="paint0_linear" x1="336" y1="149.153" x2="39.0306" y2="438.797" gradientUnits="userSpaceOnUse"><stop stop-color="#F2F2F7"/><stop offset="1" stop-color="#B6B6B6"/></linearGradient></defs></svg>`,
 PI:`<svg viewBox="-6 -6 690 663" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M672.8 368L392.4 645.2L351.2 5L672.8 368Z" fill="#E5E5EA" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/><path d="M392.4 645.2L5 408.1L351.2 5L392.4 645.2Z" fill="#D1D1D6" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/></svg>`,
 academy:`<svg viewBox="-6 -6 653 783" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M634.207 409.591V410.174C632.023 441.652 618.19 470.216 596.591 488.141L560.794 517.87C431.563 301.457 324.173 290.527 255.978 312.97C282.673 129.638 371.983 -3.99893 468.087 5.4737C574.263 15.675 648.647 196.675 634.207 409.591Z" fill="url(#paint0_linear)" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/><path d="M560.794 517.87L324.052 716.358L264.229 766.49C260.589 725.977 251.973 681.82 238.383 636.934C193.849 489.307 111.699 389.771 54.9102 414.546L255.856 312.97C324.173 290.527 431.563 301.457 560.794 517.87Z" fill="url(#paint1_linear)" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/><path d="M264.229 766.344L9.04196 614.782C-3.33515 514.081 12.925 432.908 54.9101 414.546C111.699 389.771 193.728 489.306 238.383 636.788C251.973 681.674 260.467 725.976 264.229 766.344Z" fill="#D1D1D6" stroke="#010101" stroke-width="12" stroke-miterlimit="10" stroke-linejoin="round"/><defs><linearGradient id="paint0_linear" x1="460" y1="229" x2="514.62" y2="403.567" gradientUnits="userSpaceOnUse"><stop stop-color="#F2F2F7"/><stop offset="1" stop-color="#D1D1D6"/></linearGradient><linearGradient id="paint1_linear" x1="326" y1="417" x2="468" y2="573" gradientUnits="userSpaceOnUse"><stop stop-color="#F2F2F7"/><stop offset="1" stop-color="#D1D1D6"/></linearGradient></defs></svg>`,
 qic:`<svg viewBox="0 0 251 243" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M136.8 21.2L43.1001 48.9L43.2001 167.2L135.2 210.3L228.8 174V55.7L136.8 21.2Z" fill="#00AF2D" stroke="#111" stroke-width="20" stroke-miterlimit="10"/><path d="M135.2 210.3L43.2001 167.2L43.1001 48.8999L135.1 83.4999L135.2 210.3Z" fill="#00913E"/><path d="M135.1 83.5L43.1001 48.9L136.8 21.2L228.8 55.7L135.1 83.5Z" fill="#32D639"/><path d="M228.8 55.7V174L135.2 210.3L135.1 83.5L228.8 55.7Z" fill="#00AF2D"/></svg>`,
};
const buildings={m:['mine','mines'],ts:['trading station','trading stations'],
 lab:['research lab','research labs'],PI:['planetary institute','planetary institutes'],
 ac1:['knowledge academy','knowledge academies'],ac2:['action academy','action academies']};
const palette=[
 ['#2080f0',['terrans','lantids']],
 ['#f2ff00',['xenos','gleens']],
 ['#704100',['taklons','ambas']],
 ['#ff160a',['hadschhallas','ivits']],
 ['#ff9500',['geodens','baltaks']],
 ['#808080',['firaks','bescods']],
 ['#f8fff5',['itars','nevlas']],
 ['#ff66b3',['tinkeroids','darkanians']],
 ['#30d5c8',['moweyds','spacegiants']]
];
const factionKey=faction=>String(faction||'').toLowerCase().replace(/[^a-z]/g,'');
const colors=new Map(palette.flatMap(([color,factions])=>factions.map(f=>[f,color])));
const white=colors.get('itars');
function badges(key,faction){
 if(key==='ac1')return ['knowledge'];
 if(key==='ac2')return !faction?['qic','credit']:factionKey(faction)==='baltaks'?['credit']:['qic'];
 return [];
}
function caption(structures,faction){
 return Object.keys(buildings).filter(key=>structures[key]>0).map(key=>{
  const n=structures[key];
  const name=key==='ac2'?(faction?(factionKey(faction)==='baltaks'?'credit':'QIC'):'QIC / credit')+
    (n===1?' academy':' academies'):buildings[key][n===1?0:1];
  return n+' '+name;
 }).join(', ')||'No structures recorded';
}
const svgNS='http://www.w3.org/2000/svg', uri=svg=>'data:image/svg+xml,'+encodeURIComponent(svg);
function node(tag,attrs,parent){
 const n=document.createElementNS(svgNS,tag);
 for(const [key,value] of Object.entries(attrs))n.setAttribute(key,value);
 if(parent)parent.append(n);
 return n;
}
function tinted(key,color){
 const svg=artwork[key.startsWith('ac')?'academy':key];
 const rgb=[1,3,5].map(i=>parseInt(color.slice(i,i+2),16));
 // Preserve the light/shadow faces and dark outlines in the original SVG.
 return uri(svg.replace(/#(D1D1D6|E5E5EA|F2F2F7|B6B6B6)/gi,gray=>{
  const level=parseInt(gray.slice(1,3),16)/242;
  return 'rgb('+rgb.map(c=>Math.round(c*level)).join(',')+')';
 }));
}
const badgeImages={
 knowledge:uri('<svg xmlns="'+svgNS+'" viewBox="0 0 20 20"><path d="M6 1h8l5 5v8l-5 5H6l-5-5V6z" fill="#2080f0" stroke="#111" stroke-width="1.4"/></svg>'),
 qic:uri(artwork.qic),
 credit:uri('<svg xmlns="'+svgNS+'" viewBox="0 0 20 20"><circle cx="10" cy="10" r="8.8" fill="#f2ff00" stroke="#111" stroke-width="1.4"/></svg>')
};
function piece(key,count,faction,source){
 const item=node('g',{'data-building':key,'data-count':count});
 node('image',{href:source,width:30,height:30},item);
 const resources=badges(key,faction);
 resources.forEach((resource,i)=>{
  const size=resources.length===1?16:14;
  node('image',{'data-resource':resource,href:badgeImages[resource],width:size,height:size,
   x:resources.length===1?7:2+i*12,y:10},item);
 });
 if(count>1){
  const text=node('text',{x:31,y:20,fill:'#fff',stroke:'#111','stroke-width':2.2,
   'paint-order':'stroke','font-size':13,'font-family':'system-ui, sans-serif','font-weight':700},item);
  text.textContent='×'+count;
 }
 return item;
}
// Choose rows and a scale against the actual SVG tile, not against its sample
// count. A sliver too small to read stays hoverable; drilling down reveals it.
function arrange(entries,width,height,score){
 const gap=4;
 let best=null,withScore=null;
 for(let columns=1;columns<=entries.length;columns++){
  const rows=[];
  for(let i=0;i<entries.length;i+=columns){
   const row=entries.slice(i,i+columns);
   rows.push({row,width:row.reduce((w,entry)=>w+entry.width,0)+(row.length-1)*gap});
  }
  const w=Math.max(...rows.map(row=>row.width)),h=30*rows.length+gap*(rows.length-1);
  const scale=Math.min(1.2,(width-4)/w,(height-4)/h);
  // The outlined 14px caption stays readable at 85% scale or above.
  // Leave room for digit widths, gaps, and the lower part of the outline.
  const fullH=h+21, scoreWidth=10+score.length*9;
  const scoreScale=Math.min(1.2,(width-4)/Math.max(w,scoreWidth),(height-4)/fullH);
  if(!best||best.scale<=scale)best={rows,h,scale};
  if(score&&scoreScale>=.85&&(!withScore||withScore.scale<=scoreScale)){
   withScore={rows,h,scale:scoreScale,score};
  }
 }
 return withScore&&withScore.scale>=best.scale*.85?withScore:best;
}
const states=new WeakMap();
function clear(chart){
 const state=states.get(chart);
 if(!state)return;
 state.observer.disconnect();
 if(state.frame)cancelAnimationFrame(state.frame);
 chart.querySelectorAll('.opening-structure-icons').forEach(icon=>icon.remove());
 chart.querySelectorAll('[data-opening-label]').forEach(label=>{
  label.removeAttribute('visibility');label.removeAttribute('data-opening-label');
 });
 states.delete(chart);
}
function render(chart,nodes,faction){
 clear(chart);
 const color=colors.get(factionKey(faction))||white;
 const leaves=new Map(nodes.filter(n=>n.structures).map(n=>[n.id,{
  score:Number.isFinite(n.mean_score)?n.mean_score.toFixed(1)+' VP':'',
  entries:Object.keys(buildings).filter(key=>n.structures[key]>0).map(key=>({
   key,count:n.structures[key],width:n.structures[key]>1?34+8*String(n.structures[key]).length:30
  }))
 }]));
 const sources=new Map(Object.keys(buildings).map(key=>[key,tinted(key,color)]));
 const state={frame:0};
 function paint(){
  state.frame=0;
  // Plotly 2.35's treemap binds each slice to its hierarchy datum. Use the
  // actual surface bounds so icons also follow animated branch navigation.
  for(const slice of chart.querySelectorAll('.treemaplayer g.slice')){
   const id=slice.__data__?.data?.data?.id;
   const leaf=leaves.get(id);
   if(!leaf?.entries.length)continue;
   // A leaf can become Plotly's header after a click. Suppress its text
   // there too while retaining the readable label in hover and pathbar.
   const label=slice.querySelector('.slicetext');
   if(label){label.setAttribute('visibility','hidden');label.setAttribute('data-opening-label','');}
   const surface=slice.querySelector('path.surface');
   if(!surface?.getBBox)continue;
   const {x,y,width,height}=surface.getBBox();
   const fit=arrange(leaf.entries,width,height,leaf.score);
   let group=slice.querySelector('.opening-structure-icons');
   if(fit.scale<.28){if(group)group.setAttribute('visibility','hidden');continue;}
   if(!group){
    group=node('g',{class:'opening-structure-icons','aria-hidden':'true','pointer-events':'none',
     'data-piece-color':color},slice);
   }
   const signature=fit.rows.map(r=>r.row.length).join('/')+'|'+(fit.score||'');
   if(group.getAttribute('data-rows')!==signature){
    group.replaceChildren();
    group.setAttribute('data-rows',signature);
    const top=-(fit.h+(fit.score?21:0))/2;
    let rowY=top;
    for(const {row,width} of fit.rows){
     let rowX=-width/2;
     for(const {key,count,width:entryWidth} of row){
      const item=piece(key,count,faction,sources.get(key));
      item.setAttribute('transform',`translate(${rowX},${rowY})`);
      group.append(item);
      rowX+=entryWidth+4;
     }
     rowY+=34;
    }
    if(fit.score){
     const text=node('text',{class:'opening-structure-score',x:0,y:top+fit.h+16,
      'text-anchor':'middle',fill:'#fff',stroke:'#111','stroke-width':2.5,
      'paint-order':'stroke','font-size':14,'font-family':'system-ui, sans-serif','font-weight':700},group);
     text.textContent=fit.score;
    }
   }
   group.removeAttribute('visibility');
   group.setAttribute('transform',`translate(${x+width/2},${y+height/2}) scale(${fit.scale})`);
  }
 }
 state.observer=new MutationObserver(records=>{
  if(!state.frame&&records.some(record=>record.type==='attributes'
   ?record.target.matches('path.surface')
   :!record.target.closest?.('.opening-structure-icons')&&
    [...record.addedNodes,...record.removedNodes].some(n=>n.nodeType===1&&!n.matches('.opening-structure-icons')))){
   state.frame=requestAnimationFrame(paint);
  }
 });
 states.set(chart,state);
 paint();
 state.observer.observe(chart,{subtree:true,childList:true,attributes:true,attributeFilter:['d']});
}
return {caption,render,clear};
})();
