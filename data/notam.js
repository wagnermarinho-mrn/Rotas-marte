// NOTAM permanentes (PERM) dos aeródromos das rotas, conferidos no AISWEB em 20/12/2026 por volta das 10h40 UTC.
// Só os PERM ficam aqui; os temporários mudam todo dia e devem ser vistos no AISWEB antes do voo.
window.NOTAM={checked:'20/12/2026 10h40 UTC',ads:{
SBBU:[
 {n:'F5449/26',d:'29/10/2026',t:'Área SBD 895 (planadores de Bauru) desativada.'}],
SBSR:[
 {n:'F7245/26',d:'30/11/2026',t:'IAC RNP RWY 07 com mínimos novos: LNAV/VNAV DA 2094 ft (310 ft) e LNAV MDA 2180 ft (400 ft).'},
 {n:'F6733/26',d:'11/11/2026',t:'IAC RNP RWY 25 com LNAV/VNAV DA 2075 ft (340 ft).'}]
},avisos:[
 // F7476/26 e F7612/26 relidos no AISWEB em 24/12/2026. Some sozinho depois de "ate".
 {ad:'SBMT',de:'2026-12-28T09:00:00Z',ate:'2027-03-28T09:59:59Z',h0:9,
  tit:'Marte fechado para VFR das 06:00 às 06:59 (hora de Brasília), todos os dias, de 28/12/2026 a 28/03/2027.',
  p:['A CTR Marte fica ativa nesse horário, do solo a 4100 ft. Voo VFR proibido, portões visuais de Marte suspensos, e pouso e decolagem proibidos também nos helipontos dentro da CTR (NOTAM F7476/26). O aeródromo fica coordenado, inclusive para helicóptero: só com slot e plano de voo enviado pelo menos 4h30 antes (NOTAM F7612/26).',
     'Exceções do F7476/26, sempre com autorização e coordenação prévia com o APP São Paulo e a TWR Marte: segurança pública, defesa civil, SAR/SVH, TROV, TREN e militares em missão; e aeronave com slot IFR para Marte, nos casos que o NOTAM lista. O F7612/26 não repete essas exceções: confirme com a TWR Marte.'],
  chk:'24/12/2026'}],skip:['SBMT'],none:['SBAU','SBRP','SBDN','SDCO','SDPM','SDPW','SDUB','SDYH','SDZB','SJCI','SJDO','SJRX']};
