const assert=require('node:assert/strict'),simulate=require('./website/economics.js');
const near=(x,y)=>assert.ok(Math.abs(x-y)<1e-10*Math.max(1,Math.abs(y)));
for(const side of ['buy','sell']){
 for(const rate of [0,18,50])for(const days of [0,1,182,365])for(const size of [0,1,100,1e6]){
  const s=simulate(10000,1e6,rate,days,size,side),b=s.before,c=s.after;
  near(c.tao/c.alpha,s.spot);
  near(c.tao,10000*Math.pow(1-rate/100,days/365));
  assert.ok(c.output<=b.output+1e-8);
  assert.ok(c.impact>=b.impact);
  if(!size||!rate||!days)near(b.output,c.output);
  if(size)near(c.average,side==='buy'?size/c.output:c.output/size);
  const buy=side==='buy';
  near((c.tao+(buy?size:-c.output))*(c.alpha+(buy?-c.output:size)),c.tao*c.alpha);
 }
}
near(simulate(10000,1e6,18,365,100,'buy').after.output,9879.518072289158);
for(const v of [0,-1,Infinity,NaN])assert.throws(()=>simulate(v,1,0,0,1,'buy'));
assert.throws(()=>simulate(1,1,100,1,1,'buy'));
assert.throws(()=>simulate(1,1,1,1,-1,'sell'));
assert.throws(()=>simulate(1,1,1,1,1,'swap'));
console.log('96 scenarios, default quote and invalid inputs passed');
