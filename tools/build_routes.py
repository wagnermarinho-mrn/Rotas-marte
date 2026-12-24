"""Gera data/routes.js a partir dos HTMLs de rota já feitos.
Uso: python3 -I tools/build_routes.py   (rodar de dentro de site/)
Para acrescentar uma rota nova: coloque o HTML da rota em ../ (mesmo modelo, com <script id="d">),
o GPX em files/ e acrescente uma linha em ROUTES abaixo. Depois rode de novo e envie ao GitHub."""
import json, re, os, html, shutil

A = '..'  # pasta aviacao
ROUTES = [
  # id, html, origem, destino, nome do destino, tipos, variante, gpx, kml, fpl, data do briefing (None = plano padrão)
  dict(id='sbmt-sdco', src='Marte para Sorocaba (SDCO).html', o='SBMT', d='SDCO', dn='Sorocaba', kinds=['heli'], var='REH (padrão)', gpx='nexatlas/SBMT-SDCO.gpx', kml='nexatlas/SBMT-SDCO.kml'),
  dict(id='sbmt-sdyh', src='Marte para Campinas (SDYH).html', o='SBMT', d='SDYH', dn='Campinas (heliponto)', kinds=['heli'], var='REH (padrão)', gpx='nexatlas/SBMT-SDYH.gpx'),
  dict(id='sbmt-sjci', src='Marte para São José dos Campos (SJCI).html', o='SBMT', d='SJCI', dn='São José dos Campos (heliponto)', kinds=['heli'], var='REH (padrão)', gpx='nexatlas/SBMT-SJCI.gpx'),
  dict(id='sbmt-sjrx', src='Marte para heliponto da PM em Praia Grande (SJRX).html', o='SBMT', d='SJRX', dn='Praia Grande (heliponto)', kinds=['heli'], var='REH (padrão)', gpx='nexatlas/SBMT-SJRX.gpx'),
  dict(id='sbmt-sdub', src='ubatuba/Marte para Ubatuba (SDUB).html', o='SBMT', d='SDUB', dn='Ubatuba', kinds=['heli'], var='REH + REA (padrão)', gpx='ubatuba/SBMT-SDUB.gpx', kml='ubatuba/SBMT-SDUB.kml'),
  dict(id='sbmt-sdpw', src='Marte para Piracicaba (SDPW).html', o='SBMT', d='SDPW', dn='Piracicaba', kinds=['heli'], var='REH + REA (padrão)', gpx='nexatlas/SBMT-SDPW.gpx'),
  dict(id='sbmt-sbbu', src='Marte para Bauru (SBBU).html', o='SBMT', d='SBBU', dn='Bauru', kinds=['heli'], var='REH + REA (padrão)', gpx='nexatlas/SBMT-SBBU.gpx'),
  dict(id='sbmt-sbrp', src='Marte para Ribeirão Preto (SBRP).html', o='SBMT', d='SBRP', dn='Ribeirão Preto', kinds=['heli'], var='REH + REA (padrão)', gpx='nexatlas/SBMT-SBRP.gpx'),
  dict(id='sbmt-sbsr', src='Marte para São José do Rio Preto (SBSR).html', o='SBMT', d='SBSR', dn='São José do Rio Preto', kinds=['heli'], var='REH + REA (padrão)', gpx='nexatlas/SBMT-SBSR.gpx'),
  dict(id='sbmt-sbau', src='Marte para Araçatuba (SBAU).html', o='SBMT', d='SBAU', dn='Araçatuba', kinds=['heli'], var='REH + REA CHARLIE (padrão)', gpx='nexatlas/SBMT-SBAU.gpx'),
  dict(id='sbmt-sbau-rea', src='aracatuba-rea/Marte para Araçatuba REA via PEDRAS 20-12.html', o='SBMT', d='SBAU', dn='Araçatuba', kinds=['aviao'], var='REA via PEDRAS', gpx='aracatuba-rea/SBMT-SBAU-REA-PEDRAS.gpx', kml='aracatuba-rea/SBMT-SBAU-REA-PEDRAS.kml', fpl='aracatuba-rea/SBMT-SBAU-REA-PEDRAS.fpl', dated='20/12/2026'),
  dict(id='sbmt-sbdn', src='Marte para Presidente Prudente (SBDN).html', o='SBMT', d='SBDN', dn='Presidente Prudente', kinds=['heli'], var='REH + REA, escala em Bauru', gpx='nexatlas/SBMT-SBDN.gpx'),
]
ORIGINS = {'SBMT': 'Campo de Marte (SBMT)', 'SIAV': 'Helipark, Carapicuíba (SIAV)'}

