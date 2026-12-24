/* Finnvest 1.5: hands-on, lesson-specific practice based on the supplied 50 lesson outlines. */
'use strict';
let P = null;
const prMoney = n => dollars(Number(n)||0);
const safe = escapeHtml;

let practiceRequest=null;
async function startPractice() {
  const lesson=S.lesson,token=S.token,seq=S.lessonLoadSeq;
  if(!lesson)return;
  if(practiceRequest?.lesson===lesson&&practiceRequest?.seq===seq&&practiceRequest?.token===token)return;
  const request=practiceRequest={lesson,token,seq};
  const current=()=>practiceRequest===request&&S.lesson===lesson&&S.token===token&&S.lessonLoadSeq===seq;
  P=null;S.phase='practice';S.error='';practiceScreen();
  try {
    const data=await api('/lessons/'+lesson.id+'/practice');
    if(!current())return;
    if(!Array.isArray(data?.tasks)||!data.tasks.length||data.tasks.some(t=>!t||!['scenario','sort','allocate','calculator','form','journey'].includes(t.type)))throw Error('The activity response is incomplete');
    P={data,index:0,completed:new Set(),sort:{},chosen:{},values:{},worked:{},journey:{},message:'',good:false};
  } catch(error) {
    if(current())S.error='Practice could not load: '+error.message+'. Try again.';
  } finally {
    if(current()){practiceRequest=null;practiceScreen()}
    else if(practiceRequest===request)practiceRequest=null;
  }
}
function prCurrent() { return P?.data?.tasks?.[P.index]; }
function prKey() { return P?.index ?? 0; }
function prState() { return P.worked[prKey()] ||= {sortDone: [], values: {}, chosen: null, touched: false, eventIndex: 0, history: [], outcome: null}; }
function prDone() { return P?.completed.has(prKey()); }
function prMark(message) { P.completed.add(prKey()); P.message = message; P.good = true; playSfx('practice'); practiceScreen();window.FinnyCelebrate?.show('small','Activity complete!'); }
function practiceScreen() {
  if (!S.lesson) return learn();
  const t=prCurrent();
  if (!P || !t) {
    root.innerHTML = `<div class="quiz-shell"><div class="quiz-top"><button class="quiz-close" onclick="exitLesson()" aria-label="Exit lesson">${icon('close',22)}</button><div class="progress"><div style="width:20%"></div></div><span class="quiz-counter">PRACTICE</span></div><main class="quiz-center"><div class="eyebrow">INTERACTIVE PRACTICE</div><h1>${practiceRequest?'Loading activity…':'Could not load this activity.'}</h1>${notice()}<button class="button" onclick="startPractice()" ${practiceRequest?'disabled':''}>Retry loading practice</button></main></div>`;
    return;
  }
  const n=P.index+1, total=P.data.tasks.length;
  const contents=({scenario:prScenario,sort:prSort,allocate:prAllocate,calculator:prCalculator,form:prForm,journey:prJourney})[t.type];
  const body=contents?contents(t):'<div>Unsupported practice type</div>';
  const pct=clamp(8 + Math.round((P.index+Number(prDone()))/total*70),0,94);
  root.innerHTML=`<div class="quiz-shell practice-shell"><div class="quiz-top"><button class="quiz-close" onclick="exitLesson()" title="Back to learning path" aria-label="Exit lesson">${icon('close',22)}</button><div class="progress"><div style="width:${pct}%"></div></div><span class="quiz-counter">SIMULATION ${n}/${total}</span></div>
  <main class="quiz-center practice-center assessment-center"><div class="assessment-layout"><div class="assessment-main">${typeof assessmentJump==='function'?assessmentJump():''}<div class="practice-header"><div class="eyebrow">HANDS-ON SIMULATION · LESSON ${S.lesson.id}</div><h1>${safe(t.title)}</h1><p>${safe(t.hint||'Try changing the inputs to see what happens.')}</p><div class="practice-outline"><strong>From your lesson plan:</strong> ${safe(P.data.original_practice)}</div></div>${body}${finnyLessonHelp(S.lesson.title)}</div>${typeof assessmentReference==='function'?assessmentReference(S.lesson,"child"):''}</div></main>
  <footer class="quiz-bottom"><div class="quiz-bottom-inner"><div class="feedback" role="status" aria-live="polite"><h3 class="${P.good?'lime':''}">${prDone()?`${icon('check',17)} Activity complete`:'Explore and finish the activity'}</h3><p>${safe(P.message || 'Your decisions affect this simulated example. No real money, accounts, or personal financial information is used.')}</p></div><button class="button" ${prDone()?'':'disabled'} onclick="practiceNext()">${n===total?'Start knowledge check':'Next activity'} ${icon('arrow',16)}</button></div></footer></div>`;
}
function practiceNext(){if(!prDone())return;if(P.index<P.data.tasks.length-1){P.index++;P.message='';P.good=false;playSfx('practice');practiceScreen()}else{playSfx('correct');S.phase='questions';S.step=1;P=null;quiz()}}
function practiceRetry(){if(!P)return;P.completed.delete(P.index);delete P.worked[P.index];P.message='Try a different approach.';P.good=false;practiceScreen()}
function prNote(msg,good=false){P.message=msg;P.good=good;practiceScreen()}
function prScenario(t) {
  const st=prState(), chosen=st.chosen;
  return `<section class="practice-widget"><div class="practice-prompt">${safe(t.prompt)}</div><div class="practice-options">${t.choices.map((v,i)=>`<button class="practice-option ${chosen===i?(v.good?'practice-correct':'practice-incorrect'):''}" ${prDone()?'disabled':''} onclick="practicePick(${i})"><span class="practice-option-num">${i+1}</span><span>${safe(v.label)}</span></button>`).join('')}</div>${chosen!==null?`<div class="practice-feedback ${t.choices[chosen].good?'ok':'retry'}">${icon(t.choices[chosen].good?'check':'info',19)}<span>${safe(t.choices[chosen].outcome)} ${t.choices[chosen].good?'': 'Try another decision to see a better outcome.'}</span></div>`:''}${prDone()?'<button class="tinybtn" onclick="practiceRetry()">Try a different choice</button>':''}</section>`;
}
function practicePick(i){const t=prCurrent();if(!t||t.type!=='scenario'||prDone())return;const st=prState();st.chosen=i;const choice=t.choices[i];if(!choice)return;if(choice.good){P.completed.add(P.index);P.message=choice.outcome;P.good=true;playSfx('practice');window.FinnyCelebrate?.show('small','Thoughtful choice!')}else{P.message=choice.outcome;P.good=false;playSfx('wrong')}practiceScreen()}

