"""Check curated reference parity and deterministic tutor retrieval (not model quality)."""
import importlib.util,json,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("reference",root/"app/academy_reference.py")
ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
cards=json.loads((root/"app/content/academy_reference.json").read_text())
assert len(cards)==18 and len({c["id"] for c in cards})==18
ui=(root/"frontend/study-guide.js").read_text()
match=re.search(r"const FINNY_STUDY_CONCEPTS=(\[.*?\]);\nfunction finnyStudyGuide",ui,re.S);assert match
assert json.loads(match.group(1))==[[c["title"],c["definition"],c["example"]] for c in cards]
for card in cards:
    assert card["id"] in [item["id"] for item in ref.relevant_cards(card["aliases"][0])],card["id"]
assert ref.relevant_cards("purposeful punctuation only")==()
assert ref.relevant_cards("COMPOUND-INTEREST")[0]["id"]=="compound"
assert len(ref.relevant_cards("budget saving cash flow inflation fees needs risk"))==3
context=ref.reference_context("budget; PRIVATE-FIXTURE-12345")
assert "PRIVATE-FIXTURE" not in context and "Budget" in context and "Fictional example" in context
assert "Fictional example" not in ref.reference_context("budget",assessment=True)
assert "never the answer" in ref.reference_context("budget",assessment=True)
print("3.3: 18 curated concept cards; offline/server parity, retrieval, phrase ranking, private text exclusion and assessment-mode checks passed.")