def esc(s): return html.escape(str(s), quote=True)
def kml_of(r, D):
    pts = D['pts']
    k = ['<?xml version="1.0" encoding="UTF-8"?>', '<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>%s</name>' % esc(r['o'] + '-' + r['d']),
         '<Style id="r"><LineStyle><color>ff00d4ff</color><width>4</width></LineStyle></Style>',
         '<Placemark><name>Rota</name><styleUrl>#r</styleUrl><LineString><tessellate>1</tessellate><coordinates>' +
         ' '.join('%.6f,%.6f,0' % (p['lon'], p['lat']) for p in pts) + '</coordinates></LineString></Placemark>']
    for p in pts:
        o = p['out']
        d = '%s | RM %03d | %s NM | %s | %s' % (o['alt'], o['rm'], o['nm'], o['freq'], o.get('note') or '') if o else 'Destino'
        k.append('<Placemark><name>%d. %s</name><description>%s</description><Point><coordinates>%.6f,%.6f,0</coordinates></Point></Placemark>' % (p['n'], esc(p['name']), esc(d), p['lon'], p['lat']))
    k.append('</Document></kml>')
    return '\n'.join(k) + '\n'

out = []
for r in ROUTES:
    s = open(os.path.join(A, r['src']), encoding='utf-8').read()
    D = json.loads(re.search(r'<script id="d" type="application/json">(.*?)</script>', s, re.S).group(1))
    hd = s[s.index('<header>'):s.index('</header>')]
    title = re.sub('<.*?>', '', re.search(r'<h1>(.*?)</h1>', hd, re.S).group(1)).strip()
    sub = re.sub('<.*?>', '', re.search(r'<h1>.*?</h1>\s*<p>(.*?)</p>', hd, re.S).group(1)).strip()
    kpi = [dict(v=html.unescape(re.sub('<.*?>', '', a)), l=html.unescape(re.sub('<.*?>', '', b)))
           for a, b in re.findall(r'<div><b>(.*?)</b><span>(.*?)</span></div>', hd)]
    i = s.index('<table class="stack">'); j = s.index('</footer>') + len('</footer>')
    body = s[i:j]
    files = {}
    for k in ('gpx', 'kml', 'fpl'):
        if r.get(k):
            fn = os.path.basename(r[k]); shutil.copy(os.path.join(A, r[k]), 'files/' + fn); files[k] = 'files/' + fn
    if 'kml' not in files:
        fn = '%s-%s.kml' % (r['o'], r['d']); open('files/' + fn, 'w', encoding='utf-8').write(kml_of(r, D)); files['kml'] = 'files/' + fn; files['kml_gen'] = True
    out.append(dict(id=r['id'], o=r['o'], on=ORIGINS[r['o']], d=r['d'], dn=r['dn'], kinds=r['kinds'], var=r['var'],
                    title=title, sub=sub, kpi=kpi, dated=r.get('dated'), files=files, D=D, body=body))
    print(r['id'], len(D['pts']), 'pts', len(D['cams']), 'cams', files)

# rotas preparadas para um dia: tira a meteorologia e a análise daquele voo, mantém a rota
def _cut(body, heads):
    for h in heads:
        i = body.find(h)
        if i < 0: continue
        nxt = [k for k in (body.find('<h2', i + 5), body.find('<footer', i + 5)) if k > 0]
        body = body[:i] + body[min(nxt):] if nxt else body[:i]
    return body
