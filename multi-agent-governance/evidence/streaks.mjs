// Exact-enumeration companion to STREAKS.md. Run: node streaks.mjs
// Test assertions throw before any results are printed.
const T=Array.from({length:256},(_,i)=>Array.from({length:8},(_,j)=>(i>>(7-j))&1));
const cuts=[2,4,6], enc={
  count:x=>x.reduce((a,b)=>a+b,0),
  windows:x=>cuts.map(c=>x[c]+x[c+1]).join(""),
  transitions:x=>cuts.map(c=>[2*x[c-1]+x[c],2*x[c]+x[c+1]].sort().join("")).join("/"),
  tape:x=>x.join("")
};
// Probability numerator in units of 10^-8. p is in tenths, r is either 0 or .5.
function mass(x,p,r,post=p,c=8) {
 let w=x[0]?p:10-p;
 for(let i=1;i<8;i++){
  const mu=i<c?p:post;
  const fail=r===0?mu:(10*x[i-1]+mu)/2;
  if(!Number.isInteger(fail))throw "fraction";
  w*=x[i]?fail:10-fail;
 }
 return w;
}
function build(f,p,r,post){
 const m={};
 for(const x of T){
  const k=f(x), row=m[k]??=[0,0];
  row[0]+=mass(x,p,r); row[1]+=cuts.reduce((a,c)=>a+mass(x,p,r,post,c),0);
 }
 const s=Object.values(m).reduce(([a,b],[u,v])=>[a+u,b+v],[0,0]);
 if(s[0]!==1e8||s[1]!==3e8)throw s;
 return m;
}
function rule(rank,cal=rank,cap=0.05){
 const cross=(a,b)=>BigInt(rank[b][1])*BigInt(rank[a][0])-BigInt(rank[a][1])*BigInt(rank[b][0]);
 const keys=Object.keys(rank).sort((a,b)=>Number(cross(a,b)));
 const delta={}; let rem=cap*1e8;
 for(let i=0;i<keys.length && rem>0;){
   let j=i+1;while(j<keys.length&&cross(keys[i],keys[j])===0n)j++;
   const group=keys.slice(i,j), m=group.reduce((u,k)=>u+cal[k][0],0);
   const d=Math.min(rem,m)/m; for(const k of group)delta[k]=d;
   rem-=Math.min(rem,m);i=j;
 }
 return delta;
}
function evalr(dec,m){ return Object.keys(dec).reduce(([a,b],k)=>[a+dec[k]*m[k][0]/1e8,b+dec[k]*m[k][1]/3e8],[0,0]);}
function certifyContinuum(){
const m=build(enc.tape,2,.5,6);
const c=(a,b)=>BigInt(m[b][1])*BigInt(m[a][0])-BigInt(m[a][1])*BigInt(m[b][0]);
const sorted=Object.keys(m).sort((a,b)=>Number(c(a,b)));
const sure=new Set(), tie=new Set();
let budget=5000000, denom=1, numer=0;
for(let i=0;i<sorted.length && budget>0;){
 let j=i+1;while(j<sorted.length&&c(sorted[i],sorted[j])===0n)j++;
 const g=sorted.slice(i,j), ms=g.reduce((s,k)=>s+m[k][0],0);
 if(ms<=budget){g.forEach(k=>sure.add(k));budget-=ms;}
 else {g.forEach(k=>tie.add(k));denom=ms;numer=budget;budget=0;}
 i=j;
}
function mixed(x,mask,onset){
 let a=x[0]?2:8;
 for(let i=1;i<8;i++){
   const p=i<onset?2:6;
   const f=(mask>>(i-1))&1?(10*x[i-1]+p)/2:p;
   a*=x[i]?f:10-f;
 }
 return a;
}
const stats=Array.from({length:8},()=>[0n,0n,0n]);
for(let mask=0;mask<128;mask++){
 const k=mask.toString(2).split("1").length-1;
 stats[k][0]++;
 for(const x of T){
  const key=x.join(""), w=BigInt(sure.has(key)?denom:tie.has(key)?numer:0);
  stats[k][1]+=w*BigInt(mixed(x,mask,8));
  stats[k][2]+=w*BigInt(cuts.reduce((s,j)=>s+mixed(x,mask,j),0));
 }
}
const approx=stats.map(([n,a,b])=>[Number(a)/Number(n)/denom/1e8,Number(b)/Number(n)/denom/3e8]);
const mono=(col,sign)=>stats.slice(1).every((s,i)=>BigInt(sign)*(s[col]*stats[i][0]-stats[i][col]*s[0])>=0n);
return {approx,monoNull:mono(1,1),monoAlternative:mono(2,-1),exact:stats.map(s=>s.map(String)),numer,denom,capExact:stats[7][1]*20n===100000000n*BigInt(denom)};
}
function assert(ok, message) { if (!ok) throw new Error(message); }
const iid10 = build(enc.windows, 1, 0, 8);
const iid20 = build(enc.windows, 2, 0, 6);
const burst = build(enc.windows, 2, .5, 6);
const fullBurst = build(enc.tape, 2, .5, 6);
const compactBurst = build(enc.transitions, 2, .5, 6);
const close = (x, y) => Math.abs(x - y) < 1e-12;
for (const x of T) {
  const [a,b] = fullBurst[enc.tape(x)];
  const [u,v] = compactBurst[enc.transitions(x)];
  assert(BigInt(a)*BigInt(v) === BigInt(b)*BigInt(u), 'transition counts lost likelihood information');
}
const oldOnBurst = evalr(rule(iid10,iid20),burst)[0];
const cutoffOnly = evalr(rule(iid10,burst),burst)[1];
const newRank = evalr(rule(burst),burst)[1];
const full = evalr(rule(fullBurst),fullBurst)[1];
assert(close(full, evalr(rule(compactBurst),compactBurst)[1]), 'summary and full tape differ');
const range = certifyContinuum();
assert(range.capExact && range.monoNull && range.monoAlternative, 'exact minimax certificate failed');
assert(close(range.approx[7][1],full), 'certificate and likelihood sweep differ');
const report = {oldOnBurst,cutoffOnly,newRank,full,summaryStates:Object.keys(compactBurst).length,
  columnMeaning:['false retirement','change detected'],bernsteinCoefficients:range.approx,
  exactCertificate:range.exact,tie:[range.numer,range.denom]};
console.log(JSON.stringify(report, null, 2));