function prSort(t){
  const st=prState(), index=st.sortDone.length, card=t.items[index];
  const percent=t.items.length?Math.round(index/t.items.length*100):100;
  return `<section class="practice-widget"><div class="row between"><strong>${index} of ${t.items.length} correctly sorted</strong><span class="tag">${percent}%</span></div><div class="progress practice-progress"><div style="width:${percent}%"></div></div>${card?`<div class="practice-drag" role="button" tabindex="0" draggable="true" ondragstart="practiceDrag(event)" aria-label="Move ${safe(card.label)} to a category">${icon('wallet',20)}<strong>${safe(card.label)}</strong><small>Drag this card into a bucket, or click a bucket below.</small></div><div class="practice-bins">${t.groups.map((g,i)=>`<button type="button" class="practice-bin" ondragover="event.preventDefault()" ondrop="practiceDrop(event,${i})" onclick="practiceSortTo(${i})">${safe(g)}<span>Drop here</span></button>`).join('')}</div>`:`<div class="practice-complete">${icon('check',32)}<strong>You sorted all ${t.items.length} cards!</strong><p>You can use your understanding to answer the quiz next.</p></div>`}<div class="practice-log">${st.sortDone.slice(-5).map(x=>`<div>${icon('check',13)} <strong>${safe(x.label)}</strong><span>${safe(x.reason)}</span></div>`).join('')}</div></section>`;
}
function practiceDrag(e){if(e.dataTransfer)e.dataTransfer.setData('text/plain',String(prKey()))}
function practiceDrop(e,i){e.preventDefault();practiceSortTo(i)}
function practiceSortTo(i){const t=prCurrent();if(!t||t.type!=='sort'||prDone())return;const st=prState(),item=t.items[st.sortDone.length];if(!item)return;const answer=t.groups[i];if(answer===item.answer){st.sortDone.push(item);P.message=`Correct! ${item.reason}`;P.good=true;playSfx('correct');if(st.sortDone.length===t.items.length){P.completed.add(P.index);P.message=`All ${t.items.length} cards sorted correctly. Nice work!`;window.FinnyCelebrate?.show('reward','All cards sorted!')}}else{P.message=`Not quite. “${item.label}” belongs somewhere else. Look at what it means, then try another bucket.`;P.good=false;playSfx('wrong')}practiceScreen()}