CLEAN = {
  'sbmt-sbau-rea': dict(sub='REA NOVEMBER, CHARLIE e HOTEL até PEDRAS, desvio ao norte de uma área de balonismo, depois direto.',
      heads=['<h2>Decisão</h2>', '<h2 id="met">Meteorologia</h2>', '<h2>NOTAM que pesam no voo</h2>'],
      rep=[(' NOTAM F7251/26: área de PQD de 5 km em volta de SDPW, GND-FL160 (a rota passa a uns 4,5 NM do centro).', ' Área de paraquedismo em volta de SDPW: confira NOTAM.'),
           ('Desvio de 2 NM ao norte da área de balonismo do NOTAM F7511/26 (raio 3 NM, GND-FL050, ativa do nascer ao pôr do sol). A linha reta PEDRAS → SBAU passa a 0,1 NM da borda dela.',
            'Desvio de 2 NM ao norte de uma área de balonismo que estava em NOTAM quando a rota foi feita (raio 3 NM, GND-FL050). Confira se ela continua ativa; sem ela, dá para ir direto de PEDRAS.'),
           ('SBAU: AFIS só seg-sex 1530-1700Z (NOTAM F6646/26); domingo não há serviço de informação.', 'SBAU: confira no NOTAM o horário do AFIS.'),
           ('SBAU sem AFIS no domingo', 'confira o AFIS de SBAU no NOTAM'),
           (', METAR/TAF do aviationweather.gov às 10Z de 19/12, modelo MET Norway (rodada 09Z de 19/12)', ''),
           ('AISWEB 19/12/2026 (ROTAER e NOTAM de SBMT, SBAU e SDPW)', 'AISWEB (ROTAER de SBMT e SBAU)')]),
  'siav-sdam': dict(sub='Helipark (SIAV) → Amarais (SDAM) pelas REA OSCAR e ECHO e o procedimento RNP RWY 16.',
      heads=['<h2>Briefing</h2>', '<h2 id="met">Meteorologia</h2>'],
      rep=[('<li>Termine e saia da região até ~14h locais (trovoada prevista a partir de 17Z).</li>', ''),
           ('Fontes: METAR/TAF de hoje às 11Z (aviationweather.gov); ', 'Fontes: '),
           (' Não consegui ler nenhum dos dois.', ''),
           ('com a base de ~5.200 ft prevista em Viracopos ', '')]),
}
for r in out:
    c = CLEAN.get(r['id'])
    if c:
        r['sub'] = c['sub']; r['dated'] = None
        r['body'] = _cut(r['body'], c['heads'])
        for a, b in c['rep']:
            r['body'] = r['body'].replace(a, b)
            for q in r['D']['pts']:
                for k in ('out', 'inn'):
                    if q.get(k):
                        for f in ('note', 'freq', 'alt'):
                            if q[k].get(f): q[k][f] = q[k][f].replace(a, b)
    # as câmeras agora ficam no fim da página: tira a lista repetida de dentro do texto da rota
    r['body'] = _cut(r['body'], ['<h2>Câmeras públicas</h2>', '<h2>Câmeras no trajeto</h2>'])
    r['body'] = r['body'].replace('Elevação 2372 ft', 'Elevação 2370 ft')  # VAC e ROTAER de SBMT, 24/12/2026

# câmeras extras (achadas depois): entram na rota se ficam a até 10 NM de um ponto ou 60 NM do destino
import math, subprocess, sys
def _nm(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a['lat'], a['lon'], b['lat'], b['lon']))
    return 2 * 3440.065 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))
if os.path.exists('data/cams_extra.json'):
    for c in json.load(open('data/cams_extra.json', encoding='utf-8')):
        for r in out:
            P = r['D']['pts']
            if c['url'] not in [x['url'] for x in r['D']['cams']] and (min(_nm(c, q) for q in P) <= 10 or _nm(c, P[-1]) <= 60):
                r['D']['cams'].append(c)
json.dump(out, open('data/routes_heli.json', 'w', encoding='utf-8'), ensure_ascii=False)
subprocess.run([sys.executable, '-I', 'tools/build_aviao.py'], check=True)
out += json.load(open('data/aviao.json', encoding='utf-8'))
_pool = {}
for r in out:
    for c in r['D']['cams']:
        if c.get('lat') is not None: _pool.setdefault(c['url'], c)
for c in (json.load(open('data/cams_extra.json', encoding='utf-8')) if os.path.exists('data/cams_extra.json') else []):
    _pool[c['url']] = c
for c in _pool.values():
    for r in out:
        P = r['D']['pts']
        if c['url'] not in [x['url'] for x in r['D']['cams']] and min(_nm(c, q) for q in P) <= 15:
            r['D']['cams'].append(c)

