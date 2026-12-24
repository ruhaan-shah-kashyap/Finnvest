"""Create a local, explicit SQLite backup using SQLite's online backup API."""
import argparse,os,sqlite3
from pathlib import Path

def backup(source,destination):
    source=source.resolve(strict=True)
    if not source.is_file():raise ValueError('Source is not a database file')
    destination=destination.absolute()
    if destination.resolve()==source:raise ValueError('Source and destination must differ')
    fd=os.open(destination,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    try:
        with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as db, sqlite3.connect(destination) as copy:
            db.backup(copy)
            if copy.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
                raise ValueError('Backup failed integrity check')
    except BaseException:
        destination.unlink(missing_ok=True);raise
    return destination

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('destination',type=Path)
    a=p.parse_args()
    print('Integrity-checked private backup created:',backup(a.source,a.destination))
