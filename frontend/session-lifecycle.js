/* Session startup and failure recovery. Learning does not depend on simulation data. */
'use strict';
const knownAuthStates=new Set(['needs_audience','needs_consent','pending_guardian','ready']);

function invalidateLessonLoad(){
  S.lessonLoadSeq=(S.lessonLoadSeq||0)+1;
  S.answering=false;S.completing=false;S.activeAssessmentRef=null;
}
// A request belongs to the signed-in account and the exact navigation epoch.
function viewRequest(view){
  const token=S.token,seq=S.lessonLoadSeq;
  return ()=>S.token===token&&S.lessonLoadSeq===seq&&S.view===view&&S.status?.status==='ready'&&S.status.can_access_app===true&&!S.lesson&&!S.videoLesson&&!S.adultWorkbook;
}
function startupScreen(){
  root.innerHTML=`<main class="auth-page"><section class="panel signup-card" aria-labelledby="startup-title"><div class="brand"><span class="brandmark">F</span>finnvest.</div><h1 id="startup-title">${S.startupError?'Could not connect':'Loading your course'}</h1><p role="${S.startupError?'alert':'status'}">${S.startupError?escapeHtml(S.startupError):'Checking your account and learning progress…'}</p><button type="button" class="button full" onclick="load()" ${S.startupBusy?'disabled':''}>Try again</button><button type="button" class="tinybtn" onclick="logout()">Sign out</button></section></main>`;
}
function currentLoad(token,seq){return S.token===token&&S.loadSeq===seq;}
function validateReadyData(profile,path){
  const invalid=()=>{throw Error('The server returned incomplete or inconsistent learning data. Try again.')};
  if(!profile||typeof profile!=='object'||!Number.isSafeInteger(profile.id)||profile.id<=0||!Array.isArray(path)||path.length>100)invalid();
  const seen=new Set(),unitNumbers=new Set();
  for(const unit of path){
    if(!unit||!Number.isSafeInteger(unit.number)||unit.number<=0||unitNumbers.has(unit.number)||!Array.isArray(unit.lessons)||unit.lessons.length>100)invalid();
    unitNumbers.add(unit.number);
    for(const lesson of unit.lessons){
      if(!lesson||!Number.isSafeInteger(lesson.id)||lesson.id<=0||seen.has(lesson.id)||!['locked','current','completed'].includes(lesson.state))invalid();
      if(lesson.has_content!==undefined&&typeof lesson.has_content!=='boolean')invalid();
      if(lesson.has_content===false&&lesson.state!=='locked')invalid();
      if(lesson.best_score!=null&&(!Number.isFinite(lesson.best_score)||lesson.best_score<0||lesson.best_score>100))invalid();
      seen.add(lesson.id);
    }
  }
  return true;
}
function ensureOptionalSimulation(){
  if(S.status?.status!=='ready'||S.status.can_access_app!==true||!S.token||S.sim||S.simLoading)return;
  return loadOptionalSimulation(S.token,S.loadSeq);
}
function retryOptionalSimulation(){
  if(S.simLoading)return;
  const pending=ensureOptionalSimulation();
  if(S.view==='Simulation')simulation();
  return pending;
}
async function loadOptionalSimulation(token,seq){
  S.simLoading=true;S.simError='';
  try{
    const [sim,stocks]=await Promise.all([api('/sim/state'),api('/sim/stocks')]);
    if(!currentLoad(token,seq))return;
    if(!sim||typeof sim!=='object'||!Array.isArray(stocks))throw Error('The simulation response was incomplete.');
    S.sim=sim;S.stocks=stocks;
    if(!S.selectedStock||!stocks.some(x=>x.symbol===S.selectedStock))S.selectedStock=stocks[0]?.symbol||null;
    recordNetWorth();
  }catch(error){
    if(!currentLoad(token,seq))return;
    S.simError=error.message||'Simulation unavailable.';
  }finally{
    if(currentLoad(token,seq)){
      S.simLoading=false;
      if(S.view==='Simulation'&&!S.lesson&&!S.videoLesson&&S.status?.status==='ready')simulation();
    }
  }
}
async function load(){
  const seq=S.loadSeq=(S.loadSeq||0)+1,token=S.token;
  if(!token){
    S.status=null;S.academySession=null;S.practiceCase=null;S.startupBusy=false;S.startupError='';
    return auth(new URLSearchParams(location.search).get('mode')==='login'?'login':'register');
  }
  S.startupBusy=true;S.startupError='';
  // Keep the current ready view during a refresh; display a startup screen for first load.
  if(S.status?.status!=='ready'||!S.profile)startupScreen();
  try{
    const status=await api('/auth/status');
    if(!currentLoad(token,seq))return;
    if(!status||!knownAuthStates.has(status.status))throw Error('Could not verify account status. Please try again.');
    if(status.status==='ready'&&status.can_access_app!==true)throw Error('Could not verify account access. Please try again.');
    S.status=status;applyAudience();
    if(status.status!=='ready'){
      S.startupBusy=false;S.profile=null;S.academySession=null;S.practiceCase=null;S.path=[];S.sim=null;S.stocks=[];S.simLoading=false;
      invalidateLessonLoad();S.lesson=null;S.videoLesson=null;S.adultWorkbook=null;
      return render();
    }
    const [profile,path]=await Promise.all([api('/profile/me'),api('/lessons/path')]);
    if(!currentLoad(token,seq))return;
    validateReadyData(profile,path);
    S.profile=profile;S.path=path;S.error='';S.startupBusy=false;
    // Simulation is optional to the educational course.
    S.sim=null;S.stocks=[];S.simLoading=false;S.simError='';
    if(!S.videoLesson&&new URLSearchParams(location.search).has('video')){
      const id=Number(new URLSearchParams(location.search).get('video'));
      if(Number.isInteger(id)&&id>=1&&path.some(unit=>unit.lessons.some(l=>l.id===id&&l.state!=='locked')))S.videoLesson=id;
    }
    S.unit=clamp(S.unit,0,Math.max(0,path.length-1));
    const firstPending=path.findIndex(unit=>unit.lessons.some(l=>l.state==='current'));
    if(firstPending>=0&&S.unit===0&&path[0]?.progress===path[0]?.lessons.length)S.unit=firstPending;
    // Defer optional virtual-account requests until the learner opens that screen.
    if(S.view==='Simulation')void ensureOptionalSimulation();
    render();
  }catch(error){
    if(!currentLoad(token,seq))return;
    S.startupBusy=false;
    if(error.status===401){
      S.token='';S.status=null;S.profile=null;S.academySession=null;S.practiceCase=null;S.path=[];S.sim=null;S.stocks=[];
      S.lesson=null;S.videoLesson=null;S.adultWorkbook=null;S.practiceCase=null;S.studioQuery='';S.studioFilter='all';S.assessmentRefs={};S.activeAssessmentRef=null;
      // Full page reload clears every module's in-memory state, including missing base scripts.
      try{sessionStorage.removeItem('finnovate_token');location.replace('/play?mode=login');}
      catch(_){S.error='Session expired. Sign in again.';auth('login');}
      return;
    }
    S.startupError=error.message||'Could not connect to Finnvest.';
    startupScreen();
  }
}
