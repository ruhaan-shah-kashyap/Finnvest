/* 3.5: Classroom/family resource planner. No student rosters, accounts or data collection. */
'use strict';
const CLASSROOM_TOPICS=Object.freeze([
  {id:'budget',title:'Build a spending plan',objective:'Distinguish planned costs, available money and timing.',cases:['budget','cash-flow','fixed-variable'],warmup:'What happens if two expenses are due before the next money arrives?'},
  {id:'saving',title:'Plan for goals and surprises',objective:'Calculate a fictional savings timeline and adjust a plan as assumptions change.',cases:['goal','emergency','cash-flow'],warmup:'How could a timeline change if the cost of a goal increases?'},
  {id:'comparison',title:'Compare prices and value',objective:'Calculate unit prices and total costs and explain why quantities matter.',cases:['unit-price','fee-comparison','percent-change'],warmup:'When might the lower cost per item be less useful than the smaller package?'},
  {id:'math',title:'Make sense of financial math',objective:'Use percentages, simple interest and fictional balance sheets to explain results.',cases:['interest','percent-change','net-worth'],warmup:'Why should a percentage calculation identify its starting value?'},
  {id:'safety',title:'Recognize suspicious requests',objective:'Identify sensitive information and explain safer responses to unexpected messages.',cases:['security','scenario-safety','receipt-check'],warmup:'Why is a request for a private password unrelated to an ordinary learning activity?'},
  {id:'prices',title:'Understand changing prices',objective:'Calculate a fictional price change and distinguish it from a measured economic statistic.',cases:['basket','percent-change','unit-price'],warmup:'What does one change in the price of a fictional item tell us—and not tell us?'}
]);
function classroomPlan(topicId,minutes){
  const topic=CLASSROOM_TOPICS.find(t=>t.id===topicId);
  if(!topic||![15,30,45].includes(minutes))return null;
  const count={15:2,30:4,45:6}[minutes],bank=topic.cases.flatMap(id=>(practiceCase(id)?.steps||[]));
  // Alternate across the distinct scenarios before returning to each set.
  const sets=topic.cases.map(id=>practiceCase(id)?.steps||[]);
  const sequence=[];
  for(let i=0;i<Math.max(...sets.map(s=>s.length));i++)for(const set of sets)if(set[i])sequence.push(set[i]);
  const questions=sequence.slice(0,count);
  if(questions.length!==count||bank.length<count)return null;
  const intro=minutes===15?3:5,review=minutes===15?4:minutes===30?7:10;
  return {topic,minutes,questions,blocks:[{label:'Discuss',minutes:intro},{label:'Work through examples',minutes:minutes-intro-review},{label:'Explain reasoning',minutes:review}]};
}
function classroomState(){
  const session=academySession();
  if(!session)return null;
  return session.classroom||=( {topic:'budget',minutes:30,answerKey:false} );
}
function classroomChange(topic,minutes,focusId){
  if(!academyReady()||S.view!=='Classroom')return;
  const plan=classroomPlan(topic,Number(minutes)),state=classroomState();
  if(!plan||!state)return;
  state.topic=topic;state.minutes=plan.minutes;state.answerKey=false;classroomPage();
  if(focusId==='classroom-topic'||focusId==='classroom-time')document.getElementById(focusId)?.focus();
}
function classroomToggleKey(){
  if(!academyReady()||S.view!=='Classroom')return;
  const state=classroomState();state.answerKey=!state.answerKey;classroomPage();
  document.getElementById('classroom-key-toggle')?.focus();
}
function classroomPage(){
  if(!academyReady())return;
  const state=classroomState(),plan=classroomPlan(state.topic,state.minutes);
  if(!plan)return;
  const options=CLASSROOM_TOPICS.map(t=>'<option value="'+escapeHtml(t.id)+'" '+(t.id===state.topic?'selected':'')+'>'+escapeHtml(t.title)+'</option>').join('');
  const times=[15,30,45].map(t=>'<option value="'+t+'" '+(t===state.minutes?'selected':'')+'>'+t+' minutes</option>').join('');
  frame('<div class="learning-studio academy-page classroom-page"><header class="academy-header"><div><p class="studio-kicker">Family and educator resources</p><h1>Classroom toolkit</h1><p>Prepare a printable financial-literacy activity for a family discussion, study group or classroom. No student records are required.</p></div><button class="button academy-print" onclick="printAcademyPage()">Print '+(state.answerKey?'with answer key':'worksheet')+'</button></header>'+
    '<section class="studio-side-card academy-print-hidden"><div class="classroom-controls"><label for="classroom-topic">Learning topic<select id="classroom-topic" onchange="classroomChange(this.value,document.getElementById(\'classroom-time\').value,\'classroom-topic\')">'+options+'</select></label><label for="classroom-time">Session length<select id="classroom-time" onchange="classroomChange(document.getElementById(\'classroom-topic\').value,this.value,\'classroom-time\')">'+times+'</select></label></div><p>Each worksheet uses original fictional examples. Choose the length and topic to match your lesson.</p></section>'+
    '<section class="studio-side-card classroom-handout"><h2>'+escapeHtml(plan.topic.title)+'</h2><p><strong>Learning objective:</strong> '+escapeHtml(plan.topic.objective)+'</p><div class="classroom-timing">'+plan.blocks.map(b=>'<div><strong>'+b.minutes+' min</strong><span>'+escapeHtml(b.label)+'</span></div>').join('')+'</div><h3>Warm-up discussion</h3><p>'+escapeHtml(plan.topic.warmup)+'</p><h3>Practice questions</h3><ol class="classroom-questions">'+plan.questions.map(q=>'<li><p>'+escapeHtml(q.prompt)+'</p><ol type="A" class="classroom-options">'+q.choices.map(c=>'<li>'+escapeHtml(c)+'</li>').join('')+'</ol><div class="classroom-reason">Explain your reasoning: <span></span></div></li>').join('')+'</ol><h3>Reflection</h3><p>Explain one idea in your own words. Give a different fictional example that uses the same idea.</p></section>'+
    '<section class="studio-side-card classroom-answer-control'+(state.answerKey?'':' academy-print-hidden')+'"><h2>Facilitator answer key</h2><p class="academy-print-hidden">Keep the key hidden for a student worksheet. Reveal it to review the reasoning together.</p><button class="studio-secondary" id="classroom-key-toggle" onclick="classroomToggleKey()" aria-expanded="'+state.answerKey+'">'+(state.answerKey?'Hide answer key':'Show answer key')+'</button>'+(state.answerKey?'<ol class="classroom-answer-key">'+plan.questions.map(q=>'<li><strong>'+String.fromCharCode(65+q.answer)+'. '+escapeHtml(q.choices[q.answer])+'</strong><p>'+escapeHtml(q.explanation)+'</p></li>').join('')+'</ol>':'')+'</section>'+
    '<p class="academy-footnote">Finnvest educational activities use fictional values. This toolkit does not create a classroom roster, collect student names, grade students or send assignments.</p></div>');
}
