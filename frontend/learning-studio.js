/* Finnvest 3.0 learning studio. Uses authoritative path progress; no new account data. */
'use strict';

function learningPlan(units){
  const lessons=(Array.isArray(units)?units:[]).flatMap((unit,index)=>(Array.isArray(unit.lessons)?unit.lessons:[])
    .filter(lesson=>Number.isInteger(lesson.id)&&lesson.id>0).map(lesson=>({...lesson,unitIndex:index,unitNumber:unit.number,unitTitle:unit.title})));
  const available=lessons.filter(lesson=>lesson.has_content!==false);
  const completed=available.filter(lesson=>lesson.state==='completed');
  const scores=completed.filter(lesson=>Number.isFinite(lesson.best_score)&&lesson.best_score>=0&&lesson.best_score<=100);
  const review=scores.filter(lesson=>lesson.best_score<80).sort((a,b)=>a.best_score-b.best_score||a.unitIndex-b.unitIndex||a.id-b.id);
  const next=available.find(lesson=>lesson.state==='current')||null;
  return {lessons,available,completed,review,next,mastered:scores.filter(lesson=>lesson.best_score>=80).length,
    progress:available.length?Math.round(completed.length/available.length*100):0};
}

function studioSearch(lessons,query,filter){
  const term=String(query||'').trim().toLocaleLowerCase();
  return lessons.filter(l=>(!term||[l.title,l.unitTitle].some(v=>String(v||'').toLocaleLowerCase().includes(term)))&&
    (filter==='all'||filter==='review'&&l.state==='completed'&&Number.isFinite(l.best_score)&&l.best_score<80||l.state===filter));
}

