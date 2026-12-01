// 2B 디지털 트윈 v2 — Business Text afterRender 코드(12-01 시제품 2판).
// 3단계: L1 라인 전체(평면 구성도 + 값 표) → L2 구역 상세(입체 설비 그림 + 매개변수 카드) → L3 팩 하나(지나간 길 + 검사 값).
// 단계는 대시보드 변수 zone · pack(주소 var-zone · var-pack)에 남김 → 뒤로 가기 · 링크 공유. 사진 없이 모두 SVG로 그림.
// 색: 인터페이스(남색 틀 · 청록 설비 · 파랑 측정 · 슬레이트 기준)로 계층을 나누고, 상태는 산업 기준(정상 회색 · 경고 주황 · 이상 빨강)만.
// 쿼리 refId(queries.py): N 요약 · B 상태 띠 · L 라인 · R 랙 · T 검사 · A 알람 · P 팩 · TL 팩 이동 · C 판정 기준 · F 운전 정보
var el = context.element, G = context.grafana || {};
var SER = (context.panelData && context.panelData.series) || [];
function rows(ref) {
  var f = null;
  for (var i = 0; i < SER.length; i++) if (SER[i].refId === ref) { f = SER[i]; break; }
  if (!f || !f.fields || !f.fields.length) return [];
  var n = f.length != null ? f.length : f.fields[0].values.length, out = [];
  for (var r = 0; r < n; r++) { var o = {}; f.fields.forEach(function (fd) { o[fd.name] = fd.values.get ? fd.values.get(r) : fd.values[r]; }); out.push(o); }
  return out;
}
var N = rows('N')[0], B = rows('B')[0] || {}, L = rows('L')[0] || {}, RK = rows('R'), TS = rows('T'), AL = rows('A'), PK = rows('P'), TL = rows('TL'), CR = rows('C'), FO = rows('F')[0] || {};
if (!N) { el.innerHTML = '<div style="font:20px Malgun Gothic;color:#64748B;padding:40px">운전을 고르세요 — 이 운전의 기록이 아직 없습니다</div>'; return; }

// ── 공통 ──
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
function escU(s) { return esc(s).replace(/(\d) (°C|mV|mΩ|s|V)(?=$|[ ·,)])/g, '$1&nbsp;$2'); }
function num(v) { return v == null || v === '' ? 0 : +v; }
function chip(v) { return v ? String(v).replace(/^●\s*/, '') : ''; }
function ago(s) { if (s == null) return '—'; s = Math.max(0, Math.round(+s)); return s < 120 ? s + '초 전' : s < 7200 ? Math.round(s / 60) + '분 전' : Math.round(s / 3600) + '시간 전'; }
function sec(v) { return v == null || v === '' ? '—' : Math.round(+v) + 's'; }
function avg(a) { a = a.filter(function (v) { return v != null && v !== ''; }).map(Number); return a.length ? a.reduce(function (x, y) { return x + y; }, 0) / a.length : null; }
function mx(a) { a = a.filter(function (v) { return v != null && v !== ''; }).map(Number); return a.length ? Math.max.apply(null, a) : null; }
var kind = B.kind || 'OK', stale = kind === 'FEED', estop = num(L.dim_line) === 1 && !stale;
var FEEDW = { RUNNING: '정상', IDLE: '정상', OFF: '꺼짐', STALE: '끊김', JOURNAL_STALE: '기록기 멈춤', FAILED: '전송 실패', BACKLOG: '밀림', NO_COLLECTOR: '없음' };
var CRB = {}; CR.forEach(function (c) { CRB[+c.pack_type] = c; });
var HOT = CRB[4] ? num(CRB[4].storage_hot_x10) / 10 : 41;

// ── 구역 ──
var ZONES = [
  { id: 'IN', name: '입고 · RFID ①', st: ['2B-IN'], hl: ['hl_in'], now: ['now_in'], c: 'c_in' },
  { id: 'ASRS', name: 'AS/RS · 크레인 2대', st: ['2B-ASA', '2B-RACK', '2B-ASB'], hl: ['hl_asa', 'hl_rack', 'hl_asb'], now: ['now_rack'], c: 'c_rack' },
  { id: 'ISO', name: '발열 격리', st: ['2B-ISO'], hl: ['hl_iso'], now: ['now_iso'], c: 'c_iso' },
  { id: 'INSP', name: '메인 검사', st: ['2B-INSP'], hl: ['hl_insp'], now: ['now_insp'], c: 'c_insp' },
  { id: 'RT', name: '재검사', st: ['2B-RT'], hl: ['hl_rt'], now: ['now_rt'], c: 'c_rt' },
  { id: 'F2', name: '엘리베이터 · 2층 분류', st: ['2B-E1', '2B-SORT', '2B-PAL', '2B-NG'], hl: ['hl_sort'], now: ['now_sort'], c: 'c_sort' }];
