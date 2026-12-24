{
const R = window.ROUTES || [], CAMS = window.CAMS || {}, ST = window.STATIONS || [];
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fm = m => { if (m > 0 && m < 0.5) return 'menos de 1 min'; m = Math.round(m); return m < 60 ? m + ' min' : Math.floor(m / 60) + ' h ' + String(m % 60).padStart(2, '0') + ' min'; };
const nm1 = x => String(Math.round(x * 10) / 10).replace('.', ',');
const rad = d => d * Math.PI / 180;
const dist = (a, b) => { const la1 = rad(a.lat), la2 = rad(b.lat), dl = rad(b.lon - a.lon), dp = la2 - la1; const h = Math.sin(dp / 2) ** 2 + Math.cos(la1) * Math.cos(la2) * Math.sin(dl / 2) ** 2; return 2 * 3440.065 * Math.asin(Math.sqrt(h)); };

// marca as células das tabelas para o modo celular
new MutationObserver(() => { for (const c of document.querySelectorAll('.stack td:not([data-l])')) { let i = 0, p = c; while (p = p.previousElementSibling) i += p.colSpan; c.dataset.l = c.closest('table').rows[0].cells[i]?.textContent || ''; } }).observe(document, { childList: true, subtree: true });

let cur = null, kind = 'heli', sel = 1, spd = 110, view = 'all';
const byPair = (o, d) => R.filter(r => r.o === o && r.d === d);

// ---------- seletores ----------
const origins = [...new Map(R.map(r => [r.o, r.on])).entries()];
$('selO').innerHTML = origins.map(([c, n]) => `<option value="${esc(c)}">${esc(n)}</option>`).join('');
function fillDest(o, keep) {
  const seen = new Map();
  R.filter(r => r.o === o).forEach(r => { if (!seen.has(r.d)) seen.set(r.d, r.d + ' – ' + r.dn); });
  $('selD').innerHTML = [...seen.entries()].map(([c, n]) => `<option value="${esc(c)}">${esc(n)}</option>`).join('');
  if (keep && seen.has(keep)) $('selD').value = keep;
}
function pick(o, d, k, id) {
  const all = byPair(o, d);
  const hasH = all.some(r => r.kinds.includes('heli')), hasA = all.some(r => r.kinds.includes('aviao')), hasD = all.some(r => r.kinds.includes('dct'));
  if (k === 'aviao' && !hasA) k = 'heli';
  if (k === 'heli' && !hasH) k = hasA ? 'aviao' : 'dct';
  if (k === 'dct' && !hasD) k = hasH ? 'heli' : 'aviao';
  kind = k;
  $('kHeli').disabled = !hasH; $('kAviao').disabled = !hasA;
  $('kHeli').setAttribute('aria-pressed', k === 'heli'); $('kAviao').setAttribute('aria-pressed', k === 'aviao');
  const msg = $('kmsg');
  if (hasD && !hasH && !hasA) { msg.hidden = false; msg.textContent = 'Não há REH nem REA neste trecho: a rota é direta (DCT).'; }
  else if (!hasA) { msg.hidden = false; msg.textContent = /heliponto|Palácio/i.test(all[0].dn + ' ' + all[0].on) ? 'Heliponto: só pela opção de REH.' : 'Este trecho ainda não tem rota só pelas REA. Só aparecem as rotas já traçadas.'; }
  else if (!hasH) { msg.hidden = false; msg.textContent = 'Este trecho só tem rota pelas REA.'; }
  else msg.hidden = true;
  const list = all.filter(r => r.kinds.includes(k));
  const r = list.find(x => x.id === id) || list[0];
  $('vars').innerHTML = list.length > 1 ? list.map(x => `<button type="button" data-id="${esc(x.id)}" aria-pressed="${x === r}">${esc(x.var)}</button>`).join('') : '';
  if (r !== cur) { if (cur) { if (map) map.closePopup(); resetWindy(); } render(r); }
  const h = '#' + r.id;
  if (location.hash !== h && location.hash !== '#litoral' && location.hash !== '#ia') history.replaceState(null, '', h);
}
$('selO').addEventListener('change', () => { fillDest($('selO').value); pick($('selO').value, $('selD').value, kind); });
$('selD').addEventListener('change', () => pick($('selO').value, $('selD').value, kind));
$('kHeli').addEventListener('click', () => pick($('selO').value, $('selD').value, 'heli'));
$('kAviao').addEventListener('click', () => pick($('selO').value, $('selD').value, 'aviao'));
$('vars').addEventListener('click', e => { const b = e.target.closest('button'); if (b) pick($('selO').value, $('selD').value, kind, b.dataset.id); });
function fromHash() {
  let h = location.hash.slice(1), k = null;
  if (h === 'litoral' || (h === 'ia' && iaOn)) { showTab(h); if (cur) return; h = ''; } else showTab('rotas');
  const m = h.match(/^(.*)-(aviao|heli)$/); if (m && R.some(r => r.id === m[1])) { h = m[1]; k = m[2]; }
  let r = R.find(x => x.id === h);
  if (!r) { if (cur) return; r = R[0]; }
  $('selO').value = r.o; fillDest(r.o, r.d);
  pick(r.o, r.d, k || r.kinds[0], r.id);
}
addEventListener('hashchange', fromHash);
// os atalhos de seção só rolam a página: não mexem na rota escolhida
document.querySelectorAll('nav.jump a').forEach(a => a.addEventListener('click', e => { e.preventDefault(); const t = document.querySelector(a.getAttribute('href')); if (t) t.scrollIntoView({ behavior: 'smooth', block: 'start' }); }));
function showTab(t) {
  const lit = t !== 'rotas';
  $('main').hidden = lit; $('litoral').hidden = t !== 'litoral'; $('ia').hidden = t !== 'ia'; $('pick').hidden = lit; $('vars').hidden = lit; $('kmsg').hidden = lit || !$('kmsg').textContent;
  $('lead').textContent = t === 'ia' ? 'Área de testes: planejar uma rota nova com o Claude e abrir um GPX no mapa.' : LEAD;
  document.querySelectorAll('.tabs a').forEach(a => a.setAttribute('aria-current', (a.dataset.t === t) ? 'page' : 'false'));
  if (t === 'rotas' && cur && cur.file) { $('pick').hidden = true; $('vars').hidden = true; $('kmsg').hidden = true; }
  if (t === 'litoral') renderLitoral();
  if (t === 'ia') iaShow();
}
const LEAD = $('lead').textContent;
document.querySelectorAll('.tabs a').forEach(a => a.addEventListener('click', e => {
  e.preventDefault();
  if (a.dataset.t !== 'rotas') { history.replaceState(null, '', '#' + a.dataset.t); showTab(a.dataset.t); }
  else { if (cur && cur.file) cur = null; history.replaceState(null, '', cur ? '#' + cur.id : location.pathname); showTab('rotas'); if (!cur) fromHash(); else if (map) setTimeout(() => { map.invalidateSize(); setView(view); }, 50); }
  window.scrollTo(0, 0);
}));

// ---------- mapa ----------
let map = null, rl = null, mk = [], camLayer = null;
function initMap() {
  if (!window.L) { $('lmap').innerHTML = '<p style="padding:16px;color:#fff">O mapa precisa de internet.</p>'; return; }
  const E = 'https://server.arcgisonline.com/ArcGIS/rest/services/';
  const sat = L.tileLayer(E + 'World_Imagery/MapServer/tile/{z}/{y}/{x}', { maxZoom: 19, maxNativeZoom: 18, attribution: 'Imagens: Esri, Vantor, Earthstar Geographics e comunidade GIS' });
  const nomes = L.layerGroup([L.tileLayer(E + 'Reference/World_Transportation/MapServer/tile/{z}/{y}/{x}', { maxZoom: 19, maxNativeZoom: 18 }), L.tileLayer(E + 'Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}', { maxZoom: 19, maxNativeZoom: 18 })]);
  const ruas = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '© colaboradores do OpenStreetMap' });
  map = L.map('lmap', { layers: [sat, nomes], zoomControl: true, scrollWheelZoom: false });
  map.on('click', () => map.scrollWheelZoom.enable()); map.on('mouseout', () => map.scrollWheelZoom.disable());
  const ctl = L.control.layers({ 'Satélite': sat, 'Ruas': ruas }, { 'Nomes e estradas': nomes }, { collapsed: true }).addTo(map);
  L.control.scale({ metric: true, imperial: false }).addTo(map);
  rl = L.layerGroup().addTo(map);
  fetch('https://api.rainviewer.com/public/weather-maps.json').then(r => r.json()).then(j => {
    const f = j.radar && j.radar.past && j.radar.past[j.radar.past.length - 1]; if (!f) return;
    const t = new Date(f.time * 1000).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
    const rd = L.tileLayer(j.host + f.path + '/256/{z}/{x}/{y}/2/1_1.png', { maxNativeZoom: 7, maxZoom: 19, opacity: .65, attribution: 'Radar: RainViewer' });
    ctl.addOverlay(rd, 'Radar de chuva (' + t + ')');
  }).catch(() => {});
}
function drawRoute(r) {
  if (!map) return;
  rl.clearLayers(); mk = [];
  const P = r.D.pts;
  L.polyline(P.map(p => [p.lat, p.lon]), { color: '#ffd400', weight: 4, opacity: .95 }).addTo(rl);
  P.forEach(p => {
    const o = p.out;
    const ic = L.divIcon({ className: '', html: `<div class="lp${p.chg ? ' c' : ''}">${p.n}</div>`, iconSize: [28, 28], iconAnchor: [14, 14] });
    const h = `<b>${p.n}. ${esc(p.name)}</b><br>` + (o ? `Altitude ${esc(o.alt)}<br>RM ${String(o.rm).padStart(3, '0')}° · ${nm1(o.nm)} NM · ${fm(o.nm / spd * 60)} até ${esc(o.b)}<br>${p.chg ? '<b>Troque de frequência:</b> ' : ''}${esc(o.freq)}${o.note ? '<br>' + esc(o.note) : ''}` : 'Destino. Frequências e cabeceiras em Pernas e detalhes.');
    const k = L.marker([p.lat, p.lon], { icon: ic, title: p.name }).addTo(rl).bindPopup(h, { maxWidth: 270 });
    k.on('click', () => show(p.n, false));
    mk.push(k);
  });
  r.D.cams.forEach(c => L.circleMarker([c.lat, c.lon], { radius: 8, color: '#fff', weight: 2, fillColor: '#1f8a5b', fillOpacity: 1 }).addTo(rl)
    .bindPopup(`<b>Câmera</b><br>${esc(c.name)}<br><a href="${esc(c.url)}" target="_blank" rel="noopener">Abrir ao vivo</a>`));
  r.D.thr.forEach(t => L.circleMarker([t.lat, t.lon], { radius: 5, color: '#fff', weight: 1, fillColor: '#e0115f', fillOpacity: 1 }).addTo(rl).bindTooltip(`${esc(t.ad)} ${esc(t.name)}${t.note ? ' (' + esc(t.note) + ')' : ''}`));
  setView('all');
}
function fit(a, mz = 14) {
  if (!map || !a.length) return;
  map.invalidateSize();
  map.fitBounds(L.latLngBounds(a.map(p => [p.lat, p.lon])), { padding: [30, 30], maxZoom: mz, animate: false });
}
function setView(v) {
  view = v; const D = cur.D, P = D.pts;
  document.querySelectorAll('#sMap .views button').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === v));
  const firstAd = D.thr.length ? D.thr[0].ad : null;
  const A = P[0], B = P[P.length - 1];
  const near = (q, n) => { const x = P.filter(p => dist(p, q) <= 4); return x.length >= 2 ? x : n; };
  if (v === 'dep') fit(near(A, P.slice(0, 2)).concat(D.thr.filter(t => t.ad === cur.o)), 15);
  else if (v === 'arr') fit(near(B, P.slice(-2)).concat(D.thr.filter(t => t.ad === cur.d)), 15);
  else fit(P, 13);
}
document.querySelectorAll('#sMap .views button').forEach(b => b.addEventListener('click', () => setView(b.dataset.v)));

