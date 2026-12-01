// 2B 디지털 트윈 뷰 — Business Text afterRender 코드(12-01 시제품).
// 3단계: 라인 전체(L1) → 구역(L2) → 팩 하나(L3). 단계는 대시보드 변수 zone · pack(주소 var-zone · var-pack)에 저장 → 뒤로 가기 · 링크 공유 가능.
// 배경 = Factory I/O 보강판 전체 화면(그림 자리 표시는 build_twin_bt.py가 data URI로 바꿔 넣음), 구역 다각형 = 발표 4쪽과 같은 좌표.
// 색 규칙(팀 공통): 정상 · 대기는 회색, 지금 문제인 곳만 빨강, 지난 일(NG · 격리)은 차분한 색. 파랑은 '누를 수 있음 · 고른 것'에만.
// 쿼리 refId: N 요약 · B 상태 띠 · L 라인 · R 랙 · T 검사 · A 알람 · P 팩 · TL 팩 이동 · F 운전 정보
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
var N = rows('N')[0], B = rows('B')[0] || {}, L = rows('L')[0] || {}, RK = rows('R'), TS = rows('T'), AL = rows('A'), PK = rows('P'), TL = rows('TL'), FO = rows('F')[0] || {};
if (!N) { el.innerHTML = '<div style="font:20px Malgun Gothic;color:#6B7280;padding:40px">운전을 고르세요 — 이 운전의 기록이 아직 없습니다</div>'; return; }

// ── 모양 값 ──
var C = { bg: '#F3F5F8', card: '#FFFFFF', line: '#E3E7ED', ink: '#111827', ink2: '#4B5563', ink3: '#9CA3AF', sel: '#2563EB', selBg: '#EFF4FF',
  red: '#C62F2E', redBg: '#FDECEC', amb: '#B45309', ambBg: '#FEF3C7', ng: '#B4545A', iso: '#A87B2D', good: '#374151', idle: '#9CA3AF' };
var W0 = 1920, H0 = 1079, IW = 1368, IH = Math.round(H0 * IW / W0), S0 = IW / W0;
var ZONES = [
  { id: 'IN', name: '입고 · RFID', st: ['2B-IN'], pts: [[85, 703], [382, 703], [382, 797], [85, 797]], an: [233, 750], card: [40, 868], hl: ['hl_in'], now: ['now_in'] },
  { id: 'ASRS', name: 'AS/RS · 크레인 2대', st: ['2B-ASA', '2B-RACK', '2B-ASB'], pts: [[275, 535], [598, 60], [726, 60], [800, 385], [728, 492], [702, 882], [456, 882]], an: [560, 330], card: [40, 175], hl: ['hl_asa', 'hl_rack', 'hl_asb'], now: ['now_rack'] },
  { id: 'ISO', name: '발열 격리', st: ['2B-ISO'], pts: [[836, 776], [918, 776], [918, 890], [834, 890]], an: [876, 833], card: [610, 905], hl: ['hl_iso'], now: ['now_iso'] },
  { id: 'INSP', name: '메인 검사', st: ['2B-INSP'], pts: [[870, 549], [1646, 549], [1646, 636], [870, 636]], an: [1258, 600], card: [1150, 770], hl: ['hl_insp'], now: ['now_insp'] },
  { id: 'RT', name: '재검사', st: ['2B-RT'], pts: [[1196, 455], [1646, 455], [1646, 541], [1196, 541]], an: [1420, 498], card: [870, 175], hl: ['hl_rt'], now: ['now_rt'] },
  { id: 'F2', name: '엘리베이터 · 2층 분류', short: '2층 분류 · 출하', st: ['2B-E1', '2B-SORT', '2B-PAL', '2B-NG'], pts: [[1334, 214], [1656, 214], [1656, 241], [1836, 241], [1836, 626], [1650, 626], [1650, 451], [1334, 451]], an: [1585, 330], card: [1466, 6], hl: ['hl_sort'], now: ['now_sort'] }];
var ZB = {}; ZONES.forEach(function (z) { ZB[z.id] = z; });
var ST2Z = {}; ZONES.forEach(function (z) { z.st.forEach(function (s) { ST2Z[s] = z.id; }); });
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
function escU(s) { return esc(s).replace(/(\d) (°C|mV|mΩ|s|V)(?=$|[ ·,)])/g, '$1&nbsp;$2'); }   // 숫자와 단위가 갈라지지 않게
function num(v) { return v == null || v === '' ? 0 : +v; }
function chip(v) { return v ? String(v).replace(/^●\s*/, '') : ''; }
function ago(s) { if (s == null) return '—'; s = Math.max(0, Math.round(+s)); return s < 120 ? s + '초 전' : s < 7200 ? Math.round(s / 60) + '분 전' : Math.round(s / 3600) + '시간 전'; }
var kind = B.kind || 'OK', stale = kind === 'FEED', estop = num(L.dim_line) === 1 && !stale;
var FEEDW = { RUNNING: '정상', IDLE: '정상', OFF: '꺼짐', STALE: '끊김', JOURNAL_STALE: '기록기 멈춤', FAILED: '전송 실패', BACKLOG: '밀림', NO_COLLECTOR: '없음' };

