/* Signup first; preview without collecting age or implicitly accepting terms. */
function invalidatePreview(){
  S.previewSeq=(S.previewSeq||0)+1;S.previewBusy=false;S.preview=null;S.previewFeedback=null;S.adultWorkbook=null;
}
function auth(mode='register'){
  invalidatePreview();S.authEpoch=(S.authEpoch||0)+1;
  mode=mode==='login'?'login':'register';
  applyAudience();root.innerHTML=`<main class="auth-page"><section class="panel signup-card"><a href="/" class="brand auth-brand"><span class="brandmark">F</span>finnvest.</a>
  ${finnyImage('signup-mascot')}<div class="eyebrow">FINNVEST ACCOUNT</div>
  <h1>${mode==='login'?'Sign in':'Create account'}</h1>
  <p>${mode==='login'?'Sign in to continue where you left off.':'Enter your username and password, then choose Adult or Kid.'}</p>${notice()}
  <form onsubmit="submitAuth(event,'${mode}')"><label>Username<input class="field" name="username" autocomplete="username" minlength="3" maxlength="30" pattern="[A-Za-z0-9_]+" required></label>
  <label>Password<input class="field" name="password" type="password" autocomplete="${mode==='login'?'current-password':'new-password'}" minlength="8" maxlength="100" required></label>
  ${mode==='register'?'<label>Confirm Password<input class="field" name="confirm_password" type="password" autocomplete="new-password" minlength="8" maxlength="100" required></label><p class="footnote">Use letters and numbers. Keep your password private.</p>':''}
  <button class="button full" type="submit">${mode==='login'?'Sign in':'Create account'} ${icon('arrow')}</button></form>
  <p class="muted">${mode==='login'?'New here?':'Already have an account?'} <button class="tinybtn" onclick="auth('${mode==='login'?'register':'login'}')">${mode==='login'?'Create account':'Sign in'}</button></p>
  <p class="footnote">No bank details required. Simulations use virtual money.</p><p class="footnote">Finnvest 4.1.0</p></section></main>`;
}
async function submitAuth(e,mode){
  e.preventDefault();S.error='';const f=Object.fromEntries(new FormData(e.target));
  if(mode==='register'&&(!f.confirm_password||f.password!==f.confirm_password)){S.error='Passwords do not match. Please enter the same password twice.';const field=e.target.querySelector('[name=confirm_password]');if(field?.setCustomValidity){field.setCustomValidity(S.error);field.reportValidity();field.addEventListener('input',()=>field.setCustomValidity(''),{once:true});}else{auth(mode)}return;}
  const button=e.target.querySelector('button[type=submit]');if(button.disabled)return;button.disabled=true;
  const epoch=S.authEpoch;
  try{
    const data=await api(mode==='login'?'/auth/login':'/auth/start','POST',mode==='login'?{username:f.username,password:f.password}:{username:f.username,password:f.password,confirm_password:f.confirm_password},mode==='login');
    if(S.authEpoch!==epoch)return;
    if(typeof data?.access_token!=='string'||!data.access_token)throw Error('The server did not return a valid session.');
    S.token=data.access_token;sessionStorage.setItem('finnovate_token',S.token);S.error='';if(mode==='register'){S.status={status:'needs_audience',audience:null,can_access_app:false};S.adultWorkbook=null;S.preview=null;return audienceScreen()}S.status=null;await load();
  }catch(err){if(S.authEpoch===epoch){S.error=err.message;auth(mode)}}
}
function audienceScreen(){
  invalidatePreview();
  if(!S.token)return auth('register');
  applyAudience();
  root.innerHTML=`<main class="auth-page audience-page"><section class="panel signup-card audience-card"><div class="brand"><span class="brandmark">F</span>finnvest.</div><div class="eyebrow">ACCOUNT CREATED · STEP 2</div><h1>Are you an adult or a kid?</h1><p>Choose one to continue.</p>${notice()}<div class="audience-options"><button type="button" class="audience-option adult-choice" onclick="selectAudience('adult')"><span>Adult</span><small>18 or older</small></button><button type="button" class="audience-option kid-choice" onclick="selectAudience('child')"><span>Kid</span><small>Under 18</small></button></div><button type="button" class="tinybtn" onclick="logout()">Sign out</button></section></main>`;
  root.querySelector('h1')?.setAttribute('tabindex','-1');root.querySelector('h1')?.focus();
}
async function selectAudience(choice){
  const token=S.token;if(!token||S.audienceBusy===token)return;
  S.audienceBusy=token;S.error='';root.querySelectorAll('.audience-option').forEach(b=>b.disabled=true);
  try{const status=await api('/auth/audience','POST',{audience:choice});if(S.token!==token)return;S.status=status;S.error='';render()}
  catch(err){if(S.token===token){S.error=err.message;audienceScreen()}}
  finally{if(S.audienceBusy===token)S.audienceBusy=false}
}
function welcome(){
  if(!S.token)return auth('register');
  if(!S.status||S.status.status==='needs_audience')return audienceScreen();
  invalidatePreview();applyAudience();
  root.innerHTML=`<main class="splash-page"><header class="splash-header"><div class="brand"><span class="brandmark">F</span>finnvest.</div><button class="tinybtn" onclick="logout()">Sign out</button></header>
  <section class="splash-hero"><div><div class="eyebrow">COURSE PREVIEW</div><h1>${isAdult()?'Personal finance for adults':'Personal finance for kids'}</h1><p>${isAdult()?'Study budgeting, credit, investing and retirement.':'Learn about money, saving and spending. Try the first two lessons before finishing account setup.'}</p>
  <button class="button" onclick="openPreview(1)">Try your first lesson ${icon('arrow')}</button><button class="tinybtn" onclick="showConsent()">${S.status?.status==='pending_guardian'?'Check guardian approval':'Finish account setup'}</button></div>${finnyImage('splash-mascot')}</section>
  ${notice()}<section class="preview-grid" aria-label="Two open lessons"><button class="panel preview-card" onclick="openPreview(1)"><span class="tag">LESSON 01 · OPEN</span><h2>${isAdult()?'Your financial balance sheet':'What Is Money?'}</h2><p>${isAdult()?'Evaluate assets, liabilities, net worth and liquidity.':'From trading things to paying with coins. Discover why money exists.'}</p><strong>Explore lesson →</strong></button><button class="panel preview-card" onclick="openPreview(2)"><span class="tag">LESSON 02 · OPEN</span><h2>${isAdult()?'Cash flow, budgeting, and irregular expenses':'Needs vs. Wants'}</h2><p>${isAdult()?'Build a cash-flow calendar and prepare for irregular bills.':'Practice choosing what matters when you have a limited amount to spend.'}</p><strong>Explore lesson →</strong></button></section>
  <p class="footnote">Try 10 messages with Finny using the mascot in the corner. Preview lessons are for exploring and don’t award XP. Finish account setup to save your learning progress and unlock the full app.</p></main>`;
}
async function showConsent(){
  invalidatePreview();const token=S.token,seq=S.previewSeq;
  S.error='';if(S.status?.status==='pending_guardian')return pendingGuardian();
  consentScreen();
  try{const status=await api('/auth/email-status');if(S.token!==token||S.previewSeq!==seq)return;const note=document.getElementById('email-delivery-note');if(note)note.textContent=status.configured?'Guardian approval is sent by email for learners under 13.':'Guardian email delivery is not set up yet. Under-13 accounts can use previews while waiting for the app owner to enable approval emails.'}catch(_){if(S.token!==token||S.previewSeq!==seq)return;const note=document.getElementById('email-delivery-note');if(note)note.textContent='Email delivery status is unavailable. No approval email has been sent.'}
}
function typedBirthday(value){
  const match=String(value||'').trim().match(/^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})$/);
  return match?match[3]+'-'+match[1].padStart(2,'0')+'-'+match[2].padStart(2,'0'):value;
}
function birthdayAge(value){
  value=typedBirthday(value);
  if(!/^\d{4}-\d{2}-\d{2}$/.test(value))return null;
  const [year,month,day]=value.split('-').map(Number),born=new Date(value+'T00:00:00Z');
  const today=new Date(),now=new Date(today.toISOString().slice(0,10)+'T00:00:00Z');
  if(Number.isNaN(born.getTime())||born.getUTCFullYear()!==year||born.getUTCMonth()+1!==month||born.getUTCDate()!==day||born>now)return null;
  const age=now.getUTCFullYear()-year-((now.getUTCMonth()+1<month||(now.getUTCMonth()+1===month&&now.getUTCDate()<day))?1:0);
  return age<=120?age:null;
}
function welcomeAgeChanged(){
  const input=document.getElementById('date-of-birth'),age=birthdayAge(input.value),under=age!==null&&age<13;
  input.setCustomValidity(input.value&&age===null?'Type a valid birthday as MM/DD/YYYY, with a four-digit year, not in the future.':'');
  const box=document.getElementById('welcome-guardian'),guardian=document.getElementById('guardian-email');
  box.hidden=!under;guardian.disabled=!under;guardian.required=under;if(!under)guardian.value='';
  document.getElementById('birthday-status').textContent=age===null?'':under?'A parent or guardian needs to approve your account.':'You can finish setup below. No email address is needed.';
}
async function submitWelcome(e){
  e.preventDefault();welcomeAgeChanged();if(!e.target.reportValidity())return;
  const f=new FormData(e.target);S.error='';
  if(isAdult()&&birthdayAge(f.get('date_of_birth'))<18){S.error='Your date of birth indicates that the child learning track applies.';}
  const body={date_of_birth:typedBirthday(f.get('date_of_birth')),agree_terms:f.has('agree_terms'),acknowledge_education:f.has('acknowledge_education'),guardian_email:birthdayAge(f.get('date_of_birth'))<13?f.get('guardian_email'):null};
  const button=e.target.querySelector('button[type=submit]');if(button.disabled)return;button.disabled=true;const token=S.token,seq=S.previewSeq;
  try{const status=await api('/auth/consent','POST',body);if(S.token!==token)return;S.status=status;await load()}catch(err){
    if(S.token!==token||S.previewSeq!==seq||!e.target.isConnected)return;
    S.error=err.message;
    let alert=e.target.parentElement.querySelector('[role="alert"]');
    if(!alert){alert=document.createElement('div');alert.className='notice error';alert.setAttribute('role','alert');e.target.before(alert)}
    alert.textContent=err.message;button.disabled=false;
  }
}
function previewVideo(number,track,value){
  const base='/preview/'+number+'/video';
  return value===base+'?track='+track||(track==='child'&&value===base)?value:null;
}
async function openPreview(number){
  if(![1,2].includes(number)||!S.token||!['needs_consent','pending_guardian'].includes(S.status?.status))return;
  invalidatePreview();const seq=S.previewSeq,token=S.token,track=isAdult()?'adult':'child';
  const current=()=>S.previewSeq===seq&&S.token===token&&(isAdult()?'adult':'child')===track;
  S.error='';
  try{
    const l=await api('/preview/'+number+(track==='adult'?'?track=adult':''));
    if(!current())return;
    if(!l||Number(l.number)!==number||!l.content||!Array.isArray(l.content.sections)||!Array.isArray(l.content.questions)||!l.content.questions.length||l.content.questions.some(q=>!q||!Array.isArray(q.choices)||q.choices.length<2))throw Error('This preview is not available yet.');
    l.video=previewVideo(number,track,l.video);
    S.preview=l;
    if(track==='adult')return initAdultWorkbook(l,true);
    S.previewIndex=0;S.previewFeedback=null;renderPreview();
  }catch(err){if(current()){S.error=err.message;welcome()}}
}
function renderPreview(){
  const l=S.preview,c=l.content,sections=c.sections||[],qs=c.questions||[];
  const i=S.previewIndex;const qi=i-sections.length-1;const finished=qi>=qs.length;
  let body='';
  if(i<sections.length){const s=sections[i];body=`<h1>${escapeHtml(s.heading)}</h1><p class="teaching-text">${escapeHtml(s.body)}</p><div class="takeaway">${escapeHtml(s.takeaway)}</div>`}
  else if(qi<0)body=`<h1>See it in action</h1><p class="teaching-text">${escapeHtml(c.example||c.intro)}</p>`;
  else if(!finished){const q=qs[qi];body=`<h1>${escapeHtml(q.prompt)}</h1>${q.choices.map((v,j)=>`<button class="choice" ${S.previewFeedback||S.previewBusy?'disabled':''} onclick="checkPreview(${j})"><span class="choice-key">${j+1}</span>${escapeHtml(v)}</button>`).join('')}<p role="status">${S.previewFeedback?escapeHtml(S.previewFeedback):''}</p>`}
  else body=`<div class="eyebrow">PREVIEW COMPLETE</div><h1>Lesson preview complete</h1><p>${escapeHtml(c.summary)}</p><p>Finish setting up your account to earn XP and continue learning.</p><button class="button" onclick="showConsent()">Continue account setup</button>${l.number===1?'<button class="button secondary" onclick="openPreview(2)">Try the second lesson</button>':''}`;
  root.innerHTML=`<main class="preview-page assessment-preview"><button class="tinybtn" onclick="welcome()">← Back to welcome</button><section class="panel">${i===0&&l.video?`<video class="lesson-first-video" controls playsinline preload="metadata" src="${escapeHtml(l.video)}" aria-label="Lesson video"></video>`:''}<div class="eyebrow">PREVIEW ${l.number} OF 2 · ${escapeHtml(l.title)}</div>${notice()}<div class="assessment-layout"><div class="assessment-main">${assessmentJump()}${body}${finnyLessonHelp(l.title)}</div>${assessmentReference(l,"child-preview")}</div>${!finished?`<button class="button" ${qi>=0&&!S.previewFeedback||S.previewBusy?'disabled':''} onclick="nextPreview()">Continue ${icon('arrow')}</button>`:''}</section></main>`;
}
async function checkPreview(choice){
  const l=S.preview,index=S.previewIndex,seq=S.previewSeq,token=S.token;
  const q=l?.content?.questions?.[index-(l?.content?.sections?.length||0)-1];
  if(!q||S.previewBusy||S.previewFeedback||!Number.isInteger(choice)||choice<0||choice>=q.choices.length)return;
  const current=()=>S.preview===l&&S.previewIndex===index&&S.previewSeq===seq&&S.token===token;
  S.previewBusy=true;S.error='';renderPreview();
  try{
    const r=await api('/preview/'+l.number+'/check','POST',{question_id:q.id,choice});
    if(!current())return;
    if(typeof r?.correct!=='boolean'||typeof r?.explanation!=='string')throw Error('The answer could not be checked. Try again.');
    playSfx(r.correct?'correct':'wrong');if(r.correct)FinnyCelebrate.show('small','You got it!');
    S.previewFeedback=(r.correct?'Correct! ':'Keep learning. ')+r.explanation.replace(/^Correct:\s*/i,'');
  }catch(err){if(current())S.error=err.message}
  finally{if(current()){S.previewBusy=false;renderPreview()}}
}
function nextPreview(){
  const l=S.preview;if(!l||S.previewBusy)return;
  const total=l.content.sections.length+1+l.content.questions.length;
  const index=S.previewIndex;
  if(index>=total||(index>l.content.sections.length&&!S.previewFeedback))return;
  S.previewIndex++;S.previewFeedback=null;S.error='';renderPreview();
  if(S.previewIndex===total){playSfx('win');FinnyCelebrate.show('lesson','Preview complete!')}
}
load();

/* Adds the slashes while a birthday is typed: MM/DD/YYYY. */
document.addEventListener('input',e=>{
  const el=e.target;if(el.id!=='date-of-birth'||/^\d{4}-/.test(el.value))return;
  const typed=el.value.replace(/[^\d\/]/g,'').replace(/^(\d)\//,'0$1/').replace(/^(\d\d\/)(\d)\//,'$10$2/');
  const d=typed.replace(/\D/g,'').slice(0,8);
  let out=[d.slice(0,2),d.slice(2,4),d.slice(4)].filter(Boolean).join('/');
  if(!String(e.inputType).startsWith('delete')&&(d.length===2||d.length===4))out+='/';
  el.value=out;
},true);