// ---------- cartão do ponto ----------
function show(n, fly = true) {
  const P = cur.D.pts; n = Math.max(1, Math.min(P.length, n)); sel = n;
  const p = P[n - 1], o = p.out, i = p.inn, last = n === P.length;
  let cum = 0; for (let j = 0; j < n - 1; j++) cum += P[j].out.nm / spd * 60;
  let h = `<h3>${p.n}. ${esc(p.name)}</h3><p class="k">${esc(p.coord)}${n > 1 ? ` · ${fm(cum)} desde a partida` : ' · partida'}</p>`;
  if (o) h += `<div class="figs"><div class="fig"><small>Próximo ponto</small><strong>${esc(o.b)}</strong></div><div class="fig"><small>Altitude</small><strong>${esc(o.alt)}</strong></div><div class="fig"><small>RM · distância · tempo</small><strong>${String(o.rm).padStart(3, '0')}° · ${nm1(o.nm)} NM · ${fm(o.nm / spd * 60)}</strong></div></div>
   <div class="fq${p.chg || n === 1 ? ' c' : ''}">${p.chg ? '<b>Troque de frequência aqui.</b> ' : ''}${esc(o.freq)}</div><p class="k">${esc(o.via)}</p>${o.note ? `<p>${esc(o.note)}</p>` : ''}`;
  else h += `<p><b>Destino.</b> Chegando de ${esc(i ? i.a : '')}. Frequências, pista e cabeceiras em Pernas e detalhes.</p>`;
  h += `<div class="nav"><button type="button" id="cPrev" ${n > 1 ? '' : 'disabled'}>‹ Anterior</button><button type="button" id="cNext" ${last ? 'disabled' : ''}>Próximo ›</button></div>`;
  $('card').innerHTML = h;
  $('cPrev').onclick = () => show(sel - 1); $('cNext').onclick = () => show(sel + 1);
  $('sPrev').disabled = n <= 1; $('sNext').disabled = last;
  $('pos').textContent = `Ponto ${n} de ${P.length}`;
  for (const li of $('pts').children) li.setAttribute('aria-current', li.dataset.n == n);
  mk.forEach((m, j) => { const el = m.getElement && m.getElement(); if (el && el.firstChild) el.firstChild.classList.toggle('on', j === n - 1); });
  if (fly && map) { map.flyTo([p.lat, p.lon], Math.max(map.getZoom(), 13), { duration: .8 }); mk[n - 1] && mk[n - 1].openPopup(); }
}
$('sPrev').onclick = () => show(sel - 1); $('sNext').onclick = () => show(sel + 1);
$('pts').addEventListener('click', e => { const li = e.target.closest('li'); if (li) { show(+li.dataset.n); $('mapbox').scrollIntoView({ block: 'nearest', behavior: 'smooth' }); } });
$('pts').addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { const li = e.target.closest('li'); if (li) { e.preventDefault(); show(+li.dataset.n); } } });
$('mapbox').addEventListener('keydown', e => { if (e.key === 'ArrowLeft') { e.preventDefault(); show(sel - 1); } if (e.key === 'ArrowRight') { e.preventDefault(); show(sel + 1); } });

// ---------- câmeras (só links, no fim da página) ----------
function renderCams(r) {
  const P = r.D.pts, A = P[0], B = P[P.length - 1];
  const g = { o: [], t: [], d: [] };
  let T = 0; for (let i = 1; i < P.length; i++) T += dist(P[i - 1], P[i]);
  const ro = Math.min(12, T * 0.35), rd = Math.min(15, T * 0.35);
  r.D.cams.forEach(c => { const da = dist(c, A), db = dist(c, B); (da <= ro && da <= db ? g.o : db <= rd ? g.d : g.t).push(c); });
  const along = c => { let best = 0, bd = 1e9; P.forEach((p, j) => { const d = dist(c, p); if (d < bd) { bd = d; best = j; } }); return best; };
  g.t.sort((a, b) => along(a) - along(b));
  const names = { o: 'Origem: ' + P[0].name, t: 'Trajeto', d: 'Destino: ' + r.d };
  const li = c => `<li><a href="${esc(c.url)}" target="_blank" rel="noopener"><b>${esc(c.name)}</b><span class="dd">${nm1(dist(c, B))} NM de ${esc(r.d)}</span><span>${esc(c.note || '')}</span></a></li>`;
  $('cams').innerHTML = ['o', 't', 'd'].map(k => `<div class="camgrp"><h3>${esc(names[k])}</h3>${g[k].length ? `<ul class="camlist">${g[k].map(li).join('')}</ul>` : '<p class="nt">Nenhuma câmera pública encontrada neste trecho.</p>'}</div>`).join('');
}

