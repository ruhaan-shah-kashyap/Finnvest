const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../..'),read=p=>fs.readFileSync(path.join(root,p),'utf8');
const catalog=JSON.parse(read('tools/beta_catalog.json'));
let html='',clicked=0,created=null,revoked=false,allowReset=true;
const S={token:'FIXTURE_PRIVATE_TOKEN',profile:{username:'FIXTURE_PRIVATE_NAME'},status:{status:'ready',can_access_app:true},view:'Testing'};
const ctx={S,frame:s=>html=s,document:{getElementById:()=>null,body:{appendChild(){}},createElement:()=>({click(){clicked++},remove(){}})},confirm:()=>allowReset,
  Blob:class{constructor(parts,options){created={text:parts.join(''),type:options.type}}},
  URL:{createObjectURL:()=> 'blob:fixture',revokeObjectURL:()=>revoked=true},setTimeout:fn=>fn(),
  navigate:v=>S.view=v};
vm.createContext(ctx);
for(const file of ['core-format.js','academy-insights.js','beta-catalog.js','beta-lab.js'])vm.runInContext(read('frontend/'+file),ctx,{filename:file});
const value=expr=>JSON.parse(vm.runInContext('JSON.stringify('+expr+')',ctx));
assert.deepEqual(value('BETA_CATALOG'),catalog);
assert.equal(catalog.scenarios.length,16);assert.equal(new Set(catalog.scenarios.map(s=>s.id)).size,16);
ctx.betaLabPage();assert(html.includes('Testing lab')&&html.includes('0 of 16'));
assert.equal(ctx.betaRecord('lesson-reading','pass'),false);
assert.equal(ctx.betaRecord('dashboard','fail','layout','cosmetic'),false);
assert.equal(ctx.betaRecord('dashboard','fail','FIXTURE_PRIVATE_NAME','cosmetic','once'),false);
assert.equal(ctx.betaRecord('dashboard','pass','arbitrary','arbitrary','arbitrary'),true);
assert.deepEqual(value('betaReport().results[0]'),{id:'dashboard',outcome:'pass',issue:null,impact:null,frequency:null});
ctx.betaNext();assert.equal(ctx.betaState().selected,'lesson-reading');
assert(ctx.betaRecord('lesson-reading','blocked','unavailable-dependency','blocks-task','once'));
ctx.betaOpenTask();assert.equal(S.view,'Learn');assert.equal(ctx.betaReport(),null);assert.equal(ctx.betaRecord('lesson-reading','pass'),false);
S.view='Testing';assert.equal(ctx.betaReport().results.length,2);
ctx.betaDevice('phone');ctx.betaDevice('PRIVATE');assert.equal(ctx.betaReport().device,'phone');
for(const item of catalog.scenarios){ctx.betaChoose(item.id);assert(ctx.betaRecord(item.id,'pass'))}
assert.equal(ctx.betaReport().results.length,16);ctx.betaChoose('dashboard');ctx.betaRemove();ctx.betaNext();
assert(html.includes('This scenario is still untested'));
ctx.betaRecord('dashboard','fail','privacy-concern','cosmetic','repeated');
ctx.betaNext();assert(html.includes('All listed scenarios'));
ctx.betaDownload();assert.equal(clicked,1);assert(revoked);assert.equal(created.type,'application/json');
const report=JSON.parse(created.text);
assert.deepEqual(Object.keys(report),['schema','release','device','results']);
assert.equal(report.release,'4.1.0');assert.equal(report.results.length,16);assert(!created.text.includes('FIXTURE_PRIVATE'));
allowReset=false;ctx.betaReset();assert.equal(ctx.betaReport().results.length,16);
allowReset=true;ctx.betaReset();assert.equal(ctx.betaReport().results.length,0);
ctx.betaRecord('dashboard','pass');S.token='new-fixture';assert.equal(ctx.betaReport().results.length,0);
S.status.can_access_app=false;assert.equal(ctx.betaReport(),null);assert.equal(ctx.betaRecord('dashboard','pass'),false);
console.log('4.1: 16 scenarios, catalog parity, categorized records, navigation, privacy-safe export, reset and account isolation passed (synthetic DOM).');
