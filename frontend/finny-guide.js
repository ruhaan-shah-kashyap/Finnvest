/* Ground pointers in the rendered screen. Never use model-generated selectors. */
window.FinnyGuide = (() => {
  let target=null, badge=null;
  const ignored=new Set('a an the is are was were be been being do does did can could would should will shall i me my we our you your it its they their them this that these those of on in to for from with about and or but if so as at by what why how when where which explain explanation please help understand mean means need needs anything thing things lesson step another simpler simple relate related tell show point finny'.split(' '));
  const aliases={balances:'balance',cost:'price',costs:'price',prices:'price',saving:'save',savings:'save',saved:'save',spending:'spend',spent:'spend',borrowing:'debt',borrow:'debt',loans:'debt',loan:'debt',budgets:'budget',budgeting:'budget',avatars:'avatar',friends:'friend',frames:'frame',titles:'title',accents:'accent',expenses:'expense',reminders:'reminder',contributions:'contribution',accounts:'account',buckets:'bucket',goals:'goal',badges:'badge',rewards:'reward',transfers:'transfer',fees:'fee',earning:'income',earn:'income',earnings:'income'};
  function words(text){return [...new Set((text.toLowerCase().match(/[a-z]+/g)||[]).filter(w=>w.length>2&&!ignored.has(w)).map(w=>aliases[w]||w))]}
  function rank(question,reply,items){
    const terms=words(question),answer=words(reply);
    const generic=/\b(this step|this part|this screen|current step|current screen|where.*start)\b/i.test(question);
    return items.map((item,index)=>{const tokens=words(item.text+' '+(item.label||'')),hits=terms.filter(w=>tokens.includes(w));return {...item,index,score:(terms.length&&hits.length===terms.length?100:0)+hits.length*10+answer.filter(w=>tokens.includes(w)).length*.1,matched:hits.length>0||(generic&&index===0)}})
      .filter(x=>x.matched).sort((a,b)=>b.score-a.score).filter((x,_,all)=>all[0].score<100||x.score>=100).slice(0,2);
  }
  function candidates(){

    const selectors=['.teaching-text','.practice-prompt','.quiz-center>h1','.practice-header h1','.preview-page h1','.takeaway','.quiz-bottom button','.preview-page .button','.practice-widget button:not(.practice-option)','.practice-widget label','.practice-widget .card-note','.practice-event h2','.practice-money-row>div','.practice-mini-chart','.practice-outline','.finny-screen-help strong','.finny-lesson-help strong','.video-layout aside h2','.video-layout aside button','.video-head button','.video-player','.teaching-text','.practice-prompt','.practice-event p','.world-notification p','.takeaway p','.practice-calculator-grid label','.practice-alloc-grid label','.world-envelope label','.practice-form-grid label','.practice-metric','.world-wallet','.world-receipt','.practice-header>p','.practice-drag strong','.quiz-center>h1','.video-layout aside .card-note','.preview-page h1','.preview-page .takeaway'];
    if(!S.lesson&&!S.videoLesson&&!(S.status?.status!=='ready'&&S.preview))selectors.push('.tracker-stats .eyebrow','.tiny-stat','.balance-mini>div','.panel-title','.sim-controls button','.tabs button','form label','form button','.aside-link','.store-filters button','.store-item h3','.side-nav button','.tracker-stat','.stat-label','button','label','h1','h2','h3','.finny-quest strong','.bucket .row.between','.spending-bars strong');
    const seen=new Set();return selectors.flatMap(selector=>Array.from(document.querySelectorAll('#root '+selector))).filter(el=>{
      if(seen.has(el)||!el.getClientRects().length)return false;seen.add(el);return true;
    }).map(element=>{const clone=element.cloneNode(true);clone.querySelectorAll('input,textarea,select').forEach(n=>n.remove());let label='';
      if(element.matches('.finny-lesson-help strong,.finny-screen-help strong'))label='Lesson guide Finny help';
      else if(element.matches('.takeaway'))label='Key takeaway remember summary';
      else if(element.matches('.teaching-text'))label=(S.lesson&&S.card===(S.lesson.content?.sections||[]).length)?'Worked example':'Lesson explanation text';
      else if(element.matches('.practice-mini-chart'))label='Chart graph';
      return {element,label,text:(element.matches('.video-player')?'Lesson video player':element.getAttribute('aria-label')||clone.textContent).trim()}}).filter(x=>x.text&&!/@|password|date of birth|username|email/i.test(x.text));
  }
  function related(question,reply){return rank(question,reply,candidates()).map(item=>{
    const sentences=item.text.match(/[^.!?]+[.!?]?/g)||[item.text];
    const excerpt=rank(question,reply,sentences.map(text=>({text})))[0]?.text.trim()||item.text;
    return {...item,excerpt:excerpt.length>230?excerpt.slice(0,227)+'…':excerpt};
  })}
  function clear(){target?.classList.remove('finny-pointed');target=null;badge?.remove();badge=null}
  function position(){
    if(!target?.isConnected){clear();return}const r=target.getBoundingClientRect();
    if(badge){badge.hidden=r.bottom<0||r.top>innerHeight;badge.style.left=Math.max(8,Math.min(innerWidth-180,r.left))+'px';badge.style.top=Math.max(8,Math.min(innerHeight-35,r.top-31))+'px'}
  }
  function point(item){
    clear();if(!item?.element?.isConnected)return false;target=item.element;target.classList.add('finny-pointed');
    target.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
    badge=document.createElement('div');badge.className='finny-point-label';badge.textContent='↓ Finny: look here';badge.setAttribute('aria-hidden','true');document.body.append(badge);position();return true;
  }
  window.addEventListener('scroll',position,true);window.addEventListener('resize',position);
  return {related,point,clear,rank,labels:()=>candidates().map(x=>x.text.replace(/\s+/g,' ').slice(0,190)).slice(0,28)};
})();
