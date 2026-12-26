"""Exercise grading and strict request-value validation without the original database."""
import importlib.util
import json
from pathlib import Path
from pydantic import TypeAdapter, ValidationError

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("lesson_content", root / "app/lesson_content.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
lessons = json.loads((root / "app/content/adult_curriculum.json").read_text())["lessons"]
adapter = TypeAdapter(m.ChoiceIndex)
for value in (True, False, "1", 1.0, -1, 6, None):
    try:
        adapter.validate_python(value)
    except ValidationError:
        pass
    else:
        raise AssertionError(f"Invalid choice accepted: {value!r}")
assert all(adapter.validate_python(i) == i for i in range(6))
for item in lessons.values():
    content = item["content"]
    qs = content["questions"]
    answers = {q["id"]: q["answer"] for q in qs}
    m.validate_answer_submission(content, answers)
    assert m.grade(content, answers)[0] == 100
    m.validate_answer_submission(content, {})
    assert m.grade(content, {})[0] == 0
    partial = dict(list(answers.items())[:8])
    m.validate_answer_submission(content, partial)
    assert m.grade(content, partial)[0] == 80
    q = qs[0]
    for invalid in ({"unknown": 0}, {q["id"]: len(q["choices"])}, {q["id"]: -1}, {q["id"]: True}, {q["id"]: "0"}):
        try:
            m.validate_answer_submission(content, invalid)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Malformed submission accepted: {invalid!r}")
    assert m.grade(content, {q["id"]: bool(q["answer"])})[0] == 0
    assert all(not ({"answer", "explanation"} & entry.keys()) for entry in m.public_view(content)["questions"])
print("Assessment validation: 75 lessons / 750 questions; strict choices, unknown IDs, partial scoring, and answer redaction passed.")
