"""Gera as rotas de avião (REA) saindo de Marte, pela AIC N 29/26, e grava data/aviao.json
mais GPX/KML/FPL em files/. Rodar de dentro da pasta do site: python3 -I tools/build_aviao.py
Precisa de pygeomag (declinação WMM). Os pontos e altitudes vêm da AIC N 29/26 (Anexo A e Anexo C)."""
import json, math, re, html, datetime, os
from pygeomag import GeoMag

def dms(s):
    d, m, x, h = re.match(r"(\d+)°(\d+)'(\d+)\"([NSWE])", s).groups()
    v = int(d) + int(m) / 60 + int(x) / 3600
    return -v if h in 'SW' else v

PT = {  # nome: (lat, lon, referência)
 'SBMT': (-23.509167, -46.6375, 'ROTAER, ARP'),
 'PENTEADO': ('23°29\'22"S', '046°41\'29"W', 'AIC, portão de SBMT'),
 'PEDREIRA': ('23°27\'42"S', '046°42\'40"W', 'AIC, portão de SBMT'),
 'DUTRA': ('23°31\'45"S', '046°35\'27"W', 'AIC, portão de SBMT'),
 'ANHANGUERA': ('23°29\'58"S', '046°45\'21"W', 'AIC, REA NOVEMBER'),
 'PEDÁGIO CASTELO': ('23°30\'41"S', '046°48\'05"W', 'AIC, REA NOVEMBER/CHARLIE'),
 'SANTANA': ('23°26\'41"S', '046°55\'05"W', 'AIC, REA CHARLIE'),
 'CABREÚVA': ('23°18\'23"S', '047°07\'53"W', 'AIC, REA CHARLIE'),
 'ITU': ('23°16\'00"S', '047°17\'53"W', 'AIC, REA CHARLIE/HOTEL'),
 'RONDON': ('23°13\'52"S', '047°26\'38"W', 'AIC, REA CHARLIE/ALFA'),
 'PORTO FELIZ': ('23°11\'59"S', '047°34\'23"W', 'AIC, REA CHARLIE'),
 'CERQUILHO': ('23°09\'21"S', '047°45\'13"W', 'AIC, REA CHARLIE'),
 'ÉDEN': ('23°24\'36"S', '047°24\'03"W', 'AIC, REA ALFA'),
 'INDUSTRIAL': ('23°26\'29"S', '047°25\'51"W', 'AIC, portão de SDCO'),
 'CAPIVARI': ('22°59\'46"S', '047°29\'56"W', 'AIC, REA HOTEL'),
 'PEDRAS': ('22°49\'29"S', '047°34\'25"W', 'AIC, REA HOTEL (saída da TMA-SP)'),
 'PERUS': ('23°25\'34"S', '046°45\'06"W', 'AIC, REA DELTA/ECHO'),
 'MORATO': ('23°15\'21"S', '046°44\'50"W', 'AIC, REA ECHO'),
 'TRAVÉS JARINU': ('23°07\'47"S', '046°45\'46"W', 'AIC, REA ECHO'),
 'DOM PEDRO': ('23°00\'07"S', '046°46\'43"W', 'AIC, REA ECHO'),
 'MORUNGABA': ('22°52\'39"S', '046°47\'38"W', 'AIC, REA ECHO'),
 'TRAVÉS AMPARO': ('22°43\'06"S', '046°44\'14"W', 'AIC, REA ECHO'),
 'SERRA NEGRA': ('22°34\'48"S', '046°41\'20"W', 'AIC, REA ECHO'),
 'LINDÓIA': ('22°29\'54"S', '046°39\'38"W', 'AIC, REA ECHO (saída da TMA-SP)'),
 'PARQUE DO CARMO': ('23°35\'16"S', '046°29\'23"W', 'AIC, REA QUEBEC'),
 'RODOANEL SUL': ('23°37\'21"S', '046°22\'03"W', 'AIC, REA QUEBEC'),
 'PALMEIRAS': ('23°38\'35"S', '046°18\'39"W', 'AIC, REA QUEBEC'),
 'MOGI BERTIOGA': ('23°38\'52"S', '046°07\'02"W', 'AIC, REA QUEBEC'),
 'REPRESA RIBEIRÃO': ('23°39\'15"S', '045°49\'24"W', 'AIC, REA QUEBEC'),
 'USINA CARAGUÁ': ('23°39\'39"S', '045°29\'30"W', 'AIC, REA QUEBEC/FOXTROT'),
 'ILHA ANCHIETA': ('23°31\'19"S', '045°04\'56"W', 'AIC, REA FOXTROT'),
}
for k, v in list(PT.items()):
    if isinstance(v[0], str): PT[k] = (dms(v[0]), dms(v[1]), v[2])

