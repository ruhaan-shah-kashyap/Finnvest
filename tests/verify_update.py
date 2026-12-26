"""Run syntax and available isolated behavioral checks; never scan installed environments or data."""
import ast, json, pathlib, subprocess, shutil, sys
root = pathlib.Path(__file__).resolve().parents[1]
source_roots=[root/x for x in ('app','tests','tools','frontend')]
files=[f for folder in source_roots if folder.is_dir() for f in folder.rglob('*.py') if '__pycache__' not in f.parts]
for file in files:
    ast.parse(file.read_text(encoding='utf-8'), filename=str(file))
for file in (root/'app/content').glob('*.json'):
    json.loads(file.read_text(encoding='utf-8'))
print(f'{len(files)} Python source files parsed.')
if shutil.which('node'):
    scripts=list((root/'frontend').glob('*.js'))
    for file in scripts: subprocess.run(['node','--check',str(file)],check=True)
    for file in sorted((root/'tests/js').glob('*.test.cjs')):
        subprocess.run(['node',str(file)],check=True)
    print(f'{len(scripts)} JavaScript files parsed.')
else:
    if '--strict' in sys.argv: raise SystemExit('Node is required for strict verification.')
    print('Node not installed: JavaScript checks skipped')
for name in ('check_curriculum_280.py','check_finny_290.py','check_backup_290.py','check_assessment_292.py','check_release_300.py','check_reliability_301.py','check_reference_400.py','check_conversation_400.py','check_operations_400.py','check_public_400.py','check_beta_410.py'):
    subprocess.run([sys.executable,str(root/'tests'/name)],check=True)
subprocess.run([sys.executable,str(root/'tests/check_public_pages_290.py'),'--http-only'],check=True)
if '--browser' in sys.argv:
    for name in ('check_public_pages_290.py','check_browser_300.py'):
        subprocess.run([sys.executable,str(root/'tests'/name)],check=True)
if '--media' in sys.argv:
    subprocess.run([sys.executable,str(root/'tests/check_original_media_291.py')],check=True)
print('Isolated checks passed. Full application integration tests are separate.')
