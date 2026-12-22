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
 'ILHA ANCHIETA': ('23°31\'19"S', '045°04\'56"W', 'AIC, REA FOXTROT/ROMEO/UNIFORM'),
 'ESCOLA PM': ('23°28\'13"S', '046°44\'30"W', 'AIC, portão de SBMT'),
 'ABRIL': ('23°30\'08"S', '046°41\'55"W', 'AIC, portão de SBMT'),
 'COMETA': ('23°31\'04"S', '046°34\'40"W', 'AIC, portão de SBMT'),
 'ITAQUERA': ('23°32\'33"S', '046°27\'56"W', 'AIC, REA ROMEO/REH RADIAL'),
 'RODOANEL NORTE': ('23°34\'39"S', '046°20\'48"W', 'AIC, REA ROMEO'),
 'REPRESA SUZANO': ('23°35\'40"S', '046°15\'48"W', 'AIC, REA ROMEO'),
 'SALESÓPOLIS': ('23°31\'50"S', '045°50\'46"W', 'AIC, REA ROMEO/BRAVO/TANGO'),
 'REPRESA PARAIBUNA': ('23°31\'37"S', '045°29\'14"W', 'AIC, REA ROMEO'),
 'PEDÁGIO LEROY': ('23°19\'22"S', '046°49\'26"W', 'AIC, REA LIMA/DELTA'),
 'MEMORIAL': ('23°31\'36"S', '046°39\'52"W', 'AIC, portão de helicóptero de SBMT'),
 'LUZ': ('23°32\'06"S', '046°38\'07"W', 'AIC, portão de helicóptero de SBMT'),
 'VD ANTÁRTICA': ('23°31\'29"S', '046°40\'15"W', 'AIC, REH MARTE'),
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
L['PEDRAS>SDPW'] = dict(via='Portão de SDPW', alt='conforme a VAC de SDPW (circuito do aeródromo)', freq='APP-YS 122,400 ao sair da TMA-SP; perto de SDPW: FCA PIRACICABA 125,125',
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
    note='Desça sobre a baía, ao sul da cidade. Coordene na FCA de Ubatuba antes de entrar na ATZ. Pista 09/27 com 940 x 30 m e THR 09 deslocada 380 m: confira o desempenho da sua aeronave.')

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
      sub='REA NOVEMBER, CHARLIE e ALFA até o portão INDUSTRIAL de Sorocaba.'),
 dict(d='SDPW', dn='Piracicaba', seq=['SBMT','PENTEADO','PEDREIRA','ANHANGUERA','PEDÁGIO CASTELO','SANTANA','CABREÚVA','ITU','CAPIVARI','PEDRAS','SDPW'],
      sub='REA NOVEMBER, CHARLIE e HOTEL até PEDRAS, portão de Piracicaba.'),
 dict(d='SBBU', dn='Bauru', seq=['SBMT','PENTEADO','PEDREIRA','ANHANGUERA','PEDÁGIO CASTELO','SANTANA','CABREÚVA','ITU','RONDON','PORTO FELIZ','CERQUILHO','SBBU'],
      sub='REA NOVEMBER e CHARLIE até CERQUILHO, depois direto.'),
 dict(d='SBDN', dn='Presidente Prudente', seq=['SBMT','PENTEADO','PEDREIRA','ANHANGUERA','PEDÁGIO CASTELO','SANTANA','CABREÚVA','ITU','RONDON','PORTO FELIZ','CERQUILHO','SBDN'],
      sub='REA NOVEMBER e CHARLIE até CERQUILHO, depois direto, sem escala.'),
 dict(d='SBSR', dn='São José do Rio Preto', seq=['SBMT','PENTEADO','PEDREIRA','ANHANGUERA','PEDÁGIO CASTELO','SANTANA','CABREÚVA','ITU','CAPIVARI','PEDRAS','SBSR'],
      sub='REA NOVEMBER, CHARLIE e HOTEL até PEDRAS, depois direto.'),
 dict(d='SBRP', dn='Ribeirão Preto', seq=['SBMT','PENTEADO','PEDREIRA','PERUS','MORATO','TRAVÉS JARINU','DOM PEDRO','MORUNGABA','TRAVÉS AMPARO','SERRA NEGRA','LINDÓIA','SBRP'],
      sub='REA ECHO, saída obrigatória da TMA-SP pelo setor norte, até LINDÓIA, depois direto.'),
 dict(d='SDUB', dn='Ubatuba', seq=['SBMT','DUTRA','PARQUE DO CARMO','RODOANEL SUL','PALMEIRAS','MOGI BERTIOGA','REPRESA RIBEIRÃO','USINA CARAGUÁ','ILHA ANCHIETA','SDUB'],
      sub='REA QUEBEC e FOXTROT, saída leste de Marte pelo portão DUTRA.'),
]