GM = GeoMag(); YEAR = 2027.0
def leg(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    d = 2 * 3440.065 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))
    y = math.sin(lo2 - lo1) * math.cos(la2); x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)
    rv = (math.degrees(math.atan2(y, x)) + 360) % 360
    dec = GM.calculate(glat=(a[0] + b[0]) / 2, glon=(a[1] + b[1]) / 2, alt=0, time=YEAR).d
    return d, round(rv) % 360 or 360, round(rv - dec) % 360 or 360

def dct_alt(rm, extra=''):
    odd = rm < 180
    return ('sugestão %s ft (nível VFR para RM %03d°)' % ('5500' if odd else '4500', rm)) + extra

def fmtc(lat, lon):
    def f(v, w, h):
        v = abs(v); d = int(v); m = int((v - d) * 60); s = round(((v - d) * 60 - m) * 60)
        if s == 60: s = 0; m += 1
        if m == 60: m = 0; d += 1
        return ('%0' + str(w) + 'd°%02d\'%02d"%s') % (d, m, s, h)
    return f(lat, 2, 'S' if lat < 0 else 'N') + ' ' + f(lon, 3, 'W' if lon < 0 else 'E')

SPD = 110
# trechos comuns ------------------------------------------------------------
L = {}
L['SBMT>PENTEADO'] = dict(via='VAC Marte (RWY 30)', alt='conforme VAC e TORRE MARTE', freq='ATIS 127,725 · SOLO 121,600 · TORRE MARTE 133,350',
    note='Saída setor W com a RWY 30: portão PENTEADO (Tabela 6 da AIC). Com a RWY 12 em uso: portão ABRIL e depois ESCOLA PM.')
L['PENTEADO>PEDREIRA'] = dict(via='Portão de SBMT', alt='conforme VAC e TORRE MARTE', freq='TORRE MARTE 133,350; transferência para o APP-SP em PEDREIRA',
    note='Cuidado com tráfego cruzando perto de ESCOLA PM e PEDREIRA (item 5.4.17.7 da AIC).')
L['PEDREIRA>ANHANGUERA'] = dict(via='Ligação até a REA NOVEMBER', alt='conforme APP-SP; chegar em ANHANGUERA a 3600-3700 ft', freq='APP SÃO PAULO 129,500',
    note='Não achei altitude publicada para PEDREIRA → ANHANGUERA; siga o que o APP-SP der.')
L['ANHANGUERA>PEDÁGIO CASTELO'] = dict(via='REA NOVEMBER', alt='máx 3700 / mín 3600 ft (AIC: 276°)', freq='APP SÃO PAULO 129,500 (classe D)',
    note='ANHANGUERA e PEDÁGIO CASTELO são sobrevoo compulsório (fly over) por causa do IFR de Congonhas. Helicópteros abaixo, a 3200 ft.')
L['PEDÁGIO CASTELO>SANTANA'] = dict(via='REA CHARLIE', alt='máx 4500 / mín 4000 ft (AIC: 306°)', freq='APP SÃO PAULO 129,500 (classe D)',
    note='Suba de 3700 para 4000-4500 ft depois do PEDÁGIO CASTELO. A AIC imprime 306° neste trecho; pelo desenho das posições o rumo é perto de 323°.')
