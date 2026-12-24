// Mínimos usados nas cores do METAR (conferidos em 20/12/2026 nas cartas do AISWEB).
// vfr: teto e visibilidade do mínimo VFR. ifr: o mínimo direto (straight-in) da carta IAC indicada:
// teto = altura sobre a cabeceira (OCH) e visibilidade da carta (sem ALS, ou com ALS no ILS).
// heli: mínimo VFR que vale só nas rotas de helicóptero. iac: há procedimento IFR, mas o mínimo não entra na conta. SBMT relido em 24/12/2026.
// Onde a carta não traz mínimo VFR, vale o padrão da ICA 100-12 (1500 ft e 5 km).
(function(){
const P='ICA 100-12 (padrão)';
const v=(c,vis,src)=>({c:c,v:vis,src:src||P});
const i=(c,vis,src)=>({c:c,v:vis,src:src});
window.MINIMA={
SBMT:{vfr:v(1500,5000,'ROTAER, pouso e circuito nas pistas 12/30'),
 heli:v(700,5000,'só helicóptero: VAC SBMT item 3.2, AMDT 2613A1; visibilidade 5 km do ROTAER'),ifr:null,
 iac:'A IAC RNP A RWY 12 (AMDT 2613A1) fica fora de uso até 27/12/2026 às 23h59 (NOTAM F7278/26); o mínimo dela não entra nesta conta, veja a carta'},
SBSP:{vfr:v(1500,5000),ifr:i(200,800,'IAC ILS V RWY 35L, AMDT 2608A1 (visibilidade lida de forma incompleta: conferir na carta)')},
SBGR:{vfr:v(1500,5000),ifr:i(200,800,'IAC ILS R RWY 10R, AMDT 2504A1, com ALS')},
SBKP:{vfr:v(1500,5000),ifr:i(200,800,'IAC ILS Z RWY 15, AMDT 2510A1, com ALS')},
SBJD:{vfr:v(1500,5000),ifr:i(550,1600,'IAC RNP Z RWY 18, AMDT 2508A1')},
SBJH:{vfr:v(1500,5000),ifr:i(382,1800,'IAC RNP X RWY 12, LNAV/VNAV, AMDT 2512A1')},
SDCO:{vfr:v(1500,5000),ifr:i(1000,5000,'IAC RNP Z RWY 01, AMDT 2609A1')},
SBSJ:{vfr:v(1500,5000),ifr:i(200,800,'IAC ILS T RWY 16, AMDT 2611A1, com ALS')},
SBTA:{vfr:v(1500,5000),ifr:null,note:'O ROTAER libera IFR só para aeronaves da Aviação do Exército.'},
SBST:{vfr:v(1500,5000),ifr:i(470,1600,'IAC RNP Z RWY 35, AMDT 2607A1'),note:'Base Aérea: aeronave civil só com autorização do comandante da BAST.'},
SBBU:{vfr:v(1500,5000),ifr:i(310,1600,'IAC RNP Z RWY 14, LNAV/VNAV, AMDT 2606A1')},
SBAE:{vfr:v(1500,5000),ifr:i(294,1400,'IAC RNP RWY 17, LNAV/VNAV, AMDT 2606A1')},
SBAU:{vfr:v(1500,5000),ifr:i(310,1400,'IAC RNP RWY 23, LNAV/VNAV, AMDT 2608A1')},
SBRP:{vfr:v(1500,5000),ifr:i(469,2200,'IAC RNP RWY 36, LNAV/VNAV, AMDT 2608A1')},
SBSR:{vfr:v(1500,5000),ifr:i(310,1300,'IAC RNP RWY 07, LNAV/VNAV, com o mínimo alterado pelo NOTAM PERM F7245/26')},
SBDN:{vfr:v(1500,5000),ifr:i(283,1400,'IAC NAV APV RWY 12, AMDT 2412A1')},
SBAQ:{vfr:v(1500,5000),ifr:i(466,2200,'IAC RNP RWY 17, LNAV/VNAV, AMDT 2605A1')},
SBML:{vfr:v(1500,5000),ifr:i(545,2500,'IAC RNP RWY 03, LNAV/VNAV, AMDT 2606A1')}
};})();
