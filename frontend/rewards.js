/* Finnvest 1.5: server-tracked daily mission, cosmetic previews and achievement feedback. */
'use strict';
let dailyFetching = false;
async function loadDailyMission(){
  const box=document.getElementById('daily-challenge-card');
  if(!box||box.dataset.loading||dailyFetching)return;
  box.dataset.loading='1';dailyFetching=true;
  try {const d=await api('/daily');const el=document.getElementById('daily-challenge-card');if(!el)return;
    el.innerHTML=`<div class="eyebrow">${icon('trophy',15)} &nbsp; TODAY'S CHALLENGE</div><h3>${escapeHtml(d.title)}</h3><p>${escapeHtml(d.description)}</p><div class="row between small"><strong class="lime">${d.progress}/${d.goal} lessons</strong><span>+${d.reward_xp} XP</span></div><div class="progress"><div style="width:${clamp(d.progress/d.goal*100,0,100)}%"></div></div>${d.claimed?'<span class="tag">CLAIMED TODAY</span>':d.ready?'<button class="button full" onclick="claimDailyMission()">Claim +15 XP reward</button>':'<p class="footnote">Finish a brand-new lesson to unlock this bonus.</p>'}`;
  }catch(err){const el=document.getElementById('daily-challenge-card');if(el)el.innerHTML='<p class="card-note">Daily challenge unavailable. Your lessons still work.</p>'}
  finally{dailyFetching=false}
}
async function claimDailyMission(){try{await api('/daily/claim','POST',{});S.profile=await api('/profile/me');S.error='';S.message='Daily challenge claimed! You earned 15 bonus XP.';learn();notifyReward('Daily challenge complete · +15 XP','award');}catch(err){S.error=err.message;learn()}}
const watchDaily=new MutationObserver(()=>{const el=document.getElementById('daily-challenge-card');if(el&&!el.dataset.loading)loadDailyMission()});
watchDaily.observe(document.getElementById('root'),{childList:true,subtree:true});
function notifyReward(text,glyph='sparkle'){
  playSfx('reward');FinnyCelebrate.show('reward',text);
  const node=document.createElement('div');node.className='reward-toast';node.setAttribute('role','status');node.innerHTML=`<span class="reward-glow">${icon(glyph,25)}</span><strong>${escapeHtml(text)}</strong>`;
  document.body.appendChild(node);setTimeout(()=>node.classList.add('disappear'),3200);setTimeout(()=>node.remove(),3900);
}
function rewardSample(item){
  const character=item.kind==='avatar'?item.symbol:(S.store?.items.find(x=>x.kind==='avatar'&&x.equipped)?.symbol||'🌱');
  const frameKind=item.kind==='frame'?item.code:(S.store?.items.find(x=>x.kind==='frame'&&x.equipped)?.code||'spark');
  const title=item.kind==='title'?item.name:(S.store?.items.find(x=>x.kind==='title'&&x.equipped)?.name||'Learning money skills');
  const accent=item.kind==='accent'?item.symbol:(S.store?.items.find(x=>x.kind==='accent'&&x.equipped)?.symbol||'✦');
  return `<div class="reward-profile ${safe(frameKind)}"><span class="preview-accent">${safe(accent)}</span><span class="reward-avatar">${safe(character)}</span><strong>${escapeHtml(S.profile?.username||'Finnvest learner')}</strong><small>${safe(title)}</small><span class="tag">SAMPLE PROFILE PREVIEW</span></div>`
}
function rewardCard(item){return `<article class="store-item reward-item ${item.equipped?'is-equipped':''}"><button class="reward-visual" onclick="previewReward('${item.code}')" aria-label="Preview ${safe(item.name)}"><span class="store-symbol">${safe(item.symbol)}</span><span class="reward-preview-hint">View preview</span></button><div class="eyebrow">${safe(item.kind.toUpperCase())}</div><h3>${safe(item.name)}</h3><p class="card-note">${safe(item.description)}</p><div class="row between"><strong>${item.price} virtual dollars</strong>${item.equipped?'<span class="tag">EQUIPPED</span>':item.owned?`<button class="button secondary small" onclick="storeAction('equip','${item.code}')">Equip</button>`:`<button class="button small" onclick="storeAction('buy','${item.code}')">Buy</button>`}</div></article>`}
function renderStoreV15(){const box=document.getElementById('store-content');if(!box||!S.store)return;const items=S.store.items;
  box.innerHTML=`<div class="row between"><div><h3 style="margin:0">Express your learning style</h3><p class="card-note">Virtual cosmetics only. Buy using simulated checking money, not real funds.</p></div><span class="tag">${dollars(S.store.virtual_balance)} virtual balance</span></div><div class="store-filters" role="group" aria-label="Filter store items">${['all','avatar','frame','title','accent'].map(c=>`<button class="tinybtn ${S.storeFilter===c?'active':''}" onclick="filterStore('${c}')">${c==='all'?'All rewards':c.charAt(0).toUpperCase()+c.slice(1)+'s'}</button>`).join('')}</div><div class="store-grid">${items.filter(i=>S.storeFilter==='all'||i.kind===S.storeFilter).map(rewardCard).join('')}</div><div class="reward-footer">${icon('shield',15)} No real purchases, cash-outs, random loot boxes, or XP boosts.</div>`;
}
function previewReward(code){const item=S.store?.items.find(x=>x.code===code);if(!item)return;document.getElementById('reward-modal')?.remove();const overlay=document.createElement('div');overlay.id='reward-modal';overlay.className='reward-overlay';overlay.innerHTML=`<section class="reward-modal" role="dialog" aria-modal="true" aria-label="Preview ${safe(item.name)}"><div class="row between"><div><div class="eyebrow">REWARD PREVIEW</div><h2>${safe(item.name)}</h2></div><button class="tinybtn" onclick="closeRewardPreview()" aria-label="Close preview">${icon('close',17)}</button></div>${rewardSample(item)}<p>${safe(item.description)}</p><div class="row between"><strong>${item.price} virtual dollars</strong>${item.equipped?'<span class="tag">CURRENTLY EQUIPPED</span>':`<button class="button" onclick="closeRewardPreview();storeAction('${item.owned?'equip':'buy'}','${item.code}')">${item.owned?'Equip':'Buy with virtual money'}</button>`}</div></section>`;
 overlay.addEventListener('click',e=>{if(e.target===overlay)closeRewardPreview()});document.body.appendChild(overlay);
}
function closeRewardPreview(){document.getElementById('reward-modal')?.remove()}
