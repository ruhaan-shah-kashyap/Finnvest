const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const dir=path.resolve(__dirname,'../../frontend');
const S={token:'test',status:{status:'ready'},assessmentRefs:{}},root={innerHTML:''},calls=[];
let saved={text:'',revision:0},confirmResult=true;
const field={value:''},notice={textContent:''};
const document={getElementById:id=>id==='assessment-notes'?field:id==='notes-status'?notice:null};
const ctx={S,root,document,escapeHtml:v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;'),frame:h=>{root.innerHTML=h},finnyLessonHelp:()=>'',confirm:()=>confirmResult,load:async()=>{},api:async(route,method='GET',body)=>{
  calls.push({route,method,body});
  if(route.endsWith('/complete'))return {passed:true};
  if(method==='PUT'){if(body.revision!==saved.revision)throw Error('Saved notes changed');saved={text:body.text,revision:saved.revision+1};}
  return {...saved};
}};
vm.createContext(ctx);
for(const f of ['assessment-notes.js','adult.js']) vm.runInContext(fs.readFileSync(dir+'/'+f,'utf8'),ctx);
(async()=>{
  for(const total of [5,10,12]){
    const questions=Array.from({length:total},(_,i)=>({id:'q'+i,prompt:'Question '+i,choices:['A','B']}));
    ctx.initAdultWorkbook({id:154,title:'Case',passing_score:80,content:{sections:[],questions}});
    const w=S.adultWorkbook;w.simulationDone=true;w.step=total+1;
    const threshold=Math.ceil(total*.8);
    for(let i=0;i<total;i++)w.feedback['q'+i]={correct:i<threshold-1};
    assert.equal(ctx.adultPass(w),false);
    w.feedback['q'+(threshold-1)]={correct:true};
    assert.equal(ctx.adultPass(w),true);
    ctx.adultWorkbook();assert(root.innerHTML.includes('Record completion'));
    await ctx.adultFinish();assert.equal(S.adultWorkbook,null);
  }
  S.lesson=null;ctx.assessmentReference({id:1,content:{}},'child');
  ctx.updateAssessmentNotes('Fictional notes');await ctx.saveAssessmentNotes();
  assert.equal(saved.text,'Fictional notes');assert.equal(saved.revision,1);
  ctx.updateAssessmentNotes('Draft');await ctx.loadAssessmentNotes();assert.equal(S.activeAssessmentRef.notes,'Fictional notes');
  saved={text:'Other device',revision:2};
  ctx.updateAssessmentNotes('Stale draft');await ctx.saveAssessmentNotes();
  assert.equal(saved.text,'Other device');assert.equal(S.activeAssessmentRef.notes,'Stale draft');assert(notice.textContent.includes('changed'));
  await ctx.loadAssessmentNotes();await ctx.clearAssessmentNotes();
  assert.equal(saved.text,'');assert.equal(saved.revision,3);
  ctx.assessmentReference({id:1,content:{}},'child-preview');const before=calls.length;
  await ctx.saveAssessmentNotes();assert.equal(calls.length,before);
  console.log('Variable-length quiz completion, explicit note sync, stale-write protection, clear, and preview isolation passed.');
})().catch(e=>{console.error(e);process.exitCode=1});
