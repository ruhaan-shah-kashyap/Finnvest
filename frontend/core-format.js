'use strict';
const escapeHtml=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const dollars=v=>'$'+Number(v||0).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
const whole=v=>Number(v||0).toLocaleString('en-US',{maximumFractionDigits:0});
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));

// HTML attributes containing JavaScript require both JavaScript and HTML escaping.
const htmlJsString=v=>escapeHtml(JSON.stringify(String(v??'')));
const htmlActionId=v=>Number.isSafeInteger(Number(v))&&Number(v)>0?Number(v):0;