// ── 구역 상태 ──
var cnt = { IN: L.c_in, ASRS: L.c_rack, ISO: L.c_iso, INSP: L.c_insp, RT: L.c_rt, F2: L.c_sort };
function zstate(z) {
  if (stale) return 'off';
  if (z.hl.some(function (k) { return num(L[k]) === 1; })) return 'bad';
  if (estop) return 'stop';
  if (z.now.some(function (k) { return chip(L[k]); })) return 'run';
  return 'idle';
}
var SN = { idle: ['대기', '#F3F4F6', '#4B5563', '●'], run: ['진행 중', '#FFFFFF', '#111827', '◐'], bad: ['이상', C.redBg, C.red, '◆'], stop: ['정지', '#E5E7EB', '#374151', '■'], off: ['수신 끊김', '#F3F4F6', '#6B7280', '○'] };
function pill(s) { var v = SN[s]; return '<span class="pl" style="background:' + v[1] + ';color:' + v[2] + (s === 'run' ? ';border:1px solid #9CA3AF' : '') + '">' + v[3] + ' ' + v[0] + '</span>'; }

// ── 팩 · 이동 기록 ──
var PKB = {}; PK.forEach(function (p) { PKB[p.pack_id] = p; });
var TLB = {}; TL.forEach(function (t) { (TLB[t.pack_id] = TLB[t.pack_id] || []).push(t); });
function packZone(pid) { var t = TLB[pid] || [], z = null; t.forEach(function (r) { if (r.station_code && ST2Z[r.station_code]) z = ST2Z[r.station_code]; }); var p = PKB[pid]; if (p && p.loc && ST2Z[p.loc] && p.loc !== 'DONE') z = ST2Z[p.loc]; return z; }
function resultOf(p) { if (!p) return ['—', C.ink3]; if (p.result === 'GOOD') return ['GOOD', C.good]; if (p.result === 'NG') return ['NG' + (p.ng_cause ? ' · ' + p.ng_cause : ''), C.ng]; if (p.result === 'ISO') return ['격리', C.iso]; return ['진행 중', C.sel]; }

// ── 단계(주소 변수) ──
function getVar(n) { try { var v = G.replaceVariables ? G.replaceVariables('${' + n + '}') : ''; return v && v.indexOf('${') < 0 ? v : ''; } catch (e) { return ''; } }
var S = {};
// 주소 변수가 바뀌었을 때만(뒤로 가기 · 링크 · 처음 열 때) 주소 값을 따름. 그 밖에는 패널이 기억한 단계 유지(5초 새로 그리기에도)
var uz = getVar('zone'), up = getVar('pack');
if (el.dataset.seenZone === undefined || uz !== el.dataset.seenZone || up !== el.dataset.seenPack) { el.dataset.zone = uz; el.dataset.pack = up; }
el.dataset.seenZone = uz; el.dataset.seenPack = up;

