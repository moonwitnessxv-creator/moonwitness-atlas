"""Edition-bound, corpus-only comparison. A score never establishes identity."""
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
import re, math, json, csv, sqlite3, hashlib, gzip
import numpy as np

def anchors():
    current=None
    for line in Path('anchors.txt').read_text(encoding='utf8').splitlines():
        if line.startswith('['):
            current=line[1:-1]
            number=0
        else:
            number+=1
            verse,topic,claim=line.split(' ',2)
            unit=f'{current} {number}'
            yield unit,unit+':'+verse,topic,claim

def ref(s):
    return re.sub('^([A-Z]+)',r'\1 ',s) if s[0].isalpha() else 'QS '+s

def latent(docs):
    # Fit to the complete 540 documents. No outside stop lists, training or retrieval.
    counts=[Counter(re.findall('[a-z]+',doc.lower())) for doc in docs]
    df=Counter(term for c in counts for term in c)
    vocab={word:i for i,word in enumerate(sorted(df))}
    x=np.zeros((len(docs),len(vocab)))
    for i,c in enumerate(counts):
        for w,freq in c.items():
            x[i,vocab[w]]=(1+math.log(freq))*math.log((1+len(docs))/(1+df[w]))
    assert (x.sum(axis=1)>0).all()
    x/=np.linalg.norm(x,axis=1,keepdims=True)
    lexical=x@x.T
    val,vec=np.linalg.eigh(lexical)
    # Rank-96 truncated SVD of the term-document matrix via its Gram matrix.
    z=vec[:,-96:]*np.sqrt(np.maximum(val[-96:],0))
    z/=np.maximum(np.linalg.norm(z,axis=1,keepdims=True),1e-12)
    return lexical,z@z.T