var ZB = {}; ZONES.forEach(function (z) { ZB[z.id] = z; });
var ST2Z = {}; ZONES.forEach(function (z) { z.st.forEach(function (s) { ST2Z[s] = z.id; }); });
function zstate(z) {
  if (stale) return 'off';
  if (z.hl.some(function (k) { return num(L[k]) === 1; })) return 'bad';
  if (estop) return 'stop';
  if (z.now.some(function (k) { return chip(L[k]); })) return 'run';
  return 'idle';
}
var SN = { idle: ['●', '대기'], run: ['◐', '진행 중'], warn: ['▲', '경고'], bad: ['◆', '이상'], stop: ['■', '정지'], off: ['○', '수신 끊김'] };
function sc(s) { return '<span class="sc ' + s + '">' + SN[s][0] + ' ' + SN[s][1] + '</span>'; }
var PKB = {}; PK.forEach(function (p) { PKB[p.pack_id] = p; });
var TLB = {}; TL.forEach(function (t) { (TLB[t.pack_id] = TLB[t.pack_id] || []).push(t); });
function packZone(pid) { var t = TLB[pid] || [], z = null; t.forEach(function (r) { if (r.station_code && ST2Z[r.station_code]) z = ST2Z[r.station_code]; }); var p = PKB[pid]; if (p && p.loc && ST2Z[p.loc]) z = ST2Z[p.loc]; return z; }
function rkey(p) { return !p || !p.result ? 'RUN' : p.result; }
function rtxt(p) { var k = rkey(p); return k === 'GOOD' ? 'GOOD' : k === 'NG' ? 'NG' + (p.ng_cause ? ' · ' + p.ng_cause : '') : k === 'ISO' ? '격리' : '진행 중'; }
function locName(p) { if (!p || !p.loc) return '—'; if (p.loc === 'DONE') return p.out_station === '2B-PAL' ? 'GOOD 출하' : p.out_station === '2B-NG' ? 'NG 배출' : p.out_station === '2B-ISO' ? '격리 수거' : '완료'; var z = ST2Z[p.loc]; return z ? ZB[z].name : p.loc; }
function tlDetail(pid, stage) { var r = (TLB[pid] || []).filter(function (t) { return t.stage === stage; })[0]; return r ? r.detail : null; }
function getVar(n) { try { var v = G.replaceVariables ? G.replaceVariables('${' + n + '}') : ''; return v && v.indexOf('${') < 0 ? v : ''; } catch (e) { return ''; } }
var S = {};
// 단계는 주소(var-zone · var-pack · var-view · var-theme)에서 바로 읽음 — Grafana 변수는 주소에서 값이 빠져도 예전 값을 들고 있어서
function urlState() {
  var q = null; try { q = new URLSearchParams(window.location.search); } catch (e) { }
  function g(n) { var v = q ? q.get('var-' + n) : null; return v != null ? v : getVar(n); }
  return { zone: g('zone') || '', pack: g('pack') || '', view: g('view') || '', theme: g('theme') || '' };
}
function syncFromUrl(force) {
  var u = urlState(), key = [u.zone, u.pack, u.view, u.theme].join('|');
  if (force || el.dataset.seen === undefined || key !== el.dataset.seen) { el.dataset.zone = u.zone; el.dataset.pack = u.pack; el.dataset.view = u.view; if (u.theme) el.dataset.theme = u.theme; }
  el.dataset.seen = key;
}
syncFromUrl(false);
function svgOpen(w, h) { return '<svg width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '" xmlns="http://www.w3.org/2000/svg" font-family="Malgun Gothic" style="display:block">'; }
function T(x, y, s, sz, col, anc, w) { return '<text x="' + x + '" y="' + y + '" font-size="' + sz + '" fill="' + col + '" text-anchor="' + (anc || 'start') + '" font-weight="' + (w || 400) + '">' + esc(s) + '</text>'; }

// ── 틀: 왼쪽 메뉴 · 머리줄 ──
var ICON = {
  twin: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 8l9-5 9 5-9 5-9-5z"/><path d="M3 8v8l9 5 9-5V8"/><path d="M12 13v8"/></svg>',
  mon: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/></svg>',
  trace: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/></svg>',
  bell: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M6 16V11a6 6 0 0112 0v5l2 2H4l2-2z"/><path d="M10 20a2 2 0 004 0"/></svg>',
  db: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3"/></svg>' };
function rail() {
  var it = [['twin', '트윈', 'home', S.view !== 'data' ? 'on' : ''], ['db', '데이터', 'view:data', S.view === 'data' ? 'on' : ''], ['mon', '관제', 'link:/d/cellect-2b-main-bt', ''], ['trace', '추적', 'soon', 'soon'], ['bell', '알람', 'soon', 'soon']];
  return '<div class="rail"><div class="logo">2B</div>' + it.map(function (i) { return '<a data-go="' + i[2] + '" class="' + i[3] + '" title="' + (i[3] === 'soon' ? '준비 중' : i[1]) + '">' + ICON[i[0]] + '<span>' + i[1] + '</span></a>'; }).join('') + '</div>';
}
function topbar() {
  var th = THB[S.theme] || THEMES[0];
  var crumbs = S.view === 'data' ? ['<a data-go="view:data">데이터</a>', '<a class="cur">' + esc(th.grp) + ' · ' + esc(th.name) + '</a>'] : ['<a data-go="home" class="' + (!S.zone && !S.pack ? 'cur' : '') + '">라인 전체</a>'];
  var z = S.pack ? packZone(S.pack) : S.zone;
  if (z && S.view !== 'data') crumbs.push('<a data-go="zone:' + z + '" class="' + (!S.pack ? 'cur' : '') + '">' + esc(ZB[z].name) + '</a>');
  if (S.pack && S.view !== 'data') crumbs.push('<a class="cur">PACK ' + esc(PKB[S.pack].plc_no) + '</a>');
  var cnt = {}; ZONES.forEach(function (zz) { var s = zstate(zz); cnt[s] = (cnt[s] || 0) + 1; });
  var col = { idle: '#64748B', run: '#0E2233', warn: '#D97706', bad: '#DC2626', stop: '#334155', off: '#94A3B8' };
  var lg = ['idle', 'run', 'warn', 'bad', 'off'].map(function (k) { return '<span class="lg"><i style="color:' + col[k] + '">' + SN[k][0] + '</i>' + SN[k][1] + (cnt[k] ? ' <em>' + cnt[k] + '</em>' : '') + '</span>'; }).join('');
  return '<div class="top"><div class="ttl"><small>CELLECT 2B · 후공정</small><b>디지털 트윈</b></div><div class="crumb">' + (S.view !== 'data' && (S.zone || S.pack) ? '<a data-go="up" class="back">‹ 뒤로</a>' : '') + crumbs.join('<span>›</span>') + '</div>' +
    '<div class="legend">' + lg + '</div><div class="meta"><span>라인 <b>' + esc(N.line_label || '—') + '</b></span><span>수신 <b>' + (FEEDW[N.feed_status] || '—') + ' · ' + ago(N.feed_age) + '</b></span><span>운전 <b>#' + esc(N.run_id) + '</b></span></div></div>';
}

// ── L1 평면 구성도(P&ID 느낌) ──
var SW = 1288, SH = 572;
function conv(x1, y1, x2, y2, bad) {   // 롤러 컨베이어(가로 · 세로)
  var hz = y1 === y2, w = 26, s = '', st = bad ? '#DC2626' : '#7B8EA3';
  if (hz) { var a = Math.min(x1, x2), b = Math.max(x1, x2); s += '<rect x="' + a + '" y="' + (y1 - w / 2) + '" width="' + (b - a) + '" height="' + w + '" rx="4" fill="#DCE5EE" stroke="' + st + '" stroke-width="' + (bad ? 2.5 : 1.2) + '"/>'; for (var x = a + 8; x < b - 4; x += 11) s += '<path d="M' + x + ' ' + (y1 - w / 2 + 4) + 'V' + (y1 + w / 2 - 4) + '" stroke="#A9B8C8" stroke-width="1.2"/>'; }
  else { var c = Math.min(y1, y2), d = Math.max(y1, y2); s += '<rect x="' + (x1 - w / 2) + '" y="' + c + '" width="' + w + '" height="' + (d - c) + '" rx="4" fill="#DCE5EE" stroke="' + st + '" stroke-width="' + (bad ? 2.5 : 1.2) + '"/>'; for (var y = c + 8; y < d - 4; y += 11) s += '<path d="M' + (x1 - w / 2 + 4) + ' ' + y + 'H' + (x1 + w / 2 - 4) + '" stroke="#A9B8C8" stroke-width="1.2"/>'; }
  return s;
}
function flow(x1, y1, x2, y2) { return '<path d="M' + x1 + ' ' + y1 + 'L' + x2 + ' ' + y2 + '" stroke="#0E2233" stroke-width="1.6" stroke-opacity=".55" marker-end="url(#fa)" fill="none"/>'; }
function tt(x, y, bad) { return '<circle cx="' + x + '" cy="' + y + '" r="30" fill="#E7EDF3" stroke="' + (bad ? '#DC2626' : '#7B8EA3') + '" stroke-width="' + (bad ? 2.5 : 1.4) + '"/><circle cx="' + x + '" cy="' + y + '" r="20" fill="none" stroke="#A9B8C8" stroke-width="1.2" stroke-dasharray="4 3"/><path d="M' + (x - 14) + ' ' + y + 'H' + (x + 14) + 'M' + x + ' ' + (y - 14) + 'V' + (y + 14) + '" stroke="#7B8EA3" stroke-width="1.2"/>'; }
function tag(x, y, lab, val, st) {   // 값 표(참고 그림의 작은 값 상자)
  var w = Math.max(78, 14 + String(val).length * 9.5, 14 + String(lab).length * 11);
  var bc = { bad: '#DC2626', warn: '#D97706', past: '#D9BE86', pastng: '#D8A4A7' }[st] || '#9DB0C3', vc = { bad: '#DC2626', warn: '#B45309', past: '#8A6420', pastng: '#9F3A40' }[st] || '#0E2233';
  return '<g><rect x="' + x + '" y="' + y + '" width="' + w + '" height="40" rx="4" fill="#FFFFFF" stroke="' + bc + '" stroke-width="' + (st ? 2 : 1.2) + '"/>' + T(x + 8, y + 14, lab, 11, '#64748B') + T(x + 8, y + 33, val, 15, vc, 'start', 700) + '</g>';
}
function npill(x, y, name, s) {   // 설비 이름표(남색) + 상태 칩
  var w = 16 + name.length * 13.2, cw = { idle: 44, run: 58, warn: 44, bad: 44, stop: 44, off: 70 }[s];
  var cf = { idle: '#F1F5F9', run: '#FFFFFF', warn: '#FEF3C7', bad: '#DC2626', stop: '#E2E8F0', off: '#FFFFFF' }[s], ct = { idle: '#475569', run: '#0E2233', warn: '#92400E', bad: '#FFFFFF', stop: '#1E293B', off: '#64748B' }[s];
  return '<g><rect x="' + x + '" y="' + y + '" width="' + (w + cw + 8) + '" height="26" rx="6" fill="#0E2233"/>' + T(x + 9, y + 18, name, 13, '#FFFFFF', 'start', 700) +
    '<rect x="' + (x + w) + '" y="' + (y + 4) + '" width="' + cw + '" height="18" rx="9" fill="' + cf + '"/>' + T(x + w + cw / 2, y + 17, SN[s][1], 11, ct, 'middle', 700) + '</g>';
}
function pbox(x, y, n, hot) { return '<g><rect x="' + (x - 9) + '" y="' + (y - 9) + '" width="18" height="18" rx="3" fill="' + (hot ? '#FCD9A8' : '#F2E6CC') + '" stroke="' + (hot ? '#D97706' : '#8B7349') + '" stroke-width="1.4"/>' + (n ? T(x, y + 24, n, 11, '#0E2233', 'middle', 700) : '') + '</g>'; }
function hit(id, x, y, w, h) { return '<g class="hit" data-go="zone:' + id + '"><rect class="hl" x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" rx="10" fill="rgba(0,0,0,0)" stroke="#0F766E" stroke-opacity="0" stroke-width="2" stroke-dasharray="6 5"/></g>'; }
function packsAt(loc) { return PK.filter(function (p) { return p.loc === loc; }); }
function scheme() {
  var st = {}; ZONES.forEach(function (z) { st[z.id] = zstate(z); });
  var s = svgOpen(SW, SH) + '<defs><marker id="fa" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1L9 5L1 9" fill="none" stroke="#0E2233" stroke-opacity=".7" stroke-width="1.6"/></marker>' +
    '<pattern id="gd" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#CBD5E1"/></pattern></defs>';
  s += '<rect width="' + SW + '" height="' + SH + '" fill="#F5F8FB"/><rect width="' + SW + '" height="' + SH + '" fill="url(#gd)"/>';
  s += '<rect x="640" y="14" width="620" height="176" rx="10" fill="#EAF0F6" stroke="#CBD5E1" stroke-dasharray="5 4"/>' + T(652, 34, '2층', 13, '#64748B', 'start', 700);
  s += T(24, SH - 16, '1층', 13, '#64748B', 'start', 700);
  // 입고
  s += conv(40, 420, 250, 420, st.IN === 'bad') + flow(60, 420, 236, 420);
  s += '<rect x="126" y="378" width="26" height="16" rx="3" fill="#475569"/><path d="M139 378v-12M131 362a11 11 0 0116 0M127 357a17 17 0 0124 0" stroke="#475569" stroke-width="1.6" fill="none"/>' + T(160, 372, 'RFID ①', 11, '#475569', 'start', 700);
  // AS/RS: 크레인 A · 랙 24칸 · 크레인 B
  var rx0 = 306, ry0 = 232, cw = 28, rh = 56;
  s += '<path d="M280 228V474M520 228V474" stroke="#7B8EA3" stroke-width="5" stroke-linecap="round"/>';
  s += '<rect x="268" y="404" width="24" height="30" rx="3" fill="#94A3B8" stroke="#475569"/><rect x="508" y="404" width="24" height="30" rx="3" fill="#94A3B8" stroke="#475569"/>';
  var RB = {}; RK.forEach(function (r) { RB[r.slot] = r; });
  for (var r = 0; r < 4; r++) for (var c = 0; c < 6; c++) {
    var sl = (3 - r) * 6 + c + 1, x = rx0 + c * (cw + 2) + (c >= 3 ? 10 : 0), y = ry0 + r * (rh + 4), R = RB[sl] || {}, hot = !!R.hot, occ = !!R.packs, used = R.t != null;
    s += '<rect x="' + x + '" y="' + y + '" width="' + cw + '" height="' + rh + '" rx="2" fill="' + (occ ? '#F2E6CC' : used ? '#EEF2F6' : '#FFFFFF') + '" stroke="' + (hot ? '#D97706' : st.ASRS === 'bad' ? '#DC2626' : '#9DB0C3') + '" stroke-width="' + (hot ? 2 : 1) + '"/>';
    if (occ) s += T(x + cw / 2, y + rh / 2 + 4, String(R.packs).split(',')[0], 10, '#0E2233', 'middle', 700);
  }
  s += T(rx0 + 44, ry0 + 4 * (rh + 4) + 12, '4S', 11, '#64748B', 'middle') + T(rx0 + 3 * (cw + 2) + 10 + 44, ry0 + 4 * (rh + 4) + 12, '6S', 11, '#64748B', 'middle');
  s += flow(250, 420, 266, 420) + flow(534, 420, 552, 420);
  // 출고 → TT1 → 격리 레일(아래) / 메인 검사(오른쪽)
  s += conv(540, 420, 618, 420, false) + tt(650, 420, st.ISO === 'bad' || st.INSP === 'bad');
  s += conv(650, 452, 650, 540, st.ISO === 'bad') + flow(650, 455, 650, 530) + '<rect x="634" y="540" width="32" height="14" rx="3" fill="#94A3B8" stroke="#475569"/>';
  s += conv(682, 420, 966, 420, st.INSP === 'bad') + flow(700, 420, 950, 420);
  s += '<rect x="806" y="398" width="42" height="44" rx="5" fill="none" stroke="' + (st.INSP === 'bad' ? '#DC2626' : '#1D4ED8') + '" stroke-width="2.5"/><rect x="818" y="392" width="18" height="12" rx="2" fill="#1D4ED8"/>' + T(827, 386, 'ΔV · IR · °C', 11, '#1D4ED8', 'middle', 700);
  s += tt(998, 420, st.RT === 'bad');
  // 재검사(위) · 엘리베이터 쪽
  s += conv(998, 388, 998, 300, st.RT === 'bad') + conv(1012, 300, 1104, 300, st.RT === 'bad') + flow(998, 385, 998, 312) + flow(1012, 300, 1096, 300);
  s += '<rect x="1040" y="280" width="30" height="40" rx="5" fill="none" stroke="' + (st.RT === 'bad' ? '#DC2626' : '#1D4ED8') + '" stroke-width="2.2"/><rect x="1047" y="274" width="16" height="10" rx="2" fill="#1D4ED8"/>';
  s += conv(1030, 420, 1104, 420, false) + flow(1030, 420, 1098, 420);
  s += '<rect x="1110" y="92" width="58" height="360" rx="4" fill="#EEF2F6" stroke="' + (st.F2 === 'bad' ? '#DC2626' : '#7B8EA3') + '" stroke-width="1.6"/>';
  for (var k = 0; k < 6; k++) s += '<path d="M1110 ' + (92 + k * 60) + 'L1168 ' + (152 + k * 60) + 'M1168 ' + (92 + k * 60) + 'L1110 ' + (152 + k * 60) + '" stroke="#B4C2D1" stroke-width="1"/>';
  s += '<path d="M1139 430V112" stroke="#0E2233" stroke-opacity=".55" stroke-width="1.6" marker-end="url(#fa)"/>' + T(1180, 270, '엘리베이터', 12, '#475569', 'start', 700);
  // 2층 분류 → GOOD 팔레타이저(왼쪽) / NG 벨트(위)
  s += conv(810, 120, 1104, 120, st.F2 === 'bad') + flow(1096, 120, 820, 120);
  s += '<path d="M948 106l16 28" stroke="#0E2233" stroke-width="3"/>' + T(956, 154, '분류', 11, '#475569', 'middle', 700);
  s += conv(956, 66, 956, 106, false) + conv(970, 52, 1080, 52, false) + flow(970, 52, 1072, 52) + '<rect x="1084" y="38" width="30" height="28" rx="4" fill="#E2E8F0" stroke="#7B8EA3"/>' + T(1099, 30, 'NG', 11, '#9F3A40', 'middle', 700);
  s += '<rect x="700" y="86" width="96" height="68" rx="4" fill="#E2E8F0" stroke="#7B8EA3"/>';
  for (var q = 0; q < Math.min(4, num(L.c_pal) % 4 || (num(L.c_pal) ? 4 : 0)); q++) s += '<rect x="' + (708 + (q % 2) * 42) + '" y="' + (94 + Math.floor(q / 2) * 28) + '" width="36" height="24" rx="2" fill="#F2E6CC" stroke="#8B7349"/>';
  s += T(748, 172, '팔레타이저', 11, '#475569', 'middle', 700);
  // 지금 있는 팩(베이지 상자)
  packsAt('2B-IN').forEach(function (p, i) { s += pbox(200 - i * 30, 420, p.plc_no); });
  packsAt('2B-INSP').forEach(function (p, i) { s += pbox(827 - i * 30, 420, p.plc_no); });
  packsAt('2B-RT').forEach(function (p, i) { s += pbox(1055 - i * 30, 300, p.plc_no); });
  packsAt('2B-SORT').forEach(function (p, i) { s += pbox(1040 - i * 30, 120, p.plc_no); });
  packsAt('2B-ISO').forEach(function (p, i) { s += pbox(650, 500 - i * 30, p.plc_no, true); });
  // 이름표 · 값 표
  var lastIn = PK.length ? PK[PK.length - 1] : null;
  s += npill(40, 452, '입고 · RFID ①', st.IN) + tag(40, 300, '지나간 팩', num(L.c_in)) + tag(130, 300, '마지막 입고', lastIn ? lastIn.reg : '—');
  var tmax = mx(RK.map(function (r) { return r.t; })), hotN = RK.filter(function (r) { return r.hot; }).length;
  s += npill(300, 500, 'AS/RS · 크레인 2대', st.ASRS) + tag(300, 170, '보관', num(L.c_rack)) + tag(390, 170, '최고 온도', tmax == null ? '—' : tmax.toFixed(1) + ' °C', tmax != null && tmax > HOT ? 'past' : '');
  s += T(262, 222, '크레인 A', 11, '#475569', 'start', 700) + T(500, 222, '크레인 B', 11, '#475569', 'start', 700);
  s += npill(676, 526, '발열 격리', st.ISO) + tag(552, 470, '격리', num(L.c_iso), st.ISO === 'bad' ? 'bad' : num(L.c_iso) ? 'past' : '');
  var lt = TS.filter(function (t) { return t.station_code === '2B-INSP'; }).pop();
  s += npill(700, 452, '메인 검사', st.INSP) + tag(700, 330, '검사', num(L.c_insp)) + tag(790, 330, '최근', lt ? lt.plc_no + ' ' + lt.verdict_name : '—');
  s += npill(1012, 236, '재검사', st.RT) + tag(1012, 326, '재검 · 회복', num(L.c_rt) + ' · ' + num(N.retest_recovered));
  s += npill(810, 156 + 0, '2층 분류 · 출하', st.F2) + tag(656, 46, 'GOOD 출하', num(L.c_pal)) + tag(1124, 40, 'NG 배출', num(L.c_ng), num(L.c_ng) ? 'pastng' : '');
  // 누를 수 있는 구역(마우스를 올리면 청록 점선)
  s += hit('IN', 30, 290, 240, 200) + hit('ASRS', 255, 160, 290, 370) + hit('ISO', 548, 440, 160, 125) + hit('INSP', 676, 320, 300, 160) + hit('RT', 980, 228, 140, 140) + hit('F2', 646, 20, 610, 440 - 260);
  s += '<g class="hit" data-go="zone:F2"><rect class="hl" x="1102" y="84" width="150" height="376" rx="10" fill="rgba(0,0,0,0)" stroke="#0F766E" stroke-opacity="0" stroke-width="2" stroke-dasharray="6 5"/></g>';
  return s + '</svg>';
}

function pz(id) { return PK.filter(function (p) { return p.loc && ST2Z[p.loc] === id; }); }
// ── 그림(3판): 일러스트 규칙 — 외곽선 없음 · 면 밝기 3단(위 밝게 · 왼쪽 앞 중간 · 오른쪽 앞 어둡게) · 바닥 그림자 · 구역마다 떠 있는 흰 받침 ──
// 색: 남색 받침대 · 코발트 기계 몸체(+유리 · 화면) · 밝은 회색 구조 · 크림 팩. 빨강은 지금 문제인 구역에만(산업 기준), 주황 · 노랑은 안 씀(경고색과 겹침).
// 같은 그림을 라인 전체(L1)와 구역 상세(L2, 그 구역으로 확대 · 나머지는 흐리게)에 씀.
var PAL = {
  navy: ['#46557F', '#33416C', '#232F57'], cobalt: ['#7C93F5', '#5A73E3', '#4057C4'], light: ['#FBFCFE', '#E3E8F0', '#C9D2DE'],
  steel: ['#D9E0EA', '#B9C4D2', '#9AA8BA'], belt: ['#525C72', '#3F485C', '#2F3748'], cream: ['#FCF1D8', '#EED9B2', '#DCC193'],
  hot: ['#FFE1BF', '#F7C08A', '#E9A05E'], red: ['#FECACA', '#F87171', '#DC2626'], redsoft: ['#FEE2E2', '#FCA5A5', '#F87171'], wood: ['#E2CFA8', '#CDB385', '#B39868'] };
function Art(k) {
  var EX = [0.94, 0.30], EY = [-0.60, 0.36], EZ = 0.92, items = [], cur = '', lay = 0, BB = {}, all = { x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9 };
  function P(x, y, z) {
    var p = [(x * EX[0] + y * EY[0]) * k, (x * EX[1] + y * EY[1] - z * EZ) * k];
    [all, BB[cur]].forEach(function (b) { if (!b) return; if (p[0] < b.x0) b.x0 = p[0]; if (p[0] > b.x1) b.x1 = p[0]; if (p[1] < b.y0) b.y0 = p[1]; if (p[1] > b.y1) b.y1 = p[1]; });
    return p;
  }
  function pts(a) { return a.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' '); }
  function poly(a, f, extra) { return '<polygon points="' + pts(a) + '" fill="' + f + '"' + (extra || '') + '/>'; }
  function add(depth, svg, layer) { items.push({ d: depth + ((layer || 0) + lay) * 1000, z: cur, s: svg }); }
  function setLayer(n) { lay = n; }   // 발판 위 물건처럼 '위에 얹힌 것'은 층을 올려 나중에 그림
  function dep(x, y, z) { return x * EX[1] + y * EY[1] + z * 0.002; }
  function zone(id) { cur = id; if (id && !BB[id]) BB[id] = { x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9 }; }
  // 상자: 오른쪽 앞(+x) · 왼쪽 앞(+y) · 위 — 외곽선 없이 3단 밝기, 위 앞 모서리에 아주 옅은 밝은 선
  function box(x, y, z, w, d, h, c) {
    c = PAL[c] || c;
    var s = poly([P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)], c[2]) +
      poly([P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)], c[1]) +
      poly([P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)], c[0]);
    var a = P(x, y + d, z + h), b = P(x + w, y + d, z + h), e = P(x + w, y, z + h);
    s += '<path d="M' + a[0].toFixed(1) + ' ' + a[1].toFixed(1) + 'L' + b[0].toFixed(1) + ' ' + b[1].toFixed(1) + 'L' + e[0].toFixed(1) + ' ' + e[1].toFixed(1) + '" fill="none" stroke="#FFFFFF" stroke-opacity=".45" stroke-width="1"/>';
    add(dep(x + w / 2, y + d / 2, z), s);
  }
  // 원기둥(세로 축): 옆면은 방향에 따라 밝기, 위는 밝은 색
  function cyl(x, y, z, r, h, c, topc) {
    c = PAL[c] || c; var n = 22, s = '', top = [], i;
    for (i = 0; i < n; i++) { var a = Math.PI * 2 * i / n; top.push([x + r * Math.cos(a), y + r * Math.sin(a)]); }
    for (i = 0; i < n; i++) {
      var a0 = Math.PI * 2 * i / n, a1 = Math.PI * 2 * (i + 1) / n, nx = Math.cos((a0 + a1) / 2), ny = Math.sin((a0 + a1) / 2);
      if (nx * EX[1] + ny * EY[1] <= 0) continue;
      var p = top[i], q = top[(i + 1) % n];
      s += poly([P(p[0], p[1], z), P(q[0], q[1], z), P(q[0], q[1], z + h), P(p[0], p[1], z + h)], nx > 0.3 ? c[2] : c[1]);
    }
    s += poly(top.map(function (p) { return P(p[0], p[1], z + h); }), topc || c[0]);
    add(dep(x, y, z), s);
  }
  function shadow(x, y, w, d, op) { add(-9999 + dep(x, y, 0), poly([P(x + 0.25, y + 0.25, 0), P(x + w + 0.35, y + 0.25, 0), P(x + w + 0.35, y + d + 0.4, 0), P(x + 0.25, y + d + 0.4, 0)], '#1E2A52', ' fill-opacity="' + (op || 0.10) + '"')); }
  // 컨베이어: 다리(남색) + 몸통(밝은 회색 틀) + 벨트(짙은 회색) + 롤러 줄
  function conv(x, y, len, alongY, hl) {
    var W = 1.0, z = 0.85, s = '';
    if (!alongY) {
      [[x + 0.2, y + 0.15], [x + len - 0.35, y + 0.15], [x + 0.2, y + W - 0.3], [x + len - 0.35, y + W - 0.3]].forEach(function (l) { box(l[0], l[1], 0, 0.14, 0.14, z, 'navy'); });
      if (len > 4) box(x + len / 2, y + W - 0.3, 0, 0.14, 0.14, z, 'navy');
      box(x, y, z, len, W, 0.26, hl ? 'red' : 'light');
      var b = [P(x + 0.08, y + 0.12, z + 0.27), P(x + len - 0.08, y + 0.12, z + 0.27), P(x + len - 0.08, y + W - 0.12, z + 0.27), P(x + 0.08, y + W - 0.12, z + 0.27)];
      s = poly(b, hl ? '#B91C1C' : PAL.belt[0]);
      for (var i = 0.4; i < len - 0.2; i += 0.55) { var p = P(x + i, y + 0.12, z + 0.28), q = P(x + i, y + W - 0.12, z + 0.28); s += '<path d="M' + p[0].toFixed(1) + ' ' + p[1].toFixed(1) + 'L' + q[0].toFixed(1) + ' ' + q[1].toFixed(1) + '" stroke="' + (hl ? '#FCA5A5' : '#6B7489') + '" stroke-width="1"/>'; }
      add(dep(x + len / 2, y + W / 2, z) + 0.01, s);
      shadow(x, y, len, W);
    } else {
      [[x + 0.15, y + 0.2], [x + W - 0.3, y + 0.2], [x + 0.15, y + len - 0.35], [x + W - 0.3, y + len - 0.35]].forEach(function (l) { box(l[0], l[1], 0, 0.14, 0.14, z, 'navy'); });
      box(x, y, z, W, len, 0.26, hl ? 'red' : 'light');
      var b2 = [P(x + 0.12, y + 0.08, z + 0.27), P(x + W - 0.12, y + 0.08, z + 0.27), P(x + W - 0.12, y + len - 0.08, z + 0.27), P(x + 0.12, y + len - 0.08, z + 0.27)];
      s = poly(b2, hl ? '#B91C1C' : PAL.belt[0]);
      for (var j = 0.4; j < len - 0.2; j += 0.55) { var p2 = P(x + 0.12, y + j, z + 0.28), q2 = P(x + W - 0.12, y + j, z + 0.28); s += '<path d="M' + p2[0].toFixed(1) + ' ' + p2[1].toFixed(1) + 'L' + q2[0].toFixed(1) + ' ' + q2[1].toFixed(1) + '" stroke="' + (hl ? '#FCA5A5' : '#6B7489') + '" stroke-width="1"/>'; }
      add(dep(x + W / 2, y + len / 2, z) + 0.01, s);
      shadow(x, y, W, len);
    }
  }
  function turntable(x, y, hl) { cyl(x, y, 0, 0.32, 0.85, 'navy'); cyl(x, y, 0.85, 0.82, 0.24, hl ? 'red' : 'light', hl ? '#FECACA' : '#EEF2F7'); var c = P(x, y, 1.1); add(dep(x, y, 1.2) + 0.02, '<ellipse cx="' + c[0].toFixed(1) + '" cy="' + c[1].toFixed(1) + '" rx="' + (0.5 * k).toFixed(1) + '" ry="' + (0.28 * k).toFixed(1) + '" fill="none" stroke="' + (hl ? '#DC2626' : '#9AA8BA') + '" stroke-width="1.4" stroke-dasharray="4 3"/>'); shadow(x - 0.8, y - 0.8, 1.6, 1.6, 0.08); }
  // 문 모양 기계(RFID · 검사기 · 재검사기): 남색 기둥 + 코발트 머리 + 유리 · 작은 화면
  function gate(x, y, wy, h, hl, screen) {
    box(x, y - 0.35, 0, 0.24, 0.24, h, hl ? 'red' : 'navy'); box(x, y + wy + 0.1, 0, 0.24, 0.24, h, hl ? 'red' : 'navy');
    box(x - 0.1, y - 0.35, h, 0.44, wy + 0.7, 0.32, hl ? 'red' : 'cobalt');
    box(x - 0.05, y + wy / 2 - 0.25, h - 0.55, 0.34, 0.5, 0.55, hl ? 'red' : 'cobalt');
    if (screen) { var a = P(x + 0.34, y + wy / 2 - 0.15, h - 0.12), b = P(x + 0.34, y + wy / 2 + 0.2, h - 0.12), c = P(x + 0.34, y + wy / 2 + 0.2, h - 0.42), d = P(x + 0.34, y + wy / 2 - 0.15, h - 0.42);
      add(dep(x + 0.4, y + wy / 2, h) + 0.05, poly([a, b, c, d], '#0E1A3A') + '<path d="M' + ((a[0] + d[0]) / 2 + 2).toFixed(1) + ' ' + ((a[1] + d[1]) / 2).toFixed(1) + 'l' + ((b[0] - a[0]) * 0.6).toFixed(1) + ' ' + ((b[1] - a[1]) * 0.6).toFixed(1) + '" stroke="#5EEAD4" stroke-width="1.4"/>'); }
    shadow(x - 0.1, y - 0.35, 0.5, wy + 0.7, 0.08);
  }
  function packBox(x, y, z, hot) {
    box(x, y, z, 0.62, 0.48, 0.42, hot ? 'hot' : 'cream');
    var a = P(x + 0.31, y, z + 0.42), b = P(x + 0.31, y + 0.48, z + 0.42);
    add(dep(x + 0.31, y + 0.24, z) + 0.03, '<path d="M' + a[0].toFixed(1) + ' ' + a[1].toFixed(1) + 'L' + b[0].toFixed(1) + ' ' + b[1].toFixed(1) + '" stroke="' + (hot ? '#C2410C' : '#C9A56A') + '" stroke-width="2"/>');
  }
  // 구역 받침(떠 있는 흰 판): 두께 + 그림자, 문제 구역은 빨강, 누르는 곳
  function plate(id, poly2, bad) {
    var top = poly2.map(function (q) { return P(q[0], q[1], 0); }), bot = poly2.map(function (q) { return P(q[0], q[1], -0.22); }), s = '';
    s += poly(poly2.map(function (q) { return P(q[0] + 0.35, q[1] + 0.45, -0.22); }), '#1E2A52', ' fill-opacity=".10"');
    for (var i = 0; i < poly2.length; i++) {
      var j = (i + 1) % poly2.length, ex = poly2[j][0] - poly2[i][0], ey = poly2[j][1] - poly2[i][1], nx = ey, ny = -ex;
      if (nx * EX[1] + ny * EY[1] <= 0) continue;
      s += poly([top[i], top[j], bot[j], bot[i]], bad ? '#FCA5A5' : (Math.abs(nx) > Math.abs(ny) ? '#C9D2DE' : '#DDE3EC'));
    }
    s += '<polygon class="zf" points="' + pts(top) + '" fill="' + (bad ? '#FEE2E2' : '#FFFFFF') + '" stroke="' + (bad ? '#DC2626' : '#E2E8F0') + '" stroke-width="' + (bad ? 2.2 : 1) + '"/>';
    items.push({ d: -20000, z: id, s: '<g class="zh3" data-go="zone:' + id + '">' + s + '</g>' });
  }
  return { setLayer: setLayer, P: P, box: box, cyl: cyl, conv: conv, turntable: turntable, gate: gate, packBox: packBox, plate: plate, shadow: shadow, zone: zone, add: add, dep: dep, poly: poly,
    render: function (focus) {
      items.sort(function (a, b) { return a.d - b.d; });
      var out = '', open = null;
      items.forEach(function (it) { var dim = focus && it.z !== focus; out += dim ? '<g opacity=".16">' + it.s + '</g>' : it.s; });
      return out;
    }, BB: BB, all: all };
}
function sceneArt(focus) {
  var st = {}; ZONES.forEach(function (z) { st[z.id] = zstate(z); });
  var A = Art(26), bad = function (id) { return st[id] === 'bad'; };
  // 받침(구역)
  A.plate('IN', [[-0.7, -1.3], [6.7, -1.3], [6.7, 1.9], [-0.7, 1.9]], bad('IN'));
  A.plate('ASRS', [[6.4, -8.4], [11.0, -8.4], [11.0, 1.9], [6.4, 1.9]], bad('ASRS'));
  A.plate('ISO', [[12.0, 1.5], [14.4, 1.5], [14.4, 5.8], [12.0, 5.8]], bad('ISO'));
  A.plate('INSP', [[11.2, -4.9], [22.3, -4.9], [22.3, -2.7], [14.4, -2.7], [14.4, 1.3], [11.2, 1.3]], bad('INSP'));
  A.plate('RT', [[20.3, -7.3], [25.6, -7.3], [25.6, -5.0], [20.3, -5.0]], bad('RT'));
  A.plate('F2', [[17.0, -12.3], [29.3, -12.3], [29.3, -2.6], [22.5, -2.6], [22.5, -4.9], [25.8, -4.9], [25.8, -7.5], [17.0, -7.5]], bad('F2'));
  // 입고 + RFID 문
  A.zone('IN'); A.conv(0, 0, 6.2, false, bad('IN')); A.gate(3.0, 0, 1.0, 2.1, bad('IN'), true);
  // AS/RS: 랙(밝은 틀 · 선반 4단) + 크레인 A · B(남색 기둥 + 코발트 운반대) + 바닥 레일
  A.zone('ASRS');
  A.box(6.85, -8.0, 0, 0.12, 9.4, 0.08, 'navy'); A.box(10.2, -8.0, 0, 0.12, 9.4, 0.08, 'navy');
  [-7.6, -5.7, -3.8, -1.9, 0].forEach(function (y) { A.box(7.6, y, 0, 0.12, 0.12, 5.0, 'steel'); A.box(9.6, y, 0, 0.12, 0.12, 5.0, 'steel'); });
  for (var lv = 0; lv < 4; lv++) A.box(7.6, -7.6, 0.95 + lv * 1.05, 2.12, 7.72, 0.08, bad('ASRS') ? 'redsoft' : 'light');
  A.box(7.6, -7.6, 5.0, 2.12, 7.72, 0.1, 'steel');
  A.box(6.65, 0.35, 0, 0.42, 0.42, 5.6, bad('ASRS') ? 'red' : 'navy'); A.box(6.55, 0.25, 1.3, 0.62, 0.62, 0.5, bad('ASRS') ? 'red' : 'cobalt');
  A.box(10.0, 0.35, 0, 0.42, 0.42, 5.6, bad('ASRS') ? 'red' : 'navy'); A.box(9.9, 0.25, 2.4, 0.62, 0.62, 0.5, bad('ASRS') ? 'red' : 'cobalt');
  A.shadow(7.6, -7.6, 2.1, 7.7, 0.10);
  RK.forEach(function (r) {
    if (!r.packs && !r.hot) return;
    var col = (r.slot - 1) % 6, row = Math.floor((r.slot - 1) / 6), y = -7.3 + col * 1.25, z = 1.03 + row * 1.05;
    if (r.packs) A.packBox(8.35, y, z, r.hot); else A.box(7.8, y - 0.1, z, 1.7, 0.9, 0.03, 'hot');
  });
  // 출고 → TT1 → 격리(앞) · 검사 쪽(안)
  A.zone('INSP'); A.conv(10.6, 0, 1.9, false, false); A.turntable(13.2, 0.5, bad('INSP'));
  A.conv(12.7, -3.3, 3.2, true, bad('INSP')); A.turntable(13.2, -3.8, bad('INSP'));
  A.conv(14.0, -4.3, 6.6, false, bad('INSP')); A.gate(16.9, -4.3, 1.0, 2.4, bad('INSP'), true);
  A.turntable(21.3, -3.8, bad('INSP') || bad('RT'));
  A.zone('ISO'); A.conv(12.7, 1.4, 3.2, true, bad('ISO')); A.box(12.6, 4.7, 0, 1.2, 0.7, 1.35, bad('ISO') ? 'red' : 'navy'); A.box(12.7, 4.6, 1.35, 1.0, 0.5, 0.16, 'cobalt');
  // 재검사(안쪽 평행) + 재검사기
  A.zone('RT'); A.conv(20.8, -5.6, 1.1, true, bad('RT')); A.conv(20.8, -6.7, 4.7, false, bad('RT')); A.gate(23.0, -6.7, 1.0, 2.1, bad('RT'), true);
  // 엘리베이터 탑 + 2층(발판 · 분류 · 팔레타이저 · NG 벨트)
  A.zone('F2'); var bF = bad('F2');
  A.conv(22.1, -4.3, 4.3, false, bF);
  [[26.7, -7.6], [28.5, -7.6], [26.7, -3.5], [28.5, -3.5]].forEach(function (q) { A.box(q[0], q[1], 0, 0.24, 0.24, 7.2, bF ? 'red' : 'navy'); });
  for (var lz = 1.6; lz < 7; lz += 1.8) { A.box(26.7, -7.6, lz, 2.04, 0.14, 0.14, 'navy'); A.box(26.7, -3.5, lz, 2.04, 0.14, 0.14, 'navy'); }
  A.box(26.95, -6.4, 4.35, 1.5, 1.8, 0.32, bF ? 'red' : 'cobalt');
  [[17.5, -11.6], [25.1, -11.6], [17.5, -8.0], [25.1, -8.0]].forEach(function (q) { A.box(q[0], q[1], 0, 0.16, 0.16, 4.2, 'steel'); });
  A.box(17.4, -11.7, 4.2, 8.0, 3.9, 0.16, 'light'); A.shadow(17.4, -11.7, 8.0, 3.9, 0.08);
  A.setLayer(1);
  A.box(19.2, -9.4, 4.36, 7.4, 1.0, 0.22, bF ? 'red' : 'light'); A.add(A.dep(22.5, -8.9, 4.6), A.poly([A.P(19.3, -9.3, 4.59), A.P(26.5, -9.3, 4.59), A.P(26.5, -8.5, 4.59), A.P(19.3, -8.5, 4.59)], bF ? '#B91C1C' : PAL.belt[0]));
  A.box(22.2, -9.5, 4.58, 0.16, 1.2, 0.5, 'navy');
  A.box(21.7, -11.6, 4.36, 1.0, 2.2, 0.22, 'light');
  A.box(17.8, -9.6, 4.36, 1.35, 1.35, 0.22, 'wood');
  A.box(17.6, -10.0, 4.36, 0.14, 0.14, 2.2, 'navy'); A.box(19.3, -10.0, 4.36, 0.14, 0.14, 2.2, 'navy'); A.box(17.6, -10.0, 6.56, 1.84, 0.14, 0.14, 'cobalt');
  var npal = num(L.c_pal) % 4 || (num(L.c_pal) ? 4 : 0);
  for (var q = 0; q < npal; q++) A.packBox(17.88 + (q % 2) * 0.64, -9.5 + Math.floor(q / 2) * 0.6, 4.58);
  A.setLayer(0);
  // 지금 있는 팩
  A.zone('IN'); pz('IN').forEach(function (p, i) { A.packBox(4.6 - i * 1.0, 0.26, 1.12); });
  A.zone('ISO'); pz('ISO').forEach(function (p, i) { A.packBox(12.88, 2.4 + i * 0.9, 1.12, true); });
  A.zone('INSP'); pz('INSP').forEach(function (p, i) { A.packBox(16.85 - i * 1.0, -4.04, 1.12); });
  A.zone('RT'); pz('RT').forEach(function (p, i) { A.packBox(22.6 - i * 1.0, -6.44, 1.12); });
  A.zone('F2'); A.setLayer(1); pz('F2').forEach(function (p, i) { A.packBox(23.8 - i * 1.0, -9.15, 4.6); }); A.setLayer(0);
  A.zone('');
  var anchorsW = {
    IN: { conv: [1.5, 0.5, 1.1], rfid: [3.1, 0.5, 2.3], pack: [4.9, 0.5, 1.5], next: [6.1, 0.5, 1.1] },
    ASRS: { ca: [6.85, 0.55, 4.2], rack: [8.6, -4.0, 5.1], cb: [10.2, 0.55, 4.2], hot: [8.6, -7.0, 1.2] },
    ISO: { rail: [13.2, 3.0, 1.1], tt: [13.2, 0.5, 1.1], rem: [13.2, 5.0, 1.4] },
    INSP: { head: [17.0, -3.8, 2.6], conv: [15.0, -3.8, 1.1], tt: [21.3, -3.8, 1.1], pack: [16.9, -3.8, 1.4] },
    RT: { head: [23.1, -6.2, 2.3], stop: [22.0, -6.2, 1.1], conv: [21.3, -6.2, 1.1], out: [25.3, -6.2, 1.1] },
    F2: { elev: [27.7, -5.5, 6.2], sort: [22.3, -8.9, 5.0], pal: [18.5, -9.0, 5.0], ng: [22.2, -10.8, 4.6] } };
  var labelsW = { IN: [1.5, 0.5, 2.4], ASRS: [8.6, -3.5, 5.6], ISO: [13.2, 3.6, 1.8], INSP: [17.8, -3.8, 3.0], RT: [24.6, -6.2, 1.6], F2: [21.0, -10.0, 5.2] };
  return { A: A, anchorsW: anchorsW, labelsW: labelsW, st: st };
}
function artSvg(focus, W, H, box) {   // box = [x, y, w, h] 그림을 넣을 칸
  var sc = sceneArt(focus), A = sc.A, body = A.render(focus), bb = focus && A.BB[focus] ? A.BB[focus] : A.all;
  var pad = focus ? 30 : 0, bw = bb.x1 - bb.x0 + 2 * pad, bh = bb.y1 - bb.y0 + 2 * pad, f = Math.min(box[2] / bw, box[3] / bh, focus ? 2.6 : 1.8);
  var tx = box[0] + (box[2] - bw * f) / 2 - (bb.x0 - pad) * f, ty = box[1] + (box[3] - bh * f) / 2 - (bb.y0 - pad) * f;
  function scr(w) { var p = A.P(w[0], w[1], w[2]); return [p[0] * f + tx, p[1] * f + ty]; }
  var svg = '<g transform="translate(' + tx.toFixed(1) + ' ' + ty.toFixed(1) + ') scale(' + f.toFixed(3) + ')">' + body + '</g>';
  var an = {}; if (focus) Object.keys(sc.anchorsW[focus]).forEach(function (k) { an[k] = scr(sc.anchorsW[focus][k]); });
  var lab = {}; Object.keys(sc.labelsW).forEach(function (k) { lab[k] = scr(sc.labelsW[k]); });
  return { svg: svg, an: an, lab: lab, st: sc.st };
}
function lineIso() {   // L1: 라인 전체 한 장 + 이름표
  var W = 1288, H = 572, r = artSvg(null, W, H, [20, 46, 1248, 500]), st = r.st;
  var labels = ZONES.map(function (z) {
    var s = st[z.id], p = r.lab[z.id], bad = s === 'bad', nm = z.id === 'F2' ? '2층 분류' : z.name.split(' · ')[0], val = num(L[z.c]);
    var showSt = s !== 'idle', w = 30 + nm.length * 14 + String(val).length * 9 + (showSt ? 58 : 0), x = p[0] - w / 2, y = p[1] - 46;
    var g = '<g class="lbl" data-go="zone:' + z.id + '" style="cursor:pointer">';
    if (bad) g += '<circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="16" fill="none" stroke="#DC2626" stroke-width="3" class="pulse"/>';
    g += '<path d="M' + p[0].toFixed(1) + ' ' + (y + 30) + 'V' + p[1].toFixed(1) + '" stroke="' + (bad ? '#DC2626' : '#232F57') + '" stroke-width="1.5"/><circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="4.5" fill="#FFFFFF" stroke="' + (bad ? '#DC2626' : '#232F57') + '" stroke-width="2"/>';
    g += '<rect x="' + (x + 1).toFixed(1) + '" y="' + (y + 3).toFixed(1) + '" width="' + w + '" height="30" rx="15" fill="#1E2A52" opacity=".15"/>';
    g += '<rect x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" width="' + w + '" height="30" rx="15" fill="' + (bad ? '#DC2626' : '#FFFFFF') + '" stroke="' + (bad ? '#DC2626' : '#D5DEE7') + '"/>' +
      T(x + 15, y + 20, nm, 13, bad ? '#FFFFFF' : '#1E2A52', 'start', 700) + '<rect x="' + (x + 21 + nm.length * 14 - 4).toFixed(1) + '" y="' + (y + 6) + '" width="' + (String(val).length * 9 + 10) + '" height="18" rx="9" fill="' + (bad ? '#FFFFFF' : '#EEF2FF') + '"/>' +
      T(x + 21 + nm.length * 14 + String(val).length * 4.5 + 1, y + 19, val, 12, bad ? '#DC2626' : '#4057C4', 'middle', 700);
    if (showSt) { var cx = x + w - 58; g += '<rect x="' + cx.toFixed(1) + '" y="' + (y + 6) + '" width="48" height="18" rx="9" fill="' + (bad ? '#FFFFFF' : s === 'off' ? '#FFFFFF' : '#1E2A52') + '"' + (s === 'off' ? ' stroke="#94A3B8" stroke-dasharray="3 2"' : '') + '/>' + T(cx + 24, y + 19, SN[s][1].replace('수신 끊김', '끊김').replace('진행 중', '진행'), 11, bad ? '#DC2626' : s === 'off' ? '#64748B' : '#FFFFFF', 'middle', 700); }
    return g + '</g>';
  }).join('');
  var legend = '<g transform="translate(18 546)">' + [['#FCF1D8', '#DCC193', '지금 있는 팩'], ['#5A73E3', '#4057C4', '기계(측정 · 이송)'], ['#33416C', '#232F57', '기둥 · 받침'], ['#FEE2E2', '#DC2626', '지금 문제 구역']].map(function (k, i) {
    return '<rect x="' + (i * 150) + '" width="16" height="12" rx="3" fill="' + k[0] + '" stroke="' + k[1] + '"/>' + T(i * 150 + 22, 11, k[2], 12, '#475569'); }).join('') + '</g>';
  return svgOpen(W, H) + '<rect width="' + W + '" height="' + H + '" fill="#F3F6FA"/>' + r.svg + labels + legend + '</svg>';
}
function zoneView(id) {   // L2: 같은 그림을 이 구역으로 확대 + 매개변수 카드
  var W = 1288, H = 572, CW = 268, r = artSvg(id, W, H, [300, 24, 690, 500]), cards = zoneCards(id), st = zstate(ZB[id]);
  var pos = { LT: [16, 16], LB: [16, 318], RT: [W - CW - 16, 16], RB: [W - CW - 16, 318] }, lines = '';
  cards.forEach(function (c) {
    var p = pos[c[0]], a = r.an[c[4]]; if (!a) return;
    var sx = c[0][0] === 'L' ? p[0] + CW : p[0], sy = p[1] + 18;
    lines += '<path d="M' + sx + ' ' + sy + 'H' + (sx + (c[0][0] === 'L' ? 24 : -24)) + 'L' + a[0].toFixed(1) + ' ' + a[1].toFixed(1) + '" fill="none" stroke="#232F57" stroke-opacity=".55" stroke-width="1.4"/><circle cx="' + a[0].toFixed(1) + '" cy="' + a[1].toFixed(1) + '" r="5" fill="#FFFFFF" stroke="#232F57" stroke-width="2"/>';
  });
  var html = svgOpen(W, H) + '<rect width="' + W + '" height="' + H + '" fill="#F3F6FA"/>' + r.svg + lines + '</svg>';
  html += cards.map(function (c) { var p = pos[c[0]]; return pcard(p[0], p[1], c[1], c[2], c[0] === 'LT' ? st : '', c[3], st === 'bad' && c[0] === 'LT'); }).join('');
  html += '<div style="position:absolute;left:50%;bottom:14px;transform:translateX(-50%);display:flex;gap:8px;align-items:center;background:#FFFFFF;border:1px solid #D5DEE7;border-radius:999px;padding:5px 14px;font-size:12px;color:#64748B;white-space:nowrap;box-shadow:0 4px 12px rgba(30,42,82,.08)">' +
    sc(st) + '<b style="color:#0E2233;font-size:14px">' + esc(ZB[id].name) + '</b> 다른 구역: ' + ZONES.filter(function (z) { return z.id !== id; }).map(function (z) { return '<a data-go="zone:' + z.id + '" style="color:#0F766E;font-weight:700">' + esc(z.name.split(' · ')[0]) + '</a>'; }).join(' · ') + '</div>';
  return html;
}

