"""Busca METAR e TAF das estações do site e grava data/wx.json (roda no GitHub Actions).
Ordem das fontes:
 1. API da REDEMET, se o repositório tiver o secret REDEMET_API_KEY;
 2. AISWEB, se tiver os secrets AISWEB_API_KEY e AISWEB_API_PASS;
 3. consulta automática pública da REDEMET (sem chave);
 4. aviationweather.gov, só para estação que nenhuma fonte do DECEA trouxe."""
import json, re, os, urllib.request, urllib.parse, datetime, calendar

src = open('data/stations.js', encoding='utf-8').read()
ids = re.findall(r'\["(S[A-Z]{3})"', src)
now = datetime.datetime.now(datetime.timezone.utc)
out = {'updated': now.strftime('%Y-%m-%dT%H:%M:%SZ'), 'metar': {}, 'taf': {}, 'log': []}

def http(u, timeout=40):
    r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (rotas-marte; site estatico)'})
    with urllib.request.urlopen(r, timeout=timeout) as f:
        return f.read().decode('utf-8', 'replace')

def obs_time(raw):
    """Hora da observação a partir do grupo ddhhmmZ (mês atual ou anterior)."""
    m = re.search(r'\b(\d{2})(\d{2})(\d{2})Z\b', raw or '')
    if not m: return None
    d, h, mi = map(int, m.groups())
    y, mo = now.year, now.month
    if d > now.day + 1:
        mo -= 1
        if mo == 0: y, mo = y - 1, 12
    try:
        return calendar.timegm(datetime.datetime(y, mo, d, h, mi).timetuple())
    except ValueError:
        return None

def put_metar(raw, srcname):
    raw = re.sub(r'\s+', ' ', raw).strip().rstrip('=').strip()
    m = re.match(r'(?:METAR|SPECI)(?: COR)? (S[A-Z0-9]{3})\b', raw)
    if not m: return
    i, t = m.group(1), obs_time(raw)
    old = out['metar'].get(i)
    if not old or (t or 0) >= (old.get('obsTime') or 0):
        out['metar'][i] = {'icaoId': i, 'rawOb': raw, 'obsTime': t, 'src': srcname}

def put_taf(raw, srcname):
    raw = re.sub(r'\s+', ' ', raw).strip().rstrip('=').strip()
    m = re.match(r'TAF(?: AMD| COR)? (S[A-Z0-9]{3})\b', raw)
    if not m: return
    i = m.group(1)
    t = obs_time(raw)
    old = out['taf'].get(i)
    if not old or (t or 0) >= (old.get('issue') or 0):
        out['taf'][i] = {'icaoId': i, 'rawTAF': raw, 'issue': t, 'src': srcname}

def chunks(n):
    for k in range(0, len(ids), n): yield ids[k:k + n]

# 1. API REDEMET (precisa de chave)
key = os.environ.get('REDEMET_API_KEY', '').strip().strip('"\'').strip()
if key:
    # diagnóstico sem expor a chave: só o tamanho e se tem caractere estranho
    out['log'].append(f'REDEMET chave: {len(key)} caracteres, ' + ('só letras e números' if key.isalnum() else 'tem caracteres além de letras e números'))
    ini = (now - datetime.timedelta(hours=3)).strftime('%Y%m%d%H'); fim = now.strftime('%Y%m%d%H')
    for kind, fn in (('metar', put_metar), ('taf', put_taf)):
        for c in chunks(8):
            q = {}
            if kind == 'metar': q.update(data_ini=ini, data_fim=fim)
            u = f'https://api-redemet.decea.mil.br/mensagens/{kind}/{",".join(c)}' + ('?' + urllib.parse.urlencode(q) if q else '')
            try:
                # chave no cabeçalho X-Api-Key, como no e-mail do token (fica fora do endereço)
                rq = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (rotas-marte; site estatico)', 'X-Api-Key': key})
                with urllib.request.urlopen(rq, timeout=40) as f: j = json.loads(f.read().decode('utf-8', 'replace'))
                for x in (j.get('data') or {}).get('data') or []:
                    fn(x.get('mens') or '', 'REDEMET')
            except urllib.error.HTTPError as e:
                try: body = e.read().decode('utf-8', 'replace')[:160]
                except Exception: body = ''
                out['log'].append(f'REDEMET API {kind}: HTTP {e.code} {body!r}')
            except Exception as e:
                out['log'].append(f'REDEMET API {kind}: {type(e).__name__} {str(e)[:120]}')

