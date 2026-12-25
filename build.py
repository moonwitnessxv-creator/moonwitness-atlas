import re,json,sqlite3,csv,os,hashlib,collections,zipfile,shutil
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
root=Path('dist')
root.mkdir(exist_ok=True)
from urllib.request import urlopen
cache=Path('.cache')
cache.mkdir(exist_ok=True)
with open('sources.csv',encoding='utf-8-sig') as f:
 for name,row in zip(['q','a','id','e','b'],csv.DictReader(f),strict=True):
  file=cache/name
  raw=file.read_bytes() if file.exists() else urlopen(row['source'],timeout=90).read()
  if hashlib.sha256(raw).hexdigest()!=row['sha256']:
   raise ValueError('Input changed. Review edition before rebuilding '+name)
  if not file.exists():file.write_bytes(raw)

db=sqlite3.connect(':memory:')
old=Path('seed.sql').read_text().split('CREATE TRIGGER spell')[0]
old=old.replace('PSA 49:16','PSA 49:15').replace('PSA 89:49','PSA 89:48')
db.executescript(old+'COMMIT;')
def rows(q,*args):return db.execute(q,args).fetchall()
def add(t,*a):db.execute('insert into '+t+' values('+','.join('?'*len(a))+')',a)
def rid(i):return 'R%06d'%i
def read(s):return json.load(open('.cache/'+s))
def qq(s):return {(c['number'],a['numberInSurah']):a['text'] for c in read(s)['data']['surahs'] for a in c['ayahs']}
ar,idn,en,uth=map(qq,['a','id','e','q'])
assert ar.keys()==idn.keys()==en.keys()==uth.keys() and len(ar)==6236
src={};by={};manifest=[]
for name in ['q','a','id','e','b']:
 u='https://api.alquran.cloud/v1/quran/'+read(name)['data']['edition']['identifier'] if name!='b' else 'https://raw.githubusercontent.com/thiagobodruk/bible/master/json/en_kjv.json'
 manifest.append([u,hashlib.sha256(Path('.cache/'+name).read_bytes()).hexdigest()])
for c,v in ar:src['QS %s:%s'%(c,v)]=[ar[c,v],idn[c,v],en[c,v]]
b=read('b')
books='GEN EXO LEV NUM DEU PSA MAT MRK LUK JHN'.split()
sections='Kejadian Keluaran Imamat Bilangan Ulangan Mazmur Matius Markus Lukas Yohanes'.split()
for i,(m,n) in enumerate(zip([0,1,2,3,4,18,39,40,41,42],[1533,1213,859,1288,959,2461,1071,678,1151,879])):
 ch=b[m]['chapters'];assert sum(map(len,ch))==n
 for c,vs in enumerate(ch,1):
  for v,s in enumerate(vs,1):src[f'{books[i]} {c}:{v}']=['','',s]
assert len(src)==18328
# Only these verified suffixes in the pinned KJV edition are apparatus.
markers={'EXO 17:16':' , therefore','EXO 32:11':' : Heb.', 'EXO 32:29':' , because every man','PSA 89:18':' …: or,','PSA 118:23':' …: Heb.', 'PSA 148:1':' . Praise:'}
cuts={}
for ref,marker in markers.items():
 text=src[ref][2]
 if text.count(marker)!=1:raise ValueError(ref)
 clean=text.split(marker)[0]
 assert clean.endswith(('.', '?'))
 cuts[ref]=len(clean)
 src[ref][2]=clean
db.execute('pragma defer_foreign_keys=ON')
for k,(a,y,e) in src.items():
 assert e.strip()
 ab,z=k.split();c,v=map(int,z.split(':'));q=ab=='QS'
 w='Quran' if q else 'Taurat' if ab in books[:5] else 'Zabur' if ab=='PSA' else 'Injil'
 u='https://quran.com/'+z if q else f'https://www.bible.com/bible/1/{ab}.{c}.{v}.KJV'
 vals=(w,'Al-Quran' if q else sections[books.index(ab)],c,v,u)
 db.execute('insert into passage values(?,?,?,?,?,?) on conflict(ref) do update set verse=excluded.verse,url=excluded.url',(k,*vals))
 by[k]=w