function pcard(x, y, kind, title, st, rws, bad) {
  return '<div class="pcard' + (bad ? ' bad' : '') + '" style="left:' + x + 'px;top:' + y + 'px"><div class="pch ' + kind + '"><span>' + esc(title) + '</span>' + (st ? sc(st) : '') + '</div>' +
    rws.map(function (r) { return '<div class="pcr"><span>' + esc(r[0]) + '</span><b class="' + (r[2] || '') + '">' + escU(r[1]) + '</b></div>'; }).join('') + '</div>';
}
function zoneCards(id) {   // [카드 위치(L/R 위 · 아래), 종류, 제목, 줄들, 연결 이름]
  var st = zstate(ZB[id]), p4 = PK.filter(function (p) { return +p.pack_type === 4; }).length, p6 = PK.filter(function (p) { return +p.pack_type === 6; }).length;
  var now = ZB[id].now.map(function (k) { return chip(L[k]); }).filter(Boolean).join(' · ') || '—';
  var lastIn = PK.length ? PK[PK.length - 1] : null, lastV = lastIn ? (tlDetail(lastIn.pack_id, '입고 · RFID①') || '').split(' · ').pop() : '—';
  var c4 = CRB[4] || {}, c6 = CRB[6] || {};
  function lastTest(stc) { return TS.filter(function (t) { return t.station_code === stc; }).pop(); }
  function vc(t, k, kk) { var r = num(t[kk]); return r > 1 ? 'bad' : r > 0.8 ? 'warn' : ''; }
  if (id === 'IN') return [
    ['LT', 'k-eq', '입고 컨베이어', [['지나간 팩', num(L.c_in)], ['4S / 6S', p4 + ' / ' + p6], ['마지막 입고', lastIn ? lastIn.reg : '—']], 'conv'],
    ['RT', 'k-ms', 'RFID ① 리더', [['읽은 팩', num(L.c_in)], ['마지막', lastIn ? 'PACK ' + lastIn.plc_no : '—'], ['팩 전압', lastV || '—']], 'rfid'],
    ['LB', 'k-eq', '지금 컨베이어 위', [['팩', now], ['상태', SN[st][1]]], 'pack'],
    ['RB', 'k-in', '다음 구간 · AS/RS', [['입고 → 보관 평균', sec(avg(PK.map(function (p) { return p.to_storage_s; })))], ['가장 길었던', sec(mx(PK.map(function (p) { return p.to_storage_s; })))]], 'next']];
  if (id === 'ASRS') {
    var used = RK.filter(function (r) { return r.t != null; }).length, tmax = mx(RK.map(function (r) { return r.t; })), hotN = RK.filter(function (r) { return r.hot; }).length;
    var prio = TL.filter(function (t) { return t.stage === '우선 인출 (격리)'; }).length;
    return [
      ['LT', 'k-eq', '크레인 A · 입고', [['옮긴 팩', num(L.c_asa)], ['입고 → 보관 평균', sec(avg(PK.map(function (p) { return p.to_storage_s; })))]], 'ca'],
      ['RT', 'k-ms', '랙 24칸 · 보관 온도', [['쓴 칸', used + ' / 24'], ['지금 보관', chip(L.now_rack) || '—'], ['최고 온도', tmax == null ? '—' : tmax.toFixed(1) + ' °C', tmax != null && tmax > HOT ? 'warn' : ''], ['발열 칸', hotN, hotN ? 'warn' : '']], 'rack'],
      ['RB', 'k-eq', '크레인 B · 출고', [['꺼낸 팩', num(L.c_asb)], ['우선 인출(격리)', prio, prio ? 'warn' : '']], 'cb'],
      ['LB', 'k-in', '보관 시간 · 기준', [['평균 보관', sec(avg(PK.map(function (p) { return p.storage_s; })))], ['가장 길었던', sec(mx(PK.map(function (p) { return p.storage_s; })))], ['발열 기준', '> ' + HOT.toFixed(1) + ' °C']], 'hot']];
  }
  if (id === 'ISO') {
    var isoP = PK.filter(function (p) { return p.result === 'ISO'; }), li = isoP[isoP.length - 1], ltmp = li ? (tlDetail(li.pack_id, 'AS/RS 보관') || '').split(' · ').pop() : '—';
    var got = TL.filter(function (t) { return t.stage === '격리 수거'; }).length;
    return [
      ['LT', 'k-eq', '격리 레일', [['격리한 팩', num(L.c_iso), num(L.c_iso) ? 'warn' : ''], ['지금 레일 위', chip(L.now_iso) || '—']], 'rail'],
      ['RT', 'k-ms', '발열 판정', [['최근 격리', li ? 'PACK ' + li.plc_no : '—'], ['보관 온도', ltmp || '—', li ? 'warn' : ''], ['기준', '> ' + HOT.toFixed(1) + ' °C']], 'tt'],
      ['RB', 'k-in', '처리', [['사람이 할 일', 'HMI 수거 완료'], ['수거한 팩', got]], 'rem']];
  }
  if (id === 'INSP' || id === 'RT') {
    var stc = id === 'INSP' ? '2B-INSP' : '2B-RT', ts = TS.filter(function (t) { return t.station_code === stc; }), t = lastTest(stc) || {};
    var pass = ts.filter(function (r) { return r.verdict_name === 'PASS'; }).length, rtn = ts.filter(function (r) { return r.verdict_name === 'RETEST'; }).length;
    var cards = [
      ['RT', 'k-ms', (id === 'INSP' ? '검사기' : '재검사기') + ' · 최근 값', t.pack_id ? [['팩', 'PACK ' + t.plc_no + ' · ' + t.pack_type + 'S'], ['ΔV', t.dv_mv + ' mV', vc(t, 'dv_mv', 'dv_ratio')], ['IR', (+t.ir_mohm).toFixed(2) + ' mΩ', vc(t, 'ir_mohm', 'ir_ratio')], ['온도', (+t.temp_c).toFixed(1) + ' °C', vc(t, 'temp_c', 'temp_ratio')], ['판정', t.verdict_name, t.verdict_name === 'PASS' ? '' : 'warn']] : [['검사', '아직 없음']], 'head'],
      ['LT', 'k-eq', id === 'INSP' ? '메인 검사 라인' : '재검사 라인', [['검사', ts.length], ['PASS', pass], [id === 'INSP' ? 'RETEST' : 'NG', id === 'INSP' ? rtn : ts.length - pass, (id === 'INSP' ? rtn : ts.length - pass) ? 'warn' : ''], ['지금', chip(L[ZB[id].now[0]]) || '—']], 'conv'],
      ['LB', 'k-in', '판정 기준 · 4S / 6S', [['ΔV PASS', c4.dv_warn_mv + ' / ' + c6.dv_warn_mv + ' mV 이하'], ['ΔV NG', c4.dv_ng_mv + ' / ' + c6.dv_ng_mv + ' mV 초과'], ['IR PASS', (num(c4.ir_warn_uohm) / 1000).toFixed(2) + ' / ' + (num(c6.ir_warn_uohm) / 1000).toFixed(2) + ' mΩ'], ['온도 NG', '> ' + (num(c4.temp_ng_x10) / 10).toFixed(1) + ' °C']], id === 'INSP' ? 'pack' : 'stop']];
    if (id === 'INSP') cards.push(['RB', 'k-eq', '다음 · 턴테이블 2', [['출고 → 검사 평균', sec(avg(PK.map(function (p) { return p.to_test_s; })))], ['검사 → 출하 평균', sec(avg(PK.map(function (p) { return p.to_out_s; })))]], 'tt']);
    else cards.push(['RB', 'k-in', '재검사 규칙', [['재검 횟수', '최대 ' + num(c4.retest_limit) + '회'], ['재검 전 정치', '20 s'], ['회복(PASS)', num(N.retest_recovered)]], 'out']);
    return cards;
  }
  var ngc = {}; PK.filter(function (p) { return p.result === 'NG'; }).forEach(function (p) { ngc[p.ng_cause || '기타'] = (ngc[p.ng_cause || '기타'] || 0) + 1; });
  return [
    ['LT', 'k-eq', '엘리베이터', [['올린 팩', num(L.c_e1)], ['상태', SN[st][1]]], 'elev'],
    ['RT', 'k-eq', 'GOOD 팔레타이저', [['출하', num(L.c_pal)], ['검사 → 출하 평균', sec(avg(PK.map(function (p) { return p.to_out_s; })))]], 'pal'],
    ['LB', 'k-eq', '2층 분류', [['분류한 팩', num(L.c_sort)], ['지금', chip(L.now_sort) || '—']], 'sort'],
    ['RB', 'k-in', 'NG 배출', [['NG', num(L.c_ng), num(L.c_ng) ? 'warn' : ''], ['원인', Object.keys(ngc).map(function (k) { return k + ' ' + ngc[k]; }).join(' · ') || '—']], 'ng']];
}
// ── L3 팩 하나: 지나간 길 + 검사 값 ──
function packRoute() {
  var p = PKB[S.pack], tl = TLB[S.pack] || [], vis = {}, res = rkey(p), W = 1288, s = svgOpen(W, 560);
  tl.forEach(function (t) { if (t.station_code && ST2Z[t.station_code]) vis[ST2Z[t.station_code]] = t.at; });
  s = s.replace('style="display:block">', 'style="display:block"><defs><marker id="ra" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1L9 5L1 9" fill="none" stroke="#475569" stroke-width="1.6"/></marker></defs>');
  // ① 지나간 길: 구역 상자 + 구간 시간(상자 사이 위쪽)
  var nodes, segs, y = 46, NW = 150;
  if (res === 'ISO') { nodes = [['IN', '입고', 40], ['ASRS', 'AS/RS 보관', 360], ['ISO', '우선 인출 → 격리', 680], ['OUT', '격리 수거', 1000]]; segs = [['IN', 'ASRS', p.to_storage_s, '입고 → 보관'], ['ASRS', 'ISO', p.storage_s, '보관(발열)'], ['ISO', 'OUT', null, '']]; vis.OUT = p.out_at || (p.result ? '완료' : null); }
  else { nodes = [['IN', '입고', 40], ['ASRS', 'AS/RS 보관', 262], ['INSP', '메인 검사', 484], ['RT', '재검사', 706], ['F2', '2층 분류', 928], ['OUT', res === 'NG' ? 'NG 배출' : 'GOOD 출하', 1098]]; segs = [['IN', 'ASRS', p.to_storage_s, '입고 → 보관'], ['ASRS', 'INSP', p.storage_s, '보관'], ['INSP', 'RT', null, ''], ['RT', 'F2', null, ''], ['F2', 'OUT', null, '']]; vis.OUT = p.out_at || null; }
  var NX = {}; nodes.forEach(function (n) { NX[n[0]] = n[2]; });
  segs.forEach(function (g) {
    var a = NX[g[0]] + NW, b = NX[g[1]], on = vis[g[0]] && vis[g[1]];
    if (g[0] === 'INSP' && g[1] === 'RT' && !vis.RT) { b = NX.F2; on = vis.INSP && vis.F2; }   // 재검사 없이 바로 2층
    if (g[0] === 'RT' && g[1] === 'F2' && !vis.RT) return;
    s += '<path d="M' + (a + 4) + ' ' + (y + 30) + 'H' + (b - 6) + '" stroke="' + (on ? '#0E2233' : '#CBD5E1') + '" stroke-width="' + (on ? 2.4 : 1.6) + '"' + (on ? '' : ' stroke-dasharray="6 5"') + ' marker-end="url(#ra)" fill="none"/>';
    if (g[2] != null) s += T((a + b) / 2, y + 12, g[3], 11, '#64748B', 'middle') + T((a + b) / 2, y + 24, Math.round(g[2]) + 's', 12, '#0E2233', 'middle', 700);
  });
  nodes.forEach(function (n) {
    var on = !!vis[n[0]], last = n[0] === 'OUT' && on, skip = n[0] === 'RT' && !on && res !== 'ISO';
    var fill = last ? (res === 'NG' ? '#F6E7E8' : res === 'ISO' ? '#F7EEDD' : '#E8EDF2') : on ? '#FFFFFF' : '#F8FAFC', col = last ? (res === 'NG' ? '#9F3A40' : res === 'ISO' ? '#8A6420' : '#0E2233') : '#0E2233';
    s += '<rect x="' + n[2] + '" y="' + y + '" width="' + NW + '" height="60" rx="10" fill="' + fill + '" stroke="' + (on ? col : '#CBD5E1') + '" stroke-width="' + (on ? 2 : 1.2) + '"' + (on ? '' : ' stroke-dasharray="5 4"') + '/>' +
      T(n[2] + NW / 2, y + 26, n[1], 15, on ? col : '#94A3B8', 'middle', 700) + T(n[2] + NW / 2, y + 46, on ? vis[n[0]] : skip ? '거치지 않음' : '아직', 12, on ? '#475569' : '#94A3B8', 'middle');
    if (on && ZB[n[0]]) s += '<rect x="' + n[2] + '" y="' + y + '" width="' + NW + '" height="60" rx="10" fill="rgba(0,0,0,0)" data-go="zone:' + n[0] + '" style="cursor:pointer"/>';
  });
  // ② 시간 막대(이 팩이 어디서 시간을 썼나)
  var segT = [['입고 → 보관 이송', p.to_storage_s, '#5B7A99'], ['랙 보관', p.storage_s, '#0F766E'], ['출고 → 검사', p.to_test_s, '#7C93AB'], ['검사 · 재검', p.test_s, '#1D4ED8'], ['검사 → 끝', p.to_out_s, '#94A3B8']].filter(function (k) { return k[1] != null && +k[1] > 0; });
  var tot = segT.reduce(function (a, k) { return a + +k[1]; }, 0), gx = 40, gw = 1200, gy = 176;
  s += T(40, gy - 18, '시간 막대 · 이 팩이 시간을 쓴 곳', 14, '#0E2233', 'start', 700) + T(1240, gy - 18, '입고 → 끝 ' + sec(p.lead_s), 12, '#64748B', 'end', 700);
  var xx = gx;
  segT.forEach(function (k) { var w = tot ? gw * k[1] / tot : 0; s += '<rect x="' + xx.toFixed(1) + '" y="' + gy + '" width="' + Math.max(w - 2, 1).toFixed(1) + '" height="30" rx="4" fill="' + k[2] + '"/>' + (w > 70 ? T(xx + w / 2, gy + 20, Math.round(k[1]) + 's', 12, '#FFFFFF', 'middle', 700) : ''); xx += w; });
  segT.forEach(function (k, i) { s += '<rect x="' + (gx + i * 200) + '" y="' + (gy + 42) + '" width="10" height="10" rx="2" fill="' + k[2] + '"/>' + T(gx + i * 200 + 16, gy + 51, k[0] + ' ' + Math.round(k[1]) + 's', 12, '#334155'); });
  if (!segT.length) s += T(40, gy + 20, '시간 기록 없음', 12, '#94A3B8');
  // ③ 검사 값: NG 경계 대비(1.0 = 경계), 메인 · 재검 나란히
  var ts = TS.filter(function (r) { return r.pack_id === S.pack; }), c = CRB[+p.pack_type] || {}, ty0 = 290;
  var x0 = 150, Lw = 900, sx = function (v) { return x0 + Lw * Math.min(Math.max(v, 0), 1.3) / 1.3; };
  s += T(40, ty0, '검사 값 · NG 경계 대비', 14, '#0E2233', 'start', 700) + T(40, ty0 + 18, ts.length ? '점 = 검사 1회 · 진한 점 = 마지막 · 빨강 = 경계를 넘음' : '검사 전에 격리되어 검사 기록이 없습니다', 12, '#64748B');
  if (ts.length) {
    var top = ty0 + 40, bot = top + 3 * 46;
    [0, 0.5, 1].forEach(function (v) { s += '<path d="M' + sx(v) + ' ' + (top - 8) + 'V' + bot + '" stroke="' + (v === 1 ? '#9F3A40' : '#E2E8F0') + '" stroke-width="' + (v === 1 ? 2 : 1) + '"' + (v === 1 ? ' stroke-dasharray="6 4"' : '') + '/>' + T(sx(v), bot + 16, v === 1 ? 'NG 경계' : v === 0 ? '0' : '경계의 50%', 11, v === 1 ? '#9F3A40' : '#94A3B8', 'middle', v === 1 ? 700 : 400); });
    [['ΔV', 'dv_ratio', 'dv_mv', ' mV', 0, c.dv_ng_mv + ' mV'], ['IR', 'ir_ratio', 'ir_mohm', ' mΩ', 2, (num(c.ir_ng_uohm) / 1000).toFixed(2) + ' mΩ'], ['온도', 'temp_ratio', 'temp_c', ' °C', 1, (num(c.temp_ng_x10) / 10).toFixed(1) + ' °C']].forEach(function (k, i) {
      var yy = top + i * 46, xs = ts.map(function (r) { return sx(+r[k[1]]); }), xm = Math.max.apply(null, xs);
      s += T(x0 - 16, yy + 15, k[0], 15, '#0E2233', 'end', 700) + '<rect x="' + x0 + '" y="' + (yy + 2) + '" width="' + Lw + '" height="18" rx="9" fill="#EEF2F6"/>' + T(x0 + Lw + 16, yy + 15, '경계 ' + k[5], 12, '#64748B');
      ts.forEach(function (r, j) {
        var v = +r[k[1]], x = sx(v), left = ts.length > 1 && x < xm, col = v > 1 ? '#9F3A40' : j === ts.length - 1 ? '#0E2233' : '#94A3B8';
        s += '<circle cx="' + x + '" cy="' + (yy + 11) + '" r="8" fill="' + col + '" stroke="#FFFFFF" stroke-width="2"/>' + T(left ? x - 13 : x + 13, yy + 16, (r.station_code === '2B-RT' ? '재검 ' : '메인 ') + (+r[k[2]]).toFixed(k[4]) + k[3], 12, '#334155', left ? 'end' : 'start', 700);
      });
    });
    var lastT = ts[ts.length - 1], why = [];
    if (num(lastT.dv_ratio) > 1) why.push('ΔV ' + lastT.dv_mv + ' mV > ' + c.dv_ng_mv + ' mV');
    if (num(lastT.ir_ratio) > 1) why.push('IR ' + (+lastT.ir_mohm).toFixed(2) + ' mΩ > ' + (num(c.ir_ng_uohm) / 1000).toFixed(2) + ' mΩ');
    if (num(lastT.temp_ratio) > 1) why.push('온도 ' + (+lastT.temp_c).toFixed(1) + ' °C > ' + (num(c.temp_ng_x10) / 10).toFixed(1) + ' °C');
    s += T(40, bot + 46, '판정 근거: ' + (why.length ? why.join(' · ') + ' → ' + rtxt(p) : '모든 값이 경계 안 → ' + rtxt(p)), 13, why.length ? '#9F3A40' : '#334155', 'start', 700);
  }
  return s + '</svg>';
}
function packInfo() {
  var p = PKB[S.pack], rk = tlDetail(S.pack, 'AS/RS 보관') || '—', v = (tlDetail(S.pack, '입고 · RFID①') || '').split(' · ').pop() || '—';
  return '<div class="pnl" style="flex:1"><div class="ph"><b>팩 정보</b><span class="sub">' + esc(p.pack_id) + '</span><span class="sp"></span><span class="rs ' + rkey(p) + '">' + esc(rtxt(p)) + '</span></div>' +
    '<div style="padding:4px 0">' + [['종류', p.pack_type + 'S'], ['입고 · 전압', (p.reg || '—') + ' · ' + v], ['랙 칸 · 보관 온도', rk], ['보관 시간', sec(p.storage_s)], ['지금 위치', locName(p)], ['리드타임(입고 → 끝)', sec(p.lead_s)]].map(function (r) { return '<div class="pcr"><span>' + r[0] + '</span><b>' + escU(r[1]) + '</b></div>'; }).join('') + '</div></div>';
}

