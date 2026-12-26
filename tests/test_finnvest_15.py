"""Finnvest 1.5: actual fifty lesson activities, account-backed planner, and honest rewards."""
from datetime import date, timedelta
from pathlib import Path
from conftest import register
from app.lesson_content import load_content_files
import json

ROOT=Path(__file__).parents[1]
PRACTICES=json.loads((ROOT/'app/content/practice_sims.json').read_text(encoding='utf-8'))


def test_all_fifty_original_practices_have_working_activity_types():
    source=(ROOT/'LESSON-PRACTICE-OUTLINES.md').read_text(encoding='utf-8')
    assert source.count('## Lesson ')==50
    assert len(PRACTICES)==50
    assert len(load_content_files())==50
    assert {t['type'] for v in PRACTICES.values() for t in v['tasks']}=={'sort','scenario','allocate','calculator','form','journey'}
    for n in range(1,51):
        lesson=PRACTICES[str(n)]
        assert lesson['original_practice'] and lesson['original_practice'] in source
        assert len(lesson['tasks'])>0
        assert all(task.get('title') and task.get('hint') for task in lesson['tasks'])
        for t in lesson['tasks']:
            if t['type']=='sort':
                assert all(x['answer'] in t['groups'] for x in t['items'])
            if t['type']=='scenario':
                assert any(x['good'] for x in t['choices'])
            if t['type']=='journey':
                assert len(t['events'])>=3
                assert all(len(e['choices'])>=2 for e in t['events'])
            if t['type']=='calculator':
                assert t['controls'] and t['model']
            if t['type']=='allocate':
                assert sum(x['value'] for x in t['fields'])==t['total']
    assert len(PRACTICES['2']['tasks'][0]['items'])==12
    assert len(PRACTICES['20']['tasks'][0]['items'])==15
    assert len(PRACTICES['25']['tasks'][0]['items'])==25
    assert len(PRACTICES['50']['tasks'][0]['events'])==12


def test_practice_endpoint_is_account_locked(client):
    a=register(client,'practicetester')
    assert client.get('/lessons/1/practice',headers=a).status_code==200
    assert client.get('/lessons/50/practice',headers=a).status_code==403
    assert client.get('/lessons/1/practice').status_code in (401,403)
    r=client.get('/lessons/1/practice',headers=a).json()
    assert r['original_practice'].startswith('Try to trade')


def test_tracker_saved_per_account_with_history_and_planned_reminder(client):
    alice=register(client,'trackeruserA')
    bob=register(client,'trackeruserB')
    current=date.today()
    payload={
      'accounts':[{'id':'a1','name':'My checking','kind':'Checking','balance':150.25}],
      'goals':[{'id':'g1','name':'Bike','target':250,'saved':20,'date':''}],
      'expenses':[{'id':'e1','name':'Bus fare','amount':35,'category':'Transportation'}],
      'recurrences':[{'id':'r1','goal_id':'g1','amount':10,'frequency':'weekly','next_date':current.isoformat()}],
      'history':[],'monthlyIncome':200,'notes':'Save for bike',
    }
    r=client.put('/tracker',headers=alice,json=payload)
    assert r.status_code==200,r.text
    assert r.json()['history'][-1]['value']==150.25
    assert client.get('/tracker',headers=bob).json()['accounts']==[]
    data=client.get('/tracker',headers=alice).json()
    assert data['goals'][0]['saved']==20  # reminders cannot pretend to make bank deposits
    done=client.post('/tracker/confirm-contribution',headers=alice,json={'recurring_id':'r1'})
    assert done.status_code==200,done.text
    assert done.json()['goals'][0]['saved']==30
    assert done.json()['accounts'][0]['balance']==150.25
    assert done.json()['recurrences'][0]['next_date']==(current+timedelta(days=7)).isoformat()
    double=client.post('/tracker/confirm-contribution',headers=alice,json={'recurring_id':'r1'})
    assert double.status_code==409
    assert client.put('/tracker',headers=bob,json={'accounts':[{'id':'h','name':'A','kind':'Cash','balance':-5}]}).status_code==422


def test_daily_challenge_claims_only_first_earned_lesson_and_once(client):
    h=register(client,'dailyuser')
    d=client.get('/daily',headers=h).json()
    assert d['ready'] is False
    assert client.post('/daily/claim',headers=h).status_code==409
    question=load_content_files()[1]['questions']
    answers={q['id']:q['answer'] for q in question}
    assert client.post('/lessons/1/complete',headers=h,json={'answers':answers}).json()['passed']
    assert client.get('/daily',headers=h).json()['ready']
    xp_before=client.get('/profile/me',headers=h).json()['xp']
    assert client.post('/daily/claim',headers=h,json={}).json()['claimed']
    assert client.get('/profile/me',headers=h).json()['xp']==xp_before+15
    assert client.post('/daily/claim',headers=h,json={}).status_code==409
    assert client.get('/profile/me',headers=h).json()['xp']==xp_before+15


def test_frontend_binds_real_practice_and_server_tracker(client):
    html=client.get('/play').text
    assert 'practice.js?v=2.7.5' in html and 'tracker-v15.js?v=2.7.5' in html
    app=client.get('/app-ui/app.js').text
    assert 'else startPractice()' in app
    assert 'trackerV15()' in app
    assert client.get('/app-ui/practice.js').status_code==200
    assert client.get('/app-ui/tracker-v15.js').status_code==200
    assert client.get('/app-ui/rewards.js').status_code==200
    assert 'videoInfo(id)' in app  # existing video placeholders left intact


def test_more_store_cosmetics(client):
    h=register(client,'cosmetic15')
    shop=client.get('/store',headers=h).json()
    assert len(shop['items'])>=24
    assert any(x['name']=='Goal Getter' for x in shop['items'])
