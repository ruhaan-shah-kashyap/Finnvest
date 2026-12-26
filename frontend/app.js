/* Finnvest Finny Fusion — three downloaded local models, no hosted AI APIs. */
'use strict';
const root=document.getElementById('root');
const S={token:sessionStorage.getItem('finnovate_token')||'',view:'Learn',unit:0,lesson:null,step:0,phase:'questions',answers:{},result:null,review:0,card:0,simtab:'All accounts',profile:null,path:[],sim:null,stocks:[],selectedStock:null,tradeSide:'buy',error:'',message:'',transactions:[],friends:[],leaderboard:[],requests:[],outgoing:[],badges:[],store:null,storeFilter:'all',videoLesson:null,videoManifest:null,videoBlobUrl:null,questionFeedback:{},answering:false};
S.finnyHistory=[]; S.finnyBusy=false;
S.lessonFinnyHistory=[];S.lessonFinnyBusy=false;S.lessonFinnyCount=0;S.lessonFinnyCheckins=[];S.lessonFinnyError='';
S.finnyCount=0;S.finnyCheckins=[];S.finnyLoaded=false;S.finnyError='';
S.status=null;S.onboarding=null;S.welcomeShown=false;
const TERMS_URL='https://docs.google.com/document/d/1s2TnVTVD7OBOxpGPuUl5UUu6-bCxtxIGVU--PEXmkg0/edit?usp=sharing';
let audioContext=null;
let soundEnabled=true;
try{soundEnabled=localStorage.getItem('finnvest_sounds')!=='off'}catch(_){}
function playSfx(kind='tap'){window.FinnySounds?.play(kind)}
function toggleSounds(){soundEnabled=!soundEnabled;try{localStorage.setItem('finnvest_sounds',soundEnabled?'on':'off')}catch(_){};updateSoundControl();if(soundEnabled)playSfx('correct')}
function updateSoundControl(){const b=document.getElementById('sound-control');if(b){b.textContent=soundEnabled?'🔊':'🔇';b.title=soundEnabled?'Mute sound effects':'Enable sound effects';b.setAttribute('aria-label',b.title);b.setAttribute('aria-pressed',String(soundEnabled))}}
function mascotAction(){
  if(!S.token){pushMascotMessage('Create an account to try 10 messages with Finny.');return}
  if(S.status?.status==='needs_audience')return audienceScreen();
  Finny.open('text');
}
function pushMascotMessage(text){const bubble=document.getElementById('mascot-speech');if(bubble)bubble.textContent=text}
document.addEventListener('click',e=>{const button=e.target.closest('button:not([disabled])');if(button?.matches('.nav,.tab,.unitbutton'))playSfx('navigate');else if(button?.matches('.store-filters button,.world-bill'))playSfx('select')});

const cardNames=['midnight','aurora','sunset','emerald'];
const cardImage=(design=1,kind='debit')=>'/app-ui/assets/card-'+(cardNames[clamp(Number(design)||1,1,4)-1])+'-'+(kind==='credit'?'credit':'debit')+'.svg';
const cardArt=(design=1,kind='debit',className='payment-card-art')=>`<img class="${className}" src="${cardImage(design,kind)}" alt="Finnvest ${escapeHtml(cardNames[clamp(Number(design)||1,1,4)-1])} ${kind} illustration; not a real payment card" loading="lazy">`;
const finnyImage=(className='finny-photo')=>`<img class="${className}" src="${finnyAsset()}" alt="${isAdult()?'Adult Finny, financial education coach':'Finny the friendly coin mascot'}">`;

const glyphs={
 book:'<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2Z"/><path d="M12 6v8"/>',
 chart:'<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/><path d="M3 3v18h18"/>',
 users:'<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
 award:'<circle cx="12" cy="8" r="6"/><path d="m8.21 13.89-1 8.11L12 19l4.79 3-1-8.11"/>',
 chat:'<path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8A8.5 8.5 0 0 1 12.5 20a8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8A8.5 8.5 0 0 1 8.7 3.9a8.38 8.38 0 0 1 3.8-.9H13a8.48 8.48 0 0 1 8 8v.5z"/>',
 user:'<circle cx="12" cy="8" r="4"/><path d="M5 21a7 7 0 0 1 14 0"/>',
 bag:'<path d="M5 8h14l1 13H4L5 8Z"/><path d="M9 9V6a3 3 0 0 1 6 0v3"/>',
 flame:'<path d="M12 22c4.5 0 7.5-3.5 7.5-8 0-5-4-8-5-9 .3 3.5-2 5-2 5 0-3-1.5-5-4-7C9 8 4.5 10 4.5 14c0 4.5 3 8 7.5 8Z"/>',
 coin:'<circle cx="12" cy="12" r="9"/><path d="M14.5 8.5c-.5-.7-1.6-1-2.7-1-1.9 0-3.3.8-3.3 2.2 0 3.3 7 1.4 7 5 0 1.5-1.5 2.7-3.7 2.7-1.3 0-2.4-.4-3.3-1.3M12 5v14"/>',
 bolt:'<path d="m13 2-9 12h7l-1 8 10-12h-7l0-8Z"/>',
 check:'<path d="m20 6-11 11-5-5"/>',
 lock:'<rect x="5" y="11" width="14" height="11" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
 trophy:'<path d="M8 21h8M12 17v4M7 4h10v7a5 5 0 0 1-10 0V4Z"/><path d="M7 6H4v2a4 4 0 0 0 4 4M17 6h3v2a4 4 0 0 1-4 4"/>',
 bank:'<path d="m3 9 9-6 9 6H3ZM4 21h16M6 11v7M11 11v7M16 11v7M2 21h20"/>',
 calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/>',
 refresh:'<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
 close:'<path d="M18 6 6 18M6 6l12 12"/>',
 shield:'<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
 sparkle:'<path d="m12 3 1.9 6.1L20 11l-6.1 1.9L12 19l-1.9-6.1L4 11l6.1-1.9L12 3Z"/>',
 gift:'<rect x="3" y="8" width="18" height="13" rx="1"/><path d="M12 8v13M3 12h18M12 8c-2 0-6-1-6-4 0-3 6-3 6 4ZM12 8c2 0 6-1 6-4 0-3-6-3-6 4Z"/>',
 wallet:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 9h18M16 15h4"/>',
 arrow:'<path d="M5 12h14m-6-6 6 6-6 6"/>',
 chartbar:'<path d="M3 3v18h18M7 17v-5M12 17V8M17 17v-9"/>',
 target:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
 settings:'<circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M4.9 4.9 7 7m10 10 2.1 2.1M19.1 4.9 17 7M7 17l-2.1 2.1"/>',
 crown:'<path d="m2 8 5 4 5-7 5 7 5-4-2 11H4L2 8Z"/>',
 info:'<circle cx="12" cy="12" r="10"/><path d="M12 11v6M12 7h.01"/>'
};
const icon=(name,size=16)=>`<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${glyphs[name]||glyphs.info}</svg>`;