# ---------------------------------------------------------------------------
# VOLTAS PARA MARTE. Altitudes do sentido de volta lidas na AIC N 29/26 (REA: Anexo A; REH: Anexo B).
CN = 'COORDENAÇÃO HELICÓPTERO 127,350'
L.update({
 # cauda oeste de avião
 'ITU>CABREÚVA': dict(via='REA CHARLIE', alt='máx 5000 / mín 4800 ft (AIC: 126°)', freq='FCA NORTE 135,675 (classe G); em CABREÚVA chame o APP SÃO PAULO 129,500',
     note='Faixa obrigatória de 4800 a 5000 ft (IFR acima). Em CABREÚVA o APP-SP define se você segue por SANTANA e PERUS ou pelo PEDÁGIO LEROY e PERUS (REA LIMA e DELTA), conforme o sequenciamento de Marte.'),
 'CABREÚVA>SANTANA': dict(via='REA CHARLIE', alt='máx 5000 / mín 4500 ft (AIC: 147°)', freq='APP SÃO PAULO 129,500', note='Vertical de Santana de Parnaíba, cruzamento de rodovias.'),
 'SANTANA>PERUS': dict(via='REA OSCAR', alt='máx 4300 / mín 4100 ft (AIC: 104°)', freq='APP SÃO PAULO 129,500 (classe D)', note='Desça para 4100-4300 ft em SANTANA. PERUS fica na vertical do Rodoanel, distrito de Perus.'),
 'PERUS>ESCOLA PM': dict(via='Entrada de SBMT (RWY 30)', alt='conforme APP-SP e TORRE MARTE', freq='ATIS 127,725 antes; APP SÃO PAULO 129,500 até ESCOLA PM, depois TORRE MARTE 133,350',
     note='Com a RWY 30 a entrada oeste é pelos portões ESCOLA PM e ABRIL (quadro da REA DELTA e Tabela 6 da AIC). Com a RWY 12: PEDREIRA e PENTEADO.'),
 'ESCOLA PM>ABRIL': dict(via='Portão de SBMT', alt='conforme VAC e TORRE MARTE', freq='TORRE MARTE 133,350', note='Cuidado com tráfego cruzando perto de ESCOLA PM e PEDREIRA (item 5.4.17.7).'),
 'ABRIL>SBMT': dict(via='Circuito de SBMT (VAC)', alt='conforme VAC e TORRE MARTE', freq='TORRE MARTE 133,350; após o pouso SOLO 121,600', note='Velocidade máxima recomendada de 160 kt nos portões de Marte.'),
 'PEDRAS>CAPIVARI': dict(via='REA HOTEL', alt='máx 4500 / mín 3200 ft (AIC: 179°)', freq='FCA NORTE 135,675 (classe G)', note='Entrada na TMA-SP em PEDRAS. A AIC pede atenção a NOTAM de paraquedismo (área de SDPW).'),
 'CAPIVARI>ITU': dict(via='REA HOTEL', alt='máx 4500 / mín 3200 ft (AIC: 167°)', freq='FCA NORTE 135,675 (classe G)', note='Vertical de Capivari, depois de Itu. Em ITU suba para 4800-5000 ft, faixa obrigatória da REA CHARLIE até CABREÚVA.'),
 'CERQUILHO>PORTO FELIZ': dict(via='REA CHARLIE', alt='máx 6500 / mín 5000 ft (AIC: 126°)', freq='FCA NORTE 135,675 (classe G)',
     note='Trecho de altitude obrigatória para quem vem acima de 5000 ft. Para mudar de rumo, só a 5000 ft ou abaixo (IFR acima).'),
 'PORTO FELIZ>RONDON': dict(via='REA CHARLIE', alt='máx 5000 ft (a AIC não rotula este trecho no sentido leste)', freq='FCA NORTE 135,675 (classe G)', note='Desça para 5000 ft ou menos depois de PORTO FELIZ.'),
 'RONDON>ITU': dict(via='REA CHARLIE', alt='máx 5000 / mín 3200 ft', freq='FCA NORTE 135,675 (classe G)', note='Em ITU suba para 4800-5000 ft, faixa obrigatória até CABREÚVA.'),
 'SDCO>INDUSTRIAL': dict(via='Saída de SDCO (setor E)', alt='conforme TORRE SOROCABA', freq='TORRE SOROCABA 118,800', note='Na FIZ-Sorocaba o setor E sai pelos portões INDUSTRIAL e RAPOSO (Tabela 7 da AIC).'),
 'INDUSTRIAL>ÉDEN': dict(via='REA ALFA', alt='máx 4000 / mín 3200 ft', freq='TORRE SOROCABA 118,800 até sair da FIZ; depois FCA NORTE 135,675', note='Bairro do Éden, perto do cruzamento da Castelo Branco.'),
 'ÉDEN>RONDON': dict(via='REA ALFA', alt='máx 4000 / mín 3200 ft (AIC: 009°)', freq='FCA NORTE 135,675 (classe G)', note='Rodovia Marechal Rondon, través E de Porto Feliz e W de Itu.'),
 'SDPW>PEDRAS': dict(via='Saída de SDPW (VAC)', alt='conforme a VAC de SDPW; chegar em PEDRAS entre 3200 e 4500 ft', freq='FCA PIRACICABA 125,125; em PEDRAS, FCA NORTE 135,675',
     note='Aviões de instrução perto do aeródromo; urubus na THR 17. Área de paraquedismo em volta de SDPW: confira NOTAM.'),
 'SBSR>PEDRAS': dict(via='DCT', alt='DCT; 6500 ft se o teto deixar, por causa da Serra de Itaqueri; chegar em PEDRAS abaixo de 4500 ft', freq='RÁDIO RIO PRETO 130,850 na saída; depois o APP da área (ver ERC); antes de PEDRAS, APP-YS 122,400',
     note='Saída conforme a VAC de SBSR. Serra de Itaqueri / São Pedro (cerca de 3400 ft) uns 25 NM antes de PEDRAS.'),
 'SBAU>PEDRAS': dict(via='DCT', alt='DCT; chegar em PEDRAS abaixo de 4500 ft', freq='Saída de SBAU: confira o AFIS no NOTAM; depois o APP da área (ver ERC); antes de PEDRAS, APP-YS 122,400',
     note='Trecho longo sobre canavial. Serra de São Pedro / Itaqueri (cerca de 3400 ft) antes de PEDRAS. Concentração de pássaros perto da RWY 05 de SBAU.'),
 'SBBU>CERQUILHO': dict(via='DCT', alt='chegar em CERQUILHO entre 5000 e 6500 ft (faixa da REA CHARLIE no sentido leste)', freq='ATIS BAURU 127,875 e AFIS BAURU 121,300 na saída; depois o APP da área (ver ERC); antes de CERQUILHO, FCA NORTE 135,675',
     note='Cuesta de Botucatu (cerca de 3000 ft, aproximado) no meio do trecho. Centro de paraquedismo de Boituva perto da rota: confira NOTAM.'),
 'SBDN>CERQUILHO': dict(via='DCT', alt='DCT; chegar em CERQUILHO entre 5000 e 6500 ft (faixa da REA CHARLIE no sentido leste)', freq='TORRE PRUDENTE 118,450 (DLY 0900-2300Z) ou AFIS PRUDENTE 125,450 na saída; depois o APP da área (ver ERC); antes de CERQUILHO, FCA NORTE 135,675',
     note='Trecho longo, sem escala; passa uns 20 NM ao sul de Bauru (SBBU) se precisar abastecer. Cuesta de Botucatu (cerca de 3000 ft, aproximado) no fim do trecho.'),
 'SBRP>LINDÓIA': dict(via='DCT', alt='chegar em LINDÓIA entre 5000 e 6000 ft (faixa da REA ECHO no sentido sul)', freq='TORRE RIBEIRÃO 118,000 na saída; depois o APP da área (ver ERC); antes de LINDÓIA, FCA NORTE 135,675',
     note='Saída conforme a VAC de SBRP. Serras perto de Lindóia e Serra Negra (acima de 4000 ft em alguns morros, aproximado).'),
 'LINDÓIA>SERRA NEGRA': dict(via='REA ECHO', alt='máx 6000 / mín 5000 ft (AIC: 219°)', freq='FCA NORTE 135,675 (classe G)', note='Rota obrigatória para entrar na TMA-SP pelo setor: não viole as altitudes máximas (IFR acima) nem a lateral (vários SBR nas laterais).'),
 'SERRA NEGRA>TRAVÉS AMPARO': dict(via='REA ECHO', alt='máx 6000 / mín 5000 ft (AIC: 219°)', freq='FCA NORTE 135,675 (classe G)', note='Mesmo aviso: rota obrigatória, sem violar altitude nem lateral.'),
 'TRAVÉS AMPARO>MORUNGABA': dict(via='REA ECHO', alt='máx 4700 / mín 4300 ft (AIC: 220°)', freq='FCA NORTE 135,675 (classe G)', note='Vertical de Amparo, depois de Morungaba.'),
 'MORUNGABA>DOM PEDRO': dict(via='REA ECHO', alt='máx 4500 / mín 4300 ft (AIC: 195°)', freq='FCA NORTE 135,675; em DOM PEDRO chame o APP SÃO PAULO 129,500', note='Vertical da Rodovia Dom Pedro, em Itatiba.'),
 'DOM PEDRO>TRAVÉS JARINU': dict(via='REA ECHO', alt='máx 4500 / mín 4000 ft (AIC: 195°)', freq='APP SÃO PAULO 129,500 (classe D)', note='Través SW de Jarinu, través E de Jundiaí.'),
 'TRAVÉS JARINU>MORATO': dict(via='REA ECHO', alt='máx 4500 / mín 4000 ft (AIC: 195°)', freq='APP SÃO PAULO 129,500 (classe D)', note='A AIC desenha uma seta só para o sentido sul de DOM PEDRO a MORATO; usei a mesma faixa nos dois trechos.'),
 'MORATO>PEDÁGIO LEROY': dict(via='REA LIMA', alt='máx 4500 / mín 4100 ft (AIC: 248°)', freq='APP SÃO PAULO 129,500 (classe D)',
     note='A REA ECHO não tem altitude de MORATO para PERUS no sentido sul; segui pela LIMA até o PEDÁGIO LEROY e pela DELTA até PERUS. Confirme com o APP-SP.'),
 'PEDÁGIO LEROY>PERUS': dict(via='REA DELTA', alt='máx 4300 / mín 4100 ft', freq='APP SÃO PAULO 129,500 (classe D)', note='Pedágio da Bandeirantes, galpão da Leroy Merlin; depois vertical do Rodoanel em Perus.'),
 'SDUB>ILHA ANCHIETA': dict(via='DCT', alt='suba sobre o mar; chegar em ILHA ANCHIETA entre 4400 e 7000 ft', freq='FCA UBATUBA 124,525; depois FCA LITORAL 122,925', note='Saia da ATZ de Ubatuba pelo mar, ao sul da cidade. Pista curta (940 m): confira o desempenho.'),
 'ILHA ANCHIETA>REPRESA PARAIBUNA': dict(via='REA ROMEO', alt='máx 7000 / mín 4400 ft (AIC: 291°)', freq='FCA LITORAL 122,925 (classe G)', note='Travessia da Serra do Mar até a represa de Paraibuna, través N de Caraguatatuba.'),
 'REPRESA PARAIBUNA>SALESÓPOLIS': dict(via='REA ROMEO', alt='máx 6000 / mín 4600 ft', freq='FCA SUL 126,650 (classe G)', note='Vertical de Salesópolis.'),
 'SALESÓPOLIS>REPRESA SUZANO': dict(via='REA ROMEO', alt='máx 5000 / mín 4100 ft (AIC: 282°)', freq='APP SÃO PAULO 129,500 (classe D)', note='Aeródromo de Irohy (SDIH) sob a REA, través W de Biritiba-Mirim. Cruzamento com a REA SIERRA.'),
 'REPRESA SUZANO>RODOANEL NORTE': dict(via='REA ROMEO', alt='máx 5000 / mín 3700 ft (AIC: 304°)', freq='APP SÃO PAULO 129,500 (classe D)',
     note='Com a RWY 12 em Marte: depois de REPRESA SUZANO desça para 4100 ft e vá para RODOANEL SUL (rumo 274°), deixando-o à esquerda, e então PARQUE DO CARMO e o portão DUTRA (item 5.4.17.8.1).'),
 'RODOANEL NORTE>ITAQUERA': dict(via='REA ROMEO', alt='máx 4000 / mín 3700 ft (AIC: 309°)', freq='APP SÃO PAULO 129,500 (classe D)', note='Helicópteros abaixo até perto do portão COMETA.'),
 'ITAQUERA>COMETA': dict(via='Entrada de SBMT (RWY 30)', alt='conforme APP-SP e TORRE MARTE', freq='ATIS 127,725 antes; transferência para a TORRE MARTE 133,350 em ITAQUERA', note='Com a RWY 30 a entrada leste é pelo portão COMETA (Tabela 6 da AIC).'),
 'COMETA>SBMT': dict(via='Circuito de SBMT (VAC)', alt='conforme VAC e TORRE MARTE', freq='TORRE MARTE 133,350; após o pouso SOLO 121,600', note='Velocidade máxima recomendada de 160 kt nos portões de Marte.'),
 # helicóptero
 'H:SDPW>PEDRAS': dict(via='Saída de SDPW (VAC)', alt='conforme a VAC de SDPW; chegar em PEDRAS entre 3200 e 4500 ft', freq='FCA PIRACICABA 125,125; em PEDRAS, FCA NORTE 135,675',
     note='Aviões de instrução perto do aeródromo; urubus na THR 17. Área de paraquedismo em volta de SDPW: confira NOTAM.'),
 'H:ITU>CABREÚVA': dict(via='REA CHARLIE', alt='máx 5000 / mín 4800 ft (AIC: 126°)', freq='FCA NORTE 135,675 (classe G)',
     note='Não há REH entre ITU e CABREÚVA: use a faixa obrigatória da REA CHARLIE. Em CABREÚVA desça para 3600 ft e entre na REH TIETÊ. Tráfego de SBJH entra e sai pelo portão CABREÚVA.'),
 'CABREÚVA>PIRAPORA': dict(via='REH TIETÊ', alt='3600 ft (AIC: 148°)', freq='FCA NORTE 135,675', note='Siga o rio Tietê; contorno da FIZ-Catarina pelo norte. REA OSCAR e CHARLIE acima.'),
 'PIRAPORA>BARUERI': dict(via='REH TIETÊ', alt='3600 ft (AIC: 155°)', freq='FCA NORTE 135,675', note='Viaduto da Praça Rotary, em Barueri.'),
 'BARUERI>RODOANEL CASTELO': dict(via='REH CASTELO', alt='3400 ft', freq='FCA NORTE 135,675; a leste do Rodoanel, ' + CN, note='Não sobrevoe a SBP-433 (Petrobras Barueri), junto ao cruzamento com o Rodoanel.'),
 'RODOANEL CASTELO>CEBOLÃO': dict(via='REH CASTELO', alt='3400 ft', freq=CN, note='Confluência dos rios Tietê e Pinheiros.'),
 'CEBOLÃO>MARCO ZERO': dict(via='REH MARTE', alt='3300 ft', freq=CN, note='Ponte Anhanguera.'),
 'MARCO ZERO>VD ANTÁRTICA': dict(via='REH MARTE', alt='3300 ft', freq=CN + '; ATIS 127,725 antes de entrar', note='Deixe a Arena Parque Antártica sempre ao sul da rota.'),
 'VD ANTÁRTICA>MEMORIAL': dict(via='REH MARTE → portão MEMORIAL', alt='3100 ft', freq='TORRE MARTE 133,350 no portão MEMORIAL', note='Entrada compulsória de helicóptero pelo setor oeste: portão MEMORIAL (REH MARTE, item 3).'),
 'MEMORIAL>SBMT': dict(via='VAC Marte', alt='conforme VAC e TORRE MARTE', freq='TORRE MARTE 133,350', note='Aviões na perna do vento da pista 12/30 a 3600 ft.'),
 'H:SBBU>ITU': dict(via='DCT', alt='DCT; abaixo de 5000 ft ao entrar sob a TMA-SP; chegar em ITU a 4800-5000 ft', freq='ATIS BAURU 127,875 e AFIS BAURU 121,300 na saída; depois o APP da área (ver ERC); ao entrar na TMA-SP, FCA NORTE 135,675',
     note='Cuesta de Botucatu (cerca de 3000 ft, aproximado) no meio do trecho. Centro de paraquedismo de Boituva perto da rota: confira NOTAM.'),
 'H:SBAU>ITU': dict(via='DCT', alt='DCT; abaixo de 5000 ft ao entrar sob a TMA-SP; chegar em ITU a 4800-5000 ft', freq='Saída de SBAU: confira o AFIS no NOTAM; depois o APP da área (ver ERC); ao entrar na TMA-SP, FCA NORTE 135,675',
     note='Trecho longo sobre canavial. Concentração de pássaros perto da RWY 05 de SBAU.'),
 'H:SBDN>SBBU': dict(via='DCT', alt='DCT', freq='TORRE PRUDENTE 118,450 (DLY 0900-2300Z) ou AFIS PRUDENTE 125,450; em rota, APP da área (ver ERC); chegada: ATIS BAURU 127,875 e AFIS BAURU 121,300',
     note='Escala para abastecer em Bauru, como na ida.'),
 'H:SBRP>MORRO PIRIPAU': dict(via='circuito', alt='conforme TWR', freq='TORRE RIBEIRÃO 118,000', note='Saída setor E pelo Morro Piripau (VAC de SBRP).'),
 'H:MORRO PIRIPAU>PEDRAS': dict(via='DCT', alt='DCT; abaixo de 5000 ft ao entrar sob a TMA-SP', freq='Saindo do CTR Ribeirão: APP da área (ver ERC); antes de PEDRAS, APP-YS 122,400',
     note='Rio Claro e a área da AFA (Pirassununga) perto da rota. Cuesta de Analândia e Serra de Itaqueri a oeste (até cerca de 3300 ft).'),
 'H:SBSR>PEDRAS': dict(via='DCT', alt='DCT; 6500 ft se o teto deixar, por causa da Serra de Itaqueri; abaixo de 5000 ft ao entrar sob a TMA-SP', freq='RÁDIO RIO PRETO 130,850 na saída; depois o APP da área (ver ERC); antes de PEDRAS, APP-YS 122,400',
     note='Saída conforme a VAC de SBSR. Serra de Itaqueri / São Pedro (cerca de 3400 ft) uns 25 NM antes de PEDRAS.'),
 # Sorocaba pela REH RAPOSO
 'SDCO>CLUBE': dict(via='Saída de SDCO pela REH RAPOSO', alt='conforme TORRE SOROCABA', freq='TORRE SOROCABA 118,800', note='Saída compulsória pelo CLUBE no sentido leste. Chame a TWR em CLUBE para prosseguir.'),
 'CLUBE>ALUMÍNIO': dict(via='REH RAPOSO', alt='3100 ft', freq='TORRE SOROCABA 118,800 até sair da FIZ; depois FCA NORTE 135,675', note='Cidade de Alumínio, indústria siderúrgica.'),
 'ALUMÍNIO>MAIRINQUE': dict(via='REH RAPOSO', alt='3400 ft', freq='RÁDIO CATARINA 131,800 (FIZ-Catarina)', note='Tráfego de SBJH entra e sai por ALUMÍNIO ou MAILASQUI.'),
 'MAIRINQUE>SÃO ROQUE': dict(via='REH RAPOSO', alt='3600 ft', freq='RÁDIO CATARINA 131,800', note='Passe ao sul dos aeródromos de São Roque-Catarina (SBJH).'),
 'SÃO ROQUE>MAILASQUI': dict(via='REH RAPOSO', alt='3600 ft', freq='RÁDIO CATARINA 131,800', note=''),
 'MAILASQUI>VARGEM GRANDE': dict(via='REH RAPOSO', alt='4000 ft (terreno alto)', freq='FCA NORTE 135,675', note='Aviões acima no cruzamento da REA OSCAR (VARGEM GRANDE).'),
 'VARGEM GRANDE>EXTRA COTIA': dict(via='REH RAPOSO', alt='3600 ft', freq='FCA SUL 126,650', note='Aeródromo SDNI à margem sul da rodovia entre VARGEM GRANDE e EXTRA COTIA. Aviões acima na REA PAPA (EXTRA COTIA).'),
 'EXTRA COTIA>RODOANEL RAPOSO': dict(via='REH RAPOSO', alt='3600 ft (sem rótulo no sentido leste; no oeste 3600/3400)', freq='FCA SUL 126,650; no Rodoanel, ' + CN, note=''),
 'RODOANEL RAPOSO>RODOANEL CASTELO': dict(via='REH RODOANEL', alt='3200 ft', freq=CN, note='Não sobrevoe a SBP-433 (Petrobras Barueri), a leste junto ao cruzamento com a REH CASTELO.'),
 # Campinas (SDYH) pela REH JUNDIAÍ e ANHANGUERA SUL
 'SDYH>SANTOS DUMONT': dict(via='Saída do heliponto', alt='conforme RÁDIO AMARAIS / TWR', freq='RÁDIO AMARAIS 118,125 (ou a TWR, se ela mantiver você)', note='SANTOS DUMONT é portão de Amarais. Aeromodelismo na SBR-403 (teto 2700 ft) ao sul da pista de Amarais.'),
 'SANTOS DUMONT>REPRESA VINHEDO': dict(via='DCT', alt='sugestão 3300 ft (não publicada)', freq='TORRE (Viracopos) 118,250 até sair da CTR-Campinas; antes de REPRESA VINHEDO, TORRE JUNDIAÍ 118,750 (contato compulsório)',
     note='A AIC só deixa helicóptero na CTR-Campinas para pousar ou decolar em heliponto, nunca para cruzar.'),
 'REPRESA VINHEDO>ROTATÓRIA LOUVEIRA': dict(via='REH JUNDIAÍ', alt='3300 ft', freq='TORRE JUNDIAÍ 118,750', note='Rota dentro da CTR-JD: entre REPRESA VINHEDO e BAHIA não saia do eixo nem sobrevoe as rodovias Anhanguera e Bandeirantes sem autorização da TWR-JD.'),
 'ROTATÓRIA LOUVEIRA>LOUVEIRA': dict(via='REH JUNDIAÍ', alt='3300 ft', freq='TORRE JUNDIAÍ 118,750', note=''),
 'LOUVEIRA>ASSAÍ JUNDIAÍ': dict(via='REH JUNDIAÍ', alt='3300 ft', freq='TORRE JUNDIAÍ 118,750', note=''),
 'ASSAÍ JUNDIAÍ>ESTAÇÃO': dict(via='REH JUNDIAÍ', alt='3300 ft', freq='TORRE JUNDIAÍ 118,750', note='Mantenha distância de SBJD.'),
 'ESTAÇÃO>BAHIA': dict(via='REH JUNDIAÍ', alt='3300 ft', freq='TORRE JUNDIAÍ 118,750', note=''),
 'BAHIA>TREVO ANHANGUERA-BANDEIRANTES': dict(via='REH JUNDIAÍ', alt='3300 ft', freq='TORRE JUNDIAÍ 118,750; depois FCA NORTE 135,675', note=''),
 'TREVO ANHANGUERA-BANDEIRANTES>JARAGUÁ': dict(via='REH ANHANGUERA SUL', alt='máx 3500 / mín 3400 ft', freq='FCA NORTE 135,675', note='Aviões acima nos cruzamentos das REA DELTA, LIMA, NOVEMBER e OSCAR.'),
 'JARAGUÁ>PÃO DE AÇÚCAR': dict(via='REH ANHANGUERA SUL', alt='máx 3500 / mín 3400 ft', freq='FCA NORTE 135,675 até JARAGUÁ; depois ' + CN, note=''),
 'PÃO DE AÇÚCAR>MARCO ZERO': dict(via='REH ANHANGUERA SUL', alt='3200 ft', freq=CN + '; ATIS 127,725 antes', note='Viaduto da Anhanguera sobre a marginal do Tietê.'),
 # leste: SJCI, SDUB, SJRX
 'SJCI>UNIP': dict(via='CTR-SJ', alt='conforme TWR', freq='TORRE SÃO JOSÉ 118,500', note='Saída pelo portão UNIP conforme a TWR. Para cruzar o prolongamento da pista 16/34 é preciso autorização.'),
 'UNIP>PEDÁGIO SENNA': dict(via='DCT', alt='sugestão 3500 ft (não publicada)', freq='TORRE SÃO JOSÉ 118,500 até UNIP; depois FCA SUL 126,650', note='Segue a Dutra e a Carvalho Pinto por Jacareí; trecho sem corredor publicado.'),
 'PEDÁGIO SENNA>GM': dict(via='REH SENNA', alt='máx 3500 / mín 3300 ft', freq='FCA SUL 126,650', note='Montadora GM, entroncamento da Ayrton Senna com a Mogi-Dutra.'),
 'GM>SUZANO': dict(via='REH CAMPOS', alt='máx 3500 / mín 3400 ft (AIC: 228°)', freq='FCA SUL 126,650', note='Aviões acima nos cruzamentos com as REA BRAVO e MIKE.'),
 'SUZANO>FÁBRICA FERRAZ': dict(via='REH SUZANO', alt='3400 ft (AIC: 288°)', freq='FCA SUL 126,650', note=''),
 'FÁBRICA FERRAZ>ITAQUERA': dict(via='REH SUZANO', alt='3300 ft', freq=CN, note='Estação do metrô Itaquera, Arena.'),
 'ITAQUERA>ELEVADO ARICANDUVA': dict(via='REH RADIAL', alt='3100 ft', freq=CN, note='Aviões entrando e saindo de Marte acima.'),
 'ELEVADO ARICANDUVA>SHOPPING TATUAPÉ': dict(via='REH RADIAL', alt='3100 ft', freq=CN, note='Prédio de 3030 ft a 0,25 NM ao sul de SHOPPING TATUAPÉ: voe sobre a linha do metrô ou ao norte dela.'),
 'SHOPPING TATUAPÉ>BRÁS': dict(via='REH RADIAL', alt='3100 ft', freq=CN, note=''),
 'BRÁS>LUZ': dict(via='REH MARTE → portão LUZ', alt='3200 ft', freq=CN + '; ATIS 127,725 antes; TORRE MARTE 133,350 no portão LUZ', note='Entrada compulsória de helicóptero pelo setor sul e leste: portão LUZ (REH MARTE, item 3).'),
 'LUZ>SBMT': dict(via='VAC Marte', alt='conforme VAC e TORRE MARTE', freq='TORRE MARTE 133,350', note='Aviões na perna do vento da pista 12/30 a 3600 ft.'),
 'H:SDUB>ILHA ANCHIETA': dict(via='DCT', alt='suba sobre o mar; chegar em ILHA ANCHIETA entre 4800 e 5300 ft', freq='FCA UBATUBA 124,525; depois FCA LITORAL 122,925', note='Saia da ATZ de Ubatuba pelo mar, ao sul da cidade.'),
 'ILHA ANCHIETA>REDENÇÃO': dict(via='REA UNIFORM', alt='máx 5300 / mín 4800 ft (AIC: 325°)', freq='FCA LITORAL 122,925; informação de voo APP-RJ 121,350 (123,900)',
     note='Rota obrigatória: não viole a altitude máxima (IFR acima) nem a lateral (SBTA a leste, SBSJ a oeste). SBR militar na lateral E, teto 4000 ft.'),
 'REDENÇÃO>PARAIBUNA': dict(via='REA TANGO', alt='máx 4300 / mín 4100 ft (AIC: 251°)', freq='FCA SUL 126,650', note='Rota obrigatória perto da final da RWY 33 de SBSJ: não viole a altitude máxima nem a lateral norte. Desça para 4100-4300 ft em REDENÇÃO.'),
 'PARAIBUNA>SALESÓPOLIS': dict(via='REA TANGO', alt='máx 4300 / mín 4100 ft (AIC: 251°)', freq='FCA SUL 126,650', note='Vertical de Paraibuna, cruzamento da Tamoios.'),
 'SALESÓPOLIS>GUARAREMA': dict(via='REA BRAVO', alt='máx 4500 / mín 3500 ft (AIC: 325°)', freq='FCA SUL 126,650', note='Vertical de Guararema.'),
 'GUARAREMA>PEDÁGIO SENNA': dict(via='DCT', alt='sugestão 3500 ft (não publicada)', freq='FCA SUL 126,650', note='A AIC não publica ligação entre a REA BRAVO em GUARAREMA e a REH SENNA; siga a Carvalho Pinto/Ayrton Senna.'),
 'SJRX>INTERLIGAÇÃO': dict(via='DCT', alt='subida após a decolagem; sem altitude publicada', freq='RÁDIO SANTOS 118,650 (DLY 1030-2130Z)', note='Saída pelo portão INTERLIGAÇÃO. Área SBR abaixo de 2500 ft (asa-delta, parapente e paramotor) perto da orla.'),
 'INTERLIGAÇÃO>PEDÁGIO ANCHIETA': dict(via='DCT', alt='sem altitude publicada (DCT); chegue em PEDÁGIO ANCHIETA a 3300-3500 ft', freq='RÁDIO SANTOS 118,650 até o portão; depois FCA SUL 126,650',
     note='Subida da Serra do Mar, onde neblina e teto baixo são comuns. A REA SIERRA passa acima, de 4000 a 4300 ft.'),
 'PEDÁGIO ANCHIETA>TREVO ANCHIETA': dict(via='REH ANCHIETA', alt='máx 3500 / mín 3300 ft', freq='FCA SUL 126,650', note='Braço da represa Billings.'),
 'TREVO ANCHIETA>MERCEDES': dict(via='REH ANCHIETA', alt='máx 3500 / mín 3300 ft', freq='FCA SUL 126,650; depois ' + CN, note=''),
 'MERCEDES>ESTAÇÃO SALADINO': dict(via='REH FÁBRICA', alt='3300 ft', freq=CN, note='Não sobrevoe o presídio ao sul da rota entre MERCEDES e ESTAÇÃO SALADINO.'),
 'ESTAÇÃO SALADINO>UTINGA': dict(via='REH ESTADO', alt='máx 3400 / mín 3200 ft', freq=CN, note=''),
 'UTINGA>BARTIRA': dict(via='REH ESTADO', alt='máx 3400 / mín 3200 ft', freq=CN, note='Não sobrevoe os tanques de combustível entre UTINGA e BARTIRA.'),
 'BARTIRA>VD GDE SÃO PAULO': dict(via='REH ESTADO', alt='máx 3400 / mín 3200 ft', freq=CN, note=''),
 'VD GDE SÃO PAULO>VD SÃO CARLOS': dict(via='REH ESTADO', alt='máx 3400 / mín 3200 ft', freq=CN, note=''),
 'VD SÃO CARLOS>ALCÂNTARA MACHADO': dict(via='REH MARTE', alt='3200 ft', freq=CN, note='Mantenha a ferrovia à esquerda e dentro dos limites da REH.'),
 'ALCÂNTARA MACHADO>BRÁS': dict(via='REH MARTE', alt='3200 ft', freq=CN, note=''),
})
WT = ['ITU', 'CABREÚVA', 'SANTANA', 'PERUS', 'ESCOLA PM', 'ABRIL', 'SBMT']          # cauda oeste, avião
HT = ['ITU', 'CABREÚVA', 'PIRAPORA', 'BARUERI', 'RODOANEL CASTELO', 'CEBOLÃO', 'MARCO ZERO', 'VD ANTÁRTICA', 'MEMORIAL', 'SBMT']   # cauda oeste, helicóptero
HE = ['ITAQUERA', 'ELEVADO ARICANDUVA', 'SHOPPING TATUAPÉ', 'BRÁS', 'LUZ', 'SBMT']   # cauda leste, helicóptero
C_RWY = 'Com a RWY 12 em Marte a entrada muda de portão (veja a nota da perna de entrada).'
RET = [
 # avião
 dict(place='SDCO', mode='aviao', seq=['SDCO', 'INDUSTRIAL', 'ÉDEN', 'RONDON'] + WT, sub='Volta pelas REA: portão INDUSTRIAL, REA ALFA e CHARLIE, entrada oeste de Marte por PERUS.'),
 dict(place='SDPW', mode='aviao', seq=['SDPW', 'PEDRAS', 'CAPIVARI'] + WT, sub='Volta pelas REA: REA HOTEL e CHARLIE, entrada oeste de Marte por PERUS.'),
 dict(place='SBBU', mode='aviao', seq=['SBBU', 'CERQUILHO', 'PORTO FELIZ', 'RONDON'] + WT, sub='Volta pelas REA: direto até CERQUILHO, REA CHARLIE, entrada oeste de Marte por PERUS.',
      conf=['PORTO FELIZ → RONDON não tem altitude rotulada no sentido leste; usei o teto de 5000 ft.']),
 dict(place='SBDN', mode='aviao', seq=['SBDN', 'CERQUILHO', 'PORTO FELIZ', 'RONDON'] + WT, sub='Volta pelas REA, sem escala: direto até CERQUILHO, REA CHARLIE, entrada oeste de Marte por PERUS.',
      conf=['PORTO FELIZ → RONDON não tem altitude rotulada no sentido leste; usei o teto de 5000 ft.']),
 dict(place='SBSR', mode='aviao', seq=['SBSR', 'PEDRAS', 'CAPIVARI'] + WT, sub='Volta pelas REA: direto até PEDRAS, REA HOTEL e CHARLIE, entrada oeste de Marte por PERUS.'),
 dict(place='SBAU', mode='aviao', seq=['SBAU', 'PEDRAS', 'CAPIVARI'] + WT, sub='Volta pelas REA: direto até PEDRAS, REA HOTEL e CHARLIE, entrada oeste de Marte por PERUS.'),
 dict(place='SBRP', mode='aviao', seq=['SBRP', 'LINDÓIA', 'SERRA NEGRA', 'TRAVÉS AMPARO', 'MORUNGABA', 'DOM PEDRO', 'TRAVÉS JARINU', 'MORATO', 'PEDÁGIO LEROY', 'PERUS', 'ESCOLA PM', 'ABRIL', 'SBMT'],
      sub='Volta pelas REA: direto até LINDÓIA, REA ECHO (entrada obrigatória pelo setor norte), LIMA e DELTA até PERUS.',
      conf=['MORATO → PERUS não tem altitude no sentido sul na REA ECHO; a rota segue pela LIMA e DELTA (confirme com o APP-SP).']),
 dict(place='SDUB', mode='aviao', seq=['SDUB', 'ILHA ANCHIETA', 'REPRESA PARAIBUNA', 'SALESÓPOLIS', 'REPRESA SUZANO', 'RODOANEL NORTE', 'ITAQUERA', 'COMETA', 'SBMT'],
      sub='Volta pela REA ROMEO, entrada leste de Marte pelo portão COMETA.'),
 # helicóptero
 dict(place='SDCO', mode='heli', seq=['SDCO', 'CLUBE', 'ALUMÍNIO', 'MAIRINQUE', 'SÃO ROQUE', 'MAILASQUI', 'VARGEM GRANDE', 'EXTRA COTIA', 'RODOANEL RAPOSO', 'RODOANEL CASTELO', 'CEBOLÃO', 'MARCO ZERO', 'VD ANTÁRTICA', 'MEMORIAL', 'SBMT'],
      sub='Volta pelas REH RAPOSO, RODOANEL, CASTELO e MARTE, entrada pelo portão MEMORIAL.', conf=['EXTRA COTIA → RODOANEL RAPOSO não tem altitude rotulada no sentido leste; usei 3600 ft.']),
 dict(place='SDYH', mode='heli', seq=['SDYH', 'SANTOS DUMONT', 'REPRESA VINHEDO', 'ROTATÓRIA LOUVEIRA', 'LOUVEIRA', 'ASSAÍ JUNDIAÍ', 'ESTAÇÃO', 'BAHIA', 'TREVO ANHANGUERA-BANDEIRANTES', 'JARAGUÁ', 'PÃO DE AÇÚCAR', 'MARCO ZERO', 'VD ANTÁRTICA', 'MEMORIAL', 'SBMT'],
      sub='Volta pelas REH JUNDIAÍ, ANHANGUERA SUL e MARTE, entrada pelo portão MEMORIAL.'),
 dict(place='SJCI', mode='heli', seq=['SJCI', 'UNIP', 'PEDÁGIO SENNA', 'GM', 'SUZANO', 'FÁBRICA FERRAZ'] + HE, sub='Volta pelas REH SENNA, CAMPOS, SUZANO, RADIAL e MARTE, entrada pelo portão LUZ.'),
 dict(place='SJRX', mode='heli', seq=['SJRX', 'INTERLIGAÇÃO', 'PEDÁGIO ANCHIETA', 'TREVO ANCHIETA', 'MERCEDES', 'ESTAÇÃO SALADINO', 'UTINGA', 'BARTIRA', 'VD GDE SÃO PAULO', 'VD SÃO CARLOS', 'ALCÂNTARA MACHADO', 'BRÁS', 'LUZ', 'SBMT'],
      sub='Volta pela Anchieta e pelas REH FÁBRICA, ESTADO e MARTE, entrada pelo portão LUZ.'),
 dict(place='SDUB', mode='heli', seq=['SDUB', 'ILHA ANCHIETA', 'REDENÇÃO', 'PARAIBUNA', 'SALESÓPOLIS', 'GUARAREMA', 'PEDÁGIO SENNA', 'GM', 'SUZANO', 'FÁBRICA FERRAZ'] + HE,
      sub='Volta pelas REA UNIFORM, TANGO e BRAVO e pelas REH SENNA, CAMPOS, SUZANO, RADIAL e MARTE.'),
 dict(place='SDPW', mode='heli', seq=['SDPW', 'PEDRAS', 'CAPIVARI'] + HT, sub='Volta: REA HOTEL até ITU, REA CHARLIE até CABREÚVA e REH TIETÊ, CASTELO e MARTE.'),
 dict(place='SBBU', mode='heli', seq=['SBBU'] + HT, sub='Volta: direto até ITU, REA CHARLIE até CABREÚVA e REH TIETÊ, CASTELO e MARTE.'),
 dict(place='SBRP', mode='heli', seq=['SBRP', 'MORRO PIRIPAU', 'PEDRAS', 'CAPIVARI'] + HT, sub='Volta: direto até PEDRAS, REA HOTEL e CHARLIE, REH TIETÊ, CASTELO e MARTE.'),
 dict(place='SBSR', mode='heli', seq=['SBSR', 'PEDRAS', 'CAPIVARI'] + HT, sub='Volta: direto até PEDRAS, REA HOTEL e CHARLIE, REH TIETÊ, CASTELO e MARTE.'),
 dict(place='SBAU', mode='heli', seq=['SBAU'] + HT, sub='Volta: direto até ITU, REA CHARLIE até CABREÚVA e REH TIETÊ, CASTELO e MARTE.'),
 dict(place='SBDN', mode='heli', seq=['SBDN', 'SBBU'] + HT, sub='Volta com escala em Bauru, direto até ITU, REA CHARLIE até CABREÚVA e REH TIETÊ, CASTELO e MARTE.'),
]
for R in RET:
    R['conf'] = R.get('conf', []) + ['A volta não é a ida ao contrário: as altitudes são as do sentido de volta publicadas na AIC; onde a AIC não rotula o sentido, está dito na perna.']


