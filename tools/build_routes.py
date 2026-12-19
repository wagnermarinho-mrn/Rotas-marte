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
  dict(id='siav-sdam', src='amarais/Briefing-Amarais-RNP16-REA.html', o='SIAV', d='SDAM', dn='Campinas, Amarais (RNP 16)', kinds=['aviao'], var='REA + RNP 16', gpx='amarais/HPARK-SDAM-REA-RNP16.gpx', kml='amarais/HPARK-SDAM-REA-RNP16.kml', fpl='amarais/HPARK-SDAM-REA-RNP16.fpl', dated='18/12/2026'),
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

# plano de voo semipreenchido (FPL BR / SIGMA): só os campos que não mudam; dados de aeronave e pessoas ficam em branco
import re, unicodedata
def _up(t):
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().upper()
    return re.sub(r'[^A-Z0-9 /]', ' ', t).strip()
def _co(q):
    la, lo = abs(q['lat']), abs(q['lon'])
    d1, m1 = divmod(round(la * 60), 60); d2, m2 = divmod(round(lo * 60), 60)
    return '%02d%02d%s%03d%02d%s' % (d1, m1, 'S' if q['lat'] < 0 else 'N', d2, m2, 'W' if q['lon'] < 0 else 'E')
def _fpl(P):
    vias, alts = [], []
    for q in P[:-1]:
        o = q.get('out') or {}
        v = re.split(r'  +', _up(o.get('via', '')))[0].strip()
        if re.match(r'^(REH|REA) ', v) and (not vias or vias[-1] != v): vias.append(v)
        if 'conforme' not in o.get('alt', ''): alts += [int(x) for x in re.findall(r'(\d{4,5}) ?ft', o.get('alt', ''))]
    mid = P[1:-1]
    rota = ' '.join('DCT ' + _co(q) for q in mid) + (' DCT' if mid else 'DCT')
    rmk = 'RMK/VFR' + (' SAIDA ' + _up(P[1]['name']) if P[0]['name'] == 'SBMT' and len(P) > 2 else '') + (' VIA ' + ' '.join(vias) if vias else ' DCT') + (' ENTRADA ' + _up(P[-2]['name']) if P[-1]['name'] == 'SBMT' and len(P) > 2 else '')
    if alts: rmk += ' ALT PREVISTA ' + ('%dFT' % min(alts) if min(alts) == max(alts) else '%dFT A %dFT' % (min(alts), max(alts)))
    return dict(dep=P[0]['name'], dest=P[-1]['name'], route=rota, rmk=rmk, nm=round(sum((q.get('out') or {}).get('nm', 0) for q in P[:-1]), 1))
for r in out:
    P = r['D']['pts']; cut = [i for i, q in enumerate(P) if 0 < i < len(P) - 1 and re.match(r'^S[A-Z]{3}$', q['name'])]
    segs, a = [], 0
    for i in cut + [len(P) - 1]:
        segs.append(P[a:i + 1]); a = i
    r['fpl'] = [_fpl(x) for x in segs]
    for f in r['fpl']:
        if not re.match(r'^S[A-Z]{3}$', f['dep']): f['dep'] = r['o']
        if not re.match(r'^S[A-Z]{3}$', f['dest']): f['dest'] = r['d']

js = 'window.ROUTES=' + json.dumps(out, ensure_ascii=False).replace('pelas REA de avião', 'pelas REA').replace('</', '<\\/') + ';\n'
open('data/routes.js', 'w', encoding='utf-8').write(js)
print('routes.js', len(js))