function svgOpen(w, h, extra) { return '<svg width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '" xmlns="http://www.w3.org/2000/svg" font-family="Malgun Gothic"' + (extra || '') + '>'; }

// ── 머리줄 ──
function topbar() {
  var crumbs = ['<a data-go="home" class="' + (!S.zone && !S.pack ? 'cur' : '') + '">라인 전체</a>'];
  var z = S.pack ? packZone(S.pack) : S.zone;
  if (z) crumbs.push('<a data-go="zone:' + z + '" class="' + (!S.pack ? 'cur' : '') + '">' + esc(ZB[z].name) + '</a>');
  if (S.pack) crumbs.push('<a class="cur">PACK ' + esc(PKB[S.pack].plc_no) + '</a>');
  var cntS = {}; ZONES.forEach(function (zz) { var s = zstate(zz); cntS[s] = (cntS[s] || 0) + 1; });
  var legend = ['idle', 'run', 'bad', 'stop', 'off'].map(function (k) { return '<span class="lg"><b style="color:' + (k === 'bad' ? C.red : '#4B5563') + '">' + SN[k][3] + '</b> ' + SN[k][0] + (cntS[k] ? ' <em>' + cntS[k] + '</em>' : '') + '</span>'; }).join('');
  return '<div class="top"><div class="ttl"><b>Cellect 2B</b> 디지털 트윈</div><div class="crumb">' + (S.zone || S.pack ? '<a data-go="up" class="back">‹ 뒤로</a>' : '') + crumbs.join('<span>›</span>') + '</div>' +
    '<div class="legend">' + legend + '</div><div class="meta"><span>라인 <b>' + esc(N.line_label || '—') + '</b></span><span>수신 <b>' + (FEEDW[N.feed_status] || '—') + ' · ' + ago(N.feed_age) + '</b></span><span>운전 <b>#' + esc(N.run_id) + '</b></span></div></div>';
}
// ── 왼쪽 메뉴 ──
function rail() {
  var it = [['트윈', 'home', 1], ['관제', 'link:/d/cellect-2b-main-bt', 0], ['추적', 'soon', 0], ['알람', 'soon', 0], ['수집', 'soon', 0]];
  return '<div class="rail">' + it.map(function (i) { return '<a data-go="' + i[1] + '" class="' + (i[2] ? 'on' : '') + (i[1] === 'soon' ? ' soon' : '') + '" title="' + (i[1] === 'soon' ? '준비 중' : '') + '">' + i[0] + '</a>'; }).join('') + '</div>';
}
// ── 그림(배경 + 구역 + 카드) ──
function viewT() {   // 고른 구역으로 확대(이동 · 배율)
  var z = S.pack ? packZone(S.pack) : S.zone;
  if (!z) return { s: 1, x: 0, y: 0 };
  var p = ZB[z].pts, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  p.forEach(function (q) { x0 = Math.min(x0, q[0]); y0 = Math.min(y0, q[1]); x1 = Math.max(x1, q[0]); y1 = Math.max(y1, q[1]); });
  var pad = 140; x0 -= pad; y0 -= pad; x1 += pad; y1 += pad;
  var s = Math.max(1.15, Math.min(2.6, Math.min(W0 / (x1 - x0), H0 / (y1 - y0))));   // 세로로 긴 구역(AS/RS)도 축소는 안 함
  var cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  var tx = W0 / 2 - cx * s, ty = H0 / 2 - cy * s;
  tx = Math.min(0, Math.max(W0 - W0 * s, tx)); ty = Math.min(0, Math.max(H0 - H0 * s, ty));
  return { s: s, x: tx, y: ty };
}
function scene() {
  var V = viewT(), focus = S.pack ? packZone(S.pack) : S.zone;
  var poly = ZONES.map(function (z) {
    var s = zstate(z), on = focus === z.id, pp = z.pts.map(function (q) { return q.join(','); }).join(' ');
    var fill = s === 'bad' ? 'rgba(198,47,46,0.28)' : on ? 'rgba(37,99,235,0.10)' : 'rgba(255,255,255,0.001)';
    var stroke = s === 'bad' ? C.red : on ? C.sel : '#FFFFFF';
    var dim = focus && !on ? ' opacity="0.35"' : '';
    return '<polygon class="zp" data-go="zone:' + z.id + '" points="' + pp + '" fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + (s === 'bad' || on ? 6 : 3) + '" stroke-linejoin="round"' + (s === 'bad' || on ? '' : ' stroke-dasharray="14 10"') + dim + '/>';
  }).join('');
  var g = '<g class="zoomg" style="transform:translate(' + V.x + 'px,' + V.y + 'px) scale(' + V.s + ')">' +
    '<image href="__IMG__" x="0" y="0" width="' + W0 + '" height="' + H0 + '" class="hero"/>' + poly + '</g>';
  var cards = focus ? '' : ZONES.map(card).join('');
  var lines = focus ? '' : ZONES.map(function (z) {
    var cx = z.card[0] + 160, cy = z.card[1] + 75, a = z.an, s = zstate(z);
    var ex = Math.max(z.card[0], Math.min(z.card[0] + 320, a[0])), ey = a[1] > z.card[1] + 150 ? z.card[1] + 150 : a[1] < z.card[1] ? z.card[1] : cy;
    if (a[1] >= z.card[1] && a[1] <= z.card[1] + 150) ex = a[0] < z.card[0] ? z.card[0] : z.card[0] + 320;
    var col = s === 'bad' ? C.red : '#FFFFFF';
    return '<path d="M' + ex + ' ' + ey + 'L' + a[0] + ' ' + a[1] + '" stroke="#111827" stroke-opacity=".35" stroke-width="5" fill="none"/><path d="M' + ex + ' ' + ey + 'L' + a[0] + ' ' + a[1] + '" stroke="' + col + '" stroke-width="2.5" fill="none"/>' +
      '<circle cx="' + a[0] + '" cy="' + a[1] + '" r="9" fill="' + col + '" stroke="#111827" stroke-width="2"/>';
  }).join('');
  var tag = focus ? '<div class="ztag">' + pill(zstate(ZB[focus])) + '<b>' + esc(ZB[focus].name) + '</b><span>그림을 누르면 다른 구역으로 · 바깥 빈 곳을 누르면 라인 전체</span></div>' : '';
  return '<div class="scene" style="width:' + IW + 'px;height:' + IH + 'px">' + svgOpen(IW, IH, ' class="scn"') + '<g transform="scale(' + S0 + ')"><rect width="' + W0 + '" height="' + H0 + '" fill="#E5E7EB" data-go="home"/>' + g + '<g>' + lines + '</g></g></svg>' +
    '<div class="cards" style="transform:scale(' + S0 + ')">' + cards + '</div>' + tag + '</div>';
}
function card(z) {
  var s = zstate(z), now = z.now.map(function (k) { return chip(L[k]); }).filter(Boolean).join(' · ');
  var rowsH = [];
  if (z.id === 'IN') rowsH = [['지나간 팩', num(cnt.IN)], ['지금', now || '—'], ['마지막 입고', PK.length ? PK[PK.length - 1].reg : '—']];
  if (z.id === 'ASRS') { var mx = null; RK.forEach(function (r) { if (r.t != null && (mx == null || +r.t > mx)) mx = +r.t; }); rowsH = [['보관한 팩', num(cnt.ASRS)], ['지금 보관', now || '—'], ['최고 보관 온도', mx == null ? '—' : mx.toFixed(1) + ' °C']]; }
  if (z.id === 'ISO') { var lastIso = PK.filter(function (p) { return p.result === 'ISO'; }).pop(); rowsH = [['격리한 팩', num(cnt.ISO)], ['최근', lastIso ? 'PACK ' + lastIso.plc_no : '—'], ['지금', now || '—']]; }
  if (z.id === 'INSP') { var lt = TS.filter(function (t) { return t.station_code === '2B-INSP'; }).pop(); rowsH = [['검사한 팩', num(cnt.INSP)], ['지금', now || '—'], ['최근 판정', lt ? 'PACK ' + lt.plc_no + ' · ' + lt.verdict_name : '—']]; }
  if (z.id === 'RT') rowsH = [['재검사', num(cnt.RT)], ['회복(PASS)', num(N.retest_recovered)], ['지금', now || '—']];
  if (z.id === 'F2') rowsH = [['GOOD 출하', num(L.c_pal)], ['NG 배출', num(L.c_ng)], ['지금', now || '—']];
  return '<div class="zc' + (s === 'bad' ? ' bad' : '') + '" data-go="zone:' + z.id + '" style="left:' + z.card[0] + 'px;top:' + z.card[1] + 'px">' +
    '<div class="zh"><b>' + esc(z.short || z.name) + '</b>' + pill(s) + '</div>' + rowsH.map(function (r) { return '<div class="zr"><span>' + r[0] + '</span><b>' + esc(r[1]) + '</b></div>'; }).join('') + '</div>';
}
// ── 오른쪽: 운전 요약 · 알람 ──
function donut() {
  var d = [[num(N.good), '#4B5563', 'GOOD'], [num(N.ng), C.ng, 'NG'], [num(N.iso), C.iso, '격리'], [num(N.in_process), '#D1D5DB', '진행 중']], tot = d.reduce(function (a, b) { return a + b[0]; }, 0) || 1;
  var r = 58, c = 2 * Math.PI * r, off = 0, s = svgOpen(150, 150);
  s += '<circle cx="75" cy="75" r="' + r + '" fill="none" stroke="#EEF0F3" stroke-width="20"/>';
  d.forEach(function (k) { if (!k[0]) return; var L_ = c * k[0] / tot; s += '<circle cx="75" cy="75" r="' + r + '" fill="none" stroke="' + k[1] + '" stroke-width="20" stroke-dasharray="' + L_ + ' ' + (c - L_) + '" stroke-dashoffset="' + (-off) + '" transform="rotate(-90 75 75)"/>'; off += L_; });
  var y = N.yield_pct == null ? '—' : (+N.yield_pct).toFixed(1) + '%';
  s += '<text x="75" y="78" text-anchor="middle" font-size="26" font-weight="700" fill="' + (N.yield_pct != null && +N.yield_pct < 85 ? C.amb : C.ink) + '">' + y + '</text><text x="75" y="98" text-anchor="middle" font-size="13" fill="#6B7280">수율</text></svg>';
  var gap = N.yield_pct == null ? '' : (+N.yield_pct - 85).toFixed(1).replace('-', '−');
  s = '<div style="display:flex;flex-direction:column;align-items:center;gap:2px">' + s + '<span style="font-size:12px;font-weight:700;color:' + (N.yield_pct != null && +N.yield_pct < 85 ? C.amb : '#6B7280') + '">목표 85%' + (gap && +N.yield_pct < 85 ? ' · ' + gap + '%p' : gap ? ' 달성' : '') + '</span></div>';
  var leg = d.map(function (k) { return '<div class="dl"><i style="background:' + k[1] + '"></i><span>' + k[2] + '</span><b>' + k[0] + '</b></div>'; }).join('');
  return '<div class="box sum"><div class="bh"><b>이 운전 · #' + esc(N.run_id) + '</b><span>' + esc(FO.started || '') + ' 시작</span></div><div class="dn">' + s + '<div class="dls">' + leg + '<div class="dl tot"><span>완료 / 투입</span><b>' + num(N.done) + ' / ' + num(N.packs_in) + '</b></div></div></div>' +
    '<div class="sub3"><div><span>재검사</span><b>' + num(N.retested) + '</b></div><div><span>재검 회복</span><b>' + num(N.retest_recovered) + '</b></div><div><span>평균 보관</span><b>' + (N.avg_dwell_s == null ? '—' : Math.round(+N.avg_dwell_s) + '초') + '</b></div></div></div>';
}
function alarms() {
  var un = AL.filter(function (a) { return a.unacked === true || a.unacked === 'true' || a.unacked === 1; });
  var ok = AL.filter(function (a) { return a.state === '복귀'; });
  var F = { all: AL, un: un, ok: ok }[S.af] || AL;
  var chips = [['all', '전체', AL.length], ['un', '미확인', un.length], ['ok', '복귀', ok.length]].map(function (c) { return '<a data-af="' + c[0] + '" class="fc' + (S.af === c[0] ? ' on' : '') + (c[0] === 'un' && c[2] ? ' warn' : '') + '">' + c[1] + ' <b>' + c[2] + '</b></a>'; }).join('');
  var list = F.length ? F.map(function (a, i) {
    var on = a.unacked === true || a.unacked === 'true' || a.unacked === 1, id = 'a' + i + (a.at_kst || ''), op = S.open === id;
    var m = /PACK (\d+)/.exec(a.text || ''), pk = m ? PK.filter(function (p) { return String(p.plc_no) === m[1]; })[0] : null;
    return '<div class="ar' + (on ? ' un' : '') + (op ? ' op' : '') + '" data-open="' + esc(id) + '"><span class="sh">' + esc(a.shape) + '</span><span class="tm">' + esc(a.at_kst) + '</span><span class="tx">' + esc(a.text) + '</span><span class="stt">' + esc(a.state) + '</span><span class="ck' + (on ? ' unk' : '') + '">' + esc(a.ack) + '</span><span class="cv">' + (op ? '▴' : '▾') + '</span></div>' +
      (op ? '<div class="ad">상태 ' + esc(a.state) + ' · 확인 ' + esc(a.ack) + (pk ? ' · <a data-go="pack:' + esc(pk.pack_id) + '">PACK ' + esc(pk.plc_no) + ' 기록 보기 ›</a>' : '') + '</div>' : '');
  }).join('') : '<div class="empty">해당 알람 없음</div>';
  return '<div class="box al"><div class="bh"><b>알람</b><span>미확인 먼저 · 최신순 · ◆ 비상 ▲ 경고</span></div><div class="fcs">' + chips + '</div><div class="ah"><span></span><span>시각</span><span>내용</span><span>상태</span><span>확인</span><span></span></div><div class="alist">' + list + '</div></div>';
}
// ── 지금 문제 · 할 일(관제 화면 상태 띠와 같은 내용, 모든 단계 오른쪽 위) ──
function alertBox() {
  if (kind !== 'ALARM' && kind !== 'FEED') return '';
  var steps = [B.step1, B.step2, B.step3].filter(Boolean).map(function (s, i) { return '<div class="as"><em>' + (i + 1) + '</em>' + esc(s) + '</div>'; }).join('');
  var z = null; ZONES.forEach(function (zz) { if (zstate(zz) === 'bad') z = zz.id; });
  return '<div class="abox' + (stale ? ' feed' : '') + '"><div class="ah1"><span class="loc">' + esc(B.loc || '') + '</span><b>' + esc(B.what || '') + '</b></div><div class="who">' + esc(B.who || '') + '</div>' +
    '<div class="todo">할 일</div>' + steps + '<div class="am">' + esc([B.note, B.meta].filter(Boolean).join(' · ')) + '</div>' + (z && S.zone !== z ? '<a class="ago" data-go="zone:' + z + '">' + esc(ZB[z].name) + ' 보기 ›</a>' : '') + '</div>';
}
// ── 아래 띠(L1): 팩 칩 ──
function packStrip() {
  var ch = PK.map(function (p) { var r = resultOf(p); return '<a class="pk" data-go="pack:' + esc(p.pack_id) + '"><b>' + esc(p.plc_no) + '<small>' + esc(p.pack_type) + 'S · ' + esc(p.reg || '') + '</small></b><i style="color:' + r[1] + '">' + esc(r[0]) + '</i></a>'; }).join('');
  return '<div class="box strip"><div class="bh"><b>이 운전의 팩 ' + PK.length + '개</b><span>누르면 그 팩이 지나간 길 · 검사 값</span></div><div class="pks">' + (ch || '<div class="empty">아직 팩 없음</div>') + '</div></div>';
}
// ── 구역 상세(L2) ──
function zoneTiles(z) {
  var t = [];
  var tst = TS.filter(function (r) { return z.st.indexOf(r.station_code) >= 0; });
  if (z.id === 'IN') t = [['지나간 팩', num(cnt.IN)], ['4S', PK.filter(function (p) { return +p.pack_type === 4; }).length], ['6S', PK.filter(function (p) { return +p.pack_type === 6; }).length], ['지금', chip(L.now_in) || '—']];
  if (z.id === 'ASRS') t = [['보관한 팩', num(cnt.ASRS)], ['지금 보관', chip(L.now_rack) || '—'], ['평균 보관', N.avg_dwell_s == null ? '—' : Math.round(+N.avg_dwell_s) + '초'], ['발열 칸', RK.filter(function (r) { return r.hot; }).length]];
  if (z.id === 'ISO') t = [['격리', num(cnt.ISO)], ['지금 레일', chip(L.now_iso) || '—'], ['기준', '38.0 °C 넘으면'], ['처리', 'HMI 수거 완료']];
  if (z.id === 'INSP' || z.id === 'RT') { var pass = tst.filter(function (r) { return r.verdict_name === 'PASS'; }).length; t = [['검사', tst.length], ['PASS', pass], ['PASS 아님', tst.length - pass], ['지금', chip(L[z.now[0]]) || '—']]; }
  if (z.id === 'F2') t = [['2층 분류', num(L.c_sort)], ['GOOD 출하', num(L.c_pal)], ['NG 배출', num(L.c_ng)], ['지금', chip(L.now_sort) || '—']];
  var tilesH = t.map(function (k) { return '<div class="tl"><span>' + k[0] + '</span><b>' + esc(k[1]) + '</b></div>'; }).join('');
  if (z.id === 'INSP' || z.id === 'RT') return '<div class="box strip"><div class="bh"><b>' + esc(z.name) + ' · 이 운전</b><span>점 = 검사 1건 · 빨강 = NG 경계를 넘음</span></div><div style="display:flex;gap:18px"><div class="tiles" style="grid-template-columns:repeat(2,1fr);width:460px;flex:none">' + tilesH + '</div>' + ratioPlot(tst, 820) + '</div></div>';
  return '<div class="box strip"><div class="bh"><b>' + esc(z.name) + ' · 이 운전</b><span>숫자는 이 구역을 지나간 기준</span></div><div class="tiles">' + tilesH + '</div></div>';
}
function ratioPlot(ts, W) {   // ΔV · IR · 온도를 NG 경계 대비 비율로(1.0 = NG 경계)
  var x0 = 60, Lw = W - x0 - 20, sc = function (v) { return x0 + Lw * Math.min(Math.max(v, 0), 1.3) / 1.3; }, s = svgOpen(W, 132);
  [0, 0.5, 1].forEach(function (v) { s += '<path d="M' + sc(v) + ' 2V104" stroke="' + (v === 1 ? C.ng : '#E5E7EB') + '" stroke-width="' + (v === 1 ? 2 : 1) + '"' + (v === 1 ? ' stroke-dasharray="6 4"' : '') + '/><text x="' + sc(v) + '" y="122" text-anchor="middle" font-size="12" fill="' + (v === 1 ? C.ng : '#9CA3AF') + '">' + (v === 1 ? 'NG 경계' : v === 0 ? '0' : '50%') + '</text>'; });
  [['ΔV', 'dv_ratio'], ['IR', 'ir_ratio'], ['온도', 'temp_ratio']].forEach(function (k, i) {
    var y = 6 + i * 33; s += '<text x="' + (x0 - 12) + '" y="' + (y + 15) + '" text-anchor="end" font-size="14" font-weight="700" fill="#111827">' + k[0] + '</text><rect x="' + x0 + '" y="' + y + '" width="' + Lw + '" height="20" rx="10" fill="#F3F4F6"/>';
    ts.forEach(function (r) { var v = +r[k[1]]; if (isNaN(v)) return; s += '<circle cx="' + sc(v) + '" cy="' + (y + 10) + '" r="7" fill="' + (v > 1 ? C.ng : '#4B5563') + '" fill-opacity=".85" stroke="#fff" stroke-width="1.5"/>'; });
  });
  return s + '</svg>';
}
function rackGrid() {
  var cw = 60, chh = 30, g = 6, mid = 14, s = svgOpen(6 * cw + 5 * g + mid, 4 * (chh + g) + 18);
  var RB = {}; RK.forEach(function (r) { RB[r.slot] = r; });
  for (var r = 0; r < 4; r++) for (var c = 0; c < 6; c++) {
    var sl = (3 - r) * 6 + c + 1, x = c * (cw + g) + (c >= 3 ? mid : 0), y = r * (chh + g), R = RB[sl] || {}, occ = !!R.packs, hot = !!R.hot, used = R.t != null;
    var f = occ ? '#111827' : hot ? C.ambBg : used ? '#F3F4F6' : '#FFFFFF', st = occ ? '#111827' : hot ? C.iso : used ? '#9CA3AF' : '#E5E7EB';
    var lb = occ ? String(R.packs).replace(/,/g, '·') : used ? (+R.t).toFixed(1) + '°' : '';
    s += '<rect x="' + x + '" y="' + y + '" width="' + cw + '" height="' + chh + '" rx="5" fill="' + f + '" stroke="' + st + '" stroke-width="1.5"/>' + (lb ? '<text x="' + (x + cw / 2) + '" y="' + (y + 20) + '" text-anchor="middle" font-size="' + (lb.length > 5 ? 11 : 13) + '" font-weight="700" fill="' + (occ ? '#fff' : hot ? C.amb : '#374151') + '">' + esc(lb) + '</text>' : '');
  }
  s += '<text x="' + (1.5 * (cw + g)) + '" y="' + (4 * (chh + g) + 12) + '" text-anchor="middle" font-size="12" fill="#6B7280">4S</text><text x="' + (4.5 * (cw + g) + mid) + '" y="' + (4 * (chh + g) + 12) + '" text-anchor="middle" font-size="12" fill="#6B7280">6S</text></svg>';
  return '<div class="rk"><div class="rkh">랙 24칸 · 칸 = 최고 보관 °C · 검정 = 지금 보관 중</div>' + s + '</div>';
}
function zoneList(z) {
  var by = {};
  TL.forEach(function (t) { if (z.st.indexOf(t.station_code) >= 0) (by[t.pack_id] = by[t.pack_id] || []).push(t); });
  var ids = Object.keys(by).sort(function (a, b) { return num((PKB[a] || {}).plc_no) - num((PKB[b] || {}).plc_no); });
  var list = ids.map(function (id) {
    var p = PKB[id] || {}, r = resultOf(p), last = by[id][by[id].length - 1];
    return '<a class="zl" data-go="pack:' + esc(id) + '"><b>' + esc(p.plc_no) + '</b><span class="k">' + esc(p.pack_type) + 'S</span><span class="d">' + by[id].map(function (t) { return esc(t.stage) + (t.detail ? ' · ' + escU(t.detail) : ''); }).join('<br>') + '</span><span class="t">' + esc(last.at) + '</span><i style="color:' + r[1] + '">' + esc(r[0]) + '</i></a>';
  }).join('');
  return '<div class="box zlist"><div class="bh"><b>이 구역을 지난 팩 ' + ids.length + '개</b><span>누르면 팩 하나로</span></div>' + (z.id === 'ASRS' ? rackGrid() : '') + '<div class="zls">' + (list || '<div class="empty">아직 지나간 팩 없음</div>') + '</div></div>';
}
// ── 팩 하나(L3) ──
function packView() {
  var p = PKB[S.pack], r = resultOf(p), tl = (TLB[S.pack] || []).slice();
  var steps = tl.map(function (t, i) {
    var z = ST2Z[t.station_code], last = i === tl.length - 1;
    return '<div class="st' + (last ? ' last' : '') + '"><i></i><div><div class="sh"><b>' + esc(t.stage) + '</b><span>' + esc(t.at) + '</span></div>' + (t.detail ? '<div class="sd">' + escU(t.detail) + '</div>' : '') + (z ? '<a data-go="zone:' + z + '">' + esc(ZB[z].name) + ' 보기 ›</a>' : '') + '</div></div>';
  }).join('');
  return '<div class="box pv"><div class="bh"><b>PACK ' + esc(p.plc_no) + ' · ' + esc(p.pack_type) + 'S</b><span style="color:' + r[1] + ';font-weight:700">' + esc(r[0]) + '</span></div><div class="pid">' + esc(p.pack_id) + ' · 입고 ' + esc(p.reg || '—') + '</div><div class="steps">' + (steps || '<div class="empty">기록 없음</div>') + '</div></div>';
}
function packTests() {
  var t = TS.filter(function (r) { return r.pack_id === S.pack; });
  var W = 1300, x0 = 150, Lw = W - x0 - 60, sc = function (v) { return x0 + Lw * Math.min(Math.max(v, 0), 1.3) / 1.3; };
  var s = svgOpen(W, 150);
  [0, 0.5, 1].forEach(function (v) { s += '<path d="M' + sc(v) + ' 4V122" stroke="' + (v === 1 ? C.ng : '#E5E7EB') + '" stroke-width="' + (v === 1 ? 2 : 1) + '"' + (v === 1 ? ' stroke-dasharray="6 4"' : '') + '/><text x="' + sc(v) + '" y="140" text-anchor="middle" font-size="13" fill="' + (v === 1 ? C.ng : '#9CA3AF') + '">' + (v === 1 ? 'NG 경계' : v === 0 ? '0' : '경계의 50%') + '</text>'; });
  var rowsD = [['ΔV', 'dv_ratio', 'dv_mv', ' mV'], ['IR', 'ir_ratio', 'ir_mohm', ' mΩ'], ['온도', 'temp_ratio', 'temp_c', ' °C']];
  rowsD.forEach(function (k, i) {
    var y = 14 + i * 38; s += '<text x="' + (x0 - 16) + '" y="' + (y + 15) + '" text-anchor="end" font-size="15" font-weight="700" fill="#111827">' + k[0] + '</text><rect x="' + x0 + '" y="' + y + '" width="' + Lw + '" height="22" rx="11" fill="#F3F4F6"/>';
    var xs = t.map(function (r) { return sc(+r[k[1]]); }), xmax = Math.max.apply(null, xs.concat([-1e9]));
    t.forEach(function (r, j) { var v = +r[k[1]]; if (isNaN(v)) return; var x = sc(v), col = v > 1 ? C.ng : j === t.length - 1 ? '#111827' : '#9CA3AF';
      var left = t.length > 1 && x < xmax;   // 왼쪽 점은 글자를 왼쪽에
      s += '<circle cx="' + x + '" cy="' + (y + 11) + '" r="9" fill="' + col + '" stroke="#fff" stroke-width="2"/><text x="' + (left ? x - 14 : x + 14) + '" y="' + (y + 16) + '" font-size="13"' + (left ? ' text-anchor="end"' : '') + ' fill="#374151">' + (r.station_code === '2B-RT' ? '재검 ' : '메인 ') + esc((+r[k[2]]).toFixed(k[2] === 'dv_mv' ? 0 : k[2] === 'temp_c' ? 1 : 2)) + k[3] + '</text>'; });
  });
  s += '</svg>';
  return '<div class="box strip"><div class="bh"><b>검사 값 · 판정 기준 대비</b><span>' + (t.length ? '메인 ' + t.filter(function (r) { return r.station_code !== '2B-RT'; }).length + (t.some(function (r) { return r.station_code === '2B-RT'; }) ? ' + 재검 1' : '') + '회 · 검정 = 마지막' : '검사 전에 격리 · 검사 기록 없음') + '</span></div>' + (t.length ? s : '<div class="empty">이 팩은 검사 없이 격리되었습니다(보관 중 발열)</div>') + '</div>';
}

// ── 그리기: 누를 때마다 · 새 데이터가 올 때마다 이 함수로(가장 최근 데이터로 그리도록 el._twRender에 걸어 둠) ──
function host() { return el.closest('section') || el.parentElement; }
function fit() {
  var h = host(), fitBox = el.querySelector('.tw-fit'), page = el.querySelector('.tw'); if (!h || !fitBox || !page) return;
  var w = h.clientWidth, hh = h.clientHeight; if (!w || !hh) return;
  var s = Math.min(w / 1920, hh / 1080); page.style.transform = 'scale(' + s + ')'; fitBox.style.width = Math.floor(1920 * s) + 'px'; fitBox.style.height = Math.floor(1080 * s) + 'px';
}
function render() {
  S = { zone: el.dataset.zone || '', pack: el.dataset.pack || '', af: el.dataset.af || 'all', open: el.dataset.open || '' };
  if (S.zone && !ZB[S.zone]) S.zone = '';
  if (S.pack && !PKB[S.pack]) S.pack = '';
  var main = '', right = '';
  if (S.pack) { main = scene() + packTests(); right = alertBox() + packView() + alarms(); }
  else if (S.zone) { main = scene() + zoneTiles(ZB[S.zone]); right = alertBox() + zoneList(ZB[S.zone]); }
  else { main = scene() + packStrip(); right = alertBox() + donut() + alarms(); }
  var prevT = el.dataset.t || '', V = viewT(), nowT = 'translate(' + V.x + 'px,' + V.y + 'px) scale(' + V.s + ')';
  var sc0 = el.querySelector('.alist, .zls, .steps'), keepScroll = sc0 ? sc0.scrollTop : 0;
  el.innerHTML = '<div class="tw-fit"><div class="tw">' + topbar() + '<div class="body">' + rail() + '<div class="mainc">' + main + '</div><div class="rightc">' + right + '</div></div><div class="foot">' + esc(FO.info || '') + '</div></div></div>';
  var zg = el.querySelector('.zoomg');   // 구역으로 들어갈 때 확대가 부드럽게 이어지게
  if (zg && prevT && prevT !== nowT) { zg.style.transition = 'none'; zg.style.transform = prevT; zg.getBoundingClientRect(); zg.style.transition = 'transform .7s cubic-bezier(.3,.7,.2,1)'; requestAnimationFrame(function () { zg.style.transform = nowT; }); }
  el.dataset.t = nowT;
  var sc1 = el.querySelector('.alist, .zls, .steps'); if (sc1 && el.dataset.keep === S.zone + S.pack) sc1.scrollTop = keepScroll;
  el.dataset.keep = S.zone + S.pack;
  fit();
}
el._twRender = render;
// ── 누르기: 단계 이동은 주소 변수에도 남김(뒤로 가기 · 공유) ──
if (!el._twBound) {
  el._twBound = true;
  el.addEventListener('click', function (ev) {
    var a = ev.target.closest('[data-go],[data-af],[data-open]'); if (!a || !el.contains(a)) return;
    var Gs = el._twG || {};
    function go(zone, pack) {
      el.dataset.zone = zone; el.dataset.pack = pack; el.dataset.open = '';
      try { Gs.locationService && Gs.locationService.partial({ 'var-zone': zone || null, 'var-pack': pack || null }); } catch (e) { }
    }
    var g = a.dataset.go;
    if (g) {
      var curPack = el.dataset.pack || '';
      if (g === 'home') go('', '');
      else if (g === 'up') go(curPack ? (el._twPackZone(curPack) || '') : '', '');
      else if (g.indexOf('zone:') === 0) go(g.slice(5), '');
      else if (g.indexOf('pack:') === 0) go('', g.slice(5));
      else if (g.indexOf('link:') === 0) { try { Gs.locationService.push(g.slice(5) + '?var-run_id=' + encodeURIComponent(el._twRun || '')); } catch (e) { } return; }
      else return;
    } else if (a.dataset.af) { el.dataset.af = a.dataset.af; el.dataset.open = ''; }
    else if (a.dataset.open) { el.dataset.open = el.dataset.open === a.dataset.open ? '' : a.dataset.open; }
    el._twRender();
  });
}
el._twG = G; el._twPackZone = packZone; el._twRun = getVar('run_id');
render();
var ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(fit) : null; if (ro && host()) ro.observe(host());
return function () { if (ro) ro.disconnect(); };