// ---------- METAR e TAF ----------
const MIN = window.MINIMA || {};
// só a parte observada: sem tendência (TEMPO, BECMG) nem RMK. null = o METAR não traz o dado
function parseWx(raw) {
  const t = ' ' + String(raw || '').split(/\s(?:TEMPO|BECMG|NOSIG|RMK)\b/)[0].replace(/=/g, ' ') + ' ';
  const al = [];
  if (/\s(?:\+|-|VC)?TS[A-Z]*\s/.test(t)) al.push('trovoada');
  if (/\s[+-]?(?:SQ|FC)\s/.test(t)) al.push('tempestade ou funil');
  if (/(?:\d{3}|\/{3})CB\s/.test(t)) al.push('CB');
  const g = t.match(/\d{2,3}G(\d{2,3})KT/); if (g && +g[1] >= 25) al.push('rajada de ' + +g[1] + ' kt');
  if (/\sNIL\s/.test(t)) return { vis: null, ceil: null, al };
  if (/\sCAVOK\s/.test(t)) return { vis: 9999, ceil: 99999, al };
  const v = t.match(/\s(\d{4})(?:NDV)?\s/), vis = v ? +v[1] : null;
  let ceil = 99999, m; const re = /\s(?:BKN|OVC|VV)(\d{3})/g; while ((m = re.exec(t))) ceil = Math.min(ceil, +m[1] * 100);
  // nuvem sem altura (OVC///, //////) ou nenhum grupo de nuvem: teto desconhecido, a não ser que outro grupo já dê um teto
  if (ceil === 99999 && (/\s(?:BKN|OVC|VV|\/{3})\/{3}/.test(t) || !/\s(?:FEW|SCT)\d{3}|\s(?:NSC|NCD|SKC|CLR)\s/.test(t))) ceil = null;
  return { vis, ceil, al };
}
// rota de helicóptero do site (REH)? num GPX aberto não dá para saber: vale o mínimo maior
const isHeli = () => kind === 'heli' && !!cur && !cur.file;
const OLD_WX = 90; // minutos: acima disso o METAR não ganha cor
// verde: dentro do mínimo VFR; amarelo: abaixo do VFR mas acima do mínimo IFR; vermelho: abaixo do mínimo IFR (ou do VFR, onde não há IFR);
// laranja: dentro do VFR, mas com trovoada, CB ou rajada forte; cinza: METAR velho ou sem o dado
function wxState(id, raw, age) {
  const base = MIN[id] || { vfr: { c: 1500, v: 5000, src: 'ICA 100-12 (padrão)' }, ifr: null };
  const m = base.heli && isHeli() ? Object.assign({}, base, { vfr: base.heli }) : base;
  const { vis, ceil, al } = parseWx(raw), more = al.length ? ' · ' + al.join(', ') : '';
  if (age == null || age > OLD_WX) return { cls: 'nd', txt: age == null ? 'Sem hora: não usar' : 'METAR velho: não usar', m };
  const below = x => (ceil != null && ceil < x.c) || (vis != null && vis < x.v), full = vis != null && ceil != null;
  if (!below(m.vfr)) {
    if (!full) return { cls: 'nd', txt: (vis == null && ceil == null ? 'Sem dados de teto e visibilidade' : vis == null ? 'Sem dado de visibilidade' : 'Sem dado de teto') + more, m };
    return al.length ? { cls: 'al', txt: 'Atenção' + more, m } : { cls: 'ok', txt: 'VFR', m };
  }
  if (m.ifr && !below(m.ifr)) return full ? { cls: 'ifr', txt: 'Só IFR' + more, m } : { cls: 'nd', txt: 'Abaixo do VFR; dados incompletos' + more, m };
  return { cls: 'closed', txt: (m.ifr ? 'Fechado (abaixo do mínimo IFR)' : m.iac ? 'Abaixo do mínimo VFR' : 'Fechado (abaixo do mínimo VFR; sem procedimento IFR)') + more, m };
}
const minTxt = m => `Mínimo VFR: teto ${m.vfr.c} ft e visibilidade ${m.vfr.v >= 1000 ? (m.vfr.v / 1000).toString().replace('.', ',') + ' km' : m.vfr.v + ' m'} (${m.vfr.src})` +
  (m.ifr ? `. Mínimo IFR usado: ${m.ifr.c} ft e ${m.ifr.v} m (${m.ifr.src}, categoria A)` : m.iac ? '. ' + m.iac : '. Sem procedimento IFR para uso civil') + (m.note ? '. ' + m.note : '');