db.commit()
db.executescript("""
CREATE TABLE edition_map(tb_ref TEXT PRIMARY KEY,ref TEXT UNIQUE NOT NULL REFERENCES passage);
CREATE TABLE scan(ref TEXT PRIMARY KEY REFERENCES passage,digest TEXT NOT NULL);
CREATE TABLE mention(rid TEXT REFERENCES cohort,ref TEXT REFERENCES passage,token TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('NAME','CHECK')),PRIMARY KEY(rid,ref));
CREATE TABLE tag(ref TEXT REFERENCES passage,topic TEXT NOT NULL,PRIMARY KEY(ref,topic));
CREATE TABLE arc(id INTEGER PRIMARY KEY,label TEXT NOT NULL,first_ref TEXT REFERENCES passage,last_ref TEXT REFERENCES passage,UNIQUE(label,first_ref,last_ref));
CREATE TABLE arc_person(id INTEGER REFERENCES arc,rid TEXT REFERENCES cohort,PRIMARY KEY(id,rid));
CREATE TABLE arc_ref(id INTEGER REFERENCES arc,ref TEXT REFERENCES passage,PRIMARY KEY(id,ref));
CREATE TABLE comparison(id INTEGER PRIMARY KEY,subject TEXT UNIQUE NOT NULL,relation TEXT NOT NULL CHECK(relation IN('PARALLEL','LIMIT','DIFFERENCE','THEME')),note TEXT NOT NULL);
CREATE TABLE witness(id INTEGER REFERENCES comparison,ref TEXT REFERENCES passage,PRIMARY KEY(id,ref));
CREATE TABLE reading(ref TEXT PRIMARY KEY REFERENCES passage,reason TEXT NOT NULL);
CREATE VIEW review AS SELECT ref,book,EXISTS(SELECT 1 FROM mention m WHERE m.ref=p.ref) name_hit,EXISTS(SELECT 1 FROM tag t WHERE t.ref=p.ref) topic_hit,EXISTS(SELECT 1 FROM arc_ref a WHERE a.ref=p.ref) in_range,EXISTS(SELECT 1 FROM witness w WHERE w.ref=p.ref) compared FROM passage p;
CREATE INDEX arc_by_ref ON arc_ref(ref);
CREATE INDEX witness_by_ref ON witness(ref);
CREATE INDEX mention_by_ref ON mention(ref);
""")
for x in rows("select ref from passage where ref in ('PSA 49:15','PSA 89:48','PSA 96:13')"):add('edition_map',{'PSA 49:15':'PSA 49:16','PSA 89:48':'PSA 89:49'}.get(x[0],x[0]),*x)
names='آدم إدريس نوح هود صالح إبراهيم لوط إسماعيل إسحاق يعقوب يوسف أيوب شعيب موسى هارون الكفل داوود سليمان إلياس اليسع يونس زكريا يحيى عيسى محمد'.split()
kj='Adam - Noah,Noe - - Abraham,Abram Lot Ishmael Isaac Jacob,Israel Joseph Job - Moses Aaron - David Solomon Elias,Elijah Eliseus,Elisha Jonas,Jonah Zacharias John Jesus,Christ -'.split()
for k,(a,y,e) in src.items():
 add('scan',k,hashlib.sha256((uth[tuple(map(int,k[3:].split(':')))] if a else e).encode()).hexdigest())
 if a:
  tokens=re.findall('[ء-ي]+',a)
  for i,n in enumerate(names,1):
   for token in tokens:
    if re.fullmatch('[وف]?[بلك]?'+n+'ا?',token):
     add('mention',rid(i),k,token,'CHECK' if i in [4,5,23] else 'NAME');break
  if k=='QS 61:6':add('mention',rid(25),k,'أحمد','CHECK')
 else:
  terms=set(re.findall('[a-z]+',e.lower()))
  for i,ns in enumerate(kj,1):
   for word in ns.split(','):
    if word.lower() in terms:
     add('mention',rid(i),k,word,'CHECK' if word in ['Israel','Joseph','Zacharias','John','Job','Christ','Ishmael','Adam','Lot'] else 'NAME');break