# ---------------------------------------------------------------------------
# ROTAS NOVAS (20/12): SDPM, SDZB, SJDO e saindo de Bauru. Coordenadas: AIC N 29/26 (REH PINHEIROS e MORUMBI) e AISWEB/ROTAER.
PT.update({
 'PONTE JAGUARÉ': ('23°32\'45"S', '046°44\'05"W', 'AIC, REH PINHEIROS'),
 'PONTE ESTAIADA': ('23°36\'46"S', '046°41\'58"W', 'AIC, REH PINHEIROS/MORUMBI'),
 'AVENIDA MORUMBI': ('23°36\'42"S', '046°42\'46"W', 'AIC, REH MORUMBI'),
 'SDPM': ('23°36\'02"S', '046°42\'47"W', 'AISWEB, heliponto'),
 'SDZB': ('23°59\'08"S', '046°17\'04"W', 'AISWEB, heliponto'),
 'SJDO': ('23°49\'19"S', '045°22\'17"W', 'AISWEB, heliponto'),
})
for k, v in list(PT.items()):
    if isinstance(v[0], str): PT[k] = (dms(v[0]), dms(v[1]), v[2])
CT = 'CONTROLE HELICÓPTERO 118,350 (classe D)'
L.update({
 'CEBOLÃO>PONTE JAGUARÉ': dict(via='REH PINHEIROS', alt='3300 ft', freq=CN + ' até PONTE JAGUARÉ; depois ' + CT,
     note='Deixe a Raia Olímpica da USP à direita. Área proibida SBP-436 (Cidade Universitária) a 1.300 m do eixo.'),
 'PONTE JAGUARÉ>PONTE ESTAIADA': dict(via='REH PINHEIROS', alt='3300 ft', freq=CT,
     note='Mantenha a calha do Rio Pinheiros; proibido sobrevoar o Jóquei Clube. Tráfego IFR para a pista 17 de Congonhas tem prioridade. Proibido fazer espera depois da Raia da USP.'),
 'PONTE ESTAIADA>AVENIDA MORUMBI': dict(via='REH MORUMBI', alt='máx 3500 / mín 3400 ft', freq=CT, note='É proibido sobrevoar o Palácio dos Bandeirantes.'),
 'AVENIDA MORUMBI>SDPM': dict(via='Aproximação ao heliponto', alt='conforme CONTROLE HELICÓPTERO; até 3100 ft num raio de 5 km do heliponto (ROTAER)', freq=CT,
     note='Heliponto privado: operação civil só com autorização prévia do Governo do Estado. Só opera com Congonhas em VFR (ROTAER). Proibido sobrevoar o Palácio.'),
 'SDPM>AVENIDA MORUMBI': dict(via='Saída do heliponto', alt='até 3100 ft num raio de 5 km do heliponto (ROTAER); depois conforme CONTROLE HELICÓPTERO', freq=CT,
     note='Só opera com Congonhas em VFR (ROTAER). Proibido sobrevoar o Palácio.'),
 'AVENIDA MORUMBI>PONTE ESTAIADA': dict(via='REH MORUMBI', alt='máx 3500 / mín 3400 ft', freq=CT, note='Ponte Estaiada sobre o Rio Pinheiros.'),
 'PONTE ESTAIADA>PONTE JAGUARÉ': dict(via='REH PINHEIROS', alt='3300 ft', freq=CT,
     note='Mantenha a calha do Rio Pinheiros; proibido sobrevoar o Jóquei Clube. A rota pode virar sentido único a critério do Controle Helicóptero.'),
 'PONTE JAGUARÉ>CEBOLÃO': dict(via='REH PINHEIROS', alt='3300 ft', freq=CT + ' até PONTE JAGUARÉ; depois ' + CN, note='Área proibida SBP-436 (USP) a 1.300 m do eixo.'),
 'PEDÁGIO ANCHIETA>SDZB': dict(via='DCT', alt='sem altitude publicada: mantenha 3300 ft até passar a borda da serra, depois desça sobre o estuário', freq='RÁDIO SANTOS 118,650 antes de descer a serra (DLY 1030-2130Z)',
     note='Passa a leste de Cubatão e sobre o porto de Santos. A Base Aérea de Santos (SBST) fica uns 4 NM ao norte do heliponto: chame a Rádio Santos antes. Fora do horário da Rádio Santos, coordene na frequência que o ROTAER do SDZB indica.'),
 'SDZB>PEDÁGIO ANCHIETA': dict(via='DCT', alt='sem altitude publicada: suba sobre o estuário e chegue em PEDÁGIO ANCHIETA a 3300-3500 ft', freq='RÁDIO SANTOS 118,650 na saída (DLY 1030-2130Z); depois FCA SUL 126,650',
     note='Base Aérea de Santos (SBST) uns 4 NM ao norte: informe a Rádio Santos. Serra do Mar na subida (cerca de 2600 ft, aproximado).'),
 'PARAIBUNA>SJDO': dict(via='DCT', alt='DCT; chegue sobre o mar abaixo das nuvens antes de cruzar o canal', freq='FCA SUL 126,650 até a serra; depois FCA LITORAL 122,925',
     note='Siga a Rodovia dos Tamoios na descida da Serra do Mar (cerca de 3000 ft, aproximado) até Caraguatatuba e cruze o canal de São Sebastião. Heliponto privado em Ilhabela.'),
 'USINA CARAGUÁ>SJDO': dict(via='DCT', alt='DCT; desça sobre Caraguatatuba e o canal de São Sebastião', freq='FCA LITORAL 122,925 (classe G)',
     note='Cruze o canal de São Sebastião. Heliponto privado em Ilhabela.'),
 'SJDO>PARAIBUNA': dict(via='DCT', alt='DCT; chegue em PARAIBUNA a 4100-4300 ft (faixa da REA TANGO)', freq='FCA LITORAL 122,925; na serra, FCA SUL 126,650',
     note='Cruze o canal e suba pela Rodovia dos Tamoios (Serra do Mar, cerca de 3000 ft, aproximado).'),
 'SJDO>REPRESA PARAIBUNA': dict(via='DCT', alt='DCT; chegue na REPRESA PARAIBUNA entre 4600 e 6000 ft (faixa da REA ROMEO)', freq='FCA LITORAL 122,925; depois FCA SUL 126,650',
     note='Cruze o canal e suba sobre a Serra do Mar (cerca de 3000 ft, aproximado) até a represa.'),
 'SBBU>SBAU': dict(via='DCT', alt='DCT', freq='Saída: ATIS BAURU 127,875 e AFIS BAURU 121,300; em rota, APP da área (ver ERC). Chegada: RÁDIO ARAÇATUBA 130,600',
     note='Trecho sobre canavial e pasto. Concentração de pássaros perto da RWY 05 de SBAU.'),
 'SBBU>SBSR': dict(via='DCT', alt='DCT', freq='Saída: ATIS BAURU 127,875 e AFIS BAURU 121,300; em rota, APP da área (ver ERC). Chegada: RÁDIO RIO PRETO 130,850',
     note='Entrada no circuito pelo portão da VAC de SBSR.'),
 'SBBU>SBRP': dict(via='DCT', alt='DCT', freq='Saída: ATIS BAURU 127,875 e AFIS BAURU 121,300; em rota, APP da área (ver ERC). Chegada: ATIS RIBEIRÃO 127,425 e TORRE RIBEIRÃO 118,000; após o pouso SOLO 121,600',
     note='Cuesta de Analândia e Serra de Itaqueri perto da rota (até cerca de 3300 ft, aproximado). Entrada conforme a VAC de SBRP.'),
 'SBAU>SBBU': dict(via='DCT', alt='DCT', freq='Saída: RÁDIO ARAÇATUBA 130,600; em rota, APP da área (ver ERC). Chegada: ATIS BAURU 127,875 e AFIS BAURU 121,300',
     note='Concentração de pássaros perto da RWY 05 de SBAU. Entrada no circuito conforme a VAC de SBBU.'),
 'SBSR>SBBU': dict(via='DCT', alt='DCT', freq='Saída: RÁDIO RIO PRETO 130,850; em rota, APP da área (ver ERC). Chegada: ATIS BAURU 127,875 e AFIS BAURU 121,300',
     note='Saída conforme a VAC de SBSR. Entrada no circuito conforme a VAC de SBBU.'),
 'SBRP>SBBU': dict(via='DCT', alt='DCT', freq='Saída: TORRE RIBEIRÃO 118,000; em rota, APP da área (ver ERC). Chegada: ATIS BAURU 127,875 e AFIS BAURU 121,300',
     note='Saída conforme a VAC de SBRP. Cuesta de Analândia perto da rota (cerca de 3300 ft, aproximado).'),
 'SBDN>SBBU': dict(via='DCT', alt='DCT', freq='Saída: TORRE PRUDENTE 118,450 (DLY 0900-2300Z) ou AFIS PRUDENTE 125,450; em rota, APP da área (ver ERC). Chegada: ATIS BAURU 127,875 e AFIS BAURU 121,300',
     note='Entrada no circuito conforme a VAC de SBBU.'),
})
WP = ['SBMT', 'PORTUGUESA', 'BRÁS', 'ALCÂNTARA MACHADO', 'VD SÃO CARLOS', 'VD GDE SÃO PAULO', 'BARTIRA', 'UTINGA', 'ESTAÇÃO SALADINO', 'MERCEDES', 'TREVO ANCHIETA', 'PEDÁGIO ANCHIETA']
WU = ['SBMT', 'PORTUGUESA', 'BRÁS', 'SHOPPING TATUAPÉ', 'ELEVADO ARICANDUVA', 'ITAQUERA', 'FÁBRICA FERRAZ', 'SUZANO', 'GM', 'PEDÁGIO SENNA', 'GUARAREMA', 'SALESÓPOLIS', 'PARAIBUNA']
WR = ['SBMT', 'DUTRA', 'PARQUE DO CARMO', 'RODOANEL SUL', 'PALMEIRAS', 'MOGI BERTIOGA', 'REPRESA RIBEIRÃO', 'USINA CARAGUÁ']
RB = ['PEDÁGIO ANCHIETA', 'TREVO ANCHIETA', 'MERCEDES', 'ESTAÇÃO SALADINO', 'UTINGA', 'BARTIRA', 'VD GDE SÃO PAULO', 'VD SÃO CARLOS', 'ALCÂNTARA MACHADO', 'BRÁS', 'LUZ', 'SBMT']
NEW = [
 dict(rid='sbmt-sdpm', base='SBMT-SDPM-REH', o='SBMT', d='SDPM', mode='heli', kinds=['heli'], var='REH',
      seq=['SBMT', 'ESTADÃO', 'MARCO ZERO', 'CEBOLÃO', 'PONTE JAGUARÉ', 'PONTE ESTAIADA', 'AVENIDA MORUMBI', 'SDPM'],
      sub='REH MARTE, PINHEIROS e MORUMBI, saída pelo portão ESTADÃO.',
      conf=['O ROTAER do SDPM limita a 3100 ft os voos num raio de 5 km do heliponto, e a REH MORUMBI publica 3400-3500 ft: confirme com o Controle Helicóptero onde descer.',
            'A AIC não desenha a ligação do portão ESTADÃO até a REH MARTE.']),
 dict(rid='sdpm-sbmt', base='SDPM-SBMT-REH', o='SDPM', d='SBMT', mode='heli', kinds=['heli'], var='Volta',
      seq=['SDPM', 'AVENIDA MORUMBI', 'PONTE ESTAIADA', 'PONTE JAGUARÉ', 'CEBOLÃO', 'MARCO ZERO', 'VD ANTÁRTICA', 'MEMORIAL', 'SBMT'],
      sub='Volta pelas REH MORUMBI, PINHEIROS e MARTE, entrada pelo portão MEMORIAL.',
      conf=['O ROTAER do SDPM limita a 3100 ft os voos num raio de 5 km do heliponto: confirme a subida com o Controle Helicóptero.']),
 dict(rid='sbmt-sdzb', base='SBMT-SDZB-REH', o='SBMT', d='SDZB', mode='heli', kinds=['heli'], var='REH',
      seq=WP + ['SDZB'], sub='REH MARTE, ESTADO, FÁBRICA e ANCHIETA até o alto da serra, depois direto ao heliponto de Guarujá.',
      conf=['Não há REH nem REA publicada do alto da serra até Guarujá: o último trecho é direto (DCT), sem altitude publicada.',
            'O SDZB fica em Guarujá (ICS - Guarujá, AISWEB), não na cidade de Santos.']),
 dict(rid='sdzb-sbmt', base='SDZB-SBMT-REH', o='SDZB', d='SBMT', mode='heli', kinds=['heli'], var='Volta',
      seq=['SDZB'] + RB, sub='Volta direta até o alto da serra e pelas REH ANCHIETA, FÁBRICA, ESTADO e MARTE, entrada pelo portão LUZ.',
      conf=['O primeiro trecho (Guarujá até o alto da serra) é direto, sem altitude publicada.']),
 dict(rid='sbmt-sjdo', base='SBMT-SJDO-REH-REA', o='SBMT', d='SJDO', mode='heli', kinds=['heli'], var='REH + REA',
      seq=WU + ['SJDO'], sub='REH até Guararema, REA BRAVO e TANGO até Paraibuna, depois direto pela Tamoios até Ilhabela.',
      conf=['De PARAIBUNA a Ilhabela não há REH nem REA: o trecho é direto, pela Rodovia dos Tamoios, sem altitude publicada.',
            'GUARAREMA → SALESÓPOLIS não tem rótulo no sentido leste na REA BRAVO, como na rota de Ubatuba.']),
 dict(rid='sbmt-sjdo-rea', base='SBMT-SJDO-REA', o='SBMT', d='SJDO', mode='aviao', kinds=['aviao'], var='REA',
      seq=WR + ['SJDO'], sub='REA QUEBEC, saída leste de Marte pelo portão DUTRA, até USINA CARAGUÁ, depois direto até Ilhabela.',
      conf=['De USINA CARAGUÁ a Ilhabela não há REA: o trecho é direto.']),
 dict(rid='sjdo-sbmt', base='SJDO-SBMT-REH-REA', o='SJDO', d='SBMT', mode='heli', kinds=['heli'], var='Volta',
      seq=['SJDO', 'PARAIBUNA', 'SALESÓPOLIS', 'GUARAREMA', 'PEDÁGIO SENNA', 'GM', 'SUZANO', 'FÁBRICA FERRAZ', 'ITAQUERA', 'ELEVADO ARICANDUVA', 'SHOPPING TATUAPÉ', 'BRÁS', 'LUZ', 'SBMT'],
      sub='Volta direta pela Tamoios até Paraibuna, REA TANGO e BRAVO, REH SENNA, CAMPOS, SUZANO, RADIAL e MARTE.',
      conf=['O primeiro trecho (Ilhabela até PARAIBUNA) é direto, sem altitude publicada.']),
 dict(rid='sjdo-sbmt-rea', base='SJDO-SBMT-REA', o='SJDO', d='SBMT', mode='aviao', kinds=['aviao'], var='Volta',
      seq=['SJDO', 'REPRESA PARAIBUNA', 'SALESÓPOLIS', 'REPRESA SUZANO', 'RODOANEL NORTE', 'ITAQUERA', 'COMETA', 'SBMT'],
      sub='Volta direta até a REPRESA PARAIBUNA e pela REA ROMEO, entrada leste de Marte pelo portão COMETA.',
      conf=['O primeiro trecho (Ilhabela até a REPRESA PARAIBUNA) é direto, sem altitude publicada.']),
]
for dd in ('SBDN', 'SBAU', 'SBSR', 'SBRP'):
    NEW.append(dict(rid='sbbu-%s' % dd.lower(), base='SBBU-%s-DCT' % dd, o='SBBU', d=dd, mode='dct', kinds=['dct'], var='Direta',
                    seq=['SBBU', dd], sub='Rota direta (DCT): não há REH nem REA neste trecho.'))
    NEW.append(dict(rid='%s-sbbu' % dd.lower(), base='%s-SBBU-DCT' % dd, o=dd, d='SBBU', mode='dct', kinds=['dct'], var='Direta',
                    seq=[dd, 'SBBU'], sub='Rota direta (DCT) de volta a Bauru: não há REH nem REA neste trecho.'))