// fim da validade do TAF (DDHH/DDHH); o mês sai da data mais próxima da emissão ou de agora
function tafEnd(b) {
  const x = String(b.rawTAF || '').match(/\s\d{4}\/(\d{2})(\d{2})\s/); if (!x) return null;
  const ref = b.issue ? new Date(b.issue * 1000) : new Date();
  return [-1, 0, 1].map(k => Date.UTC(ref.getUTCFullYear(), ref.getUTCMonth() + k, +x[1], +x[2])).sort((p, q) => Math.abs(p - ref) - Math.abs(q - ref))[0];
}
const dmhm = d => (d.toDateString() === new Date().toDateString() ? '' : d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' }) + ' às ') + hm(d);
let wxIds = [];
function stationsFor(r) {
  const P = r.D.pts, ids = [];
  const add = id => { if (!ids.includes(id)) ids.push(id); };
  const near = s => P.reduce((m, p, j) => { const d = dist({ lat: s[2], lon: s[3] }, p); return d < m.d ? { d, j } : m; }, { d: 1e9, j: 0 });
  const cand = ST.map(s => ({ s, ...near(s) })).filter(x => x.d <= 15).sort((a, b) => a.j - b.j || a.d - b.d);
  cand.forEach(x => add(x.s[0]));
  return ids.slice(0, 8);
}
const stName = id => (ST.find(s => s[0] === id) || [id, ''])[1];
const hm = d => d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
let W = null, live = { metar: {}, taf: {}, at: null, ok: null };
function fetchLive(ids) {
  const ctl = new AbortController(); setTimeout(() => ctl.abort(), 9000);
  const q = encodeURIComponent(ids.join(','));
  return Promise.all([
    fetch(`https://aviationweather.gov/api/data/metar?ids=${q}&format=json&hours=3`, { signal: ctl.signal }).then(r => r.ok ? r.json() : []),
    fetch(`https://aviationweather.gov/api/data/taf?ids=${q}&format=json`, { signal: ctl.signal }).then(r => r.ok ? r.json() : [])
  ]).then(([m, t]) => {
    live = { metar: {}, taf: {}, at: new Date(), ok: true };
    (m || []).forEach(x => { if (!live.metar[x.icaoId] || x.obsTime > live.metar[x.icaoId].obsTime) live.metar[x.icaoId] = { icaoId: x.icaoId, rawOb: x.rawOb, obsTime: x.obsTime, src: 'aviationweather.gov (busca direta)' }; });
    (t || []).forEach(x => { if (!live.taf[x.icaoId]) live.taf[x.icaoId] = { icaoId: x.icaoId, rawTAF: x.rawTAF, src: 'aviationweather.gov (busca direta)' }; });
  }).catch(() => { live.ok = false; live.at = new Date(); });
}
const WX_URL = 'https://raw.githubusercontent.com/wagnermarinho-mrn/Rotas-marte/wx-data/wx.json';
function loadWx(user) {
  if (!wxIds.length) { $('wx').innerHTML = '<p class="nt">Nenhuma estação com METAR perto desta rota.</p>'; return; }
  $('wxWhen').textContent = 'Buscando...'; wxAt = Date.now();
  Promise.all([getW(), fetchLive(wxIds)]).then(() => drawWx(user));
}
// cópia atualizada a cada 10 min no ramo wx-data; a do próprio site fica de reserva
function getW() {
  const get = u => { const c = new AbortController(), t = setTimeout(() => c.abort(), 9000); return fetch(u + '?_=' + Date.now(), { cache: 'no-store', signal: c.signal }).then(r => r.ok ? r.json() : null).catch(() => null).finally(() => clearTimeout(t)); };
  // se a cópia boa já foi lida nesta visita, uma falha não troca por outra mais velha
  return get(WX_URL).then(x => x || W || get('data/wx.json')).then(x => { if (x) W = x; });
}
function drawWx(user) {
  const [M, T] = wxMerge();
  if (!Object.keys(M).length && !Object.keys(T).length) return wxFail();
  $('wx').innerHTML = wxTable(wxIds, M, T);
  const up = W && W.updated ? new Date(W.updated) : null;
  const srcs = [...new Set(Object.values(M).filter(x => wxIds.includes(x.icaoId)).map(x => x.src))];
  $('wxWhen').textContent = (user ? 'Atualizado agora, às ' + new Date().toLocaleTimeString('pt-BR') + '. ' : '') +
    'Fonte: ' + (srcs.join(' e ') || 'REDEMET') + '.' + (up ? ' Cópia do site: ' + dmhm(up) + '.' + (Date.now() - up > 40 * 60000 ? ' Atenção: a cópia não está sendo atualizada.' : '') : '') + (live.ok ? ' Busca direta às ' + hm(live.at) + '.' : live.ok === false ? ' A busca direta não respondeu; mostrando a cópia do site.' : '');
}
function wxMerge() {
  const M = Object.assign({}, (W && W.metar) || {}), T = Object.assign({}, (W && W.taf) || {});
  Object.values(live.metar).forEach(x => { if (!M[x.icaoId] || (x.obsTime || 0) > (M[x.icaoId].obsTime || 0)) M[x.icaoId] = x; });
  Object.values(live.taf).forEach(x => { if (!T[x.icaoId]) T[x.icaoId] = x; });
  return [M, T];
}
function wxTable(ids, M, T) {
  const now = Date.now() / 1000;
  return `<table class="stack wx"><thead><tr><th>Estação</th><th>METAR</th><th>TAF</th></tr></thead><tbody>${ids.map(id => {
    const a = M[id], b = T[id];
    const age = a && a.obsTime ? Math.round((now - a.obsTime) / 60) : null;
    const st = a ? wxState(id, a.rawOb, age) : { cls: 'nd', txt: 'Sem METAR', m: null };
    const te = b ? tafEnd(b) : null, tv = te != null && te < Date.now();
    const old = age != null && age > 60;
    return `<tr class="${st ? 'w-' + st.cls : ''}"><td><b>${esc(id)}</b><span class="via">${esc(stName(id))}</span></td><td>${a ? `<code>${esc(a.rawOb)}</code><span class="via">${st ? `<span class="fc ${st.cls}">${esc(st.txt)}</span> ` : ''}${age != null ? `<span class="${old ? 'stale' : ''}">${old ? 'Atenção: METAR com ' + fm(age) + ' de idade' : 'observado há ' + fm(age)}</span>` : ''}${a.src ? ` <span class="src">${esc(a.src)}</span>` : ''}</span><span class="mins">${st ? esc(minTxt(st.m)) : ''}</span>` : `<span class="fc nd">${esc(st.txt)}</span> <span class="nt">nenhum METAR recebido</span>`}</td><td>${b ? `${tv ? `<span class="stale">TAF vencido desde ${esc(dmhm(new Date(te)))}</span> ` : ''}<code>${esc(b.rawTAF)}</code>${b.src ? `<span class="via"><span class="src">${esc(b.src)}</span></span>` : ''}` : '<span class="nt">sem TAF</span>'}</td></tr>`;
  }).join('')}</tbody></table><p class="nt"><b>Verde:</b> dentro do mínimo VFR. <b>Laranja:</b> teto e visibilidade dentro do VFR, mas com trovoada, CB ou rajada de 25 kt ou mais. <b>Amarelo:</b> só IFR. <b>Vermelho:</b> abaixo do mínimo IFR, ou abaixo do VFR onde o site não tem mínimo IFR. <b>Cinza:</b> METAR com mais de 1 h 30 min ou sem o dado; não use a cor. A conta usa o teto (BKN, OVC ou VV mais baixo) e a visibilidade observados, sem a tendência (TEMPO, BECMG), comparados com os mínimos mostrados em cada linha, tirados do AISWEB em 20/12/2026 (Marte em 24/12/2026). Confira a carta em vigor antes do voo; a cor não substitui a análise do piloto. <a href="https://redemet.decea.mil.br/" target="_blank" rel="noopener">Abrir a REDEMET</a></p>`;
}
function wxFail() {
  $('wxWhen').textContent = 'Não consegui buscar METAR e TAF agora.';
  $('wx').innerHTML = `<p>Abra direto nas fontes oficiais: <a href="https://redemet.decea.mil.br/" target="_blank" rel="noopener">REDEMET</a> ou <a href="https://aviationweather.gov/data/metar/?ids=${esc(wxIds.join(','))}&taf=on" target="_blank" rel="noopener">aviationweather.gov (${esc(wxIds.join(', '))})</a>.</p>`;
}
$('wxRef').addEventListener('click', () => loadWx(true));
let wxAt = 0;
const wxSeen = () => document.visibilityState === 'visible' && !$('main').hidden && wxIds.length;
setInterval(() => { if (wxSeen()) loadWx(); }, 10 * 60000);
// a idade anda a cada minuto; ao voltar para a página, corrige na hora e busca de novo
setInterval(() => { if (wxSeen() && W) drawWx(); }, 60000);
document.addEventListener('visibilitychange', () => { if (!wxSeen()) return; if (W) drawWx(); if (Date.now() - wxAt > 2 * 60000) loadWx(); });

// nascer e pôr do sol (NOAA simplificado), hora de Brasília (UTC-3)
function sunTimes(lat, lon, d) {
  const n = Math.floor((Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) - Date.UTC(d.getFullYear(), 0, 0)) / 864e5);
  const g = 2 * Math.PI / 365 * (n - 1);
  const eq = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const dec = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const ha = Math.acos(Math.cos(rad(90.833)) / (Math.cos(rad(lat)) * Math.cos(dec)) - Math.tan(rad(lat)) * Math.tan(dec)) * 180 / Math.PI;
  const t = m => { m = (m - 180 + 1440) % 1440; return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(Math.round(m % 60)).padStart(2, '0').replace('60', '59'); };
  return [t(720 - 4 * (lon + ha) - eq), t(720 - 4 * (lon - ha) - eq)];
}

// ---------- Windy ----------
const OV = [['wind', 'Vento'], ['gust', 'Rajadas'], ['rain', 'Chuva'], ['radar', 'Radar'], ['satellite', 'Satélite'], ['clouds', 'Nuvens'], ['lclouds', 'Nuvens baixas'], ['cbase', 'Base das nuvens'], ['visibility', 'Visibilidade'], ['thunder', 'Trovoadas']];
let ov = 'wind';
const CAP = { wind: 'Vento em nós, modelo ECMWF.', gust: 'Rajadas em nós, modelo ECMWF.', rain: 'Chuva e trovoada previstas, modelo ECMWF.', radar: 'Radar de chuva observado.', satellite: 'Imagem de satélite observada.', clouds: 'Cobertura de nuvens prevista, modelo ECMWF.', lclouds: 'Nuvens baixas previstas, modelo ECMWF.', cbase: 'Base das nuvens prevista (altura), modelo ECMWF.', visibility: 'Visibilidade prevista, modelo ECMWF.', thunder: 'Trovoadas previstas, modelo ECMWF.' };
function resetWindy() { ov = 'wind'; $('wOv').querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x.dataset.o === ov)); }
$('wOv').innerHTML = OV.map(([k, n]) => `<button type="button" data-o="${k}" aria-pressed="${k === ov}">${n}</button>`).join('');
$('wOv').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; ov = b.dataset.o; $('wOv').querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); windy(); });
function windy() {
  const P = cur.D.pts, A = P[0], B = P[P.length - 1];
  const lat = P.reduce((s, p) => s + p.lat, 0) / P.length, lon = P.reduce((s, p) => s + p.lon, 0) / P.length;
  const len = dist(A, B), z = len < 40 ? 9 : len < 110 ? 8 : 7;
  const u = `https://embed.windy.com/embed.html?type=map&location=coordinates&metricRain=mm&metricTemp=%C2%B0C&metricWind=kt&zoom=${z}&overlay=${ov}&product=ecmwf&level=surface&lat=${lat.toFixed(3)}&lon=${lon.toFixed(3)}&detail=&marker=&calendar=now&pressure=&message=true`;
  $('windy').src = u;
  if ($('wCap')) $('wCap').textContent = CAP[ov] || '';
  $('windyLink').href = `https://www.windy.com/-${ov}?${ov},${lat.toFixed(3)},${lon.toFixed(3)},${z}`;
}

