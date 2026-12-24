/* Screen awareness is limited to visible UI; never read passwords, birthdays or private notes. */
window.FinnyPresence = (() => {
  const roles={Learn:['Lesson guide','📖'],Simulation:['Simulation partner','🧭'],Tracker:['Planning coach','📝'],Friends:['Team cheerleader','🤝'],Badges:['Achievement coach','🏅'],Finny:['Money coach','🌱'],Profile:['Account guide','⚙'],Store:['Reward guide','🎁'],Welcome:['Welcome guide','👋'],Preview:['Lesson guide','📖'],'Account setup':['Setup guide','👋']};
  let action='';
  function page(){if(S.status?.status!=='ready')return S.preview?'Preview':document.getElementById('date-of-birth')?'Account setup':'Welcome';return S.lesson||S.videoLesson?'Learn':S.view||'Learn'}
  function context(question=''){
    const p=page(),visible=[];
    const match=window.FinnyGuide?.related(question,'')[0];
    if(match)visible.push('Matching on-screen target for this question: '+match.text.slice(0,190));
    const video=S.videoLesson?videoInfo(S.videoLesson):null;
    if(video){
      visible.push('Current screen: lesson video — '+video.lesson.title);
      const player=document.getElementById('lesson-video-element');
      if(player)visible.push('Video is '+(player.paused?'paused':'playing')+'. Video images and audio are not available to Finny.');
    }
    if(S.lesson)visible.push('Current lesson: '+S.lesson.title+'; stage: '+S.phase);
    // Use the same visible elements for context and pointing so their names agree.
    for(const label of window.FinnyGuide?.labels()||[])if(!visible.includes(label))visible.push(label);
    if(p==='Simulation'&&S.sim){const s=S.sim;visible.push('Fictional simulation day: '+s.day,'Virtual checking: '+s.accounts.checking,'Virtual savings: '+s.accounts.savings,'Virtual debt: '+s.debt,'Virtual investments: '+s.invested)}
    // Labels only on account/profile pages. No form values, usernames or emails.
    const selectors=p==='Profile'||p==='Account setup'||p==='Welcome'?'button,label,h2,h3':'.tiny-stat,.balance-mini>div,.panel-title,.pageheading,.sim-controls,.tabs button,.practice-header h1,.practice-prompt,.practice-metric,.world-wallet,.world-receipt,.tracker-stat,.stat-label,form label,form button,.aside-link,.store-filters button,.store-item h3';
    document.querySelectorAll('#root '+selectors.split(',').join(',#root ')).forEach(el=>{
      if(!el.getClientRects().length||el.closest('.finny-lesson-help,.finny-screen-help'))return;
      const clone=el.cloneNode(true);clone.querySelectorAll('input,textarea,select').forEach(n=>n.remove());
      let text=clone.textContent.trim().replace(/\s+/g,' ').slice(0,190);
      if(!text||/@|password|date of birth|username|email|sign out/i.test(text))return;
      if(p==='Simulation'){
        const field=el.querySelector('input[type=number],input[type=range]');
        if(field&&Number.isFinite(Number(field.value)))text+=': '+field.value;
        const select=el.querySelector('select');if(select)text+=': '+(select.selectedOptions[0]?.textContent||'').slice(0,60);
      }
      if(!visible.includes(text)&&visible.length<35)visible.push(text);
    });
    return {page:p,section:p==='Simulation'?S.simtab||'All accounts':S.lesson?.title||video?.lesson?.title||S.preview?.title||'',visible,action};
  }
  function update(){
    const p=page(),[role,symbol]=roles[p]||roles.Learn;
    const floating=document.querySelector('.finny-floating');if(floating){floating.dataset.finnyRole=p.toLowerCase().replace(/\s/g,'-');floating.setAttribute('aria-label','Finny · '+role);}
    const button=document.getElementById('finny-mascot');if(button){button.title='Ask Finny · '+role;button.setAttribute('aria-label','Ask Finny · '+role)}
    let badge=document.getElementById('finny-role');if(!badge&&button){badge=document.createElement('span');badge.id='finny-role';badge.setAttribute('aria-hidden','true');button.append(badge)}if(badge)badge.textContent=symbol;
    const bubble=document.getElementById('mascot-speech');if(bubble)bubble.textContent=role+' · Ask me about this screen';
    // A compact entry point belongs to every main tab; lessons already have one.
    const host=document.querySelector('#root .page');
    if(host&&!host.querySelector('.finny-screen-help')&&p!=='Finny'){
      const help=document.createElement('section');help.className='finny-screen-help';help.setAttribute('aria-label','Finny screen help');
      help.innerHTML=`<span aria-hidden="true">${symbol}</span><div><strong>Finny · ${role}</strong><small>I can explain this screen and show you where to look.</small></div><button class="tinybtn" onclick="Finny.open('text')">Ask Finny</button><button class="tinybtn" onclick="Finny.open('voice')">Talk</button>`;host.prepend(help);
    }
  }
  document.addEventListener('click',e=>{const el=e.target.closest('#root button');if(!el||el.closest('.finny-screen-help,.finny-lesson-help'))return;const label=(el.getAttribute('aria-label')||el.textContent).trim();action=/@|password|email|username/i.test(label)?'Used a control on this screen':label.slice(0,160)});
  new MutationObserver(update).observe(document.getElementById('root'),{childList:true,subtree:true});
  update();return {page,context};
})();
