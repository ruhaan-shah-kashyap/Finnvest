"""Compare the supplied original video bytes against the release fingerprint manifest."""
import hashlib,json,pathlib,sys
root=pathlib.Path(__file__).resolve().parents[1]
expected=json.loads((root/'ORIGINAL-VIDEO-SHA256.json').read_text())
assert len(expected)==48
mismatches=[]
for relative,digest in expected.items():
    p=root/relative
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
        mismatches.append(relative)
if '--exact' in sys.argv:
    actual={p.relative_to(root).as_posix() for p in (root/'adult_lesson_videos').glob('*.mp4')}
    assert actual==set(expected),'Unexpected or missing archive videos'
    assert not mismatches,mismatches
    print('48/48 original video files matched byte-for-byte fingerprints; no additional MP4s.')
else:
    print(f'{len(expected)-len(mismatches)}/48 shipped video fingerprints match. Owner-supplied replacements are allowed and untouched.')
    if mismatches:
        print('Differing/missing paths: '+', '.join(mismatches))
