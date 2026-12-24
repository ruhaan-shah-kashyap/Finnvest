const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const C=vm.createContext({});
vm.runInContext(fs.readFileSync(path.resolve(__dirname,'../../frontend/session-lifecycle.js'),'utf8'),C);
const profile={id:42},item={id:1,state:'current',has_content:true,best_score:null},unit={number:1,lessons:[item]};
assert(C.validateReadyData(profile,[unit]));
assert(C.validateReadyData(profile,[]));
for(const [p,units] of [[null,[unit]],[{id:0},[unit]],[profile,[unit,unit]],[profile,[{...unit,lessons:[item,item]}]],[profile,[{...unit,lessons:[{...item,id:'1'}]}]],[profile,[{...unit,lessons:[{...item,state:'unknown'}]}]],[profile,[{...unit,lessons:[{...item,has_content:false}]}]],[profile,[{...unit,lessons:[{...item,best_score:101}]}]]]){
 assert.throws(()=>C.validateReadyData(p,units),/inconsistent/);
}
console.log('3.1: validated identity, unique unit/lesson IDs, course state and score contract; malformed responses rejected.');
