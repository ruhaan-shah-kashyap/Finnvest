"""Exercise fusion orchestration with simulated local Ollama replies, not real models."""
import importlib.util, pathlib, types, sys
root=pathlib.Path(__file__).resolve().parents[1]
pkg=types.ModuleType('isolated_finnvest');pkg.__path__=[];sys.modules[pkg.__name__]=pkg
config=types.ModuleType(pkg.__name__+'.config');sys.modules[config.__name__]=config;pkg.config=config
config.FINNY_PROVIDER='fusion';config.FINNY_FUSION_MODELS={'qwen':'a','deepseek':'b','openai':'c'}
spec=importlib.util.spec_from_file_location(pkg.__name__+'.chatbot',root/'app/chatbot.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.fusion_status=lambda:{'available':True}
calls=[]
def mock(model,messages,keep_alive=0,timeout=120):
 calls.append((model,messages,keep_alive,timeout))
 return 'Conceptual fictional explanation.'
m._ollama_reply=mock
result=m.generate_reply('Explain net worth',[],'ADULT_FINNY\nReference material')
assert result['provider']=='fusion' and len(calls)==4
assert all(0 < call[3] <=120 for call in calls)
assert 'Adult Finny' in calls[-1][1][0]['content']
assert 'Reference material' in calls[-1][1][0]['content']
assert 'fictional' in calls[-1][1][0]['content']
assert m._fusion_lock.acquire(blocking=False);m._fusion_lock.release()
# Simulate a spent deadline; the next model must never be invoked.
times=iter([0,181]);m.monotonic=lambda:next(times);calls.clear()
try:m.generate_reply('Explain net worth')
except m.FinnyUnavailable: pass
else:raise AssertionError('Exhausted budget accepted')
assert not calls and m._fusion_lock.acquire(blocking=False);m._fusion_lock.release()
assert 'do not select an answer' in m.SYSTEM_PROMPT
assert 'never suggest secrecy' in m.SYSTEM_PROMPT
assert not m._trained_ready()  # Missing optional runtime is safely unavailable.
print('Fusion routing, policy preservation, deadline handling and lock release passed (mock models).')
