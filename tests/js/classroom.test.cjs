const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const folder=path.resolve(__dirname,'../../frontend');
const S={token:'fixture',status:{status:'ready',can_access_app:true},view:'Classroom'};
let html='',prints=0;
const C=vm.createContext({S,frame:s=>html=s,document:{getElementById:()=>null},window:{print(){prints++}}});
for(const name of ['core-format.js','academy-insights.js','practice-studio.js','classroom.js'])vm.runInContext(fs.readFileSync(folder+'/'+name,'utf8'),C);
for(const topic of vm.runInContext('CLASSROOM_TOPICS',C)){
 for(const min of [15,30,45]){
  const p=C.classroomPlan(topic.id,min);
  assert.equal(p.questions.length,{15:2,30:4,45:6}[min]);assert.equal(new Set(p.questions.map(q=>q.prompt)).size,p.questions.length);assert.equal(p.blocks.reduce((sum,b)=>sum+b.minutes,0),min);
  C.classroomChange(topic.id,min);assert(html.includes('Classroom toolkit')&&!html.includes('class="classroom-answer-key"'));assert(html.includes('Print worksheet'));
  C.classroomToggleKey();assert(html.includes('class="classroom-answer-key"')&&html.includes('Print with answer key'));C.classroomToggleKey();assert(!html.includes('class="classroom-answer-key"'));
 }
}
assert.equal(C.classroomPlan('invalid',15),null);assert.equal(C.classroomPlan('budget',50),null);
C.printAcademyPage();assert.equal(prints,1);
S.token='other';assert.equal(C.classroomState().topic,'budget');assert.equal(C.classroomState().answerKey,false);
S.status.can_access_app=false;const old=html;C.classroomPage();assert.equal(html,old);C.printAcademyPage();assert.equal(prints,1);
console.log('3.5: 18 configurable worksheet plans, timing totals, unique questions, answer key separation, print guard and account isolation passed.');
