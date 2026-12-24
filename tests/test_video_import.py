"""Video imports are deterministic, do not extract arbitrary paths, and show in manifest."""
import zipfile
from pathlib import Path
import pytest

from install_lesson_videos import import_zip, lesson_number
from app.routers import video_library
from conftest import register


def test_name_detection():
    assert lesson_number('Videos/Unit_4_Lesson_40.mp4') == 40
    assert lesson_number('lesson_001.MP4') == 1
    assert lesson_number('Lesson 50.webm') == 50
    assert lesson_number('../lesson_51.mp4') is None
    assert lesson_number('something_else.mp4') is None
    assert lesson_number('lesson_02.txt') is None


def test_zip_import_then_manifest(tmp_path, monkeypatch, client):
    archive = tmp_path / 'drive-videos.zip'
    with zipfile.ZipFile(archive, 'w') as z:
        z.writestr('Videos/Unit_4_Lesson_40.mp4', b'video-40')
        z.writestr('Videos/lesson_01.mp4', b'video-01')
        z.writestr('../lesson_50.mp4', b'video-50')
        z.writestr('Videos/notes.txt', b'notes')
    folder = tmp_path / 'videos'
    outcome = import_zip(archive, destination=folder)
    assert outcome['installed'] == [1, 40, 50]
    assert (folder / 'lesson_40.mp4').read_bytes() == b'video-40'
    assert not (tmp_path / 'lesson_50.mp4').exists()  # no ZIP path traversal
    assert import_zip(archive, destination=folder)['skipped'] == [1, 40, 50]
    monkeypatch.setattr(video_library, 'VIDEO_DIRECTORY', folder)
    auth = register(client)
    data = client.get('/videos/manifest', headers=auth).json()
    assert data['installed'] == 3
    assert data['videos']['40']['url'] == '/videos/media/40'
    assert client.get('/videos/media/1', headers=auth).content == b'video-01'
    assert client.get('/videos/media/40', headers=auth).status_code == 403


def test_bad_zip_rejected(tmp_path):
    p = tmp_path / 'truncated.zip'
    p.write_bytes(b'PK\x03\x04broken')
    with pytest.raises(ValueError, match='incomplete or damaged'):
        import_zip(p, destination=tmp_path / 'output')


def test_zip_with_nested_zip(tmp_path):
    import io
    nested = io.BytesIO()
    with zipfile.ZipFile(nested, 'w') as z:
        z.writestr('AnotherFolder/Unit_1_Lesson_3.mp4', b'video-3')
    archive = tmp_path / 'GoogleDrive.zip'
    with zipfile.ZipFile(archive, 'w') as z:
        z.writestr('Videos/subfolder/part1.zip', nested.getvalue())
    out = tmp_path / 'out'
    result = import_zip(archive, out)
    assert result['installed'] == [3]
    assert (out / 'lesson_03.mp4').read_bytes() == b'video-3'


def test_other_numbering_and_folder(tmp_path):
    assert lesson_number('Folder/Unit_4_Video_40.mp4') == 40
    assert lesson_number('Videos/40 - Budgeting.mp4') == 40
    assert lesson_number('Lesson_12/my_video.mp4') == 12
    assert lesson_number('my_video.mp4') is None
    folder = tmp_path / 'Google Drive Videos'
    (folder / 'Lesson 01').mkdir(parents=True)
    (folder / 'Lesson 01' / 'video.mp4').write_bytes(b'one')
    (folder / 'Unit_4_Video_40.mp4').write_bytes(b'forty')
    out = tmp_path / 'installed'
    result = import_zip(folder, out)
    assert result['installed'] == [1, 40]
    assert (out / 'lesson_01.mp4').read_bytes() == b'one'


def test_warnings_identify_wrong_zip_and_unrecognized_filenames(tmp_path):
    project_zip = tmp_path / 'finnvest1-9.zip'
    with zipfile.ZipFile(project_zip, 'w') as z:
        z.writestr('finnvest/requirements.txt', 'fastapi')
        z.writestr('finnvest/app/main.py', 'print(1)')
    with pytest.raises(ValueError, match='PROJECT ZIP'):
        import_zip(project_zip, tmp_path / 'out')
    videos = tmp_path / 'weird-names.zip'
    with zipfile.ZipFile(videos, 'w') as z:
        z.writestr('videos/my_very_nice_movie.mp4', b'video')
    with pytest.raises(ValueError, match='my_very_nice_movie.mp4'):
        import_zip(videos, tmp_path / 'out')


def test_existing_video_not_overwritten_and_replacement(tmp_path):
    archive = tmp_path / 'videos.zip'
    with zipfile.ZipFile(archive, 'w') as z:
        z.writestr('Videos/lesson_02.mov', b'mov')
        z.writestr('Videos/lesson_02.mp4', b'mp4')
    out = tmp_path / 'out'
    assert import_zip(archive, out)['installed'] == [2]
    assert (out / 'lesson_02.mp4').read_bytes() == b'mp4'
    assert import_zip(archive, out)['skipped'] == [2]
    archive2 = tmp_path / 'updated.zip'
    with zipfile.ZipFile(archive2, 'w') as z:
        z.writestr('lesson_02.webm', b'new')
    assert import_zip(archive2, out, replace=True)['installed'] == [2]
    assert (out / 'lesson_02.webm').read_bytes() == b'new'
    assert not (out / 'lesson_02.mp4').exists()


def test_prefers_original_over_copy(tmp_path):
    archive = tmp_path / 'duplicate.zip'
    with zipfile.ZipFile(archive, 'w') as z:
        z.writestr('Videos/Unit_3_Lesson_25 copy.mp4', b'copy')
        z.writestr('Videos/Unit_3_Lesson_25.mp4', b'original')
    result = import_zip(archive, tmp_path / 'out')
    assert result['installed'] == [25]
    assert result['duplicates'] == [25]
    assert (tmp_path / 'out' / 'lesson_25.mp4').read_bytes() == b'original'