L['SANTANA>CABREÚVA'] = dict(via='REA CHARLIE', alt='máx 4800 / mín 4500 ft (AIC: 327°)', freq='APP SÃO PAULO 129,500 até CABREÚVA; depois FCA NORTE 135,675',
    note='Vertical de Santana de Parnaíba, depois Cabreúva. Serra do Japi ao norte. O APP-SP pode mandar seguir pela REA LIMA conforme o sequenciamento de Marte.')
L['CABREÚVA>ITU'] = dict(via='REA CHARLIE', alt='máx 5000 / mín 4800 ft (AIC: 306°)', freq='FCA NORTE 135,675 (classe G)',
    note='Faixa obrigatória de 4800 a 5000 ft. Não passe de 5000 ft: IFR acima. Mudança de rumo só a 5000 ft ou abaixo.')
L['ITU>CAPIVARI'] = dict(via='REA HOTEL', alt='máx 5000 / mín 3200 ft (AIC: 347°)', freq='FCA NORTE 135,675', note='Vertical de Itu, depois vertical de Capivari.')
L['CAPIVARI>PEDRAS'] = dict(via='REA HOTEL', alt='máx 5000 / mín 3200 ft (AIC: 359°)', freq='FCA NORTE 135,675; em PEDRAS, saindo da TMA-SP, chamar APP-YS 122,400',
    note='PEDRAS: sul de Piracicaba, través E de Rio das Pedras. A AIC pede atenção a NOTAM de paraquedismo (área de SDPW).')
L['ITU>RONDON'] = dict(via='REA CHARLIE', alt='máx 5000 / mín 3200 ft (AIC: 306°)', freq='FCA NORTE 135,675 (classe G)',
    note='Rodovia Marechal Rondon, través E de Porto Feliz e W de Itu.')
L['RONDON>PORTO FELIZ'] = dict(via='REA CHARLIE', alt='máx 5000 / mín 4500 ft', freq='FCA NORTE 135,675 (classe G)', note='Través W da cidade de Porto Feliz.')
L['PORTO FELIZ>CERQUILHO'] = dict(via='REA CHARLIE', alt='máx 5000 ft (a AIC não rotula este trecho no sentido oeste)', freq='FCA NORTE 135,675 (classe G)',
    note='Vertical de Cerquilho. No sentido leste este trecho é a subida obrigatória acima de 5000 ft (6500/5000 ft): cuidado com tráfego no contrário.')
L['RONDON>ÉDEN'] = dict(via='REA ALFA', alt='máx 4000 / mín 3200 ft', freq='FCA NORTE 135,675 (classe G); antes do portão, TORRE SOROCABA 118,800',
    note='Bairro do Éden, perto do cruzamento da Castelo Branco, em Sorocaba.')
L['ÉDEN>INDUSTRIAL'] = dict(via='Portão de SDCO (setor E)', alt='conforme TORRE SOROCABA', freq='TORRE SOROCABA 118,800',
    note='Na FIZ-Sorocaba o setor E entra e sai pelos portões INDUSTRIAL e RAPOSO (Tabela 7 da AIC).')
L['INDUSTRIAL>SDCO'] = dict(via='Circuito de SDCO', alt='conforme TORRE SOROCABA (circuito)', freq='TORRE SOROCABA 118,800; após o pouso SOLO 121,800',
    note='Entrada no circuito pelo setor E, conforme a TWR e a VAC de SDCO.')
L['PEDRAS>SDPW'] = dict(via='Portão de SDPW', alt='conforme a VAC de SDPW (circuito de avião)', freq='APP-YS 122,400 ao sair da TMA-SP; perto de SDPW: FCA PIRACICABA 125,125',
    note='Entrada no circuito conforme a VAC de SDPW (pontos PEDRAS e PIRACICABA). Aviões de instrução perto do aeródromo; urubus na THR 17. Área de paraquedismo em volta de SDPW: confira NOTAM.')