function prAllocate(t){const st=prState();if(!st.init){for(const f of t.fields)st.values[f.name]=f.value;st.init=true}const vals=t.fields.map(f=>Number(st.values[f.name])||0),spent=vals.reduce((a,b)=>a+b,0),remaining=Number(t.total)-spent;
  return `<section class="practice-widget"><div class="practice-money-row"><div><small>Available budget</small><strong>${prMoney(t.total)}</strong></div><div><small>Allocated</small><strong>${prMoney(spent)}</strong></div><div><small>${remaining<0?'Over budget':'Unassigned'}</small><strong class="${remaining===0?'lime':remaining<0?'red':''}">${prMoney(Math.abs(remaining))}</strong></div></div><div class="practice-allocation-bars">${t.fields.map((f,i)=>`<div style="width:${clamp((Number(st.values[f.name])||0)/t.total*100,0,100)}%;background:${['#a5ff52','#f3ce77','#72bce6','#d9a6fc','#ecad7e'][i%5]}"></div>`).join('')}</div><div class="practice-alloc-grid">${t.fields.map((f,i)=>`<label>${safe(f.name)}<input class="field" type="number" min="${Number(t.minimum?.[f.name]||0)}" max="${t.total}" step="1" data-alloc="${i}" value="${st.values[f.name]}" oninput="practiceAllocInput(${i},this.value)"></label>`).join('')}</div><p class="card-note">A dollar allocated to one category cannot also go to another. Adjust the amounts and see what is left.</p><button class="button" onclick="practiceAllocFinish()">Check my budget</button>${prDone()?'<button class="tinybtn" onclick="practiceRetry()">Rebuild budget</button>':''}</section>`;
}
function practiceAllocInput(i,v){const t=prCurrent(),st=prState(),name=t.fields[i].name;st.values[name]=v;const p=document.querySelector('.practice-money-row');const spent=Object.values(st.values).reduce((n,x)=>n+(Number(x)||0),0),left=t.total-spent;if(p){p.children[1].querySelector('strong').textContent=prMoney(spent);p.children[2].querySelector('strong').textContent=prMoney(Math.abs(left));p.children[2].querySelector('small').textContent=left<0?'Over budget':'Unassigned'}const bars=document.querySelectorAll('.practice-allocation-bars>div');bars.forEach((bar,j)=>{bar.style.width=clamp((Number(st.values[t.fields[j].name])||0)/t.total*100,0,100)+'%'});}
function practiceAllocFinish(){const t=prCurrent(),st=prState(),arr=t.fields.map(f=>Number(st.values[f.name])),total=arr.reduce((a,b)=>a+b,0);if(arr.some((v,i)=>!Number.isFinite(v)||v<Number(t.minimum?.[t.fields[i].name]||0))||Math.abs(total-t.total)>.009){prNote(`Make sure every category is nonnegative and every dollar of ${prMoney(t.total)} is assigned. Currently allocated: ${prMoney(total)}.`,false);return}prMark(`You gave every dollar a job. Compare how each category changes when you rebalance your budget.`)}

