import os
import sqlite3
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from settings import load,save,transaction

def fixture():
    Path(".runtime").mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(dir=".runtime"))/"prefs.db"

def test_revision_and_lock():
    p=fixture()
    assert load(p,{"n":1})==(0,{"n":1})
    def update(n):
        try:
            return save(p,0,{"n":n})
        except ValueError:
            return None
    with ThreadPoolExecutor(2) as pool:
        assert list(pool.map(update,[1,2])).count(1)==1
    with transaction(p):
        with pytest.raises(sqlite3.OperationalError):
            with transaction(p,timeout=.05):
                pass

def test_power_loss():
    p=fixture()
    save(p,0,{"n":3})
    code="""from settings import transaction
import os,sys
with transaction(sys.argv[1]) as db:
    db.execute('UPDATE config SET rev=700')
    os._exit(33)
"""
    assert subprocess.run([sys.executable,"-c",code,str(p)],timeout=15).returncode==33
    assert load(p,{"n":0})==(1,{"n":3})
    assert save(p,1,{"n":4})==2

def test_unsuitable():
    for raw in (b"",b"broken database"):
        p=fixture()
        p.write_bytes(raw)
        with pytest.raises((ValueError,sqlite3.DatabaseError)):
            load(p,{})
        assert p.read_bytes()==raw
    p=fixture()
    with sqlite3.connect(p) as db:
        db.execute("PRAGMA user_version=99")
    db.close()
    original=p.read_bytes()
    with pytest.raises(ValueError):
        load(p,{})
    assert p.read_bytes()==original
