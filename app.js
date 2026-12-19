{
const R = window.ROUTES || [], CAMS = window.CAMS || {}, ST = window.STATIONS || [];
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fm = m => { m = Math.round(m); return m < 60 ? m + ' min' : Math.floor(m / 60) + ' h ' + String(m % 60).padStart(2, '0') + ' min'; };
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
  R.filter(r => r.o === o).forEach(r => { if (!seen.has(r.d)) seen.set(r.d, r.dn + ' (' + r.d + ')'); });
  $('selD').innerHTML = [...seen.entries()].map(([c, n]) => `<option value="${esc(c)}">${esc(n)}</option>`).join('');
  if (keep && seen.has(keep)) $('selD').value = keep;
}
function pick(o, d, k, id) {
  const all = byPair(o, d);
  const hasH = all.some(r => r.kinds.includes('heli')), hasA = all.some(r => r.kinds.includes('aviao'));
  if (k === 'aviao' && !hasA) k = 'heli';
  if (k === 'heli' && !hasH) k = 'aviao';
  kind = k;
  $('kHeli').disabled = !hasH; $('kAviao').disabled = !hasA;
  $('kHeli').setAttribute('aria-pressed', k === 'heli'); $('kAviao').setAttribute('aria-pressed', k === 'aviao');
  const msg = $('kmsg');
  if (!hasA) { msg.hidden = false; msg.textContent = 'Ainda não traçamos rota de avião para este destino. Só aparecem as rotas já feitas.'; }
  else if (!hasH) { msg.hidden = false; msg.textContent = 'Ainda não traçamos rota de helicóptero para este destino.'; }
  else msg.hidden = true;
  const list = all.filter(r => r.kinds.includes(k));
  const r = list.find(x => x.id === id) || list[0];
  $('vars').innerHTML = list.length > 1 ? list.map(x => `<button type="button" data-id="${esc(x.id)}" aria-pressed="${x === r}">${esc(x.var)}</button>`).join('') : '';
  if (r !== cur) render(r);
  const h = '#' + r.id + (k === 'aviao' && r.kinds[0] !== 'aviao' ? '-aviao' : k === 'heli' && r.kinds[0] !== 'heli' ? '-heli' : '');
  if (location.hash !== h) history.replaceState(null, '', h);
}
$('selO').addEventListener('change', () => { fillDest($('selO').value); pick($('selO').value, $('selD').value, kind); });
$('selD').addEventListener('change', () => pick($('selO').value, $('selD').value, kind));
$('kHeli').addEventListener('click', () => pick($('selO').value, $('selD').value, 'heli'));
$('kAviao').addEventListener('click', () => pick($('selO').value, $('selD').value, 'aviao'));
$('vars').addEventListener('click', e => { const b = e.target.closest('button'); if (b) pick($('selO').value, $('selD').value, kind, b.dataset.id); });
function fromHash() {
  let h = location.hash.slice(1), k = null;
  const m = h.match(/^(.*)-(aviao|heli)$/); if (m && R.some(r => r.id === m[1])) { h = m[1]; k = m[2]; }
  const r = R.find(x => x.id === h) || R[0];
  $('selO').value = r.o; fillDest(r.o, r.d);
  pick(r.o, r.d, k || r.kinds[0], r.id);
}
addEventListener('hashchange', fromHash);