// ── 오른쪽: 요약 · 지금 문제 · 구역 상태 ──
function donut() {
  var d = [[num(N.good), '#475569', 'GOOD'], [num(N.ng), '#B4545A', 'NG'], [num(N.iso), '#B98A3A', '격리'], [num(N.in_process), '#CBD5E1', '진행 중']], tot = d.reduce(function (a, b) { return a + b[0]; }, 0) || 1;
  var r = 54, c = 2 * Math.PI * r, off = 0, s = svgOpen(140, 140) + '<circle cx="70" cy="70" r="' + r + '" fill="none" stroke="#EEF2F6" stroke-width="20"/>';
  d.forEach(function (k) { if (!k[0]) return; var Lg = c * k[0] / tot; s += '<circle cx="70" cy="70" r="' + r + '" fill="none" stroke="' + k[1] + '" stroke-width="20" stroke-dasharray="' + Lg + ' ' + (c - Lg) + '" stroke-dashoffset="' + (-off) + '" transform="rotate(-90 70 70)"/>'; off += Lg; });
  var low = N.yield_pct != null && +N.yield_pct < 85;
  s += T(70, 72, N.yield_pct == null ? '—' : (+N.yield_pct).toFixed(1) + '%', 22, low ? '#B45309' : '#0E2233', 'middle', 700) + T(70, 92, '수율', 12, '#64748B', 'middle') + '</svg>';
  var gap = N.yield_pct == null ? '' : (+N.yield_pct - 85).toFixed(1).replace('-', '−');
  return '<div class="pnl" style="flex:none"><div class="ph"><b>이 운전 · #' + esc(N.run_id) + '</b><span class="sub">' + esc(FO.started || '') + ' 시작 · 목표 수율 85%' + (low ? ' · ' + gap + '%p' : '') + '</span></div>' +
    '<div class="dn">' + s + '<div class="dls">' + d.map(function (k) { return '<div class="dl"><i style="background:' + k[1] + '"></i><span>' + k[2] + '</span><b>' + k[0] + '</b></div>'; }).join('') + '<div class="dl tot"><span>완료 / 투입</span><b>' + num(N.done) + ' / ' + num(N.packs_in) + '</b></div></div></div>' +
    '<div class="kp"><div><span>재검사</span><b>' + num(N.retested) + '</b></div><div><span>재검 회복</span><b>' + num(N.retest_recovered) + '</b></div><div><span>평균 보관</span><b>' + (N.avg_dwell_s == null ? '—' : Math.round(+N.avg_dwell_s) + 's') + '</b></div><div><span>평균 리드타임</span><b>' + sec(avg(PK.map(function (p) { return p.lead_s; }))) + '</b></div></div></div>';
}
function alertBox() {
  if (kind !== 'ALARM' && kind !== 'FEED') return '';
  var steps = [B.step1, B.step2, B.step3].filter(Boolean).map(function (s, i) { return '<div class="as"><em>' + (i + 1) + '</em>' + esc(s) + '</div>'; }).join('');
  var z = null; ZONES.forEach(function (zz) { if (zstate(zz) === 'bad') z = zz.id; });
  return '<div class="abox' + (stale ? ' feed' : '') + '"><div class="ah1"><span class="loc">' + esc(B.loc || '') + '</span><b>' + esc(B.what || '') + '</b></div><div class="who">' + esc(B.who || '') + '</div>' + steps +
    '<div class="am">' + esc([B.note, B.meta].filter(Boolean).join(' · ')) + '</div>' + (z && S.zone !== z ? '<a class="ago" data-go="zone:' + z + '">' + esc(ZB[z].name) + ' 상세 보기 ›</a>' : '') + '</div>';
}
function zoneStates() {
  return '<div class="pnl" style="flex:1"><div class="ph"><b>구역 상태</b><span class="sub">누르면 그 구역 상세</span></div><div class="zs">' + ZONES.map(function (z) {
    var s = zstate(z); return '<div class="zrw' + (s === 'bad' ? ' bad' : '') + '" data-go="zone:' + z.id + '"' + (S.zone === z.id ? ' style="background:#E6F2F1"' : '') + '><b>' + esc(z.name) + '</b>' + sc(s) + '<span class="n">' + num(L[z.c]) + '</span><span class="cv">›</span></div>';
  }).join('') + '</div></div>';
}
// ── 아래: 팩 표(펼치는 줄) · 구역 기록 · 팩 사건 · 알람 ──
var GRID_P = 'grid-template-columns:22px 64px 44px 120px 160px 90px 90px 90px 1fr';
function packTable(list, title, sub) {
  var cnt = { all: list.length, GOOD: 0, NG: 0, ISO: 0, RUN: 0 }; list.forEach(function (p) { cnt[rkey(p)]++; });
  var pf = S.pf || 'all', F = list.filter(function (p) { return pf === 'all' || rkey(p) === pf; });
  var chips = [['all', '전체', ''], ['GOOD', 'GOOD', ''], ['NG', 'NG', ' c-ng'], ['ISO', '격리', ' c-iso'], ['RUN', '진행 중', ' c-run']].map(function (c) { return '<a class="fc' + c[2] + (pf === c[0] ? ' on' : '') + '" data-pf="' + c[0] + '">' + c[1] + ' <b>' + cnt[c[0]] + '</b></a>'; }).join('');
  var hd = '<div class="tr hd" style="' + GRID_P + '"><span></span><span>팩</span><span>종류</span><span>판정</span><span>지금 · 마지막 위치</span><span>입고</span><span>끝</span><span>리드타임</span><span>보관</span></div>';
  var body = F.map(function (p) {
    var op = S.open === p.pack_id, tl = TLB[p.pack_id] || [];
    return '<div class="tr rw' + (op ? ' op' : '') + '" data-open="' + esc(p.pack_id) + '" style="' + GRID_P + '"><span class="ex">' + (op ? '▾' : '▸') + '</span><b>PACK ' + esc(p.plc_no) + '</b><span>' + esc(p.pack_type) + 'S</span><span class="rs ' + rkey(p) + '">' + esc(rtxt(p)) + '</span><span>' + esc(locName(p)) + '</span><span>' + esc(p.reg || '—') + '</span><span>' + esc(p.out_at || '—') + '</span><span>' + sec(p.lead_s) + '</span><span>' + sec(p.storage_s) + '</span></div>' +
      (op ? '<div class="trx"><div class="mini">' + tl.map(function (t, i) { return (i ? '<i>›</i>' : '') + '<span><b>' + esc(t.stage) + '</b> ' + esc(t.at) + (t.detail ? ' · ' + escU(t.detail) : '') + '</span>'; }).join('') + '</div><a class="go" data-go="pack:' + esc(p.pack_id) + '">PACK ' + esc(p.plc_no) + ' 자세히 보기 ›</a></div>' : '');
  }).join('');
  return '<div class="pnl"><div class="ph"><b>' + title + '</b><span class="sub">' + sub + '</span><span class="sp"></span><div class="fcs">' + chips + '</div></div><div class="tb">' + hd + (body || '<div class="empty">해당 팩 없음</div>') + '</div></div>';
}
function packEvents() {
  var tl = TLB[S.pack] || [], G2 = 'grid-template-columns:80px 160px 180px 1fr';
  return '<div class="pnl"><div class="ph"><b>PACK ' + esc(PKB[S.pack].plc_no) + ' · 사건 기록</b><span class="sub">시간 순 · 위치를 누르면 그 구역 상세</span></div><div class="tb"><div class="tr hd" style="' + G2 + '"><span>시각</span><span>단계</span><span>위치</span><span>내용</span></div>' +
    tl.map(function (t) { var z = ST2Z[t.station_code]; return '<div class="tr" style="' + G2 + '"><b>' + esc(t.at) + '</b><span>' + esc(t.stage) + '</span><span>' + (z ? '<a data-go="zone:' + z + '" style="color:#0F766E;font-weight:700">' + esc(ZB[z].name) + ' ›</a>' : '—') + '</span><span>' + escU(t.detail || '') + '</span></div>'; }).join('') + '</div></div>';
}
function alarms() {
  var isUn = function (a) { return a.unacked === true || a.unacked === 'true' || a.unacked === 1; };
  var un = AL.filter(isUn), ok = AL.filter(function (a) { return a.state === '복귀'; }), af = S.af || 'all', F = { all: AL, un: un, ok: ok }[af] || AL;
  var chips = [['all', '전체', AL.length, ''], ['un', '미확인', un.length, un.length ? ' c-un' : ''], ['ok', '복귀', ok.length, '']].map(function (c) { return '<a class="fc' + c[3] + (af === c[0] ? ' on' : '') + '" data-af="' + c[0] + '">' + c[1] + ' <b>' + c[2] + '</b></a>'; }).join('');
  var body = F.map(function (a, i) {
    var u = isUn(a), id = 'a' + (a.at_kst || '') + i, op = S.aopen === id, m = /PACK (\d+)/.exec(a.text || ''), pk = m ? PK.filter(function (p) { return String(p.plc_no) === m[1]; })[0] : null;
    var icol = a.state === '복귀' ? '#94A3B8' : a.shape === '◆' ? '#DC2626' : '#D97706';
    return '<div class="ar' + (u ? ' un' : '') + '" data-aopen="' + esc(id) + '"><span style="color:' + icol + '">' + esc(a.shape) + '</span><span>' + esc(a.at_kst) + '</span><span class="tx">' + esc(a.text) + '</span><span>' + esc(a.state) + '</span><span class="ck' + (u ? ' unk' : '') + '">' + esc(a.ack) + '</span></div>' +
      (op ? '<div class="ad">상태 ' + esc(a.state) + ' · 확인 ' + esc(a.ack) + (pk ? ' · <a data-go="pack:' + esc(pk.pack_id) + '">PACK ' + esc(pk.plc_no) + ' 기록 ›</a>' : '') + '</div>' : '');
  }).join('');
  return '<div class="pnl"><div class="ph"><b>알람</b><span class="sp"></span><div class="fcs">' + chips + '</div></div><div class="tb">' + (body || '<div class="empty">해당 알람 없음</div>') + '</div></div>';
}

