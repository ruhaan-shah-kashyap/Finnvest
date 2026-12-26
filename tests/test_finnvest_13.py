"""Regression tests for Finnvest branding, educational content, and non-AI tabs."""
from conftest import register
from app.lesson_content import load_content_files


def test_all_50_lessons_contain_actual_teaching_material():
    items=load_content_files()
    assert set(items)==set(range(1,51))
    for number,content in items.items():
        assert len(content['sections'])==3,number
        assert all(len(section['body'])>50 for section in content['sections']),number
        assert content['example'] and content['practice'],number
        assert len(content['questions'])==3,number
    assert 'Barter' in items[1]['sections'][0]['body']
    assert 'APR' in ''.join(s['body'] for s in items[36]['sections'])


def test_public_brand_and_frontend_assets(client):
    assert client.get('/api').json()['app']=='Finnvest'
    assert 'Finnvest' in client.get('/play').text
    assert client.get('/app-ui/app.js').status_code==200
    assert client.get('/app-ui/styles.css').status_code==200


def test_virtual_store_buy_equip_and_profile_card(client):
    auth=register(client)
    before=client.get('/store',headers=auth).json()
    assert before['virtual_balance']==500.0
    bought=client.post('/store/buy',json={'item_code':'spark'},headers=auth)
    assert bought.status_code==200,bought.text
    assert bought.json()['virtual_balance']==465.0
    assert client.post('/store/buy',json={'item_code':'spark'},headers=auth).status_code==400
    equipped=client.post('/store/equip',json={'item_code':'spark'},headers=auth)
    assert equipped.status_code==200
    assert next(x for x in equipped.json()['items'] if x['code']=='spark')['equipped']
    assert client.put('/profile/card-design/4',headers=auth).status_code==200
    assert client.get('/profile/me',headers=auth).json()['card_name']=='Emerald'


def test_friend_request_decline_cancel_and_unfriend(client):
    a=register(client,name='user_a')
    b=register(client,name='user_b')
    assert client.post('/friends/request/user_b',headers=a).status_code==200
    out=client.get('/friends/outgoing',headers=a).json()
    assert len(out)==1
    req=client.get('/friends/requests',headers=b).json()
    assert len(req)==1 and req[0]['request_id']==out[0]['request_id']
    rid=req[0]['request_id']
    assert client.delete(f'/friends/requests/{rid}',headers=b).status_code==200
    assert not client.get('/friends/requests',headers=b).json()
    assert client.post('/friends/request/user_b',headers=a).status_code==200
    rid=client.get('/friends/requests',headers=b).json()[0]['request_id']
    assert client.post(f'/friends/accept/{rid}',headers=b).status_code==200
    assert [x['username'] for x in client.get('/friends',headers=a).json()]==['user_b']
    assert client.delete('/friends/user_b',headers=a).status_code==200
    assert not client.get('/friends',headers=a).json()