# ROTAS NOVAS (20/12, 2ª leva): SJCI-SDUB e SJCI-SJDO, nos dois sentidos. Só helicóptero (SJCI é heliponto).
_SJ = 'ATIS SÃO JOSÉ 127,925 antes; TORRE SÃO JOSÉ 118,500 (chamada compulsória)'
L.update({
 'SJCI>REDENÇÃO': dict(via='Saída da CTR-SJ, depois DCT', alt='conforme TWR até sair da CTR-SJ; depois suba para chegar em REDENÇÃO entre 4800 e 5500 ft (faixa da REA UNIFORM)',
     freq='TORRE SÃO JOSÉ 118,500 até sair da CTR-SJ; depois FCA LITORAL 122,925 e informação de voo APP-RJ 121,350 (123,900)',
     note='Combine com a TWR a saída para o setor leste. Para cruzar o prolongamento da pista de SBSJ é preciso autorização. SBTA (Taubaté) fica a nordeste: não entre na zona dela sem autorização.'),
 'H:ILHA ANCHIETA>SDUB': dict(via='DCT', alt='sugestão: desça sobre o mar até 1400 ft (circuito de helicóptero)', freq='FCA UBATUBA 124,525 (ATZ Ubatuba)',
     note='Desça sobre a baía, ao sul da cidade. Coordene na FCA de Ubatuba antes de entrar na ATZ.'),
 'REDENÇÃO>SJCI': dict(via='DCT, depois CTR-SJ', alt='desça para entrar na CTR-SJ conforme a TWR', freq=_SJ,
     note='Combine com a TWR a entrada pelo setor leste. Para cruzar o prolongamento da pista de SBSJ é preciso autorização. SBTA (Taubaté) fica a nordeste.'),
 'SJCI>PARAIBUNA': dict(via='Saída da CTR-SJ, depois DCT pela Rodovia dos Tamoios', alt='conforme TWR até sair da CTR-SJ; chegue em PARAIBUNA entre 4100 e 4300 ft (faixa da REA TANGO)',
     freq='TORRE SÃO JOSÉ 118,500 até sair da CTR-SJ; depois FCA SUL 126,650',
     note='A saída cruza a área da final da pista 33 de SBSJ, onde passa a REA TANGO: combine a saída com a TWR e mantenha a faixa da REA TANGO em PARAIBUNA.'),
 'PARAIBUNA>SJCI': dict(via='DCT pela Rodovia dos Tamoios, depois CTR-SJ', alt='saia de PARAIBUNA entre 4100 e 4300 ft (faixa da REA TANGO); desça para entrar na CTR-SJ conforme a TWR', freq='FCA SUL 126,650; ' + _SJ,
     note='A chegada passa pela final da pista 33 de SBSJ: combine a entrada com a TWR.'),
})
for _o, _d, _seq, _sub, _conf in [
 ('SJCI', 'SDUB', ['SJCI', 'REDENÇÃO', 'ILHA ANCHIETA', 'SDUB'], 'Saída da CTR-SJ para REDENÇÃO, REA UNIFORM até a Ilha Anchieta e descida sobre o mar até Ubatuba.',
  ['De SJCI a REDENÇÃO não há REH nem REA: o trecho é direto, e o portão de saída para o leste é o que a TWR de São José der.',
   'Pista de Ubatuba curta (940 m): confira o ROTAER do SDUB.']),
 ('SDUB', 'SJCI', ['SDUB', 'ILHA ANCHIETA', 'REDENÇÃO', 'SJCI'], 'Subida sobre o mar até a Ilha Anchieta, REA UNIFORM até REDENÇÃO e entrada na CTR-SJ.',
  ['De REDENÇÃO a SJCI não há REH nem REA: o trecho é direto, e o portão de entrada é o que a TWR de São José der.']),
 ('SJCI', 'SJDO', ['SJCI', 'PARAIBUNA', 'SJDO'], 'Saída da CTR-SJ pela Rodovia dos Tamoios até Paraibuna, depois direto pela Tamoios até Ilhabela.',
  ['Não há REH nem REA de São José até Ilhabela: os dois trechos são diretos, sem altitude publicada fora da faixa da REA TANGO em PARAIBUNA.']),
 ('SJDO', 'SJCI', ['SJDO', 'PARAIBUNA', 'SJCI'], 'Volta direta pela Rodovia dos Tamoios até Paraibuna e entrada na CTR-SJ.',
  ['Não há REH nem REA de Ilhabela até São José: os dois trechos são diretos, sem altitude publicada fora da faixa da REA TANGO em PARAIBUNA.'])]:
    _dct = 'SJDO' in (_o, _d)   # sem REH nem REA no caminho: aparece como rota direta, como as de Bauru
    NEW.append(dict(rid='%s-%s' % (_o.lower(), _d.lower()), base='%s-%s-%s' % (_o, _d, 'DCT' if _dct else 'REH-REA'), o=_o, d=_d, mode='heli',
                    kinds=['dct'] if _dct else ['heli'], var='Direta' if _dct else 'REH + REA',
                    seq=_seq, sub=_sub, conf=_conf + ['Serra do Mar no caminho: neblina e teto baixo são comuns na descida para o litoral.']))

