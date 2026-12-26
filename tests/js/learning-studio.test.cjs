const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path'),{performance}=require('node:perf_hooks');
const frontend=path.resolve(__dirname,'../../frontend');
const units=[{number:1,title:'Money basics',lessons:[{id:1,title:'Budgeting',state:'completed',best_score:60},{id:2,title:'Saving',state:'completed',best_score:100},{id:3,title:'Needs & wants',state:'current',has_content:true}]},{number:2,title:'Planning',lessons:[{id:4,title:'A <new> lesson',state:'locked',has_content:false},{id:5,title:'Costs',state:'locked',has_content:true}]}];
const S={path:units,unit:0,status:{status:'ready'},view:'Learn'},list={innerHTML:''},calls=[];
let html='',adult=false;
const ctx={S,document:{getElementById:id=>id==='studio-lesson-list'?list:null,querySelector:()=>null},frame:s=>html=s,
 isAdult:()=>adult,icon:name=>'<i>'+name+'</i>',startVideoLesson:id=>calls.push(['read',id]),openVideo:id=>calls.push(['video',id]),navigate:v=>calls.push(['nav',v]),performance};
vm.createContext(ctx);for(const f of ['core-format.js','learning-studio.js','practice-studio.js','study-guide.js'])vm.runInContext(fs.readFileSync(frontend+'/'+f,'utf8'),ctx);
const plan=ctx.learningPlan(units);
assert.equal(plan.available.length,4);assert.equal(plan.completed.length,2);assert.equal(plan.progress,50);assert.equal(plan.mastered,1);assert.equal(plan.review[0].id,1);assert.equal(plan.next.id,3);
assert.equal(ctx.learningPlan([]).progress,0);
assert.equal(ctx.studioSearch(plan.lessons,'planning','all').length,2);
assert.equal(ctx.studioSearch(plan.lessons,'','review').length,1);
ctx.learningStudio();
assert(html.includes('Build your money skills.')&&html.includes('50%')&&html.includes('Review priorities')&&html.includes('Continue lesson'));
assert(html.includes('Best score 60%')&&html.includes('Daily challenge'));
ctx.studioRead(3);ctx.studioVideo(3);ctx.studioRead(4);ctx.studioVideo(5);
assert.deepEqual(calls,[['read',3],['video',3]]);
ctx.studioChooseUnit(1);assert(html.includes('A &lt;new&gt; lesson'));assert(!html.includes('studioRead(4)'));
ctx.studioSearchChanged('budget');assert(list.innerHTML.includes('Budgeting')&&!list.innerHTML.includes('A &lt;new&gt; lesson'));
ctx.studioFilterChanged('review');assert(list.innerHTML.includes('Budgeting'));
ctx.studioSearchChanged('no matching');assert(list.innerHTML.includes('No lessons found'));
adult=true;S.studioQuery='';S.studioFilter='all';ctx.learningStudio();assert(html.includes('Adult financial literacy')&&!html.includes('Daily challenge'));
S.status={status:'pending_guardian'};ctx.studioRead(3);assert.equal(calls.length,2);
S.status={status:'ready'};S.view='Practice';ctx.studioPractice();assert(html.includes('Make a weekly plan')&&html.includes('Spot the suspicious message'));
const cases=vm.runInContext('PRACTICE_CASES',ctx);
assert.equal(cases.length,14);let count=0;
for(const c of cases){
 ctx.beginStudioCase(c.id);
 assert.equal(S.practiceCase.index,0);
 for(const [index,q] of c.steps.entries()){
   assert(q.choices.length===4&&new Set(q.choices).size===4&&q.answer>=0&&q.answer<4&&q.explanation&&q.tip);
   ctx.promptFixture=q.prompt;assert(html.includes(vm.runInContext('escapeHtml(promptFixture)',ctx)));
   ctx.advanceStudioCase();assert.equal(S.practiceCase.index,index);
   ctx.chooseStudioAnswer(q.answer);ctx.chooseStudioAnswer((q.answer+1)%4);assert.equal(S.practiceCase.answers[S.practiceCase.index],q.answer);
   assert(html.includes('Correct!'));ctx.advanceStudioCase();count++;
 }
 assert(html.includes('Exercise complete')&&html.includes(c.steps.length+' / '+c.steps.length));ctx.leaveStudioCase();
}
assert.equal(count,36);
ctx.beginStudioCase('budget');ctx.chooseStudioAnswer(1);assert(html.includes('Not quite'));ctx.advanceStudioCase();ctx.chooseStudioAnswer(1);ctx.advanceStudioCase();assert(html.includes('1 / 2'));
ctx.leaveStudioCase();
const focused=ctx.missedQuestionReview({questions:[{id:'a',prompt:'Missed <prompt>'},{id:'b',prompt:'Already correct'}]},{a:{correct:false,explanation:'Use <the> example.'},b:{correct:true,explanation:'Correct'}});
assert(focused.includes('Missed &lt;prompt&gt;')&&focused.includes('Use &lt;the&gt; example.')&&!focused.includes('Already correct'));
assert.equal(ctx.missedQuestionReview({questions:[{id:'b'}]},{b:{correct:true}}),'');
assert(ctx.finnyStudyGuide().includes('Written reference'));
assert(ctx.studyConceptList('interest').includes('Interest'));assert(!ctx.studyConceptList('zzzz').includes('class="study-concept"'));
const large=Array.from({length:5},(_,i)=>({number:i+1,title:'Unit '+(i+1),lessons:Array.from({length:25},(_,j)=>({id:i*25+j+1,title:'Lesson '+j,state:j<10?'completed':j===10?'current':'locked',best_score:75,has_content:true}))}));
const samples=[];for(let i=0;i<100;i++){const start=performance.now();ctx.studioSearch(ctx.learningPlan(large).lessons,'lesson','review');samples.push(performance.now()-start);}
samples.sort((a,b)=>a-b);assert(samples[94]<50,'Review/filter p95 exceeded 50ms in isolated computation');
console.log('Learning studio: child/adult dashboard rendering, review ranking, search, access guard, 14 practice cases / 36 questions, offline guide. 125-lesson plan/filter p95 '+samples[94].toFixed(2)+' ms.');