// ---------- mapa ----------
let map = null, rl = null, mk = [], camLayer = null;
function initMap() {
  if (!window.L) { $('lmap').innerHTML = '<p style="padding:16px;color:#fff">O mapa precisa de internet.</p>'; return; }
  const E = 'https://server.arcgisonline.com/ArcGIS/rest/services/';
  const sat = L.tileLayer(E + 'World_Imagery/MapServer/tile/{z}/{y}/{x}', { maxZoom: 19, maxNativeZoom: 18, attribution: 'Imagens: Esri, Vantor, Earthstar Geographics e comunidade GIS' });
  const nomes = L.layerGroup([L.tileLayer(E + 'Reference/World_Transportation/MapServer/tile/{z}/{y}/{x}', { maxZoom: 19, maxNativeZoom: 18 }), L.tileLayer(E + 'Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}', { maxZoom: 19, maxNativeZoom: 18 })]);
  const ruas = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '© colaboradores do OpenStreetMap' });
  map = L.map('lmap', { layers: [sat, nomes], zoomControl: true });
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
    .bindPopup(`<b>Câmera</b><br>${esc(c.name)}<br><a href="#cam-${camId(c)}">Ver no site</a> · <a href="${esc(c.url)}" target="_blank" rel="noopener">Abrir</a>`));
  r.D.thr.forEach(t => L.circleMarker([t.lat, t.lon], { radius: 5, color: '#fff', weight: 1, fillColor: '#e0115f', fillOpacity: 1 }).addTo(rl).bindTooltip(`${esc(t.ad)} ${esc(t.name)}${t.note ? ' (' + esc(t.note) + ')' : ''}`));
  setView('all');
}
function fit(a) { if (map && a.length) map.fitBounds(L.latLngBounds(a.map(p => [p.lat, p.lon])), { padding: [50, 50], maxZoom: 15 }); }
function setView(v) {
  view = v; const D = cur.D, P = D.pts;
  document.querySelectorAll('#sMap .views button').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === v));
  const firstAd = D.thr.length ? D.thr[0].ad : null;
  if (v === 'dep') fit(D.dep.map(n => P[n - 1]).concat(D.thr.filter(t => t.ad === firstAd)));
  else if (v === 'arr') fit(D.arr.map(n => P[n - 1]).concat(D.thr.filter(t => t.ad === D.dest)));
  else fit(P.concat(D.cams));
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

// ---------- câmeras ----------
const camId = c => c.url.replace(/^https?:\/\/(www\.)?/, '').replace(/[^a-z0-9]+/gi, '-').slice(0, 60);
function camCfg(c) { return CAMS[c.url] || (/climaaovivo\.com\.br/.test(c.url) ? CAMS._climaaovivo : null) || { t: 'link' }; }
function camHtml(c) {
  const k = camCfg(c);
  let v = '';
  if (k.t === 'yt') v = `<div class="v"><iframe src="https://www.youtube.com/embed/live_stream?channel=${esc(k.ch)}&autoplay=1&mute=1&playsinline=1" title="${esc(c.name)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen loading="lazy" referrerpolicy="strict-origin-when-cross-origin"></iframe></div>`;
  else if (k.t === 'teleport') v = `<div class="v tall"><iframe src="https://www.teleport.io/feed/${esc(k.feed)}" title="${esc(c.name)}" loading="lazy" allowfullscreen></iframe></div>`;
  else if (k.t === 'img') v = `<div class="v"><img data-src="${esc(k.src)}" alt="${esc(c.name)}" style="width:100%;height:100%;object-fit:cover"></div>`;
  else if (k.t === 'frame') v = `<div class="v tall"><iframe src="${esc(k.src || c.url)}" title="${esc(c.name)}" loading="lazy" allow="autoplay; fullscreen" allowfullscreen></iframe></div>`;
  else v = `<div class="v"><div class="ph"><span>O site da câmera não deixa o vídeo tocar dentro de outra página. Toque para ver ao vivo:</span><a href="${esc(c.url)}" target="_blank" rel="noopener">Abrir ao vivo ›</a></div></div>`;
  return `<article class="cam" id="cam-${camId(c)}">${v}<div class="t"><b>${esc(c.name)}</b><span>${esc(c.note || '')}</span>${k.t !== 'link' ? `<a class="go" href="${esc(c.url)}" target="_blank" rel="noopener">Abrir em tela cheia ›</a>` : ''}</div></article>`;
}
function renderCams(r) {
  const P = r.D.pts, A = P[0], B = P[P.length - 1];
  const g = { o: [], t: [], d: [] };
  r.D.cams.forEach(c => { const da = dist(c, A), db = dist(c, B); (da <= 12 ? g.o : db <= 15 ? g.d : g.t).push(c); });
  const along = c => { let best = 0, bd = 1e9; P.forEach((p, j) => { const d = dist(c, p); if (d < bd) { bd = d; best = j; } }); return best; };
  g.t.sort((a, b) => along(a) - along(b));
  const names = { o: 'Origem: ' + P[0].name, t: 'Trajeto', d: 'Destino: ' + r.d };
  $('cams').innerHTML = ['o', 't', 'd'].map(k => `<div class="camgrp"><h3>${esc(names[k])} <span class="tag">${g[k].length}</span></h3>${g[k].length ? `<div class="camgrid">${g[k].map(camHtml).join('')}</div>` : '<p class="nt">Nenhuma câmera pública encontrada neste trecho.</p>'}</div>`).join('');
  $('camNote').textContent = 'Câmeras de terceiros, na ordem da rota. As que tocam aqui começam sem som; as do Clima ao Vivo só abrem no site deles, em outra aba. Se alguma ficar preta, use Abrir em tela cheia.';
  refreshImgs();
}
function refreshImgs() { document.querySelectorAll('.cam img[data-src]').forEach(im => { const u = im.dataset.src; im.src = u + (u.includes('?') ? '&' : '?') + '_=' + Date.now(); }); }
setInterval(refreshImgs, 60000);

