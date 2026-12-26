/* Original fictional financial-literacy exercises. No account mutations or AI dependency. */
'use strict';
const PRACTICE_CASES=Object.freeze([
  {id:'budget',topic:'Budgeting',title:'Make a weekly plan',description:'Separate needs, savings and optional spending.',steps:[
    {prompt:'A fictional student has $40. Bus fare is $12, lunch is $15 and a savings goal is $8. How much remains for optional spending?',choices:['$5','$13','$8','$35'],answer:0,explanation:'Subtract all planned amounts: 40 − 12 − 15 − 8 = 5.',tip:'A budget assigns available money to planned uses.'},
    {prompt:'A $7 optional purchase is tempting. Which change keeps the $40 plan balanced without changing the fare, lunch or savings goal?',choices:['Buy it and record nothing','Choose a $5 or less alternative','Assume next week’s money has arrived','Count savings twice'],answer:1,explanation:'The remaining amount is $5. Choosing an alternative within that amount preserves the plan.',tip:'Compare choices to the money actually available.'}
  ]},
  {id:'unit-price',topic:'Smart spending',title:'Compare two prices',description:'Use unit prices and distinguish value from total cost.',steps:[
    {prompt:'Four notebooks cost $6. Six notebooks cost $8.40. Which package has the lower cost per notebook?',choices:['Four notebooks','Both are equal','Six notebooks','There is no way to tell'],answer:2,explanation:'$6 ÷ 4 = $1.50; $8.40 ÷ 6 = $1.40. Six notebooks cost less per notebook.',tip:'Divide total price by the number of items.'},
    {prompt:'The fictional buyer only needs two notebooks. Why might the smaller package still be sensible?',choices:['Unit price is always irrelevant','The bigger package costs less in total','Buying more always saves money','The smaller package costs less overall and avoids extras'],answer:3,explanation:'Lower unit price does not guarantee lower total spending or less waste.',tip:'Consider actual needs, total cost and unit price.'}
  ]},
  {id:'goal',topic:'Saving',title:'Plan for a goal',description:'Calculate a timeline and adjust to a changed assumption.',steps:[
    {prompt:'A fictional person saves $9 per week toward a $72 goal, starting at $0. How many weeks will it take?',choices:['6','8','9','12'],answer:1,explanation:'$72 ÷ $9 = 8 weeks.',tip:'Goal amount divided by contribution gives the number of periods.'},
    {prompt:'After four weeks, $36 has been saved. The goal now costs $81. With the same $9 weekly contribution, how many more weeks are needed?',choices:['5','4','9','6'],answer:0,explanation:'$81 − $36 = $45 remaining, then $45 ÷ $9 = 5 more weeks.',tip:'When assumptions change, recalculate from the remaining amount.'}
  ]},
  {id:'emergency',topic:'Planning',title:'Handle an unexpected cost',description:'Understand unplanned expenses and flexible budgets.',steps:[
    {prompt:'A fictional household has a $120 reserve and must pay an unexpected $35 repair cost. What remains?',choices:['$155','$35','$85','$95'],answer:2,explanation:'$120 − $35 = $85. A reserve covers the expense without counting it as income.',tip:'A reserve is money set aside for future needs.'},
    {prompt:'Why is recording the repair separately from routine weekly spending helpful?',choices:['It makes the repair disappear','It distinguishes an unusual cost from repeating expenses','It changes the repair price','It guarantees that repairs never recur'],answer:1,explanation:'Separating one-off and repeating costs makes it easier to interpret the budget and plan for uncertainty.',tip:'A useful plan distinguishes predictable and uncertain costs.'}
  ]},
  {id:'security',topic:'Financial safety',title:'Spot the suspicious message',description:'Recognize pressure, impersonation and requests for secrets.',steps:[
    {prompt:'A fictional message says: “Act now! Share your password to protect your account.” What is the warning sign?',choices:['It uses ordinary words','It includes an account name','It is short','It pressures the recipient to share a secret'],answer:3,explanation:'Urgency combined with a request for a password is a strong warning sign. Legitimate services do not need your password by message.',tip:'Pause when a message creates urgency or asks for private information.'},
    {prompt:'What is a safer response to a suspicious account message?',choices:['Send the password to check','Avoid the message link and ask a trusted adult or contact the service through a known official channel','Share the message with personal details','Reply with a verification code'],answer:1,explanation:'Use a known official channel or a trusted adult rather than following an unknown message link. Keep credentials private.',tip:'Independently verify unexpected requests.'}
  ]},
  {id:'interest',topic:'Financial math',title:'Explore simple interest',description:'Practice arithmetic using a fictional fixed-rate example.',steps:[
    {prompt:'In a math example, $100 earns 3% simple interest for one year. How much interest is earned?',choices:['$3','$30','$103','$0.30'],answer:0,explanation:'$100 × 0.03 × 1 = $3. The example uses simple interest, not a real offer.',tip:'Convert the percentage to a decimal before multiplying.'},
    {prompt:'With the same principal and annual simple interest rate, how much interest is earned over two years?',choices:['$2','$103','$6','$106'],answer:2,explanation:'$100 × 0.03 × 2 = $6 of interest. $106 would be the total.',tip:'Distinguish total balance from interest earned.'}
  ]},

  {
    "id": "cash-flow",
    "topic": "Budgeting",
    "title": "Read a cash-flow calendar",
    "description": "Compare fictional inflows, outflows and timing.",
    "steps": [
      {
        "prompt": "A fictional school club receives $36 on Monday and spends $14 on supplies on Tuesday. What is its net cash flow for those two days?",
        "choices": [
          "$14",
          "$22",
          "$36",
          "$50"
        ],
        "answer": 1,
        "explanation": "$36 − $14 = $22 net inflow.",
        "tip": "Subtract outflows from inflows."
      },
      {
        "prompt": "The club begins with $10 and pays $12 before receiving $20 later that week. What does the timing show?",
        "choices": [
          "The balance is always positive",
          "The incoming $20 has already arrived",
          "The club is $2 short at payment time",
          "The bill costs $20"
        ],
        "answer": 2,
        "explanation": "At payment time, $10 available is $2 less than $12. Later income cannot be counted as already received.",
        "tip": "Check amounts in chronological order."
      },
      {
        "prompt": "Which record best helps the club understand the issue?",
        "choices": [
          "A list of transaction dates and amounts",
          "A random list of colors",
          "The last balance only",
          "A list of future guesses with no dates"
        ],
        "answer": 0,
        "explanation": "Dates and amounts reveal when funds are actually available.",
        "tip": "A cash-flow calendar records timing."
      }
    ]
  },
  {
    "id": "fixed-variable",
    "topic": "Planning",
    "title": "Compare fixed and variable costs",
    "description": "See how a fictional project budget changes with quantity.",
    "steps": [
      {
        "prompt": "A fictional project has a $12 fixed setup cost and pays $2 per packet. What is the total for 5 packets?",
        "choices": [
          "$14",
          "$10",
          "$17",
          "$22"
        ],
        "answer": 3,
        "explanation": "$12 + 5 × $2 = $22.",
        "tip": "Total = fixed cost + variable cost."
      },
      {
        "prompt": "If it makes 8 packets, what changes?",
        "choices": [
          "The setup cost rises to $16",
          "The fixed cost stays $12 and total becomes $28",
          "The total remains $22",
          "The packet cost doubles"
        ],
        "answer": 1,
        "explanation": "$12 + 8 × $2 = $28. The fixed setup cost does not depend on quantity.",
        "tip": "Hold the fixed cost constant."
      },
      {
        "prompt": "Which amount is the variable cost per packet?",
        "choices": [
          "$12",
          "$28",
          "$2",
          "$8"
        ],
        "answer": 2,
        "explanation": "Each additional packet adds $2 in this example.",
        "tip": "Look for the amount that increases with quantity."
      }
    ]
  },
  {
    "id": "receipt-check",
    "topic": "Financial safety",
    "title": "Check a transaction record",
    "description": "Find a discrepancy using fictional receipts.",
    "steps": [
      {
        "prompt": "A fictional receipt shows $4, $3 and $2 for three items. What is the total?",
        "choices": [
          "$9",
          "$8",
          "$7",
          "$11"
        ],
        "answer": 0,
        "explanation": "$4 + $3 + $2 = $9.",
        "tip": "Add each line once."
      },
      {
        "prompt": "The project record lists $11 for that transaction. What is the difference?",
        "choices": [
          "$1",
          "$20",
          "$2",
          "$9"
        ],
        "answer": 2,
        "explanation": "$11 − $9 = $2. The record and receipt differ by $2.",
        "tip": "Compare the two totals."
      },
      {
        "prompt": "What is the useful next step in this learning example?",
        "choices": [
          "Ignore the discrepancy",
          "Change the receipt to match",
          "Share private credentials",
          "Check the original entries and correct any verified mistake"
        ],
        "answer": 3,
        "explanation": "Compare the original records, clarify the source of the difference, and correct a verified error.",
        "tip": "Verify before changing a record."
      }
    ]
  },
  {
    "id": "percent-change",
    "topic": "Financial math",
    "title": "Measure price changes",
    "description": "Practice percent changes in fictional examples.",
    "steps": [
      {
        "prompt": "A fictional book price rises from $20 to $24. What is the percentage increase?",
        "choices": [
          "4%",
          "20%",
          "24%",
          "80%"
        ],
        "answer": 1,
        "explanation": "The change is $4; $4 ÷ $20 = 0.20 or 20%.",
        "tip": "Use the original amount as denominator."
      },
      {
        "prompt": "A fictional item falls from $50 to $40. What is its percentage decrease?",
        "choices": [
          "10%",
          "25%",
          "50%",
          "20%"
        ],
        "answer": 3,
        "explanation": "The decrease is $10; $10 ÷ $50 = 20%.",
        "tip": "Divide the decrease by the original amount."
      },
      {
        "prompt": "Why are a 20% increase and a 20% decrease not generally exact opposites?",
        "choices": [
          "They operate on different starting amounts",
          "Percentages have no meaning",
          "Both always add $20",
          "A decrease is impossible"
        ],
        "answer": 0,
        "explanation": "The second change applies to the new base, not the original one.",
        "tip": "Check the base for each percentage."
      }
    ]
  },
  {
    "id": "basket",
    "topic": "Financial math",
    "title": "Compare a fictional price basket",
    "description": "Distinguish price changes from purchasing power.",
    "steps": [
      {
        "prompt": "The same fictional basket costs $40 in one period and $44 in the next. How much did its cost rise?",
        "choices": [
          "$2",
          "$10",
          "$4",
          "$84"
        ],
        "answer": 2,
        "explanation": "$44 − $40 = $4.",
        "tip": "Subtract the original basket cost."
      },
      {
        "prompt": "What is that basket's percentage increase?",
        "choices": [
          "10%",
          "4%",
          "44%",
          "90%"
        ],
        "answer": 0,
        "explanation": "$4 ÷ $40 = 0.10 or 10%.",
        "tip": "Compare the change to the original price."
      },
      {
        "prompt": "What can this one fictional basket establish?",
        "choices": [
          "Every price changed by exactly 10%",
          "This is a current national inflation statistic",
          "Prices must rise next time",
          "Only that this example basket rose 10%"
        ],
        "answer": 3,
        "explanation": "One fictional basket illustrates a concept; it is not evidence of an actual national rate.",
        "tip": "Distinguish examples from measured economic data."
      }
    ]
  },
  {
    "id": "fee-comparison",
    "topic": "Smart spending",
    "title": "Compare total costs",
    "description": "Include fictional fees and quantities when comparing options.",
    "steps": [
      {
        "prompt": "A fictional workshop costs $12 plus a $3 service charge. What is the total?",
        "choices": [
          "$12",
          "$15",
          "$9",
          "$36"
        ],
        "answer": 1,
        "explanation": "$12 + $3 = $15.",
        "tip": "Include every stated cost."
      },
      {
        "prompt": "Another fictional workshop costs $16 with no extra charge. Which has the lower stated total?",
        "choices": [
          "Both are $16",
          "Neither can be compared",
          "The $12 workshop plus $3 charge",
          "The $16 workshop"
        ],
        "answer": 2,
        "explanation": "The first total is $15; the other is $16.",
        "tip": "Use total cost, not a headline amount."
      },
      {
        "prompt": "Which other detail could matter when evaluating educational value?",
        "choices": [
          "The color of the price text only",
          "Whether an option meets the actual need",
          "A distracting animation",
          "The number of advertisements"
        ],
        "answer": 1,
        "explanation": "The least expensive option is not always the most useful. Consider the relevant features and needs.",
        "tip": "Price is one part of value."
      }
    ]
  },
  {
    "id": "net-worth",
    "topic": "Financial math",
    "title": "Understand a fictional balance sheet",
    "description": "Distinguish balances, liabilities and net changes.",
    "steps": [
      {
        "prompt": "A fictional balance sheet lists $150 of assets and $30 of liabilities. What is net worth?",
        "choices": [
          "$120",
          "$180",
          "$30",
          "$150"
        ],
        "answer": 0,
        "explanation": "$150 − $30 = $120.",
        "tip": "Net worth equals assets minus liabilities."
      },
      {
        "prompt": "Assets remain $150 while liabilities increase to $50. What is net worth now?",
        "choices": [
          "$200",
          "$150",
          "$50",
          "$100"
        ],
        "answer": 3,
        "explanation": "$150 − $50 = $100.",
        "tip": "Recalculate using the new liability total."
      },
      {
        "prompt": "How is net worth different from cash flow?",
        "choices": [
          "They are the same measure",
          "Net worth is a point-in-time measure; cash flow covers a period",
          "Net worth measures only daily spending",
          "Cash flow always equals zero"
        ],
        "answer": 1,
        "explanation": "Net worth is a snapshot; cash flow measures inflows and outflows over time.",
        "tip": "Distinguish stocks from flows."
      }
    ]
  },
  {
    "id": "scenario-safety",
    "topic": "Financial safety",
    "title": "Protect private information",
    "description": "Practice recognizing unsafe information requests.",
    "steps": [
      {
        "prompt": "A fictional form asks for an account password to unlock a lesson. What is the warning sign?",
        "choices": [
          "The label is short",
          "The form has a title",
          "It asks for a private credential unrelated to learning",
          "It uses a question mark"
        ],
        "answer": 2,
        "explanation": "Learning activities should not ask for bank passwords or secret credentials.",
        "tip": "Only use made-up information in practice."
      },
      {
        "prompt": "A message claims a problem must be fixed immediately and asks for a verification code. What is a safer response?",
        "choices": [
          "Pause and check through a known channel with a trusted adult",
          "Send the code",
          "Share a screenshot with personal data",
          "Follow an unfamiliar link"
        ],
        "answer": 0,
        "explanation": "Do not share verification codes through unexpected messages; independently verify the request.",
        "tip": "Urgency is a warning sign."
      },
      {
        "prompt": "Which information belongs in a fictional budget worksheet?",
        "choices": [
          "A real account password",
          "A real bank number",
          "A private address",
          "Made-up amounts and categories"
        ],
        "answer": 3,
        "explanation": "Educational exercises use fictional amounts and categories, not personal credentials.",
        "tip": "Use only fictional examples."
      }
    ]
  }

]);

