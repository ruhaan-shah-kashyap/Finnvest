/* Load all supplied scripts in the real HTML order using an explicit fake DOM/API.
   The absent original base helper scripts are not claimed to be tested. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const frontend=path.resolve(__dirname,'../../frontend');
const html=fs.readFileSync(frontend+'/index.html','utf8');
const scripts=[...html.matchAll(/<script src="\/app-ui\/([^"?]+)\?v=4\.1\.0" defer><\/script>/g)].map(m=>m[1]);
assert(scripts.includes('learning-studio.js')&&scripts.includes('practice-studio.js')&&scripts.includes('study-guide.js'));
const tick=()=>new Promise(r=>setImmediate(r));
const lesson={id:1,title:'Fictional budgeting',passing_score:80,content:{intro:'Fixture',sections:[{heading:'Plan a budget',body:'A fixture explanation.',takeaway:'Plan before spending.'}],example:'$10 minus $3',summary:'Fixture',practice:'Fixture',questions:[{id:'q1',prompt:'What is a budget?',choices:['A plan','A receipt']}]}};
async function runTrack(audience){
  const root={innerHTML:''},statusNode={textContent:''},calls=[],missing=[],memory=new Map();
  const storage={getItem:k=>memory.get(k)||null,setItem:(k,v)=>memory.set(k,v),removeItem:k=>memory.delete(k)};
  storage.setItem('finnovate_token','fixture-token');
  const document={getElementById:id=>id==='root'?root:id==='finny-runtime-status'&&root.innerHTML.includes(id)?statusNode:null,
    querySelector:()=>null,addEventListener(){},body:{classList:{toggle(){},add(){},remove(){}}}};
  const replies={'/auth/status':{status:'ready',can_access_app:true,audience},'/profile/me':{id:1,xp:0,level:1,streak:0,username:'Fixture'},
    '/lessons/path':[{number:1,title:'Money basics',progress:0,lessons:[{id:1,title:lesson.title,has_content:true,state:'current',best_score:null}]}],
    '/lessons/1':lesson,'/chat/history?lesson_id=1':{exchanges:[],message_count:0},'/chat/status':{available:false},'/videos/manifest':{videos:{}}};
  const ctx={document,URL,URLSearchParams,AbortController,setTimeout,clearTimeout,sessionStorage:storage,localStorage:storage,location:{search:'',replace(){}},
    history:{replaceState(){},pushState(){}},addEventListener(){},console,finnyImage:()=>'<span>Fixture mascot</span>',
    fetch:async(route)=>{calls.push(route);if(!(route in replies))throw Error('Unexpected route '+route);return {ok:true,status:200,json:async()=>replies[route]}}};
  ctx.window=ctx;
  vm.createContext(ctx);
  const baseOnly=new Set(['finny-quests.js','finny-presence.js','finny-guide.js','practice-world.js','rewards.js']);
  for(const name of scripts){const file=frontend+'/'+name;if(baseOnly.has(name)){missing.push(name);continue;}assert(fs.existsSync(file),'Missing supplied script '+name);vm.runInContext(fs.readFileSync(file,'utf8'),ctx,{filename:name});}
  await tick();await tick();
  assert(root.innerHTML.includes('Course library')&&root.innerHTML.includes('Fictional budgeting'),root.innerHTML.slice(0,700));
  assert(root.innerHTML.includes(audience==='adult'?'Adult financial literacy':'Money skills course'));
  assert.deepEqual(calls,['/auth/status','/profile/me','/lessons/path']);
  ctx.navigate('Practice');assert(root.innerHTML.includes('Practice studio')&&root.innerHTML.includes('Make a weekly plan'));
  ctx.beginStudioCase('budget');ctx.chooseStudioAnswer(0);assert(root.innerHTML.includes('Correct!'));
  ctx.navigate('Insights');assert(root.innerHTML.includes('Your learning insights'));assert(root.innerHTML.includes('Practice this session'));
  ctx.navigate('Classroom');assert(root.innerHTML.includes('Classroom toolkit'));ctx.classroomChange('safety',45);assert(root.innerHTML.includes('Recognize suspicious requests'));ctx.classroomToggleKey();assert(root.innerHTML.includes('class="classroom-answer-key"'));
  const beforeTesting=calls.length;
  ctx.navigate('Testing');assert(root.innerHTML.includes('Testing lab'));
  assert(ctx.betaRecord('dashboard','pass'));ctx.betaLabPage();assert(root.innerHTML.includes('1 of 16'));
  assert(root.innerHTML.includes('Report preview'));assert.equal(calls.length,beforeTesting);
  ctx.navigate('Finny');await tick();assert(root.innerHTML.includes('Study guide'));assert(statusNode.textContent.includes('unavailable'));
  ctx.navigate('Learn');await ctx.studioRead(1);assert(root.innerHTML.includes('Plan a budget'));
  if(audience==='adult')assert(root.innerHTML.includes('ADULT CURRICULUM'));else assert(root.innerHTML.includes('Key takeaway'));
  assert(!calls.includes('/sim/state'));
  return missing;
}
(async()=>{let missing=await runTrack('child');await runTrack('adult');console.log('HTML-order integration (fake DOM/API): both course tracks, practice navigation, testing lab, offline tutor recovery and lesson opening passed. Base-only scripts not loaded: '+missing.join(', '));})().catch(err=>{console.error(err);process.exitCode=1;});
