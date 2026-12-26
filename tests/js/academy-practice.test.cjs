const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const dir=path.resolve(__dirname,'../../frontend'),S={token:'alpha',view:'Practice',status:{status:'ready',can_access_app:true}};
let html='';
const C=vm.createContext({S,frame:s=>html=s,document:{querySelector:()=>null},icon:()=>''});
for(const name of ['core-format.js','learning-studio.js','academy-insights.js','practice-studio.js'])vm.runInContext(fs.readFileSync(dir+'/'+name,'utf8'),C);
const cases=vm.runInContext('PRACTICE_CASES',C);
assert.equal(cases.length,14);assert.equal(cases.reduce((n,c)=>n+c.steps.length,0),36);
for(const c of cases){
 C.beginStudioCase(c.id);
 for (let i=0;i<c.steps.length;i++){
   const q=c.steps[i];assert.equal(new Set(q.choices).size,4);
   C.chooseStudioAnswer(q.answer);C.advanceStudioCase();
 }
 assert(S.practiceCase.recorded);assert.equal(C.academySession().practice[c.id].attempts,1);
 assert.equal(C.recordAcademyPractice(S.practiceCase),false);
}
assert(C.academyPracticeSummary().includes('14 of 14 exercises attempted'));
C.beginStudioCase('budget');C.chooseStudioAnswer(1);C.advanceStudioCase();C.chooseStudioAnswer(2);C.advanceStudioCase();
assert.equal(C.academySession().practice.budget.score,2);
assert.equal(C.academySession().practice.budget.attempts,2);
S.token='beta';assert(C.academyPracticeSummary().includes('0 of 14'));
C.beginStudioCase('budget');C.chooseStudioAnswer(1);C.advanceStudioCase();C.chooseStudioAnswer(1);C.advanceStudioCase();
assert.equal(C.orderedPracticeCases()[0].id,'budget');assert.equal(C.academySession().practice.budget.score,1);
console.log('3.4: 14 exercises / 36 question interactions, duplicate protection, best-attempt retention, review sorting and account isolation passed.');