function studioButton(l,label='Continue',className='button'){
  return l&&Number.isInteger(l.id)&&l.id>0&&l.has_content!==false&&l.state!=='locked'
    ? '<button type="button" class="'+className+'" onclick="studioRead('+l.id+')">'+escapeHtml(label)+'</button>':'';
}
function studioRead(id){
  const lesson=learningPlan(S.path).available.find(l=>l.id===id);
  if(!lesson||lesson.state==='locked'||S.status?.status!=='ready')return;
  S.view='Learn';S.unit=lesson.unitIndex;
  return openVideo(id);
}
function studioVideo(id){
  const lesson=learningPlan(S.path).available.find(l=>l.id===id);
  if(!lesson||lesson.state==='locked'||S.status?.status!=='ready')return;
  S.view='Learn';S.unit=lesson.unitIndex;
  openVideo(id);
}
function studioLessonList(){
  const plan=learningPlan(S.path),query=S.studioQuery||'',filter=S.studioFilter||'all';
  const source=query.trim()||filter!=='all'?plan.lessons:plan.lessons.filter(l=>l.unitIndex===S.unit);
  const lessons=studioSearch(source,query,filter);
  return '<p class="studio-result-count" role="status">'+lessons.length+' lesson'+(lessons.length===1?'':'s')+'</p>'+
    (lessons.length?lessons.map(l=>{
      const locked=l.state==='locked'||l.has_content===false;
      const status=l.has_content===false?'Not yet available':l.state==='completed'?'Completed':l.state==='current'?'Up next':'Locked';
      const score=l.state==='completed'&&Number.isFinite(l.best_score)?' · Best '+l.best_score+'%':'';
      const action=locked?'':studioButton(l,l.state==='completed'?'Review':'Start','button studio-start')+
        '<button type="button" class="studio-video" onclick="studioVideo('+l.id+')" aria-label="Video: '+escapeHtml(l.title)+'">'+icon('book',16)+' Video</button>';
      return '<article class="studio-lesson '+(locked?'studio-locked':l.state==='current'?'studio-current':'')+'">'+
        '<span aria-hidden="true" class="studio-lesson-icon">'+icon(l.state==='completed'?'check':locked?'lock':'book',21)+'</span>'+
        '<div class="studio-lesson-main"><h3>'+escapeHtml(l.title)+'</h3><span class="studio-status">'+escapeHtml(status+score)+'</span></div>'+
        '<div class="studio-lesson-actions">'+action+'</div></article>';
    }).join(''):'<div class="studio-empty"><h3>No lessons found</h3><p>Try a different search or filter.</p></div>');
}
function studioFilterChanged(value){
  if(!['all','current','completed','locked','review'].includes(value))return;
  S.studioFilter=value;
  const list=document.getElementById('studio-lesson-list');if(list)list.innerHTML=studioLessonList();
}
function studioSearchChanged(value){
  S.studioQuery=String(value||'').slice(0,100);
  const list=document.getElementById('studio-lesson-list');if(list)list.innerHTML=studioLessonList();
}
function studioChooseUnit(index){
  if(!Number.isInteger(index)||!S.path[index])return;
  S.unit=index;S.studioQuery='';S.studioFilter='all';S.error='';learningStudio();
  document.getElementById('studio-unit-'+index)?.focus();
}
function studioReviewCard(plan){
  if(!plan.review.length)return '<section class="studio-side-card"><h2>Review priorities</h2><p>'+ (plan.completed.length?'No completed lessons are below the 80% review target. Revisit any lesson to keep the concepts fresh.':'Complete a lesson to see score-based review recommendations here.')+'</p><button class="studio-link" onclick="navigate(\'Practice\')">Explore practice exercises '+icon('arrow',16)+'</button></section>';
  return '<section class="studio-side-card"><h2>Review priorities</h2><p>Practice completed lessons with lower best scores. 80% is a review target, not a new passing requirement.</p>'+
    plan.review.slice(0,3).map(l=>'<div class="studio-review"><div><strong>'+escapeHtml(l.title)+'</strong><span>Best score '+l.best_score+'%</span></div>'+studioButton(l,'Review','studio-link')+'</div>').join('')+'</section>';
}
function learningStudio(){
  const plan=learningPlan(S.path);
  if(!plan.lessons.length)return frame('<section class="panel"><h1>Your course is not available yet</h1><p>Retry loading the course or check that the original lesson files are installed.</p><button class="button" onclick="load()">Retry</button></section>');
  S.unit=Number.isInteger(S.unit)&&S.path[S.unit]?S.unit:0;
  const unit=S.path[S.unit],selected=plan.lessons.filter(l=>l.unitIndex===S.unit),completed=selected.filter(l=>l.state==='completed').length;
  const next=plan.next;
  const hero='<section class="studio-hero"><div class="studio-hero-copy"><p class="studio-kicker">'+(isAdult()?'Adult financial literacy':'Money skills course')+'</p><h1>'+ (next?'Build your money skills.':plan.completed.length===plan.available.length&&plan.available.length?'Your course is complete.':'Keep learning at your pace.')+'</h1><p>'+(next?'Continue with '+escapeHtml(next.title)+'.': 'Explore your course, revisit completed lessons, and practice with fictional examples.')+'</p><div class="studio-buttons">'+
    (next?studioButton(next,'Continue lesson')+'<button class="studio-secondary" onclick="studioVideo('+next.id+')">Watch video</button>':'<button class="button" onclick="navigate(\'Practice\')">Go to practice</button>')+'</div></div>'+
    '<div class="studio-progress"><div class="studio-ring" style="--course-progress:'+plan.progress+'%" role="img" aria-label="'+plan.progress+'% of available lessons complete"><div><strong>'+plan.progress+'%</strong><span>complete</span></div></div><span>'+plan.completed.length+' of '+plan.available.length+' available lessons</span></div></section>';
  const metrics='<div class="studio-metrics" aria-label="Course progress"><div><span>Lessons completed</span><strong>'+plan.completed.length+'<small> / '+plan.available.length+'</small></strong></div><div><span>Best score ≥ 80%</span><strong>'+plan.mastered+'</strong></div><div><span>Suggested reviews</span><strong>'+plan.review.length+'</strong></div></div>';
  const units='<div class="studio-units" role="group" aria-label="Course units">'+S.path.map((u,index)=>'<button id="studio-unit-'+index+'" type="button" aria-pressed="'+(S.unit===index)+'" class="studio-unit" onclick="studioChooseUnit('+index+')"><span>Unit '+escapeHtml(u.number)+'</span><strong>'+escapeHtml(u.title)+'</strong></button>').join('')+'</div>';
  const filters=[['all','Selected unit'],['current','Up next'],['completed','Completed'],['review','Review priorities'],['locked','Locked']].map(([v,t])=>'<option value="'+v+'" '+((S.studioFilter||'all')===v?'selected':'')+'>'+t+'</option>').join('');
  frame('<div class="learning-studio">'+hero+metrics+'<div class="studio-grid"><section class="studio-course"><div class="studio-heading"><div><h2>Course library</h2><p>Choose a unit or find any lesson.</p></div></div>'+units+'<div class="studio-unit-heading"><div><h3>'+escapeHtml(unit.title)+'</h3><p>'+completed+' of '+selected.length+' lessons completed</p></div></div><div class="studio-filters"><label><span>Search lessons</span><input type="search" id="studio-search" maxlength="100" placeholder="Search all lessons" value="'+escapeHtml(S.studioQuery||'')+'" oninput="studioSearchChanged(this.value)"></label><label><span>Show</span><select onchange="studioFilterChanged(this.value)">'+filters+'</select></label></div><div id="studio-lesson-list">'+studioLessonList()+'</div></section><aside class="studio-sidebar">'+studioReviewCard(plan)+
    '<section class="studio-side-card"><h2>Learning insights</h2><p>See your progress by unit and identify the next useful review.</p><button class="button full" onclick="navigate(\'Insights\')">View insights</button></section><section class="studio-side-card studio-practice-promo"><h2>Practice studio</h2><p>Work through everyday money decisions with fictional examples and immediate explanations.</p><button class="button full" onclick="navigate(\'Practice\')">Start practicing</button></section>'+
    '<section class="studio-side-card"><h2>Meet Finny</h2><p>Get help understanding financial concepts. Local AI can make mistakes; the course material remains your reference.</p><button class="studio-link" onclick="navigate(\'Finny\')">Open tutor '+icon('arrow',16)+'</button></section>'+
    (!isAdult()?'<section class="studio-side-card"><h2>Daily goal</h2><p>'+Math.min(typeof dailyXp==='function'?dailyXp():0,30)+' of 30 XP earned on this browser today.</p><progress class="studio-native-progress" max="30" value="'+Math.min(typeof dailyXp==='function'?dailyXp():0,30)+'"></progress></section><section class="studio-side-card" id="daily-challenge-card"><h2>Daily challenge</h2><p>Loading daily challenge…</p></section>':'')+'</aside></div></div>');
}

/* Targeted feedback from this attempt only; does not award progress or alter scoring. */
function missedQuestionReview(content,feedback){
  const questions=Array.isArray(content?.questions)?content.questions:[];
  const missed=questions.filter(q=>feedback?.[q.id]?.correct===false);
  if(!missed.length)return '';
  return '<section class="focused-review"><h2>Focus your review</h2><p>'+missed.length+' question'+(missed.length===1?' needs':'s need')+' another look. Review the explanation before attempting the full assessment again.</p>'+
    missed.map(q=>'<details><summary>'+escapeHtml(q.prompt)+'</summary><p>'+escapeHtml(feedback[q.id].explanation||'Revisit the written lesson and worked example.')+'</p></details>').join('')+'</section>';
}