function sessionPracticeResults(){
  return typeof academySession==='function'?academySession()?.practice||{}:{};
}
function orderedPracticeCases(){
  const results=sessionPracticeResults();
  return [...PRACTICE_CASES].sort((a,b)=>{
    const rank=c=>results[c.id]?(results[c.id].score<results[c.id].total?0:2):1;
    return rank(a)-rank(b);
  });
}
function recordAcademyPractice(p){
  const entry=practiceCase(p.id),session=typeof academySession==='function'?academySession():null;
  if(!entry||!session||p.index!==entry.steps.length||p.recorded||p.answers.length!==entry.steps.length)return false;
  const score=practiceResult(p.answers,entry.steps),previous=session.practice[p.id];
  session.practice[p.id]={score:Math.max(score,previous?.score||0),total:entry.steps.length,attempts:(previous?.attempts||0)+1};
  p.recorded=true;return true;
}
function academyPracticeSummary(){
  const results=sessionPracticeResults(),entries=PRACTICE_CASES.filter(c=>results[c.id]);
  const attempted=entries.length,allCorrect=entries.filter(c=>results[c.id].score===results[c.id].total).length;
  return '<section class="studio-side-card"><h2>Practice this session</h2><p>'+attempted+' of '+PRACTICE_CASES.length+' exercises attempted; '+allCorrect+' with every question correct. This temporary summary resets when the session ends and does not award course credit.</p>'+
    (entries.length?'<div class="academy-unit-list">'+entries.map(c=>'<div class="academy-review"><div><strong>'+escapeHtml(c.title)+'</strong><p>Best '+results[c.id].score+' / '+results[c.id].total+' · '+results[c.id].attempts+' attempt(s)</p></div><button class="studio-link" onclick="openPracticeReview('+htmlJsString(c.id)+')">Practice</button></div>').join('')+'</div>':'')+
    '<button class="button secondary" onclick="navigate(\'Practice\')">Open practice studio</button></section>';
}
function openPracticeReview(id){if(typeof academyReady==='function'&&academyReady()&&practiceCase(id)){navigate('Practice');beginStudioCase(id)}}
function practiceCase(id){return PRACTICE_CASES.find(c=>c.id===id);}
function practiceResult(record,steps){return steps.reduce((score,q,i)=>score+(record[i]===q.answer?1:0),0);}
function studioPractice(){
  if(S.status?.status!=='ready')return render();
  const p=S.practiceCase,entry=p&&practiceCase(p.id);
  if(!entry)return frame('<div class="learning-studio practice-studio"><section class="studio-heading practice-heading"><h1>Practice studio</h1><p>Build confidence with interactive fictional scenarios. No real accounts, transactions or rewards.</p></section><div class="practice-cards">'+
    orderedPracticeCases().map(c=>'<article class="studio-side-card practice-card"><span class="practice-topic">'+escapeHtml(c.topic)+'</span><h2>'+escapeHtml(c.title)+'</h2><p>'+escapeHtml(c.description)+'</p><button class="button" onclick="beginStudioCase(\''+c.id+'\')">Start exercise '+icon('arrow',16)+'</button></article>').join('')+'</div></div>');
  const q=entry.steps[p.index];
  const top='<button class="studio-link" onclick="leaveStudioCase()">← All exercises</button><div class="practice-topic">'+escapeHtml(entry.topic)+'</div><h1>'+escapeHtml(entry.title)+'</h1>';
  if(!q){
    const score=practiceResult(p.answers,entry.steps);
    return frame('<div class="learning-studio practice-studio"><section class="studio-side-card practice-session">'+top+'<h2>Exercise complete</h2><div class="practice-score">'+score+' / '+entry.steps.length+'</div><p>'+(score===entry.steps.length?'You answered every question correctly.':'Review the explanations, then try again.')+'</p>'+entry.steps.map((item,i)=>'<div class="practice-explanation"><strong>'+ (p.answers[i]===item.answer?'Correct':'Revisit this idea')+'</strong><p>'+escapeHtml(item.explanation)+'</p></div>').join('')+'<div class="studio-buttons"><button class="button" onclick="beginStudioCase(\''+entry.id+'\')">Try again</button><button class="studio-secondary" onclick="leaveStudioCase()">Choose another exercise</button></div></section></div>');
  }
  const answered=Number.isInteger(p.answers[p.index]),selected=p.answers[p.index];
  frame('<div class="learning-studio practice-studio"><section class="studio-side-card practice-session">'+top+'<p>Question '+(p.index+1)+' of '+entry.steps.length+'</p><progress class="studio-native-progress" max="'+entry.steps.length+'" value="'+p.index+'"></progress><h2>'+escapeHtml(q.prompt)+'</h2><div class="practice-choices">'+q.choices.map((choice,i)=>'<button class="choice '+(answered&&i===q.answer?'practice-correct':answered&&i===selected?'practice-wrong':'')+'" '+(answered?'disabled':'')+' onclick="chooseStudioAnswer('+i+')"><span class="choice-key">'+String.fromCharCode(65+i)+'</span>'+escapeHtml(choice)+'</button>').join('')+'</div>'+
    (answered?'<div class="practice-explanation" role="status"><strong>'+(selected===q.answer?'Correct!':'Not quite')+'</strong><p>'+escapeHtml(q.explanation)+'</p></div><button class="button" onclick="advanceStudioCase()">'+(p.index===entry.steps.length-1?'See results':'Next question')+'</button>':'<details class="practice-hint"><summary>Show a hint</summary><p>'+escapeHtml(q.tip)+'</p></details>')+'</section></div>');
}
function beginStudioCase(id){if(S.view!=='Practice'||S.status?.status!=='ready'||!practiceCase(id))return;S.practiceCase={id,index:0,answers:[]};studioPractice();focusStudioQuestion();}
function chooseStudioAnswer(choice){const p=S.practiceCase,q=p&&practiceCase(p.id)?.steps[p.index];if(S.view!=='Practice'||!q||Number.isInteger(p.answers[p.index])||!Number.isInteger(choice)||choice<0||choice>=q.choices.length)return;p.answers[p.index]=choice;studioPractice();document.querySelector('.practice-explanation')?.setAttribute('tabindex','-1');document.querySelector('.practice-explanation')?.focus();}
function advanceStudioCase(){const p=S.practiceCase,q=p&&practiceCase(p.id)?.steps[p.index];if(S.view!=='Practice'||!q||!Number.isInteger(p.answers[p.index]))return;p.index++;if(p.index===practiceCase(p.id).steps.length)recordAcademyPractice(p);studioPractice();focusStudioQuestion();}
function leaveStudioCase(){S.practiceCase=null;studioPractice();focusStudioQuestion();}
function focusStudioQuestion(){const h=document.querySelector('.practice-studio h1');h?.setAttribute('tabindex','-1');h?.focus();}