const prControlValues=(t,st)=>Object.fromEntries(t.controls.map(c=>[c.key,Number(st.values[c.key]??c.value)]));
function prMetric(label,value,detail=''){return `<div class="practice-metric"><small>${safe(label)}</small><strong>${safe(value)}</strong>${detail?`<span>${safe(detail)}</span>`:''}</div>`}
function prGrowth(p,r,y){return p*Math.pow(1+r/1200,y*12)}
function prLoan(principal,annual,months){const r=annual/1200;return r===0?principal/months:principal*r/(1-Math.pow(1+r,-months))}
function prPayoff(balance,annual,payment){let n=0,interest=0;const rate=annual/1200;while(balance>.01&&n<600){const charge=balance*rate;if(charge>=payment-.00001)return null;interest+=charge;balance=Math.max(0,balance+charge-payment);n++}return {months:n,interest:interest}}
function practiceCalculate(t,v){const m=t.model, M=prMoney;let rows=[],caption='Change a control to observe the hypothetical outcome.',chart=[];const add=(a,b,d='')=>rows.push([a,b,d]);
 switch(m){
 case'income':add('Four-week gross earnings',M(v.hourly*v.hours*4),'Taxes are not deducted');add('Weekly gross',M(v.hourly*v.hours));break;
 case'unit_price': {const a=v.price1/v.size1,b=v.price2/v.size2;add('Small pack per item',M(a));add('Large pack per item',M(b));add('Third pack: $6 for 6',M(1));caption=['Small','Large','Third'][[a,b,1].indexOf(Math.min(a,b,1))]+' pack has the lowest unit price of these options.';break;}
 case'balance':add('Ending balance',M(v.opening+v.deposit-v.spent));break;
 case'pending':add('Posted balance before pending hold',M(v.opening));add('Available after hold and ATM',M(v.opening-v.hold-v.atm));caption='Pending holds can reduce the amount available before a transaction is posted.';break;
 case'subscriptions':add('Total over time',M(v.month*v.months));add('One year at this rate',M(v.month*12));break;
 case'microtransactions':add('Total this month',M(v.price*v.frequency));add('Cost over twelve months',M(v.price*v.frequency*12));break;
 case'bill_split':add('Tip',M(v.bill*v.tip/100));add('Total including tip',M(v.bill*(1+v.tip/100)));add('Each person owes',M(v.bill*(1+v.tip/100)/v.people));break;
 case'overdraft':{const short=Math.max(0,v.purchase-v.balance),fee=short&&!v.protected?v.fee:0;add('Shortfall',M(short));add('Possible fee in this fictional scenario',M(fee));add('Total amount to cover',M(short+fee));caption=v.protected?'Linked savings may help cover a shortfall; bank terms vary.':'Spending more than available can trigger fees or a declined transaction.';break;}
 case'fees':add('Monthly avoidable fees',M(v.maintenance+v.atm+v.paper));add('Annual total',M(12*(v.maintenance+v.atm+v.paper)));break;
 case'compound': {for(const y of [5,10,20]){let z=v.principal*Math.pow(1+v.rate/100,y);add('After '+y+' years',M(z));chart.push(z)}add('Rule of 72 (approx. doubling)',v.rate?Math.round(72/v.rate)+' years':'No doubling at 0%');caption='Simplified annual compounding. Actual returns and savings rates vary.';break;}
 case'inflation':add('Estimated future cart cost',M(v.cart*Math.pow(1+v.inflation/100,v.years)));add('Extra needed',M(v.cart*(Math.pow(1+v.inflation/100,v.years)-1)));break;
 case'automation':add('26 weeks with automatic transfers',M(v.weekly*26));add('Manual saving with missed weeks',M(v.weekly*(26-v.missed)));add('Difference',M(v.weekly*v.missed));break;
 case'profit':add('Revenue',M(v.price*v.units));add('Expenses',M(v.cost*v.units));add('Profit',M((v.price-v.cost)*v.units));break;
 case'paycheck':add('Gross pay',M(v.hours*v.rate));add('Illustrative withholding',M(v.hours*v.rate*v.withholding/100));add('Estimated take-home pay',M(v.hours*v.rate*(1-v.withholding/100)));caption='This is a simplified exercise, not an actual tax calculation.';break;
 case'tax_refund':{add('Illustrative tax owed',M(v.tax));add('Already paid',M(v.paid));add(v.paid>=v.tax?'Refund':'Still owing',M(Math.abs(v.paid-v.tax)));break;}
 case'credit_card':{const p=prPayoff(500,v.apr,v.payment);add('Paying full $500 balance now',M(500),'Assumes you are within the grace period');add('Fixed payment each month',M(v.payment));if(p){add('Estimated payoff time',p.months+' months');add('Estimated interest paid',M(p.interest));}else{add('Estimated payoff','Never at this payment','Monthly interest matches or exceeds payments');}caption='Simplified example with a constant APR and no new spending or fees.';break;}
 case'credit_score':{const score=clamp(Math.round(550+v.ontime*16-v.usage*1.3),300,850);add('Fictional score gauge',String(score));caption='Illustrative only. Real credit scoring formulas are proprietary and depend on many factors.';break;}
 case'loan':{const amount=prLoan(v.principal,v.apr,v.months);add(v.months+'-month payment',M(amount));add('Total interest',M(amount*v.months-v.principal));add('24-month payment',M(prLoan(v.principal,v.apr,24)));add('60-month total interest',M(prLoan(v.principal,v.apr,60)*60-v.principal));caption='Simplified fixed-rate amortization. Real loan offers include other terms.';break;}
 case'short_term_loan':{add('Total due after term',M(v.principal+v.fee));add('Fee for borrowing',M(v.fee));const annualized=v.principal?Math.round((v.fee/v.principal)*(365/v.days)*100):0;add('Illustrative annualized fee rate',annualized+'%');caption='This high-cost borrowing example is simplified, not a real loan offer or an exact APR disclosure. Compare costs and avoid relying on short-term fees.';break;}
 case'bnpl':add('Monthly stacked installments',M(v.payment*v.plans));add('If each plan has four installments',M(v.payment*v.plans*4));caption='Buy now, pay later creates scheduled obligations that can overlap.';break;
 case'market_cycle':{const a=1000*(1+v.good/100),b=1000*(1-v.bad/100);add('Fictional company A after rise',M(a));add('Fictional company B after drop',M(b));add('Equal-weight combined example',M((a+b)/2));caption='Two imaginary companies can move very differently.';break;}
 case'portfolio':add('Single stock after drop',M(1000*(1-v.drop/100)));add('Diversified fund in this example',M(1000*(1-v.indexdrop/100)));add('Illustrative difference',M(1000*(v.drop-v.indexdrop)/100));caption='Diversification does not guarantee a profit or prevent all losses.';break;
 case'retirement':{const FV=(months)=>{const r=v.rate/1200;return r?v.monthly*(Math.pow(1+r,months)-1)/r:v.monthly*months};add('Start at 18, contribute until 65',M(FV(47*12)));add('Start at 28, contribute until 65',M(FV(37*12)));add('Difference in this hypothetical model',M(FV(47*12)-FV(37*12)));caption='Constant returns are a math illustration, not guaranteed growth.';break;}
 case'insurance':{const payout=Math.min(Math.max(0,v.loss-v.deductible),v.limit);add('Insurer pays in example',M(payout));add('Your remaining loss',M(v.loss-payout));caption='Assumes the incident is covered and no exclusions apply.';break;}
 case'college':{const a=Math.max(0,v.tuition-v.aid)+v.living;add('College A yearly cost after aid + living',M(a));add('College B yearly cost after aid + living',M(12000-3000+8000));add('Difference in yearly costs',M(Math.abs(a-(12000-3000+8000))));caption='Compare tuition and living expenses, not just sticker prices.';break;}
 default:add('Result','Adjust the controls');
 }
 return {rows,caption,chart};
}
function prCalculator(t){const st=prState();if(!st.init){st.values=Object.fromEntries(t.controls.map(c=>[c.key,c.value]));st.init=true;}const values=prControlValues(t,st),res=practiceCalculate(t,values);
 return `<section class="practice-widget"><div class="practice-calculator-grid">${t.controls.map(c=>`<label><span class="row between"><strong>${safe(c.label)}</strong><span id="calcVal_${safe(c.key)}">${safe(values[c.key])}</span></span><input class="practice-range" type="range" min="${c.min}" max="${c.max}" step="${c.step}" value="${values[c.key]}" oninput="practiceSlider(${htmlJsString(c.key)},this.value)"></label>`).join('')}</div><div id="practice-calculation">${prResults(res)}</div><button class="button" onclick="practiceCalculatorFinish()">Finish exploring this simulation</button><p class="card-note">Calculations are fictional classroom examples. Move at least one slider to finish.</p></section>`;
}
function prResults(res){return `<div class="practice-metrics">${res.rows.map(([a,b,d])=>prMetric(a,b,d)).join('')}</div>${res.chart?.length?`<div class="practice-mini-chart">${res.chart.map((v,i)=>`<div><span>${prMoney(v)}</span><div style="height:${clamp(Math.round(v/Math.max(...res.chart)*110),8,110)}px"></div><small>${[5,10,20][i]} yrs</small></div>`).join('')}</div>`:''}<p class="card-note">${safe(res.caption)}</p>`}
function practiceSlider(key,v){const t=prCurrent(),st=prState();st.values[key]=Number(v);st.touched=true;const el=document.getElementById('calcVal_'+key);if(el)el.textContent=v;const out=document.getElementById('practice-calculation');if(out)out.innerHTML=prResults(practiceCalculate(t,prControlValues(t,st)))}
function practiceCalculatorFinish(){if(!prState().touched)return prNote('Move at least one slider to see how the result changes, then finish.',false);prMark('You explored how changing the numbers changes the outcome. No real account or investment was affected.')}

