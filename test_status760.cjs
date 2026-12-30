const assert = require('node:assert/strict');
const html = require('node:fs').readFileSync(__dirname+'/website/status.html','utf8');
const source = html.split('<script>')[1].split('</script>')[0];
new (require('node:vm').Script)(source);
const assess = require('node:vm').runInNewContext(source.slice(source.indexOf('function assessment'),source.indexOf('async function update'))+';assessment');
const ok = {active:true,permit:true,remaining:4500,pending:0};
for(const [change,age,match] of [
 [{},1,/No activity/],[{},1801,/Monitoring gap/],
 [{permit:false},0,/missing/],[{active:false},0,/inactive/],
 [{pending:1},0,/pending/],[{remaining:1499},0,/cutoff/]
]) assert.match(assess({...ok,...change},age),match);
assert.throws(()=>assess({},0));
