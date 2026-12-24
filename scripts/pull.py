import json,time,urllib.request,urllib.error,os
Q='''query($p:Int){Page(page:$p,perPage:50){pageInfo{hasNextPage} media(type:ANIME,sort:POPULARITY_DESC,isAdult:false,format_not_in:[MUSIC]){id idMal title{romaji english} synonyms format status episodes seasonYear averageScore popularity genres description(asHtml:false) source coverImage{color} studios(isMain:true){nodes{name}} tags{name rank category isMediaSpoiler isGeneralSpoiler isAdult} relations{edges{relationType node{id type}}} recommendations(sort:RATING_DESC,perPage:15){nodes{rating mediaRecommendation{id}}}}}}'''
out=[];p=1
while p<=80:
    r=urllib.request.Request('https://graphql.anilist.co',json.dumps({'query':Q,'variables':{'p':p}}).encode(),{'Content-Type':'application/json','Accept':'application/json','User-Agent':'anime-map/1.0'})
    try:
        d=json.load(urllib.request.urlopen(r,timeout=40))
    except urllib.error.HTTPError as e:
        print(p,e.code,e.read()[:200],flush=True)
        if e.code==429: time.sleep(int(e.headers.get('Retry-After',60))+1);continue
        if e.code>=500: time.sleep(5);continue
        break
    except Exception as e: print(p,e,flush=True);time.sleep(5);continue
    out+=d['data']['Page']['media'];p+=1
    json.dump(out,open('raw.json','w'))
    if not d['data']['Page']['pageInfo']['hasNextPage']:break
    time.sleep(2.05)
print(len(out),out[-1]['title'],out[-1]['popularity'])
