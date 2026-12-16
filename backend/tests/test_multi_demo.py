"""Exercise the full operator workflow on disposable copies only."""
import os
import tempfile
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from backend.scripts import multi_demo as demo


def test_distinct_scenarios():
    assert len(demo.ROWS) == 15
    for index in (1, 3, 5):
        assert len({row[index] for row in demo.ROWS}) == 15
    assert len({row[j] for row in demo.ROWS for j in (0, 4)}) == 30


def test_refuse_changed_studynest():
    with sqlite3.connect(":memory:") as db:
        db.execute("ATTACH ':memory:' AS core")
        db.execute("CREATE TABLE core.campaign_invitations(id,campaign_id,sim_creator_id,status,assignment_id)")
        db.execute("INSERT INTO core.campaign_invitations VALUES(1,1,121,'ACCEPTED',1)")
        with pytest.raises(RuntimeError, match="StudyNest"):
            demo.protected(db)


def test_full_demo():
    if not os.getenv("PHASE525_BACKUP"):
        pytest.skip("Set PHASE525_BACKUP to the isolated pre-demo snapshot")
    source = Path(os.environ["PHASE525_BACKUP"]).resolve()
    assert source.parent == demo.BASE and source.name.startswith("phase525-")
    # A fresh process ensures database settings are bound before importing the app.
    with tempfile.TemporaryDirectory(dir=source) as tmp:
        subprocess.run([sys.executable, "-c", """
import os, sqlite3, shutil, sys
from pathlib import Path
from backend.scripts import multi_demo as d
source = Path(os.environ['PHASE525_BACKUP'])
def exercise():
    d.BASE = Path(sys.argv[1])
    d.LIVE = d.BASE / 'copy'
    d.LIVE.mkdir()
    d.CSV = d.BASE / 'accounts.csv'
    for name in ('sim.sqlite','core.sqlite'):
        shutil.copyfile(source/name,d.LIVE/name)
    d.main()
    before = [p.read_bytes() for p in sorted(d.LIVE.glob('*.sqlite'))]
    d.main()
    assert before == [p.read_bytes() for p in sorted(d.LIVE.glob('*.sqlite'))]
    with sqlite3.connect(d.LIVE/'core.sqlite') as db:
        assert db.execute('SELECT count(distinct account_id) FROM enterprise_owners').fetchone()==(16,)
        assert db.execute('SELECT count(*) FROM ai_match_runs WHERE actual_mode="hybrid"').fetchone()==(21,)
        assert db.execute('SELECT count(*) FROM campaign_invitations WHERE status="ACCEPTED"').fetchone()==(10,)
        assert db.execute('SELECT count(*) FROM campaign_deliverables').fetchone()==(10,)
    db.close()
exercise()
""", tmp], cwd=demo.ROOT, check=True)