function notice(){return `${S.error?`<div role="alert" class="notice error">${escapeHtml(S.error)}</div>`:''}${S.message?`<div role="status" class="notice">${escapeHtml(S.message)}</div>`:''}`}
function stats(){return `<span class="chip" title="Learning streak" aria-label="${S.profile?.streak||0} day learning streak">${icon('flame',14)} ${S.profile?.streak||0}</span><span class="chip" title="Experience points" aria-label="${whole(S.profile?.xp||0)} experience points">${icon('coin',14)} ${whole(S.profile?.xp||0)}</span><span class="chip" title="Learning level" aria-label="Level ${S.profile?.level||1}">${icon('bolt',14)} ${S.profile?.level||1}</span>`}
function frame(content){const nav=[['Learn','book'],['Practice','target'],['Insights','chartbar'],['Classroom','book'],['Simulation','chart'],['Tracker','wallet'],['Friends','users'],['Badges','award'],['Finny','chat'],['Profile','user'],['Store','bag']].filter(([n])=>!isAdult()||!['Store','Friends','Badges'].includes(n));root.innerHTML=`<div class="shell"><a class="studio-skip" href="#main-content">Skip to content</a><aside class="side"><div class="brand"><span class="brandmark">F</span><span>finnvest.</span></div><nav class="side-nav" aria-label="Main navigation">${nav.map(([n,g])=>`<button class="nav ${S.view===n?'active':''}" aria-label="${n}" ${S.view===n?'aria-current="page"':''} onclick="navigate(${htmlJsString(n)})">${icon(g,16)}<span>${n}</span>${n===S.view?'<i class="dot"></i>':''}</button>`).join('')}</nav><div class="sidefooter">Practice money only. Nothing here is real or financial advice.</div></aside><main class="main" id="main-content" tabindex="-1"><header class="top">${stats()}</header><div class="page">${notice()}${content}</div></main></div>`}
function consentScreen(){
  S.welcomeShown=false;
  root.innerHTML=`<div class="auth-page welcome-page"><div class="welcome-card panel">
    <div class="brand"><span class="brandmark">F</span><span>finnvest.</span></div>
    <div class="eyebrow">ACCOUNT SETUP</div><h1>Finish setting up your account</h1><button class="tinybtn" onclick="welcome()">← Back to welcome</button>
    <p class="welcome-intro">Finnvest teaches money skills with pretend money. It is for education only, not financial advice. The AI coach can make mistakes and runs on your device.</p>
    ${notice()}
    <form onsubmit="submitWelcome(event)">
      <label>Date of birth<input class="field" id="date-of-birth" name="date_of_birth" type="text" inputmode="numeric" autocomplete="bday" placeholder="MM/DD/YYYY" maxlength="10" oninput="welcomeAgeChanged()" required aria-describedby="birthday-help"></label>
      <p class="footnote" id="birthday-help">Type your birthday as MM/DD/YYYY—for example, 05/21/2010. Only your age category is saved.</p>
      <p class="footnote" id="birthday-status" role="status"></p>
      <div id="welcome-guardian" hidden class="guardian-hint"><strong>Please ask a parent or guardian to approve your account.</strong><label>Parent or guardian email<input class="field" id="guardian-email" name="guardian_email" type="email" autocomplete="off" placeholder="parent@example.com" disabled></label><p class="footnote">The two preview lessons stay open. Full lessons and unlimited Finny chat unlock after approval. You can try 10 Finny messages first.</p><p class="footnote" id="email-delivery-note"></p></div>
      <label class="welcome-check"><input type="checkbox" name="agree_terms" required><span>I have read and agree to the <a href="${TERMS_URL}" target="_blank" rel="noopener noreferrer">Terms of Use and Privacy Policy</a>.</span></label>
      <label class="welcome-check"><input type="checkbox" name="acknowledge_education" required><span>I understand Finnvest uses pretend money and is not financial advice.</span></label>
      <button class="button full" type="submit">${S.token?'Save and continue':'Continue'} ${icon('arrow',16)}</button>
    </form>
    ${!S.token?'<p class="muted welcome-signin">Already have an account? <a href="#" onclick="event.preventDefault();S.welcomeShown=true;auth(\'login\')">Sign in</a></p>':''}
    <p class="footnote">Finnvest never asks for your real bank login or real investment accounts. Finny conversations and response feedback are saved in your Finnvest account and can be cleared.</p>
  </div></div>`;
}
function pendingGuardian(){
  root.innerHTML=`<div class="auth-page"><section class="panel pending-card">
    ${finnyImage('pending-finny')}<div class="eyebrow">WAITING FOR GUARDIAN APPROVAL</div>
    <h1>One more step before you start</h1>
    <p>Your parent or guardian needs to approve your account to unlock full lessons and Finny chat. You can keep exploring the two previews and try 10 messages with Finny.</p>
    <p class="notice">${S.status?.guardian_email_sent?'An approval email was sent to your parent or guardian.':'Approval email has not been sent. Ask the Finnvest administrator to configure email delivery.'}</p>
    ${notice()}
    <div class="pending-actions"><button class="button" onclick="checkGuardianApproval()">Check for approval ${icon('refresh',16)}</button>
    <button class="button secondary" onclick="resendGuardian()">Resend approval email</button></div>
    <p class="footnote">If your guardian did not receive an email, check spam or ask the app administrator for help. Never share personal or banking details with Finny.</p>
    <button class="button secondary" onclick="welcome()">Explore preview lessons</button><button class="tinybtn" onclick="logout()">Sign out</button>
  </section></div>`;
}
async function checkGuardianApproval(){
  const token=S.token,seq=S.previewSeq;if(!token||S.guardianBusy===token)return;
  const current=()=>S.token===token&&S.previewSeq===seq;S.guardianBusy=token;
  try{const status=await api('/auth/status');if(!current())return;S.status=status;if(status.status==='ready'){playSfx('win');await load()}else pendingGuardian()}
  catch(err){if(current()){S.error=err.message;pendingGuardian()}}
  finally{if(S.guardianBusy===token)S.guardianBusy=null}
}
async function resendGuardian(){
  const token=S.token,seq=S.previewSeq;if(!token||S.guardianBusy===token)return;
  const current=()=>S.token===token&&S.previewSeq===seq;S.guardianBusy=token;
  try{const data=await api('/auth/guardian/resend','POST');if(!current())return;const status=await api('/auth/status');if(!current())return;S.message=data.message;S.error='';S.status=status;if(status.status==='ready')await load();else pendingGuardian()}
  catch(err){if(current()){S.error=err.message;pendingGuardian()}}
  finally{if(S.guardianBusy===token)S.guardianBusy=null}
}
function recordNetWorth(){if(!S.sim||!S.profile)return;const key='finnovate_values_'+S.profile.id;try{let rows=JSON.parse(localStorage.getItem(key)||'[]');rows=rows.filter(r=>r.day!==S.sim.day);rows.push({day:S.sim.day,value:S.sim.net_worth});rows.sort((a,b)=>a.day-b.day);localStorage.setItem(key,JSON.stringify(rows.slice(-90)))}catch(_){/* local chart history optional */}}
function netHistory(){try{return JSON.parse(localStorage.getItem('finnovate_values_'+S.profile.id)||'[]')}catch(_){return []}}
function dailyXp(){try{const key='finnovate_daily_'+S.profile.id;const date=new Date().toLocaleDateString('en-CA');let data=JSON.parse(localStorage.getItem(key)||'null');if(!data||data.date!==date||data.base>S.profile.xp){data={date,base:S.profile.xp};localStorage.setItem(key,JSON.stringify(data))}return Math.max(0,S.profile.xp-data.base)}catch(_){return 0}}
function navigate(v){if(S.status?.status!=='ready'||S.status.can_access_app!==true)return;invalidateLessonLoad();S.adultWorkbook=null;releaseLessonVideo();S.view=v;S.lesson=null;S.videoLesson=null;history.replaceState(null,'','/play');S.error='';S.message='';if(v==='Simulation')void ensureOptionalSimulation();render();document.getElementById('main-content')?.focus()}
function videoInfo(id){for(const unit of S.path){const lesson=unit.lessons.find(x=>x.id===Number(id));if(lesson)return {lesson,unit}}return null}
function openVideo(id){invalidateLessonLoad();releaseLessonVideo();S.videoLesson=Number(id);S.videoManifest=null;S.lesson=null;S.error='';history.pushState(null,'','/play?video='+S.videoLesson);render()}
function closeVideo(){invalidateLessonLoad();releaseLessonVideo();S.videoLesson=null;history.replaceState(null,'','/play');learn()}
function releaseLessonVideo(){
  if(S.videoController){S.videoController.abort();S.videoController=null}
  if(S.videoBlobUrl){URL.revokeObjectURL(S.videoBlobUrl);S.videoBlobUrl=null}
}
async function loadVideoAsset(id,url,type){
  const player=document.getElementById('lesson-video-element');if(!player)return;
  if(S.videoBlobUrl){player.src=S.videoBlobUrl;return}
  S.videoController?.abort();const controller=new AbortController();S.videoController=controller;
  try{
    if(url!==('/videos/media/'+id))throw Error('Unexpected lesson media route.');
    const response=await fetch(url,{headers:{Authorization:'Bearer '+S.token},cache:'no-store',redirect:'error',signal:controller.signal});
    if(!response.ok)throw Error(response.status===403?'Finish previous lessons first.':'Video could not be loaded ('+response.status+').');
    const blob=await response.blob();
    if(S.videoLesson!==id||controller.signal.aborted||document.getElementById('lesson-video-element')!==player)return;
    S.videoBlobUrl=URL.createObjectURL(blob);
    player.src=S.videoBlobUrl;player.load();
    const status=document.getElementById('video-status');if(status)status.textContent='Ready to watch';
  }catch(err){if(controller.signal.aborted||S.videoLesson!==id)return;const status=document.getElementById('video-status');if(status)status.textContent=err.message}finally{if(S.videoController===controller)S.videoController=null}
}
function lessonVideo(){
 const info=videoInfo(S.videoLesson);if(!info){S.videoLesson=null;return learn()}
 const l=info.lesson;
 // Check the server each time a video page is opened so newly installed files appear.
 if(S.videoManifest===null){
   S.videoManifest='loading';
   const openedLesson=S.videoLesson,seq=S.lessonLoadSeq,token=S.token;
   const current=()=>S.videoLesson===openedLesson&&S.lessonLoadSeq===seq&&S.token===token;
   api('/videos/manifest').then(data=>{if(current())S.videoManifest=data?.videos||{};}).catch(()=>{if(current())S.videoManifest={};}).finally(()=>{if(current())lessonVideo();});
 }
 const checking=S.videoManifest==='loading';
 const video=(!checking&&S.videoManifest)?S.videoManifest[String(S.videoLesson)]:null;
 const type=video?.filename?.toLowerCase().endsWith('.webm')?'video/webm':video?.filename?.toLowerCase().endsWith('.mov')?'video/quicktime':'video/mp4';
 const display=video?`<video id="lesson-video-element" class="lesson-video" controls preload="metadata" playsinline aria-label="Video for ${escapeHtml(l.title)}">Your browser cannot play this video. Try an MP4 (H.264) format.</video><div class="video-controls"><span>${icon('check',15)} Video installed</span><span id="video-status">Loading authorized video…</span></div>`:`<div class="video-backdrop"><div class="video-play-icon">${icon('book',35)}</div><div class="eyebrow">FINNVEST VIDEO SERIES</div><h1>${escapeHtml(l.title)}</h1><p>${checking?'Checking for this lesson video…':'This lesson video is not installed on this computer yet.'}</p><span class="tag">${checking?'LOOKING FOR VIDEO':'VIDEO PLACEHOLDER'}</span></div><div class="video-controls"><span>${icon('calendar',15)} ${checking?'Checking…':'Video not installed'}</span><span>00:00 / --:--</span></div>`;
 const description=video?'Watch the lesson video, then continue into the written lesson, practice, and quiz.':(isAdult()?'No matched adult video was supplied for this lesson. Continue to the written lesson if available.':'To add this video, use INSTALL-LESSON-VIDEOS-MAC.command in your Finnvest folder with the complete Google Drive ZIP. The written lesson and practice still work.');
 frame(`<div class="video-head"><button class="tinybtn" onclick="closeVideo()">← Back to lessons</button><span class="tag">LESSON ${l.order||S.videoLesson} · UNIT ${info.unit.number}</span></div><div class="video-layout"><section class="video-player panel">${display}</section><aside class="panel"><div class="eyebrow">LESSON VIDEO</div><h2>${escapeHtml(l.title)}</h2><p class="card-note">${description}</p><p class="card-note">Unit ${info.unit.number}: ${escapeHtml(info.unit.title)}</p><button class="button full" ${l.state==='locked'?'disabled':''} onclick="startVideoLesson(${htmlActionId(l.id)})">${l.state==='completed'?'Review written lesson':'Continue to written lesson'} ${icon('arrow',14)}</button>${l.state==='locked'?'<p class="footnote">Complete earlier lessons to unlock the written lesson.</p>':''}<button class="button secondary full" style="margin-top:10px" onclick="closeVideo()">Back to learning path</button></aside></div>`);
 document.querySelector('.video-layout')?.insertAdjacentHTML('afterend',finnyLessonHelp(l.title));
 if(video)loadVideoAsset(l.id,video.url,type);
}
async function startVideoLesson(id){
  invalidateLessonLoad();const seq=S.lessonLoadSeq,token=S.token;
  const current=()=>S.lessonLoadSeq===seq&&S.token===token&&S.view==='Learn';
  releaseLessonVideo();S.videoLesson=null;S.lesson=null;history.replaceState(null,'','/play');
  try{
    const lesson=await api('/lessons/'+id);
    if(!current())return;
    if(!lesson||!lesson.content||!Array.isArray(lesson.content.questions))throw Error('Lesson data is unavailable.');
    S.lesson=lesson;S.error='';S.message='';
    if(isAdult())return initAdultWorkbook(lesson);
    S.step=0;S.phase='teaching';S.card=0;S.answers={};S.questionFeedback={};S.answering=false;S.completing=false;S.result=null;S.review=0;
    S.lessonFinnyHistory=[];S.lessonFinnyBusy=false;S.lessonFinnyCount=0;S.lessonFinnyCheckins=[];S.lessonFinnyError='';
    quiz();void restoreLessonFinnyHistory(id);
  }catch(err){if(current()){S.error=err.message;render()}}
}

