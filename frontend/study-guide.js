/* Editorial, offline concept cards; never presented as AI-generated answers. */
'use strict';
// Generated from app/content/academy_reference.json; checked for parity.
const FINNY_STUDY_CONCEPTS=[
  [
    "Budget",
    "A plan for distributing available money among needs, wants and future goals.",
    "In a fictional $30 budget, $12 for food and $10 for transport leaves $8."
  ],
  [
    "Saving goal",
    "An amount set aside over time for a specific purpose.",
    "Saving $6 per week reaches a fictional $48 target in eight weeks."
  ],
  [
    "Opportunity cost",
    "The value of the next-best alternative given up when making a choice.",
    "If a fictional student chooses a $4 snack rather than a $4 notebook, the notebook is the alternative forgone."
  ],
  [
    "Unit price",
    "The price per unit of an item, useful for comparing package sizes.",
    "Three pencils for $3.60 cost $1.20 each. Six for $6.60 cost $1.10 each. Compare whether the quantity is needed."
  ],
  [
    "Interest",
    "Money paid or earned for the use of money over time. Simple interest is principal × rate × time.",
    "In a math example, $200 at 2% simple interest for one year yields $4 of interest."
  ],
  [
    "Emergency reserve",
    "Money set aside to help absorb unexpected costs.",
    "A fictional $90 reserve used for a $25 repair has $65 remaining."
  ],
  [
    "Financial security",
    "Protecting private information and recognizing misleading requests.",
    "A message asking for a password is suspicious. Pause and verify through a known official channel or trusted adult."
  ],
  [
    "Risk and uncertainty",
    "An outcome may differ from an expectation. A plan should acknowledge that assumptions can change.",
    "A fictional price rises from $20 to $24. Recalculate the plan."
  ],
  [
    "Cash flow",
    "The money coming in and going out of a plan over a period.",
    "A fictional project receives $45 and spends $28 in a week; net cash flow is $17."
  ],
  [
    "Fixed and variable costs",
    "A fixed cost stays constant over a specified period; a variable cost changes with activity.",
    "A fictional $10 room rental stays fixed while $2 per worksheet varies with quantity."
  ],
  [
    "Needs and wants",
    "Needs support essentials; wants are optional preferences. The distinction can depend on circumstances.",
    "A fictional student compares transport to an event with an optional souvenir."
  ],
  [
    "Net worth",
    "Assets minus liabilities at a given point in time. It is different from cash flow.",
    "A fictional person has assets worth $250 and liabilities of $40. Net worth is $210."
  ],
  [
    "Percent change",
    "The change divided by the starting value, expressed as a percentage.",
    "A fictional item rises from $20 to $25. The increase of $5 is 25% of $20."
  ],
  [
    "Inflation",
    "A broad rise in prices over time reduces what a fixed amount can buy. One price change alone does not establish an economy-wide rate.",
    "In a simplified fictional basket, the same items cost $50 then $55: the basket price rises 10%."
  ],
  [
    "Receipts and records",
    "A receipt records a transaction. Comparing records with a plan helps find differences or errors.",
    "A fictional record says $8 but a receipt says $6. Check the difference rather than assuming either is correct."
  ],
  [
    "Compound interest",
    "In a simplified math model, interest is added to the principal before subsequent periods; assumptions determine the result.",
    "A fictional $100 balance grows by 10% in each of two periods: $110, then $121."
  ],
  [
    "Fees",
    "A fee is a charge for a service or transaction; it changes the total cost.",
    "A fictional $12 activity with a $3 service charge has a total cost of $15."
  ],
  [
    "Short-term and long-term goals",
    "A goal identifies an outcome, an amount or other measure, and a timeframe. Plans can be revised.",
    "A fictional class plans a $36 project in six weeks by setting aside $6 per week."
  ]
];
function finnyStudyGuide(){
  return '<section class="panel finny-study-guide"><div class="study-heading"><div><h2>Study guide</h2><p>Quick explanations and fictional examples, available even when the local AI is offline.</p></div><span class="study-local">Written reference</span></div><label for="study-search">Find a concept</label><input id="study-search" class="field" type="search" maxlength="100" placeholder="Try budget, interest, or security" oninput="filterStudyGuide(this.value)"><div id="study-concept-list">'+studyConceptList('')+'</div><button class="button secondary" onclick="navigate(\'Practice\')">Practice these concepts</button></section>';
}
function studyConceptList(query){
  const term=String(query||'').trim().toLocaleLowerCase();
  const matches=FINNY_STUDY_CONCEPTS.filter(entry=>entry.some(v=>v.toLocaleLowerCase().includes(term)));
  return '<p class="study-results" role="status">'+matches.length+' concept'+(matches.length===1?'':'s')+'</p>'+
    (matches.length?matches.map(([title,definition,example])=>'<details class="study-concept"><summary>'+escapeHtml(title)+'</summary><p>'+escapeHtml(definition)+'</p><p><strong>Example:</strong> '+escapeHtml(example)+'</p></details>').join(''):'<p>No matching concept. Try another search.</p>');
}
function filterStudyGuide(query){const list=document.getElementById('study-concept-list');if(list)list.innerHTML=studyConceptList(query);}

async function refreshFinnyRuntimeStatus(){
  const token=S.token,node=document.getElementById('finny-runtime-status');
  if(!node)return;
  const current=()=>S.token===token&&S.view==='Finny'&&document.getElementById('finny-runtime-status')===node;
  try{
    const result=await api('/chat/status');
    if(!current())return;
    node.textContent=result?.available===true?'Local AI is ready. '+String(result.message||''):'Local AI is unavailable. The written study guide below still works.';
  }catch(e){if(current())node.textContent='Could not check the local AI. The written study guide below still works.';}
}
