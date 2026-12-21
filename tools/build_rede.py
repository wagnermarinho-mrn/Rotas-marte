"""Gera rede.html e data/rede.json: todos os pontos e pernas das rotas do site (REH, REA, VAC e DCT),
nos dois sentidos quando existem, para a IA ler em vez do PDF da AIC. Roda depois de build_routes.py."""
import json, html, datetime
s = open('data/routes.js', encoding='utf-8').read()
R = json.loads(s[s.index('['):s.rindex(']') + 1])
pts, legs = {}, {}
for r in R:
    P = r['D']['pts']
    for p in P:
        pts.setdefault(p['name'], {'name': p['name'], 'lat': round(p['lat'], 6), 'lon': round(p['lon'], 6), 'coord': p.get('coord', '')})
    for i, p in enumerate(P[:-1]):
        o = p.get('out') or {}
        b = P[i + 1]['name']
        k = (p['name'], b)
        L = legs.setdefault(k, {'de': p['name'], 'para': b, 'via': o.get('via', ''), 'alt': o.get('alt', ''), 'rm': o.get('rm'), 'nm': o.get('nm'),
                                'freq': o.get('freq', ''), 'nota': o.get('note', ''), 'rotas': []})
        L['rotas'].append(r['id'])
def kind(v):
    v = (v or '').upper()
    if v.startswith('REH'): return 'REH'
    if v.startswith('REA'): return 'REA'
    if v.startswith('VAC'): return 'VAC'
    return 'DCT ou outro (trecho montado pelo site, não é corredor publicado)'
legs = sorted(legs.values(), key=lambda x: (kind(x['via']), x['via'], x['de']))
now = datetime.datetime.now(datetime.timezone.utc).strftime('%d/%m/%Y %H:%M UTC')
out = {'gerado': now, 'fonte': 'AIC N 29/26 (REH e REA da TMA-SP), VAC e ROTAER, como conferidos pelo site em 20/12/2026. Trechos DCT, notas e rumos são do site.',
       'aviso': 'Não é fonte oficial. Confira na AIC em vigor.', 'pontos': sorted(pts.values(), key=lambda x: x['name']), 'pernas': legs}
json.dump(out, open('data/rede.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
e = html.escape
rows = ''.join(f"<tr><td>{e(l['de'])}</td><td>{e(l['para'])}</td><td>{e(l['via'])}</td><td>{e(kind(l['via']).split(' ')[0])}</td><td>{e(str(l['alt']))}</td><td>{'' if l['rm'] is None else str(l['rm']).zfill(3)}</td><td>{'' if l['nm'] is None else str(l['nm']).replace('.', ',')}</td><td>{e(l['freq'])}</td><td>{e(l['nota'])}</td></tr>" for l in legs)
prow = ''.join(f"<tr><td>{e(p['name'])}</td><td>{p['lat']:.6f}</td><td>{p['lon']:.6f}</td><td>{e(p['coord'])}</td></tr>" for p in out['pontos'])
doc = f'''<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>Rede de REH, REA e trechos do site · Briefing de Rotas SP</title>
<style>body{{font:14px/1.45 system-ui,sans-serif;margin:16px;color:#121826}}table{{border-collapse:collapse;margin:10px 0 24px}}td,th{{border:1px solid #ccd;padding:3px 6px;vertical-align:top}}th{{background:#eef}}.aviso{{background:#fff3d6;padding:10px;border-radius:8px}}</style></head><body>
<p><a href="./">← Briefing de Rotas SP</a> · <a href="regras.html">Regras para a IA</a> · <a href="data/rede.json">Mesmos dados em JSON</a></p>
<h1>Rede de REH, REA e trechos das rotas do site</h1>
<p class="aviso"><b>Não é fonte oficial.</b> Pontos e pernas usados nas {len(R)} rotas deste site, com altitudes e frequências como estão na AIC N 29/26 (REH e REA da Terminal São Paulo), na VAC de Marte e no ROTAER, conferidos em 20/12/2026. Cada perna vale <b>só no sentido escrito</b> (de → para); o sentido contrário tem linha própria quando existe. Coluna Tipo: REH e REA são corredores publicados; VAC é da carta do aeródromo; DCT é trecho direto montado pelo site, sem altitude publicada. RM com a declinação usada pelo site. Gerado em {now}.</p>
<h2>Pernas ({len(legs)})</h2>
<table><thead><tr><th>De</th><th>Para</th><th>Via</th><th>Tipo</th><th>Altitude</th><th>RM</th><th>NM</th><th>Frequência</th><th>Nota</th></tr></thead><tbody>{rows}</tbody></table>
<h2>Pontos ({len(pts)}), WGS-84</h2>
<table><thead><tr><th>Ponto</th><th>Lat</th><th>Lon</th><th>Coordenada e fonte</th></tr></thead><tbody>{prow}</tbody></table>
</body></html>'''
open('rede.html', 'w', encoding='utf-8').write(doc)
print('rede', len(pts), 'pontos', len(legs), 'pernas')
