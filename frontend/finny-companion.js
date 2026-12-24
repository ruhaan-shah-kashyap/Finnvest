/* One contextual companion for lesson cards, practice, quizzes, videos and general chat. */
window.Finny = (() => {
  let dialog=null, scope=null, turns=[], count=0, checkins=[], mode='text', running=false;
  let recognition=null, audio=null, audioUrl=null, audioCtx=null, analyser=null, animation=0;
  let trial=null, barge=null, speechCues=[], activeCue=-1, thinkingTimer=null, voiceNotice='';
  let observer=null, stepStamp='', minimized=false, references=[];
  let controller=null, generation=0, listeningTimer=null, voiceList=[], chosenVoice='', busy=false, loading=false, lastFocus=null;
  const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
  const esc=escapeHtml;
  function privateAppFocus(message){
    if(S.view==='Testing')return null; // Never attach testing selections or reports.
    const page=['Practice','Insights','Classroom'].includes(S.view)&&!S.lesson&&!S.adultWorkbook&&!S.videoLesson&&S.status?.status==='ready'?S.view:FinnyPresence.page();
    if(page==='Practice')return {page,section:'Practice studio',visible:['All exercises']};
    if(['Tracker','Profile','Friends','Account setup','Insights','Classroom'].includes(page))return {page};
    const focus=FinnyPresence.context(message);
    // Do not send text fields or automatically attach notes.
    const safe=new Set(['Learn','Practice','Simulation','Tracker','Friends','Badges','Finny','Profile','Store','Welcome','Preview','Account setup',
    'Course library','Review priorities','Practice studio','Search lessons','Continue lesson','Watch video','All exercises','All accounts','Activity','Orders','Planning','Assets','+1 day','+1 week','+1 month','Finny · Lesson guide','Checking','Savings','Article & notes','My notes','Lesson article','Begin assessment','Continue','See results','Save to account','Load saved notes','Read transcript','Continue to written lesson','Back to lessons']);
    return focus?{page:focus.page,section:safe.has(focus.section)?focus.section:'',visible:(focus.visible||[]).filter(v=>safe.has(v)).slice(0,20)}:null;
  }
  function current(){return S.lesson?{id:S.lesson.id,title:S.lesson.title}:S.videoLesson?{id:S.videoLesson,title:videoInfo(S.videoLesson)?.lesson?.title||'this lesson'}:S.status?.status!=='ready'&&S.preview?{id:S.preview.lesson_id,title:S.preview.title}:{id:null,title:FinnyPresence.page()==='Simulation'?'Simulation · '+(S.simtab||'All accounts'):(FinnyPresence.page()==='Finny'?'Chat with Finny':FinnyPresence.page()+' · Finny')}}
  function focus(){
    if(!scope?.id)return null;
    if(S.adultWorkbook){const w=S.adultWorkbook;return {phase:w.step===0?"practice":w.step>w.content.questions.length?"results":"questions",index:Math.max(0,w.step-1),values:{}}}
    if(S.status?.status!=='ready'&&S.preview){const n=S.preview.content.sections.length,i=S.previewIndex;return {phase:i<=n?'teaching':'questions',index:i<=n?i:i-n-1,values:{}}}
    const phase=S.videoLesson?'video':S.phase;
    const index=phase==='teaching'?S.card:phase==='practice'?(P?.index||0):phase==='review'?S.review:Math.max(0,S.step-1);
    const values={};if(phase==='practice'&&typeof P!=='undefined'&&P)for(const [k,v] of Object.entries(prState().values||{})){if(Number.isFinite(Number(v)))values[k]=Number(v)}
    return {phase,index:index||0,values,event_index:phase==='practice'&&P?(prState().eventIndex||0):0,item_index:phase==='practice'&&P?(prState().sortDone?.length||0):0};
  }
  const query=()=>scope.id?'?lesson_id='+scope.id:'';
  function status(message){const el=dialog?.querySelector('#companion-status');if(el)el.textContent=message;const walker=dialog?.querySelector('.finny-pacing');if(walker)walker.hidden=!/^(Finny is (thinking|still)|Preparing|Loading|Looking)/.test(message)}
  function mouth(open){dialog?.querySelector('.finny-talk-avatar')?.classList.toggle('mouth-open',open)}
  function stopMedia(){
    document.body.classList.remove('finny-speaking');
    clearTimeout(thinkingTimer);thinkingTimer=null;
    if(barge){const r=barge;barge=null;r.abort()}
    activeCue=-1;dialog?.querySelectorAll('.finny-spoken').forEach(el=>el.classList.remove('finny-spoken'));
    clearTimeout(listeningTimer);listeningTimer=null;
    if(recognition){const r=recognition;recognition=null;r.abort()}
    if(audio){const player=audio;audio=null;player.onended=null;player.onerror=null;player.onplaying=null;player.ontimeupdate=null;player.pause();player.src=''}
    if(audioUrl){URL.revokeObjectURL(audioUrl);audioUrl=null}
    cancelAnimationFrame(animation);animation=0;mouth(false);
    window.speechSynthesis?.cancel();
  }
  function stop(message='Conversation paused. Press Start conversation when you’re ready.'){
    running=false;generation++;controller?.abort();controller=null;stopMedia();busy=false;
    status(message);updateControls();
  }
  function stamp(){const f=focus();return JSON.stringify([current().id,FinnyPresence.page(),S.simtab,f?.phase,f?.index,f?.event_index,f?.item_index])}
  function layout(){const full=FinnyPresence.page()==='Finny'&&!scope?.id;dialog?.classList.toggle('is-fullscreen',full);document.body.classList.toggle('finny-fullscreen',!!dialog&&full&&!minimized)}
  function close(){stop();observer?.disconnect();observer=null;FinnyGuide.clear();references=[];document.body.classList.remove('finny-open','finny-fullscreen');if(dialog){dialog.close();dialog.remove();dialog=null}lastFocus?.focus?.()}
  function minimize(){if(!dialog)return;minimized=!minimized;dialog.classList.toggle('is-minimized',minimized);document.body.classList.toggle('finny-open',!minimized);const button=dialog.querySelector('#companion-minimize');button.textContent=minimized?'＋':'−';button.setAttribute('aria-label',minimized?'Expand Finny':'Minimize Finny');button.setAttribute('aria-expanded',String(!minimized));layout()}
  function syncLesson(){
    if(!dialog)return;
    if(!S.token){close();return}if(current().id!==scope.id){const nextMode=mode;close();open(nextMode);return}
    const next=stamp();if(next!==stepStamp){stepStamp=next;scope=current();layout();dialog.querySelector('#companion-title').textContent=scope.title;stop('I’m here with you on this screen. Ask me about it.');FinnyGuide.clear();references=[];dialog.querySelector('#companion-references').innerHTML=''}
    if(references.some(r=>!r.element.isConnected)){FinnyGuide.clear();references=[];dialog.querySelector('#companion-references').innerHTML=''}
  }
  function point(index){
    syncLesson();const item=references[index];if(!item)return;
    if((matchMedia('(max-width: 850px)').matches||FinnyPresence.page()==='Finny')&&!minimized)minimize();
    if(FinnyGuide.point(item))status('Highlighted on your screen: '+item.excerpt);
  }
  function showReferences(message,reply){
    references=FinnyGuide.related(message,reply);const pane=dialog.querySelector('#companion-references');
    pane.innerHTML=references.length?'<strong>Related on your screen</strong>'+references.map((r,i)=>`<button type="button" class="finny-reference" onclick="Finny.point(${i})"><span>↖ Show me</span><q>${esc(r.excerpt)}</q></button>`).join(''):'';
    if(references.length&&FinnyPresence.page()!=='Finny'&&(matchMedia('(min-width: 851px)').matches||/\b(point|show|where|find)\b/i.test(message)))point(0);
  }
  function updateControls(){
    if(!dialog)return;
    dialog.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===mode)));
    dialog.querySelector('#companion-voice').hidden=mode!=='voice';
    dialog.querySelector('#companion-text').hidden=mode!=='text';
    const locked=trial?.trial&&trial.remaining===0;
    dialog.querySelector('#companion-send').disabled=busy||loading||locked;
    const quota=dialog.querySelector('#finny-trial');quota.hidden=!trial?.trial;quota.innerHTML=trial?.trial?(locked?'<strong>Get parent approval to continue chatting with Finny.</strong><p>If you’re old enough, finish account setup.</p><button class="tinybtn" onclick="Finny.close();showConsent()">Continue account setup</button>':`Preview: ${trial.remaining} of 10 messages left`):'';
    dialog.querySelector('#conversation-start').disabled=running||busy||loading||locked||!Recognition||!chosenVoice;
    dialog.querySelector('#conversation-stop').disabled=!running&&!busy;
    dialog.querySelector('#conversation-interrupt').disabled=!running;
    dialog.querySelector('#conversation-replay').disabled=busy||running||!turns.some(t=>t.role==='assistant');
    dialog.querySelector('.finny-talk-avatar').classList.toggle('is-listening',!!recognition);
  }
  function renderHistory(){
    const pane=dialog?.querySelector('#companion-history');if(!pane)return;
    pane.innerHTML=turns.length?turns.map(t=>`<div class="companion-turn ${t.role==='user'?'user':'assistant'}"><strong>${t.role==='user'?'You':'Finny'}</strong><p>${esc(t.content)}</p>${t.id?`<div class="companion-feedback"><span>Helpful explanation?</span><button class="tinybtn" aria-label="Helpful answer" aria-pressed="${t.accurate===true}" onclick="Finny.rate(${htmlActionId(t.id)},true)">Yes</button><button class="tinybtn" aria-label="Unhelpful answer" aria-pressed="${t.accurate===false}" onclick="Finny.rate(${htmlActionId(t.id)},false)">Not quite</button></div>`:''}</div>`).join(''):'<p class="companion-empty">Ask for a simpler explanation, a new example, or help with the step you’re on.</p>';
    const milestone=Math.floor(count/5)*5;
    if(milestone&&!checkins.some(c=>c.milestone===milestone))pane.insertAdjacentHTML('beforeend',`<div class="companion-feedback"><span>How is this conversation going?</span>${['great','okay','needs_work'].map(v=>`<button class="tinybtn" onclick="Finny.checkin('${v}')">${v.replace('_',' ')}</button>`).join('')}</div>`);
    pane.scrollTop=pane.scrollHeight;
  }
  async function loadVoices(host){
    try{const data=await api('/chat/voices');if(dialog!==host)return;voiceList=data.voices;chosenVoice=data.default||'';voiceNotice=data.message||'';dialog.querySelector('#finny-voice-note').textContent=voiceNotice}catch(_){if(dialog!==host)return;voiceList=[];status('Could not load Finny’s voice. Try reopening the panel.')}
    if(dialog!==host)return;
    const select=dialog.querySelector('#companion-voice-choice');select.innerHTML=voiceList.length?voiceList.map(v=>`<option value="${esc(v.id)}" ${v.id===chosenVoice?'selected':''}>${esc(v.name)}</option>`).join(''):'<option value="">Voice setup needed</option>';updateControls();
  }
  async function open(nextMode='text'){
    if(!S.token){pushMascotMessage('Create an account to try 10 messages with Finny.');return}
    if(dialog&&scope.id===current().id){if(minimized)minimize();setMode(nextMode);return}if(dialog)close();minimized=false;references=[];lastFocus=document.activeElement;scope=current();mode=nextMode;turns=[];checkins=[];trial=null;count=0;loading=true;
    stepStamp=stamp();const version=++generation;dialog=document.createElement('dialog');dialog.className='finny-dialog';dialog.setAttribute('aria-labelledby','companion-title');
    dialog.innerHTML=`<div class="companion-top"><div><div class="eyebrow">${typeof isAdult==='function'&&isAdult()?'ADULT FINNY · FINANCIAL EDUCATION':'YOUR FINNY COACH'}</div><h2 id="companion-title">${esc(scope.title)}</h2></div><div class="companion-window-actions"><button id="companion-minimize" class="tinybtn" aria-label="Minimize Finny" aria-expanded="true" onclick="Finny.minimize()">−</button><button class="tinybtn" aria-label="Close Finny" onclick="Finny.close()">✕</button></div></div>
      <div class="companion-modes" role="group" aria-label="How would you like to chat?"><button data-mode="text" onclick="Finny.setMode('text')">⌨ Type to Finny</button><button data-mode="voice" onclick="Finny.setMode('voice')">◉ Talk with Finny</button></div>
      <div id="companion-voice" hidden><div class="finny-voice-stage"><div class="finny-talk-avatar" role="img" aria-label="Finny animated while speaking"><img class="talk-base" src="${typeof finnyAsset==='function'?finnyAsset():'/app-ui/assets/finny.png'}" alt=""><img class="talk-closed" src="${typeof finnyAsset==='function'?finnyAsset(true):'/app-ui/assets/finny-closed.png'}" alt=""></div><div class="voice-orbit" aria-hidden="true"></div></div>
      <p id="finny-voice-note" class="footnote"></p><label class="voice-choice">Finny’s voice <select class="field" id="companion-voice-choice" onchange="Finny.chooseVoice(this.value)"><option>Loading voices…</option></select></label>
      <div class="voice-actions"><button id="conversation-start" class="button" onclick="Finny.start()">Start conversation</button><button id="conversation-interrupt" class="button secondary" onclick="Finny.interrupt()">Interrupt & speak</button><button class="tinybtn" id="conversation-replay" onclick="Finny.replay()">Read last reply aloud</button><button id="conversation-stop" class="tinybtn" onclick="Finny.stop()">End conversation</button></div>
      <div id="finny-followalong" class="finny-followalong" aria-label="Finny’s spoken reply"></div><p class="footnote">You can interrupt with your voice or the Interrupt & speak button. Headphones help prevent echoes.</p><p class="footnote">${Recognition?'Your browser will ask for microphone access. Its speech service may process audio online. Finny’s answers still come from your local model.':'Microphone conversation isn’t supported in this browser. Open Finnvest in Chrome or Safari, or use Type to Finny.'}</p><p id="voice-transcript" class="voice-transcript" aria-live="polite"></p></div>
      <div class="companion-status"><div class="finny-pacing" aria-hidden="true"><img src="${typeof finnyAsset==='function'?finnyAsset():'/app-ui/assets/finny.png'}" alt=""></div><p id="companion-status" role="status">Loading saved chat…</p></div><div id="finny-trial" class="finny-trial" hidden></div>
      <div id="companion-references" class="companion-references"></div>
      <div id="companion-history" class="companion-history" aria-live="polite"></div>
      <form id="companion-text" onsubmit="Finny.submit(event)"><label for="companion-question">${scope.id?'Ask about this lesson':'Your question'}</label><div class="companion-input"><textarea class="field" id="companion-question" rows="2" maxlength="2000" required placeholder="Explain it in a simpler way…"></textarea><button class="button" id="companion-send">Send</button></div><div class="companion-prompts"><button type="button" class="tinybtn" onclick="Finny.prompt('Explain the step I am on with a simple everyday example.')">Explain this step</button><button type="button" class="tinybtn" onclick="Finny.prompt('Can you explain that another way?')">Explain another way</button></div></form>
      <div class="companion-bottom"><span>AI can make mistakes. Chats and ratings are saved to your account.</span><button class="tinybtn" onclick="Finny.clear()">Clear chat</button></div>`;
    document.body.append(dialog);dialog.addEventListener('cancel',e=>{e.preventDefault();close()});dialog.show();document.body.classList.add('finny-open');layout();observer=new MutationObserver(syncLesson);observer.observe(document.getElementById('root'),{childList:true,subtree:true,characterData:true});
    document.getElementById('lesson-video-element')?.pause();updateControls();
    const host=dialog;loadVoices(host);
    try{const data=await api('/chat/history'+query());if(dialog!==host)return;trial=data.allowance||null;turns=storedChatTurns(data.exchanges);count=data.message_count;checkins=data.conversation_feedback||[];renderHistory();status(mode==='voice'?'Ready when you are. Press Start conversation.':'What would you like to understand?')}catch(e){if(dialog===host)status('Could not load saved chat: '+e.message)}finally{if(dialog===host){loading=false;updateControls()}}
  }
  function setMode(next){stop('');mode=next;status(next==='voice'?'Ready when you are. Press Start conversation.':'Type your question below.');updateControls();if(next==='text')dialog?.querySelector('#companion-question').focus();if(!voiceList.length)loadVoices(dialog)}
  function chooseVoice(id){if(running||busy)stop();chosenVoice=id}
  async function request(message){
    syncLesson();if(!dialog)return;const requestStamp=stepStamp;FinnyGuide.clear();references=[];dialog.querySelector('#companion-references').innerHTML='';const version=generation;busy=true;stopMedia();updateControls();status('Finny is thinking about your question…');thinkingTimer=setTimeout(()=>{if(dialog&&busy)status('Finny is still working on your explanation…')},9000);
    turns.push({role:'user',content:message});renderHistory();controller=new AbortController();const localController=controller;const deadline=setTimeout(()=>localController.abort(),210000);
    if(/\b(point|show|where|find)\b/i.test(message))showReferences(message,'');
    try{
      const response=await fetch('/chat',{method:'POST',redirect:'error',cache:'no-store',headers:{Authorization:'Bearer '+S.token,'Content-Type':'application/json'},body:JSON.stringify({message,lesson_id:scope.id,focus:focus(),app_focus:privateAppFocus(message)}),signal:localController.signal});
      const data=await response.json();if(!response.ok)throw new Error(typeof data.detail==='string'?data.detail:'Finny could not answer. Please try again.');if(typeof data.reply!=='string'||!data.reply.trim())throw Error('Finny returned an incomplete answer. Please try again.');
      syncLesson();if(version!==generation||!dialog||requestStamp!==stepStamp)return;
      clearTimeout(thinkingTimer);trial=data.allowance||trial;playSfx('chat');turns.push({role:'assistant',content:data.reply,id:data.response_id,accurate:null});count=data.message_count;renderHistory();showReferences(message,data.reply);busy=false;updateControls();
      if(mode==='voice'&&running)await speak(data,version);else status(trial?.trial&&trial.remaining===0?'Get parent approval to continue chatting with Finny.':'Ask a follow-up whenever you like.');
    }catch(e){if(version!==generation||!dialog)return;clearTimeout(thinkingTimer);busy=false;running=false;api('/chat/allowance').then(a=>{if(dialog){trial=a;updateControls()}}).catch(()=>{});status(e.name==='AbortError'?'Request paused or timed out. Refresh the history before retrying.':'Finny could not reply: '+e.message);updateControls()}finally{clearTimeout(deadline)}
  }
  function submit(e){e.preventDefault();if(busy||loading||(trial?.trial&&trial.remaining===0))return;const field=dialog.querySelector('#companion-question'),text=field.value.trim();if(!text)return;field.value='';request(text)}
  function prompt(text){const field=dialog?.querySelector('#companion-question');if(field){field.value=text;field.focus()}}
  async function start(){
    if(!Recognition||running||busy||loading)return;
    if(!chosenVoice){status('No speaking voice is available yet. Try Type to Finny.');return}
    running=true;
    try{const AC=window.AudioContext||window.webkitAudioContext;if(AC){audioCtx ||= new AC();await audioCtx.resume()}}catch(_){}
    listen();
  }
  function listen(){
    if(!dialog||!running||mode!=='voice')return;
    if(trial?.trial&&trial.remaining===0){stop('Get parent approval to continue chatting with Finny.');return}
    const version=generation;let finalText='',failed=false;
    const r=new Recognition();recognition=r;r.lang='en-US';r.continuous=false;r.interimResults=true;
    r.onstart=()=>{if(recognition!==r)return;status('Listening… speak naturally.');playSfx('listen');updateControls();listeningTimer=setTimeout(()=>r.stop(),25000)};
    r.onresult=e=>{if(recognition!==r||version!==generation)return;let interim='';for(let i=e.resultIndex;i<e.results.length;i++){const text=e.results[i][0].transcript;if(e.results[i].isFinal)finalText+=' '+text;else interim+=text}const el=dialog?.querySelector('#voice-transcript');if(el)el.textContent=(finalText+' '+interim).trim();if(finalText.trim())r.stop()};
    r.onerror=e=>{if(recognition!==r)return;failed=true;running=false;const messages={'not-allowed':'Microphone access was denied. Allow it in your browser, then try again.','audio-capture':'No microphone is available. Connect one or use Type to Finny.','network':'The browser’s speech service could not connect. Try again or use Type to Finny.','no-speech':'I didn’t catch that. Press Start conversation to try again.'};status(messages[e.error]||'Voice input stopped. Try again or use Type to Finny.');updateControls()};
    r.onend=()=>{if(recognition!==r||version!==generation)return;clearTimeout(listeningTimer);recognition=null;updateControls();if(failed||!running)return;if(finalText.trim())request(finalText.trim().slice(0,2000));else{running=false;status('I didn’t catch that. Press Start conversation to try again.');updateControls()}};
    try{r.start()}catch(e){recognition=null;running=false;status('Microphone could not start. Try again or use Type to Finny.');updateControls()}
  }
  async function speak(data,version,resumeListening=true){
    status('Preparing Finny’s voice…');const choice=voiceList.find(v=>v.id===chosenVoice);
    const done=()=>{if(version!==generation||!dialog)return;stopMedia();if(running){if(resumeListening){status('Your turn…');listen()}else{running=false;status('Finished reading.');updateControls()}}};
    try{
      if(choice?.source==='neural'){
        controller=new AbortController();const response=await fetch('/chat/'+data.response_id+'/speech',{method:'POST',headers:{Authorization:'Bearer '+S.token,'Content-Type':'application/json'},body:JSON.stringify({voice:chosenVoice}),signal:controller.signal});
        if(version!==generation||!running)return;
        if(!response.ok){const error=await response.json().catch(()=>({}));throw new Error(typeof error.detail==='string'?error.detail:'Finny’s natural voice could not play. Please retry.')}
        const speech=await response.json();speechCues=speech.cues||[];activeCue=-1;dialog.querySelector('#finny-followalong').innerHTML=speechCues.map((c,i)=>`<span data-cue="${i}">${esc(c.text)} </span>`).join('');
        const blob=new Blob([Uint8Array.from(atob(speech.audio),c=>c.charCodeAt(0))],{type:'audio/wav'});if(version!==generation||!running)return;
        audioUrl=URL.createObjectURL(blob);audio=new Audio(audioUrl);audio.ontimeupdate=followAlong;audio.onended=done;audio.onerror=()=>{if(version===generation)stop('Audio playback failed. Try another voice.')};
        if(audioCtx){const source=audioCtx.createMediaElementSource(audio);analyser=audioCtx.createAnalyser();analyser.fftSize=256;source.connect(analyser);analyser.connect(audioCtx.destination);const wave=new Uint8Array(analyser.fftSize);const tick=()=>{if(!audio||audio.paused){mouth(false);return}analyser.getByteTimeDomainData(wave);const rms=Math.sqrt(wave.reduce((n,v)=>n+Math.pow((v-128)/128,2),0)/wave.length);mouth(rms>.025);animation=requestAnimationFrame(tick)};audio.onplaying=()=>{if(version!==generation)return;document.body.classList.add('finny-speaking');status('Finny is speaking. You can interrupt.');watchInterruption(version,resumeListening);tick()};}
        else audio.onplaying=()=>{if(version!==generation)return;document.body.classList.add('finny-speaking');status('Finny is speaking. You can interrupt.');watchInterruption(version,resumeListening);mouth(true)};
        await audio.play();
      }else{throw new Error('Finny’s natural voice is not ready. Set up the voice, then reopen Finny.')}
    }catch(e){if(version===generation&&dialog)stop(e.message||'Voice playback failed. Try Type to Finny.')}
  }
  function followAlong(){
    if(!audio||!dialog)return;const index=speechCues.findIndex(c=>audio.currentTime>=c.start&&audio.currentTime<c.end);if(index===activeCue)return;activeCue=index;
    dialog.querySelectorAll('[data-cue]').forEach((el,i)=>{el.classList.toggle('finny-spoken',i===index);if(i===index)el.scrollIntoView({block:'nearest'})});
  }
  function watchInterruption(version,enabled){
    if(!enabled||!Recognition||!running||barge)return;
    const r=new Recognition();barge=r;r.lang='en-US';r.continuous=false;r.interimResults=true;let accepted='',interrupted=false;
    r.onresult=e=>{
      if(barge!==r||version!==generation)return;let text='',final=false;
      for(let i=e.resultIndex;i<e.results.length;i++){text+=' '+e.results[i][0].transcript;final ||= e.results[i].isFinal}
      text=text.trim();const words=text.toLowerCase().match(/[a-z]+/g)||[];
      const spoken=(speechCues[activeCue]?.text||speechCues.map(c=>c.text).join(' ')).toLowerCase();
      const echo=words.length&&words.filter(w=>spoken.includes(w)).length/words.length>.75;
      if(!interrupted&&(words.length<2||echo)&&!/^(finny|stop|wait|hold on)\b/i.test(text))return;
      if(!interrupted){interrupted=true;audio?.pause();dialog?.querySelectorAll('.finny-spoken').forEach(el=>el.classList.remove('finny-spoken'));mouth(false);document.body.classList.remove('finny-speaking');status('I’m listening—go ahead.');}
      accepted=text;dialog.querySelector('#voice-transcript').textContent=text;if(final)r.stop();
    };
    r.onend=()=>{if(barge!==r||version!==generation)return;barge=null;if(interrupted&&accepted){stopMedia();if(/^(stop|wait|hold on)[.!?]?$/i.test(accepted)){stop('Paused. Start again whenever you’re ready.')}else if(/^finny[.!?]?$/i.test(accepted)){listen()}else request(accepted.slice(0,2000))}else if(audio&&!audio.paused&&running)watchInterruption(version,enabled)};
    r.onerror=()=>{if(barge!==r)return;barge=null;if(interrupted){running=false;status('Use Interrupt & speak to try again.');updateControls()}};
    try{r.start()}catch(_){barge=null;status('Finny is speaking. Press Interrupt & speak to jump in.')}
  }
  async function replay(){const answer=[...turns].reverse().find(t=>t.role==='assistant');if(!answer||busy)return;stop('Preparing voice…');try{const AC=window.AudioContext||window.webkitAudioContext;if(AC){audioCtx ||= new AC();await audioCtx.resume()}}catch(_){}running=true;updateControls();await speak({reply:answer.content,response_id:answer.id},generation,false)}
  function interrupt(){if(!dialog)return;stop('Your turn…');running=true;listen()}
  function stillConversation(host,token,stamp){return dialog===host&&S.token===token&&stepStamp===stamp}
  async function rate(id,accurate){
    const host=dialog,token=S.token,stamp=stepStamp;
    try{await api('/chat/'+id+'/accuracy','POST',{accurate});if(!stillConversation(host,token,stamp))return;const t=turns.find(t=>t.id===id);if(t)t.accurate=accurate;renderHistory()}catch(e){if(stillConversation(host,token,stamp))status(e.message)}
  }
  async function checkin(rating){
    const host=dialog,token=S.token,stamp=stepStamp,milestone=Math.floor(count/5)*5;
    try{await api('/chat/conversation-feedback','POST',{lesson_id:scope.id,milestone,rating});if(!stillConversation(host,token,stamp))return;checkins=checkins.filter(c=>c.milestone!==milestone);checkins.push({milestone,rating});renderHistory()}catch(e){if(stillConversation(host,token,stamp))status(e.message)}
  }
  async function clear(){
    if(!dialog||loading||!confirm('Clear this saved conversation and its ratings?'))return;
    stop('Clearing chat…');const host=dialog,token=S.token,stamp=stepStamp;loading=true;updateControls();
    try{await api('/chat/history'+query(),'DELETE');if(!stillConversation(host,token,stamp))return;turns=[];count=0;checkins=[];renderHistory();status('Chat cleared.')}
    catch(e){if(stillConversation(host,token,stamp))status(e.message)}
    finally{if(stillConversation(host,token,stamp)){loading=false;updateControls()}}
  }
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&dialog)stop('Conversation paused while you are away.')});
  window.addEventListener('pagehide',()=>stop());
  return {open,close,minimize,point,setMode,start,stop,interrupt,chooseVoice,submit,prompt,rate,checkin,clear,replay};
})();
function finnyLessonHelp(title){return `<section class="finny-lesson-help" aria-label="Finny lesson help">${finnyImage('finny-help-icon')}<div><strong>${typeof isAdult==='function'&&isAdult()?'Adult Finny · lesson support':'Finny is here for this lesson'}</strong><p>Stuck on a word, example, or decision? Talk it through.</p></div><div class="finny-help-actions"><button class="button secondary small" onclick="Finny.open('text')">Type to Finny</button><button class="button small" onclick="Finny.open('voice')">Talk with Finny</button></div></section>`}