for i in (4,5,23):
 for k, in rows("select ref from mention where rid=? and ref like 'QS %'",rid(i)):
  bad=(i==4 and k.startswith('QS 2:')) or (i==23 and k in ['QS 20:74','QS 87:13','QS 8:42']) or (i==5 and k[3:] not in '7:73 7:75 7:77 11:61 11:62 11:66 11:89 26:142 27:45'.split())
  if bad:db.execute('delete from mention where ref=? and rid=?',(k,rid(i)))
  else:db.execute("update mention set status='NAME' where ref=? and rid=?",(k,rid(i)))
for i in [1,7,11,22,23]:
 for k,token in rows("select ref,token from mention where rid=? and ref not like 'QS %'",rid(i)):
  if i==7 and not re.search(r'\bLot\b',src[k][2]):db.execute('delete from mention where rid=? and ref=?',(rid(i),k))
  elif i==11 and by[k]=='Injil':db.execute('update mention set status="CHECK" where rid=? and ref=?',(rid(i),k))
regex={
'Manusia':'man men woman women human mankind people flesh children child son daughter born birth father mother brethren souls adam prophet prophets manusia umat anak kaum lelaki perempuan keturunan insan',
'Jin':'jinn jinni jins jin ifrit afrit genii',
'Setan dan Iblis':'satan satans satanic devil devils demon demons iblis syaitan setan evil.spirits?',
'Malaikat':'angel angels archangel cherub cherubim cherubims gabriel michael malaikat jibril mikail',
'Hewan':'beast beasts animal animals creature creatures cattle bird birds fowl fowls fish fishes sheep shepherd goats calf calves bullock ox oxen lamb lambs ass asses camel camels horse horses mule dog dogs ant ants spider fly bee bees swine serpent serpents snake lion lions dove doves eagle eagles raven ravens whale wolf wolves sow frogs locusts insect worms dragon leopard fox foxes sparrows kid ram rams hewan binatang burung ternak lebah ikan semut unta sapi kuda ular domba kambing gajah nyamuk lalat labah anjing hud babi',
'Tanaman':'tree trees palm palms grass herb herbs seed seeds corn wheat barley vine vines vineyard fruit fruits fig figs olive olives garden gardens root roots branch branches thorns leaf leaves flower flowers lilies cedar wood mustard harvest grain grow plant planted plants soweth sowing pohon buah tanaman kebun tumbuhan kurma zaitun anggur benih biji daun rumput kayu bunga',
'Penciptaan':'create created creation creator formed made beginning dust clay earth womb fashioned menciptakan diciptakan penciptaan janin rahim tanah',
'Ruh dan jiwa':'spirit spirits ghost soul souls breath ruh roh jiwa nyawa',
'Kematian':'death die dies died dying dead mortal perish sleep slain buried bury burial grave graves tomb tombs sepulchre sepulchres corpse mati kematian maut wafat kubur meninggal',
'Alam sesudah mati':'barzakh hades sheol grave graves pit abyss alam.kubur dunia.orang.mati',
'Kebangkitan':'resurrection raised raise risen quicken quickened trumpet trumpets bangkit dibangkitkan kebangkitan menghidupkan sangkakala',
'Hari akhir':'hereafter last.day hour end.of.the.world latter latter.day everlasting eternal akhirat kiamat kekal kesudahan',
'Pengumpulan':'gather gathered assembled gathereth gathering assembly dikumpulkan mengumpulkan dihimpun mahsyar',
'Catatan dan timbangan':'books book record written scales balance balances weighed weight deeds deeds timbangan ditimbang catatan dicatat amal',
'Penghakiman':'judgment judgement judge judged judging reckon reckoning account witness witnesses testimony condemn condemned hisab perhitungan pembalasan keputusan diadili saksi',
'Balasan':'reward rewards punishment torment recompense recompensed wages chastisement wrath mercy forgiven forgive vengeance balasan pahala azab siksa ampunan ganjaran',
'Surga dan neraka':'paradise heaven heavens hell fire damnation eternal.life kingdom.of.heaven kingdom.of.god gardens jannah jahannam surga syurga neraka jahanam firdaus'}
regex['Hewan']=regex['Hewan'].replace(' hud ',' ')
patterns={t:re.compile(r"\b(?:"+'|'.join(w.replace('.',r'\s+') for w in z.split())+r")\b",re.I) for t,z in regex.items()}
for k,(a,y,e) in src.items():
 for topic,pat in patterns.items():
  if pat.search(e+' '+y):add('tag',k,topic)