# ROTA NOVA (22/12): Helipark (L-Park) para São Roque-Catarina (SBJH) e volta, a pedido do Wagner. Coordenadas: arquivo HPARK da rota antiga e ROTAER SBJH (AMDT 50/26).
PT.update({
 'HPARK': (-23.564818, -46.830227, 'Helipark, coordenada do arquivo da rota'),
 'SBJH': (dms('23°25\'37"S'), dms('047°09\'57"W'), 'ROTAER, ARP'),
})
_JH = 'Aeródromo a 2549 ft. Pista 12/30 (2470 m), cabeceira 12 deslocada 173 m. Toque e arremetida proibidos, exceto aeronaves baseadas. Helicóptero só faz aproximação direta ao pátio com autorização da Rádio Catarina (ROTAER). Pássaros cruzando 08-10h e 19-21h (hora local). Telefone da rádio: (11) 4130-4874.'
L.update({
 'HPARK>RODOANEL RAPOSO': dict(via='Saída do heliponto, DCT', alt='suba para entrar na REH RAPOSO a 3400-3600 ft', freq=CN,
     note='Cerca de 2 NM até o Rodoanel na Raposo Tavares.'),
 'MAILASQUI>SBJH': dict(via='Portão MAILASQUI, depois conforme a Rádio Catarina', alt='conforme a Rádio Catarina; para o RNP X RWY 12 use a carta e a base de dados do equipamento',
     freq='RÁDIO CATARINA 131,800 antes de entrar na FIZ-Catarina', note=_JH),
 'SBJH>MAILASQUI': dict(via='Saída conforme a Rádio Catarina, portão MAILASQUI', alt='chegue em MAILASQUI a 4000 ft (altitude da REH RAPOSO no sentido leste)',
     freq='RÁDIO CATARINA 131,800 até MAILASQUI; depois FCA NORTE 135,675', note='Tráfego de SBJH entra e sai por ALUMÍNIO ou MAILASQUI.'),
 'RODOANEL RAPOSO>HPARK': dict(via='DCT ao heliponto', alt='desça a partir do Rodoanel', freq=CN, note='Cerca de 2 NM do Rodoanel ao heliponto.'),
})
NEW += [
 dict(rid='hpark-sbjh', base='HPARK-SBJH-REH', o='HPARK', d='SBJH', mode='heli', kinds=['heli'], var='REH',
      seq=['HPARK', 'RODOANEL RAPOSO', 'EXTRA COTIA', 'VARGEM GRANDE', 'MAILASQUI', 'SBJH'],
      sub='Saída do Helipark para a REH RAPOSO no Rodoanel, oeste pela Raposo Tavares até o portão MAILASQUI e chegada conforme a Rádio Catarina.',
      conf=['O trecho do heliponto até o Rodoanel e o trecho de MAILASQUI até SBJH não são REH: siga a Coordenação Helicóptero na saída e a Rádio Catarina na chegada.',
            'Procedimento RNP X RWY 12: voe pela carta oficial em vigor no AISWEB e pela base de dados do equipamento. Este site não traz fixos, altitudes nem mínimos do procedimento.']),
 dict(rid='sbjh-hpark', base='SBJH-HPARK-REH', o='SBJH', d='HPARK', mode='heli', kinds=['heli'], var='Volta',
      seq=['SBJH', 'MAILASQUI', 'VARGEM GRANDE', 'EXTRA COTIA', 'RODOANEL RAPOSO', 'HPARK'],
      sub='Volta: saída de SBJH pelo portão MAILASQUI, leste pela REH RAPOSO até o Rodoanel e direto ao Helipark.',
      conf=['O trecho de SBJH até MAILASQUI e o do Rodoanel até o heliponto não são REH: siga a Rádio Catarina na saída e a Coordenação Helicóptero na chegada.']),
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

HP = {}
for r in HELI:
    for q in r['D']['pts']: HP.setdefault(q['name'], (q['lat'], q['lon'], (q.get('coord') or '').split('(')[-1].rstrip(')') or 'rota de helicóptero'))
FROM_HELI = {}
for r in HELI:
    for q in r['D']['pts']:
        if q.get('out'): FROM_HELI.setdefault(q['out']['a'] + '>' + q['out']['b'], {k: q['out'][k] for k in ('via', 'alt', 'freq', 'note') if k in q['out']})
ALLTHR = {}
for r in HELI:
    for t in r['D']['thr']: ALLTHR.setdefault(t['ad'], {})[t['name']] = t
for R in ROUTES:
    R.update(o='SBMT', place=R['d'], mode='aviao', rid='sbmt-%s-rea' % R['d'].lower(), base='SBMT-%s-REA' % R['d'],
             title='Marte → %s (%s) · REA' % (R['dn'], R['d']), kinds=['aviao'], var='REA')
REH_ONLY = {'SDCO', 'SDYH', 'SJCI', 'SJRX'}
for R in RET:
    pl = R['place']; hr = next(r for r in HELI if r['id'] == 'sbmt-' + pl.lower())
    av = R['mode'] == 'aviao'
    R.update(o=pl, d='SBMT', dn=hr['dn'], kinds=[R['mode']], var='Volta',
             rid='%s-sbmt%s' % (pl.lower(), '-rea' if av else ''), base='%s-SBMT%s' % (pl, '-REA' if av else ('-REH' if pl in REH_ONLY else '-REH-REA')),
             title='%s (%s) → Marte · %s, volta' % (hr['dn'], pl, 'REA' if av else ('REH' if pl in REH_ONLY else 'REH + REA')))
for R in NEW:
    R.update(place=R['d'] if R['o'] == 'SBMT' else R['o'], title=R.get('title', ''))
out = []
for R in ROUTES + RET + NEW:
    d = R['d']; place = R['place']; mode = R['mode']
    heli = next((r for r in HELI if r['o'] == 'SBMT' and r['d'] == place and r['id'] == 'sbmt-' + place.lower()), None)
    hp = heli['D']['pts'][-1] if heli else None
    pts = []
    for nm in R['seq']:
        if hp and nm == place: lat, lon, ref = hp['lat'], hp['lon'], (hp.get('coord') or '').split('(')[-1].rstrip(')') or 'ROTAER, ARP'
        elif nm in PT: lat, lon, ref = PT[nm]
        else: lat, lon, ref = HP[nm]
        pts.append(dict(name=nm, lat=lat, lon=lon, coord='%s (%s)' % (fmtc(lat, lon), ref)))
    legs = []; cum = 0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        nmi, rv, rm = leg((a['lat'], a['lon']), (b['lat'], b['lon']))
        key = a['name'] + '>' + b['name']
        if mode == 'heli' and 'H:' + key in L: info = dict(L['H:' + key])
        elif key in L: info = dict(L[key])
        elif key in FROM_HELI and R in NEW: info = dict(FROM_HELI[key])
        else:
            x = DEST[b['name']]
            info = dict(via='DCT', alt=dct_alt(rm, x.get('alt', '')), freq=x['freq'], note=x['note'])
        if info.get('alt', '').startswith('DCT'): info['alt'] = dct_alt(rm, info['alt'][3:])
        info.update(n=i + 1, a=a['name'], b=b['name'], nm=round(nmi, 1), rv=rv, rm=rm, ete=nmi / SPD * 60)
        legs.append(info)
    for i, p in enumerate(pts):
        p['n'] = i + 1; p['out'] = legs[i] if i < len(legs) else None; p['inn'] = legs[i - 1] if i else None
        p['chg'] = bool(p['out'] and p['inn'] and p['out']['freq'].split(' ')[0:2] != p['inn']['freq'].split(' ')[0:2])
        p['cum'] = round(cum); cum += p['out']['nm'] if p['out'] else 0
    tot = sum(l['nm'] for l in legs); ete = tot / SPD * 60
    # câmeras: do conjunto conhecido, perto da rota (até 10 NM de um ponto) ou do destino (até 60 NM)
    cams = [c for c in pool.values() if min(nmd(c, p) for p in pts) <= 10 or nmd(c, pts[-1]) <= 25 or nmd(c, pts[0]) <= 25]
    thr = [t for ad in (R['o'], d) for t in ALLTHR.get(ad, {}).values()]
    dep = [p['n'] for p in pts if nmd(p, pts[0]) <= 12] or [1, 2]
    D = dict(pts=pts, thr=thr, cams=cams, dep=dep, arr=[len(pts)], dest=d)
    rid = R['rid']; base = R['base']; lab = '%s-%s %s' % (R['o'], d, base.split('-', 2)[2].replace('-', ' + ') if base.count('-') >= 2 else '')
    # GPX
    g = ['<?xml version="1.0" encoding="UTF-8"?>', '<gpx version="1.1" creator="Briefing de Rotas SP" xmlns="http://www.topografix.com/GPX/1/1">',
         '<metadata><name>%s</name><desc>%s Conferir NOTAM e publicações vigentes.</desc></metadata>' % (esc(lab), esc(R['sub'])), '<rte>', '<name>%s</name>' % esc(lab)]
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
    f += ['</waypoint-table>', '<route><route-name>%s</route-name><flight-plan-index>1</flight-plan-index>' % esc(lab)]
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
            'As frequências de APP fora da TMA-SP não aparecem nas páginas do ROTAER; confira na ERC antes do voo.']
    if mode == 'aviao' and 'SBMT' in (R['o'], d): conf.append('Com a pista 12 em uso em Marte a %s muda de portão (veja a nota da %s perna).' % (('saída', 'primeira') if R['o'] == 'SBMT' else ('entrada', 'penúltima')))
    conf += R.get('conf', [])
    if d == 'SBRP': conf.append('Na REA ECHO a AIC desenha uma seta só para o sentido norte de MORATO até DOM PEDRO e outra de TRAVÉS AMPARO até LINDÓIA; usei a mesma faixa em cada trecho.')
    if d in ('SBBU', 'SBDN'): conf.append('PORTO FELIZ → CERQUILHO não tem altitude rotulada no sentido oeste; usei o teto de 5000 ft da área não controlada.')
    if d == 'SDUB': conf.append('Pista de Ubatuba curta (940 m) e com THR 09 deslocada: confira o desempenho da sua aeronave e o ROTAER.')
    body = ('<table class="stack"><thead><tr><th>#</th><th>Perna</th><th>Altitude</th><th>RM</th><th>Dist.</th><th>Tempo</th><th>Frequência e notas</th></tr></thead><tbody>' + ''.join(rows) +
            '</tbody></table><h2>Pontos a confirmar</h2><ul>' + ''.join('<li>%s</li>' % esc(c) for c in conf) + '</ul>'
            '<footer>Fontes: AIC N 29/26 (REA, portões, posições e altitudes, Anexos A e C) e ROTAER no AISWEB (frequências e pistas do destino, como nas rotas de helicóptero). '
            'Rumo magnético calculado com a declinação do modelo WMM2025 para 2027. Tempos a %d kt sem vento. Este material é preparação: não substitui a consulta às publicações vigentes, NOTAM e o plano de voo.</footer>' % SPD)
    title = R['title']
    kpi = [dict(v='%s NM' % ('%.1f' % tot).replace('.', ','), l='distância total'), dict(v='%d min' % round(ete), l='a %d kt sem vento' % SPD), dict(v=str(len(legs)), l='pernas')]
    on = R['o']; dn = d
    kml = ['<?xml version="1.0" encoding="UTF-8"?>', '<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>%s</name>' % esc(lab),
           '<Style id="r"><LineStyle><color>ff00d4ff</color><width>4</width></LineStyle></Style>',
           '<Placemark><name>Rota</name><styleUrl>#r</styleUrl><LineString><tessellate>1</tessellate><coordinates>' + ' '.join('%.6f,%.6f,0' % (q['lon'], q['lat']) for q in pts) + '</coordinates></LineString></Placemark>']
    for q in pts:
        o = q['out']; dsc = '%s | RM %03d | %s NM | %s | %s' % (o['alt'], o['rm'], o['nm'], o['freq'], o.get('note') or '') if o else 'Destino'
        kml.append('<Placemark><name>%d. %s</name><description>%s</description><Point><coordinates>%.6f,%.6f,0</coordinates></Point></Placemark>' % (q['n'], esc(q['name']), esc(dsc), q['lon'], q['lat']))
    kml.append('</Document></kml>')
    open('files/%s.kml' % base, 'w', encoding='utf-8').write('\n'.join(kml) + '\n')
    out.append(dict(id=rid, o=R['o'], on=on, d=d, dn=dn, kinds=R['kinds'], var=R['var'], title=title, sub=R['sub'], kpi=kpi, dated=None,
                    files=dict(gpx='files/%s.gpx' % base, kml='files/%s.kml' % base, fpl='files/%s.fpl' % base), D=D, body=body))
    print(rid, round(tot, 1), 'NM', len(pts), 'pts', len(cams), 'cams', [l['rm'] for l in legs])
json.dump(out, open('data/aviao.json', 'w', encoding='utf-8'), ensure_ascii=False)
