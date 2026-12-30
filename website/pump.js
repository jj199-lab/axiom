'use strict';
const el=id=>document.getElementById(id);
const publicData=[[54.5,97.95],[62.5,92.85],[67,89.88],[70.8,87.84],[73.3,86.21],[74.8,84.88],[77,83.65],[77.5,82.73],[79.5,81.71]];
const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
function requireThat(ok,msg){if(!ok)throw Error(msg)}
function parse(text,targets=false){
 const lines=text.trim().split(/\r?\n/);
 if(!targets&&/^flow,head$/i.test(lines[0]))lines.shift();
 requireThat(lines.length>0&&lines.length<=500,'Enter 1–500 rows per field.');
 const rows=lines.map((l,i)=>{
   const a=l.split(',').map(s=>s.trim());
   requireThat((a.length===2||(targets&&a.length===1))&&a.every(s=>/^\d*\.?\d+$/.test(s)&&+s>0&&+s<=1e8),'Check row '+(i+1)+'. Use positive decimals up to 100 million.');
   return a.map(Number);
 }).sort((a,b)=>a[0]-b[0]);
 requireThat(rows.every((r,i)=>r.length===rows[0].length&&(!i||r[0]>rows[i-1][0])),'Use unique flows and consistent columns.');
 return rows;
}
function predict(train,flows,model){
 const pow=model==='Power';
 const transform=x=>pow?Math.log(x):model==='Squared flow'?x*x:x;
 const xs=train.map(r=>transform(r[0])),ys=train.map(r=>pow?Math.log(r[1]):r[1]);
 const u=mean(xs),v=mean(ys);
 const b=mean(xs.map((x,i)=>(x-u)*(ys[i]-v)))/mean(xs.map(x=>(x-u)**2));
 return flows.map(q=>{
   const y=v+b*(transform(q)-u),h=pow?Math.exp(y):y;
   requireThat(Number.isFinite(h),'Cannot fit these readings. Check the measurement scale.');
   return h;
 });
}
let plan, audit, generation=0;
async function freeze(train,targets,source){
 const epoch=++generation;
 requireThat(train.length>=4&&targets[0][0]>train.at(-1)[0]&&targets.length===Math.ceil((train.length+targets.length)/3),'Use at least four training rows and reserve the highest third of flows, rounded up.');
 const flows=targets.map(r=>r[0]),predictions={};
 for(const name of ['Squared flow','Linear','Power'])predictions[name]=predict(train,flows,name);
 if(targets[0].length===2)predictions.Incumbent=targets.map(r=>r[1]);
 const payload=JSON.stringify({version:'pump-1',source,train,flows,predictions});
 const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(payload));
 if(epoch!==generation)return false;
 plan={payload,sha256:Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('')};
 return true;
}
function evaluate(test){
 const {train,flows,predictions,source}=JSON.parse(plan.payload);
 requireThat(test.length===flows.length&&test.every((r,i)=>r[0]===flows[i]),'Measured flows must match every locked flow exactly.');
 const stats=Object.entries(predictions).map(([name,values])=>{
   const errors=values.map((h,i)=>Math.abs(h/test[i][1]-1)*100);
   requireThat(errors.every(Number.isFinite),'Invalid error range.');
   return {name,mean:mean(errors),worst:Math.max(...errors),valid:values.every(h=>h>0)};
 });
 const best=stats.slice(1).sort((a,b)=>a.mean-b.mean)[0],candidate=stats[0];
 const verdict=stats.some(s=>!s.valid)?'Withhold decision':candidate.mean+1e-10<best.mean&&candidate.worst<=5?'Advance to review':'Keep the baseline';
 audit={...plan,test,stats,verdict};
 el('source').textContent=source==='public'?'Published data · retrospective':'Local data · user supplied';
 el('counts').textContent=train.length+' fit / '+test.length+' held out';
 el('digest').textContent=plan.sha256;
 el('verdict').textContent=verdict;
 el('reason').textContent=verdict==='Withhold decision'?'One or more predictions fell outside the positive head domain.':best.name+' averaged '+best.mean.toFixed(3)+'% error. Squared flow averaged '+candidate.mean.toFixed(3)+'%, with a worst miss of '+candidate.worst.toFixed(3)+'%.';
 const table=(id,headers,rows)=>{el(id).innerHTML='<thead><tr>'+headers.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody>'};
 table('summary',['Fit','Mean','Worst','Domain'],stats.map(s=>[s.name,s.mean.toFixed(3)+'%',s.worst.toFixed(3)+'%',s.valid?'Valid':'Invalid']));
 table('rows',['L/s','Measured',...Object.keys(predictions)],test.map(([x,y],i)=>[x,y,...Object.values(predictions).map(v=>v[i].toFixed(3))]));
 chart(train,test,predictions);
 el('result').hidden=false;
}
function chart(train,test,predictions){
 const rows=train.concat(test),qs=rows.map(r=>r[0]),ys=rows.map(r=>r[1]).concat(...Object.values(predictions));
 const lo=Math.min(...ys),hi=Math.max(...ys),x=q=>58+510*(q-qs[0])/(qs.at(-1)-qs[0]),y=h=>246-206*(h-lo)/(hi-lo||1);
 const edge=(x(train.at(-1)[0])+x(test[0][0]))/2;
 let html='<svg viewBox="0 0 600 310" role="img" aria-label="Measured pump head and held-out predictions tabulated below"><rect x="'+edge+'" y="20" width="'+(578-edge)+'" height="242" fill="#e5f6ef"/><g font-family="system-ui" font-size="16" fill="#45645b"><text x="58" y="15">Head (m)</text><text x="270" y="305">Flow (L/s)</text>';
 for(let i=0;i<=4;i++){
   const h=lo+(hi-lo)*i/4,q=qs[0]+(qs.at(-1)-qs[0])*i/4;
   html+='<path stroke="#d7e3df" d="M58 '+y(h)+'H578"/><text x="51" y="'+(y(h)+5)+'" text-anchor="end">'+Number(h.toPrecision(4))+'</text><text text-anchor="middle" x="'+x(q)+'" y="280">'+Number(q.toPrecision(4))+'</text>';
 }
 el('legend').replaceChildren();
 Object.entries(predictions).forEach(([name,values],i)=>{
   const color=['#00836b','#a84c24','#584cc4','#a72c77'][i];
   const path=values.map((v,j)=>x(test[j][0])+','+y(v));
   html+='<polyline points="'+path.join(' ')+'" stroke="'+color+'" stroke-width="3" fill="none"/>';
   for(const [j,v] of values.entries())html+='<circle cx="'+x(test[j][0])+'" cy="'+y(v)+'" r="3" fill="'+color+'"/>';
   const label=document.createElement('span');label.textContent=name;label.style.borderColor=color;el('legend').append(label);
 });
 for(const [q,h] of rows)html+='<circle cx="'+x(q)+'" cy="'+y(h)+'" r="5" fill="#112d27" stroke="white" stroke-width="1.5"/>';
 el('plot').innerHTML=html+'</g></svg>';
}
function clearResult(){audit=null;el('result').hidden=true;el('error').textContent=''}
function change(custom){
 generation++;plan=null;clearResult();el('inputs').hidden=!custom;el('stage').hidden=true;
 for(const id of ['train','targets','lock'])el(id).disabled=false;
 el('test').value='';el('own').setAttribute('aria-pressed',custom);el('sample').setAttribute('aria-pressed',!custom);
}
const attempt=fn=>async()=>{clearResult();try{await fn()}catch(e){el('error').textContent=e.message}};
el('sample').onclick=attempt(async()=>{change(false);if(await freeze(publicData.slice(0,6),publicData.slice(6).map(r=>[r[0]]),'public'))evaluate(publicData.slice(6))});
el('own').onclick=el('reset').onclick=()=>change(true);
el('lock').onclick=attempt(async()=>{
 for(const id of ['train','targets','lock'])el(id).disabled=true;
 try{if(await freeze(parse(el('train').value),parse(el('targets').value,true),'local')){
 el('pin').textContent=plan.sha256;el('stage').hidden=false;el('test').focus()}}
 catch(e){change(true);throw e}
});
el('score').onclick=attempt(()=>evaluate(parse(el('test').value)));
el('test').oninput=clearResult;
el('download').onclick=()=>{
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(audit,null,2)],{type:'application/json'}));
 a.download='axiom-pump.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
el('print').onclick=()=>window.print();
el('sample').click();
