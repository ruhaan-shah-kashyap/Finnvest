/* JSON API transport, shared by the learning interface. */
'use strict';
function validateApiPath(path) {
  if (typeof path!=='string' || !path.startsWith('/') || path.startsWith('//') ||
      /[\\\u0000-\u0020\u007f#]/.test(path)) throw Error('Invalid API route.');
  const parsed=new URL(path,'https://finnvest.invalid');
  if(parsed.origin!=='https://finnvest.invalid')throw Error('Invalid API route.');
  return parsed.pathname;
}
function apiFailure(status,message) {
  const error=new Error(message);error.status=status;return error;
}
async function api(path, method='GET', body=null, form=false) {
  const pathname=validateApiPath(path);
  const controller=new AbortController();
  const headers={Accept:'application/json'};
  if(S.token)headers.Authorization='Bearer '+S.token;
  const options={method,headers,cache:'no-store',redirect:'error',signal:controller.signal};
  if(body!==null){
    headers['Content-Type']=form?'application/x-www-form-urlencoded':'application/json';
    options.body=form?new URLSearchParams(body):JSON.stringify(body);
  }
  const timer=setTimeout(()=>controller.abort(),pathname==='/chat'?210000:30000);
  try{
    const response=await fetch(path,options);
    if(response.status===204)return null;
    let data;
    try{data=await response.json();}
    catch(error){
      if(controller.signal.aborted)throw error;
      throw apiFailure(response.status,response.ok?'Finnvest returned an unreadable response.':'Request failed ('+response.status+').');
    }
    if(!response.ok){
      const detail=data?.detail;
      const issues=Array.isArray(detail)?detail.map(x=>typeof x?.msg==='string'?x.msg:null).filter(Boolean):[];
      const message=typeof detail==='string'&&detail?detail:issues.length?issues.join('; '):'Request failed ('+response.status+').';
      throw apiFailure(response.status,message);
    }
    return data;
  }catch(error){
    if(controller.signal.aborted)throw apiFailure(0,'Request timed out. Refresh before retrying a change.');
    if(error instanceof TypeError)throw apiFailure(0,'Cannot reach Finnvest. Check that the server is running.');
    throw error;
  }finally{clearTimeout(timer);}
}