// ── 데이터 화면: 받아 오는 데이터를 주제별로 골라 보기(왼쪽 주제 · 오른쪽 표) ──
var STR = rows('ST'), EVR = rows('EV'), CHR = rows('CH');
function f1(v, d) { return v == null || v === '' ? '—' : (+v).toFixed(d); }
var THEMES = [
  { grp: '생산 흐름', id: 'pack', name: '팩', src: 'post_pack · post_result', desc: '팩마다 종류 · 판정 · 지금 위치 · 리드타임', rows: function () { return PK; },
    cols: [['팩', function (r) { return 'PACK ' + r.plc_no; }, 90, 'b'], ['팩 ID', 'pack_id', 140], ['종류', function (r) { return r.pack_type + 'S'; }, 56], ['판정', function (r) { return rtxt(r); }, 110, 'rs'], ['지금 · 마지막 위치', function (r) { return locName(r); }, 160], ['입고', 'reg', 84], ['끝', 'out_at', 84], ['입고→보관 s', 'to_storage_s', 100, 'n'], ['보관 s', 'storage_s', 70, 'n'], ['리드타임 s', 'lead_s', 90, 'n']],
    filters: [['all', '전체'], ['GOOD', 'GOOD'], ['NG', 'NG'], ['ISO', '격리'], ['RUN', '진행 중']], ff: function (r, f) { return rkey(r) === f; },
    kpis: function (rs) { return [['팩', rs.length], ['GOOD', rs.filter(function (r) { return r.result === 'GOOD'; }).length], ['NG', rs.filter(function (r) { return r.result === 'NG'; }).length], ['격리', rs.filter(function (r) { return r.result === 'ISO'; }).length], ['평균 리드타임', sec(avg(rs.map(function (r) { return r.lead_s; })))]]; },
    go: function (r) { return 'pack:' + r.pack_id; } },
  { grp: '생산 흐름', id: 'move', name: '이동 기록', src: 'v_2b_pack_timeline', desc: '팩이 구역을 지날 때마다 한 줄(시간 순)', rows: function () { return TL.slice().sort(function (a, b) { return a.at < b.at ? -1 : a.at > b.at ? 1 : 0; }); },
    cols: [['시각', 'at', 84, 'b'], ['팩', function (r) { return PKB[r.pack_id] ? 'PACK ' + PKB[r.pack_id].plc_no : r.pack_id; }, 90], ['단계', 'stage', 160], ['구역', function (r) { var z = ST2Z[r.station_code]; return z ? ZB[z].name : '—'; }, 170], ['내용', 'detail', 0]],
    filters: [['all', '전체'], ['IN', '입고'], ['ASRS', 'AS/RS'], ['ISO', '격리'], ['INSP', '메인 검사'], ['RT', '재검사'], ['F2', '2층']], ff: function (r, f) { return ST2Z[r.station_code] === f; },
    kpis: function (rs) { var u = {}; rs.forEach(function (r) { u[r.pack_id] = 1; }); return [['기록', rs.length], ['팩', Object.keys(u).length], ['처음', rs.length ? rs[0].at : '—'], ['마지막', rs.length ? rs[rs.length - 1].at : '—']]; },
    go: function (r) { return 'pack:' + r.pack_id; } },
  { grp: '생산 흐름', id: 'store', name: '보관', src: 'v_2b_rack (post_storage)', desc: 'AS/RS 랙에 넣고 꺼낸 기록 · 보관 온도', rows: function () { return STR; },
    cols: [['팩', function (r) { return 'PACK ' + r.plc_no; }, 90, 'b'], ['칸', 'rack_slot', 50, 'n'], ['열 · 단', function (r) { return r.rack_col + '열 ' + r.rack_row + '단'; }, 90], ['넣음', 'stored', 84], ['꺼냄', 'retrieved', 84], ['보관 s', 'dwell_s', 80, 'n'], ['보관 온도 °C', function (r) { return f1(r.storage_temp_c, 1); }, 110, 'n'], ['발열', function (r) { return r.hot ? '발열(> ' + HOT.toFixed(1) + ' °C)' : '—'; }, 140, 'hot']],
    filters: [['all', '전체'], ['hot', '발열'], ['in', '보관 중']], ff: function (r, f) { return f === 'hot' ? !!r.hot : !r.retrieved; },
    kpis: function (rs) { return [['보관 기록', rs.length], ['평균 보관', sec(avg(rs.map(function (r) { return r.dwell_s; })))], ['최고 온도', f1(mx(rs.map(function (r) { return r.storage_temp_c; })), 1) + ' °C'], ['발열', rs.filter(function (r) { return r.hot; }).length], ['기준', '> ' + HOT.toFixed(1) + ' °C']]; } },
  { grp: '품질', id: 'test', name: '검사', src: 'v_2b_test (post_test)', desc: '메인 검사 · 재검사 측정값(ΔV · IR · 온도)과 판정', rows: function () { return TS; },
    cols: [['시각', 'at', 84, 'b'], ['팩', function (r) { return 'PACK ' + r.plc_no; }, 90], ['종류', function (r) { return r.pack_type + 'S'; }, 56], ['검사기', function (r) { return r.station_code === '2B-RT' ? '재검사' : '메인 검사'; }, 90], ['ΔV mV', 'dv_mv', 80, 'n'], ['IR mΩ', function (r) { return f1(r.ir_mohm, 2); }, 80, 'n'], ['온도 °C', function (r) { return f1(r.temp_c, 1); }, 80, 'n'], ['판정', 'verdict_name', 100, 'vd'], ['NG 경계 대비 최대', function (r) { return Math.round(100 * Math.max(num(r.dv_ratio), num(r.ir_ratio), num(r.temp_ratio))) + '%'; }, 140, 'rat']],
    filters: [['all', '전체'], ['main', '메인 검사'], ['rt', '재검사'], ['np', 'PASS 아님']], ff: function (r, f) { return f === 'main' ? r.station_code !== '2B-RT' : f === 'rt' ? r.station_code === '2B-RT' : r.verdict_name !== 'PASS'; },
    kpis: function (rs) { return [['검사', rs.length], ['PASS', rs.filter(function (r) { return r.verdict_name === 'PASS'; }).length], ['PASS 아님', rs.filter(function (r) { return r.verdict_name !== 'PASS'; }).length], ['평균 ΔV', f1(avg(rs.map(function (r) { return r.dv_mv; })), 0) + ' mV'], ['평균 온도', f1(avg(rs.map(function (r) { return r.temp_c; })), 1) + ' °C']]; },
    go: function (r) { return 'pack:' + r.pack_id; } },
  { grp: '품질', id: 'crit', name: '판정 기준', src: 'post_criteria', desc: '팩 종류별 PASS · 재검 · NG 경계(지금 쓰는 판)', rows: function () { return CR; },
    cols: [['종류', function (r) { return r.pack_type + 'S'; }, 70, 'b'], ['ΔV PASS ≤ mV', 'dv_warn_mv', 120, 'n'], ['ΔV NG > mV', 'dv_ng_mv', 110, 'n'], ['IR PASS ≤ mΩ', function (r) { return f1(num(r.ir_warn_uohm) / 1000, 2); }, 120, 'n'], ['IR NG > mΩ', function (r) { return f1(num(r.ir_ng_uohm) / 1000, 2); }, 110, 'n'], ['온도 NG > °C', function (r) { return f1(num(r.temp_ng_x10) / 10, 1); }, 120, 'n'], ['보관 발열 > °C', function (r) { return f1(num(r.storage_hot_x10) / 10, 1); }, 130, 'n'], ['재검 횟수', 'retest_limit', 90, 'n']],
    filters: [], kpis: function (rs) { return [['기준 판', rs.length], ['온도 NG', '> ' + f1(num((rs[0] || {}).temp_ng_x10) / 10, 1) + ' °C'], ['보관 발열', '> ' + HOT.toFixed(1) + ' °C'], ['재검', '최대 ' + num((rs[0] || {}).retest_limit) + '회']]; } },
  { grp: '운영 · 알람', id: 'alarm', name: '알람', src: 'alarm (v_2b_alarm_list)', desc: '발생 · 확인 · 복귀(ISA-18.2 순서: 미확인 먼저)', rows: function () { return AL; },
    cols: [['', 'shape', 30, 'shape'], ['시각', 'at_kst', 84, 'b'], ['내용', 'text', 0], ['상태', 'state', 80], ['확인', 'ack', 80]],
    filters: [['all', '전체'], ['un', '미확인'], ['ok', '복귀']], ff: function (r, f) { return f === 'un' ? (r.unacked === true || r.unacked === 'true') : r.state === '복귀'; },
    kpis: function (rs) { return [['알람', rs.length], ['미확인', rs.filter(function (r) { return r.unacked === true || r.unacked === 'true'; }).length], ['활성', rs.filter(function (r) { return r.state !== '복귀'; }).length], ['복귀', rs.filter(function (r) { return r.state === '복귀'; }).length]]; } },
  { grp: '운영 · 알람', id: 'event', name: '사건 일지', src: 'event_log', desc: '번역기가 보낸 원본 사건(순번 · 받은 지연 · 내용)', rows: function () { return EVR; },
    cols: [['순번', 'seq', 60, 'n'], ['시각', 'at', 84, 'b'], ['사건', 'event_type', 160, 'mono'], ['위치', 'station_code', 90], ['대상', 'entity_id', 130], ['지연 s', 'lag_s', 70, 'n'], ['내용', 'payload', 0, 'mono']],
    filters: [['all', '전체'], ['pack', '팩'], ['alarm', '알람'], ['run', '운전 · 라인']], ff: function (r, f) { var t = r.event_type || ''; return f === 'pack' ? t.indexOf('pack.') === 0 : f === 'alarm' ? t.indexOf('alarm.') === 0 : (t.indexOf('run.') === 0 || t.indexOf('line.') === 0 || t.indexOf('batch.') === 0); },
    kpis: function (rs) { var ty = {}; rs.forEach(function (r) { ty[r.event_type] = 1; }); var sq = rs.map(function (r) { return +r.seq; }), gap = sq.length ? Math.max.apply(null, sq) - sq.length : 0; return [['사건', rs.length], ['종류', Object.keys(ty).length], ['빠진 순번', Math.max(0, gap)], ['평균 지연', f1(avg(rs.map(function (r) { return r.lag_s; })), 1) + ' s'], ['최대 지연', f1(mx(rs.map(function (r) { return r.lag_s; })), 1) + ' s']]; } },
  { grp: '운영 · 알람', id: 'coll', name: '수집 상태', src: 'collector_health', desc: '번역기가 30초마다 남기는 상태(읽기 · 밀림 · 실패)', rows: function () { return CHR; },
    cols: [['보고', 'at', 84, 'b'], ['수집기', 'collector', 160], ['읽기', 'polls', 80, 'n'], ['사건', 'events', 80, 'n'], ['잃음', 'lost', 70, 'n'], ['밀림', 'outbox_pending', 70, 'n'], ['실패', 'outbox_dead', 70, 'n'], ['일지 지연 s', 'journal_lag_s', 100, 'n']],
    filters: [], kpis: function (rs) { return [['보고', rs.length], ['마지막', rs.length ? rs[0].at : '—'], ['밀림 최대', mx(rs.map(function (r) { return r.outbox_pending; })) || 0], ['실패', mx(rs.map(function (r) { return r.outbox_dead; })) || 0], ['수신', FEEDW[N.feed_status] || '—']]; } }];
