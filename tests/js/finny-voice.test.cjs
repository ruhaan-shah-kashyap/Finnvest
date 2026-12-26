const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const nodes=new Map(),listeners={};let spoken=null,observerCallback=null,recognizers=[],requests=[],closed=0,speechFails=false,quota=null;
const element=()=>({disabled:false,hidden:false,textContent:'',innerHTML:'',value:'',dataset:{},style:{},classList:{values:new Set(),remove(k){this.values.delete(k)},add(k){this.values.add(k)},toggle(k,on){on?this.values.add(k):this.values.delete(k)}},setAttribute(){},focus(){},scrollIntoView(){},addEventListener(){},insertAdjacentHTML(){},scrollHeight:20,scrollTop:0});
function node(selector){if(!nodes.has(selector))nodes.set(selector,element());return nodes.get(selector)}
const cues=[element(),element()];
const document={hidden:false,activeElement:element(),body:{append(){},classList:element().classList},getElementById:id=>id==='root'?element():null,querySelector:()=>null,addEventListener:(key,cb)=>listeners[key]=cb,createElement:()=>({...element(),querySelector:node,querySelectorAll:selector=>selector==='[data-cue]'?cues:[],show(){},close(){closed++},remove(){}})};
class Recognition{constructor(){recognizers.push(this)}start(){this.onstart?.()}stop(){this.onend?.()}abort(){this.aborted=true;this.onend?.()}}
class Audio{constructor(){this.paused=true;this.currentTime=0;spoken=this}async play(){this.paused=false;this.onplaying?.()}pause(){this.paused=true}set src(value){if(!value)this.onerror?.()}}
const ctx={Audio,Blob,Uint8Array,atob,MutationObserver:class{constructor(cb){observerCallback=cb}observe(){}disconnect(){}},matchMedia:()=>({matches:false}),FinnyPresence:{page:()=>ctx.S.view||'Learn',context:()=>({page:'Simulation',visible:['Price: 5']})},FinnyGuide:{clear(){},related:()=>[],point:()=>true},playSfx(){},console,performance:{now:()=>100},document,SpeechRecognition:Recognition,speechSynthesis:{cancel(){}},AbortController,URL,setTimeout,clearTimeout,requestAnimationFrame:()=>1,cancelAnimationFrame(){},addEventListener(){},escapeHtml:String,storedChatTurns:()=>[],pushMascotMessage(){},confirm:()=>true,S:{status:{status:'ready'},token:'test-token',lesson:{id:5,title:'Price vs Value'},phase:'practice'},P:{index:0},prState:()=>({values:{price1:5},eventIndex:0,sortDone:[]}),api:async path=>path==='/chat/voices'?{voices:[{id:'af_heart',name:'Warm',source:'neural'}],default:'af_heart'}:{exchanges:[],message_count:0,conversation_feedback:[],allowance:quota},fetch:async(url,opts)=>{requests.push({url,...opts});return {ok:!speechFails,json:async()=>url.endsWith('/speech')?(speechFails?{detail:'Natural voice is unavailable'}:{audio:Buffer.from('test-audio').toString('base64'),cues:[{start:0,end:1,text:'A test explanation.'},{start:1.2,end:2,text:'Saving helps.'}]}):{reply:'A test explanation. Saving helps.',response_id:1,message_count:1}}}};ctx.window=ctx;
vm.createContext(ctx);vm.runInContext(fs.readFileSync(path.resolve(__dirname,'../../frontend/finny-companion.js'),'utf8'),ctx);
const flush=()=>new Promise(r=>setImmediate(r));
const heard=(r,text,final=true)=>{const result=[{transcript:text}];result.isFinal=final;r.onresult({resultIndex:0,results:[result]})};
(async()=>{
 await ctx.Finny.open('voice');await flush();await ctx.Finny.start();assert.equal(recognizers.length,1);
 heard(recognizers[0],'Explain this price');await flush();await flush();
 assert.equal(requests.length,2);const body=JSON.parse(requests[0].body);assert.equal(body.lesson_id,5);assert.equal(body.focus.values.price1,5);assert.equal(body.app_focus.page,'Simulation');
 assert.equal(JSON.parse(requests[1].body).voice,'af_heart');assert(!spoken.paused);assert(node('.finny-talk-avatar').classList.values.has('mouth-open'));
 spoken.currentTime=.4;spoken.ontimeupdate();assert(cues[0].classList.values.has('finny-spoken'));spoken.currentTime=1.4;spoken.ontimeupdate();assert(!cues[0].classList.values.has('finny-spoken'));assert(cues[1].classList.values.has('finny-spoken'));
 const barge=recognizers.at(-1),oldAudio=spoken,before=requests.length;
 heard(barge,'Saving helps.');assert.equal(requests.length,before,'ignore speaker echo');
 heard(barge,'Wait, explain borrowing instead');assert(oldAudio.paused,'talking must interrupt current audio');await flush();await flush();assert.equal(JSON.parse(requests[before].body).message,'Wait, explain borrowing instead');
 const playing=spoken;ctx.Finny.interrupt();assert(playing.paused);const listener=recognizers.at(-1);ctx.Finny.stop();assert(listener.aborted);const previous=requests.length;heard(listener,'Late callback');await flush();assert.equal(requests.length,previous);
 ctx.Finny.setMode('text');assert(node('#companion-voice').hidden);assert(!node('#companion-text').hidden);
 ctx.Finny.setMode('voice');await ctx.Finny.start();document.hidden=true;listeners.visibilitychange();assert(recognizers.at(-1).aborted);document.hidden=false;
 await ctx.Finny.replay();spoken.onended();assert.match(node('#companion-status').textContent,/Finished reading/);speechFails=true;await ctx.Finny.replay();assert.match(node('#companion-status').textContent,/unavailable/,'never silently fall back to robotic speech');speechFails=false;
 ctx.S.phase='teaching';observerCallback();assert.match(node('#companion-status').textContent,/this screen/);ctx.Finny.close();assert.equal(closed,1);
 quota={trial:true,remaining:0};await ctx.Finny.open('text');assert(node('#companion-send').disabled);assert.match(node('#finny-trial').innerHTML,/parent approval/);ctx.Finny.close();
 console.log('Voice lifecycle passed: neural audio, actual sentence cues, echo guard, spoken and button interruption, stale callbacks, failures, navigation and trial lock.');
})().catch(e=>{console.error(e);ctx.Finny.stop();process.exitCode=1});