// ---------- NOTAM ----------
// avisos com data de fim (data/notam.js): somem sozinhos quando vencem
function avisosDe(r, now = Date.now()) {
  const has = c => r.o === c || r.d === c || r.D.pts.some(p => new RegExp('\\b' + c + '\\b').test(p.name));
  return ((window.NOTAM || {}).avisos || []).filter(a => now <= Date.parse(a.ate) && has(a.ad))
    .map(a => ({ ...a, agora: now >= Date.parse(a.de) && new Date(now).getUTCHours() === a.h0 }));
}
function renderAvisos(r) {
  const L = avisosDe(r);
  $('avisos').hidden = !L.length;
  $('avisos').innerHTML = L.map(a => `<p>${a.agora ? '<span class="fc closed">Em vigor agora</span> ' : ''}<b>${esc(a.tit)}</b></p>${a.p.map(x => `<p>${esc(x)}</p>`).join('')}<p class="nt">Lido no AISWEB em ${esc(a.chk)}. Confira de novo antes do voo.</p>`).join('');
}
function renderNotam(r) {
  const P = r.D.pts, ads = [];
  const add = (c, n) => { if (c && /^S[A-Z0-9]{3}$/.test(c) && !ads.some(a => a[0] === c)) ads.push([c, n]); };
  add(r.o === 'SIAV' ? 'SIAV' : P[0].name.slice(0, 4), r.on);
  P.forEach(p => { const m = p.name.match(/\b(S[A-Z]{3})\b/); if (m) add(m[1], stName(m[1]) || p.name); });
  add(r.d, r.dn);
  wxIds.forEach(id => add(id, stName(id)));
  const N = window.NOTAM || { ads: {}, none: [] };
  const av = avisosDe(r);
  const perm = c => { if ((N.skip || []).includes(c)) return av.filter(a => a.ad === c).map(a => `<p><b>${esc(a.tit)}</b> Detalhes no topo da página.</p>`).join(''); const L = (N.ads || {})[c]; if (L && L.length) return `<ul class="perm">${L.map(x => `<li><b>${esc(x.n)}</b> (PERM desde ${esc(x.d)}): ${esc(x.t)}</li>`).join('')}</ul>`; return (N.none || []).includes(c) ? '<span class="nt">Nenhum NOTAM permanente.</span>' : '<span class="nt">NOTAM permanente não conferido para este aeródromo.</span>'; };
  $('notam').innerHTML = `<div class="ads">${ads.map(([c, n]) => `<div class="ad"><b>${esc(c)}</b><span class="nt">${esc(n)}</span>${perm(c)}<a href="https://aisweb.decea.mil.br/?i=aerodromos&codigo=${esc(c)}#notam" target="_blank" rel="noopener">Todos os NOTAM no AISWEB</a></div>`).join('')}</div>
  <p class="nt">Aqui aparecem só os NOTAM permanentes, conferidos no AISWEB em ${esc(N.checked || '')}. Os temporários mudam todo dia: abra o AISWEB antes de cada voo.</p>
  <p class="nt">No AISWEB, a página de cada aeródromo mostra ROTAER, cartas, NOTAM, nascer e pôr do sol. Rotas de helicóptero e REA: <a href="https://aisweb.decea.mil.br/?i=publicacoes&p=aic" target="_blank" rel="noopener">AIC no AISWEB</a> (AIC N 29/26).</p>`;
}

// ---------- página da rota ----------

// ---------- plano de voo semipreenchido (ICA 100-11, Anexo II) ----------
const hhmm = h => { const m = Math.round(h * 60); return String(Math.floor(m / 60)).padStart(2, '0') + String(m % 60).padStart(2, '0'); };
function fplParts(f) {
  const v = 'N' + String(spd).padStart(4, '0');
  const route = f.toks.length ? f.toks.map(t => t.c + (t.lvl ? '/' + v + t.lvl : '')).join(' ') : 'DCT';
  const a = $('fAlt') ? $('fAlt').value : 'MAX', seg = $('fSegp') && $('fSegp').checked;
  const rmk = [seg ? 'SEGP' : '', f.corr, f.alt.map(k => 'ALT ' + a + ' ' + k).join(' ')].filter(Boolean).join(' ');
  const i18 = [seg ? 'STS/HUM' : '', f.x18 || '', rmk ? 'RMK/' + rmk : ''].filter(Boolean).join(' ');
  return { v, route, lvl: f.start, eet: hhmm(f.nm / spd), i18 };
}
function fplText(f) {
  const p = fplParts(f);
  return `(FPL-_______-V_\n-__/_-_/_\n-${f.dep}____\n-${p.v}${p.lvl} ${p.route}\n-${f.dest}${p.eet}\n-${p.i18 || '0'})`;
}
function renderFpl(r) {
  const F = r.fpl || [];
  const row = (l, val, ref) => `<div class="fr"><span>${esc(l)}<small>${esc(ref)}</small></span><code>${esc(val || '(nada)')}</code><button type="button" class="cp" data-v="${esc(val)}">Copiar</button></div>`;
  $('fpl').innerHTML = F.map((f, i) => { const p = fplParts(f); return `<div class="fplc">${F.length > 1 ? `<h3>Plano ${i + 1} de ${F.length}: ${esc(f.dep)} → ${esc(f.dest)}</h3>` : ''}
    ${row('Regras de voo (item 8)', 'V', '')}${row('Aeródromo de partida (item 13)', f.dep, '')}${row('Velocidade de cruzeiro (item 15)', p.v, '1.2.6.1')}${row('Nível (item 15)', p.lvl, p.lvl === 'VFR' ? '1.2.6.2.6: altitudes das REH/REA, não a tabela de níveis' : '1.2.6.2.4: nível de voo da tabela VFR')}${row('Rota (item 15)', p.route, '1.2.6.3.2 e 1.2.6.3.3.2 b: coordenadas sem DCT entre elas; 1.2.6.3.4: mudança de nível')}${row('Aeródromo de destino (item 16)', f.dest, '1.2.7.1')}${row('EET total (item 16)', p.eet, '1.2.7.1')}${row('Outros dados (item 18)', p.i18, '1.2.8.1.21 e NOTAs de 1.2.6.2.6 e 1.2.6.3.1')}
    <details><summary>Mensagem completa no formato OACI</summary><pre>${esc(fplText(f))}</pre><button type="button" class="cp" data-v="${esc(fplText(f))}">Copiar a mensagem</button></details></div>`; }).join('') +
    `<p class="nt">Em branco, para você preencher: indicativo, tipo de voo, aeronave, esteira, equipamentos, hora (EOBT), data (DOF), alternativa, autonomia, pessoas a bordo, cores, comandante e telefone. A rota vai em coordenadas de 11 caracteres porque os pontos das REH e REA não estão no cadastro do SIGMA; os nomes dos corredores e a intenção de altitude vão no RMK, como pede a ICA 100-11. Confira tudo antes de enviar.</p>` +
    `<div class="dl"><a class="alt" href="#" id="fplDl">Baixar plano em texto</a></div>`;
  $('fplDl').addEventListener('click', e => {
    e.preventDefault();
    const t = F.map(f => { const p = fplParts(f); return `${f.dep} → ${f.dest}\nItem 8, regras de voo: V\nItem 13, partida: ${f.dep}\nItem 15, velocidade: ${p.v}\nItem 15, nível: ${p.lvl}\nItem 15, rota: ${p.route}\nItem 16, destino: ${f.dest}\nItem 16, EET total: ${p.eet}\nItem 18: ${p.i18 || '(nada)'}\n\n${fplText(f)}`; }).join('\n\n----------\n\n');
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([t], { type: 'text/plain;charset=utf-8' })); a.download = r.id.toUpperCase() + '-plano-de-voo.txt'; document.body.appendChild(a); a.click(); a.remove();
  });
}
['fAlt', 'fSegp'].forEach(id => { if ($(id)) $(id).addEventListener('change', () => cur && renderFpl(cur)); });
document.addEventListener('click', e => {
  const b = e.target.closest('button.cp'); if (!b) return;
  const done = () => { const t = b.textContent; b.textContent = 'Copiado'; setTimeout(() => b.textContent = t, 1500); };
  const fb = () => { const x = document.createElement('textarea'); x.value = b.dataset.v; document.body.appendChild(x); x.select(); try { document.execCommand('copy'); done(); } catch (_) {} x.remove(); };
  if (navigator.clipboard) navigator.clipboard.writeText(b.dataset.v).then(done, fb); else fb();
});