L['PEDREIRA>PERUS'] = dict(via='Ligação até a REA ECHO', alt='conforme APP-SP; chegar em PERUS a 4000-4200 ft', freq='APP SÃO PAULO 129,500',
    note='Saída RWY 30 pelo PENTEADO e PEDREIRA (quadro da REA DELTA). Não achei altitude publicada para PEDREIRA → PERUS; siga o APP-SP.')
L['PERUS>MORATO'] = dict(via='REA ECHO', alt='máx 4200 / mín 4000 ft (AIC: 023°)', freq='APP SÃO PAULO 129,500 (classe D)', note='Vertical do Rodoanel, distrito de Perus, depois norte de Francisco Morato.')
L['MORATO>TRAVÉS JARINU'] = dict(via='REA ECHO', alt='máx 4500 / mín 4000 ft (AIC: 015°)', freq='APP SÃO PAULO 129,500 (classe D)', note='Través SW de Jarinu, través E de Jundiaí.')
L['TRAVÉS JARINU>DOM PEDRO'] = dict(via='REA ECHO', alt='máx 4500 / mín 4000 ft (AIC: 015°)', freq='APP SÃO PAULO 129,500 (classe D)',
    note='A AIC desenha uma seta só para o sentido norte de MORATO a DOM PEDRO; usei a mesma faixa nos dois trechos.')
L['DOM PEDRO>MORUNGABA'] = dict(via='REA ECHO', alt='máx 5000 / mín 4300 ft (AIC: 015°)', freq='FCA NORTE 135,675 (classe G)', note='Vertical da Rodovia Dom Pedro, em Itatiba, depois vertical de Morungaba.')
L['MORUNGABA>TRAVÉS AMPARO'] = dict(via='REA ECHO', alt='máx 5000 / mín 4300 ft (AIC: 040°)', freq='FCA NORTE 135,675 (classe G)', note='Vertical de Amparo.')
L['TRAVÉS AMPARO>SERRA NEGRA'] = dict(via='REA ECHO', alt='máx 5500 / mín 5000 ft (AIC: 039°)', freq='FCA NORTE 135,675 (classe G)',
    note='Rota obrigatória para saída da TMA-SP pelo setor. Não viole as altitudes máximas (IFR acima) nem lateralmente (vários SBR nas laterais).')
L['SERRA NEGRA>LINDÓIA'] = dict(via='REA ECHO', alt='máx 5500 / mín 5000 ft (AIC: 039°)', freq='FCA NORTE 135,675 (classe G)',
    note='Vertical de Serra Negra, depois de Lindóia. Mesmo aviso: rota obrigatória, sem violar altitude nem lateral.')
L['SBMT>DUTRA'] = dict(via='VAC Marte (RWY 30)', alt='conforme VAC e TORRE MARTE', freq='ATIS 127,725 · SOLO 121,600 · TORRE MARTE 133,350',
    note='Com a RWY 30 a saída leste é pelo portão DUTRA (Tabela 6 da AIC). Com a RWY 12: portão COMETA e ITAQUERA; depois suba para 5000 ft e vá para RODOANEL SUL deixando-o à esquerda, e então PALMEIRAS (item 5.4.17.8.2).')
L['DUTRA>PARQUE DO CARMO'] = dict(via='Portão de SBMT → REA QUEBEC', alt='conforme TORRE MARTE e APP-SP', freq='TORRE MARTE 133,350; transferência para o APP-SP em PARQUE DO CARMO',
    note='Helicópteros abaixo a partir do portão DUTRA.')
L['PARQUE DO CARMO>RODOANEL SUL'] = dict(via='REA QUEBEC', alt='máx 5000 / mín 4100 ft (AIC: 130°)', freq='APP SÃO PAULO 129,500 (classe D)',
    note='Limite E do Parque do Carmo, través SE do Shopping Aricanduva. Com a RWY 12 este trecho é usado no sentido contrário.')
