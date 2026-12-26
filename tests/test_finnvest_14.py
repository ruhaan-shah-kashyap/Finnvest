"""Regression coverage for instant lesson feedback and version 1.4 assets."""
from pathlib import Path
from conftest import register
from app.lesson_content import load_content_files


def test_immediate_correct_and_incorrect_feedback_without_grading(client):
    headers = register(client, name='fastfeedback')
    question = load_content_files()[1]['questions'][0]
    expected = question['answer']
    wrong = (expected + 1) % len(question['choices'])
    yes = client.post('/lessons/1/check',json={'question_id':question['id'],'choice':expected},headers=headers)
    assert yes.status_code == 200, yes.text
    assert yes.json()['correct'] is True
    assert yes.json()['correct_answer'] == expected
    assert yes.json()['explanation']
    no = client.post('/lessons/1/check',json={'question_id':question['id'],'choice':wrong},headers=headers)
    assert no.status_code == 200
    assert no.json()['correct'] is False
    assert client.get('/profile/me',headers=headers).json()['lessons_completed'] == 0
    assert client.get('/profile/me',headers=headers).json()['xp'] == 0


def test_immediate_feedback_rejects_invalid_and_locked_queries(client):
    headers=register(client,name='lockfeedback')
    assert client.post('/lessons/1/check',json={'question_id':'not-real','choice':0},headers=headers).status_code == 404
    assert client.post('/lessons/1/check',json={'question_id':'practice','choice':500},headers=headers).status_code == 422
    assert client.post('/lessons/2/check',json={'question_id':'practice','choice':0},headers=headers).status_code == 403
    assert client.post('/lessons/1/check',json={'question_id':'practice','choice':0}).status_code in (401,403)


def test_all_video_titles_and_images_exist(client):
    content=load_content_files()
    assert len(content)==50
    assert len([i for i in content if content[i]['questions']])==50
    source=client.get('/app-ui/app.js').text
    assert 'openVideo(id)' in source
    assert 'videoInfo(id)' in source
    assert 'VIDEO PLACEHOLDER' in source
    assert 'Money Tracker' in source
    assert 'finnyAsset()' in source
    assert 'finny.png' in client.get('/app-ui/adult.js').text
    for kind in ('debit','credit'):
        for theme in ('midnight','aurora','sunset','emerald'):
            r=client.get(f'/app-ui/assets/card-{theme}-{kind}.svg')
            assert r.status_code==200
            assert '<svg' in r.text
    assert client.get('/app-ui/assets/finny.png').status_code==200


def test_extended_cosmetic_store_is_purchasable(client):
    headers=register(client,name='shopper14')
    items=client.get('/store',headers=headers).json()['items']
    assert len(items)>=15
    assert set(x['kind'] for x in items)=={'avatar','frame','title','accent'}
    purchase=client.post('/store/buy',json={'item_code':'focus_title'},headers=headers)
    assert purchase.status_code==200,purchase.text
    equip=client.post('/store/equip',json={'item_code':'focus_title'},headers=headers)
    assert equip.status_code==200
    assert next(x for x in equip.json()['items'] if x['code']=='focus_title')['equipped']