function prForm(t){const st=prState();return `<section class="practice-widget"><div class="practice-form-grid">${t.fields.map(f=>`<label>${safe(f.label)}${f.kind==='select'?`<select class="field" data-pr-field="${safe(f.name)}">${f.options.map(o=>`<option value="${safe(o)}">${safe(o)}</option>`).join('')}</select>`:`<input class="field" data-pr-field="${safe(f.name)}" type="${f.kind==='number'?'number':'text'}" ${f.kind==='number'?`min="${f.min??0}" max="${f.max??1e7}" step="any" value="${f.value??0}"`:`maxlength="180" placeholder="${safe(f.placeholder||'Use fictional example information')}"`} required>`}</label>`).join('')}</div><button class="button" onclick="practiceFormSubmit()">Review my practice form</button>${st.outcome?`<div class="practice-feedback ok">${icon('check',19)}<span>${safe(st.outcome)}</span></div>`:''}<p class="footnote">Use made-up examples only. Never enter real ID numbers, bank details or passwords in a practice form.</p></section>`;}
function practiceFormSubmit(){const t=prCurrent(),fields=Array.from(document.querySelectorAll('[data-pr-field]'));if(fields.some(e=>!e.value.trim()||!e.checkValidity()))return prNote('Complete each field using fictional information before continuing.',false);const v=Object.fromEntries(fields.map(e=>[e.dataset.prField,e.value]));let msg='Practice completed. You used a fictional example to apply the lesson.';if(v.target&&v.saved&&v.weeks){const weekly=(Number(v.target)-Number(v.saved))/Number(v.weeks);if(weekly>0&&Number.isFinite(weekly))msg='For this goal, you would need about '+prMoney(weekly)+' per week to meet your deadline.';else msg='Your goal is already funded in this example.'}if(v.reason)msg='That depends on the person’s circumstances: '+v.reason.slice(0,180);if(v.target&&v.target===v.source)msg='Try a different savings destination than your source account.';
 const n=S.lesson?.id;
 if(n===11)msg=`Mock ${v.kind||'account'} account “${v.nickname||'My account'}” created with ${prMoney(v.deposit)} practice dollars. Direct-deposit setup is simulated; no real account was opened.`;
 if(n===12)msg=`Mock setup completed. Practice alerts: ${v.alerts||'not set'}. Simulated two-factor authentication: ${v.twofactor||'not set'}. Never enter genuine identity documents here.`;
 if(n===24)msg=`Mock recurring transfer planned: ${prMoney(v.amount)} from “${v.source||'source'}” to “${v.target||'savings'}”. No actual money has moved.`;
 if(n===33)msg=`Sample W-4 choices saved for the exercise. Filing status: ${v.status||'practice'}. This is not a government form or personalized tax advice.`;
 if(n===42)msg=`Practice account secured using ${v.method||'a second factor'} with ${v.alerts||'security alerts'}. Your real account settings have not changed.`;
 if(n===43)msg=`Practice dispute for “${v.merchant||'fictional shop'}”, ${prMoney(v.amount)}. In real life, report suspected unauthorized transactions promptly through an official institution.`;
 const st=prState();st.outcome=msg;prMark(msg)}

