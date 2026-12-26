const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const source=fs.readFileSync(path.resolve(__dirname,'../../frontend/app.js'),'utf8');
const defer=()=>{let resolve,reject;const promise=new Promise((r,j)=>{resolve=r;reject=j});return {promise,resolve,reject}};
let S={token:'a',view:'Learn',phase:'questions',step:1,answers:{},questionFeedback:{},lesson:null},requests=[],rendered=0,handler;
const ctx={S,history:{replaceState(){}},releaseLessonVideo(){},invalidateLessonLoad(){S.lessonLoadSeq=(S.lessonLoadSeq||0)+1;S.answering=false;S.completing=false},isAdult:()=>false,restoreLessonFinnyHistory:async()=>{},quiz(){rendered++},render(){rendered++},playSfx(){},FinnyCelebrate:{show(){}},
 api:(route,...args)=>{requests.push([route,...args]);return handler(route,...args)}};
vm.createContext(ctx);
vm.runInContext(source.slice(source.indexOf('async function startVideoLesson'),source.indexOf('\nfunction render()')),ctx);
vm.runInContext(source.slice(source.indexOf('async function selectChoice'),source.indexOf('function nextReview')),ctx);
const item=id=>({id,content:{questions:[{id:'q1',choices:['A','B']}]}});
(async()=>{
 const delayed=defer();handler=()=>delayed.promise;
 const opened=ctx.startVideoLesson(1);ctx.invalidateLessonLoad();S.view='Profile';delayed.resolve(item(1));await opened;
 assert.equal(S.lesson,null);assert.equal(rendered,0);
 S.view='Learn';handler=async()=>item(2);await ctx.startVideoLesson(2);
 assert.equal(S.lesson.id,2);assert.equal(S.phase,'teaching');
 S.phase='questions';S.step=1;const checked=defer();handler=()=>checked.promise;
 const attempt=ctx.selectChoice('q1',1);await ctx.selectChoice('q1',1);
 assert.equal(requests.filter(x=>x[0].endsWith('/check')).length,1);
 checked.resolve({correct:true});await attempt;
 const complete=defer();handler=()=>complete.promise;
 const first=ctx.advanceQuestion();await ctx.advanceQuestion();
 assert.equal(requests.filter(x=>x[0].endsWith('/complete')).length,1);
 complete.resolve({passed:true});await first;assert.equal(S.phase,'results');assert.equal(S.completing,false);
 // A delayed answer from the old lesson must not overwrite a new one.
 S.lesson=item(3);S.phase='questions';S.step=1;S.answers={};S.questionFeedback={};
 const slow=defer();handler=()=>slow.promise;
 const pending=ctx.selectChoice('q1',0);S.lesson=item(4);S.answers={};S.questionFeedback={};S.answering=false;
 slow.resolve({correct:false});await pending;assert.equal(Object.keys(S.questionFeedback).length,0);
 console.log('Lesson navigation: stale requests, duplicate answer checks/submissions, and newer lesson protection passed.');
})().catch(e=>{console.error(e);process.exitCode=1});
