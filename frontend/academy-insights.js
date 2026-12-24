/* Finnvest 3.2: evidence-based course insights. No new data collection. */
'use strict';
function academyInsights(units){
  const plan=learningPlan(units);
  const rows=(Array.isArray(units)?units:[]).map((unit,i)=>{
    const lessons=plan.lessons.filter(l=>l.unitIndex===i);
    const available=lessons.filter(l=>l.has_content!==false);
    const done=available.filter(l=>l.state==='completed');
    const scores=done.filter(l=>Number.isFinite(l.best_score)&&l.best_score>=0&&l.best_score<=100);
    return {title:String(unit.title||'Unit '+(i+1)),number:i+1,total:lessons.length,available:available.length,completed:done.length,
      missing:lessons.length-available.length,percent:available.length?Math.round(done.length*100/available.length):null,
      scored:scores.length,average:scores.length?Math.round(scores.reduce((sum,l)=>sum+l.best_score,0)/scores.length):null};
  });
  const scored=plan.completed.filter(l=>Number.isFinite(l.best_score)&&l.best_score>=0&&l.best_score<=100);
  return {rows,total:plan.lessons.length,available:plan.available.length,completed:plan.completed.length,
    missing:plan.lessons.length-plan.available.length,progress:plan.available.length?plan.progress:null,
    scored:scored.length,average:scored.length?Math.round(scored.reduce((sum,l)=>sum+l.best_score,0)/scored.length):null,
    review:plan.review.slice(0,5),reviewCount:plan.review.length,next:plan.next,mastered:plan.mastered};
}
function academyPercent(value){return Number.isFinite(value)?value+'%':'—'}
function academyMetric(label,value,detail){return '<article class="academy-metric"><span>'+escapeHtml(label)+'</span><strong>'+escapeHtml(value)+'</strong><small>'+escapeHtml(detail)+'</small></article>'}
function academyReady(){return !!S.token&&S.status?.status==='ready'&&S.status.can_access_app===true}
function academySession(){
  if(!S.token)return null;
  if(!S.academySession||S.academySession.owner!==S.token)S.academySession={owner:S.token,practice:Object.create(null)};
  return S.academySession;
}
function academyInsightsPage(){
  if(!academyReady())return;
  const data=academyInsights(S.path);
  const progress=data.rows.map(row=>'<article class="academy-unit"><div class="academy-unit-title"><h3>'+escapeHtml(row.title)+'</h3><strong>'+academyPercent(row.percent)+'</strong></div><progress aria-label="'+escapeHtml(row.title+' completion')+'" max="'+Math.max(1,row.available)+'" value="'+row.completed+'"></progress><div class="academy-unit-meta"><span>'+row.completed+' / '+row.available+' available lessons</span><span>'+ (row.average===null?'No scored completions':row.average+'% average best score')+'</span></div>'+(row.missing?'<p>'+row.missing+' lesson'+(row.missing===1?' is':'s are')+' missing source material.</p>':'')+'</article>').join('');
  const review=data.review.length?data.review.map(l=>'<div class="academy-review"><div><strong>'+escapeHtml(l.title)+'</strong><p>'+l.best_score+'% best score · review target 80%</p></div>'+studioButton(l,'Review','studio-link')+'</div>').join(''):'<p>No score-based review priorities yet. Revisit any available completed lesson or continue learning.</p>';
  const practice=typeof academyPracticeSummary==='function'?academyPracticeSummary():'';
  frame('<div class="learning-studio academy-page"><header class="academy-header"><div><p class="studio-kicker">Learning progress</p><h1>Your learning insights</h1><p>Understand what you have completed, what still needs practice, and what is available next.</p></div><button class="studio-secondary academy-print" onclick="printAcademyPage()">Print progress summary</button></header>'+
    '<section class="academy-metrics" aria-label="Learning totals">'+academyMetric('Available lessons',data.available,'of '+data.total+' course slots')+academyMetric('Completed',data.completed,academyPercent(data.progress)+' of available')+academyMetric('Average best score',academyPercent(data.average),data.scored+' scored lessons')+academyMetric('Review priorities',data.reviewCount,'Best score below 80%')+'</section>'+
    (data.missing?'<div class="academy-callout" role="status"><strong>Some original lesson materials are unavailable.</strong> '+data.missing+' course slots are missing content. Completion percentages exclude these slots; new progress may be blocked until the original materials are restored.</div>':'')+
    '<div class="academy-columns"><section class="studio-side-card"><h2>Progress by unit</h2><p>Includes completed lessons with installed materials. Scores are best assessment scores, not a standardized proficiency test.</p><div class="academy-unit-list">'+(progress||'<p>No course units available.</p>')+'</div></section><aside class="academy-side"><section class="studio-side-card"><h2>Next step</h2>'+(data.next?'<h3>'+escapeHtml(data.next.title)+'</h3>'+studioButton(data.next,'Continue learning'):'<p>No next lesson is available. Try practice or revisit a completed lesson.</p><button class="button" onclick="navigate(\'Practice\')">Explore practice</button>')+'</section><section class="studio-side-card"><h2>Review priorities</h2>'+review+'</section></aside></div>'+practice+'<p class="academy-footnote">This summary contains course results only; it excludes usernames, financial entries and chat transcripts. It is not a certificate or professional qualification.</p></div>');
}
function printAcademyPage(){
  if(academyReady()&&['Insights','Classroom'].includes(S.view)&&typeof window.print==='function')window.print();
}