# diagnóstico da chave (sem expor a chave): compara as respostas da REDEMET para outras formas de enviar
if key and not any(v['src'] == 'REDEMET' for v in out['metar'].values()):
    def _probe(label, url, hdr):
        try:
            rq = urllib.request.Request(url, headers=dict({'User-Agent': 'Mozilla/5.0 (rotas-marte; site estatico)'}, **hdr))
            with urllib.request.urlopen(rq, timeout=30) as f: b = f.read().decode('utf-8', 'replace'); c = f.status
        except urllib.error.HTTPError as e:
            c = e.code
            try: b = e.read().decode('utf-8', 'replace')
            except Exception: b = ''
        except Exception as e:
            c, b = type(e).__name__, str(e)
        b = ' '.join(b.replace(key, '***').split())[:110]
        out['log'].append(f'REDEMET teste {label}: {c} {b!r}')
    base = 'https://api-redemet.decea.mil.br/mensagens/metar/SBMT'
    _probe('sem chave', base, {})
    _probe('chave falsa no cabeçalho', base, {'X-Api-Key': 'x' * len(key)})
    _probe('chave no endereço (api_key)', base + '?' + urllib.parse.urlencode({'api_key': key}), {})
    _probe('chave no cabeçalho apikey', base, {'apikey': key})

# 2. AISWEB (precisa de chave e senha)
ak, ap = os.environ.get('AISWEB_API_KEY', '').strip(), os.environ.get('AISWEB_API_PASS', '').strip()
if ak and ap:
    for i in ids:
        if i in out['metar'] and i in out['taf']: continue
        try:
            x = http('https://aisweb.decea.mil.br/api/?' + urllib.parse.urlencode({'apiKey': ak, 'apiPass': ap, 'area': 'met', 'icaoCode': i}))
            m = re.search(r'<metar>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</metar>', x, re.S)
            t = re.search(r'<taf>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</taf>', x, re.S)
            if m and m.group(1).strip() and i not in out['metar']:
                r = m.group(1).strip(); put_metar(r if r.startswith(('METAR', 'SPECI')) else 'METAR ' + r, 'AISWEB')
            if t and t.group(1).strip() and i not in out['taf']:
                r = t.group(1).strip(); put_taf(r if r.startswith('TAF') else 'TAF ' + r, 'AISWEB')
        except Exception as e:
            out['log'].append(f'AISWEB {i}: {type(e).__name__} {str(e)[:120]}')

# 3. consulta automática pública da REDEMET
for kind, fn in (('metar', put_metar), ('taf', put_taf)):
    miss = [i for i in ids if i not in out[kind]]
    for k in range(0, len(miss), 8):
        c = miss[k:k + 8]
        u = 'https://redemet.decea.mil.br/api/consulta_automatica/index.php?' + urllib.parse.urlencode({'local': ','.join(c), 'msg': kind})
        try:
            x = http(u)
            for blk in re.findall(r'((?:METAR|SPECI|TAF)\b.*?=)', x, re.S):
                fn(blk, 'REDEMET')
            if not re.search(r'(METAR|SPECI|TAF) S', x):
                out['log'].append(f'REDEMET consulta {kind} {",".join(c)}: sem mensagem ({x.strip()[:100]!r})')
        except Exception as e:
            out['log'].append(f'REDEMET consulta {kind}: {type(e).__name__} {str(e)[:120]}')

# 4. aviationweather.gov para o que faltou
miss = [i for i in ids if i not in out['metar']]
if miss:
    try:
        for x in json.loads(http('https://aviationweather.gov/api/data/metar?ids=' + ','.join(miss) + '&format=json&hours=3') or '[]'):
            if x.get('rawOb'): put_metar(x['rawOb'] if x['rawOb'].startswith(('METAR', 'SPECI')) else 'METAR ' + x['rawOb'], 'aviationweather.gov')
    except Exception as e:
        out['log'].append(f'AWC metar: {type(e).__name__} {str(e)[:120]}')
miss = [i for i in ids if i not in out['taf']]
for k in range(0, len(miss), 4):
    try:
        for x in json.loads(http('https://aviationweather.gov/api/data/taf?ids=' + ','.join(miss[k:k + 4]) + '&format=json') or '[]'):
            if x.get('rawTAF'): put_taf(x['rawTAF'], 'aviationweather.gov')
    except Exception as e:
        out['log'].append(f'AWC taf: {type(e).__name__} {str(e)[:120]}')

