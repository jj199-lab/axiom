'use strict';
function simulate(tao,alpha,rate,days,size,side){
 if(![tao,alpha,rate,days,size].every(Number.isFinite)||tao<=0||alpha<=0||rate<0||rate>=100||days<0||size<0||!['buy','sell'].includes(side))throw RangeError('Invalid pool scenario');
 const retained=Math.pow(1-rate/100,days/365);
 const spot=tao/alpha;
 function trade(f){
   const x=tao*f,y=alpha*f;
   const output=side==='buy'?y*(size/(x+size)):x*(size/(y+size));
   const impact=side==='buy'?size/x:size/(y+size);
   return {tao:x,alpha:y,output,impact,average:side==='buy'?spot*(1+impact):x/(y+size)};
 }
 return {spot,retained,before:trade(1),after:trade(retained)};
}
if(typeof module!=='undefined')module.exports=simulate;
