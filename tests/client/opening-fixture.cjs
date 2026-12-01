'use strict';
const DIMS=['buildings','basic','advanced','tracks','ships','federations'];
function makeOpeningFixture(size=85000,rich=true){
 let state=0x9e3779b9;
 const rand=n=>{state^=state<<13;state^=state>>>17;state^=state<<5;return (state>>>0)%n;};
 const range=(n,func)=>Array.from({length:n},(_,i)=>func(i));
 const dictionaries={
  buildings:[null,...range(96,i=>[1+i%7,i%3,(i>>1)%3,(i>>3)%2,(i>>4)%2,(i>>5)%2])],
  basic:[null,[],...range(96,i=>['tech'+(1+i%9),'tech'+(1+Math.floor(i/9)%9),...(i>80?['tech'+(1+i%7)]:[])])],
  advanced:[null,[],...range(18,i=>['advtech'+(1+i)])],
  tracks:[null,...range(210,i=>range(6,j=>Math.floor(i/(3**j))%3))],
  ships:[null,[],['twilight'],['rebal'],['eclipse'],['tf-mars'],['eclipse','tf-mars']],
  federations:[null,[],...range(45,i=>[String(1+i%6),...(i>9?[String(1+Math.floor(i/6)%6)]:[])])],
 };
 const rows=[],coverage=Object.fromEntries(DIMS.map(d=>[d,0]));let samples=0;
 for(let i=0;i<size;i++){
  const row=DIMS.map((d,j)=>!rich&&j>0?0:rand(16)===0?0:j===2||j===4||j===5?
   (rand(5)?1:1+rand(dictionaries[d].length-1)):1+rand(dictionaries[d].length-1));
  const n=i%5?1:3,rated=i%7?n:n-1, score=80+rand(180)+rand(10)/10;
  DIMS.forEach((d,j)=>{if(row[j])coverage[d]+=n;});
  samples+=n;rows.push([...row,n,rated,score*rated]);
 }
 return {version:1,ruleset:rich?'lost-fleet':'base',samples,dimensions:DIMS,dictionaries,coverage,rows};
}
if(require.main===module)process.stdout.write(JSON.stringify(makeOpeningFixture(Number(process.argv[2])||85000,process.argv[3]!=='base')));
module.exports={makeOpeningFixture};
