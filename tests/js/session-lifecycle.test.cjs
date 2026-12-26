const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const dir=path.resolve(__dirname,'../../frontend');
const code=fs.readFileSync(dir+'/session-lifecycle.js','utf8');
const state=()=>({token:'account-a',status:null,profile:null,path:[],unit:0,view:'Learn',stocks:[]});
const defer=()=>{let resolve,reject;const promise=new Promise((r,j)=>{resolve=r;reject=j});return {promise,resolve,reject}};
const tick=()=>new Promise(r=>setImmediate(r));
const units=[{number:1,progress:0,lessons:[{id:1,state:'current'}]}];
let S=state(),screens=[],requests=[],handler;
const ctx={S,root:{innerHTML:''},location:{search:'',replace:url=>screens.push(url)},sessionStorage:{removeItem(){}},URLSearchParams,clamp:(v,a,b)=>Math.min(b,Math.max(a,v)),
 escapeHtml:String,auth:m=>screens.push('auth:'+m),render:()=>screens.push('render'),applyAudience(){},simulation:()=>screens.push('simulation'),recordNetWorth(){},
 api:(route)=>{requests.push(route);return handler(route)}};
vm.createContext(ctx);vm.runInContext(code,ctx);
(async()=>{
 const delayedSim=defer();
 handler=route=>route==='/auth/status'?Promise.resolve({status:'ready',can_access_app:true}):route==='/profile/me'?Promise.resolve({id:1}):route==='/lessons/path'?Promise.resolve(units):route==='/sim/state'?delayedSim.promise:Promise.resolve([]);
 await ctx.load();
 assert.equal(S.path.length,1);assert(screens.includes('render'));assert.equal(S.simLoading,false);
 assert.deepEqual(requests,['/auth/status','/profile/me','/lessons/path']);
 S.view='Simulation';const simRequest=ctx.ensureOptionalSimulation();ctx.ensureOptionalSimulation();
 assert.equal(requests.filter(r=>r==='/sim/state').length,1);assert.equal(S.simLoading,true);
 delayedSim.reject(Error('Simulation offline'));await simRequest;await tick();
 assert.equal(S.simError,'Simulation offline');assert.equal(S.path.length,1);assert.equal(S.simLoading,false);
 // Unknown status fails closed; no profile or lesson calls.
 requests.length=0;ctx.S=S=state();
 handler=async()=>({status:'unexpected'});
 await ctx.load();assert(S.startupError.includes('verify'));assert.deepEqual(requests,['/auth/status']);
 ctx.S=S=state();requests.length=0;handler=async()=>({status:'ready',can_access_app:false});
 await ctx.load();assert(S.startupError.includes('access'));assert.deepEqual(requests,['/auth/status']);
 // Switching accounts while an old response is pending leaves the new session untouched.
 ctx.S=S=state();const slow=defer();handler=()=>slow.promise;const old=ctx.load();
 S.token='account-b';slow.resolve({status:'ready',can_access_app:true});await old;
 assert.equal(S.status,null);assert.equal(S.profile,null);
 // Concurrent startup calls: only newest response is allowed to update state.
 ctx.S=S=state();const first=defer();let authCalls=0;
 handler=route=>route==='/auth/status'?(++authCalls===1?first.promise:Promise.resolve({status:'pending_guardian'})):Promise.reject(Error('unexpected'));
 const oldLoading=ctx.load();await ctx.load();first.resolve({status:'ready',can_access_app:true});await oldLoading;
 assert.equal(S.status.status,'pending_guardian');assert.equal(S.profile,null);
 // Invalid credentials return to sign-in and clear the token, without rendering private data.
 ctx.S=S=state();handler=async()=>{const e=Error('Unauthorized');e.status=401;throw e};
 await ctx.load();assert.equal(S.token,'');assert(screens.includes('/play?mode=login'));
 console.log('Startup: optional service isolation, unknown-status rejection, stale account requests, latest-load wins, and expired-session handling passed.');
})().catch(e=>{console.error(e);process.exitCode=1});
