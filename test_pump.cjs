const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const fields={};
const document={
 getElementById(id){return fields[id]??={setAttribute(){},focus(){},replaceChildren(){},append(){},click(){this.onclick()}}},
 createElement(){return {style:{}}}
};
const context=vm.createContext({document,crypto:require('node:crypto').webcrypto,TextEncoder});
const run=s=>vm.runInContext(s,context);
run(fs.readFileSync(__dirname+'/website/pump.js','utf8'));
(async()=>{
 await fields.sample.onclick();
 const report=run('JSON.stringify(audit,null,2)');
 assert.ok(report,fields.error.textContent);
 const path=__dirname+'/pump-example.json';
 if(process.argv.includes('--generate'))fs.writeFileSync(path,report+'\n');
 const actual=JSON.parse(report),saved=JSON.parse(fs.readFileSync(path));
 assert.deepEqual(actual,saved);
 fields.own.onclick();
 fields.train.value='1,99\n2,96\n3,91\n4,84';
 fields.targets.value='5,77\n6,70';
 await fields.lock.onclick();
 assert.ok(fields.train.disabled);
 fields.test.value='4,76\n6,64';
 await fields.score.onclick();
 assert.ok(fields.error.textContent);
 fields.test.value='5,75\n6,64';
 await fields.score.onclick();
 assert.equal(run('audit.verdict'),'Advance to review');
 fields.test.oninput();
 assert.ok(fields.result.hidden);
 fields.reset.onclick();
 assert.ok(!fields.train.disabled);
 for(const value of ['','1,2\n1,3','3,Infinity','1,-1'])assert.throws(()=>run('parse('+JSON.stringify(value)+')'));
 console.log('Public replay, local lock, mismatched flows, scoring, reset and invalid input checks passed');
})().catch(e=>{console.error(e);process.exitCode=1});