function prJourney(t){const st=prState();if(!st.init){st.money={...t.starting};st.eventIndex=0;st.history=[];st.score=0;st.credit=650;st.init=true}const e=t.events[st.eventIndex];const m=st.money;const isCreditJourney=[40,50].includes(Number(S.lesson?.id));
return `<section class="practice-widget"><div class="practice-money-row"><div><small>Cash</small><strong class="${m.cash<0?'red':''}">${prMoney(m.cash)}</strong></div><div><small>Savings</small><strong>${prMoney(m.savings)}</strong></div><div><small>Debt</small><strong>${prMoney(m.debt)}</strong></div></div><div class="row between"><strong>Event ${Math.min(st.eventIndex+1,t.events.length)} of ${t.events.length}</strong><span class="tag">Net worth ${prMoney(m.cash+m.savings-m.debt)}</span></div>${isCreditJourney?`<p class="card-note">Fictional credit-health gauge: <strong>${st.credit}</strong>/850 — not a real credit score.</p>`:""}<div class="progress practice-progress"><div style="width:${st.eventIndex/t.events.length*100}%"></div></div>${e?`<div class="practice-event"><div class="eyebrow">YOUR NEXT DECISION</div><h2>${safe(e.title)}</h2><p>${safe(e.description)}</p></div><div class="practice-options">${e.choices.map((c,i)=>`<button class="practice-option" onclick="practiceJourneyChoose(${i})">${icon('arrow',16)} <span>${safe(c.label)}</span></button>`).join('')}</div>`:`<div class="practice-complete">${icon('trophy',32)}<h2>Journey complete!</h2><p>Final net worth: <strong>${prMoney(m.cash+m.savings-m.debt)}</strong>. Thoughtful decisions: <strong>${st.score}/${t.events.length}</strong>. Replay the challenge to explore different decisions.</p><button class="tinybtn" onclick="practiceRetry()">Replay simulation</button></div>`}<div class="practice-event-log">${st.history.slice(-6).map(x=>`<div><strong>${safe(x.title)}</strong><span>${safe(x.note)}</span></div>`).join('')}</div>${m.cash<0?'<div class="practice-feedback retry">Your cash balance is negative. In real life, a negative account may lead to overdrafts or declined purchases.</div>':''}</section>`;
}
function practiceJourneyChoose(i){const t=prCurrent(),st=prState(),ev=t.events[st.eventIndex];if(!ev||prDone())return;const c=ev.choices[i];if(!c)return;st.money.cash=roundPractice(st.money.cash+c.cash);st.money.savings=roundPractice(st.money.savings+c.savings);st.money.debt=Math.max(0,roundPractice(st.money.debt+c.debt));st.history.push({title:ev.title,note:c.note||c.label});if(i===0)st.score++;st.credit=clamp(st.credit+(i===0?8:-15),300,850);st.eventIndex++;P.message=c.note||'Your balances changed after this decision.';P.good=true;if(st.eventIndex>=t.events.length){P.completed.add(P.index);P.message='Simulation complete! Net worth: '+prMoney(st.money.cash+st.money.savings-st.money.debt)+'.'}practiceScreen()}
const roundPractice=n=>Math.round(n*100)/100;
