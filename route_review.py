"""Preserve the V4 referral set. Store one decision per unordered pair."""
import csv
from pathlib import Path
from collections import Counter

def records(path):
    with Path(path).open(encoding='utf8',newline='') as f:
        return list(csv.reader(f))[1:]

def install(db, root, payload):
    routes = records('data/routes_v4.csv')
    snapshot = set(db.execute('select unit,other_book,candidate from cross_review where same_topic=0 and evidenced=0'))
    if set(map(tuple,routes))!=snapshot or len(routes)!=426:
        raise ValueError('V4 routes changed. Do not transfer decisions by score.')
    db.executescript("""
    CREATE TABLE route_decision(
      review_id TEXT PRIMARY KEY NOT NULL,
      unit_a TEXT NOT NULL REFERENCES semantic_unit(unit),
      unit_b TEXT NOT NULL REFERENCES semantic_unit(unit),
      ref_a TEXT NOT NULL REFERENCES passage(ref),
      ref_b TEXT NOT NULL REFERENCES passage(ref),
      relation TEXT NOT NULL CHECK(relation IN ('PARALLEL','THEME','LIMIT','DISTINCT')),
      rationale TEXT NOT NULL UNIQUE,
      CHECK(unit_a<unit_b),
      CHECK(unit_a=substr(ref_a,1,instr(ref_a,':')-1)),
      CHECK(unit_b=substr(ref_b,1,instr(ref_b,':')-1)),
      UNIQUE(unit_a,unit_b));
    CREATE VIEW reviewed_route AS
      SELECT x.unit,x.other_book,x.candidate,d.review_id,d.relation,d.rationale,
      CASE WHEN x.unit=d.unit_a THEN d.ref_a ELSE d.ref_b END AS source_ref,
      CASE WHEN x.unit=d.unit_a THEN d.ref_b ELSE d.ref_a END AS target_ref
      FROM cross_review x JOIN route_decision d
      ON d.unit_a=min(x.unit,x.candidate) AND d.unit_b=max(x.unit,x.candidate)
      WHERE x.same_topic=0 AND x.evidenced=0;
    CREATE VIEW review_context AS
      SELECT review_id,'A' side,unit_a unit,ref_a anchor FROM route_decision
      UNION ALL SELECT review_id,'B',unit_b,ref_b FROM route_decision;
    CREATE VIEW reviewed_context_verse AS
      SELECT r.review_id,r.side,r.unit,c.verse,c.ref,c.ref=r.anchor is_anchor
      FROM review_context r JOIN chapter_verse c ON c.unit=r.unit;
    """)
    target={tuple(sorted((u,v))) for u,_,v in routes}
    entries={}
    for key,a,b,t,why in records('data/decisions.csv'):
        u,v=a.split(':')[0],b.split(':')[0]
        if tuple(sorted((u,v))) not in target or not why.strip():
            raise ValueError(key)
        if u>v:u,v,a,b=v,u,b,a
        db.execute('insert into route_decision values(?,?,?,?,?,?,?)',(key,u,v,a,b,t,why))
        entries[key]=[a,b,t,why]
    if len(entries)!=422 or db.execute('select count(*) from reviewed_route').fetchone()[0]!=426:
        raise ValueError('Invalid coverage')
    for op in ['UPDATE','INSERT','DELETE']:
        db.execute(f"CREATE TRIGGER freeze_decision_{op} BEFORE {op} ON route_decision BEGIN SELECT RAISE(ABORT,'Versioned snapshot');END;")
    for name in ['reviewed_route','review_context']:
        with (root/(name+'.csv')).open('w',encoding='utf8',newline='') as f:
            result=db.execute('select * from '+name+' order by 1,2')
            w=csv.writer(f);w.writerow([col[0] for col in result.description]);w.writerows(result)
    payload['decisions']=entries
    # Ranges follow CSV order. The database stores canonical unit order.
    first={r[0]:r[1] for r in records('data/decisions.csv')}
    payload['checks']={}
    for key,a,b,note in records('data/context_checks.csv'):
        if entries[key][0]!=first[key]:
            a,b=b,a
        if key in payload['checks']:
            raise ValueError(key)
        payload['checks'][key]=[a,b,note]
    db.commit()