function render(){applyAudience();if(!S.token)return auth('register');if(S.startupError||!S.status)return startupScreen();if(S.status?.status==='needs_audience')return audienceScreen();if(S.adultWorkbook&&isAdult()&&(S.status.status==='ready'||S.adultWorkbook.preview))return adultWorkbook();if(S.status?.status==='pending_guardian')return pendingGuardian();if(S.status?.status==='needs_consent')return welcome();if(S.status?.status!=='ready'||S.status.can_access_app!==true||!S.profile)return startupScreen();if(S.videoLesson)return lessonVideo();if(S.lesson)return quiz();switch(S.view){case'Learn':return learn();case'Practice':return studioPractice();case'Insights':return academyInsightsPage();case'Classroom':return classroomPage();case'Testing':return betaLabPage();case'Simulation':return simulation();case'Tracker':return trackerV15();case'Profile':return profile();case'Badges':return badges();case'Friends':return friends();case'Finny':return coach();case'Store':return storePage();default:return learn()}}
function extractLearn(text){return (text||'').split('Planned interactive practice:')[0].replace(/^Learn:\s*/,'').trim()}
function extractPractice(text){return (text||'').split('Planned interactive practice:')[1]?.split('Note:')[0]?.trim()||'Explore the topic in the Simulation Lab.'}
function currentLesson(unit){return unit.lessons.find(l=>l.state==='current')||unit.lessons.find(l=>l.state==='completed')||unit.lessons[0]}
function lessonChecks(unit,lesson){const lookup={1:['Understand the main money concept','Learn key financial vocabulary','See a real-life example','Practice making a smart choice'],2:['Explore banking and payment tools','Spot common fees and risks','Compare different options','Try a banking scenario'],3:['Build healthy saving habits','Make a budget that works','Plan for unexpected expenses','Practice in the simulation'],4:['Understand earning and borrowing','See how credit and taxes work','Compare important money decisions','Explore realistic trade-offs'],5:['Protect yourself from scams','Understand investing and future planning','Consider risk and long-term goals','Practice safe decisions']};return lookup[unit.number]||lookup[1]}
function learn(){return learningStudio()}
function legacyLearn(){if(isAdult())return adultLearn();const units=S.path;if(!units.length)return frame('<section class="panel">No lesson units are available yet. Check server startup and seeded lesson files.</section>');const unit=units[S.unit]||units[0];const active=currentLesson(unit);const done=unit.lessons.filter(x=>x.state==='completed').length;const checks=lessonChecks(unit,active);const card=`<section class="aside-card"><div class="eyebrow">${icon('book',14)} &nbsp; LESSON INFORMATION</div><h3>${escapeHtml(active.title)}</h3><div class="row little"><span>${icon('calendar',14)} ~6 min</span><span>${icon('award',14)} Pass 1 of 3</span></div><ul class="checklist">${checks.map(t=>`<li>${icon('check',13)}<span>${escapeHtml(t)}</span></li>`).join('')}</ul><button class="button full" ${active.state==='locked'?'disabled':''} onclick="openLesson(${htmlActionId(active.id)})">${active.state==='completed'?'Review lesson':'Start lesson'}</button><button class="button secondary full" style="margin-top:9px" onclick="openVideo(${htmlActionId(active.id)})">${icon('book',14)} Watch lesson video</button></section>`;
const path=unit.lessons.map((l,i)=>{const kind=l.state;const isSelected=l.id===active.id;const symbol=i===9?'trophy':i===4?'gift':i===0?'bank':i%3===0?'target':'lock';return `<div class="path-entry ${kind}" aria-label="${escapeHtml(l.title)} ${kind}">${kind==='current'?'<span class="upnext">UP NEXT</span>':''}<button class="path-diamond" title="${escapeHtml(l.title)}" aria-label="${escapeHtml(l.title)}" ${kind==='locked'?'disabled':''} onclick="openLesson(${htmlActionId(l.id)})">${icon(kind==='completed'?'check':kind==='locked'?symbol:symbol,23)}</button><button class="path-name" ${kind==='locked'?'disabled':''} onclick="openLesson(${htmlActionId(l.id)})">${escapeHtml(l.title)}</button><button class="lesson-video-link" onclick="openVideo(${htmlActionId(l.id)})" aria-label="Video placeholder for ${escapeHtml(l.title)}">${icon('book',12)} Video</button>${isSelected?`<div class="path-popover"><strong>${escapeHtml(l.title)}</strong><span>Lesson ${i+1} of ${unit.lessons.length} · ~6 min</span><button class="button" ${kind==='locked'?'disabled':''} onclick="openLesson(${htmlActionId(l.id)})">${kind==='completed'?'Review lesson':'Start lesson'}</button><button class="video-alt" onclick="openVideo(${htmlActionId(l.id)})">Video preview</button></div>`:''}</div>`}).join('');
frame(`${FinnyQuests.lessonTrail(S.path)}<div class="learn-layout"><div class="learn-primary"><div class="unit-picker" role="group" aria-label="Choose a unit">${units.map((u,i)=>`<button class="unitbutton ${i===S.unit?'active':''}" onclick="chooseUnit(${i})">Unit ${u.number}</button>`).join('')}</div><div class="unit-head"><div class="eyebrow">UNIT ${unit.number}</div><span class="unit-counter">${done}/${unit.lessons.length}</span><h1>${escapeHtml(unit.title)}</h1><p>${escapeHtml(unit.description&&!unit.description.startsWith('Lessons from ')?unit.description:'Make your money work while you learn.')}</p><div class="progress"><div style="width:${done/unit.lessons.length*100}%"></div></div></div><div class="learning-path">${path}</div></div><div class="learning-aside">${card}<section class="aside-card"><div class="row between"><strong style="font-size:14px">Daily goal</strong><span class="aside-count">${Math.min(dailyXp(),30)}/30 XP</span></div><div class="progress" style="margin-top:12px"><div style="width:${clamp(dailyXp()/30*100,0,100)}%"></div></div><p class="goalcopy">XP earned on this browser today. Every lesson helps you build your skills.</p></section><section class="aside-card" id="daily-challenge-card"><span class="card-note">Loading daily challenge…</span></section><section class="aside-card"><div class="eyebrow">${icon('chart',14)} &nbsp; SIMULATION LAB</div><h3>Practice with virtual money</h3><p>Open an account, explore simulated stocks, take a loan, then skip ahead and see what happens.</p><button class="aside-link" onclick="navigate('Simulation')">Open the lab ${icon('arrow',14)}</button></section><section class="aside-card"><div class="eyebrow">${icon('sparkle',14)} &nbsp; AI COACH</div><div class="coach-mascot">${finnyImage('finny-aside')}</div><h3>Meet Finny</h3><p>Ask Finny about saving, budgeting, and the lessons. Finny runs on downloadable local models (optional).</p></section></div></div>`)}
function chooseUnit(i){S.unit=i;S.error='';learn()}
function openLesson(id){openVideo(id)}
function exitLesson(){invalidateLessonLoad();S.lesson=null;S.videoLesson=null;S.phase='questions';S.error='';render()}
function quiz(){if(!S.lesson)return learn();const l=S.lesson;const qs=l.content?.questions||[];let content='',footer='',progress=0,stepText='';
if(S.phase==='practice')return practiceScreen();
if(S.phase==='teaching'){const sections=l.content?.sections||[];const max=sections.length+2;stepText='LEARN '+(S.card+1)+'/'+max;progress=Math.round(100*(S.card+1)/(max+qs.length));if(S.card<sections.length){const sec=sections[S.card];content=`<div class="eyebrow">LESSON ${escapeHtml(l.global_order||'')} · LEARN ${S.card+1} OF ${sections.length}</div><h1>${escapeHtml(sec.heading)}</h1><div class="teaching-text">${escapeHtml(sec.body)}</div><div class="takeaway">${icon('check',19)}<div><strong>Key takeaway</strong><p>${escapeHtml(sec.takeaway)}</p></div></div>`}else if(S.card===sections.length){content=`<div class="eyebrow">WORKED EXAMPLE</div><h1>${escapeHtml(l.title)}</h1><div class="teaching-text">${escapeHtml(l.content?.example||l.content?.intro||'')}</div><div class="takeaway">${icon('sparkle',19)}<div><strong>Remember</strong><p>${escapeHtml(l.content?.summary||'Apply the idea to real-life situations.')}</p></div></div>`}else{content=`<div class="eyebrow">YOUR TURN</div><h1>Try the idea in a scenario</h1><div class="teaching-text">${escapeHtml(l.content?.practice||'Think about how you would use this lesson in the virtual simulation.')}</div><div class="takeaway">${icon('target',19)}<div><strong>Practice with feedback</strong><p>The first question applies this lesson to a situation. You can also explore these ideas in the Simulation Lab.</p></div></div>`}footer=`<div class="feedback"><h3>${S.card===max-1?'Ready to practice?':'Learn before you answer'}</h3><p>${max} learning screens and ${qs.length} questions cover this lesson.</p></div><button class="button" onclick="advanceCard()">${S.card===max-1?'Start interactive practice':'Next card'} ${icon('arrow',16)}</button>`}
else if(S.phase==='review'){const q=qs[S.review];const f=S.result.feedback[S.review]||{};stepText=(S.review+1)+'/'+qs.length;progress=100;content=`<div class="eyebrow">ANSWER REVIEW</div><h1>${escapeHtml(q.prompt)}</h1>${q.choices.map((c,i)=>`<div class="choice ${S.answers[q.id]===i?'selected':''}" style="cursor:default"><span class="choice-key">${i+1}</span>${escapeHtml(c)}</div>`).join('')}`;footer=`<div class="feedback"><h3 class="${f.correct?'quiz-success':'red'}">${icon(f.correct?'check':'close',19)} ${f.correct?'Correct!':'Not quite'}</h3><p>${escapeHtml(f.explanation||'Review this question and keep learning.')}</p></div><button class="button" onclick="nextReview()">${S.review===qs.length-1?'See results':'Continue'} ${icon('arrow',15)}</button>`}
else if(S.phase==='results'){const passed=S.result.passed;const right=(S.result.feedback||[]).filter(f=>f.correct).length;progress=100;stepText=qs.length+'/'+qs.length;content=`<div class="quiz-result"><div class="largeicon">${passed?'🏆':'📖'}</div><div class="eyebrow">${passed?'LESSON COMPLETE':'KEEP PRACTICING'}</div><h1>${passed?'Nice work!':'One more try!'}</h1><div class="score">${S.result.score}%</div><p class="card-note">${right} of ${qs.length} answers correct · ${Math.ceil((l.passing_score||33)*qs.length/100)} correct to pass</p><p>${passed?`You earned <strong>${S.result.xp_gained} XP</strong> and <strong>${dollars(S.result.cash_gained)}</strong> in virtual money.`:`Get at least ${Math.ceil((l.passing_score||33)*qs.length/100)} of ${qs.length} questions correct to pass. Review the concept and try again.`}</p></div>${missedQuestionReview(l.content,S.questionFeedback)}`;footer=`<div class="feedback"><h3>${passed?'Your money journey continues':'You can do this'}</h3><p>${passed?'Ask Finny anything below, then keep learning.':'Ask Finny questions below before trying again. No XP lost.'}</p></div><button class="button" onclick="finishLesson()">${passed?'Continue learning':'Try again'} ${icon('arrow',15)}</button>`}
else if(S.step===0){progress=3;stepText='0/'+qs.length;const intro=extractLearn(l.content?.intro);const practice=extractPractice(l.content?.intro);content=`<div class="eyebrow">CONCEPT CARD</div><h1>${escapeHtml(l.title)}</h1><p>${escapeHtml(intro)}</p><section class="panel" style="margin-top:20px"><div class="eyebrow">${icon('target',13)} &nbsp; PRACTICE IN THE SIM</div><p style="font-size:13px;margin:10px 0 0">${escapeHtml(practice)}</p><div class="footnote">You will try the full interactive practice before the knowledge-check questions.</div></section>`;footer=`<div class="feedback"><h3>Ready to test what you learned?</h3><p>${qs.length} quick questions · ${Math.max(1,Math.ceil((l.passing_score||33)*qs.length/100))} correct to pass · Earn XP</p></div><button class="button" onclick="startQuestions()">Let's go ${icon('arrow',16)}</button>`}
else{const q=qs[S.step-1];const feedback=S.questionFeedback[q.id];const answered=typeof feedback?.correct==='boolean';progress=(S.step-1)/qs.length*100;stepText=S.step+'/'+qs.length;content=`<div class="eyebrow">QUESTION</div><h1>${escapeHtml(q.prompt)}</h1>${q.choices.map((c,i)=>`<button class="choice ${answered&&i===feedback.correct_answer?'is-correct':''} ${answered&&S.answers[q.id]===i&&!feedback.correct?'is-wrong':''} ${S.answers[q.id]===i?'selected':''}" ${feedback?'disabled':''} onclick="selectChoice(${htmlJsString(q.id)},${i})"><span class="choice-key">${i+1}</span>${escapeHtml(c)}</button>`).join('')}`;footer=`<div class="feedback ${answered?(feedback.correct?'answer-right':'answer-wrong'):''}" role="status" aria-live="polite"><h3>${feedback?.loading?'Checking your answer…':answered?`${icon(feedback.correct?'check':'close',18)} ${feedback.correct?'Correct!':'Not quite'}`:'Choose an answer'}</h3><p>${answered?escapeHtml(feedback.explanation||'The correct answer is highlighted above.'):feedback?.loading?'Your answer is being checked.':'Select one choice to see whether it is right or wrong right away.'}</p></div><button class="button"  ${!answered||S.completing?'disabled':''} onclick="advanceQuestion()">${S.completing?'Saving results…':S.step===qs.length?'See lesson results':'Continue'} ${icon('arrow',16)}</button>`}
content+=finnyLessonHelp(l.title);
if(S.phase==='results'&&S.result?.new_badges?.length)content+=`<div class="new-achievements"><div class="eyebrow">NEW ACHIEVEMENTS!</div>${S.result.new_badges.map(b=>`<div>${icon('award',17)} ${escapeHtml(b.name)}</div>`).join('')}</div>`;
root.innerHTML=`<div class="quiz-shell"><div class="quiz-top"><button class="quiz-close" onclick="exitLesson()" aria-label="Exit lesson">${icon('close',22)}</button><div class="progress"><div style="width:${progress}%"></div></div><span class="quiz-counter">${stepText}</span></div><main class="quiz-center assessment-center"><div class="assessment-layout"><div class="assessment-main">${assessmentJump()}${notice()}${content}</div>${assessmentReference(l,"child")}</div></main><footer class="quiz-bottom"><div class="quiz-bottom-inner">${footer}</div></footer></div>`}
function startQuestions(){S.phase='questions';S.step=1;quiz()}
function advanceCard(){const sections=S.lesson?.content?.sections||[];if(S.card<sections.length+1){S.card++;quiz()}else startPractice()}
async function selectChoice(id,i){
  const lesson=S.lesson,q=lesson?.content?.questions?.[S.step-1],token=S.token;
  if(!q||q.id!==id||S.phase!=='questions'||S.questionFeedback[id]||S.answering||S.completing||!Number.isInteger(i)||i<0||i>=q.choices.length)return;
  const current=()=>S.lesson===lesson&&S.token===token;
  S.answers[id]=i;S.answering=true;S.questionFeedback[id]={loading:true};quiz();
  try{
    const feedback=await api('/lessons/'+lesson.id+'/check','POST',{question_id:id,choice:i});
    if(!current())return;
    if(typeof feedback?.correct!=='boolean')throw Error('Incomplete answer feedback. Please try again.');
    S.questionFeedback[id]=feedback;playSfx(feedback.correct?'correct':'wrong');
    if(feedback.correct)FinnyCelebrate.show('small','You got it!');S.error='';
  }catch(err){if(current()){delete S.answers[id];delete S.questionFeedback[id];S.error='Could not check your answer: '+err.message}}
  finally{if(current()){S.answering=false;quiz()}}
}
async function advanceQuestion(){
  const lesson=S.lesson,qs=lesson?.content?.questions||[],q=qs[S.step-1],feedback=q&&S.questionFeedback[q.id],token=S.token;
  if(S.phase!=='questions'||!q||typeof feedback?.correct!=='boolean'||S.answering||S.completing)return;
  if(S.step<qs.length){S.step++;return quiz()}
  const current=()=>S.lesson===lesson&&S.token===token;
  S.completing=true;quiz();
  try{
    const result=await api('/lessons/'+lesson.id+'/complete','POST',{answers:{...S.answers}});
    if(!current())return;
    if(typeof result?.passed!=='boolean')throw Error('Incomplete assessment result. Please try again.');
    S.result=result;S.phase='results';S.review=0;S.error='';playSfx(result.passed?'win':'wrong');
    if(result.passed)FinnyCelebrate.show('lesson','Lesson complete!');
  }catch(err){if(current())S.error=err.message}
  finally{if(current()){S.completing=false;quiz()}}
}
function nextReview(){if(S.review<S.lesson.content.questions.length-1){S.review++;quiz()}else{S.phase='results';quiz()}}
async function finishLesson(){if(!S.result?.passed){S.phase='teaching';S.card=0;S.step=0;S.answers={};S.questionFeedback={};S.answering=false;S.result=null;S.review=0;return quiz()}S.lesson=null;playSfx('correct');await load()}
function lessonPrompts(){
  if(!S.lesson)return [];
  const title=S.lesson.title,sections=S.lesson.content?.sections||[];
  return [
    `Can you explain ${sections[0]?.heading||title} with a simple example?`,
    `How could I use what I learned about ${title} in everyday life?`,
    `What's one common mistake people make about ${sections[1]?.heading||title}?`
  ];
}
function lessonFinnySection(){
  return `<section class="panel lesson-finny" aria-label="Ask Finny about this lesson">
    <div class="lesson-finny-header">${finnyImage('lesson-finny-mascot')}<div><div class="eyebrow">ONE LAST THING · TALK IT THROUGH</div><h2>Ask Finny about ${escapeHtml(S.lesson.title)}</h2><p>Ask anything about the lesson you just finished. Finny uses the lesson as context and can make mistakes. Chats and ratings are saved to your account.</p></div></div>
    <div class="lesson-prompt-list"><button class="tinybtn" type="button" onclick="clearFinnyHistory('lesson')">Clear saved lesson chat</button>${lessonPrompts().map((question,i)=>`<button type="button" class="button secondary small" onclick="askLessonPrompt(${i})">${escapeHtml(question)}</button>`).join('')}</div>
    <div class="finny-messages lesson-finny-messages" id="lesson-finny-messages" aria-live="polite">${lessonFinnyHistoryHtml()}</div>
    <form class="finny-input-form" onsubmit="sendLessonFinny(event)"><label for="lesson-finny-input">Your question about this lesson</label><textarea id="lesson-finny-input" name="message" rows="2" maxlength="2000" class="field" placeholder="Ask Finny anything about this lesson…" required></textarea><button type="submit" class="button" ${S.lessonFinnyBusy?'disabled':''}>${S.lessonFinnyBusy?'Finny is thinking…':'Ask Finny'} ${icon('arrow',14)}</button></form>
    <p class="footnote">Education only · Never share passwords, bank information, addresses, or other personal details. Finny needs the local model installed to respond.</p>
  </section>`;
}
function lessonFinnyHistoryHtml(){return finnyHistoryHtml('lesson')}
function updateLessonFinnyHistory(){
  const pane=document.getElementById('lesson-finny-messages');if(pane){pane.innerHTML=lessonFinnyHistoryHtml();pane.scrollTop=pane.scrollHeight}
}
function askLessonPrompt(index){
  const input=document.getElementById('lesson-finny-input'),q=lessonPrompts()[index];if(!input||!q)return;
  input.value=q;input.focus();input.closest('form')?.requestSubmit();
}
async function sendLessonFinny(event){
  event.preventDefault();if(S.lessonFinnyBusy||!S.lesson)return;
  const input=document.getElementById('lesson-finny-input');const text=input?.value.trim();if(!text)return;
  const lesson=S.lesson,lessonId=lesson.id,token=S.token;
  const current=()=>S.lesson===lesson&&S.token===token;
  S.lessonFinnyHistory.push({role:'user',content:text});S.lessonFinnyError='';input.value='';S.lessonFinnyBusy=true;
  const button=input.closest('form')?.querySelector('button[type=submit]');if(button){button.disabled=true;button.textContent='Finny is thinking…'}
  updateLessonFinnyHistory();
  try{
    const reply=await api('/chat','POST',{message:text,lesson_id:lessonId});
    if(current()){
      if(typeof reply?.reply!=='string'||!reply.reply.trim())throw Error('Incomplete reply. Please try again.');
      S.lessonFinnyHistory.push({role:'assistant',content:reply.reply,id:reply.response_id,accurate:null});
      S.lessonFinnyCount=reply.message_count;playSfx('chat');
    }
  }catch(err){if(current()){
    S.lessonFinnyHistory.pop();S.lessonFinnyError='Finny could not reply: '+err.message;
  }}finally{
    if(current()){
      S.lessonFinnyBusy=false;
      const b=document.getElementById('lesson-finny-input')?.closest('form')?.querySelector('button[type=submit]');
      if(b){b.disabled=false;b.innerHTML='Ask Finny '+icon('arrow',14)}updateLessonFinnyHistory();
    }
  }
}