L['RODOANEL SUL>PALMEIRAS'] = dict(via='REA QUEBEC', alt='máx 5000 / mín 4100 ft', freq='APP SÃO PAULO 129,500 (classe D)', note='Vertical do cruzamento com o Rodoanel, depois distrito de Palmeiras, través S de Suzano.')
L['PALMEIRAS>MOGI BERTIOGA'] = dict(via='REA QUEBEC', alt='máx 5000 / mín 4100 ft (AIC: 113°)', freq='APP SÃO PAULO 129,500 até PALMEIRAS; depois FCA LITORAL 122,925',
    note='Vertical da Rodovia Mogi-Bertioga, través S de Biritiba e E da Represa Taiaçupeba.')
L['MOGI BERTIOGA>REPRESA RIBEIRÃO'] = dict(via='REA QUEBEC', alt='máx 5000 / mín 4700 ft', freq='FCA LITORAL 122,925 (classe G)', note='Represa través S de Salesópolis.')
L['REPRESA RIBEIRÃO>USINA CARAGUÁ'] = dict(via='REA QUEBEC', alt='máx 7500 / mín 4700 ft', freq='FCA LITORAL 122,925 (classe G)',
    note='Travessia da Serra do Mar até a usina termoelétrica, través E de Caraguatatuba.')
L['USINA CARAGUÁ>ILHA ANCHIETA'] = dict(via='REA FOXTROT', alt='máx FL095 / mín 4000 ft', freq='FCA LITORAL 122,925 (classe G)', note='Ilha Anchieta, través S de Ubatuba.')
L['ILHA ANCHIETA>SDUB'] = dict(via='DCT', alt='desça sobre o mar para o circuito, conforme ROTAER e FCA UBATUBA', freq='FCA UBATUBA 124,525 (ATZ Ubatuba)',
    note='Desça sobre a baía, ao sul da cidade. Coordene na FCA de Ubatuba antes de entrar na ATZ. Pista 09/27 com 940 x 30 m e THR 09 deslocada 380 m: confira se serve para o seu avião.')

DEST = {
 'SBBU': dict(freq='Saindo da TMA-SP, APP da área (ver ERC). Antes de chegar: ATIS BAURU 127,875, depois AFIS BAURU 121,300',
              note='Centro de paraquedismo de Boituva ao sul da rota: confira NOTAM. Cuesta de Botucatu (cerca de 3000 ft, aproximado) no meio do trecho. Entrada no circuito conforme a VAC de SBBU.'),
 'SBDN': dict(freq='Saindo da TMA-SP, APP da área (ver ERC). Chegada: TORRE PRUDENTE 118,450 (DLY 0900-2300Z) ou AFIS PRUDENTE 125,450',
              note='Trecho longo, sem escala; passa uns 20 NM ao sul de Bauru (SBBU, ATIS 127,875 e AFIS 121,300) se precisar abastecer. Cuesta de Botucatu (cerca de 3000 ft, aproximado) no começo do trecho.'),
 'SBSR': dict(freq='APP-YS 122,400; depois o APP da área (ver ERC). Chegada: RÁDIO RIO PRETO 130,850',
              note='Serra de Itaqueri / São Pedro (cerca de 3400 ft) na rota, uns 25 NM depois de PEDRAS. Entrada no circuito pelo portão do setor SE (coordenada na VAC).', alt=' ; 6500 ft se o teto deixar, por causa da Serra de Itaqueri'),
 'SBRP': dict(freq='Saindo da TMA-SP em LINDÓIA: APP da área (ver ERC). Chegada: TORRE RIBEIRÃO 118,000; após o pouso SOLO 121,600',
              note='Serras perto de Lindóia e Serra Negra no começo do trecho (acima de 4000 ft em alguns morros, aproximado): mantenha 6500 ft até passar a serra se o teto deixar. Entrada setor E pelo Morro Piripau (VAC de SBRP).'),
}