# câmeras reprovadas na auditoria de 20/12/2026 (local errado, sem imagem ao vivo ou sem céu)
BAD_CAMS = ['praia-da-barra-do-una-sao-sebastiao-sp',   # mostrava Balneário Camboriú (SC)
            'praia-do-pereque-acu-ubatuba-sp',          # programa que alterna praias, não é câmera fixa
            'costanorte.com.br/estradas/sp-125',        # página de notícias com foto do dia, não é câmera ao vivo
            'PuN7IS7gKf4',                              # Parquetur CAV: aponta para o piso
            'CaraguaUrgente/streams']                   # lista de transmissões que não ficam no ar 24 h nem mostram sempre o céu
# câmeras: só as que ficam no corredor da rota (até 5 NM da linha) ou perto da partida e do destino (até 10 NM)
def _seg(c, a, b):
    k = math.cos(math.radians(c['lat']))
    ax, ay, bx, by, cx, cy = a['lon'] * k, a['lat'], b['lon'] * k, b['lat'], c['lon'] * k, c['lat']
    dx, dy = bx - ax, by - ay; t = 0 if dx == dy == 0 else max(0, min(1, ((cx - ax) * dx + (cy - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(cx - (ax + t * dx), cy - (ay + t * dy)) * 60
for r in out:
    P = r['D']['pts']
    def _keep(c):
        d = min(_seg(c, P[i], P[i + 1]) for i in range(len(P) - 1))
        # dentro de São Paulo há câmeras demais: perto de Marte, só as que ficam a até 3 NM da linha da rota
        # 21/12/2026: corredor mais estreito a pedido do Wagner (até 5 NM da linha; destino até 10 NM)
        lim = 3 if _nm(c, {'lat': -23.509, 'lon': -46.638}) <= 15 else 5
        far = 5 if _nm(P[-1], {'lat': -23.509, 'lon': -46.638}) <= 15 else 10
        return d <= lim or _nm(c, P[-1]) <= far or _nm(c, P[0]) <= 4
    r['D']['cams'] = [c for c in r['D']['cams'] if _keep(c) and not any(b in c['url'] for b in BAD_CAMS)]

# nomes padronizados: código ICAO primeiro, depois o nome por extenso
NAMES = {'SBMT': 'Campo de Marte', 'SDCO': 'Sorocaba', 'SDPW': 'Piracicaba', 'SBBU': 'Bauru', 'SBDN': 'Presidente Prudente',
         'SBSR': 'São José do Rio Preto', 'SBAU': 'Araçatuba', 'SBRP': 'Ribeirão Preto', 'SDUB': 'Ubatuba',
         'SDYH': 'Heliponto da PM, Campinas', 'SJCI': 'Heliponto da PM, São José dos Campos', 'SJRX': 'Heliponto da PM, Praia Grande',
         'SDPM': 'Palácio dos Bandeirantes', 'SDZB': 'ICS Guarujá (heliponto)', 'SJDO': 'Maroum, Ilhabela (heliponto)',
         'HPARK': 'Helipark (heliponto)', 'SBJH': 'São Roque-Catarina'}
def nm_(c): return '%s – %s' % (c, NAMES.get(c, c))
def opt(r):
    if r['kinds'] == ['dct']: return 'Direta (DCT)'
    if r['kinds'] == ['aviao']: return 'REA'
    vias = [(q.get('out') or {}).get('via', '') for q in r['D']['pts']]
    return 'REH + REA' if any(v.startswith('REA') for v in vias) else 'REH'
for r in out:
    r['on'] = nm_(r['o']); r['dn'] = NAMES.get(r['d'], r['dn'])
    r['title'] = '%s → %s · %s' % (nm_(r['o']), nm_(r['d']), opt(r))
    r['opt'] = opt(r)
    r['var'] = r['opt'] if r['id'] not in ('sbmt-sbau-rea',) else 'REA via PEDRAS'

# plano de voo semipreenchido (ICA 100-11, edição em vigor desde 26/11/2026, Anexo II):
# item 15: pontos fora de rota ATS por coordenadas de 11 caracteres, sem DCT entre duas coordenadas (1.2.6.3.2 e 1.2.6.3.3.2 b);
#          nível VFR quando o voo segue as altitudes das REH/REA e não a tabela de níveis (1.2.6.2.6);
#          mudança de nível num ponto: coordenada/velocidade+nível (1.2.6.3.4), quando o trecho direto segue a tabela de níveis;
# item 18: RMK/ com os nomes dos corredores visuais (NOTA de 1.2.6.3.1 a) e a intenção de altitude ALT MAX ou ALT MIN REH/REA (NOTA de 1.2.6.2.6).
import re, unicodedata
def _up(t):
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().upper()
    return re.sub(r'[^A-Z0-9 /]', ' ', t).strip()
def _co(q):
    la, lo = abs(q['lat']), abs(q['lon'])
    d1, m1 = divmod(round(la * 60), 60); d2, m2 = divmod(round(lo * 60), 60)
    return '%02d%02d%s%03d%02d%s' % (d1, m1, 'S' if q['lat'] < 0 else 'N', d2, m2, 'W' if q['lon'] < 0 else 'E')
def _fpl(P):
    groups = []  # [['REH', ['MARTE', 'CASTELO']], ['REA', ['CHARLIE']]]
    lv = []
    for i, q in enumerate(P[:-1]):
        o = q.get('out') or {}
        v = re.split(r'  +', _up(o.get('via', '')))[0].strip()
        m = re.match(r'^(REH|REA) ([A-Z]+(?: SUL| NORTE)?)', v)
        if m:
            nm = m.group(2)
            if groups and groups[-1][0] == m.group(1):
                if nm not in groups[-1][1]: groups[-1][1].append(nm)
            else: groups.append([m.group(1), [nm]])
            lv.append('VFR')
        else:
            a = re.search(r'sugest[aã]o (\d{4,5}) ft', o.get('alt', ''))
            lv.append('F%03d' % (int(a.group(1)) // 100) if o.get('via') == 'DCT' and a and o.get('nm', 0) >= 20 else None)
    # trechos sem nível próprio (portões, circuito, DCT curto) herdam o nível do trecho vizinho
    cur = next((x for x in lv if x), 'VFR')
    for i in range(len(lv)):
        if lv[i]: cur = lv[i]
        else: lv[i] = cur
    start = lv[0]; toks = []; last = start
    for i in range(1, len(P) - 1):
        c = _co(P[i]); ch = lv[i] if lv[i] != last else None; last = lv[i]
        if toks and toks[-1]['c'] == c and not ch: continue
        toks.append(dict(c=c, lvl=ch))
    corr = ' '.join(g[0] + ' ' + ' '.join(g[1]) for g in groups)
    return dict(dep=P[0]['name'], dest=P[-1]['name'], toks=toks, start=start, corr=corr, alt=sorted({g[0] for g in groups}),
                nm=round(sum((q.get('out') or {}).get('nm', 0) for q in P[:-1]), 1))
for r in out:
    P = r['D']['pts']; cut = [i for i, q in enumerate(P) if 0 < i < len(P) - 1 and re.match(r'^S[A-Z]{3}$', q['name'])]
    segs, a = [], 0
    for i in cut + [len(P) - 1]:
        segs.append(P[a:i + 1]); a = i
    r['fpl'] = [_fpl(x) for x in segs]
    for f in r['fpl']:
        if not re.match(r'^S[A-Z]{3}$', f['dep']): f['dep'] = r['o']
        if not re.match(r'^S[A-Z]{3}$', f['dest']): f['dest'] = r['d']
        # local sem indicador OACI (ex.: Helipark): ZZZZ no item 13/16 e DEP/ ou DEST/ no item 18 com nome e coordenada (ICA 100-11)
        x = []
        for k, q, tag in (('dep', P[0], 'DEP'), ('dest', P[-1], 'DEST')):
            if not re.match(r'^S[A-Z]{3}$', f[k]):
                nmz = NAMES.get(f[k], f[k]).split(' (')[0]
                f[k] = 'ZZZZ'; x.append('%s/%s %s' % (tag, _up(nmz), _co(q)))
        if x: f['x18'] = ' '.join(x)

js = 'window.ROUTES=' + json.dumps(out, ensure_ascii=False).replace('pelas REA de avião', 'pelas REA').replace('</', '<\\/') + ';\n'
open('data/routes.js', 'w', encoding='utf-8').write(js)
print('routes.js', len(js))

# rede de pontos e pernas para a IA ler (rede.html e data/rede.json)
subprocess.run([sys.executable, '-I', 'tools/build_rede.py'], check=True)
