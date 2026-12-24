import json,re,html,numpy as np,base64,math,collections,os
raw={m['id']:m for m in json.load(open('raw.json'))}
par={i:i for i in raw}
def f(x):
    while par[x]!=x: par[x]=par[par[x]];x=par[x]
    return x
OK={'SEQUEL','PREQUEL','SUMMARY','COMPILATION'}; SIDE={'PARENT','SIDE_STORY'}  # side stories merge unless both are full TV series (keeps each Gundam separate)
for m in raw.values():
    for e in m['relations']['edges']:
        n=e['node']['id']
        if n in raw and (e['relationType'] in OK or e['relationType'] in SIDE and not (m['format']==raw[n]['format']=='TV')): par[f(m['id'])]=f(n)
G=collections.defaultdict(list)
for i in raw: G[f(i)].append(raw[i])
reps=[]
for g in G.values():
    g.sort(key=lambda m:-m['popularity']); r=g[0]
    if len(r['tags'])<3 or not r['description'] or r['status']=='NOT_YET_RELEASED': continue
    r['fam']=g; reps.append(r)
reps.sort(key=lambda m:-m['popularity']); N=len(reps)
idx={m['id']:k for k,r in enumerate(reps) for m in r['fam']}
print(N,'biggest families',[(r['title']['romaji'],len(r['fam'])) for r in sorted(reps,key=lambda r:-len(r['fam']))[:8]])
# tags
names={}; 
for r in reps:
    v={t['name']:t['rank']/100 for t in r['tags']}
    for g in r['genres']: v['g:'+g]=.8
    r['v']=v
    for t in v: names.setdefault(t,len(names))
df=collections.Counter(t for r in reps for t in r['v'])
T=np.zeros((N,len(names)))
for k,r in enumerate(reps):
    for t,w in r['v'].items(): T[k,names[t]]=w**1.5*math.log(N/df[t]+1)
T/=np.linalg.norm(T,axis=1,keepdims=True)
def clean(d):
    d=re.sub(r'<[^>]+>',' ',html.unescape(d)); d=re.sub(r'\((Source|Note)[^)]*\)|\[Written by[^\]]*\]|Notes?:.*','',d,flags=re.S|re.I); return re.sub(r'\s+',' ',d).strip()
cache=dict(np.load('emb_cache.npz')) if os.path.exists('emb_cache.npz') else {}
miss=[r for r in reps if str(r['id']) not in cache]
print('embedding',len(miss),'synopses')
if miss:
    from fastembed import TextEmbedding
    for r,v in zip(miss,TextEmbedding('BAAI/bge-small-en-v1.5').embed([clean(r['description'])[:1500] for r in miss],batch_size=8)): cache[str(r['id'])]=v
    np.savez('emb_cache.npz',**cache)
E=np.array([cache[str(r['id'])] for r in reps])
E=E-E.mean(0); E/=np.linalg.norm(E,axis=1,keepdims=True)
def red(X,d):
    U,S,V=np.linalg.svd(X,full_matrices=False); Y=U[:,:d]*S[:d]; Y/=np.linalg.norm(Y,axis=1,keepdims=True)
    A=X@X.T;B=Y@Y.T
    hit=np.mean([len(set(np.argsort(-A[i])[:21])&set(np.argsort(-B[i])[:21]))/21 for i in range(0,N,10)])
    print('dims',d,'top20 kept',round(hit,2)); return Y
TY=red(T,160);EY=red(E,160)
q=lambda Y:np.clip(np.round(Y*127/np.abs(Y).max()),-127,127).astype(np.int8)
# recs
R=collections.defaultdict(float)
for m in raw.values():
    a=idx.get(m['id'])
    if a is None: continue
    for n in m['recommendations']['nodes']:
        if n['mediaRecommendation'] and n['rating']>0:
            b=idx.get(n['mediaRecommendation']['id'])
            if b is not None and b!=a: R[min(a,b),max(a,b)]+=n['rating']
print('rec pairs',len(R),'titles with one',len({x for p in R for x in p}))
bad={t['name'] for r in reps for t in r['tags'] if t['isGeneralSpoiler'] or t['isAdult'] or t['category']=='Sexual Content'}
tl=[t for t in names if t not in bad and not t.startswith('g:')]; ti={t:i for i,t in enumerate(tl)}
rows=[]
rec=collections.defaultdict(list)
for (a,b),w in R.items(): rec[a]+=[b,int(w)]
for k,r in enumerate(reps):
    en,ro=r['title']['english'],r['title']['romaji']; t=en or ro
    al={x for m in r['fam'] for x in (m['title']['english'],m['title']['romaji']) if x}|{s for s in r['synonyms'] if s.isascii() and 1<len(s)<40}
    al.discard(t)
    tg=[x for y in sorted(((x['rank'],x['name']) for x in r['tags'] if x['name'] in ti and not x['isMediaSpoiler']),reverse=True)[:16] for x in (ti[y[1]],y[0])]
    st=r['studios']['nodes']
    rows.append(dict(i=r['id'],t=t,a=sorted(al,key=len)[:14],y=r['seasonYear'],f=r['format'],s=r['averageScore'],e=r['episodes'],n=len(r['fam']),st=st[0]['name'] if st else '',g=r['genres'],tg=tg,r=rec[k],p=r['popularity']))
QT,QE=q(TY),q(EY)
for k,o in enumerate(rows): o['vt']=base64.b64encode(QT[k].tobytes()).decode(); o['ve']=base64.b64encode(QE[k].tobytes()).decode()
os.makedirs('site',exist_ok=True)
j=lambda o:json.dumps(o,ensure_ascii=False,separators=(',',':'))
open('site/anime.json','w').write('[\n'+',\n'.join(map(j,rows))+'\n]'); open('site/tags.json','w').write(j(tl))
print(os.path.getsize('site/anime.json'))
Z=lambda x:(x-x.mean())/x.std()
def near(k,w=(.45,.20,.35)):
    a=Z(TY@TY[k]);b=Z(EY@EY[k]);c=np.zeros(N)
    for (x,y),v in R.items():
        if x==k:c[y]=v
        if y==k:c[x]=v
    c=np.log1p(c);c=c/max(c.max(),1)*5
    s=w[0]*a+w[1]*b+w[2]*c;s[k]=-9
    return [rows[i]['t'][:32] for i in np.argsort(-s)[:10]]
for n in ['Death Note','Cowboy Bebop','Frieren','Haikyu','Initial D','Spy x Family',"Your Name",'Vinland']:
    k=next((i for i,o in enumerate(rows) if n.lower() in o['t'].lower()),None)
    if k is not None: print('\n',rows[k]['t'],'→',near(k),'\n   text only:',near(k,(0,1,0))[:5])
