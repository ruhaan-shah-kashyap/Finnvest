/* Intentional, quiet feedback. Existing mute preference applies to every sound. */
window.FinnySounds = (() => {
  let lastAt=0;
  const themes={
    tap:{type:'sine',gain:.018,notes:[[460,0,.045,360]]},
    navigate:{type:'sine',gain:.025,notes:[[390,0,.07,560]]},
    select:{type:'triangle',gain:.023,notes:[[740,0,.06,820]]},
    correct:{type:'sine',gain:.055,notes:[[659,0,.12],[988,.1,.22]]},
    wrong:{type:'triangle',gain:.032,notes:[[330,0,.13,260],[247,.12,.18]]},
    save:{type:'sine',gain:.038,notes:[[523,0,.08],[784,.07,.17]]},
    chat:{type:'sine',gain:.027,notes:[[622,0,.07],[830,.075,.09]]},
    listen:{type:'sine',gain:.025,notes:[[440,0,.09,660]]},
    cash:{type:'triangle',gain:.034,notes:[[1175,0,.09],[1568,.07,.2],[1175,.16,.16]]},
    time:{type:'triangle',gain:.026,notes:[[280,0,.055],[420,.11,.055],[560,.22,.12]]},
    practice:{type:'triangle',gain:.035,notes:[[523,0,.11],[659,.09,.11],[784,.18,.2]]},
    reward:{type:'sine',gain:.045,notes:[[784,0,.11],[988,.08,.12],[1175,.17,.16],[1568,.28,.3]]},
    win:{type:'triangle',gain:.04,notes:[[523,0,.16],[659,.13,.16],[784,.26,.16],[1047,.41,.45],[659,.41,.45],[784,.41,.45]]}
  };
  function play(kind){
    if(!soundEnabled||document.hidden)return;
    // Avoid repeated taps and keep feedback from speaking over Finny's voice.
    const nowMs=performance.now();if(['tap','navigate','select'].includes(kind)&&nowMs-lastAt<90)return;lastAt=nowMs;
    if(document.body.classList.contains('finny-speaking')&&!['listen','wrong'].includes(kind))return;
    try{const AC=window.AudioContext||window.webkitAudioContext;if(!AC)return;audioContext ||= new AC();if(audioContext.state==='suspended')audioContext.resume().catch(()=>{});
      const theme=themes[kind]||themes.tap;
      for(const [frequency,delay,duration,end] of theme.notes){
        const osc=audioContext.createOscillator(),gain=audioContext.createGain(),time=audioContext.currentTime+delay;
        osc.type=theme.type;osc.frequency.setValueAtTime(frequency,time);if(end)osc.frequency.exponentialRampToValueAtTime(end,time+duration);
        gain.gain.setValueAtTime(.0001,time);gain.gain.exponentialRampToValueAtTime(theme.gain,time+.009);gain.gain.exponentialRampToValueAtTime(.0001,time+duration);
        osc.connect(gain).connect(audioContext.destination);osc.start(time);osc.stop(time+duration+.025);osc.onended=()=>{osc.disconnect();gain.disconnect()};
      }
    }catch(_){}
  }
  return {play};
})();
window.FinnyCelebrate = (() => {
  let timer=null,layer=null;
  function show(kind='small',message='Nice work!'){
    if(typeof isAdult==='function'&&isAdult())return;
    clearTimeout(timer);layer?.remove();layer=document.createElement('div');layer.className='finny-celebration';layer.setAttribute('aria-live','polite');
    const banner=document.createElement('div');banner.className='finny-celebration-note';banner.textContent=(kind==='lesson'?'🏆 ':kind==='reward'?'🌟 ':'✨ ')+message;layer.append(banner);
    if(!matchMedia('(prefers-reduced-motion: reduce)').matches){
      const count=kind==='lesson'?100:kind==='reward'?65:28;
      for(let i=0;i<count;i++){const piece=document.createElement('i');piece.setAttribute('aria-hidden','true');piece.style.setProperty('--x',Math.random()*100+'vw');piece.style.setProperty('--drift',(Math.random()-.5)*260+'px');piece.style.setProperty('--delay',Math.random()*.45+'s');piece.style.setProperty('--spin',(Math.random()*1000-500)+'deg');piece.style.background=['#a5ff52','#ffd66c','#78d8ed','#eea6ff','#fff1ba'][i%5];piece.className=i%4===0?'star':'';layer.append(piece)}
    }
    document.body.append(layer);timer=setTimeout(()=>{layer?.remove();layer=null},kind==='lesson'?4300:2800);
  }
  return {show};
})();
