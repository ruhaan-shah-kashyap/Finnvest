from app import models
from app.lesson_content import grade, public_view
from app.routers.preview import preview_lesson

def test_all_available_lessons_multiple_choice(db):
    lessons=db.query(models.Lesson).order_by(models.Lesson.global_order).all()
    assert len(lessons)==125
    available=[l for l in lessons if l.content.get('questions')]
    assert len(available)==125
    for l in available:
        c=l.content; qs=c['questions']; assert c.get('sections')
        assert not c.get('adult_self_review')
        if l.global_order>100: assert len(qs)==10
        answers={q['id']:q['answer'] for q in qs}
        wrong={q['id']:(q['answer']+1)%len(q['choices']) for q in qs}
        assert grade(c,answers)[0]==100 and grade(c,wrong)[0]==0
        for q in qs:
            assert q['type']=='multiple_choice' and 2<=len(q['choices'])<=6
            assert len(set(q['choices']))==len(q['choices'])
            assert all(v.strip() for v in q['choices'])
            assert 'My response matches the reference' not in q['choices']
        assert all('answer' not in q and 'explanation' not in q for q in public_view(c)['questions'])

def test_adult_preview_grades_actual_choice(client,db):
    l=preview_lesson(1,db,'adult');q=l.content['questions'][0]
    for i in range(len(q['choices'])):
        r=client.post('/preview/1/check?track=adult',json={'question_id':q['id'],'choice':i})
        assert r.status_code==200
        assert r.json()['correct']==(i==q['answer'])
        assert r.json()['correct_answer']==q['answer']