ROUTES = [
 dict(d='SDCO', dn='Sorocaba', seq=['SBMT','PENTEADO','PEDREIRA','ANHANGUERA','PEDÁGIO CASTELO','SANTANA','CABREÚVA','ITU','RONDON','ÉDEN','INDUSTRIAL','SDCO'],
      sub='Rotas de avião (REA) NOVEMBER, CHARLIE e ALFA até o portão INDUSTRIAL de Sorocaba.'),
 dict(d='SDPW', dn='Piracicaba', seq=['SBMT','PENTEADO','PEDREIRA','ANHANGUERA','PEDÁGIO CASTELO','SANTANA','CABREÚVA','ITU','CAPIVARI','PEDRAS','SDPW'],
      sub='Rotas de avião (REA) NOVEMBER, CHARLIE e HOTEL até PEDRAS, portão de Piracicaba.'),
 dict(d='SBBU', dn='Bauru', seq=['SBMT','PENTEADO','PEDREIRA','ANHANGUERA','PEDÁGIO CASTELO','SANTANA','CABREÚVA','ITU','RONDON','PORTO FELIZ','CERQUILHO','SBBU'],
      sub='Rotas de avião (REA) NOVEMBER e CHARLIE até CERQUILHO, depois direto.'),
 dict(d='SBDN', dn='Presidente Prudente', seq=['SBMT','PENTEADO','PEDREIRA','ANHANGUERA','PEDÁGIO CASTELO','SANTANA','CABREÚVA','ITU','RONDON','PORTO FELIZ','CERQUILHO','SBDN'],
      sub='Rotas de avião (REA) NOVEMBER e CHARLIE até CERQUILHO, depois direto, sem escala.'),
 dict(d='SBSR', dn='São José do Rio Preto', seq=['SBMT','PENTEADO','PEDREIRA','ANHANGUERA','PEDÁGIO CASTELO','SANTANA','CABREÚVA','ITU','CAPIVARI','PEDRAS','SBSR'],
      sub='Rotas de avião (REA) NOVEMBER, CHARLIE e HOTEL até PEDRAS, depois direto.'),
 dict(d='SBRP', dn='Ribeirão Preto', seq=['SBMT','PENTEADO','PEDREIRA','PERUS','MORATO','TRAVÉS JARINU','DOM PEDRO','MORUNGABA','TRAVÉS AMPARO','SERRA NEGRA','LINDÓIA','SBRP'],
      sub='Rota de avião (REA) ECHO, saída obrigatória da TMA-SP pelo setor norte, até LINDÓIA, depois direto.'),
 dict(d='SDUB', dn='Ubatuba', seq=['SBMT','DUTRA','PARQUE DO CARMO','RODOANEL SUL','PALMEIRAS','MOGI BERTIOGA','REPRESA RIBEIRÃO','USINA CARAGUÁ','ILHA ANCHIETA','SDUB'],
      sub='Rotas de avião (REA) QUEBEC e FOXTROT, saída leste de Marte pelo portão DUTRA.'),
]

src = open('data/routes_heli.json', encoding='utf-8').read()
HELI = json.loads(src)
pool = {}
for r in HELI:
    for c in r['D']['cams']: pool.setdefault(c['url'], c)
EXTRA = json.load(open('data/cams_extra.json', encoding='utf-8'))
for c in EXTRA: pool.setdefault(c['url'], c)

def nmd(a, b): return leg((a['lat'], a['lon']), (b['lat'], b['lon']))[0]
def esc(s): return html.escape(str(s), quote=False)

