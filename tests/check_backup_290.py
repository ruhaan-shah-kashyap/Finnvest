import importlib.util,tempfile,sqlite3,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('backup_sqlite',root/'tools/backup_sqlite.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d);src=p/'source.db';dst=p/'copy.db'
 with sqlite3.connect(src) as db:
  db.execute('CREATE TABLE sample (n INTEGER)');db.execute('INSERT INTO sample VALUES (42)')
  db.commit()
 m.backup(src,dst)
 with sqlite3.connect(dst) as db:assert db.execute('SELECT n FROM sample').fetchone()==(42,)
 try:m.backup(src,dst)
 except FileExistsError:pass
 else:raise AssertionError('Overwrite permitted')
 assert dst.stat().st_mode&0o777==0o600
print('SQLite backup, integrity, permissions, and no-overwrite behavior passed.')
