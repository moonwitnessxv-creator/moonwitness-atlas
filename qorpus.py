"""Use the whole chapter as the reading unit; verse keys are anchors."""
from collections import defaultdict
from pathlib import Path
import json
import sqlite3

def install(db, root, src, uth, translations, manifest, payload):
    chapters = defaultdict(list)
    for ref, (_, _, english) in src.items():
        unit, number = ref.split(':')
        code, chapter = unit.split()
        ix = (int(chapter), int(number))
        pair = [uth[ix], translations[ix]] if code == 'QS' else [english]
        if int(number) != len(chapters[unit])+1 or not all(x.strip() for x in pair):
            raise ValueError(ref)
        chapters[unit].append(pair)
    if len(chapters) != 540:
        raise ValueError('Incomplete chapter inventory')
    db.executescript("""
    CREATE VIEW chapter_verse AS
      SELECT substr(ref,1,instr(ref,':')-1) AS unit,ref,book,section,chapter,verse FROM passage;
    CREATE VIEW qorpus AS
      SELECT unit,book,section,chapter,count(*) AS total FROM chapter_verse
      GROUP BY unit,book,section,chapter HAVING min(verse)=1 AND max(verse)=count(*);
    CREATE VIEW comparison_context AS
      SELECT DISTINCT w.id,c.unit FROM witness w JOIN chapter_verse c USING(ref);
    CREATE VIEW arc_context AS
      SELECT DISTINCT a.id,c.unit FROM arc_ref a JOIN chapter_verse c USING(ref);
    """)
    if dict(db.execute('select unit,total from qorpus')) != {k:len(v) for k,v in chapters.items()}:
        raise ValueError('Chapter index mismatch')
    from semantics import install_semantics
    install_semantics(db,root,src,payload)
    from route_review import install as install_routes
    install_routes(db,root,payload)
    payload['sources'] = [manifest[i] for i in (0,2,4)]
    payload['inventory'] = {k:len(v) for k,v in chapters.items()}
    page = Path('ui.txt').read_text(encoding='utf8')
    for local in [False,True]:
        payload['texts'] = chapters if local else {}
        raw = json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
        (root/('reader.html' if local else 'index.html')).write_text(page.replace('ATLAS_DATA',raw),encoding='utf8')
    # Separate private edition. Never include this copy in the public snapshot.
    db.commit()
    path=root/'reader.sqlite'
    path.unlink(missing_ok=True)
    private=sqlite3.connect(path)
    db.backup(private)
    private.executescript("""
    CREATE TABLE local_text(ref TEXT PRIMARY KEY REFERENCES passage,body TEXT NOT NULL,translation_id TEXT);
    CREATE VIEW full_context AS SELECT unit,verse,ref,body,translation_id FROM chapter_verse JOIN local_text USING(ref);
    """)
    private.executemany('INSERT INTO local_text VALUES(?,?,?)',(
        (f'{unit}:{v}',pair[0],pair[1] if len(pair)>1 else None)
        for unit,data in chapters.items() for v,pair in enumerate(data,1)))
    private.commit()
    private.close()