out = []
for R in ROUTES:
    d = R['d']
    heli = next(r for r in HELI if r['o'] == 'SBMT' and r['d'] == d and r['id'] == 'sbmt-' + d.lower())
    hp = heli['D']['pts'][-1]
    pts = []
    for nm in R['seq']:
        if nm == d: lat, lon, ref = hp['lat'], hp['lon'], (hp.get('coord') or '').split('(')[-1].rstrip(')') or 'ROTAER, ARP'
        else: lat, lon, ref = PT[nm]
        pts.append(dict(name=nm, lat=lat, lon=lon, coord='%s (%s)' % (fmtc(lat, lon), ref)))
    legs = []; cum = 0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        nmi, rv, rm = leg((a['lat'], a['lon']), (b['lat'], b['lon']))
        key = a['name'] + '>' + b['name']
        if key in L: info = dict(L[key])
        else:
            x = DEST[b['name']]
            info = dict(via='DCT', alt=dct_alt(rm, x.get('alt', '')), freq=x['freq'], note=x['note'])
        info.update(n=i + 1, a=a['name'], b=b['name'], nm=round(nmi, 1), rv=rv, rm=rm, ete=nmi / SPD * 60)
        legs.append(info)
    for i, p in enumerate(pts):
        p['n'] = i + 1; p['out'] = legs[i] if i < len(legs) else None; p['inn'] = legs[i - 1] if i else None
        p['chg'] = bool(p['out'] and p['inn'] and p['out']['freq'].split(' ')[0:2] != p['inn']['freq'].split(' ')[0:2])
        p['cum'] = round(cum); cum += p['out']['nm'] if p['out'] else 0
    tot = sum(l['nm'] for l in legs); ete = tot / SPD * 60
    # câmeras: do conjunto conhecido, perto da rota (até 10 NM de um ponto) ou do destino (até 60 NM)
    cams = [c for c in pool.values() if min(nmd(c, p) for p in pts) <= 10 or nmd(c, pts[-1]) <= 60]
    thr = [t for t in heli['D']['thr'] if t['ad'] in ('SBMT', d)]
    dep = [p['n'] for p in pts if nmd(p, pts[0]) <= 12] or [1, 2]
    D = dict(pts=pts, thr=thr, cams=cams, dep=dep, arr=[len(pts)], dest=d)
    rid = 'sbmt-%s-rea' % d.lower()
    base = 'SBMT-%s-REA' % d
    # GPX
    g = ['<?xml version="1.0" encoding="UTF-8"?>', '<gpx version="1.1" creator="Rotas Marte" xmlns="http://www.topografix.com/GPX/1/1">',
         '<metadata><name>SBMT-%s avião REA</name><desc>%s Conferir NOTAM e publicações vigentes.</desc></metadata>' % (d, esc(R['sub'])), '<rte>', '<name>SBMT-%s REA</name>' % d]
    for i, p in enumerate(pts):
        nm = p['name'] if i in (0, len(pts) - 1) else 'P%02d %s' % (i, p['name'])
        g.append('<rtept lat="%.6f" lon="%.6f"><name>%s</name><desc>%s</desc></rtept>' % (p['lat'], p['lon'], esc(nm), esc(p['out']['alt'] if p['out'] else 'pouso')))
    g += ['</rte>', '</gpx>']
    open('files/%s.gpx' % base, 'w', encoding='utf-8').write('\n'.join(g) + '\n')
    # FPL Garmin
    import unicodedata
    def ident(s, used):
        s = re.sub('[^A-Z]', '', unicodedata.normalize('NFKD', s.upper()).encode('ascii', 'ignore').decode())[:5]
        k = s; j = 1
        while k in used: k = s[:4] + str(j); j += 1
        used.add(k); return k
    used = set(); ids = []
    for i, p in enumerate(pts):
        ids.append(p['name'] if i in (0, len(pts) - 1) else ident(p['name'], used))
    f = ['<?xml version="1.0" encoding="utf-8"?>', '<flight-plan xmlns="http://www8.garmin.com/xmlschemas/FlightPlan/v1">', '<created>%s</created>' % datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), '<waypoint-table>']
    for i, p in enumerate(pts):
        t = 'AIRPORT' if i in (0, len(pts) - 1) else 'USER WAYPOINT'; cc = 'SB' if t == 'AIRPORT' else ''
        f.append('<waypoint><identifier>%s</identifier><type>%s</type><country-code>%s</country-code><lat>%.6f</lat><lon>%.6f</lon><comment>%s</comment></waypoint>' % (ids[i], t, cc, p['lat'], p['lon'], esc(p['name'])))
    f += ['</waypoint-table>', '<route><route-name>SBMT-%s REA</route-name><flight-plan-index>1</flight-plan-index>' % d]
    for i, p in enumerate(pts):
        t = 'AIRPORT' if i in (0, len(pts) - 1) else 'USER WAYPOINT'; cc = 'SB' if t == 'AIRPORT' else ''
        f.append('<route-point><waypoint-identifier>%s</waypoint-identifier><waypoint-type>%s</waypoint-type><waypoint-country-code>%s</waypoint-country-code></route-point>' % (ids[i], t, cc))
    f += ['</route>', '</flight-plan>']
    open('files/%s.fpl' % base, 'w', encoding='utf-8').write('\n'.join(f) + '\n')
    # corpo (tabela e notas)
    rows = []
    for l in legs:
        rows.append('<tr><td>%d</td><td><b>%s → %s</b><span class=via>%s</span></td><td>%s</td><td>%03d°</td><td>%s NM</td><td>%s</td><td>%s%s</td></tr>' % (
            l['n'], esc(l['a']), esc(l['b']), esc(l['via']), esc(l['alt']), l['rm'], ('%.1f' % l['nm']).replace('.', ','),
            '%d min' % round(l['ete']) if l['ete'] < 60 else '%d h %02d min' % divmod(round(l['ete']), 60), esc(l['freq']), '<div class=nt>%s</div>' % esc(l['note']) if l.get('note') else ''))
    conf = ['Altitudes dos trechos diretos (DCT) são sugestão pela regra de níveis VFR e pelo terreno; não são publicadas.',
            'As frequências de APP fora da TMA-SP não aparecem nas páginas do ROTAER; confira na ERC antes do voo.',
            'Com a pista 12 em uso em Marte a saída muda de portão (veja a nota da primeira perna).']
    if d == 'SBRP': conf.append('Na REA ECHO a AIC desenha uma seta só para o sentido norte de MORATO até DOM PEDRO e outra de TRAVÉS AMPARO até LINDÓIA; usei a mesma faixa em cada trecho.')
    if d in ('SBBU', 'SBDN'): conf.append('PORTO FELIZ → CERQUILHO não tem altitude rotulada no sentido oeste; usei o teto de 5000 ft da área não controlada.')
    if d == 'SDUB': conf.append('Pista de Ubatuba curta (940 m) e com THR 09 deslocada: confira o desempenho do seu avião e o ROTAER.')
    body = ('<table class="stack"><thead><tr><th>#</th><th>Perna</th><th>Altitude</th><th>RM</th><th>Dist.</th><th>Tempo</th><th>Frequência e notas</th></tr></thead><tbody>' + ''.join(rows) +
            '</tbody></table><h2>Pontos a confirmar</h2><ul>' + ''.join('<li>%s</li>' % esc(c) for c in conf) + '</ul>'
            '<footer>Fontes: AIC N 29/26 (REA, portões, posições e altitudes, Anexos A e C) e ROTAER no AISWEB (frequências e pistas do destino, como nas rotas de helicóptero). '
            'Rumo magnético calculado com a declinação do modelo WMM2025 para 2027. Tempos a %d kt sem vento. Este material é preparação: não substitui a consulta às publicações vigentes, NOTAM e o plano de voo.</footer>' % SPD)
    title = 'Marte → %s (%s) · avião (REA)' % (R['dn'], d)
    kpi = [dict(v='%s NM' % ('%.1f' % tot).replace('.', ','), l='distância total'), dict(v='%d min' % round(ete), l='a %d kt sem vento' % SPD), dict(v=str(len(legs)), l='pernas')]
    out.append(dict(id=rid, o='SBMT', on='Campo de Marte (SBMT)', d=d, dn=heli['dn'], kinds=['aviao'], var='REA (avião)', title=title, sub=R['sub'], kpi=kpi, dated=None,
                    files=dict(gpx='files/%s.gpx' % base, fpl='files/%s.fpl' % base), D=D, body=body))
    print(rid, round(tot, 1), 'NM', len(pts), 'pts', len(cams), 'cams', [l['rm'] for l in legs])
json.dump(out, open('data/aviao.json', 'w', encoding='utf-8'), ensure_ascii=False)