// Each successful local AI answer is saved on the server with a stable ID.
// Never present fake answers or positive delivery status when a request fails.
function storedChatTurns(exchanges){
  return (exchanges||[]).flatMap(e=>[
    {role:'user',content:e.question},
    {role:'assistant',content:e.reply,id:e.id,accurate:e.accurate}
  ]);
}
function chatData(scope){
  return scope==='lesson'?
    {turns:S.lessonFinnyHistory,count:S.lessonFinnyCount,checkins:S.lessonFinnyCheckins,error:S.lessonFinnyError}:
    {turns:S.finnyHistory,count:S.finnyCount,checkins:S.finnyCheckins,error:S.finnyError};
}
function finnyFeedbackHtml(scope){
  const d=chatData(scope),recent=d.turns.filter(m=>m.role==='assistant').length;
  const milestone=Math.floor(d.count/5)*5;
  const hasCheckin=d.checkins.some(f=>f.milestone===milestone);
  if(milestone<5||hasCheckin||!recent)return '';
  return `<div class="finny-checkin" role="group" aria-label="Conversation feedback">
    <strong>How is this conversation going?</strong>
    <p>You've exchanged ${d.count} messages with Finny. How helpful has the conversation been?</p>
    <div class="finny-feedback-buttons">
      <button type="button" class="tinybtn" onclick="rateFinnyConversation(${htmlJsString(scope)},${milestone},'great')">😊 Great</button>
      <button type="button" class="tinybtn" onclick="rateFinnyConversation(${htmlJsString(scope)},${milestone},'okay')">😐 Okay</button>
      <button type="button" class="tinybtn" onclick="rateFinnyConversation(${htmlJsString(scope)},${milestone},'needs_work')">🙁 Needs work</button>
    </div>
  </div>`;
}
function finnyHistoryHtml(scope){
  const d=chatData(scope);
  const messages=d.turns.length?d.turns.map(m=>`<div class="finny-bubble ${m.role==='user'?'user':'assistant'}">
    <span>${m.role==='user'?'You':'Finny'}</span><p>${escapeHtml(m.content)}</p>
    ${m.role==='assistant'&&Number.isInteger(m.id)?`<div class="finny-accuracy" role="group" aria-label="Was this response accurate?">
      <span>Was this response accurate?</span>
      <button type="button" class="finny-rating ${m.accurate===true?'selected':''}" aria-pressed="${m.accurate===true}" onclick="rateFinnyAnswer(${htmlJsString(scope)},${htmlActionId(m.id)},true)" title="Accurate response" aria-label="Yes, accurate">👍</button>
      <button type="button" class="finny-rating ${m.accurate===false?'selected':''}" aria-pressed="${m.accurate===false}" onclick="rateFinnyAnswer(${htmlJsString(scope)},${htmlActionId(m.id)},false)" title="Inaccurate response" aria-label="No, inaccurate">👎</button>
      ${m.accurate!==null&&m.accurate!==undefined?'<small>Feedback saved ✓</small>':''}
    </div>`:''}
  </div>`).join(''):'<p class="finny-empty">Hey there! I’m Finny. Ask me about money skills and lessons. 🌱</p>';
  return messages+(d.error?`<p class="notice error" role="alert">${escapeHtml(d.error)}</p>`:'')+finnyFeedbackHtml(scope);
}
async function rateFinnyAnswer(scope,id,accurate){
  try{
    await api('/chat/'+id+'/accuracy','POST',{accurate});
    const turn=chatData(scope).turns.find(m=>m.id===id&&m.role==='assistant');
    if(turn)turn.accurate=accurate;
    if(scope==='lesson')updateLessonFinnyHistory();else renderFinnyHistory();
    playSfx('correct');
  }catch(err){
    if(scope==='lesson')S.lessonFinnyError='Unable to save feedback: '+err.message;
    else S.finnyError='Unable to save feedback: '+err.message;
    if(scope==='lesson')updateLessonFinnyHistory();else renderFinnyHistory();
  }
}
async function rateFinnyConversation(scope,milestone,rating){
  const lessonId=scope==='lesson'?S.lesson?.id:null;
  if(scope==='lesson'&&!lessonId)return;
  try{
    await api('/chat/conversation-feedback','POST',{lesson_id:lessonId,milestone,rating});
    chatData(scope).checkins.push({milestone,rating});
    if(scope==='lesson')updateLessonFinnyHistory();else renderFinnyHistory();
    playSfx('correct');
  }catch(err){
    if(scope==='lesson')S.lessonFinnyError='Unable to save conversation feedback: '+err.message;
    else S.finnyError='Unable to save conversation feedback: '+err.message;
    if(scope==='lesson')updateLessonFinnyHistory();else renderFinnyHistory();
  }
}
async function restoreLessonFinnyHistory(lessonId){
  const lesson=S.lesson,token=S.token;
  const current=()=>S.lesson===lesson&&S.lesson?.id===lessonId&&S.token===token;
  try{
    const data=await api('/chat/history?lesson_id='+encodeURIComponent(lessonId));
    if(!current())return;
    S.lessonFinnyHistory=storedChatTurns(data.exchanges);
    S.lessonFinnyCount=data.message_count;
    S.lessonFinnyCheckins=data.conversation_feedback||[];
    S.lessonFinnyError='';
  }catch(err){if(current())S.lessonFinnyError='Could not restore past chat: '+err.message;}
}
async function clearFinnyHistory(scope){
  if(!confirm('Permanently delete this Finny conversation and its feedback?'))return;
  const lessonId=scope==='lesson'?S.lesson?.id:null;
  if(scope==='lesson'&&!lessonId)return;
  try{
    await api('/chat/history'+(lessonId?'?lesson_id='+lessonId:''),'DELETE');
    if(scope==='lesson'){S.lessonFinnyHistory=[];S.lessonFinnyCount=0;S.lessonFinnyCheckins=[];S.lessonFinnyError='';updateLessonFinnyHistory()}
    else{S.finnyHistory=[];S.finnyCount=0;S.finnyCheckins=[];S.finnyError='';renderFinnyHistory()}
  }catch(err){if(scope==='lesson')S.lessonFinnyError=err.message;else S.finnyError=err.message;
    if(scope==='lesson')updateLessonFinnyHistory();else renderFinnyHistory();}
}
function tabButton(name){return `<button class="tab ${S.simtab===name?'active':''}" onclick="simTab(${htmlJsString(name)})">${name}</button>`}
function simTab(v){S.simtab=v;S.error='';S.message='';simulation();if(v==='Activity'||v==='Orders')refreshTransactions()}
const simDate=day=>{const d=new Date(Date.UTC(2026,0,1)+day*86400000);return d.toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'})};
function simulation(){if(!S.sim)return frame(`<section class="panel"><h1>Simulation Lab</h1><p role="status">${S.simLoading?'Loading the fictional accounts…':escapeHtml(S.simError||'The Simulation Lab is unavailable.')}</p><button class="button" onclick="retryOptionalSimulation()" ${S.simLoading?'disabled':''}>Try again</button><button class="tinybtn" onclick="navigate('Learn')">Back to learning</button></section>`);frame(`<div class="sim-intro"><div><div class="eyebrow">PRACTICE MONEY · NO REAL RISK</div><h1 class="pageheading">Simulation Lab</h1></div><div class="sim-controls"><span class="datepill">${icon('calendar',13)} Day ${S.sim.day} · ${simDate(S.sim.day)}</span><button class="tinybtn" onclick="advance(1)">+1 day</button><button class="tinybtn" onclick="advance(7)">+1 week</button><button class="tinybtn" onclick="advance(30)">» +1 month</button><button class="tinybtn" title="Restart simulation" onclick="resetSim()">${icon('refresh',13)}</button></div></div>${isAdult()?'':FinnyQuests.panel('simulation',S.sim)}<nav class="tabs" aria-label="Simulation sections">${['All accounts','Activity','Orders','Planning','Assets'].map(tabButton).join('')}</nav>${S.simtab==='All accounts'?accountsDashboard()+paymentCardsPanel():S.simtab==='Activity'?activity():S.simtab==='Orders'?orders():S.simtab==='Planning'?planning():assets()+paymentCardsPanel()}`)}
function paymentCardsPanel(){return `<section class="panel card-pair-panel"><div class="eyebrow">YOUR CARD DESIGNS</div><h3>See your simulated cards</h3><p class="card-note">Visual learning tools only. These images cannot make purchases, borrow money, or connect to a bank.</p><div class="card-pair"><div>${cardArt(S.profile?.card_design||1,'debit')}<span>Debit · virtual account</span></div><div>${cardArt(S.profile?.card_design||1,'credit')}<span>Credit · educational preview</span></div></div></section>`}
function chartLine(values,{w=680,h=130,color='#ff6957',fill=true}={}){if(!values?.length)values=[0,0];const v=values.length===1?[values[0],values[0]]:values;let min=Math.min(...v),max=Math.max(...v),range=max-min||Math.max(1,Math.abs(max)*.04),pad=range*.3;min-=pad;max+=pad;const points=v.map((x,i)=>[(i/(v.length-1))*(w-4)+2,(h-10)-((x-min)/(max-min))*(h-20)]);const line=points.map(([x,y])=>x.toFixed(2)+','+y.toFixed(2)).join(' ');const area=`M${points[0][0]},${h} L`+points.map(([x,y])=>x+','+y).join(' L')+` L${points[points.length-1][0]},${h} Z`;return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" role="img" aria-label="Chart showing observed simulation values">${[.25,.5,.75].map(f=>`<line x1="0" x2="${w}" y1="${h*f}" y2="${h*f}" stroke="#547368" stroke-opacity=".14" stroke-dasharray="4 6"/>`).join('')}${fill?`<path d="${area}" fill="${color}" fill-opacity=".16"/>`:''}<polyline points="${line}" fill="none" stroke="${color}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>`}
function spark(values,color='#ff6c6b'){return `<svg class="spark-mini" viewBox="0 0 80 25" preserveAspectRatio="none" aria-hidden="true">${chartLineSvg(values,80,25,color)}</svg>`}
function chartLineSvg(values,w,h,color){const arr=values?.length>1?values:[1,1];let min=Math.min(...arr),max=Math.max(...arr),span=max-min||1;const pts=arr.map((v,i)=>`${i/(arr.length-1)*w},${h-3-(v-min)/span*(h-6)}`).join(' ');return `<polyline fill="none" stroke="${color}" stroke-width="2.2" points="${pts}"/>`}
function candleChart(history){if(!history||history.length<2)return `<div class="empty" style="padding:84px 10px">Advance simulation days to see real fictional-market price changes.</div>`;const len=Math.min(history.length,42),values=history.slice(-len);const w=650,h=220,min=Math.min(...values)*.98,max=Math.max(...values)*1.02,range=(max-min)||1;const y=v=>(h-19)-((v-min)/range)*(h-34);const slot=w/len;return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" role="img" aria-label="Fictional market closing-price movements">${[0,1,2,3,4].map(j=>`<line x1="0" x2="${w}" y1="${j*h/4}" y2="${j*h/4}" stroke="#517468" stroke-opacity=".18" stroke-dasharray="4 6"/>`).join('')}${values.map((v,i)=>{const prev=i===0?(history.length>len?history[history.length-len-1]:v):values[i-1];const color=v>=prev?'#8cf36d':'#ff6661';const x=(i+.5)*slot,top=y(Math.max(v,prev)),bottom=y(Math.min(v,prev));return `<line x1="${x}" x2="${x}" y1="${top-4}" y2="${bottom+4}" stroke="${color}" stroke-width="1.6"/><rect x="${x-Math.max(2,slot*.27)}" y="${top}" width="${Math.max(4,slot*.54)}" height="${Math.max(3,bottom-top)}" rx="1" fill="${color}"/>`}).join('')}</svg>`}
function allocation(){const s=S.sim;const vals=[Math.max(0,s.accounts.checking||0),Math.max(0,s.accounts.savings||0),Math.max(0,s.invested||0),Math.max(0,s.debt||0)];const total=vals.reduce((a,b)=>a+b,0)||1;const colors=['#a2ffd1','#8cf558','#ffd258','#ff875f'];return `<div class="allocation">${vals.map((v,i)=>`<span style="width:${v/total*100}%;background:${colors[i]}"></span>`).join('')}</div><div class="alloc-legend">${[['Checking',0],['Savings',1],['Investments',2],['Debt',3]].map(([label,i])=>`<div><span class="kline" style="background:${colors[i]}"></span>${label}<strong>${dollars(vals[i])}</strong></div>`).join('')}</div>`}
function selectedStock(){return S.stocks.find(x=>x.symbol===S.selectedStock)||S.stocks[0]}
function accountsDashboard(){const s=S.sim,selected=selectedStock(),hist=netHistory(),last=hist.at(-1)?.value||s.net_worth;const movement=hist.length>1?s.net_worth-hist[0].value:null;const stocks=S.stocks;return `<div class="sim-grid"><div class="sim-left"><section class="panel net-panel"><div class="row between"><div><div class="little muted">Balance (net worth)</div><div class="net-worth">${dollars(s.net_worth)}</div><div class="loss-indicator ${movement>=0?'lime':''}">${movement===null?'Day '+s.day+' · simulation snapshot':`${movement>=0?'▲':'▼'} ${dollars(Math.abs(movement))} since your first recorded day`}</div></div><span class="tag">VIRTUAL ONLY</span></div><div class="net-svg">${chartLine(hist.map(x=>x.value),{color:movement<0?'#ff6259':'#9ef060'})}</div>${allocation()}</section><section class="panel stock-panel"><div class="stock-title"><div><div class="row"><span class="eyebrow">${escapeHtml(selected?.symbol||'MARKET')}</span><strong>${escapeHtml(selected?.name||'Fictional markets')}</strong></div><div class="stock-price">${dollars(selected?.price||0)} <span class="little muted" style="font-weight:650">per share</span></div></div><span class="tag">SIMULATED</span></div><div class="stock-body"><div class="stock-chart">${candleChart(selected?.history||[])}<span class="card-note">Closing prices from the fictional simulation. No real securities or money.</span></div><div class="trade-box"><h4 style="font-size:12px;margin:0 0 11px">Trade ${escapeHtml(selected?.symbol||'')}</h4><form onsubmit="submitTrade(event)"><label>Shares<input id="sharesInput" class="field" type="number" name="shares" min="0.0001" step="any" value="1" required oninput="updateTradeTotal()"></label><div class="pill-control" style="margin-bottom:12px"><button type="button" class="${S.tradeSide==='buy'?'selected':''}" onclick="setTradeSide('buy')">Buy</button><button type="button" class="${S.tradeSide==='sell'?'selected':''}" onclick="setTradeSide('sell')">Sell</button></div><p class="little" style="margin:0 0 4px">Price <strong style="float:right">${dollars(selected?.price)}</strong></p><p class="little" style="margin:0 0 4px">Estimated total <strong id="tradeTotal" style="float:right">${dollars(selected?.price)}</strong></p><p class="little" style="margin:0 0 10px">You own <strong style="float:right">${Number(s.holdings.find(x=>x.symbol===selected?.symbol)?.shares||0).toFixed(4)} shares</strong></p><button class="button" type="submit">${S.tradeSide==='buy'?'Buy':'Sell'} ${escapeHtml(selected?.symbol||'stock')}</button></form></div></div></section></div><div class="sim-right"><section class="panel news-card"><div class="news-title"><div class="news-icon">✦</div><div><div class="eyebrow">FINNY EXPLAINS</div><strong>Market news</strong></div></div><p class="card-note" style="margin-top:12px">Markets move as simulation days pass. Every price in this lab is fictional, so you can practice without risking real money.</p><div class="footnote">Educational only · not investment advice</div></section><section class="panel"><div class="row between"><h3 style="margin:0">Markets</h3><span class="card-note">Select to explore</span></div><div class="market-list">${stocks.length?stocks.map(st=>{const first=st.history?.[0]||st.price,last=st.price,color=last>=first?'#8efa75':'#ff7268';return `<button class="market-item ${st.symbol===selected?.symbol?'active':''}" onclick="selectStock(${htmlJsString(st.symbol)})"><div><strong>${escapeHtml(st.symbol)}</strong><small>${escapeHtml(st.name)}</small></div>${spark(st.history,color)}<div class="smallprice">${dollars(st.price)}<small style="color:${color}">${st.history?.length>1?((st.price/(st.history[0]||1)-1)*100).toFixed(1)+'%':'Day '+s.day}</small></div></button>`}).join(''):'<p class="empty">No stocks available.</p>'}</div></section></div></div><div class="lab-items"><div class="row between"><h2 class="sectiontitle">Market items</h2><span class="card-note">Borrow virtual money or watch your budget evolve.</span></div><div class="lab-items-grid"><section class="panel"><div class="panel-title">${icon('wallet',16)} Loans</div><p class="card-note">Compare borrowing costs using simulated interest and monthly payments.</p><div class="tiny-stat"><span>Active loans</span><strong>${s.loans.length}</strong></div><div class="tiny-stat"><span>Total debt</span><strong class="red">${dollars(s.debt)}</strong></div><button class="button secondary small" style="margin-top:12px" onclick="simTab('Assets')">Manage loans ${icon('arrow',14)}</button></section><section class="panel"><div class="panel-title">${icon('chart',16)} Economic scenarios</div><p class="card-note">Move simulation time forward to see ${isAdult()?'paychecks':'allowance'}, interest, market changes, and loan repayments.</p><div class="tiny-stat"><span>Current simulation day</span><strong>${s.day}</strong></div><div class="tiny-stat"><span>${isAdult()?'Weekly simulated pay':'Weekly allowance'}</span><strong class="lime">${dollars(s.weekly_allowance)}</strong></div><button class="button secondary small" style="margin-top:12px" onclick="simTab('Planning')">See your plan ${icon('arrow',14)}</button></section></div></div><h2 class="sectiontitle">Your accounts</h2>${accountForms()}`}
function selectStock(symbol){S.selectedStock=symbol;simulation()}
function setTradeSide(side){S.tradeSide=side;simulation()}
function updateTradeTotal(){const el=document.getElementById('tradeTotal');if(el)el.textContent=dollars((selectedStock()?.price||0)*Number(document.getElementById('sharesInput')?.value||0))}
async function submitTrade(e){e.preventDefault();const body={symbol:selectedStock()?.symbol,shares:Number(new FormData(e.target).get('shares')),side:S.tradeSide};if(!body.symbol){S.error='Select a stock first.';return simulation()}try{const result=await api('/sim/trade','POST',body);S.message=`${S.tradeSide==='buy'?'Bought':'Sold'} ${body.shares} shares of ${body.symbol} for ${dollars(result.total)} in virtual money.`;S.error='';await refreshSim();playSfx('time');if(FinnyQuests.items('simulation',S.sim).filter(m=>m.done).length>missionsBefore)FinnyCelebrate.show('reward','Simulation mission complete!')}catch(err){S.error=err.message;S.message='';simulation()}}
function accountForms(){return `<div class="sim-form-grid"><section class="panel form-card"><div class="panel-title">${icon('bank')} Transfer between accounts</div><div class="tiny-stat"><span>Checking</span><strong>${dollars(S.sim.accounts.checking)}</strong></div><div class="tiny-stat"><span>Savings</span><strong>${dollars(S.sim.accounts.savings)}</strong></div><form onsubmit="submitAction(event,'/sim/transfer')"><div class="field-row"><label>From<select class="field" name="from_account"><option value="checking">Checking</option><option value="savings">Savings</option></select></label><label>To<select class="field" name="to_account"><option value="savings">Savings</option><option value="checking">Checking</option></select></label></div><label>Amount ($)<input class="field" name="amount" type="number" min="0.01" step="0.01" required></label><button type="submit" class="button full">Transfer virtual money</button></form></section><section class="panel form-card"><div class="panel-title">${icon('wallet')} Practice a purchase</div><p class="card-note">Spend simulated checking money. It's a safe place to test financial decisions.</p><form onsubmit="submitAction(event,'/sim/spend')"><label>Purchase description<input class="field" name="description" placeholder="Groceries, a game, new shoes…" maxlength="100" required></label><label>Amount ($)<input class="field" name="amount" type="number" min="0.01" step="0.01" required></label><button type="submit" class="button secondary full">Make virtual purchase</button></form></section></div>`}
function activity(){return `<section class="panel"><div class="row between"><div><div class="eyebrow">YOUR FINANCIAL HISTORY</div><h3 style="margin-top:8px">Activity</h3></div><span class="tag">Virtual transactions</span></div><div id="transactionsTable">${transactionTable(S.transactions)}</div></section>`}
function orders(){const rows=S.transactions.filter(x=>x.kind==='trade');return `<section class="panel"><div class="eyebrow">YOUR FICTIONAL TRADES</div><h3 style="margin-top:8px">Orders</h3><div id="transactionsTable">${transactionTable(rows)}</div></section>`}
function transactionTable(rows){return rows.length?`<table class="data-table"><thead><tr><th>Day</th><th>Type</th><th>Description</th><th>Amount</th></tr></thead><tbody>${rows.map(t=>`<tr><td>${t.day}</td><td><span class="tag">${escapeHtml(t.kind)}</span></td><td>${escapeHtml(t.description)}</td><td class="${t.amount<0?'red':'lime'}">${t.amount<0?'−':'+'}${dollars(Math.abs(t.amount))}</td></tr>`).join('')}</tbody></table>`:'<p class="empty">No transactions yet. Try a transfer, purchase, or stock trade.</p>'}
async function refreshTransactions(){try{S.transactions=await api('/sim/transactions');const el=document.getElementById('transactionsTable');if(el)el.innerHTML=transactionTable(S.simtab==='Orders'?S.transactions.filter(x=>x.kind==='trade'):S.transactions)}catch(err){S.error=err.message;simulation()}}
function planning(){const s=S.sim;const deposits=Math.max(0,s.accounts.checking)+Math.max(0,s.accounts.savings);const insured=Math.min(deposits,250000),uninsured=Math.max(0,deposits-250000);return `<div class="planning-grid"><section class="panel"><div class="panel-title">${icon('calendar',16)} Coming up</div><ul class="upcoming"><li><span>${isAdult()?'Next simulated paycheck (every 7 days)':'Next weekly allowance (every 7 days)'}</span><b class="gold">${dollars(s.weekly_allowance)}</b></li><li><span>Savings interest at next simulated month (4% APY / 12)</span><b class="lime">${dollars(s.accounts.savings*.04/12)}</b></li><li><span>Outstanding simulated loans</span><b class="red">${dollars(s.debt)}</b></li></ul></section><section class="panel insurance"><div class="panel-title" style="color:#ffdb78">${icon('shield',16)} FDIC insurance check</div><p class="card-note">For many eligible U.S. bank deposits, the standard coverage limit is $250,000 per depositor, per insured bank, per ownership category. Checking and savings at one bank count together.</p><div class="insured-track"><span style="width:${clamp(insured/(deposits||1)*100,0,100)}%;background:#a5ff56"></span><span style="width:${clamp(uninsured/(deposits||1)*100,0,100)}%;background:#ffcc55"></span></div><div class="row between"><div class="little"><span class="muted">Within example limit</span><div class="lime"><strong>${dollars(insured)}</strong></div></div><div class="little"><span class="muted">Above example limit</span><div class="gold"><strong>${dollars(uninsured)}</strong></div></div></div><div class="footnote">Educational illustration only. Real coverage depends on bank and ownership details; verify current FDIC rules.</div></section></div><section class="panel ideas"><div class="panel-title">${icon('lock',16)} Ideas to try</div><div class="ideas-grid"><div class="idea">All your investments in one company? Spreading out can lower concentration risk.</div><div class="idea">Paying off loans early can save simulated interest.</div><div class="idea">Compare a month's spending before and after moving money into savings.</div><div class="idea">Consider an emergency fund for surprise costs.</div></div><p class="footnote">This simulated market is for learning only. Real banks and loans can have different rules and charges.</p></section>`}
function assets(){const s=S.sim;return `<div class="grid"><section class="panel"><div class="eyebrow">YOUR BALANCES</div><h3 style="margin-top:8px">Accounts & holdings</h3>${[['Checking',s.accounts.checking],['Savings',s.accounts.savings],['Investments',s.invested],['Debt',s.debt]].map(([n,v])=>`<div class="tiny-stat"><span>${n}</span><strong class="${n==='Debt'?'red':''}">${dollars(v)}</strong></div>`).join('')}<h3 style="margin:22px 0 10px">Stock holdings</h3>${s.holdings.length?s.holdings.map(h=>`<div class="tiny-stat"><span>${escapeHtml(h.symbol)} · ${h.shares} shares</span><strong>${dollars(h.value)}</strong></div>`).join(''):'<p class="card-note">You have no stock holdings yet.</p>'}</section><section class="panel form-card"><div class="eyebrow">BORROWING</div><h3 style="margin-top:8px">Loans</h3><p class="card-note">Take out a fictional loan to learn how principal, interest, and repayment work.</p><form onsubmit="submitAction(event,'/sim/loans')"><label>Loan amount ($)<input class="field" name="amount" type="number" min="1" max="50000" step="0.01" required></label><label>Term (months)<input class="field" name="term_months" type="number" min="3" max="60" value="12" required></label><button class="button full">Take virtual loan</button></form><div class="subtleline" style="margin:15px 0"></div>${s.loans.length?s.loans.map(loan=>`<div class="tiny-stat"><span>Loan #${loan.id} · ${Math.round(loan.apr*100)}% APR</span><strong class="red">${dollars(loan.balance)}</strong></div><form onsubmit="submitAction(event,'/sim/loans/${htmlActionId(loan.id)}/pay')"><label>Repayment<input class="field" name="amount" type="number" min="0.01" step="0.01" required></label><button class="button secondary small full">Pay loan #${loan.id}</button></form>`).join(''):'<p class="card-note">No active loans.</p>'}</section></div><h2 class="sectiontitle">Your banking tools</h2>${accountForms()}`}
async function submitAction(e,path){e.preventDefault();const data=Object.fromEntries(new FormData(e.target));for(const k of ['amount','term_months','shares'])if(k in data)data[k]=Number(data[k]);try{await api(path,'POST',data);S.error='';S.message='Your virtual transaction was successful.';await refreshSim();playSfx('cash');FinnyCelebrate.show('small','Virtual transaction complete!')}catch(err){S.error=err.message;S.message='';simulation()}}
async function refreshSim(){try{[S.sim,S.stocks]=await Promise.all([api('/sim/state'),api('/sim/stocks')]);recordNetWorth();simulation();if(['Activity','Orders'].includes(S.simtab))await refreshTransactions()}catch(err){S.error=err.message;simulation()}}
async function advance(days){const missionsBefore=FinnyQuests.items('simulation',S.sim).filter(m=>m.done).length;try{const resp=await api('/sim/advance','POST',{days});S.message=`Advanced ${days} simulation day${days===1?'':'s'}.`+(resp.events?.length?' '+resp.events.slice(0,2).join(' · '):'');S.error='';await refreshSim();playSfx('time');if(FinnyQuests.items('simulation',S.sim).filter(m=>m.done).length>missionsBefore)FinnyCelebrate.show('reward','Simulation mission complete!')}catch(err){S.error=err.message;S.message='';simulation()}}
async function resetSim(){if(!confirm('Reset virtual balances, loans, and investments? Your lesson progress will stay saved.'))return;try{await api('/sim/reset','POST');localStorage.removeItem('finnovate_values_'+S.profile.id);S.message='Your virtual simulation has been reset.';S.error='';await refreshSim();playSfx('time');if(FinnyQuests.items('simulation',S.sim).filter(m=>m.done).length>missionsBefore)FinnyCelebrate.show('reward','Simulation mission complete!')}catch(err){S.error=err.message;simulation()}}
function profile(){const p=S.profile;const styleNames=['Midnight','Aurora','Sunset','Emerald'];frame(`<div class="eyebrow">PROFILE</div><h1 class="pageheading simple-header">${escapeHtml(p.username)}'s profile</h1><div id="equipped-profile"></div><div class="grid three">${[['Total XP',whole(p.xp),'coin'],['Level',whole(p.level),'bolt'],['Lessons',p.lessons_completed+'/'+(p.lesson_total||50),'book'],['Streak',p.streak+' days','flame'],['Badges',whole(p.badges_earned),'award'],['Your card',p.card_name,'wallet']].map(([name,value,g])=>`<div class="panel"><div class="panel-title">${icon(g,17)} ${name}</div><div class="stat lime">${escapeHtml(value)}</div></div>`).join('')}</div><div class="grid" style="margin-top:16px"><section class="panel"><div class="eyebrow">YOUR VIRTUAL CARD</div>${cardArt(p.card_design||1,'debit')}<div class="card-caption">Your simulated debit card · visual only</div><div class="small-credit"><div><div class="eyebrow">CREDIT LEARNING PREVIEW</div><p class="card-note">This credit card is an educational illustration only. Finnvest does not issue cards or extend credit.</p></div>${cardArt(p.card_design||1,'credit','payment-card-small')}</div><form onsubmit="changeCard(event)"><label>Choose your card design<select class="field" name="design">${styleNames.map((n,i)=>`<option value="${i+1}" ${p.card_design===i+1?'selected':''}>${n}</option>`).join('')}</select></label><button class="button secondary">Save card design</button></form></section><section class="panel"><div class="eyebrow">ACCOUNT</div><h3>Account details</h3><p class="card-note">Username: ${escapeHtml(p.username)}</p><p class="card-note">Email: ${escapeHtml(p.email||'No personal email added')}</p><p class="card-note">Joined: ${escapeHtml(new Date(p.joined).toLocaleDateString())}</p><p class="footnote">Your learning balance and investments are simulated; this profile contains no real financial accounts.</p><button class="button secondary" onclick="logout()">Sign out</button></section></div>`);updateProfileCosmetics()}
async function updateProfileCosmetics(){const current=viewRequest('Profile');try{const store=await api('/store');if(!current())return;S.store=store;const equipped=store.items.filter(x=>x.equipped),el=document.getElementById('equipped-profile');if(el)el.innerHTML=`<section class="panel profile-cosmetics"><div class="profile-rewards-preview">${typeof rewardSample==='function'?rewardSample(equipped.find(x=>x.kind==='avatar')||{kind:'avatar',symbol:'🌱',name:'Default avatar'}):'<span class="store-symbol">🌱</span>'}</div><div><div class="eyebrow">EQUIPPED COSMETICS</div><h3>${escapeHtml(equipped.map(x=>x.name).join(' · ')||'Your default profile')}</h3><p class="card-note">This preview reflects your selected avatar, frame, title, and accent. Unlock more in the Store using virtual money.</p><button class="button secondary small" onclick="navigate('Store')">Customize profile</button></div></section>`}catch(_){/* profile stays usable if Store is offline */}}

async function changeCard(event){event.preventDefault();const current=viewRequest('Profile');try{const design=Number(new FormData(event.target).get('design'));await api('/profile/card-design/'+design,'PUT');if(!current())return;const profileData=await api('/profile/me');if(!current())return;S.profile=profileData;S.error='';S.message='Virtual card design updated.';playSfx('save');profile()}catch(err){if(current()){S.error=err.message;profile()}}}
async function badges(){const current=viewRequest('Badges');frame(`<div class="eyebrow">YOUR ACHIEVEMENTS</div><h1 class="pageheading simple-header">Badges</h1><div id="badge-list" class="grid three"><div class="panel">Loading your badges…</div></div>`);try{const badges=await api('/badges');if(!current())return;S.badges=badges;const el=document.getElementById('badge-list');if(el)el.innerHTML=badges.map(b=>`<section class="panel"><div style="font-size:33px;color:${b.earned?'#a5ff52':'#adae9c'}">${icon(b.earned?'award':'lock',33)}</div><h3 style="margin:12px 0 7px">${escapeHtml(b.name)}</h3><p class="card-note">${escapeHtml(b.description)}</p><span class="tag">${b.earned?'EARNED':'LOCKED'}</span></section>`).join('')}catch(err){if(!current())return;S.error=err.message;frame('<section class="panel">Could not load badges.</section>')}}
async function friends(){const current=viewRequest('Friends');frame(`<div class="eyebrow">LEARN TOGETHER</div><h1 class="pageheading simple-header">Friends & leaderboard</h1><div class="grid"><section class="panel"><h3>Add a friend</h3><p class="card-note">Send an invitation using someone's Finnvest username.</p><form onsubmit="sendFriend(event)"><label>Username<input class="field" name="username" required minlength="3" maxlength="30"></label><button class="button">Send request</button></form><form class="friend-search" onsubmit="searchFinnvestUsers(event)"><label>Find registered users<input class="field" name="query" minlength="2" maxlength="30" placeholder="Search username" required></label><button class="button secondary">Search</button></form><div id="friend-search-results" class="card-note" aria-live="polite"></div><h3 style="margin-top:26px">Incoming requests</h3><div id="friend-requests" class="card-note">Loading…</div><h3 style="margin-top:26px">Sent requests</h3><div id="friend-outgoing" class="card-note">Loading…</div></section><section class="panel"><h3>Leaderboard</h3><div id="leaderboard" class="card-note">Loading…</div><h3 style="margin-top:25px">Your friends</h3><div id="friend-list" class="card-note">Loading…</div></section></div>`);try{const [friends,rank,requests,outgoing]=await Promise.all([api('/friends'),api('/friends/leaderboard'),api('/friends/requests'),api('/friends/outgoing')]);if(!current())return;S.friends=friends;S.leaderboard=rank;S.requests=requests;S.outgoing=outgoing;const friendList=document.getElementById('friend-list'),lb=document.getElementById('leaderboard'),pending=document.getElementById('friend-requests'),sent=document.getElementById('friend-outgoing');if(friendList)friendList.innerHTML=friends.length?friends.map(f=>`<div class="tiny-stat"><span>${escapeHtml(f.username)} <small class="muted">${whole(f.xp)} XP</small></span><button class="button secondary small" onclick="unfriend(${htmlJsString(f.username)})">Remove</button></div>`).join(''):'No friends yet.';if(lb)lb.innerHTML=rank.map(f=>`<div class="tiny-stat"><span>#${f.rank} ${escapeHtml(f.username)}${f.is_me?' (you)':''}</span><strong class="lime">${whole(f.xp)} XP</strong></div>`).join('');if(pending)pending.innerHTML=requests.length?requests.map(f=>`<div class="tiny-stat"><span>${escapeHtml(f.from)}</span><span class="inline-actions"><button class="button small" onclick="acceptFriend(${htmlActionId(f.request_id)})">Accept</button><button class="button secondary small" onclick="removeRequest(${htmlActionId(f.request_id)})">Decline</button></span></div>`).join(''):'No pending requests.';if(sent)sent.innerHTML=outgoing.length?outgoing.map(f=>`<div class="tiny-stat"><span>${escapeHtml(f.to)}</span><button class="button secondary small" onclick="removeRequest(${htmlActionId(f.request_id)})">Cancel</button></div>`).join(''):'No outgoing requests.'}catch(err){if(!current())return;S.error=err.message;frame('<section class="panel">Unable to load friends and leaderboard.</section>')}}
async function searchFinnvestUsers(event){
  event.preventDefault();
  const q=String(new FormData(event.target).get('query')||'').trim();
  const node=document.getElementById('friend-search-results');
  if(!node)return;
  const current=viewRequest('Friends'),seq=S.friendSearchSeq=(S.friendSearchSeq||0)+1;
  node.textContent='Searching…';
  try{
    const results=await api('/friends/search?query='+encodeURIComponent(q));
    if(!current()||seq!==S.friendSearchSeq)return;
    node.innerHTML=results.length?results.map(user=>`<div class="tiny-stat"><span>${escapeHtml(user.username)} <small class="muted">${escapeHtml(user.status)}</small></span>${user.status==='available'?`<button class="button small" onclick="sendFriendFromSearch(${htmlJsString(user.username)})">Add friend</button>`:''}</div>`).join(''):'No matching usernames found.';
  }catch(err){if(current()&&seq===S.friendSearchSeq)node.textContent=err.message}
}
async function sendFriendFromSearch(username){
  const current=viewRequest('Friends');try{await api('/friends/request/'+encodeURIComponent(username),'POST');if(!current())return;S.message='Request sent to '+username;S.error='';friends()}
  catch(err){if(!current())return;S.error=err.message;friends()}
}
async function sendFriend(e){e.preventDefault();const current=viewRequest('Friends');try{const username=String(new FormData(e.target).get('username')).trim();await api('/friends/request/'+encodeURIComponent(username),'POST');if(!current())return;S.message='Friend request sent to '+username;S.error='';friends()}catch(err){if(!current())return;S.error=err.message;friends()}}
async function acceptFriend(id){const current=viewRequest('Friends');try{await api('/friends/accept/'+id,'POST');if(!current())return;S.error='';S.message='Friend request accepted!';friends()}catch(err){if(!current())return;S.error=err.message;friends()}}
async function removeRequest(id){const current=viewRequest('Friends');try{await api('/friends/requests/'+id,'DELETE');if(!current())return;S.error='';S.message='Request removed.';friends()}catch(err){if(!current())return;S.error=err.message;friends()}}
async function unfriend(username){if(!confirm('Remove '+username+' from your Finnvest friends?'))return;const current=viewRequest('Friends');try{await api('/friends/'+encodeURIComponent(username),'DELETE');if(!current())return;S.error='';S.message='Friend removed.';friends()}catch(err){if(!current())return;S.error=err.message;friends()}}
async function coach(){
  frame(`<div class="eyebrow">${isAdult()?'ADULT FINNY · FINANCIAL EDUCATION':'FINNY · YOUR FRIENDLY MONEY COACH'}</div><h1 class="pageheading simple-header">${isAdult()?'Chat with Adult Finny':'Chat with Finny'}</h1><section class="panel finny-mode-home">${finnyImage('finny-main')}<h2>${isAdult()?'Explore financial concepts.':'Let’s talk money.'}</h2><p>Ask a question, try a real-life example, or work through an idea together.</p><div class="finny-home-options"><button class="panel" onclick="Finny.open('text')"><strong>⌨ Type to Finny</strong><span>Write a question. Read and revisit the explanation.</span></button><button class="panel" onclick="Finny.open('voice')"><strong>◉ Talk with Finny</strong><span>Speak naturally. Hear Finny answer and ask a follow-up.</span></button></div><p id="finny-runtime-status" class="notice" role="status">Checking local AI availability…</p><p class="footnote">Finny uses configured local AI models. AI can make mistakes. Typed chats and ratings are saved to your account and can be cleared. Voice recognition may use a browser-provided speech service; use text mode if you prefer not to use it.</p></section>${finnyStudyGuide()}`);
  void refreshFinnyRuntimeStatus();
}
function renderFinnyHistory(){
  const node=document.getElementById('finny-messages'); if(!node)return;
  node.innerHTML=finnyHistoryHtml('main');node.scrollTop=node.scrollHeight;
}
function finnyExample(question){const field=document.getElementById('finny-message');if(field){field.value=question;field.focus()}}
async function sendFinny(event){
  event.preventDefault();if(S.finnyBusy)return;
  const input=document.getElementById('finny-message');const text=input?.value.trim();if(!text)return;
  S.finnyHistory.push({role:'user',content:text});S.finnyError='';input.value='';S.finnyBusy=true;
  const submit=document.getElementById('finny-send');if(submit){submit.disabled=true;submit.textContent='Finny is thinking…'}
  renderFinnyHistory();
  try{
    const response=await api('/chat','POST',{message:text});
    S.finnyHistory.push({role:'assistant',content:response.reply,id:response.response_id,accurate:null});
    S.finnyCount=response.message_count;playSfx('chat');
  }catch(err){S.finnyHistory.pop();S.finnyError='Finny could not reply: '+err.message;}
  finally{S.finnyBusy=false;const current=document.getElementById('finny-send');if(current){current.disabled=false;current.innerHTML='Ask Finny '+icon('arrow',14)}renderFinnyHistory()}
}
async function storePage(){const current=viewRequest('Store');frame(`<div class="eyebrow">COSMETIC REWARDS · SIMULATED MONEY ONLY</div><h1 class="pageheading simple-header">Finnvest Store</h1><div id="store-content" class="panel">Loading store…</div>`);try{const store=await api('/store');if(!current())return;S.store=store;renderStoreV15()}catch(err){if(!current())return;S.error=err.message;frame('<section class="panel">Unable to load virtual store.</section>')}}
function filterStore(v){S.storeFilter=v;renderStoreV15()}
function legacyRenderStore(){const node=document.getElementById('store-content');if(!node||!S.store)return;node.innerHTML=`<div class="row between"><div><h3 style="margin:0">Customize your profile</h3><p class="card-note">Cosmetic items only: no real purchases, boosts, or cash-outs.</p></div><span class="tag">${dollars(S.store.virtual_balance)} virtual checking</span></div><div class="store-filters" role="group" aria-label="Filter virtual store items">${['all','avatar','frame','title','accent'].map(c=>`<button class="tinybtn ${S.storeFilter===c?'active':''}" onclick="filterStore(${htmlJsString(c)})">${c==='all'?'All rewards':c.charAt(0).toUpperCase()+c.slice(1)+'s'}</button>`).join('')}</div><div class="store-grid">${S.store.items.filter(item=>S.storeFilter==='all'||item.kind===S.storeFilter).map(item=>`<div class="store-item"><div class="store-symbol" aria-hidden="true">${escapeHtml(item.symbol)}</div><div class="eyebrow">${escapeHtml(item.kind.toUpperCase())}</div><h3>${escapeHtml(item.name)}</h3><p class="card-note">${escapeHtml(item.description)}</p><div class="row between"><strong>${item.price} virtual dollars</strong>${item.equipped?'<span class="tag">EQUIPPED</span>':item.owned?`<button class="button secondary small" onclick="storeAction('equip',${htmlJsString(item.code)})">Equip</button>`:`<button class="button small" onclick="storeAction('buy',${htmlJsString(item.code)})">Buy</button>`}</div></div>`).join('')}</div>`}
async function storeAction(action,item_code){try{S.store=await api('/store/'+action,'POST',{item_code});S.message=action==='buy'?'Item purchased using virtual money.':'Item equipped.';if(typeof notifyReward==='function')notifyReward(action==='buy'?'Reward unlocked!':'Reward equipped!',action==='buy'?'gift':'sparkle');S.error='';S.sim=await api('/sim/state');frame(`<div class="eyebrow">COSMETIC REWARDS · SIMULATED MONEY ONLY</div><h1 class="pageheading simple-header">Finnvest Store</h1><div id="store-content" class="panel"></div>`);renderStoreV15()}catch(err){S.error=err.message;frame(`<div class="eyebrow">COSMETIC REWARDS · SIMULATED MONEY ONLY</div><h1 class="pageheading simple-header">Finnvest Store</h1><div id="store-content" class="panel"></div>`);renderStoreV15()}}
/* Personal Tracker: saved per profile in this browser, separate from simulation.
   No bank credentials, account numbers or external integrations. */
function trackerKey(){return 'finnvest_tracker_v1_'+(S.profile?.id??'guest')}
function trackerData(){
  const empty={accounts:[],goals:[],expenses:[],monthlyIncome:0,notes:''};
  try{const data=JSON.parse(localStorage.getItem(trackerKey())||'null');if(data&&typeof data==='object')return {...empty,...data,accounts:Array.isArray(data.accounts)?data.accounts:[],goals:Array.isArray(data.goals)?data.goals:[],expenses:Array.isArray(data.expenses)?data.expenses:[]}}
  catch(_){/* browser storage may be unavailable */}
  return empty
}
function saveTrackerData(data){
  try{localStorage.setItem(trackerKey(),JSON.stringify(data));S.error='';S.message='Tracker updated on this device.';return true}
  catch(_){S.error='Browser storage is unavailable. Tracker changes could not be saved.';S.message='';return false}
}
function moneyValue(raw){const value=Number(raw);return Number.isFinite(value)&&value>=0&&value<=1e12?Math.round(value*100)/100:null}
function tracker(){
  const data=trackerData();
  const total=data.accounts.reduce((s,a)=>s+(Number(a.balance)||0),0);
  const goalsTotal=data.goals.reduce((s,g)=>s+(Number(g.saved)||0),0);
  const expenseTotal=data.expenses.reduce((s,e)=>s+(Number(e.amount)||0),0);
  const leftover=Number(data.monthlyIncome||0)-expenseTotal;
  const today=new Date().toISOString().slice(0,10);
  frame(`<div class="tracker-intro"><div><div class="eyebrow">YOUR REAL-LIFE MONEY PLAN · MANUAL ENTRIES ONLY</div><h1 class="pageheading simple-header">Money Tracker</h1><p class="card-note">Track balances you type in, plan savings buckets, and organize recurring expenses. This is <strong>separate</strong> from the virtual Simulation Lab.</p></div><button class="button secondary" onclick="navigate('Simulation')">Open Simulation Lab ${icon('arrow',14)}</button></div>
  <section class="tracker-warning">${icon('shield',17)} <span><strong>Privacy:</strong> Amounts are stored only in this browser for your Finnvest profile. No bank connection or real transfers. Do not enter passwords, account numbers, or other sensitive details. Clearing browser data can erase these entries.</span></section>
  <div class="tracker-stats"><section class="panel"><div class="eyebrow">MANUALLY TRACKED BALANCE</div><div class="stat lime">${dollars(total)}</div><span class="card-note">${data.accounts.length} account${data.accounts.length===1?'':'s'}</span></section><section class="panel"><div class="eyebrow">AMOUNTS IN SAVINGS BUCKETS</div><div class="stat gold">${dollars(goalsTotal)}</div><span class="card-note">Planning labels, not transfers</span></section><section class="panel"><div class="eyebrow">MONTHLY PLANNED EXPENSES</div><div class="stat">${dollars(expenseTotal)}</div><span class="card-note">${data.expenses.length} recurring item${data.expenses.length===1?'':'s'}</span></section></div>
  <div class="tracker-grid"><section class="panel"><div class="panel-title">${icon('bank',18)} Accounts & balances</div><p class="card-note">Add an account nickname and its approximate balance. You can update it whenever you like.</p><div class="tracker-list">${data.accounts.length?data.accounts.map(a=>`<div class="tracker-row"><div><strong>${escapeHtml(a.name)}</strong><span>${escapeHtml(a.kind)}</span></div><strong>${dollars(a.balance)}</strong><div class="inline-actions"><button class="tinybtn" onclick="updateTrackerAccount(${htmlJsString(a.id)})">Edit amount</button><button class="tinybtn" onclick="deleteTracker('accounts',${htmlJsString(a.id)})">Remove</button></div></div>`).join(''):'<div class="empty">No accounts entered yet. Add one below to begin.</div>'}</div><form class="tracker-form" onsubmit="addTrackerAccount(event)"><label>Account nickname<input class="field" name="name" maxlength="42" required placeholder="e.g. My savings"></label><label>Type<select class="field" name="kind"><option>Checking</option><option>Savings</option><option>Cash</option><option>Other</option></select></label><label>Balance ($)<input class="field" type="number" name="balance" min="0" max="1000000000000" step="0.01" value="0" required></label><button class="button" type="submit">Add account</button></form></section>
  <section class="panel"><div class="panel-title">${icon('target',18)} Savings buckets</div><p class="card-note">Make a goal and track money set aside for it. Bucket amounts are informational and do not subtract from account balances.</p><div class="tracker-list">${data.goals.length?data.goals.map(g=>{const target=Number(g.target)||1,saved=Number(g.saved)||0,percent=clamp(saved/target*100,0,100);const weeks=g.date?Math.max(1,Math.ceil((new Date(g.date+'T12:00:00')-Date.now())/(7*86400000))):0;const weekly=weeks?Math.max(0,target-saved)/weeks:null;return `<div class="bucket"><div class="row between"><div><strong>${escapeHtml(g.name)}</strong><span class="bucket-date">${g.date?'Target '+escapeHtml(g.date):'No target date'}</span></div><span class="lime">${Math.round(percent)}%</span></div><div class="progress"><div style="width:${percent}%"></div></div><div class="row between small"><span>${dollars(saved)} of ${dollars(target)}</span>${weekly!==null?`<span>~${dollars(weekly)}/week to target</span>`:''}</div><div class="inline-actions"><button class="tinybtn" onclick="addToBucket(${htmlJsString(g.id)})">Add or adjust amount</button><button class="tinybtn" onclick="deleteTracker('goals',${htmlJsString(g.id)})">Remove</button></div></div>`}).join(''):'<div class="empty">Create a bucket for a goal such as a bike, emergency cushion, or trip.</div>'}</div><form class="tracker-form" onsubmit="addTrackerGoal(event)"><label>Saving for<input class="field" name="name" maxlength="42" required placeholder="e.g. Emergency fund"></label><label>Target ($)<input class="field" type="number" name="target" min="0.01" step="0.01" required></label><label>Already saved ($)<input class="field" type="number" name="saved" min="0" step="0.01" value="0" required></label><label>Target date (optional)<input class="field" type="date" name="date" min="${today}"></label><button class="button" type="submit">Create savings bucket</button></form></section>
  <section class="panel"><div class="panel-title">${icon('calendar',18)} Monthly money plan</div><form onsubmit="saveTrackerIncome(event)" class="income-form"><label>Estimated monthly income ($)<input class="field" name="income" type="number" min="0" step="0.01" value="${Number(data.monthlyIncome)||0}"></label><button class="button secondary">Save estimate</button></form><div class="tracker-budget"><span>Income after planned expenses</span><strong class="${leftover<0?'red':'lime'}">${leftover<0?'−':''}${dollars(Math.abs(leftover))}</strong></div><p class="footnote">This is only a simple estimate, not a live bank budget.</p><div class="tracker-list">${data.expenses.length?data.expenses.map(e=>`<div class="tracker-row"><div><strong>${escapeHtml(e.name)}</strong><span>Each month</span></div><strong>${dollars(e.amount)}</strong><button class="tinybtn" onclick="deleteTracker('expenses',${htmlJsString(e.id)})">Remove</button></div>`).join(''):'<div class="empty">No recurring expenses added yet.</div>'}</div><form class="tracker-form" onsubmit="addTrackerExpense(event)"><label>Expense name<input class="field" name="name" maxlength="42" required placeholder="e.g. Phone bill"></label><label>Cost each month ($)<input class="field" name="amount" type="number" min="0" step="0.01" required></label><button class="button" type="submit">Add expense</button></form></section>
  <section class="panel"><div class="panel-title">${icon('book',18)} Your money notes</div><p class="card-note">Write reminders or goals—never passwords or account details.</p><form onsubmit="saveTrackerNotes(event)"><label>Notes<textarea class="field" name="notes" rows="8" maxlength="1500" placeholder="Write down a money habit you want to work on…">${escapeHtml(data.notes||'')}</textarea></label><button class="button" type="submit">Save notes</button></form><div class="tracker-tip">${icon('sparkle',18)} <span>Idea: Review your tracker once each week. Update balances, check your savings buckets, and look for expenses you forgot about.</span></div></section></div>`)
}
function trackerId(){return Date.now().toString(36)+Math.random().toString(36).slice(2,9)}
function trackerUpdate(fn){const data=trackerData();try{fn(data);if(saveTrackerData(data))tracker();else tracker()}catch(err){S.error=err.message;S.message='';tracker()}}
function addTrackerAccount(event){event.preventDefault();const f=new FormData(event.target),name=String(f.get('name')||'').trim(),balance=moneyValue(f.get('balance'));if(!name||balance===null)return;trackerUpdate(d=>d.accounts.push({id:trackerId(),name:name.slice(0,42),kind:String(f.get('kind')||'Other'),balance}))}
function updateTrackerAccount(id){const d=trackerData(),a=d.accounts.find(x=>x.id===id);if(!a)return;const raw=prompt('Enter the new manually tracked balance for '+a.name+' ($):',a.balance);if(raw===null)return;const value=moneyValue(raw);if(value===null||raw.trim()===''){S.error='Please enter a nonnegative amount.';return tracker()}trackerUpdate(x=>{const item=x.accounts.find(y=>y.id===id);if(item)item.balance=value})}
function deleteTracker(collection,id){if(!['accounts','goals','expenses'].includes(collection))return;if(!confirm('Remove this entry from your Tracker?'))return;trackerUpdate(d=>d[collection]=d[collection].filter(x=>x.id!==id))}
function addTrackerGoal(event){event.preventDefault();const f=new FormData(event.target),name=String(f.get('name')||'').trim(),target=moneyValue(f.get('target')),saved=moneyValue(f.get('saved'));if(!name||target===null||target<=0||saved===null)return;trackerUpdate(d=>d.goals.push({id:trackerId(),name:name.slice(0,42),target,saved,date:String(f.get('date')||'').slice(0,10)}))}
function addToBucket(id){const goal=trackerData().goals.find(x=>x.id===id);if(!goal)return;const raw=prompt('Change the amount recorded in '+goal.name+'. Enter a positive amount to add, or a negative amount to reduce ($):','10');if(raw===null)return;const delta=Number(raw);if(!Number.isFinite(delta)||delta===0||Math.abs(delta)>1e12||goal.saved+delta<0){S.error='Enter an amount that keeps this bucket at $0 or more.';return tracker()}trackerUpdate(d=>{const g=d.goals.find(x=>x.id===id);if(g)g.saved=Math.round((g.saved+delta)*100)/100})}
function addTrackerExpense(event){event.preventDefault();const f=new FormData(event.target),name=String(f.get('name')||'').trim(),amount=moneyValue(f.get('amount'));if(!name||amount===null)return;trackerUpdate(d=>d.expenses.push({id:trackerId(),name:name.slice(0,42),amount}))}
function saveTrackerIncome(event){event.preventDefault();const value=moneyValue(new FormData(event.target).get('income'));if(value===null)return;trackerUpdate(d=>d.monthlyIncome=value)}
function saveTrackerNotes(event){event.preventDefault();const notes=String(new FormData(event.target).get('notes')||'').slice(0,1500);trackerUpdate(d=>d.notes=notes)}

function logout(){
  invalidateLessonLoad();S.loadSeq=(S.loadSeq||0)+1;S.previewSeq=(S.previewSeq||0)+1;S.authEpoch=(S.authEpoch||0)+1;releaseLessonVideo();
  try{window.Finny?.close?.()}catch(_){}
  S.token='';S.status=null;S.startupBusy=false;S.startupError='';
  S.profile=null;S.academySession=null;S.lesson=null;S.videoLesson=null;S.adultWorkbook=null;S.preview=null;S.path=[];S.sim=null;S.stocks=[];
  S.assessmentRefs={};S.activeAssessmentRef=null;S.practiceCase=null;S.studioQuery='';S.studioFilter='all';S.finnyHistory=[];S.lessonFinnyHistory=[];
  try{sessionStorage.removeItem('finnovate_token');location.replace('/play?mode=login')}
  catch(_){S.error='Could not clear browser session storage. Close this tab before signing in again.';auth('login')}
}
document.addEventListener('keydown',e=>{if(!S.lesson||S.adultWorkbook||e.altKey||e.ctrlKey||e.metaKey||['INPUT','TEXTAREA','SELECT','BUTTON'].includes(e.target?.tagName)||e.target?.isContentEditable)return;if(S.phase==='questions'&&S.step>0){const q=S.lesson.content?.questions?.[S.step-1];const choice=Number(e.key);if(choice>=1&&choice<=q?.choices.length)selectChoice(q.id,choice-1)}});window.addEventListener('popstate',()=>{invalidateLessonLoad();releaseLessonVideo();S.adultWorkbook=null;S.videoManifest=null;const v=Number(new URLSearchParams(location.search).get('video'));S.videoLesson=Number.isInteger(v)&&v>0?v:null;S.lesson=null;render()});
updateSoundControl();