var THB = {}; THEMES.forEach(function (t) { THB[t.id] = t; });
var GC = { '생산 흐름': '#0F766E', '품질': '#1D4ED8', '운영 · 알람': '#475569' };
function themeList() {
  var cur = THB[S.theme] ? S.theme : 'pack', last = '', h = '';
  THEMES.forEach(function (t) {
    if (t.grp !== last) { h += '<div class="thg">' + esc(t.grp) + '</div>'; last = t.grp; }
    h += '<a class="thm' + (cur === t.id ? ' on' : '') + '" data-go="theme:' + t.id + '"><span class="ic" style="background:' + GC[t.grp] + '">' + esc(t.name.slice(0, 1)) + '</span><span class="nm"><b>' + esc(t.name) + '</b><span>' + esc(t.desc) + '</span></span><span class="ct">' + t.rows().length + '</span></a>';
  });
  return '<div class="pnl"><div class="ph"><b>데이터 주제</b><span class="sub">운전 #' + esc(N.run_id) + ' 기준</span></div><div class="tb" style="padding-bottom:8px">' + h + '</div></div>';
}
function cellv(r, c) { var v = typeof c[1] === 'function' ? c[1](r) : r[c[1]]; return v == null || v === '' ? '—' : v; }
function themeView() {
  var t = THB[S.theme] || THEMES[0], all = t.rows(), df = S.df || 'all';
  var rs = df === 'all' || !t.ff ? all : all.filter(function (r) { return t.ff(r, df); });
  var chips = (t.filters || []).map(function (f) { var n = f[0] === 'all' ? all.length : all.filter(function (r) { return t.ff(r, f[0]); }).length; return '<a class="fc' + (df === f[0] ? ' on' : '') + '" data-df="' + f[0] + '">' + esc(f[1]) + ' <b>' + n + '</b></a>'; }).join('');
  var gridc = 'grid-template-columns:' + t.cols.map(function (c) { return c[2] ? c[2] + 'px' : 'minmax(0,1fr)'; }).join(' ');
  var hd = '<div class="tr hd" style="' + gridc + '">' + t.cols.map(function (c) { return '<span' + (c[3] === 'n' ? ' style="text-align:right"' : '') + '>' + esc(c[0]) + '</span>'; }).join('') + '</div>';
  var body = rs.map(function (r) {
    var g = t.go ? t.go(r) : '';
    return '<div class="tr' + (g ? ' rw' : '') + '"' + (g ? ' data-go="' + esc(g) + '"' : '') + ' style="' + gridc + '">' + t.cols.map(function (c) {
      var v = cellv(r, c), k = c[3] || '', st = '';
      if (k === 'n') st = ' style="text-align:right;font-variant-numeric:tabular-nums"';
      if (k === 'mono') st = ' style="font-family:Consolas,monospace;font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis"';
      if (k === 'rs') return '<span class="rs ' + rkey(r) + '">' + esc(v) + '</span>';
      if (k === 'vd') return '<span class="rs ' + (v === 'PASS' ? 'GOOD' : v === 'RETEST' ? 'ISO' : 'NG') + '">' + esc(v) + '</span>';
      if (k === 'hot') return '<span style="' + (r.hot ? 'color:#8A6420;font-weight:700' : 'color:#94A3B8') + '">' + esc(v) + '</span>';
      if (k === 'rat') { var pc = parseInt(v, 10); return '<span style="display:flex;align-items:center;gap:8px"><i style="flex:1;height:8px;border-radius:4px;background:#EEF2F6;position:relative;overflow:hidden"><i style="position:absolute;left:0;top:0;bottom:0;width:' + Math.min(100, pc / 1.3) + '%;background:' + (pc > 100 ? '#9F3A40' : '#64748B') + '"></i></i><b style="width:40px;text-align:right">' + esc(v) + '</b></span>'; }
      if (k === 'shape') return '<span style="color:' + (r.state === '복귀' ? '#94A3B8' : r.shape === '◆' ? '#DC2626' : '#D97706') + '">' + esc(v) + '</span>';
      if (k === 'b') return '<b>' + esc(v) + '</b>';
      return '<span' + st + ' title="' + esc(v) + '">' + escU(v) + '</span>';
    }).join('') + '</div>';
  }).join('');
  var kp = t.kpis(rs).map(function (k) { return '<div><span>' + esc(k[0]) + '</span><b>' + esc(k[1]) + '</b></div>'; }).join('');
  return '<div class="pnl"><div class="ph"><span class="ic" style="width:26px;height:26px;border-radius:6px;background:' + GC[t.grp] + ';color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700">' + esc(t.name.slice(0, 1)) + '</span><b>' + esc(t.name) + '</b><span class="sub">' + esc(t.desc) + '</span><span class="sp"></span><span class="src">' + esc(t.src) + '</span></div>' +
    '<div class="dk">' + kp + '</div>' + (chips ? '<div class="fcs" style="padding:0 16px 10px">' + chips + '<span style="margin-left:auto;font-size:12px;color:#64748B;align-self:center">' + rs.length + '줄' + (t.go ? ' · 줄을 누르면 그 팩 화면' : '') + '</span></div>' : '') +
    '<div class="tb" style="border-top:1px solid #EDF1F5">' + hd + (body || '<div class="empty">해당 데이터 없음</div>') + '</div></div>';
}

