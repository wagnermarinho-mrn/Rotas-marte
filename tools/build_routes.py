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
  dict(id='sbmt-sdub', src='ubatuba/Marte para Ubatuba (SDUB).html', o='SBMT', d='SDUB', dn='Ubatuba', kinds=['heli'], var='REH e REA (padrão)', gpx='ubatuba/SBMT-SDUB.gpx', kml='ubatuba/SBMT-SDUB.kml'),
  dict(id='sbmt-sdpw', src='Marte para Piracicaba (SDPW).html', o='SBMT', d='SDPW', dn='Piracicaba', kinds=['heli'], var='REH e REA (padrão)', gpx='nexatlas/SBMT-SDPW.gpx'),
  dict(id='sbmt-sbbu', src='Marte para Bauru (SBBU).html', o='SBMT', d='SBBU', dn='Bauru', kinds=['heli'], var='REH e REA (padrão)', gpx='nexatlas/SBMT-SBBU.gpx'),
  dict(id='sbmt-sbrp', src='Marte para Ribeirão Preto (SBRP).html', o='SBMT', d='SBRP', dn='Ribeirão Preto', kinds=['heli'], var='REH e REA (padrão)', gpx='nexatlas/SBMT-SBRP.gpx'),
  dict(id='sbmt-sbsr', src='Marte para São José do Rio Preto (SBSR).html', o='SBMT', d='SBSR', dn='São José do Rio Preto', kinds=['heli'], var='REH e REA (padrão)', gpx='nexatlas/SBMT-SBSR.gpx'),
  dict(id='sbmt-sbau', src='Marte para Araçatuba (SBAU).html', o='SBMT', d='SBAU', dn='Araçatuba', kinds=['heli'], var='REH e REA CHARLIE (padrão)', gpx='nexatlas/SBMT-SBAU.gpx'),
  dict(id='sbmt-sbau-rea', src='aracatuba-rea/Marte para Araçatuba REA via PEDRAS 20-12.html', o='SBMT', d='SBAU', dn='Araçatuba', kinds=['aviao','heli'], var='REA via PEDRAS', gpx='aracatuba-rea/SBMT-SBAU-REA-PEDRAS.gpx', kml='aracatuba-rea/SBMT-SBAU-REA-PEDRAS.kml', fpl='aracatuba-rea/SBMT-SBAU-REA-PEDRAS.fpl', dated='20/12/2026'),
  dict(id='sbmt-sbdn', src='Marte para Presidente Prudente (SBDN).html', o='SBMT', d='SBDN', dn='Presidente Prudente', kinds=['heli'], var='REH e REA, escala em Bauru', gpx='nexatlas/SBMT-SBDN.gpx'),
  dict(id='siav-sdam', src='amarais/Briefing-Amarais-RNP16-REA.html', o='SIAV', d='SDAM', dn='Campinas, Amarais (RNP 16)', kinds=['aviao','heli'], var='REA + RNP 16', gpx='amarais/HPARK-SDAM-REA-RNP16.gpx', kml='amarais/HPARK-SDAM-REA-RNP16.kml', fpl='amarais/HPARK-SDAM-REA-RNP16.fpl', dated='18/12/2026'),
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

js = 'window.ROUTES=' + json.dumps(out, ensure_ascii=False).replace('</', '<\\/') + ';\n'
open('data/routes.js', 'w', encoding='utf-8').write(js)
print('routes.js', len(js))