arcs=Path('arcs.txt').read_text().strip().splitlines()
order=list(src);idx={k:i for i,k in enumerate(order)}
def key(s):return re.sub('^([A-Z]+)',r'\1 ',s) if s[0].isalpha() else 'QS '+s
def span(s):
 first,_,last=s.partition('-');x=key(first)
 z=x if not last else x.split()[0]+' '+last if ':' in last else x.split(':')[0]+':'+last
 assert idx[x]<=idx[z],s
 return order[idx[x]:idx[z]+1]
for i,line in enumerate(arcs,1):
 ids,s,label=line.split(' ',2);rr=span(s)
 add('arc',i,label,rr[0],rr[-1])
 for j in ids.split(','):add('arc_person',i,rid(int(j)))
 for k in rr:add('arc_ref',i,k)
for i,line in enumerate(Path('parallel.txt').read_text().strip().splitlines(),1):
 t,ks,note=line.split(' ',2);title,info=note.split('|')
 add('comparison',i,title,t,info)
 for k in ks.split(','):add('witness',i,key(k))
 assert len(set(by[key(k)] for k in ks.split(',')))>1
for k,why in [('QS 61:6','Nama Ahmad eksplisit. Hubungan dengan Muhammad memerlukan pemetaan.'),('QS 37:102','Nama anak tidak disebut dalam ayat ini.'),('QS 18:65','Hamba yang ditemui Musa tidak disebut namanya dalam ayat ini.'),('QS 38:48','Tidak menetapkan padanan Zulkifli dengan tokoh kitab lain.'),('QS 19:56','Nama Idris tidak otomatis dipadankan dengan Henokh.'),('QS 27:23','Penguasa disebut sebagai perempuan tanpa nama pribadi.'),('QS 2:102','Harut dan Marut tidak digabungkan dengan Jibril atau Mikail.'),('QS 18:50','Iblis termasuk golongan jin. Tidak semua jin disebut Iblis.'),('QS 6:112','Sebutan setan meliputi manusia dan jin.'),('GEN 35:10','Israel sebagai nama Yakub. Penggunaan kolektif perlu konteks.'),('MAT 1:16','Yusuf dalam konteks Maryam dibedakan dari putra Yakub dalam Kejadian.'),('MRK 1:19','John dalam konteks anak Zebedeus tidak otomatis Yahya.'),('QS 55:68','Tumbuhan dalam gambaran taman tidak membuktikan pengadilan tumbuhan.'),('QS 6:38','Pengumpulan tidak dengan sendirinya menyatakan hisab moral yang identik.')]:add('reading',k,why)
# Separate source evidence from inherited editorial mappings.
db.executescript("""
CREATE TABLE mapping(nid INTEGER PRIMARY KEY REFERENCES name,basis TEXT NOT NULL);
CREATE TABLE text_match(ref TEXT PRIMARY KEY REFERENCES passage,cluster TEXT NOT NULL);
CREATE TABLE check_queue(ref TEXT PRIMARY KEY REFERENCES passage,reason TEXT NOT NULL);
CREATE VIEW evidence_only AS SELECT n.* FROM name n WHERE n.nid NOT IN (SELECT nid FROM mapping);
CREATE VIEW topic_summary AS SELECT t.topic,p.book,count(DISTINCT t.ref) n FROM tag t JOIN passage p USING(ref) GROUP BY t.topic,p.book;
""")
for n, in rows("select nid from name where category='SPELLING' or nid in (204,206)"):add('mapping',n,'Pemetaan editorial. Ejaan, padanan bahasa atau kaitan nama bukan pernyataan identitas eksplisit.')
for k, in rows("select ref from mention where rid='R000010' and token='Israel'"):
 if not k.startswith('GEN '):db.execute('delete from mention where rid=? and ref=?',(rid(10),k))
for k, in rows("select ref from mention where rid='R000011' and ref like 'MAT %' or rid='R000011' and ref like 'MRK %' or rid='R000011' and ref like 'LUK %' or rid='R000011' and ref like 'JHN %'"):
 db.execute('delete from mention where rid=? and ref=?',(rid(11),k))