// ---------- aba Câmeras Litoral ----------
function renderLitoral() {
  const L = window.LITORAL || [];
  $('litList').innerHTML = L.map(g => `<div class="camgrp"><h3>${esc(g.g)}</h3>${g.cams.length ? `<ul class="camlist">${g.cams.map(c => `<li><a href="${esc(c.url)}" target="_blank" rel="noopener"><b>${esc(c.name)}</b><span>${esc(c.note || '')}</span></a></li>`).join('')}</ul>` : '<p class="nt">' + esc(g.none || 'Nenhuma câmera encontrada.') + '</p>'}</div>`).join('');
}

function render(r) {
  cur = r; sel = 1;
  $('rFile').hidden = !r.file; $('sFpl').hidden = !!r.file; $('jFpl').hidden = !!r.file;
  const P = r.D.pts;
  const tot = P.reduce((s, p) => s + (p.out ? p.out.nm : 0), 0);
  const ete = P.reduce((s, p) => s + (p.out ? p.out.ete : 0), 0);
  spd = Math.round(tot / ete * 60 / 5) * 5 || 110;
  document.title = r.title + ' · Briefing de Rotas SP';
  $('rTitle').textContent = r.title + (r.kinds.includes('aviao') && kind === 'aviao' ? '' : '');
  $('rSub').textContent = r.sub;
  $('rDated').hidden = !r.dated;
  if (r.dated) $('rDated').textContent = `Esta rota foi preparada para um voo em ${r.dated}. O que o texto da rota diz de meteorologia e NOTAM era daquele dia; para hoje, use as câmeras, o METAR, o TAF e o Windy desta página.`;
  const kp = `<div><b>${nm1(tot)} NM</b><span>distância total</span></div><div><b id="kT">${fm(tot / spd * 60)}</b><span>sem vento</span></div><div><b>${P.length - 1}</b><span>pernas</span></div><div><label><input id="kS" type="number" inputmode="numeric" min="40" max="300" step="5" value="${spd}"> <span>kt de velocidade</span></label></div>`;
  $('kpi').innerHTML = kp;
  $('kS').addEventListener('input', () => { const v = +$('kS').value; if (v >= 40 && v <= 300) { spd = v; $('kT').textContent = fm(tot / spd * 60); show(sel, false); drawPopups(); renderFpl(r); retime(); } });
  const f = r.files;
  $('dl').innerHTML = `<a href="${esc(f.gpx)}" download>GPX para o NexAtlas</a>${f.kml ? `<a class="alt" href="${esc(f.kml)}" download>KML (Google Earth)</a>` : ''}${f.fpl ? `<a class="alt" href="${esc(f.fpl)}" download>FPL (Garmin)</a>` : ''}`;
  $('pts').innerHTML = P.map(p => `<li tabindex="0" data-n="${p.n}"><span class="n${p.chg ? ' c' : ''}">${p.n}</span><div><b>${esc(p.name)}</b><small>${esc(p.out ? p.out.alt : 'pouso')}</small></div></li>`).join('');
  drawRoute(r);
  show(1, false);
  renderCams(r);
  renderFpl(r);
  wxIds = stationsFor(r);
  loadWx();
  const now = new Date(), A = P[0], B = P[P.length - 1], sa = sunTimes(A.lat, A.lon, now), sb = sunTimes(B.lat, B.lon, now);
  $('sun').innerHTML = `<span>Hoje em ${esc(A.name)}: nascer ${sa[0]}, pôr do sol ${sa[1]}</span><span>Em ${esc(r.d)}: nascer ${sb[0]}, pôr do sol ${sb[1]}</span><span class="nt">Hora de Brasília, cálculo aproximado (±2 min).</span>`;
  windy();
  renderAvisos(r);
  renderNotam(r);
  $('body').innerHTML = r.body;
  retime();
}
// recalcula a coluna de tempo da tabela de pernas com a velocidade escolhida
function retime() {
  $('legsNote').textContent = `Tempos a ${spd} kt sem vento (mude a velocidade no topo).`;
  $('body').querySelectorAll('table').forEach(t => {
    const h = [...(t.rows[0] ? t.rows[0].cells : [])].map(c => c.textContent.trim());
    const iD = h.findIndex(x => /^Dist/.test(x)), iT = h.findIndex(x => /^Tempo/.test(x));
    if (iD < 0 || iT < 0) return;
    [...t.rows].slice(1).forEach(row => {
      const c = row.cells; if (!c[iD] || !c[iT]) return;
      const n = parseFloat(c[iD].textContent.replace(',', '.')); if (!isNaN(n)) c[iT].textContent = fm(n / spd * 60);
    });
  });
}
function drawPopups() { if (!map) return; drawRoute(cur); }

