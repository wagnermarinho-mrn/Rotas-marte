import os, urllib.request, json
key = os.environ.get('REDEMET_API_KEY','').strip()
ak, ap = os.environ.get('AISWEB_API_KEY','').strip(), os.environ.get('AISWEB_API_PASS','').strip()
print('AISWEB key set:', bool(ak), bool(ap))
B='https://api-redemet.decea.mil.br'
for p in ['/mensagens/sigmet/?pais=Brasil','/mensagens/airmet/?pais=Brasil','/mensagens/gamet/?pais=Brasil','/mensagens/aviso/SBST','/mensagens/meteograma/SBST',
          '/produtos/radar/maxcappi?anima=1','/produtos/satelite/realcada?anima=1','/produtos/sigwx','/produtos/stsc','/aerodromos/info?localidade=SBST','/aerodromos/?pais=Brasil']:
    try:
        r=urllib.request.Request(B+p,headers={'X-Api-Key':key,'User-Agent':'Mozilla/5.0 (rotas-marte)'})
        t=urllib.request.urlopen(r,timeout=40).read().decode('utf-8','replace')
        print('OK',p,len(t),t[:700].replace(key,'***'))
    except Exception as e:
        b=''
        try: b=e.read().decode()[:200]
        except Exception: pass
        print('ERR',p,type(e).__name__,str(e)[:80],b)
if ak and ap:
    import urllib.parse
    for a in [{'area':'notam','icaoCode':'SBST'},{'area':'notam','icaoCode':'SBCW'},{'area':'sol','icaoCode':'SBST','dt':'2026-12-21'}]:
        try:
            u='https://aisweb.decea.mil.br/api/?'+urllib.parse.urlencode({'apiKey':ak,'apiPass':ap,**a})
            t=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=40).read().decode('utf-8','replace')
            print('AISWEB OK',a,len(t),t[:600].replace(ak,'***').replace(ap,'***'))
        except Exception as e: print('AISWEB ERR',a,e)