// ── 그리기 ──
function host() { return el.closest('section') || el.parentElement; }
function fit() {
  var h = host(), fb = el.querySelector('.tw-fit'), pg = el.querySelector('.tw'); if (!h || !fb || !pg) return;
  var w = h.clientWidth, hh = h.clientHeight; if (!w || !hh) return;
  var s = Math.min(w / 1920, hh / 1080); pg.style.transform = 'scale(' + s + ')'; fb.style.width = Math.floor(1920 * s) + 'px'; fb.style.height = Math.floor(1080 * s) + 'px';
}
function render() {
  S = { zone: el.dataset.zone || '', pack: el.dataset.pack || '', view: el.dataset.view || '', theme: el.dataset.theme || 'pack', df: el.dataset.df || 'all', mode: el.dataset.mode || 'iso', af: el.dataset.af || 'all', pf: el.dataset.pf || 'all', open: el.dataset.open || '', aopen: el.dataset.aopen || '' };
  if (S.zone && !ZB[S.zone]) S.zone = '';
  if (S.pack && !PKB[S.pack]) S.pack = '';
  var c1, c2, c3, c4, wrap = 'content';
  if (S.view === 'data') { c1 = themeList(); c2 = themeView(); c3 = ''; c4 = ''; wrap = 'dcontent'; }
  else if (S.pack) {
    c1 = '<div class="pnl"><div class="ph"><b>PACK ' + esc(PKB[S.pack].plc_no) + ' · ' + esc(PKB[S.pack].pack_type) + 'S · 지나간 길</b><span class="sub">구역을 누르면 그 구역 상세</span><span class="sp"></span><span class="rs ' + rkey(PKB[S.pack]) + '" style="font-size:15px">' + esc(rtxt(PKB[S.pack])) + '</span></div><div class="pb">' + packRoute() + '</div></div>';
    c2 = '<div class="col">' + alertBox() + packInfo() + '</div>';
    c3 = packEvents(); c4 = alarms();
  } else if (S.zone) {
    var z = ZB[S.zone];
    c1 = '<div class="pnl"><div class="ph"><b>' + esc(z.name) + ' · 설비 상세</b><span class="sub">카드 머리: 청록 = 설비 · 파랑 = 측정 · 회색 = 기준 · 정보</span><span class="sp"></span>' + sc(zstate(z)) + '</div><div class="pb">' + zoneView(S.zone) + '</div></div>';
    c2 = '<div class="col">' + alertBox() + zoneStates() + '</div>';
    var through = {}; TL.forEach(function (t) { if (z.st.indexOf(t.station_code) >= 0) through[t.pack_id] = 1; });
    c3 = packTable(PK.filter(function (p) { return through[p.pack_id]; }), '이 구역을 지난 팩', '줄을 누르면 지나간 길 · 자세히'); c4 = alarms();
  } else {
    var iso = S.mode !== 'plan';
    c1 = '<div class="pnl"><div class="ph"><b>' + (iso ? '라인 전체 · 입체' : '라인 구성도') + '</b><span class="sub">' + (iso ? '구역(바닥 · 이름표)을 누르면 상세 · 숫자 = 지나간 팩 · 베이지 상자 = 지금 있는 팩 · 빨강 = 지금 문제' : '설비를 누르면 구역 상세 · 값 표 = 이 운전 누적 · 베이지 상자 = 지금 있는 팩') + '</span><span class="sp"></span>' +
      '<div class="mtog"><a data-mode="iso" class="' + (iso ? 'on' : '') + '">입체</a><a data-mode="plan" class="' + (iso ? '' : 'on') + '">구성도</a></div></div><div class="pb">' + (iso ? lineIso() : scheme()) + '</div></div>';
    c2 = '<div class="col">' + donut() + (alertBox() || zoneStates()) + '</div>';
    c3 = packTable(PK, '이 운전의 팩 ' + PK.length + '개', '줄을 누르면 지나간 길'); c4 = alarms();
  }
  var keep = {}; el.querySelectorAll('.tb').forEach(function (t, i) { keep[i] = t.scrollTop; });
  el.innerHTML = '<div class="tw-fit"><div class="tw">' + rail() + topbar() + '<div class="' + wrap + '">' + c1 + c2 + c3 + c4 + '</div><div class="foot">' + esc(FO.info || '') + '</div></div></div>';
  if (el.dataset.keep === S.zone + S.pack + S.view + S.theme) el.querySelectorAll('.tb').forEach(function (t, i) { if (keep[i]) t.scrollTop = keep[i]; });
  el.dataset.keep = S.zone + S.pack + S.view + S.theme;
  fit();
}
el._twRender = render;
if (!el._twBound) {
  el._twBound = true;
  el.addEventListener('click', function (ev) {
    var a = ev.target.closest('[data-go],[data-pf],[data-af],[data-df],[data-mode],[data-open],[data-aopen]'); if (!a || !el.contains(a)) return;
    var Gs = el._twG || {};
    function go(zone, pack, view, theme) {
      el.dataset.zone = zone; el.dataset.pack = pack; el.dataset.view = view || ''; if (theme) el.dataset.theme = theme; el.dataset.open = ''; el.dataset.pf = 'all'; el.dataset.df = 'all';
      // 빈 값('')으로 남겨야 Grafana 변수도 비워짐(null로 빼면 예전 값이 남음). 단계 하나 = 뒤로 가기 한 번
      try { Gs.locationService && Gs.locationService.partial({ 'var-zone': zone || '', 'var-pack': pack || '', 'var-view': view || '', 'var-theme': view ? (el.dataset.theme || '') : '' }); } catch (e) { }
      el.dataset.seen = [zone || '', pack || '', view || '', view ? (el.dataset.theme || '') : ''].join('|');
    }
    var g = a.dataset.go;
    if (g) {
      if (g === 'home') go('', '');
      else if (g === 'up') { var cp = el.dataset.pack || ''; go(cp ? (el._twPackZone(cp) || '') : '', ''); }
      else if (g.indexOf('zone:') === 0) go(g.slice(5), '');
      else if (g.indexOf('pack:') === 0) go('', g.slice(5));
      else if (g === 'view:data') go('', '', 'data', el.dataset.theme || 'pack');
      else if (g.indexOf('theme:') === 0) go('', '', 'data', g.slice(6));
      else if (g.indexOf('link:') === 0) { try { Gs.locationService.push(g.slice(5) + '?var-run_id=' + encodeURIComponent(el._twRun || '')); } catch (e) { } return; }
      else return;
    } else if (a.dataset.pf) { el.dataset.pf = a.dataset.pf; el.dataset.open = ''; }
    else if (a.dataset.df) { el.dataset.df = a.dataset.df; }
    else if (a.dataset.mode) { el.dataset.mode = a.dataset.mode; }
    else if (a.dataset.af) { el.dataset.af = a.dataset.af; el.dataset.aopen = ''; }
    else if (a.dataset.open) { el.dataset.open = el.dataset.open === a.dataset.open ? '' : a.dataset.open; }
    else if (a.dataset.aopen) { el.dataset.aopen = el.dataset.aopen === a.dataset.aopen ? '' : a.dataset.aopen; }
    el._twRender();
  });
}
el._twG = G; el._twPackZone = packZone; el._twRun = getVar('run_id'); el._twSync = syncFromUrl;
if (!el._twPop) {   // 뒤로 · 앞으로 가기: 주소가 바뀌면 바로 다시 그림(새 데이터를 기다리지 않음)
  el._twPop = true;
  window.addEventListener('popstate', function () { setTimeout(function () { if (!document.body.contains(el)) return; el._twSync(false); el._twRender(); }, 60); });
}
render();
var ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(fit) : null; if (ro && host()) ro.observe(host());
return function () { if (ro) ro.disconnect(); };