// ---------- METAR e TAF ----------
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
function loadWx() {
  if (!wxIds.length) { $('wx').innerHTML = '<p class="nt">Nenhuma estação com METAR perto desta rota.</p>'; return; }
  $('wxWhen').textContent = 'Buscando...';
  fetch('data/wx.json?_=' + Date.now(), { cache: 'no-store' }).then(r => { if (!r.ok) throw r.status; return r.json(); }).then(W => {
    const M = W.metar || {}, T = W.taf || {};
    if (!Object.keys(M).length && !Object.keys(T).length) throw 'vazio';
    const now = Date.now() / 1000;
    $('wx').innerHTML = `<table class="stack wx"><thead><tr><th>Estação</th><th>METAR</th><th>TAF</th></tr></thead><tbody>${wxIds.map(id => {
      const a = M[id], b = T[id];
      const age = a && a.obsTime ? Math.round((now - a.obsTime) / 60) : null;
      return `<tr><td><b>${esc(id)}</b><span class="via">${esc(stName(id))}</span></td><td>${a ? `<code>${esc(a.rawOb)}</code><span class="via">${age != null ? 'observado há ' + fm(age) : ''}${a.fltCat ? ` <span class="fc ${esc(a.fltCat)}">${esc(a.fltCat)}</span>` : ''}</span>` : '<span class="nt">sem METAR nas últimas 3 h</span>'}</td><td>${b ? `<code>${esc(b.rawTAF)}</code>` : '<span class="nt">sem TAF</span>'}</td></tr>`;
    }).join('')}</tbody></table><p class="nt">Estação sem METAR aqui pode ter na <a href="https://redemet.decea.mil.br/" target="_blank" rel="noopener">REDEMET</a>, que é a fonte oficial.</p>`;
    const up = W.updated ? new Date(W.updated) : null;
    $('wxWhen').textContent = 'Fonte: aviationweather.gov, copiado pelo site a cada 20 minutos' + (up ? '; última cópia às ' + up.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) + ' (hora local)' : '') + '. Confira a hora de cada METAR.';
  }).catch(wxFail);
}
function wxFail() {
  $('wxWhen').textContent = 'Não consegui buscar METAR e TAF agora.';
  $('wx').innerHTML = `<p>Abra direto nas fontes oficiais: <a href="https://redemet.decea.mil.br/" target="_blank" rel="noopener">REDEMET</a> ou <a href="https://aviationweather.gov/data/metar/?ids=${esc(wxIds.join(','))}&taf=on" target="_blank" rel="noopener">aviationweather.gov (${esc(wxIds.join(', '))})</a>.</p>`;
}
$('wxRef').addEventListener('click', loadWx);
setInterval(() => { if (document.visibilityState === 'visible') loadWx(); }, 10 * 60000);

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
$('wOv').innerHTML = OV.map(([k, n]) => `<button type="button" data-o="${k}" aria-pressed="${k === ov}">${n}</button>`).join('');
$('wOv').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; ov = b.dataset.o; $('wOv').querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); windy(); });
function windy() {
  const P = cur.D.pts, A = P[0], B = P[P.length - 1];
  const lat = P.reduce((s, p) => s + p.lat, 0) / P.length, lon = P.reduce((s, p) => s + p.lon, 0) / P.length;
  const len = dist(A, B), z = len < 40 ? 9 : len < 110 ? 8 : 7;
  const u = `https://embed.windy.com/embed.html?type=map&location=coordinates&metricRain=mm&metricTemp=%C2%B0C&metricWind=kt&zoom=${z}&overlay=${ov}&product=ecmwf&level=surface&lat=${lat.toFixed(3)}&lon=${lon.toFixed(3)}&detailLat=${B.lat.toFixed(3)}&detailLon=${B.lon.toFixed(3)}&detail=true&marker=true&pressure=true&message=true`;
  $('windy').src = u;
  $('windyLink').href = `https://www.windy.com/-${ov}?${ov},${lat.toFixed(3)},${lon.toFixed(3)},${z}`;
}

