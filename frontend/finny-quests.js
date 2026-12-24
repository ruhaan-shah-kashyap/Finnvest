/* Visual missions derived from saved app state. No extra currency or XP. */
window.FinnyQuests = (() => {
  function items(kind, state){
    if(kind==='simulation')return [
      {label:'Build a savings cushion',hint:'Move some pretend money into savings.',done:Number(state.accounts?.savings)>0,target:'transfer'},
      {label:'Watch a week unfold',hint:'Advance to day 7 and compare your balances.',done:Number(state.day)>=7,target:'time'},
      {label:'Explore a full month',hint:'Reach day 30 to see how time changes the plan.',done:Number(state.day)>=30,target:'time'}
    ];
    if(kind==='tracker')return [
      {label:'Map your starting point',hint:'Add an account nickname and an estimated balance.',done:!!state.accounts?.length,target:'account'},
      {label:'Give savings a purpose',hint:'Create a savings bucket with a target.',done:!!state.goals?.length,target:'goal'},
      {label:'Plan everyday spending',hint:'Add an expense estimate to your monthly plan.',done:!!state.expenses?.length,target:'expense'},
      {label:'Build a savings habit',hint:'Set a recurring reminder for a bucket.',done:!!state.recurrences?.length,target:'reminder'}
    ];
    return [];
  }
  function panel(kind,state){
    const missions=items(kind,state),done=missions.filter(m=>m.done).length;
    const tier=done===missions.length?'Trail complete':done>=2?'Building momentum':'Getting started';
    return `<section class="finny-quest-panel" aria-label="${kind==='tracker'?'Tracker':'Simulation'} missions"><div class="row between"><div><span class="eyebrow">${kind==='tracker'?'YOUR PLANNING TRAIL':'SIMULATION EXPLORER'}</span><h2>${tier}</h2></div><span class="tag">${done} / ${missions.length} missions</span></div><progress max="${missions.length}" value="${done}" aria-label="Completed missions"></progress><div class="finny-quest-grid">${missions.map(m=>`<button class="finny-quest ${m.done?'is-complete':''}" onclick="FinnyQuests.point('${m.target}')"><span aria-hidden="true">${m.done?'✓':'◇'}</span><strong>${m.label}</strong><small>${m.done?'Complete · ':''}${m.hint}</small><span class="quest-link">Show me →</span></button>`).join('')}</div><p class="footnote">${kind==='tracker'?'Progress follows your saved entries. Log only what actually happened.':'Missions use pretend money and your current simulation. Restarting the simulation resets this trail.'} These missions do not change XP or balances.</p></section>`;
  }
  const selectors={transfer:'form[onsubmit*="/sim/transfer"]',time:'.sim-controls',account:'form[onsubmit*="t15AddAccount"]',goal:'form[onsubmit*="t15AddGoal"]',expense:'form[onsubmit*="t15AddExpense"]',reminder:'form[onsubmit*="t15AddRecurring"]'};
  let highlighted=null,timer=null;
  function point(target){
    if(target==='transfer'&&S.simtab!=='All accounts')simTab('All accounts');
    const el=document.querySelector(selectors[target]||'nosuchtarget');if(!el)return;
    clearTimeout(timer);highlighted?.classList.remove('quest-target');highlighted=el;
    el.classList.add('quest-target');el.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'center'});
    timer=setTimeout(()=>{highlighted?.classList.remove('quest-target');highlighted=null},5000);
  }
  function lessonTrail(path){
    const lessons=(path||[]).flatMap(u=>u.lessons||[]),completed=lessons.filter(l=>l.state==='completed').length;
    return `<section class="finny-learning-trail" aria-label="Learning journey"><span aria-hidden="true">🌱</span><div><strong>Your learning journey · ${completed} / ${lessons.length} lessons</strong><progress value="${completed}" max="${Math.max(1,lessons.length)}" aria-label="Completed lessons"></progress><small>${completed===lessons.length?'Journey complete — revisit any lesson to keep practicing.':`${Math.min(10-(completed%10),lessons.length-completed)} more to your next ten-lesson milestone.`}</small></div></section>`;
  }
  return {panel,items,point,lessonTrail};
})();
