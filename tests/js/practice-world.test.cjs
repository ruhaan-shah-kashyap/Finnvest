const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const base=path.resolve(__dirname,'../..');
const context=vm.createContext({window:{},console,queueMicrotask:()=>{},S:{lesson:{id:1,title:'Test lesson'}},root:{innerHTML:''},document:{querySelector:()=>null,querySelectorAll:()=>[],getElementById:()=>null},dollars:n=>'$'+Number(n||0).toFixed(2),escapeHtml:String,clamp:(n,a,b)=>Math.min(b,Math.max(a,n)),icon:()=>'',notice:()=>'',finnyLessonHelp:()=>'',learn:()=>{},playSfx:()=>{},quiz:()=>{},api:()=>{}});
for(const name of ['practice.js','practice-world.js'])vm.runInContext(fs.readFileSync(path.join(base,'frontend',name),'utf8'),context);
context.fixtures=JSON.parse(fs.readFileSync(path.join(base,'app/content/practice_sims.json'),'utf8'));
vm.runInContext(`
let tasksChecked=0;
for(const [lesson,data] of Object.entries(fixtures)){
 S.lesson={id:Number(lesson),title:'Lesson '+lesson};
 for(let index=0;index<data.tasks.length;index++){
  P={data,index,completed:new Set(),worked:{},message:'',good:false};
  const task=prCurrent(),render=({scenario:prScenario,sort:prSort,allocate:prAllocate,calculator:prCalculator,form:prForm,journey:prJourney})[task.type];
  const html=render(task);
  if(!html||html.includes('NaN')||html.includes('undefined'))throw Error('Invalid rendering '+lesson+' '+index);
  practiceScreen();
  if(task.type==='scenario'){practicePick(task.choices.findIndex(c=>c.good));if(!prDone())throw Error('Scenario not completed');practiceRetry();render(task);}
  if(task.type==='sort'){for(const item of task.items)practiceSortTo(task.groups.indexOf(item.answer));if(!prDone())throw Error('Sort incomplete');practiceRetry();render(task);}
  if(task.type==='calculator'){
   practiceCalculatorFinish();if(prDone())throw Error('Skipped experiment');
   const c=task.controls[0];practiceSlider(c.key,c.value===c.max?c.min:c.max);PracticeWorld.run();practiceCalculatorFinish();if(!prDone())throw Error('Experiment incomplete');
   practiceSlider(c.key,c.value);if(prDone())throw Error('Changed plan still marked complete');
   practiceRetry();render(task);
  }
  if(task.type==='journey'){
   while(prState().eventIndex<task.events.length){const before=JSON.stringify(prState().money);PracticeWorld.plan(0);if(JSON.stringify(prState().money)!==before)throw Error('Preview changed money');PracticeWorld.confirm()}
   if(!prDone())throw Error('Journey incomplete');practiceRetry();render(task);
  }
  tasksChecked++;
 }
}
console.log('Rendered all '+tasksChecked+' tasks across 50 lessons; scenario, sorting, experiment, journey and replay checks passed.');
`,context);