// ---------- NOTAM ----------
function renderNotam(r) {
  const P = r.D.pts, ads = [];
  const add = (c, n) => { if (c && /^S[A-Z0-9]{3}$/.test(c) && !ads.some(a => a[0] === c)) ads.push([c, n]); };
  add(r.o === 'SIAV' ? 'SIAV' : P[0].name.slice(0, 4), r.on);
  P.forEach(p => { const m = p.name.match(/\b(S[A-Z]{3})\b/); if (m) add(m[1], stName(m[1]) || p.name); });
  add(r.d, r.dn);
  wxIds.forEach(id => add(id, stName(id)));
  $('notam').innerHTML = `<div class="ads">${ads.map(([c, n]) => `<div class="ad"><b>${esc(c)}</b><span class="nt">${esc(n)}</span><br><a href="https://aisweb.decea.mil.br/?i=aerodromos&codigo=${esc(c)}" target="_blank" rel="noopener">ROTAER, cartas e NOTAM no AISWEB</a></div>`).join('')}</div>
  <p class="nt">No AISWEB, a página de cada aeródromo mostra ROTAER, cartas, NOTAM, nascer e pôr do sol. Rotas de helicóptero e REA: <a href="https://aisweb.decea.mil.br/?i=publicacoes&p=aic" target="_blank" rel="noopener">AIC no AISWEB</a> (AIC N 29/26).</p>`;
}

// ---------- página da rota ----------
function render(r) {
  cur = r; sel = 1;
  const P = r.D.pts;
  const tot = P.reduce((s, p) => s + (p.out ? p.out.nm : 0), 0);
  const ete = P.reduce((s, p) => s + (p.out ? p.out.ete : 0), 0);
  spd = Math.round(tot / ete * 60 / 5) * 5 || 110;
  document.title = r.title + ' · Rotas saindo de Marte';
  $('rTitle').textContent = r.title + (r.kinds.includes('aviao') && kind === 'aviao' ? '' : '');
  $('rSub').textContent = r.sub;
  $('rDated').hidden = !r.dated;
  if (r.dated) $('rDated').textContent = `Esta rota foi preparada para um voo em ${r.dated}. O que o texto da rota diz de meteorologia e NOTAM era daquele dia; para hoje, use as câmeras, o METAR, o TAF e o Windy desta página.`;
  const kp = `<div><b>${nm1(tot)} NM</b><span>distância total</span></div><div><b id="kT">${fm(tot / spd * 60)}</b><span>sem vento</span></div><div><b>${P.length - 1}</b><span>pernas</span></div><div><label><input id="kS" type="number" inputmode="numeric" min="40" max="300" step="5" value="${spd}"> <span>kt de velocidade</span></label></div>`;
  $('kpi').innerHTML = kp;
  $('kS').addEventListener('input', () => { const v = +$('kS').value; if (v >= 40 && v <= 300) { spd = v; $('kT').textContent = fm(tot / spd * 60); show(sel, false); drawPopups(); } });
  const f = r.files;
  $('dl').innerHTML = `<a href="${esc(f.gpx)}" download>GPX para o NexAtlas</a>${f.kml ? `<a class="alt" href="${esc(f.kml)}" download>KML (Google Earth)</a>` : ''}${f.fpl ? `<a class="alt" href="${esc(f.fpl)}" download>FPL (Garmin)</a>` : ''}`;
  $('pts').innerHTML = P.map(p => `<li tabindex="0" data-n="${p.n}"><span class="n${p.chg ? ' c' : ''}">${p.n}</span><div><b>${esc(p.name)}</b><small>${esc(p.out ? p.out.alt : 'pouso')}</small></div></li>`).join('');
  drawRoute(r);
  show(1, false);
  renderCams(r);
  wxIds = stationsFor(r);
  loadWx();
  const now = new Date(), A = P[0], B = P[P.length - 1], sa = sunTimes(A.lat, A.lon, now), sb = sunTimes(B.lat, B.lon, now);
  $('sun').innerHTML = `<span>Hoje em ${esc(A.name)}: nascer ${sa[0]}, pôr do sol ${sa[1]}</span><span>Em ${esc(r.d)}: nascer ${sb[0]}, pôr do sol ${sb[1]}</span><span class="nt">Hora de Brasília, cálculo aproximado (±2 min).</span>`;
  windy();
  renderNotam(r);
  $('legsNote').textContent = `Tabela e textos como foram preparados para esta rota, com tempos a ${spd} kt sem vento.`;
  $('body').innerHTML = r.body;
}
function drawPopups() { if (!map) return; drawRoute(cur); }

initMap();
fromHash();
}
