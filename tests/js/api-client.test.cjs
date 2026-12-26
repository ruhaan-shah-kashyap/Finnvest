const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const code=fs.readFileSync(path.resolve(__dirname,'../../frontend/api-client.js'),'utf8');
let calls=[],response={status:200,ok:true,json:async()=>({ok:true})},timerIds=new Set();
const ctx={S:{token:'fictional'},AbortController,URL,URLSearchParams,TypeError,
 fetch:async(...args)=>{calls.push(args);return response},
 setTimeout:fn=>{const id={fn};timerIds.add(id);return id},clearTimeout:id=>timerIds.delete(id)};
vm.createContext(ctx);vm.runInContext(code,ctx);
(async()=>{
 for(const route of ['https://example.org','//example.org','/\\example.org','/\texample.org','/bad#frag','/bad path']){
  await assert.rejects(ctx.api(route),/Invalid API route/);
 }
 assert.equal(calls.length,0);
 const payload=await ctx.api('/notes/1','PUT',{text:'fictional',revision:0});
 assert.equal(payload.ok,true);assert.equal(calls[0][1].headers.Authorization,'Bearer fictional');
 assert.equal(calls[0][1].redirect,'error');assert.equal(calls[0][1].headers.Accept,'application/json');
 response={status:204,ok:true,json:async()=>{throw Error('unexpected body read')}};
 assert.equal(await ctx.api('/notes/1'),null);
 response={status:409,ok:false,json:async()=>({detail:'Conflict'})};
 await assert.rejects(ctx.api('/notes/1'),e=>e.status===409&&e.message==='Conflict');
 response={status:500,ok:false,json:async()=>{throw Error('non JSON')}};
 await assert.rejects(ctx.api('/notes/1'),e=>e.status===500);
 response={status:200,ok:true,json:async()=>{throw Error('invalid JSON')}};
 await assert.rejects(ctx.api('/notes/1'),e=>e.status===200&&/unreadable/.test(e.message));
 assert.equal(timerIds.size,0);
 console.log('API route validation, authentication options, empty response handling, status propagation, and timer cleanup passed.');
})().catch(e=>{console.error(e);process.exitCode=1});
