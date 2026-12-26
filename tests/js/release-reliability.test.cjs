/* Explicit fake DOM/transport: deterministic adversarial navigation timing. */
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const folder=path.resolve(__dirname,'../../frontend');
const read=name=>fs.readFileSync(folder+'/'+name,'utf8');
const deferred=()=>{let resolve,reject;const promise=new Promise((r,j)=>{resolve=r;reject=j});return{promise,resolve,reject}};
const ticks=()=>new Promise(r=>setImmediate(r));
const S={token:'learner',status:{status:'needs_consent',audience:'child',can_access_app:false},error:'',lessonLoadSeq:1,view:'Learn'};
const root={innerHTML:'',querySelector(){return{focus(){},setAttribute(){}}},querySelectorAll(){return[]}};
let request,callCount=0,celebrations=0,draws=0;
const C={S,root,console,structuredClone,document:{querySelectorAll:()=>[],getElementById:()=>null},isAdult:()=>S.status?.audience==='adult',applyAudience(){},notice:()=>S.error,finnyImage:()=>'',icon:()=>'',finnyLessonHelp:()=>'',assessmentJump:()=>'',assessmentReference:()=>'',playSfx(){},FinnyCelebrate:{show(){celebrations++}},FinnyQuests:{items:()=>[]},frame(html){root.innerHTML=html},api(...args){callCount++;return request(...args)},sessionStorage:{setItem(){}},render(){},learn(){},FormData:class{constructor(form){return Object.entries(form.values)}}};
C.window=C;vm.createContext(C);
function run(name,source=read(name)){vm.runInContext(source,C,{filename:name})}
run('core-format.js');run('session-lifecycle.js');
run('onboarding.js',read('onboarding.js').replace(/\nload\(\);\s*$/,''));
run('practice.js');run('tracker-v15.js');
C.t15Draw=()=>{draws++;root.innerHTML='Tracker drawn'};
C.practiceScreen=()=>{draws++;root.innerHTML=vm.runInContext('P?.data?.tasks?.[0]?.title||"No activity"',C)};
const lesson=n=>({number:n,lesson_id:n,title:'Preview '+n,video:'/preview/'+n+'/video?track=child',content:{sections:[{heading:'A lesson',body:'Example',takeaway:'Practice'}],questions:[{id:'q1',prompt:'Test?',choices:['A','B']}]}});
const tracker=()=>({accounts:[],goals:[],expenses:[],recurrences:[],history:[],notes:'',monthlyIncome:0});
(async()=>{
  const punctuation="Sam's \"budget\" & <notes> \\ line\nnext";
  C.sample=punctuation;
  // Simulate the browser decoding the HTML attribute before compiling its JS.
  const encoded=vm.runInContext('htmlJsString(sample)',C);
  const decode=s=>s.replace(/&(amp|lt|gt|quot|#39);/g,(_,key)=>({amp:'&',lt:'<',gt:'>',quot:'"','#39':"'"}[key]));
  assert.equal(vm.runInContext(decode(encoded),C),punctuation);
  assert.equal(vm.runInContext("htmlActionId('1.2')",C),0);
  assert.equal(vm.runInContext("htmlActionId('42')",C),42);
  // Later preview wins, old failure/response does not reopen the welcome screen.
  const old=deferred(),fresh=deferred();
  request=route=>route==='/preview/1'?old.promise:fresh.promise;
  const first=C.openPreview(1),second=C.openPreview(2);
  fresh.resolve(lesson(2));await second;old.resolve(lesson(1));await first;
  assert.equal(S.preview.number,2);assert(root.innerHTML.includes('PREVIEW 2 OF 2'));
  const going=deferred();request=()=>going.promise;
  const pending=C.openPreview(1);C.welcome();going.resolve(lesson(1));await pending;
  assert.equal(S.preview,null);assert(root.innerHTML.includes('COURSE PREVIEW'));
  request=async()=>({...lesson(1),video:'https://example.invalid/not-a-local-video'});
  await C.openPreview(1);assert.equal(S.preview.video,null);
  assert(!root.innerHTML.includes('example.invalid'));
  C.nextPreview();C.nextPreview();assert.equal(S.previewIndex,2);
  C.nextPreview();assert.equal(S.previewIndex,2);
  const check=deferred();request=()=>check.promise;
  const before=callCount,checking=C.checkPreview(0);await C.checkPreview(1);
  C.nextPreview();assert.equal(S.previewIndex,2);assert.equal(callCount,before+1);
  check.resolve({correct:true,explanation:'Good reasoning'});await checking;assert(S.previewFeedback.includes('Good reasoning'));
  C.nextPreview();C.nextPreview();assert.equal(S.previewIndex,3);
  // A pending answer cannot alter a replacement preview.
  request=async()=>lesson(1);await C.openPreview(1);C.nextPreview();C.nextPreview();
  const late=deferred();request=()=>late.promise;const answer=C.checkPreview(0);C.welcome();late.reject(Error('late error'));await answer;
  assert.equal(S.preview,null);assert(!root.innerHTML.includes('late error'));
  // Auth response after switching mode cannot silently sign in.
  S.token='';C.auth('login');const login=deferred();request=()=>login.promise;
  const form={values:{username:'fixture',password:'Strong123'},querySelector:()=>({disabled:false})};
  const loginPending=C.submitAuth({preventDefault(){},target:form},'login');C.auth('register');login.resolve({access_token:'old-token'});await loginPending;
  assert.equal(S.token,'');assert(root.innerHTML.includes('Create account'));
  // Practice: double-click, stale response, malformed response, successful retry.
  S.token='learner';S.status={status:'ready',can_access_app:true,audience:'child'};
  S.lesson={id:1};S.lessonLoadSeq=10;const activity=deferred();request=()=>activity.promise;
  let count=callCount;const load=C.startPractice();await C.startPractice();assert.equal(callCount,count+1);
  S.lesson={id:2};S.lessonLoadSeq++;request=async()=>({tasks:[{type:'scenario',title:'Second lesson'}]});await C.startPractice();
  activity.resolve({tasks:[{type:'scenario',title:'Old lesson'}]});await load;
  assert.equal(root.innerHTML,'Second lesson');
  S.lesson={id:3};S.lessonLoadSeq++;request=async()=>({tasks:[]});await C.startPractice();assert.equal(root.innerHTML,'No activity');assert(S.error.includes('incomplete'));
  request=async()=>({tasks:[{type:'sort',title:'Retried lesson'}]});await C.startPractice();assert.equal(root.innerHTML,'Retried lesson');
  // Tracker: one in-flight write, wait on return, ignore data from an earlier login.
  S.lesson=null;S.view='Tracker';S.lessonLoadSeq++;
  request=async()=>tracker();await C.trackerV15();assert.equal(root.innerHTML,'Tracker drawn');
  const save=deferred();request=()=>save.promise;count=callCount;
  const write=C.t15Save(d=>d.notes='fictional plan');assert.equal(await C.t15Save(d=>d.notes='second click'),false);assert.equal(callCount,count+1);
  S.view='Learn';S.lessonLoadSeq++;root.innerHTML='Learning page';save.resolve({...tracker(),notes:'fictional plan'});await write;assert.equal(root.innerHTML,'Learning page');
  S.view='Tracker';S.lessonLoadSeq++;const staleGet=deferred();request=()=>staleGet.promise;const staleTracker=C.trackerV15();
  S.token='other learner';S.lessonLoadSeq++;request=async()=>({...tracker(),notes:'other fixture'});await C.trackerV15();
  staleGet.resolve({...tracker(),notes:'old private fixture'});await staleTracker;
  assert.equal(vm.runInContext('T15.notes',C),'other fixture');assert.equal(vm.runInContext('t15Owner',C),'other learner');
  console.log('Release reliability: safe event attributes, stale/auth preview isolation, duplicate checks, practice recovery, tracker single-write and account isolation passed.');
})().catch(error=>{console.error(error);process.exitCode=1});