def install_semantics(db,root,src,payload):
    units=defaultdict(list)
    for k in src:units[k.split(':')[0]].append(k)
    data=list(anchors())
    assert len(data)==len(units)==540 and {u for u,*_ in data}==set(units)
    books=dict(db.execute('select ref,book from passage'))
    grouped={u:books[rr[0]] for u,rr in units.items()}
    docs=['\n'.join(src[k][2] for k in units[u]) for u,*_ in data]
    assert all(src[k][2].strip() for k in src)
    x,z=latent(docs)
    db.executescript("""
    CREATE TABLE semantic_unit(
      unit TEXT PRIMARY KEY NOT NULL, anchor TEXT UNIQUE NOT NULL REFERENCES passage(ref),
      topic TEXT NOT NULL, statement TEXT NOT NULL, verse_count INTEGER NOT NULL CHECK(verse_count>0),
      input_sha256 TEXT NOT NULL, CHECK(unit=substr(anchor,1,instr(anchor,':')-1))
    );
    CREATE TABLE semantic_pair(
      a INTEGER NOT NULL, b INTEGER NOT NULL,lex INTEGER NOT NULL CHECK(lex BETWEEN 0 AND 10000),
      latent INTEGER NOT NULL CHECK(latent BETWEEN -10000 AND 10000),
      PRIMARY KEY(a,b), CHECK(a<b), FOREIGN KEY(a) REFERENCES unit_no(id),FOREIGN KEY(b) REFERENCES unit_no(id)
    ) WITHOUT ROWID;
    CREATE TABLE unit_no(id INTEGER PRIMARY KEY,unit TEXT NOT NULL UNIQUE REFERENCES semantic_unit);
    CREATE TABLE semantic_boundary(
      left_ref TEXT NOT NULL REFERENCES passage,right_ref TEXT NOT NULL REFERENCES passage,
      reason TEXT NOT NULL UNIQUE,CHECK(left_ref<right_ref),PRIMARY KEY(left_ref,right_ref)
    );
    CREATE VIEW pair_report AS SELECT l.unit AS unit_a,r.unit AS unit_b,
      p.lex/10000.0 AS lexical_cosine,p.latent/10000.0 AS latent_cosine
      FROM semantic_pair p JOIN unit_no l ON l.id=p.a JOIN unit_no r ON r.id=p.b;
    CREATE VIEW unit_coverage AS SELECT p.book,s.unit,s.anchor,s.topic,s.statement,s.verse_count
      FROM semantic_unit s JOIN passage p ON p.ref=s.anchor;
    """)
    for i,(u,k,t,c) in enumerate(data):
        assert k in units[u]
        db.execute('insert into semantic_unit values(?,?,?,?,?,?)',(u,k,t,c,len(units[u]),hashlib.sha256(docs[i].encode()).hexdigest()))
        db.execute('insert into unit_no values(?,?)',(i,u))
    def group(keys):
        return [k.split(':')[0] for k in keys]
    edges=defaultdict(list)
    for i,n,relation,txt in db.execute('select * from comparison'):
        refs=[r for r, in db.execute('select ref from witness where id=? order by ref',(i,))]
        for u in set(group(refs)):edges[u].append([relation,txt,refs])
    existing={tuple(sorted((a,b))) for a,b in db.execute('select l.ref,r.ref from witness l join witness r on l.id=r.id where l.ref<r.ref')}
    for row in Path('boundaries.txt').read_text(encoding='utf8').splitlines():
        a,b,why=row.split(' ',2)
        a,b=sorted([ref(a),ref(b)])
        assert books[a]!=books[b] and (a,b) not in existing
        db.execute('insert into semantic_boundary values(?,?,?)',(a,b,why))
        for u in group([a,b]):edges[u].append(['LIMIT',why,[a,b]])
    pairs=[]; best=defaultdict(dict)
    for i,j in combinations(range(len(data)),2):
        a,b=data[i][0],data[j][0]
        if grouped[a]==grouped[b]:continue
        l,m=round(float(x[i,j])*10000),round(float(z[i,j])*10000)
        pairs.append((i,j,l,m))
        for u,v in ((a,b),(b,a)):
            other=grouped[v]
            # Ranking is for navigation, not probability, truth or evidence.
            best[u][other]=max(best[u].get(other,(-100000,'',0,0)),(l+m,v,l,m))
    assert len(pairs)==106607 and all(len(best[u])==3 for u in units)
    db.executemany('insert into semantic_pair values(?,?,?,?)',pairs)
    # Compare focal claims independently of general chapter similarity.
    # A shared code is a reading path, never an assertion of equivalence.
    db.executescript("""
    CREATE VIEW topic_crosswalk AS
    SELECT x.unit unit_a,y.unit unit_b,x.topic,x.anchor ref_a,y.anchor ref_b
    FROM unit_coverage x JOIN unit_coverage y ON x.topic=y.topic
    WHERE x.unit<y.unit AND x.book<>y.book;
    CREATE VIEW semantic_evidence AS
      SELECT 'C'||l.id group_id,l.ref left_ref,r.ref right_ref,c.relation kind,c.note note
      FROM witness l JOIN witness r ON l.id=r.id AND l.ref<r.ref
      JOIN passage a ON a.ref=l.ref JOIN passage b ON b.ref=r.ref
      JOIN comparison c ON c.id=l.id WHERE a.book<>b.book
      UNION ALL
      SELECT 'B'||left_ref||'/'||right_ref,left_ref,right_ref,'LIMIT',reason FROM semantic_boundary;
    CREATE VIEW evidence_units AS
      SELECT DISTINCT group_id,
      min(l.unit,r.unit) unit_a,max(l.unit,r.unit) unit_b
      FROM semantic_evidence s JOIN chapter_verse l ON l.ref=s.left_ref
      JOIN chapter_verse r ON r.ref=s.right_ref;
    CREATE TABLE cross_review(
      unit TEXT NOT NULL REFERENCES semantic_unit,other_book TEXT NOT NULL,
      candidate TEXT NOT NULL REFERENCES semantic_unit,
      same_topic INTEGER NOT NULL CHECK(same_topic IN(0,1)),
      evidenced INTEGER NOT NULL CHECK(evidenced IN(0,1)),
      PRIMARY KEY(unit,other_book),CHECK(unit<>candidate));
    """)
    paired={frozenset(x) for x in db.execute('select unit_a,unit_b from evidence_units')}
    topics={u:t for u,_,t,_ in data}
    focus=defaultdict(dict)
    for i,j,l,m in pairs:
        a,b=data[i][0],data[j][0]
        evidenced=int(frozenset((a,b)) in paired)
        same=int(topics[a]==topics[b])
        for u,v in [(a,b),(b,a)]:
            other=grouped[v]
            rank=(evidenced,same,l+m,v,l,m)
            focus[u][other]=max(focus[u].get(other,(-1,)),rank)
    scores={frozenset((data[i][0],data[j][0])):(l,m) for i,j,l,m in pairs}
    # Keep the reviewed V4 referrals stable when the cleaned edition shifts LSA ties.
    with Path("data/routes_v4.csv").open(encoding="utf8",newline="") as stream:
        for u,g,v in list(csv.reader(stream))[1:]:
            if grouped[v]!=g or focus[u][g][:2]!=(0,0) or topics[u]==topics[v] or frozenset((u,v)) in paired:
                raise ValueError((u,g,v))
            l,m=scores[frozenset((u,v))]
            focus[u][g]=(0,0,l+m,v,l,m)
    for u,by_book in focus.items():
        for g,(ev,same,_,v,l,m) in by_book.items():
            db.execute('insert into cross_review values(?,?,?,?,?)',(u,g,v,same,ev))
    db.execute("CREATE INDEX ix_pair_b ON semantic_pair(b)")
    db.executescript("""
    CREATE TABLE lens(topic TEXT PRIMARY KEY,first_ref TEXT NOT NULL REFERENCES passage,
      second_ref TEXT NOT NULL REFERENCES passage,caution TEXT NOT NULL);
    CREATE VIEW focus_review AS
      SELECT s.unit,s.book,s.anchor,s.statement,s.topic,
        CASE WHEN p.book=s.book THEN l.second_ref ELSE l.first_ref END AS contrast_ref,
        l.caution
      FROM unit_coverage s JOIN lens l ON s.topic=l.topic JOIN passage p ON p.ref=l.first_ref;
    """)
    for line in Path('lenses.txt').read_text(encoding='utf8').splitlines():
        topic,r1,r2,caution=line.split(' ',3)
        left,right=ref(r1),ref(r2)
        assert books[left]!=books[right]
        db.execute("insert into lens values(?,?,?,?)",(topic,left,right,caution))
    payload['lenses']={u:[c,t] for u,c,t in db.execute("select unit,contrast_ref,caution from focus_review")}
    assert len(payload['lenses'])==540
    for t in ['lens','cross_review','semantic_unit','semantic_pair','semantic_boundary','unit_no']:
        for op in ['UPDATE','INSERT','DELETE']:
            db.execute(f"CREATE TRIGGER freeze_{t}_{op} BEFORE {op} ON {t} BEGIN SELECT RAISE(ABORT,'Versioned snapshot');END;")
    payload['meaning']={u:[k,t,c,[[g,v,l,m,ev,same] for g,(ev,same,_,v,l,m) in sorted(focus[u].items())],edges[u]] for u,k,t,c in data}
    for table in ['unit_coverage','pair_report','semantic_boundary','cross_review','topic_crosswalk','semantic_evidence','focus_review']:
        cur=db.execute('select * from '+table)
        with open(root/(table+'.csv'),'w',encoding='utf-8-sig',newline='') as f:
            out=csv.writer(f);out.writerow([e[0] for e in cur.description]);out.writerows(cur)
    db.commit()