for k in ['MAT 1:2','LUK 3:34','JHN 4:5']:
 if 'Joseph' in src[k][2]:add('mention',rid(11),k,'Joseph','CHECK')
for k in ['MRK 1:19','MRK 3:17','MAT 4:21','MAT 10:2','LUK 5:10','LUK 6:14','LUK 9:54']:
 db.execute('delete from mention where rid=? and ref=?',(rid(23),k))
groups=collections.defaultdict(list)
for k,(a,y,e) in src.items():
 txt=re.sub(r'[^a-zء-ي]+',' ',(a or e).lower()).strip()
 groups[txt].append(k)
for txt,ks in groups.items():
 if len(ks)>1:
  for k in ks:add('text_match',k,hashlib.sha256(txt.encode()).hexdigest()[:18])
for k in src:
 if k not in by:raise ValueError(k)
for k,nh,th,ran,comp in rows('select ref,name_hit,topic_hit,in_range,compared from review'):
 if not (nh or th or ran or comp):add('check_queue',k,'NO_SIGNAL')
 elif not comp:add('check_queue',k,'CONTEXT')
 else:add('check_queue',k,'PARALLEL_REVIEW')
for t in ['passage','creature','cohort','name','role','kinship','episode','participant','intention','impact','trait','stage','theme','scope','scan','mention','arc','arc_ref','arc_person','tag','mapping','comparison','witness','edition_map','reading','text_match','check_queue']:
 for op in ['INSERT','UPDATE','DELETE']:
  db.execute(f"CREATE TRIGGER freeze_{t}_{op} BEFORE {op} ON {t} BEGIN SELECT RAISE(ABORT,'Versioned snapshot');END;")
db.commit()
assert not rows('pragma foreign_key_check')
db.execute('pragma user_version=3')
terms=collections.defaultdict(list);ppl=collections.defaultdict(list);ac=collections.defaultdict(list);cw=collections.defaultdict(list)
for k,t in rows('select * from tag'):terms[k].append(t)
for i,k,token,status in rows('select * from mention'):ppl[k].append([i,status])
for i,r in rows('select * from arc_person'):ac[i].append(r)
for i,r in rows('select * from witness'):cw[i].append(r)
qqq=dict(rows('select * from check_queue'))
vv=[[k,by[k],terms[k],ppl[k],qqq[k]] for k in src]
d=dict(v=vv,p=rows("select rid,label from anbiya order by rid"),a=[[n,f,l,ac[i]] for i,n,f,l in rows('select * from arc')],c=[[t,z,n,cw[i]] for i,t,z,n in rows('select * from comparison')],r=rows('select * from reading'),s=rows('select * from simulation order by step'),topics=list(regex))
d["cuts"]=cuts
from qorpus import install
install(db,root,src,uth,idn,manifest,d)
out=root/'atlas.sqlite';out.unlink(missing_ok=True)
target=sqlite3.connect(out);db.backup(target);target.close()
(root/'atlas.sql').write_text('\n'.join(db.iterdump())+'\nPRAGMA foreign_keys=ON;\nPRAGMA user_version=3;')
def writecsv(f,head,vs):
 with open(root/(f+'.csv'),'w',encoding='utf-8-sig') as o:
  w=csv.writer(o);w.writerow(head);w.writerows(vs)
writecsv('sources',['source','sha256'],manifest)
for t in ['anbiya','arc','arc_person','mention','comparison','witness','topic_summary','reading','edition_map','simulation','text_match']:
 cur=db.execute('select * from '+t);writecsv(t,[x[0] for x in cur.description],cur)
urls=dict(rows('select ref,url from passage'))
writecsv('index',['ref','book','candidate_tags','name_or_candidate','review','url'],[[k,w,' | '.join(t),' | '.join(i+' '+s for i,s in z),q,urls[k]] for k,w,t,z,q in vv])
(root/'dictionary.json').write_text(json.dumps(regex,ensure_ascii=False,indent=2))
print('STATS',rows('select book,count(*),sum(topic_hit),sum(name_hit),sum(compared) from review group by book'),rows('select reason,count(*) from check_queue group by reason'),rows('select count(distinct cluster),count(*) from text_match'),rows('select count(*) from mention'),rows('select count(*) from tag'))