// ---------- Planejar com IA e Abrir rota (área escondida) ----------
// Aparece só para quem entra pelo link secreto (?ia=código). Não é segurança: só esconde a área de testes dos outros usuários.
const IA_HASH = '1f11d5ad49f127113e50163b31afb671ae04e0d1c44695d8c70d6ed5f878da67';
let iaOn = false;
try { iaOn = localStorage.getItem('iaOn') === '1'; } catch (e) {}
function iaUnlock(on) {
  iaOn = on; try { on ? localStorage.setItem('iaOn', '1') : localStorage.removeItem('iaOn'); } catch (e) {}
  $('tabIa').hidden = !on;
  if (!on && !$('ia').hidden) { history.replaceState(null, '', cur ? '#' + cur.id : location.pathname); showTab('rotas'); }
}
$('tabIa').hidden = !iaOn;
(function () {
  const p = new URLSearchParams(location.search), code = p.get('ia');
  if (code == null || !window.crypto || !crypto.subtle) return;
  crypto.subtle.digest('SHA-256', new TextEncoder().encode(code.trim().toLowerCase())).then(b => {
    const h = [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join('');
    p.delete('ia'); const q = p.toString();
    if (h === IA_HASH) { iaUnlock(true); history.replaceState(null, '', location.pathname + (q ? '?' + q : '') + '#ia'); showTab('ia'); }
    else history.replaceState(null, '', location.pathname + (q ? '?' + q : '') + location.hash);
  });
})();
$('iaLock').addEventListener('click', () => iaUnlock(false));
$('iaK').addEventListener('change', () => { $('iaAc').placeholder = $('iaK').value === 'heli' ? 'Ex.: Leonardo AW109SP' : 'Ex.: Cessna 172S'; });

// formulário: aeródromos conhecidos para sugerir
const KNOWN = new Map();
R.forEach(r => { KNOWN.set(r.o, r.on.replace(/^S[A-Z0-9]{3} – /, '')); KNOWN.set(r.d, r.dn); });
ST.forEach(s => { if (!KNOWN.has(s[0])) KNOWN.set(s[0], s[1]); });
$('iaList').innerHTML = [...KNOWN.entries()].sort().map(([c, n]) => `<option value="${esc(c)}">${esc(n)}</option>`).join('');
function iaDefaults() {
  const d = new Date(Date.now() + 2 * 3600e3); d.setMinutes(0, 0, 0);
  const z = n => String(n).padStart(2, '0');
  if (!$('iaWhen').value) $('iaWhen').value = `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}T${z(d.getHours())}:00`;
}
const RULES = new URL('regras.html', location.href.split('#')[0].split('?')[0]).href, REPO = 'wagnermarinho-mrn/Rotas-marte';
function iaPrompt() {
  const clean = v => v.trim().replace(/\s+/g, ' ').slice(0, 80);
  const o0 = clean($('iaO').value), d0 = clean($('iaD').value);
  // ponto: indicativo ICAO, coordenadas ou nome de lugar
  const pt = v => {
    if (/^[A-Za-z][A-Za-z0-9]{3}$/.test(v)) return { k: 'icao', v: v.toUpperCase(), de: 'de ' + v.toUpperCase(), para: 'para ' + v.toUpperCase() };
    if (/^-?\d{1,2}([.,]\d+)?\s*[,;\s]\s*-?\d{1,3}([.,]\d+)?$/.test(v) || /\d+\s*°.*[NSns].*\d+\s*°.*[EWLOewlo]/.test(v)) { const t = `ponto de coordenadas ${v} (WGS-84; se não houver sinal ou letra, sul e oeste)`; return { k: 'coord', v, de: 'do ' + t, para: 'para o ' + t }; }
    const t = `lugar "${v}" (não é indicativo ICAO: ache as coordenadas em fonte oficial ou confiável, mostre e peça minha confirmação antes de planejar)`; return { k: 'nome', v, de: 'do ' + t, para: 'para o ' + t };
  };
  const O = pt(o0), D = pt(d0), o = O.v, d = D.v;
  const heli = $('iaK').value === 'heli', v = +$('iaV').value || 110, w = $('iaWhen').value, ac = $('iaAc').value.trim().replace(/\s+/g, ' ').slice(0, 60);
  const bad = [];
  if (!ac) bad.push('a aeronave (fabricante e modelo)');
  if (o0.length < 3) bad.push('a origem (ICAO, coordenadas ou nome do lugar)');
  if (d0.length < 3) bad.push('o destino (ICAO, coordenadas ou nome do lugar)');
  if (o0 && o0.toUpperCase() === d0.toUpperCase()) bad.push('um destino diferente da origem');
  if (!w) bad.push('a data e a hora da decolagem');
  if (bad.length) return { err: 'Falta preencher ' + bad.join(', ') + '.' };
  const [dt, hr] = w.split('T'), [y, m, dd] = dt.split('-');
  const quando = `${dd}/${m}/${y} às ${hr} (hora de Brasília)`;
  const txt = `Leia primeiro, inteiro, o arquivo regras.html deste repositório (a mesma página está em ${RULES}) e siga-o à risca. Ele vale mais que qualquer costume seu. Não faça commit, push nem pull request.\n\n` +
    `Planeje um voo VFR de ${heli ? 'helicóptero (REH primeiro, depois REA, depois direto)' : 'avião (REA, depois direto; sem REH)'} ${O.de} ${D.para}. Aeronave: ${ac}. Decolagem: ${quando}. Velocidade de cruzeiro: ${v} kt.\n\n` +
    `Use só fontes oficiais e normas em vigor, citando número e data de cada uma. Meteorologia e NOTAM só da rota e para a hora da decolagem, consultados agora. Se não achar um dado, escreva "não encontrado" em vez de supor. Separe o que foi lido na fonte do que foi inferido. Baixe cada fonte oficial com comandos e leia o conteúdo; não responda de memória. Consulte os NOTAM no AISWEB por localidade e por FIR, como diz a seção 4 das regras. Se a rede da sessão bloquear um site, diga qual domínio eu preciso liberar.\n\n` +
    `Responda curto e didático, com tudo interpretado em português claro: nada de METAR, TAF ou NOTAM em código, nada de SIGMET, AIRMET ou GAMET e nenhuma imagem ou link de radar. Entregue o que a seção 5 das regras pede: resumo, alertas, meteorologia interpretada, NOTAM que afetam e o GPX só deste trajeto, sem a volta, no formato da seção 5, num bloco de código.`;
  return { txt, o, d };
}
let iaTried = false;
function iaPreview() { const p = iaPrompt(); $('iaMsg').textContent = iaTried ? (p.err || '') : ''; $('iaQ').textContent = p.txt || 'Preencha os campos para ver a pergunta.'; return p; }
['iaO', 'iaD', 'iaK', 'iaAc', 'iaV', 'iaWhen'].forEach(id => $(id).addEventListener('input', iaPreview));
$('iaGo').addEventListener('click', () => {
  iaTried = true; const p = iaPreview(); if (p.err) return;
  window.open('https://claude.ai/code/new?repo=' + encodeURIComponent(REPO) + '&q=' + encodeURIComponent(p.txt), '_blank', 'noopener');
});
$('iaCopy').addEventListener('click', () => {
  iaTried = true; const p = iaPreview(); if (p.err) return;
  const done = () => { $('iaMsg').textContent = 'Pergunta copiada. Cole no Claude Code.'; };
  if (navigator.clipboard) navigator.clipboard.writeText(p.txt).then(done, () => { $('iaMsg').textContent = 'Não consegui copiar; selecione o texto abaixo.'; });
});

// ---------- Abrir rota (GPX lido só no aparelho) ----------
let G = null, REDE = null;
const getRede = () => REDE ? Promise.resolve(REDE) : fetch('data/rede.json', { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).catch(() => null).then(x => (REDE = x));
// confere cada perna do arquivo com a rede de REH, REA e trechos das rotas do site (pontos casados por posição, até 0,5 NM)
function checkLegs(P, rede) {
  if (!rede) return P.map(() => null);
  const near = p => { let b = null, bd = 0.5; rede.pontos.forEach(q => { const d = dist(p, q); if (d <= bd) { bd = d; b = q; } }); return b; };
  const M = P.map(near);
  return P.slice(0, -1).map((p, i) => {
    const a = M[i], b = M[i + 1];
    if (!a || !b) return { ok: 0, txt: `<b>Fora da rede:</b> ${!a ? esc(p.name) : esc(P[i + 1].name)} não é ponto da rede do site` };
    const l = rede.pernas.find(x => x.de === a.name && x.para === b.name);
    if (!l) return { ok: 0, txt: `<b>Fora da rede:</b> ${esc(a.name)} → ${esc(b.name)} não existe na rede do site neste sentido` };
    const pub = /^(REH|REA)/i.test(l.via), vac = /^VAC|heliponto/i.test(l.via);
    return { ok: pub ? 2 : 1, l, txt: `${esc(l.via)}: ${esc(l.alt)}; ${esc(l.freq)}${pub ? '' : vac ? ' (carta do aeródromo)' : ' (trecho direto do site, sem corredor publicado)'}` };
  }).concat([null]);
}
const CAMPOOL = [...new Map(R.flatMap(r => r.D.cams).map(c => [c.url, c])).values()];
const brg = (a, b) => { const y = Math.sin(rad(b.lon - a.lon)) * Math.cos(rad(b.lat)), x = Math.cos(rad(a.lat)) * Math.sin(rad(b.lat)) - Math.sin(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.cos(rad(b.lon - a.lon)); return (Math.atan2(y, x) * 180 / Math.PI + 360) % 360; };
const DECL = 22; // declinação magnética aproximada em SP (W), só para a rota magnética estimada
const d3 = n => String(Math.round(n) % 360 || 360).padStart(3, '0');
function iaShow() {
  iaDefaults(); iaPreview();
}
function parseGpx(txt) {
  const x = new DOMParser().parseFromString(txt, 'application/xml');
  if (x.getElementsByTagName('parsererror').length || !x.getElementsByTagName('gpx').length) throw new Error('O arquivo não é um GPX válido.');
  const tx = (el, tag) => { if (!el) return ''; for (const c of el.children) if (c.localName === tag) return c.textContent.trim(); return ''; };
  const pt = e => ({ lat: +e.getAttribute('lat'), lon: +e.getAttribute('lon'), name: tx(e, 'name'), desc: tx(e, 'desc') || tx(e, 'cmt'), ele: tx(e, 'ele') });
  const all = t => [...x.getElementsByTagName(t)];
  // câmeras que o Claude Code achou: <wpt> com <type>camera</type> e <link href="https://...">
  const isCam = e => /^c[aâ]mera$/i.test(tx(e, 'type'));
  const cams = all('wpt').filter(isCam).map(e => { const l = [...e.children].find(c => c.localName === 'link'), url = l ? (l.getAttribute('href') || '').trim() : '';
    return { lat: +e.getAttribute('lat'), lon: +e.getAttribute('lon'), name: tx(e, 'name') || 'Câmera', note: (tx(e, 'desc') ? tx(e, 'desc') + ' ' : '') + '(achada pelo Claude Code)', url }; })
    .filter(c => isFinite(c.lat) && isFinite(c.lon) && /^https:\/\/[^\s"'<>]+$/.test(c.url));
  const wpts = () => all('wpt').filter(e => !isCam(e)).map(pt);
  const rte = all('rte')[0], trk = all('trk')[0];
  let pts = rte ? [...rte.children].filter(c => c.localName === 'rtept').map(pt) : [];
  let line = pts;
  if (!pts.length && trk) { line = all('trkpt').map(pt); pts = wpts(); if (!pts.length && line.length) pts = [line[0], line[line.length - 1]]; }
  if (!pts.length) pts = line = wpts();
  pts = pts.filter(p => isFinite(p.lat) && isFinite(p.lon)); line = line.filter(p => isFinite(p.lat) && isFinite(p.lon));
  if (pts.length < 2) throw new Error('O GPX precisa ter pelo menos dois pontos de rota.');
  pts.forEach((p, i) => { if (!p.name) p.name = 'P' + (i + 1); });
  const meta = all('metadata')[0], root = x.documentElement;
  const name = tx(meta, 'name') || tx(rte || trk, 'name') || `${pts[0].name} → ${pts[pts.length - 1].name}`;
  const desc = [tx(meta, 'desc'), tx(root, 'desc'), tx(rte || trk, 'desc')].filter((s, i, a) => s && a.indexOf(s) === i).join('\n\n');
  return { name, desc, pts, line, cams };
}
// distância de um ponto até a rota (NM) e posição ao longo dela
function toRoute(c, P) {
  let best = { d: 1e9, at: 0 }, acc = 0;
  for (let i = 1; i < P.length; i++) {
    const a = P[i - 1], b = P[i], L = dist(a, b), n = Math.max(1, Math.ceil(L / 0.5));
    for (let k = 0; k <= n; k++) { const q = { lat: a.lat + (b.lat - a.lat) * k / n, lon: a.lon + (b.lon - a.lon) * k / n }, d = dist(c, q); if (d < best.d) best = { d, at: acc + L * k / n }; }
    acc += L;
  }
  return best;
}
// texto do desc de cada ponto: "alt=... | freq=... | via=... | nota=..." (a perna que sai do ponto); sem rótulo vira nota
function descFields(s) {
  const o = {}; s = String(s || '');
  if (/(^|\|)\s*(alt|freq|via|nota)\s*=/i.test(s)) s.split('|').forEach(x => { const m = x.match(/^\s*(alt|freq|via|nota)\s*=\s*([\s\S]*)$/i); if (m) o[m[1].toLowerCase()] = m[2].trim(); });
  else if (s.trim()) o.nota = s.trim();
  return o;
}
const dms = (v, pos, neg, w) => { const a = Math.abs(v); let d = Math.floor(a), m = Math.floor((a - d) * 60), s = Math.round(((a - d) * 60 - m) * 60); if (s === 60) { s = 0; m++; } if (m === 60) { m = 0; d++; } return String(d).padStart(w, '0') + '°' + String(m).padStart(2, '0') + "'" + String(s).padStart(2, '0') + '"' + (v < 0 ? neg : pos); };
let FILE = null;
function iaLoad(txt, fname) {
  try { G = parseGpx(txt); } catch (e) { G = null; $('gMsg').textContent = e.message; return; }
  $('gMsg').textContent = ''; gTxt = txt;
  const P = G.pts, N = P.length, A = P[0], B = P[N - 1], spdG = +$('iaV').value || 110;
  const pts = P.map((p, i) => ({ name: p.name, lat: p.lat, lon: p.lon, coord: dms(p.lat, 'N', 'S', 2) + ' ' + dms(p.lon, 'E', 'W', 3) + ' (do arquivo)', n: i + 1, out: null, inn: null, chg: false, cum: 0, f: descFields(p.desc) }));
  let cum = 0;
  for (let i = 0; i < N - 1; i++) {
    const a = pts[i], b = pts[i + 1], nm = dist(a, b), rv = brg(a, b);
    a.out = { n: i + 1, a: a.name, b: b.name, alt: a.f.alt || 'não informada no arquivo', freq: a.f.freq || 'não informada no arquivo', note: a.f.nota || '', via: a.f.via || '', nm, rv: Math.round(rv) % 360, rm: Math.round(rv + DECL) % 360 || 360, ete: nm / spdG * 60 };
    b.inn = a.out; a.cum = Math.round(cum); cum += nm;
  }
  pts[N - 1].cum = Math.round(cum);
  pts.forEach((p, i) => { p.chg = i > 0 && !!p.out && !!pts[i - 1].out && p.out.freq !== pts[i - 1].out.freq; });
  // câmeras: mesmo critério das rotas do site (até 5 NM da linha, 3 NM perto de Marte; 10 NM do destino; 4 NM da partida)
  const MT = { lat: -23.509, lon: -46.638 };
  const cams = [...CAMPOOL.filter(c => !G.cams.some(g => g.url === c.url)).map(c => ({ c, ...toRoute(c, G.line) })).filter(x => x.d <= (dist(x.c, MT) <= 15 ? 3 : 5) || dist(x.c, B) <= (dist(B, MT) <= 15 ? 5 : 10) || dist(x.c, A) <= 4), ...G.cams.map(c => ({ c, ...toRoute(c, G.line) }))].sort((a, b) => a.at - b.at).map(x => x.c);
  const isAd = c => /^S[A-Z0-9]{3}$/.test(c);
  const legs = () =>
      `<table class="stack"><thead><tr><th>#</th><th>Perna</th><th>Altitude</th><th>RM</th><th>Dist.</th><th>Tempo</th><th>Frequência e notas</th></tr></thead><tbody>${pts.slice(0, -1).map((p, i) => { const o = p.out;
        return `<tr><td>${i + 1}</td><td><b>${esc(o.a)} → ${esc(o.b)}</b>${o.via ? `<span class=via>${esc(o.via)}</span>` : ''}</td><td>${esc(o.alt)}</td><td>${d3(o.rm)}°</td><td>${o.nm.toFixed(1)} NM</td><td>${fm(o.ete)}</td><td>${esc(o.freq)}${o.note ? `<div class=nt>${esc(o.note)}</div>` : ''}</td></tr>`; }).join('')}</tbody></table>
      <p class="nt">Rumo calculado entre os pontos do arquivo; RM estimada com declinação de ${DECL}° W, confira na carta.</p>`;
  const bdesc = String(G.desc || '').split(/\n\s*\n/).filter(x => !/^\s*(RESUMO|ALERTAS)\b/i.test(x)).join('\n\n').trim();
  const brief = bdesc ? `<h3>Briefing</h3><div class="brief">${esc(bdesc).replace(/\n{2,}/g, '</p><p>').replace(/\n/g, '<br>').replace(/^/, '<p>') + '</p>'}</div>` : '<p class="nt">Este GPX não traz briefing dentro dele.</p>';
  const nm = (String(G.name || 'rota').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^A-Za-z0-9_-]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60) || 'rota') + '.gpx';
  if (FILE && FILE.files.gpx) URL.revokeObjectURL(FILE.files.gpx);
  const r = FILE = { id: 'arquivo', file: true, o: A.name, on: A.name, d: B.name, dn: isAd(B.name) ? stName(B.name) || B.name : B.name, kinds: ['heli'], var: '', title: G.name,
    sub: `${A.name} → ${B.name}. ` + (fname === 'texto colado' ? 'GPX colado.' : 'Arquivo ' + fname + '.') + ' Lido só neste aparelho; nada foi enviado.', kpi: [], dated: null,
    files: { gpx: URL.createObjectURL(new Blob([txt], { type: 'application/gpx+xml' })), name: nm }, D: { pts, cams, thr: [] }, fpl: [], body: brief + legs() };
  openFile(r);
}
function openFile(r) {
  if (map) map.closePopup();
  if (cur) resetWindy();
  history.replaceState(null, '', location.pathname + location.search + '#arquivo');
  showTab('rotas');
  render(r);
  $('pick').hidden = true; $('vars').hidden = true; $('kmsg').hidden = true;
  const a = $('dl').querySelector('a'); if (a) a.download = r.files.name;
  window.scrollTo(0, 0);
  if (map) setTimeout(() => { map.invalidateSize(); setView('all'); }, 80);
}
$('rFileBack').addEventListener('click', () => { history.replaceState(null, '', location.pathname + location.search + '#ia'); showTab('ia'); window.scrollTo(0, 0); });
$('gPick').addEventListener('change', e => {
  const f = e.target.files && e.target.files[0]; if (!f) return;
  if (f.size > 5e6) { $('gMsg').textContent = 'Arquivo grande demais para um GPX de rota (mais de 5 MB).'; return; }
  const rd = new FileReader();
  rd.onload = () => iaLoad(String(rd.result), f.name);
  rd.onerror = () => { $('gMsg').textContent = 'Não consegui ler o arquivo.'; };
  rd.readAsText(f);
  e.target.value = '';
});
let gTxt = '';
$('gPasteGo').addEventListener('click', () => {
  const t = $('gPaste').value.trim();
  if (!t) { $('gMsg').textContent = 'Cole o texto do GPX na caixa antes.'; return; }
  if (t.length > 5e6) { $('gMsg').textContent = 'Texto grande demais para um GPX de rota.'; return; }
  iaLoad(t, 'texto colado');
});

initMap();
fromHash();
addEventListener('resize', () => { if (map) map.invalidateSize(); });
if (window.ResizeObserver && $('lmap')) new ResizeObserver(() => { if (map) map.invalidateSize(); }).observe($('lmap'));
}