# 5. Avisos e produtos da REDEMET para a área de São Paulo (só com a chave): SIGMET, AIRMET e GAMET das FIR
#    que cobrem o estado (SBCW e SBBS), avisos de aeródromo, e o endereço das imagens de radar, satélite e SIGWX.
FIRS = ('SBCW', 'SBBS')
SP_BOX = (-25.5, -53.5, -19.5, -44.0)  # lat_min, lon_min, lat_max, lon_max
def redemet(path):
    rq = urllib.request.Request('https://api-redemet.decea.mil.br' + path, headers={'User-Agent': 'Mozilla/5.0 (rotas-marte; site estatico)', 'X-Api-Key': key})
    with urllib.request.urlopen(rq, timeout=40) as f: return f.read().decode('utf-8', 'replace')
if key:
    prod = {'firs': list(FIRS)}
    for kind in ('sigmet', 'airmet', 'gamet'):
        try:
            j = json.loads(redemet(f'/mensagens/{kind}/?pais=Brasil'))
            prod[kind] = [{'fir': x.get('id_fir'), 'de': x.get('validade_inicial'), 'ate': x.get('validade_final'), 'mens': re.sub(r'\s+', ' ', x.get('mens') or '').strip()}
                          for x in (j.get('data') or {}).get('data') or [] if x.get('id_fir') in FIRS]
        except Exception as e:
            out['log'].append(f'REDEMET {kind}: {type(e).__name__} {str(e)[:120]}')
    try:
        av = []
        for c in chunks(8):
            j = json.loads(redemet('/mensagens/aviso/' + ','.join(c)))
            av += [re.sub(r'\s+', ' ', x.get('mens') or '').strip() for x in (j.get('data') or {}).get('data') or []]
        prod['avisos_aerodromo'] = av
    except Exception as e:
        out['log'].append(f'REDEMET aviso: {type(e).__name__} {str(e)[:120]}')
    try:
        j = json.loads(redemet('/produtos/radar/maxcappi?anima=1'))
        rad = []
        for grp in (j.get('data') or {}).get('radar') or []:
            for x in grp or []:
                try:
                    a, b, c2, d = float(x['lat_min']), float(x['lon_min']), float(x['lat_max']), float(x['lon_max'])
                except Exception: continue
                if a < SP_BOX[2] and c2 > SP_BOX[0] and b < SP_BOX[3] and d > SP_BOX[1] and x.get('path'):
                    rad.append({'radar': x.get('nome'), 'hora_utc': x.get('data'), 'imagem': x.get('path'),
                                'area': [round(a, 3), round(b, 3), round(c2, 3), round(d, 3)]})
        prod['radar'] = rad
    except Exception as e:
        out['log'].append(f'REDEMET radar: {type(e).__name__} {str(e)[:120]}')
    try:
        j = json.loads(redemet('/produtos/satelite/realcada?anima=1'))
        s0 = ((j.get('data') or {}).get('satelite') or [])[-1:]
        if s0: prod['satelite'] = {'tipo': 'realçada', 'hora_utc': s0[0].get('data'), 'imagem': s0[0].get('path')}
    except Exception as e:
        out['log'].append(f'REDEMET satelite: {type(e).__name__} {str(e)[:120]}')
    try:
        u = redemet('/produtos/sigwx').strip().strip('"')
        if u.startswith('https://'): prod['sigwx'] = {'imagem': u}
    except Exception as e:
        out['log'].append(f'REDEMET sigwx: {type(e).__name__} {str(e)[:120]}')
    out['produtos'] = prod

# descarta METAR com mais de 3 h
cut = now.timestamp() - 3 * 3600
for i in list(out['metar']):
    if (out['metar'][i].get('obsTime') or 0) < cut: del out['metar'][i]

srcs = sorted({v['src'] for v in list(out['metar'].values()) + list(out['taf'].values())}, key=lambda s: s != 'REDEMET')
out['source'] = ' e '.join(srcs) if srcs else 'nenhuma fonte respondeu'
dec = sum(1 for v in out['metar'].values() if v['src'] in ('REDEMET', 'AISWEB'))
out['note'] = ('METAR e TAF da REDEMET (DECEA).' if srcs == ['REDEMET'] else
               'A etiqueta ao lado de cada mensagem diz de onde ela veio; a fonte oficial é a REDEMET.')
# nunca publicar chave ou senha: apaga qualquer ocorrência delas do que vai para o site e para o log
txt = json.dumps(out, ensure_ascii=False, indent=0)
for sec in (key, ak, ap):
    if sec: txt = txt.replace(sec, '***'); out['log'] = [l.replace(sec, '***') for l in out['log']]
open('data/wx.json', 'w', encoding='utf-8').write(txt)
print(len(out['metar']), 'METAR', len(out['taf']), 'TAF', 'DECEA:', dec, out['source'])
for l in out['log']: print('  ', l)
