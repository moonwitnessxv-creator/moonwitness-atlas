"""Validate both generated database formats without third-party packages."""
from pathlib import Path
import sqlite3
import collections

base = Path(__file__).resolve().parent / 'dist'
def verify(db):
    def check(sql, expected):
        got = db.execute(sql).fetchone()[0]
        if got != expected:
            raise ValueError((sql,got,expected))
    check("pragma integrity_check","ok")
    check("select count(*) from pragma_foreign_key_check",0)
    counts = dict(db.execute("select book,count(*) from passage group by book"))
    if counts != dict(Quran=6236,Taurat=5852,Zabur=2461,Injil=3779):
        raise ValueError(counts)
    check("select count(*) from scan",18328)
    check("select count(*) from check_queue",18328)
    check("select count(*) from anbiya",25)
    check("select count(distinct rid) from arc_person",25)
    check("select count(*) from arc",241)
    check("select count(*) from comparison",46)
    check("select count(distinct ref) from witness",112)
    check("select count(*) from (select id from witness join passage using(ref) group by id having count(distinct book)<2)",0)
    check("select count(*) from text_match",497)
    check("select count(distinct cluster) from text_match",147)
    check("select count(*) from check_queue where reason='NO_SIGNAL'",3115)
    check("select sum(topic_hit) from review",10377)
    check("select count(*) from mention where rid='R000005' and ref='QS 16:97'",0)
    check("select count(*) from mention where rid='R000023' and ref='MRK 1:19'",0)
    check("select count(*) from mention where rid='R000011' and ref='MAT 1:16'",0)
    check("select ref from edition_map where tb_ref='PSA 49:16'",'PSA 49:15')
    check("select count(*) from timeline where kind in ('ANGEL','PLANT')",0)
    check("select count(*) from evidence_only where nid=206",0)
    for statement in ["delete from passage where ref='QS 2:31'", "update creature set rid='X' where rid='R000001'"]:
        try:db.execute(statement)
        except sqlite3.IntegrityError:pass
        else:raise ValueError(statement)
    db.close()

verify(sqlite3.connect(base/'atlas.sqlite'))
copy=sqlite3.connect(':memory:')
copy.executescript((base/'atlas.sql').read_text(encoding='utf-8'))
verify(copy)
print('PASS • SQLite and SQL round trip')

with sqlite3.connect(base/'reader.sqlite') as reader:
    assert reader.execute('select count(*),sum(total) from qorpus').fetchone()==(540,18328)
    assert reader.execute('select count(*) from full_context').fetchone()==(18328,)
    assert not reader.execute('pragma foreign_key_check').fetchall()
    assert not reader.execute('select unit from full_context group by unit having min(verse)<>1 or max(verse)<>count(*)').fetchall()
    import hashlib
    for body,digest in reader.execute('select body,digest from local_text join scan using(ref)'):
        assert hashlib.sha256(body.encode()).hexdigest()==digest
    assert reader.execute("select count(*) from local_text where translation_id is not null").fetchone()[0]==6236
    assert reader.execute("select count(distinct id) from comparison_context").fetchone()[0]==46
    assert reader.execute("select count(distinct id) from arc_context").fetchone()[0]==241
    print('PASS • all 540 units, 18,328 verse digests and 6,236 translations')
