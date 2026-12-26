"""Deterministic interleavings for one-process clear-versus-save protection."""
import importlib.util,sys
from pathlib import Path
from threading import Thread,Event
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("conversation_guard", root/"app/conversation_guard.py")
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
g=m.ConversationGuard();log=[];scope=(10,None);other=(11,None)
with g.turn(scope) as old, g.turn(other) as independent:
    g.clear(scope,lambda:log.append("clear"))
    assert not g.persist(old,lambda:log.append("old"))
    assert g.persist(independent,lambda:log.append("other"))
    with g.turn(scope) as new:
        assert g.persist(new,lambda:log.append("new"))
assert log==["clear","other","new"] and g.active_count()==0
with g.turn(scope) as current:
    def failed():raise RuntimeError("fixture deletion failed")
    try:g.clear(scope,failed)
    except RuntimeError:pass
    assert g.persist(current,lambda:None)
assert g.active_count()==0
# If persistence starts first, a later clear runs after it and removes its result.
entered,release=Event(),Event();log=[]
with g.turn(scope) as ticket:
    def save():
        entered.set();assert release.wait(3);log.append("save")
    writer=Thread(target=lambda:g.persist(ticket,save));writer.start();assert entered.wait(3)
    cleaner=Thread(target=lambda:g.clear(scope,lambda:log.append("clear")));cleaner.start()
    release.set();writer.join(3);cleaner.join(3)
    assert not writer.is_alive() and not cleaner.is_alive()
    assert log==["save","clear"] and ticket.cancelled
assert g.active_count()==0
print("3.6: clear-before-persist, persist-before-clear, failed deletion, independent account and registry cleanup passed.")
