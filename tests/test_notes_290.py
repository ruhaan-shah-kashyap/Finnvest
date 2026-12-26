"""Run against the real installed app and its disposable test database."""
from test_adult_track import make

def test_notes_ownership_and_revision(client, db):
    a,_=make(client,'note_learner_a','child',16)
    b,_=make(client,'note_learner_b','child',16)
    path=client.get('/lessons/path',headers=a).json()
    first=path[0]['lessons'][0]['id']
    second=path[0]['lessons'][1]['id']
    route=f'/notes/{first}'
    assert client.get(route).status_code==401
    assert client.get(route,headers=a).json()=={'text':'','revision':0}
    result=client.put(route,headers=a,json={'text':'Fictional calculation','revision':0})
    assert result.status_code==200
    assert result.json()=={'text':'Fictional calculation','revision':1}
    assert client.get(route,headers=b).json()=={'text':'','revision':0}
    assert client.put(route,headers=a,json={'text':'stale','revision':0}).status_code==409
    assert client.put(route,headers=a,json={'text':'x'*4001,'revision':1}).status_code==422
    assert client.get(f'/notes/{second}',headers=a).status_code==403
    assert client.put(route,headers=a,json={'text':'','revision':1}).json()=={'text':'','revision':2}
    assert client.get(route,headers=a).headers['cache-control']=='no-store'
