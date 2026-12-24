"""Standalone validation of the adult content without the missing base app."""
import importlib.util, pathlib, json
root=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('lesson_content',root/'app/lesson_content.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
data=json.loads((root/'app/content/adult_curriculum.json').read_text())['lessons']
assert set(data)=={str(i) for i in range(1,76)}
for i,item in data.items():
 c=item['content']; 
 m.LessonContent.model_validate(c)
 answers={q['id']:q['answer'] for q in c['questions']}
 assert m.grade(c,answers)[0]==100
 assert m.grade(c,{})[0]==0
 assert all('answer' not in q for q in m.public_view(c)['questions'])
print('75 adult lessons validated; grading and answer redaction passed.')
