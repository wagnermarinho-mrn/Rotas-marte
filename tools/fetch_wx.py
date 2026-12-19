"""Busca METAR e TAF das estações do site e grava data/wx.json (roda no GitHub Actions)."""
import json, re, urllib.request, datetime
src = open('data/stations.js', encoding='utf-8').read()
ids = re.findall(r'\["(S[A-Z]{3})"', src)
q = ','.join(ids)
def get(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'rotas-marte-site'})
    with urllib.request.urlopen(r, timeout=40) as f:
        t = f.read().decode('utf-8')
    return json.loads(t) if t.strip() else []
out = {'updated': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'metar': {}, 'taf': {}}
try:
    for x in get(f'https://aviationweather.gov/api/data/metar?ids={q}&format=json&hours=3'):
        i = x.get('icaoId'); 
        if i and (i not in out['metar'] or (x.get('obsTime') or 0) > (out['metar'][i].get('obsTime') or 0)):
            out['metar'][i] = {k: x.get(k) for k in ('icaoId', 'rawOb', 'obsTime', 'fltCat')}
except Exception as e:
    out['metar_error'] = str(e)
tafs = []
for k in range(0, len(ids), 4):
    try:
        tafs += get('https://aviationweather.gov/api/data/taf?ids=' + ','.join(ids[k:k + 4]) + '&format=json')
    except Exception as e:
        out['taf_error'] = str(e)
try:
    for x in tafs:
        i = x.get('icaoId')
        if i and (i not in out['taf'] or str(x.get('issueTime') or '') > str(out['taf'][i].get('issueTime') or '')):
            out['taf'][i] = {k: x.get(k) for k in ('icaoId', 'rawTAF', 'issueTime')}
except Exception as e:
    out['taf_error'] = str(e)
json.dump(out, open('data/wx.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(out['metar']), 'METAR', len(out['taf']), 'TAF')
