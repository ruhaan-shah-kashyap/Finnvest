/* 4.1 Beta readiness: voluntary, session-only, structured manual testing. */
'use strict';
const BETA_RELEASE='4.1.0';
const BETA_SCHEMA=1;
const BETA_LABELS={
  unspecified:'Not specified',desktop:'Desktop / laptop',tablet:'Tablet',phone:'Phone',
  pass:'Passed',fail:'Problem observed',blocked:'Could not test','not-applicable':'Not applicable',
  navigation:'Navigation',layout:'Layout / accessibility',content:'Missing or unclear content','incorrect-feedback':'Incorrect feedback',slow:'Slow response',error:'Error or crash','unavailable-dependency':'Unavailable dependency','privacy-concern':'Privacy concern',other:'Other',
  'blocks-task':'Prevents completing the task','degrades-experience':'Task possible, experience affected',cosmetic:'Cosmetic only',
  once:'Observed once',repeated:'Observed repeatedly','not-checked':'Not checked'
};
function betaReady(){return academyReady()&&S.view==='Testing'}
function betaState(){
  if(!academyReady())return null;
  const session=academySession();
  if(!session.beta)session.beta={selected:BETA_CATALOG.scenarios[0].id,device:'unspecified',results:Object.create(null),message:''};
  return session.beta;
}
function betaScenario(id){return BETA_CATALOG.scenarios.find(item=>item.id===id)}
function betaNormalize(id,outcome,issue,impact,frequency){
  if(!betaScenario(id)||!BETA_CATALOG.outcomes.includes(outcome))return null;
  if(outcome==='pass'||outcome==='not-applicable')return {id,outcome,issue:null,impact:null,frequency:null};
  if(!BETA_CATALOG.issues.includes(issue)||!BETA_CATALOG.impacts.includes(impact)||!BETA_CATALOG.frequency.includes(frequency))return null;
  return {id,outcome,issue,impact,frequency};
}
function betaRecord(id,outcome,issue,impact,frequency){
  if(!betaReady())return false;
  const state=betaState(),row=betaNormalize(id,outcome,issue,impact,frequency);
  if(!row||state.selected!==id)return false;
  state.results[id]=row;
  state.message=BETA_LABELS[outcome]+' recorded for '+betaScenario(id).title+'.';
  return true;
}
function betaReport(){
  if(!betaReady())return null;
  const state=betaState();
  return {schema:BETA_SCHEMA,release:BETA_RELEASE,device:BETA_CATALOG.devices.includes(state.device)?state.device:'unspecified',
    results:BETA_CATALOG.scenarios.map(s=>state.results[s.id]?.id===s.id?state.results[s.id]:null).filter(Boolean).map(r=>betaNormalize(r.id,r.outcome,r.issue,r.impact,r.frequency)).filter(Boolean)};
}
function betaCounts(state){
  const counts={recorded:0,pass:0,fail:0,blocked:0,'not-applicable':0,total:BETA_CATALOG.scenarios.length};
  for(const scenario of BETA_CATALOG.scenarios){
    const r=state.results[scenario.id];
    if(r?.id===scenario.id&&betaNormalize(r.id,r.outcome,r.issue,r.impact,r.frequency)){counts.recorded++;counts[r.outcome]++}
  }
  return counts;
}
function betaOptions(values,selected,placeholder){
  return (placeholder?'<option value="">'+escapeHtml(placeholder)+'</option>':'')+values.map(v=>'<option value="'+escapeHtml(v)+'" '+(v===selected?'selected':'')+'>'+escapeHtml(BETA_LABELS[v])+'</option>').join('');
}
function betaFocus(id){document.getElementById(id)?.focus()}
function betaChoose(id){if(!betaReady()||!betaScenario(id))return;const state=betaState();state.selected=id;state.message='';betaLabPage();betaFocus('beta-task-heading')}
function betaDevice(value){if(!betaReady()||!BETA_CATALOG.devices.includes(value))return;betaState().device=value;betaLabPage();betaFocus('beta-device')}
function betaNext(){
  if(!betaReady())return;
  const state=betaState(),items=BETA_CATALOG.scenarios,index=items.findIndex(x=>x.id===state.selected);
  const next=[...items.slice(index+1),...items.slice(0,index)].find(x=>!state.results[x.id]);
  if(next)betaChoose(next.id);else{state.message=state.results[state.selected]?'All listed scenarios have a recorded result. Review the report before exporting.':'This scenario is still untested. Record your observation before exporting.';betaLabPage();betaFocus('beta-status')}
}
function betaSetIssueVisibility(){
  const outcome=document.getElementById('beta-outcome')?.value,field=document.getElementById('beta-issue-fields');
  if(!field)return;
  const show=outcome==='fail'||outcome==='blocked';field.hidden=!show;
  for(const input of field.querySelectorAll('select')){input.disabled=!show;input.required=show}
}
function betaSubmit(event){
  event.preventDefault();if(!betaReady())return;
  const form=new FormData(event.target);
  if(!betaRecord(betaState().selected,form.get('outcome'),form.get('issue'),form.get('impact'),form.get('frequency'))){
    betaState().message='Choose a result and, when needed, the issue, impact and frequency.';
  }
  betaLabPage();betaFocus('beta-status')
}
function betaRemove(){if(!betaReady())return;const state=betaState();delete state.results[state.selected];state.message='Result removed.';betaLabPage();betaFocus('beta-status')}
function betaReset(){
  if(!betaReady()||!confirm('Clear all test results in this tab? Export first if you want to keep them.'))return;
  const state=betaState();state.results=Object.create(null);state.device='unspecified';state.message='Session results cleared.';state.selected=BETA_CATALOG.scenarios[0].id;betaLabPage();betaFocus('beta-status')
}
function betaOpenTask(){if(!betaReady())return;const scenario=betaScenario(betaState().selected);if(scenario?.view!=='Testing')navigate(scenario.view)}
function betaDownload(){
  const report=betaReport();if(!report||!report.results.length)return;
  const data=JSON.stringify(report,null,2)+'\n';
  // Deliberate local save only. No telemetry, upload or background HTTP request.
  try{
    const blob=new Blob([data],{type:'application/json'}),url=URL.createObjectURL(blob),link=document.createElement('a');
    link.href=url;link.download='finnvest-beta-4.1.0.json';
    document.body.appendChild(link);
    try{link.click()}finally{link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)}
    betaState().message='Report prepared for local download. Share it only with your supervising tester if you want to.';
  }catch(_){betaState().message='Download unavailable. Open Report preview to inspect the structured results.'}
  betaLabPage();betaFocus('beta-status')
}
function betaLabPage(){
  if(!betaReady())return;
  const state=betaState(),scenario=betaScenario(state.selected)||BETA_CATALOG.scenarios[0],counts=betaCounts(state),prior=state.results[scenario.id],report=betaReport();
  const issueVisible=prior?.outcome==='fail'||prior?.outcome==='blocked';
  const areas=[...new Set(BETA_CATALOG.scenarios.map(s=>s.area))];
  const list=areas.map(area=>'<div class="beta-area"><h3>'+escapeHtml(area)+'</h3>'+BETA_CATALOG.scenarios.filter(s=>s.area===area).map(s=>'<button type="button" class="beta-task '+(scenario.id===s.id?'beta-active':'')+'" aria-current="'+(scenario.id===s.id?'step':'false')+'" onclick="betaChoose('+htmlJsString(s.id)+')"><span>'+escapeHtml(s.title)+'</span><small class="beta-result beta-result-'+(state.results[s.id]?.outcome||'pending')+'">'+escapeHtml(state.results[s.id]?BETA_LABELS[state.results[s.id].outcome]:'Not tested')+'</small></button>').join('')+'</div>').join('');
  frame('<div class="learning-studio academy-page beta-page"><header class="academy-header"><div><p class="studio-kicker">Internal test release · '+BETA_RELEASE+'</p><h1>Testing lab</h1><p>Run the checklist on a disposable, approved test account with fictional data. Record what you actually observe.</p></div><button class="studio-secondary" onclick="betaReset()">Clear session</button></header>'+
    '<section class="studio-side-card beta-summary"><div><h2>Testing progress</h2><p>'+counts.recorded+' of '+counts.total+' scenarios recorded · '+counts.pass+' passed · '+counts.fail+' problems · '+counts.blocked+' blocked · '+counts['not-applicable']+' not applicable</p><progress aria-label="Recorded test scenarios" max="'+counts.total+'" value="'+counts.recorded+'"></progress></div><label for="beta-device">Test device<select class="field" id="beta-device" onchange="betaDevice(this.value)">'+betaOptions(BETA_CATALOG.devices,state.device)+'</select></label></section>'+
    '<div class="beta-layout"><aside class="studio-side-card beta-checklist" aria-label="Testing checklist"><h2>Checklist</h2>'+list+'</aside><section class="studio-side-card beta-detail"><p class="studio-kicker">'+escapeHtml(scenario.area)+'</p><h2 tabindex="-1" id="beta-task-heading">'+escapeHtml(scenario.title)+'</h2><ol>'+scenario.steps.map(step=>'<li>'+escapeHtml(step)+'</li>').join('')+'</ol><div class="beta-expected"><strong>Expected result</strong><p>'+escapeHtml(scenario.expected)+'</p></div>'+
    (scenario.view==='Testing'?'':'<button class="studio-secondary" onclick="betaOpenTask()">Open '+escapeHtml(scenario.view)+'</button><p>Return to Testing to record your observation.</p>')+
    '<form class="beta-form" onsubmit="betaSubmit(event)"><label for="beta-outcome">Observed result<select class="field" id="beta-outcome" name="outcome" required onchange="betaSetIssueVisibility()">'+betaOptions(BETA_CATALOG.outcomes,prior?.outcome,'Choose a result')+'</select></label><fieldset id="beta-issue-fields" '+(issueVisible?'':'hidden')+'><legend>Describe the issue using categories only</legend>'+
    [['issue','Issue type',BETA_CATALOG.issues],['impact','Impact',BETA_CATALOG.impacts],['frequency','Frequency',BETA_CATALOG.frequency]].map(([key,label,values])=>'<label for="beta-'+key+'">'+label+'<select class="field" id="beta-'+key+'" name="'+key+'" '+(issueVisible?'required':'disabled')+'>'+betaOptions(values,prior?.[key],'Choose '+label.toLowerCase())+'</select></label>').join('')+'</fieldset><div class="studio-buttons"><button class="button" type="submit">Record result</button><button class="studio-secondary" type="button" onclick="betaNext()">Next untested</button>'+(prior?'<button class="studio-link" type="button" onclick="betaRemove()">Remove result</button>':'')+'</div></form><p id="beta-status" role="status" tabindex="-1">'+escapeHtml(state.message||'Results are observations, not automatic checks.')+'</p></section></div>'+
    '<section class="studio-side-card beta-export"><h2>Review and export</h2><p>Results stay in this tab until sign-out, reload or reset. Nothing is uploaded. The report includes selected categories only; no names, account IDs, free text, chat, financial records, or device identifiers. Manual results do not certify the product.</p><details><summary>Report preview</summary><pre>'+escapeHtml(JSON.stringify(report,null,2))+'</pre></details><button class="button" '+(counts.recorded?'':'disabled')+' onclick="betaDownload()">Save test report</button></section></div>');
}
