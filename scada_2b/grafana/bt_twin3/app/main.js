// 2B 디지털 트윈 3판 — Business Text afterRender 코드(12-01 v4).
// 화면: 첫 화면 = 몰입형(Blender 렌더 · 문제 설비 윤곽), 구역 상세 · 팩 · 데이터 = 단색 다크. 모든 화면에 같은 위 막대 하나(왼쪽 세로 메뉴 없음).
// 단계는 주소(var-zone · var-pack · var-view · var-theme)에 남김. '‹ 뒤로'는 실제로 지나온 순서대로(필터 · 스크롤까지 되살림).
// 알람 기준: 지금 활성 알람(v_2b_alarm_list)이 구역 상태 · 장면 강조 · 말풍선 · 사건 패널 · 알람 목록을 모두 정함(◆ = 알람 빨강, ▲ · ● = 경고 노랑). 깜빡임은 미확인만.
// 5초 갱신: 화면 틀은 그대로 두고 바뀐 칸만 다시 씀(같은 내용이면 손대지 않음) → 깜빡임 · 장면 이동 · 스크롤이 처음으로 돌아가지 않음.
// 색: 면 4단(바탕 #0A0F1C · 패널 #1A2438 · 카드 #26324B · 떠 있는 것 #34425F), 글자 3단(#F2F5FA · #A9B4C8 · #95A1B8),
//     종류(설비 청록 · 측정 남보라 · 기준/정보 슬레이트), 누를 수 있는 것 = 코발트 테두리 + '›', 상태색은 상태에만(늘 모양 + 글자). 지난 결과는 차분한 색.
// 글꼴: Pretendard(OFL · assets.py가 바이트를 넣음) — 처음 한 번 FontFace로 등록해 창에 남김, 대체 Malgun Gothic.
// 쿼리 refId(queries.py): N 요약 · B 상태 띠 · L 라인 · R 랙 · T 검사 · A 알람 · P 팩 · TL 팩 이동 · C 판정 기준 · F 운전 정보 · EV 사건 일지 · ST · CH(데이터 화면일 때만)
var el = context.element, G = context.grafana || {};
var SER = (context.panelData && context.panelData.series) || [];
var TW3 = window.__tw3 || (window.__tw3 = { v: '', u: {} });
var AV = '__AV__', AS = __ASSETS__;   // 이름 → data URI(빌더가 채움)
var SHAPES = __SHAPES__, OVI = __OVI__, OVZ = __OVZ__, ZSH = __ZSH__, FONTS = __FONTS__;
if (TW3.v !== AV) { for (var _k in TW3.u) { try { URL.revokeObjectURL(TW3.u[_k]); } catch (e) { } } TW3.u = {}; TW3.v = AV; }
function bytes(d) { var b = atob(d.slice(d.indexOf(',') + 1)), a = new Uint8Array(b.length); for (var k = 0; k < b.length; k++) a[k] = b.charCodeAt(k); return a; }
function A_(n) {   // 그림 하나를 처음 쓸 때 한 번만 풀어서 blob 주소로
  var u = TW3.u[n]; if (u) return u;
  var d = AS[n]; if (!d) return '';
  try { u = URL.createObjectURL(new Blob([bytes(d)], { type: d.slice(5, d.indexOf(';')) })); } catch (e) { u = d; }
  return (TW3.u[n] = u);
}
if (!TW3.font && typeof FontFace === 'function' && document.fonts) {   // Pretendard 400 · 600 · 700: 처음 한 번만 등록
  TW3.font = 1;
  Object.keys(FONTS).forEach(function (w) { try { document.fonts.add(new FontFace('Pretendard', bytes(FONTS[w]).buffer, { weight: w, style: 'normal' })); } catch (e) { } });
}
if (!TW3.vt) {   // 화면 전환(첫 화면 → 구역 상세 등): 짧은 확대 + 서서히. 5초 갱신 때는 쓰지 않음
  TW3.vt = 1;
  try {
    var _st = document.createElement('style');
    _st.textContent = '::view-transition-old(tw3){animation:tw3o .2s ease both}::view-transition-new(tw3){animation:tw3i .3s cubic-bezier(.2,.7,.2,1) both}' +
      '@keyframes tw3o{to{opacity:0}}@keyframes tw3i{from{opacity:0;transform:scale(1.035)}}';
    document.head.appendChild(_st);
  } catch (e) { }
}
function rows(ref) {
  var f = null;
  for (var i = 0; i < SER.length; i++) if (SER[i].refId === ref) { f = SER[i]; break; }
  if (!f || !f.fields || !f.fields.length) return [];
  var n = f.length != null ? f.length : f.fields[0].values.length, out = [];
  for (var r = 0; r < n; r++) { var o = {}; f.fields.forEach(function (fd) { o[fd.name] = fd.values.get ? fd.values.get(r) : fd.values[r]; }); out.push(o); }
  return out;
}
var N = rows('N')[0], B = rows('B')[0] || {}, L = rows('L')[0] || {}, RK = rows('R'), TS = rows('T'), AL = rows('A'), PK = rows('P'), TL = rows('TL'), CR = rows('C'), FO = rows('F')[0] || {};
var STR = rows('ST'), EVR = rows('EV'), CHR = rows('CH');
if (!N) { el.innerHTML = '<div style="font:24px Pretendard,\'Malgun Gothic\',sans-serif;color:#A9B4C8;padding:40px">운전을 고르세요 — 이 운전의 기록이 아직 없습니다</div>'; el._tw = null; return; }

// ── 공통 ──
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
function escU(s) { return esc(s).replace(/(\d) (°C|mV|mΩ|s|V)(?=$|[ ·,)])/g, '$1&nbsp;$2'); }
function num(v) { return v == null || v === '' ? 0 : +v; }
function chip(v) { return v ? String(v).replace(/^●\s*/, '') : ''; }
function ago(s) { if (s == null) return '—'; s = Math.max(0, Math.round(+s)); return s < 120 ? s + '초 전' : s < 7200 ? Math.round(s / 60) + '분 전' : Math.round(s / 3600) + '시간 전'; }
function sec(v) { return v == null || v === '' ? '—' : Math.round(+v) + 's'; }
function avg(a) { a = a.filter(function (v) { return v != null && v !== ''; }).map(Number); return a.length ? a.reduce(function (x, y) { return x + y; }, 0) / a.length : null; }
function mx(a) { a = a.filter(function (v) { return v != null && v !== ''; }).map(Number); return a.length ? Math.max.apply(null, a) : null; }
function f1(v, d) { return v == null || v === '' ? '—' : (+v).toFixed(d); }
function pad2(n) { n = Math.floor(n); return (n < 10 ? '0' : '') + n; }
function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
function tempOf(s) { var m = /(-?\d+(?:\.\d+)?)\s*°C/.exec(s || ''); return m ? (+m[1]).toFixed(1) + ' °C' : null; }
function lastPart(s) { return s ? String(s).split(' · ').pop() : ''; }
var kind = B.kind || 'OK', stale = kind === 'FEED', estop = num(L.dim_line) === 1 && !stale;
var FEEDW = { RUNNING: '정상', IDLE: '정상', OFF: '꺼짐', STALE: '끊김', JOURNAL_STALE: '기록기 멈춤', FAILED: '전송 실패', BACKLOG: '밀림', NO_COLLECTOR: '없음' };
var CRB = {}; CR.forEach(function (c) { CRB[+c.pack_type] = c; });
var HOT = CRB[4] ? num(CRB[4].storage_hot_x10) / 10 : 41;
var LASTRX = (function () {   // 수신 끊김: 숫자 · 칩은 이 시각 기준
  var m = /(\d{1,2}:\d{2}:\d{2})/.exec(B.who || ''); if (stale && m) return m[1];
  var d = new Date(Date.now() - num(N.feed_age) * 1000); return pad2(d.getHours()) + ':' + pad2(d.getMinutes()) + ':' + pad2(d.getSeconds());
})();

// ── 아이콘(24 격자 · 선 2) ──
var IC = {
  line: '<path d="M3 8l9-5 9 5-9 5-9-5z"/><path d="M3 8v8l9 5 9-5V8"/><path d="M12 13v8"/>',
  db: '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3"/>',
  mon: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
  scan: '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/><path d="M8 9v6M11 9v6M14 9v6M17 9v6"/>',
  shelf: '<path d="M4 3v18M20 3v18M4 9h16M4 15h16"/><path d="M7 6.5h4M13 12.5h4M7 18.5h4"/>',
  therm: '<path d="M10 13.5V5a2 2 0 0 1 4 0v8.5a4 4 0 1 1-4 0z"/><path d="M12 9v7"/>',
  gauge: '<path d="M3.5 17a8.5 8.5 0 1 1 17 0"/><path d="M12 17l4.5-5.5"/><path d="M6.5 17h1M16.5 17h1M12 8.5v1"/>',
  cycle: '<path d="M19.5 9A8 8 0 0 0 5.6 7.2"/><path d="M4.5 15a8 8 0 0 0 13.9 1.8"/><path d="M5 3v4.5h4.5M19 21v-4.5h-4.5"/>',
  up: '<path d="M12 19V5"/><path d="M6.5 10.5L12 5l5.5 5.5"/><path d="M5 21h14"/>',
  pack: '<rect x="3" y="7" width="16" height="10" rx="2"/><path d="M21 10.5v3"/><path d="M7.5 10v4M11.5 10v4"/>',
  route: '<circle cx="6" cy="18" r="2"/><circle cx="18" cy="6" r="2"/><path d="M8 18h7.5a3 3 0 0 0 0-6h-7a3 3 0 0 1 0-6H16"/>',
  ruler: '<rect x="2.5" y="8" width="19" height="8" rx="1.5"/><path d="M6.5 8v3M10.5 8v4.5M14.5 8v3M18.5 8v4.5"/>',
  bell: '<path d="M6 16v-5a6 6 0 0 1 12 0v5l2 2H4l2-2z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
  doc: '<path d="M6 3h9l4 4v14H6z"/><path d="M15 3v4h4"/><path d="M9 11h7M9 14.5h7M9 18h4"/>',
  signal: '<path d="M12 11v10"/><circle cx="12" cy="9" r="2"/><path d="M8.2 5.5a5.5 5.5 0 0 0 0 7M15.8 5.5a5.5 5.5 0 0 1 0 7M5.3 2.8a9.5 9.5 0 0 0 0 12.4M18.7 2.8a9.5 9.5 0 0 1 0 12.4"/>',
  conv: '<path d="M3 10h18v4H3z"/><circle cx="7" cy="18" r="1.5"/><circle cx="12" cy="18" r="1.5"/><circle cx="17" cy="18" r="1.5"/><path d="M9 6.5h6M12.5 4.5l2.5 2-2.5 2"/>',
  crane: '<path d="M5 21V3M19 21V3M5 7h14"/><path d="M12 7v5"/><rect x="9" y="12" width="6" height="5" rx="1"/>',
  rail: '<path d="M6 21L10 3M18 21L14 3M7.3 15h9.4M8.6 9h6.8"/>',
  pallet: '<rect x="5" y="3.5" width="14" height="5" rx="1"/><rect x="5" y="10" width="14" height="5" rx="1"/><path d="M3 18h18M5 18v3M12 18v3M19 18v3"/>',
  out: '<path d="M3 12h12"/><path d="M11 7l5 5-5 5"/><path d="M20 4v16"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
  list: '<path d="M10 6h10M10 12h10M10 18h10"/><path d="M3.5 6l1.5 1.5L7.5 5M3.5 12l1.5 1.5 2.5-2.5"/><circle cx="5" cy="18" r="1.2"/>',
  next: '<path d="M4 12h14"/><path d="M13 6l6 6-6 6"/>',
  ctl: '<path d="M5 4v6M5 14v6M12 4v2M12 10v10M19 4v10M19 18v2"/><circle cx="5" cy="12" r="2"/><circle cx="12" cy="8" r="2"/><circle cx="19" cy="16" r="2"/>',
  play: '<path d="M7 4.5v15l12-7.5z"/>', stop: '<rect x="5.5" y="5.5" width="13" height="13" rx="1.5"/>',
  lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 7.5-2"/>', reset: '<path d="M4 12a8 8 0 1 0 2.4-5.7"/><path d="M4 4v5h5"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/>', hand: '<path d="M7 11V5.5a1.5 1.5 0 0 1 3 0V11M10 10V4a1.5 1.5 0 0 1 3 0v6M13 10V5a1.5 1.5 0 0 1 3 0v7M16 11V8.5a1.5 1.5 0 0 1 3 0V14c0 4-3 7-7 7s-6-2.5-7-5l-1.5-3.5a1.5 1.5 0 0 1 2.6-1.4L7 13"/>',
  remote: '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M10 6.5h4M12 17.5h.01"/><circle cx="12" cy="11.5" r="2"/>',
  check: '<path d="M4.5 12.5l5 5 10-11"/>', x: '<path d="M6 6l12 12M18 6L6 18"/>' };
function ic(n, sz, cls) { sz = sz || 24; return '<svg class="ic' + (cls ? ' ' + cls : '') + '" width="' + sz + '" height="' + sz + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (IC[n] || '') + '</svg>'; }

// ── 구역 ── (공정 순서 1 ~ 6)
var ZONES = [
  { id: 'IN', no: 1, name: '입고 · RFID ①', sn: '입고', ic: 'scan', st: ['2B-IN'], hl: ['hl_in'], now: ['now_in'], c: 'c_in' },
  { id: 'ASRS', no: 2, name: 'AS/RS · 크레인 2대', sn: 'AS/RS', ic: 'shelf', st: ['2B-ASA', '2B-RACK', '2B-ASB'], hl: ['hl_asa', 'hl_rack', 'hl_asb'], now: ['now_rack'], c: 'c_rack' },
  { id: 'ISO', no: 3, name: '발열 격리', sn: '발열 격리', ic: 'therm', st: ['2B-ISO'], hl: ['hl_iso'], now: ['now_iso'], c: 'c_iso' },
  { id: 'INSP', no: 4, name: '메인 검사', sn: '메인 검사', ic: 'gauge', st: ['2B-INSP'], hl: ['hl_insp'], now: ['now_insp'], c: 'c_insp' },
  { id: 'RT', no: 5, name: '재검사', sn: '재검사', ic: 'cycle', st: ['2B-RT'], hl: ['hl_rt'], now: ['now_rt'], c: 'c_rt' },
  { id: 'F2', no: 6, name: '엘리베이터 · 2층 분류', sn: '2층 분류', ic: 'up', st: ['2B-E1', '2B-SORT', '2B-PAL', '2B-NG'], hl: ['hl_sort'], now: ['now_sort'], c: 'c_sort' }];
var ZB = {}; ZONES.forEach(function (z) { ZB[z.id] = z; });
var ST2Z = {}; ZONES.forEach(function (z) { z.st.forEach(function (s) { ST2Z[s] = z.id; }); });
var HLMAP = { hl_in: 'IN_RFID', hl_asa: 'ASRS_CRANE_A', hl_rack: 'ASRS_RACK', hl_asb: 'ASRS_CRANE_B', hl_iso: 'ISO_RAIL', hl_insp: 'INSP_STATION', hl_rt: 'RT_STATION', hl_sort: 'F2_SORT' };
var GROUPNAME = { IN_RFID: '입고 컨베이어 끝 · RFID ① · 스토퍼', ASRS_CRANE_A: '스태커 크레인 A', ASRS_RACK: 'AS/RS 랙 24칸', ASRS_CRANE_B: '스태커 크레인 B',
  ISO_RAIL: '격리 레일 · 리무버', INSP_STATION: '4 m 롤러 컨베이어 · RFID ② · 스토퍼', RT_STATION: '재검사 컨베이어 · 스토퍼 · 센서', F2_SORT: '2층 컨베이어 · 픽앤플레이스 · 벨트' };
var EVN = { 'pack.registered': '입고 · RFID 읽음', 'pack.stored': '랙에 보관', 'pack.retrieved': '랙에서 출고', 'pack.heat_measured': '보관 온도 측정', 'pack.tested': '검사 결과',
  'pack.result': '판정', 'pack.out': '출하 · 배출', 'pack.handoff': '다음 구간으로', 'alarm.raised': '알람 발생', 'alarm.acked': '알람 확인', 'alarm.cleared': '알람 복귀',
  'line.state': '라인 상태', 'run.started': '운전 시작', 'run.ended': '운전 끝', 'batch.closed': '회차 마감', 'heat.alarm': '발열 감지' };

// ── 알람(한 곳에서 계산 → 모든 화면이 같은 값을 씀) ──
// 알람 글 앞머리(v_2b_station_label 짧은 이름) → 구역 · 설비 묶음
var APFX = [['라인 전체', 'LINE', ''], ['입고', 'IN', 'IN_RFID'], ['크레인 A', 'ASRS', 'ASRS_CRANE_A'], ['랙 보관', 'ASRS', 'ASRS_RACK'], ['크레인 B', 'ASRS', 'ASRS_CRANE_B'],
  ['발열 격리', 'ISO', 'ISO_RAIL'], ['메인 검사', 'INSP', 'INSP_STATION'], ['재검사', 'RT', 'RT_STATION'], ['엘리베이터', 'F2', 'F2_SORT'], ['2층 분류', 'F2', 'F2_SORT'],
  ['GOOD 출하', 'F2', ''], ['NG 배출', 'F2', '']];
function alarmWhere(t) {
  t = String(t || '');
  if (/^발열 격리 · PACK \d+$/.test(t)) return { zone: 'ASRS', grp: 'ASRS_RACK', rest: t };   // HEAT_ISO = 보관 중 발열(강조는 랙 hl_rack)
  for (var i = 0; i < APFX.length; i++) if (t.indexOf(APFX[i][0] + ' · ') === 0) return { zone: APFX[i][1], grp: APFX[i][2], rest: t.slice(APFX[i][0].length + 3) };
  return { zone: '', grp: '', rest: t };
}
function isUn(a) { var u = a.unacked; return u === true || u === 'true' || u === 1 || u === 't'; }
var ALX = AL.map(function (a, i) {
  var w = alarmWhere(a.text), m = /PACK (\d+)/.exec(a.text || ''), sev = a.shape === '◆' ? 3 : a.shape === '▲' ? 2 : 1;
  return { i: i, a: a, key: (a.at_kst || '') + '|' + (a.text || ''), sev: sev, lv: sev >= 3 ? 'bad' : 'warn', zone: w.zone, grp: w.grp, what: w.rest, text: a.text || '',
           at: a.at_kst || '', pk: m ? m[1] : '', un: isUn(a), act: a.state !== '복귀' };
});
function bySev(x, y) { return (y.un - x.un) || (y.sev - x.sev) || (x.i - y.i); }
var ACT = ALX.filter(function (x) { return x.act; }).sort(bySev);   // 지금 활성 알람(미확인 → 우선순위 → 최신)
if (!ACT.length && kind === 'ALARM') {   // 알람 표에 없는데 띠(B)만 알람(옛 기록) — 띠 내용으로 하나 만들어 같은 길로
  var _w = alarmWhere((B.loc || '') + ' · ' + (B.what || '')), _m = /(\d{1,2}:\d{2}:\d{2})/.exec(B.meta || ''), _p = /PACK (\d+)/.exec(B.who || ''), _u = /미확인/.test(B.meta || '');
  ACT.push({ i: -1, a: { shape: '◆', at_kst: _m ? _m[1] : '', text: (B.loc || '') + ' · ' + (B.what || ''), state: '활성', ack: _u ? '미확인' : '확인' }, key: 'B', sev: 3, lv: 'bad',
             zone: _w.zone || (estop ? 'LINE' : ''), grp: _w.grp, what: B.what || '', text: (B.loc || '') + ' · ' + (B.what || ''), at: _m ? _m[1] : '', pk: _p ? _p[1] : '', un: _u, act: true });
}
function bMatch(X) { return !!X && kind === 'ALARM' && (X.key === 'B' || (!!X.at && (B.meta || '').indexOf(X.at) >= 0)); }   // 띠(B)의 할 일 · 대상이 이 알람 것인가
function whereName(X) { return X.zone === 'LINE' ? '라인 전체' : ZB[X.zone] ? ZB[X.zone].sn : (X.text.split(' · ')[0] || '—'); }
function zAlarms(id) { return ACT.filter(function (x) { return x.zone === id; }); }
function zlevel(z) {
  var m = 0; zAlarms(z.id).forEach(function (x) { if (x.sev > m) m = x.sev; });
  if (!m && z.hl.some(function (k) { return num(L[k]) === 1; })) m = 3;   // 강조는 켜졌는데 알람 줄을 못 찾음 → 알람으로
  return m;
}
function zstate(z) {
  if (stale) return 'off';
  var lv = zlevel(z); if (lv >= 3) return 'bad'; if (lv) return 'warn';
  if (estop) return 'stop';
  if (z.now.some(function (k) { return chip(L[k]); })) return 'run';
  return 'idle';
}
var SN = { idle: ['●', '대기'], run: ['◐', '진행 중'], warn: ['▲', '경고'], bad: ['◆', '알람'], stop: ['■', '정지'], off: ['○', '끊김'] };
var ZST = {}; ZONES.forEach(function (z) { ZST[z.id] = zstate(z); });
function sc(s) { return '<span class="sc ' + s + '">' + SN[s][0] + ' ' + SN[s][1] + '</span>'; }
function badGroups() { var g = []; Object.keys(HLMAP).forEach(function (k) { if (num(L[k]) === 1) g.push(HLMAP[k]); }); return g; }
function zoneOfGroup(g) { return g.split('_')[0]; }
function hlInfo(g) {   // 강조 설비 하나: 색(알람 · 경고) · 깜빡임(미확인) · 그 알람
  var z = zoneOfGroup(g), xs = ACT.filter(function (x) { return x.grp === g; }); if (!xs.length) xs = zAlarms(z);
  var sev = 0; xs.forEach(function (x) { if (x.sev > sev) sev = x.sev; });
  return { g: g, z: z, lv: !xs.length || sev >= 3 ? 'bad' : 'warn', un: xs.length ? xs.some(function (x) { return x.un; }) : /미확인/.test(B.meta || ''), al: xs[0] || null };
}
var HL = stale ? [] : badGroups().map(hlInfo);   // 수신 끊김: 지금 상태를 모르므로 강조 안 함
var AKEY = (stale ? 'FEED|' : '') + ACT.map(function (x) { return x.key; }).join(',');

// ── 팩 ──
var PKB = {}; PK.forEach(function (p) { PKB[p.pack_id] = p; });
var TLB = {}; TL.forEach(function (t) { (TLB[t.pack_id] = TLB[t.pack_id] || []).push(t); });
function packZone(pid) { var t = TLB[pid] || [], z = null; t.forEach(function (r) { if (r.station_code && ST2Z[r.station_code]) z = ST2Z[r.station_code]; }); var p = PKB[pid]; if (p && p.loc && ST2Z[p.loc]) z = ST2Z[p.loc]; return z; }
function pkByNo(n) { return PK.filter(function (p) { return String(p.plc_no) === String(n); })[0] || null; }
function rkey(p) { return !p || !p.result ? 'RUN' : p.result; }
function rtxt(p) { var k = rkey(p); return k === 'GOOD' ? 'GOOD' : k === 'NG' ? 'NG' + (p.ng_cause ? ' · ' + p.ng_cause : '') : k === 'ISO' ? '격리' : '진행 중'; }
function rsTag(p) { return '<span class="rs ' + rkey(p) + '">' + esc(rtxt(p)) + '</span>'; }
function locName(p) { if (!p || !p.loc) return '—'; if (p.loc === 'DONE') return p.out_station === '2B-PAL' ? 'GOOD 출하' : p.out_station === '2B-NG' ? 'NG 배출' : p.out_station === '2B-ISO' ? '격리 수거' : '완료'; var z = ST2Z[p.loc]; return z ? ZB[z].name : p.loc; }
function tlDetail(pid, stage) { var r = (TLB[pid] || []).filter(function (t) { return t.stage === stage; })[0]; return r ? r.detail : null; }
function pz(id) { return PK.filter(function (p) { return p.loc && ST2Z[p.loc] === id; }); }

// ── 주소 · 이동 기록 ──
function getVar(n) { try { var v = G.replaceVariables ? G.replaceVariables('${' + n + '}') : ''; return v && v.indexOf('${') < 0 ? v : ''; } catch (e) { return ''; } }
function urlState() {   // 단계는 주소에서 바로 읽음 — Grafana 변수는 주소에서 값이 빠져도 예전 값을 들고 있어서
  var q = null; try { q = new URLSearchParams(window.location.search); } catch (e) { }
  function g(n) { var v = q ? q.get('var-' + n) : null; return v != null ? v : getVar(n); }
  return { zone: g('zone') || '', pack: g('pack') || '', view: g('view') || '', theme: g('theme') || '' };
}
var UIK = ['df', 'pf', 'af', 'open', 'aopen'];
function pkey(z, p, v, t) { return [z || '', p || '', v || '', v ? (t || '') : ''].join('|'); }
function snapNow() {   // 지금 화면(필터 · 펼침 · 스크롤까지)
  var d = el.dataset, s = { zone: d.zone || '', pack: d.pack || '', view: d.view || '', theme: d.theme || '', sc: [] };
  UIK.forEach(function (k) { s[k] = d[k] || ''; });
  if (el._pgEl) el._pgEl.querySelectorAll('.scr').forEach(function (t) { s.sc.push(t.scrollTop); });
  return s;
}
function resetUi() { var d = el.dataset; UIK.concat(['izone', 'asel', 'iforce']).forEach(function (k) { d[k] = ''; }); }
function setUrl(zone, pack, view, theme) {   // 빈 값('')으로 남겨야 Grafana 변수도 비워짐. 단계 하나 = 브라우저 뒤로 한 번
  try { G.locationService && G.locationService.partial({ 'var-zone': zone || '', 'var-pack': pack || '', 'var-view': view || '', 'var-theme': view ? (theme || '') : '' }); } catch (e) { }
  el.dataset.seen = pkey(zone, pack, view, theme);
}
function go(zone, pack, view, theme) {
  var h = el._twHist || (el._twHist = []); h.push(snapNow()); if (h.length > 40) h.shift();
  var d = el.dataset; resetUi(); d.zone = zone || ''; d.pack = pack || ''; d.view = view || ''; if (theme) d.theme = theme;
  setUrl(d.zone, d.pack, d.view, d.theme);
}
function back() {   // 실제로 지나온 순서대로(필터 · 스크롤 되살림). 기록이 없으면(링크로 바로 들어옴) 한 단계 위로
  var h = el._twHist || [], s = h.pop(), d = el.dataset;
  resetUi();
  if (!s) { var z = d.pack ? (packZone(d.pack) || '') : ''; d.zone = d.view === 'data' ? '' : z; d.pack = ''; d.view = ''; setUrl(d.zone, '', '', ''); return; }
  ['zone', 'pack', 'view', 'theme'].concat(UIK).forEach(function (k) { d[k] = s[k] || ''; }); el._restore = s.sc;
  setUrl(d.zone, d.pack, d.view, d.theme);
}
function syncFromUrl() {   // 주소가 밖에서 바뀜(브라우저 뒤로 · 앞으로 · 링크) → 화면 단계 맞추기. 바뀌었으면 true
  var u = urlState(), key = pkey(u.zone, u.pack, u.view, u.theme), d = el.dataset;
  if (d.seen === undefined) { d.zone = u.zone; d.pack = u.pack; d.view = u.view; if (u.theme) d.theme = u.theme; d.seen = key; return false; }
  if (key === d.seen) return false;
  var h = el._twHist || (el._twHist = []), t = h[h.length - 1];
  if (t && pkey(t.zone, t.pack, t.view, t.theme) === key) { h.pop(); resetUi(); UIK.forEach(function (k) { d[k] = t[k] || ''; }); el._restore = t.sc; }
  else { h.push(snapNow()); resetUi(); }
  d.zone = u.zone; d.pack = u.pack; d.view = u.view; if (u.theme) d.theme = u.theme; d.seen = key;
  return true;
}
syncFromUrl();
var S = {}, PAGE = '';
function svgOpen(w, h) { return '<svg width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '" xmlns="http://www.w3.org/2000/svg" font-family="Pretendard, Malgun Gothic, sans-serif" style="display:block">'; }
function T(x, y, s, sz, col, anc, w) { return '<text x="' + x + '" y="' + y + '" font-size="' + sz + '" fill="' + col + '" text-anchor="' + (anc || 'start') + '" font-weight="' + (w || 400) + '">' + esc(s) + '</text>'; }
function no(z) { return '<span class="no">' + z.no + '</span>'; }

// ── 위 막대(모든 화면 같음): 로고 · 이름 | 라인 · 데이터 | ‹ 뒤로 + 경로 … 구역 요약(첫 화면) · 알람 알약 · 라인/수신 · 운전 ──
// (12-06) 예전 '관제'(cellect-2b-main-bt)는 트윈 안으로 합침: 랙 24칸 → AS/RS 상세, 판정 기준 점그림 → 메인 검사 · 재검사 상세
function tNav() {   // (12-07) 라인 · 데이터 · 조작 — 같은 프로그램 안의 세 화면
  var d = PAGE === 'data', c = PAGE === 'ctl', l = !d && !c;
  return '<a class="tn' + (l ? ' on' : '') + '" data-go="home">' + ic('line', 22) + '라인</a><a class="tn' + (d ? ' on' : '') + '" data-go="view:data">' + ic('db', 22) + '데이터</a>' +
    '<a class="tn' + (c ? ' on' : '') + '" data-go="view:ctl">' + ic('ctl', 22) + '조작</a>';
}
function tCrumb() {
  var it = [];
  if (PAGE === 'ctl') { it = [['조작', ''], [S.zone && ZB[S.zone] ? no(ZB[S.zone]) + esc(ZB[S.zone].sn) : '라인 전체', '']]; }
  else if (PAGE === 'data') { var th = THB[S.theme]; it = [['데이터', ''], [esc(th.grp), ''], [esc(th.name), '']]; }
  else {
    it.push(['라인 전체', PAGE === 'imm' ? '' : 'home']);
    var z = PAGE === 'pack' ? packZone(S.pack) : S.zone;
    if (z && ZB[z]) it.push([no(ZB[z]) + esc(ZB[z].sn), PAGE === 'zone' ? '' : 'zone:' + z]);
    if (PAGE === 'pack') it.push(['PACK ' + esc(PKB[S.pack].plc_no), '']);
  }
  return (PAGE !== 'imm' ? '<a class="btn back" data-go="back">‹ 뒤로</a>' : '') +
    it.map(function (x) { return x[1] ? '<a class="btn cr" data-go="' + x[1] + '">' + x[0] + '</a>' : '<span class="cur">' + x[0] + '</span>'; }).join('<span class="sep">›</span>');
}
function tZs() {   // 첫 화면만: 지금 나올 수 있는 상태만, '구역 4곳 진행 중'처럼
  if (PAGE !== 'imm') return '';
  var cnt = {}; ZONES.forEach(function (z) { cnt[ZST[z.id]] = (cnt[ZST[z.id]] || 0) + 1; });
  return '<span class="zl">구역</span>' + ['bad', 'warn', 'stop', 'off', 'run', 'idle'].filter(function (k) { return cnt[k]; }).map(function (k) { return '<span class="zi ' + k + '"><i>' + SN[k][0] + '</i>' + cnt[k] + '곳 ' + SN[k][1] + '</span>'; }).join('');
}
function tPill() {   // 어느 화면에서든 같은 사건 패널로
  var un = ALX.filter(function (x) { return x.un; }).sort(bySev);
  if (un.length) return '<a class="apill ' + (stale ? 'old' : un[0].lv + ' blink') + '" data-go="alarm" title="사건 패널 열기">' + esc(un[0].a.shape) + ' 미확인 ' + un.length + '건<em>›</em></a>';
  if (ACT.length) return '<a class="apill quiet ' + (stale ? 'old' : ACT[0].lv) + '" data-go="alarm" title="사건 패널 열기">' + esc(ACT[0].a.shape) + ' 활성 ' + ACT.length + '건<em>›</em></a>';
  return '<a class="apill none" data-go="theme:alarm" title="알람 기록">✓ 알람 없음<em>›</em></a>';
}
function tSt() {
  return '<div><span>라인</span><b class="' + (stale ? 'unk' : estop ? 'stp' : '') + '">' + esc(stale ? '알 수 없음' : (N.line_label || '—')) + '</b></div>' +
    '<div><span>수신</span><b class="' + (stale ? 'lost' : '') + '">' + (stale ? '○ ' : '') + esc(FEEDW[N.feed_status] || '—') + ' · ' + ago(N.feed_age) + '</b></div>';
}
function tRun() { return '<span>운전</span><b>#' + esc(N.run_id) + '</b>'; }

// ━━ (12-07) 조작 화면 — 조작 서버(control/cmd_server.py · 127.0.0.1:8792) + 공유 DB(CA 열린 알람 · CL 조작 기록) ━━
// 산업 HMI 관행(ISA-101 · select-before-operate): 고르기 → 실행 확인(대상 · 지금 → 바뀔 상태 · 조건) → 보냄 → PLC 확인 → 결과.
// 막힌 명령도 숨기지 않고 이유를 적음. 조작 권한(현장/원격)은 위 막대에 늘 보임(원격일 때). 서버가 같은 조건을 한 번 더 막음.
var CTAPI = 'http://127.0.0.1:8792', CAR = rows('CA'), CLR = rows('CL'), MOCK = window.SC2B_MOCK || null;
var RANK = { viewer: 0, operator: 1, engineer: 2 };
var CT = TW3.ct || (TW3.ct = { st: null, up: null, token: null, me: null, arm: null, job: null, toast: null, timer: 0, acked: {}, key: '' });
TW3.ctEl = el;
if (MOCK && MOCK.preset && !CT.mocked) { CT.mocked = 1; CT.arm = MOCK.preset.arm ? { cmd: MOCK.preset.arm, t: Date.now() - 1000 } : null; CT.job = MOCK.preset.job || null; }
if (CT.token == null) { try { CT.token = sessionStorage.getItem('sc2b_token') || ''; } catch (e) { CT.token = ''; } }
function ctOn(v) { return v === true || v === 1 || v === -1 || (typeof v === 'number' && v !== 0); }
function ctApi(path, body) {
  if (MOCK) return new Promise(function (ok, bad) { try { var j = MOCK.api(path, body); j._code = 200; ok(j); } catch (e) { bad(e); } });
  var o = { method: body ? 'POST' : 'GET', headers: {}, cache: 'no-store' };
  if (CT.token) o.headers['X-Token'] = CT.token;
  if (body) { o.headers['Content-Type'] = 'application/json'; o.body = JSON.stringify(body); }
  return fetch(CTAPI + path, o).then(function (r) { return r.json().then(function (j) { j._code = r.status; return j; }); });
}
function ctKey() { var s = CT.st || {}; return [CT.up, s.remote, s.remote_by, CT.me ? CT.me.user : ''].join('|'); }
function ctRedraw(force) {   // 조작 화면이면 늘, 다른 화면은 위 막대 '원격 조작' 표시가 바뀔 때만 다시 그림
  var e = TW3.ctEl; if (!e || !document.body.contains(e) || !e._twRender) return;
  var k = ctKey(); if (force || e._twPage === 'ctl' || k !== CT.key) { CT.key = k; e._twRender(); }
}
function ctPoll() {
  var sent = CT.token;
  ctApi('/api/status').then(function (st) {
    CT.st = st; CT.up = true;
    if (CT.token === sent) { CT.me = st.me || null; if (!st.me && sent) { CT.token = ''; try { sessionStorage.removeItem('sc2b_token'); } catch (e) { } } }
    ctRedraw();
  }, function () { CT.up = false; ctRedraw(); });
}
if (!CT.timer) { CT.timer = setInterval(function () { var e = TW3.ctEl; if (e && document.body.contains(e)) ctPoll(); }, 2000); setTimeout(ctPoll, 30); }
function ctToast(msg, kind) { CT.toast = { msg: msg, kind: kind || 'info', t: Date.now() }; ctRedraw(true); setTimeout(function () { ctRedraw(true); }, 5200); }

// 명령: 이름 · 아이콘 · 권한 · 대상 · 바뀔 상태 · 무엇을 하는지(실행 확인 시트에 그대로)
var CCMD = {
  start: { t: '운전 시작', ic: 'play', role: 'operator', tgt: '라인 전체', bit: 'M1950 → 1', to: '운전 중',
           note: 'PLC에 운전 비트 M1950 = 1을 쓰고, 래더가 1초 동안 유지하는지 확인합니다(조작반 시작 버튼과 같은 결과).' },
  stop: { t: '운전 정지', ic: 'stop', role: 'operator', tgt: '라인 전체', bit: 'M1950 → 0', to: '정지',
          note: 'M1950 = 0(조작반 정지 버튼과 같음). 정지는 PLC 값을 못 읽어도 막지 않습니다. 비상정지는 조작반 버튼으로만.' },
  iso_pickup: { t: '격리 팩 수거 완료', ic: 'hand', role: 'operator', zone: 'ISO', tgt: '③ 발열 격리 레일 · 리무버', bit: 'M1963', to: '레일 끝 팔레트 치움',
                note: '격리 팩을 사람이 가져갔다고 알립니다. 래더가 리무버로 레일 끝 팔레트를 치우고 M1963을 끕니다(3~6초). 열린 발열 알람은 누른 사람 이름으로 먼저 확인됩니다.' },
  alarm_reset: { t: '알람 리셋', ic: 'reset', role: 'operator', tgt: 'PLC 알람 M1951 ~ M1958', bit: 'M1960', to: '알람 비트 해제',
                 note: '원인이 없어진 PLC 알람을 끕니다(조작반 리셋을 짧게 누른 것과 같음). 원인이 남아 있으면 다시 켜집니다. 열린 알람은 먼저 확인됩니다.' },
  lock_release: { t: '랙 LOCK 해제', ic: 'lock', role: 'engineer', zone: 'ASRS', tgt: '② AS/RS 랙 24칸', bit: 'M1961', to: 'LOCK 칸 모두 풀림',
                  note: '발열 등으로 잠긴 랙 칸을 모두 풉니다. 정지 중에만, 관리자만.' },
  counter_reset: { t: '카운터 리셋', ic: 'reset', role: 'engineer', tgt: '라인 카운터 D1900 ~ D1904', bit: 'M1920', to: '카운터 0',
                   note: 'PLC 카운터(GOOD · NG · 격리 · 합계 · 수율)를 0으로. DB 기록은 지워지지 않습니다. 정지 중에만, 관리자만.' } };
function ctP() { return (CT.st && CT.st.plc) || {}; }
function ctPerm(k) {   // [조건 이름, 통과, 안 될 때 버튼에 적을 이유]
  var st = CT.st || {}, p = ctP(), me = CT.me, c = CCMD[k], run = ctOn(p.M1950), runKnown = p.M1950 != null;
  var a = [['조작 서버 연결', CT.up === true, '조작 서버 꺼짐'],
           [c.role === 'engineer' ? '관리자 로그인' : '로그인', !!me && (RANK[me.role] || 0) >= RANK[c.role], me ? '관리자만' : '로그인 필요'],
           ['원격 모드', !!st.remote, '현장 모드'], ['PLC 연결', !!st.opc, 'PLC 연결 없음']];
  if (k === 'start') a = a.concat([['정지 상태', runKnown && !run, run ? '이미 운전 중' : 'PLC 값 읽기 실패'],
    ['조작반 비상정지 풀림', ctOn(p.X1500) && !ctOn(p.M1500), '비상정지'], ['조작반 정지 버튼 풀림', ctOn(p.X1502), '정지 버튼 눌림'], ['초기화 중 아님', !ctOn(p.M1962), '초기화 중']]);
  if (k === 'lock_release' || k === 'counter_reset') a.push(['정지 상태', runKnown && !run, '운전 중에는 안 됨']);
  return a;
}
function ctWhy(k) { var f = ctPerm(k).filter(function (x) { return !x[1]; })[0]; return f ? f[2] : ''; }
function ctFrom(k) {   // 실행 확인 시트의 '지금'
  var p = ctP();
  if (k === 'start' || k === 'stop') return p.M1950 == null ? '알 수 없음' : ctOn(p.M1950) ? '운전 중' : '정지';
  if (k === 'iso_pickup') return L.now_iso ? chip(L.now_iso) + ' 레일 대기' : '레일 끝 팔레트 ' + (ctOn(p.M1963) ? '치우는 중' : '확인 필요');
  if (k === 'alarm_reset') { var n = ((CT.st || {}).alarms || []).length; return n ? 'PLC 알람 ' + n + '건' : 'PLC 알람 없음'; }
  if (k === 'counter_reset') return '합계 ' + (p.D1903 == null ? '—' : p.D1903);
  return '잠긴 칸 있을 수 있음';
}
function ctBtn(k, cls) {   // 막힌 명령도 숨기지 않음: 누르면 실행 대신 '무엇이 막고 있는지' 조건 목록(실행 확인 시트)
  var c = CCMD[k], why = ctWhy(k), busy = CT.job && CT.job.st === 'run';
  return '<a class="cbtn ' + (cls || '') + (why || busy ? ' dis' : '') + '"' + (busy ? ' aria-disabled="true"' : ' data-go="ct:arm:' + k + '"') + (why ? ' title="누르면 조건 목록"' : '') + '>' + ic(c.ic, 22) +
    '<span><b>' + c.t + '</b><small>' + (why ? '<i>' + why + '</i>' : esc(c.bit)) + '</small></span>' + (busy ? '' : '<em>' + (why ? '?' : '›') + '</em>') + '</a>';
}
function tAuth() {   // 위 막대(모든 화면): 조작 권한(현장/원격) + 로그인한 사람. 누르면 조작 화면
  var st = CT.st || {}, me = CT.me;
  if (CT.up === false) return PAGE === 'ctl' ? '<span class="cap off">' + ic('remote', 20) + '조작 서버 꺼짐</span>' : '';
  if (!CT.up) return '';
  if (st.remote) return '<a class="cap rem" data-go="view:ctl" title="조작 화면">' + ic('remote', 20) + '원격 조작 · ' + esc(st.remote_by || '') + '<em>›</em></a>';
  return '<a class="cap loc"' + (PAGE === 'ctl' ? '' : ' data-go="view:ctl" title="조작 화면"') + '>' + ic('hand', 20) + '현장' + (me ? ' · ' + esc(me.user) : '') + (PAGE === 'ctl' ? '' : '<em>›</em>') + '</a>';
}
function ctMap() {   // 라인 그림(첫 화면과 같은 렌더) — 구역을 누르면 그 설비 명령이 오른쪽 위로
  var s = 0.58, W = 1392, ox = Math.round((W - 1920 * s) / 2), oy = Math.round(44 - 110 * s);   // 위 크레인 끝 ~ 바닥 끝이 544 px 안에
  var hl = HL.map(function (x) { var sh = SHAPES[x.g]; return sh ? '<img class="hl ' + x.lv + (x.un ? ' blink' : '') + '" src="' + A_('hl_' + x.g + '.png') + '" style="left:' + sh.bbox[0] + 'px;top:' + sh.bbox[1] + 'px">' : ''; }).join('');
  var lb = ZONES.map(function (z) {
    var sh = SHAPES[z.id]; if (!sh) return '';
    var v = ZST[z.id], cmds = Object.keys(CCMD).filter(function (k) { return CCMD[k].zone === z.id; }).length;
    var x = Math.round(ox + (sh.bbox[0] + sh.bbox[2]) / 2 * s), y = Math.max(50, Math.round(oy + (sh.bbox[1] - 10) * s));   // 이름표 위끝이 패널 안에
    return '<a class="clbl ' + v + (S.zone === z.id ? ' sel' : '') + '" data-go="ct:sel:' + z.id + '" style="left:' + x + 'px;top:' + y + 'px">' + no(z) + esc(z.sn) +
      (v === 'idle' ? '' : '<i class="' + v + '">' + SN[v][0] + ' ' + (v === 'run' ? '진행' : SN[v][1]) + '</i>') + (cmds ? '<u>명령 ' + cmds + '</u>' : '') + '<em>›</em></a>';
  }).join('');
  return '<div class="cmw' + (estop || ctOn(ctP().M1500) ? ' dim' : '') + '" style="left:' + ox + 'px;top:' + oy + 'px;transform:scale(' + s + ')"><img class="base" src="' + A_('base.jpg') + '">' + hl + '</div>' + lb;
}
function ctLineParts() {   // 라인 운전 페이스플레이트: [머리, 상태 · 숫자 · 조건, 버튼] — 버튼 칸은 운전 시간이 바뀌어도 그대로(누르는 중 클릭이 사라지지 않게)
  var p = ctP(), up = CT.up === true && (CT.st || {}).opc, run = ctOn(p.M1950), es = ctOn(p.M1500) || p.X1500 === 0 || p.X1500 === false;
  var stt = !up ? ['off', '알 수 없음'] : es ? ['bad', '비상정지'] : run ? ['run', '운전 중'] : ['stop', '정지'];
  var t = +p.D1540 || 0, rt = Math.floor(t / 60) + ':' + pad2(t % 60);
  var perm = [['조작반 비상정지', p.X1500 == null ? null : ctOn(p.X1500) && !ctOn(p.M1500), '풀림', '눌림'], ['조작반 정지 버튼', p.X1502 == null ? null : ctOn(p.X1502), '풀림', '눌림'],
              ['초기화', p.M1962 == null ? null : !ctOn(p.M1962), '아님', '진행 중']];
  return [ '<span class="ib k-eq">' + ic('line', 22) + '</span><b>라인 운전</b><span class="sub">라인 전체 · M1950</span><span class="sp"></span>' + sc(stt[0]),
    '<div class="cbig ' + stt[0] + '"><b>' + stt[1] + '</b><span>운전 시간 ' + (up ? rt : '—') + '</span></div>' +
    '<div class="ccnt">' + [['GOOD', p.D1900], ['NG', p.D1901], ['격리', p.D1902], ['합계', p.D1903]].map(function (c) { return '<div><span>' + c[0] + '</span><b>' + (c[1] == null || !up ? '—' : c[1]) + '</b></div>'; }).join('') + '</div>' +
    '<div class="cperm">' + perm.map(function (x) { var ok = x[1]; return '<span class="' + (ok == null ? 'p-unk' : ok ? 'p-ok' : 'p-no') + '">' + ic(ok == null ? 'x' : ok ? 'check' : 'x', 18) + x[0] + ' <b>' + (ok == null ? '?' : ok ? x[2] : x[3]) + '</b></span>'; }).join('') + '</div>',
    ctBtn('start', 'go') + ctBtn('stop', 'halt') ];
}
function ctEqRows() {   // 설비 명령: 고른 구역 것이 맨 위
  var p = ctP(), up = CT.up === true, al = (CT.st || {}).alarms || [];
  var rackN = RK.filter(function (r) { return r.packs; }).length;
  var R = [
    { k: 'iso_pickup', z: 'ISO', name: '발열 격리 레일 · 리무버', state: L.now_iso ? '지금 ' + esc(chip(L.now_iso)) + ' 레일 대기' : ctOn(p.M1690) ? '발열 격리 진행 중' : '레일 대기 팩 없음', hot: !!L.now_iso || ctOn(p.M1690) },
    { k: 'alarm_reset', z: '', name: 'PLC 알람', state: !up ? '—' : al.length ? al.length + '건 · ' + esc(al[0].text) : '켜진 알람 없음', hot: al.length > 0 },
    { k: 'lock_release', z: 'ASRS', name: 'AS/RS 랙 24칸', state: '지금 보관 ' + rackN + '칸', hot: false },
    { k: 'counter_reset', z: '', name: '라인 카운터', state: !up || p.D1903 == null ? '—' : '합계 ' + p.D1903 + ' · GOOD ' + p.D1900 + ' · NG ' + p.D1901, hot: false }];
  R.sort(function (a, b) { return (b.z && b.z === S.zone) - (a.z && a.z === S.zone); });
  return R;
}
function ctEqFrame(R) {   // 틀은 순서 · 고른 줄이 바뀔 때만, 글 · 버튼은 줄마다 따로 칸
  return '<div class="ph"><span class="ib k-eq">' + ic('ctl', 22) + '</span><b>설비 명령</b><span class="sub">구역을 누르면 그 설비가 위로</span></div><div class="ceq">' +
    R.map(function (r) { var z = r.z ? ZB[r.z] : null; return '<div class="crow' + (r.z && r.z === S.zone ? ' sel' : '') + '">' + (z ? no(z) : '<span class="no gl">' + (r.k === 'alarm_reset' ? '!' : '#') + '</span>') +
      '<div class="cnm" data-s="cqn-' + r.k + '"></div><div data-s="cqb-' + r.k + '"></div></div>'; }).join('') + '</div>';
}
function ctAuthHead() { return '<div class="ph"><span class="ib k-in">' + ic('user', 22) + '</span><b>조작 권한</b><span class="sub">원격 명령을 받을지 · 누가 조작하는지</span></div>'; }
function ctMode() {
  var st = CT.st || {}, me = CT.me, rem = !!st.remote, can = !!me && CT.up === true;
  return '<div class="cseg"><a class="' + (rem ? '' : 'on') + (can ? '' : ' dis') + '"' + (can && rem ? ' data-go="ct:mode:0"' : '') + '>' + ic('hand', 22) + '현장</a>' +
    '<a class="' + (rem ? 'on rem' : '') + (can ? '' : ' dis') + '"' + (can && !rem ? ' data-go="ct:mode:1"' : '') + '>' + ic('remote', 22) + '원격</a></div>' +
    '<p class="cmn">' + (CT.up === false ? '조작 서버가 꺼져 있어 보기만 됩니다' : rem ? '<b>원격 조작 중</b> · ' + esc(st.remote_by || '') + ' ' + esc(st.remote_at || '') + '부터 · 로그인한 사람이 없으면 현장으로'
      : '현장 모드: 원격 명령은 모두 막힘' + (me ? '' : ' · 바꾸려면 로그인')) + '</p>';
}
function ctLogin() {   // 입력 중인 글자가 지워지지 않게 로그인 상태가 바뀔 때만 다시 그림(put이 같은 내용이면 안 건드림)
  var me = CT.me;
  if (CT.up === false) return '';
  if (me) return '<div class="cme">' + ic('user', 22) + '<b>' + esc(me.name) + '</b><span class="rl">' + esc(me.role_ko) + '</span><span class="sp"></span><a class="btn sm" data-go="ct:logout">로그아웃</a></div>';
  return '<div class="clg"><input class="ct-id" placeholder="ID" autocomplete="username" maxlength="20"><input class="ct-pin" type="password" placeholder="PIN" inputmode="numeric" autocomplete="current-password" maxlength="12">' +
    '<a class="btn" data-go="ct:login">로그인 <em>›</em></a></div>';
}
function ctAlarms() {
  var pr = { 3: ['◆', 'bad'], 2: ['▲', 'warn'], 1: ['●', 'info'] }, newest = {};
  CAR.forEach(function (a) { if (!a.acked) { var k = a.run_id + '/' + a.code + '/' + (a.ent || ''); if (!newest[k] || +a.id > +newest[k]) newest[k] = a.id; } });
  var me = CT.me && CT.up === true;
  var body = CAR.length ? CAR.map(function (a) {
    var s = pr[a.severity] || pr[1], acked = !!a.acked || CT.acked[a.id], top = newest[a.run_id + '/' + a.code + '/' + (a.ent || '')] === a.id;
    return '<div class="car' + (acked ? '' : ' un') + '"><span class="sh ' + (acked ? 'past' : s[1]) + '">' + s[0] + '</span><div class="am2"><div class="l1"><b>' + esc(a.at) + '</b><span>운전 #' + esc(a.run_id) + '</span><span>' + (a.age_s < 60 ? '1분 안' : ago(Math.floor(a.age_s / 60) * 60).replace(' 전', '')) + ' 지속</span></div>' +
      '<div class="tx">' + esc(a.message || a.code) + '</div></div>' +
      (acked ? '<span class="ck">' + (CT.acked[a.id] && !a.acked ? '확인 중…' : '✓ ' + esc(a.acked_by || '')) + '</span>'
        : me && top ? '<a class="btn sm" data-go="ct:ack:' + a.id + '">확인</a>' : '<span class="ck u">' + (top ? '미확인' : '새 알람 먼저') + '</span>') + '</div>';
  }).join('') : '<div class="empty">열린 알람 없음</div>';
  return '<div class="ph">' + ic('bell', 22, 'phi') + '<b>열린 알람</b><span class="sub">미확인 먼저 · 확인 = 봤다는 기록 · 끄기 = 알람 리셋</span></div><div class="tb scr">' + body + '</div>';
}
function ctLog() {
  var body = CLR.length ? '<div class="tr hd" style="grid-template-columns:150px 64px minmax(0,1fr) 72px">' + '<span>시각</span><span>누가</span><span>무엇</span><span>결과</span></div>' +
    CLR.map(function (c) {
      var r = String(c.result || ''), cls = r === '완료' ? 'ok' : r === '거부' ? 'warn' : r ? 'bad' : '';
      return '<div class="tr" title="' + esc(c.detail || '') + '" style="grid-template-columns:150px 64px minmax(0,1fr) 72px"><b>' + esc(c.at) + '</b><span>' + esc(c.who || '') + '</span><span>' + esc(c.label || '') +
        (c.detail ? ' <i class="dim">' + esc(c.detail) + '</i>' : '') + '</span><span class="cr ' + cls + '">' + esc(r) + '</span></div>';
    }).join('') : '<div class="empty">조작 기록 없음</div>';
  return '<div class="ph">' + ic('list', 22, 'phi') + '<b>조작 기록</b><span class="sub">공유 DB event_log · 누가 · 언제 · 무엇(거부 포함)</span></div><div class="tb scr">' + body + '</div>';
}
function ctSheet() {   // 실행 확인(고른 명령) → 진행 → 결과
  var A = CT.arm; if (!A || !CCMD[A.cmd]) return '';
  var c = CCMD[A.cmd], J = CT.job && CT.job.cmd === A.cmd ? CT.job : null, perm = ctPerm(A.cmd), ok = perm.every(function (x) { return x[1]; });
  var h = '<div class="cscrim"' + (J && J.st === 'run' ? '' : ' data-go="ct:cancel"') + '></div><div class="csheet' + (J ? ' j-' + J.st : '') + '">' +
    '<div class="csh">' + ic(c.ic, 26) + '<b>' + c.t + '</b><span class="sp"></span>' + (J && J.st === 'run' ? '' : '<a class="x" data-go="ct:cancel" title="닫기">×</a>') + '</div>' +
    '<div class="ctg"><span>대상</span><b>' + esc(c.tgt) + '</b><small>' + esc(c.bit) + '</small></div>' +
    '<div class="cft"><div><span>' + (J ? '실행 전' : '지금') + '</span><b>' + esc(J && A.from ? A.from : ctFrom(A.cmd)) + '</b></div><i>' + ic('next', 28) + '</i><div><span>바뀔 상태</span><b>' + esc(c.to) + '</b></div></div>';
  if (!J) {
    h += '<div class="cpl">' + perm.map(function (x) { return '<span class="' + (x[1] ? 'p-ok' : 'p-no') + '">' + ic(x[1] ? 'check' : 'x', 18) + esc(x[0]) + '</span>'; }).join('') + '</div>' +
      '<p class="cnote">' + esc(c.note) + '</p><div class="cact"><a class="btn ghost" data-go="ct:cancel">취소</a>' +
      (ok ? '<a class="cbtn pri" data-go="ct:exec">' + ic(c.ic, 22) + '<span><b>' + c.t + ' 실행</b><small data-s="csct"></small></span></a>'
        : '<a class="cbtn dis" aria-disabled="true">' + ic('x', 22) + '<span><b>실행할 수 없음</b><small>' + esc(ctWhy(A.cmd)) + '</small></span></a>') + '</div>';
  } else {
    var el2 = ((J.ms != null ? J.ms : Date.now() - J.t0) / 1000).toFixed(1);
    var st3 = J.st === 'run' ? ['run', 'PLC 처리 확인 중…'] : J.st === 'ok' ? ['ok', '완료'] : ['bad', J.code === 409 ? '거부됨' : '실패'];
    h += '<div class="cprog">' +
      '<div class="ok">' + ic('check', 20) + '<b>보냄</b><span>' + esc(CT.me ? CT.me.name : '') + ' · ' + esc(c.bit) + '</span></div>' +
      '<div class="' + (J.st === 'run' ? 'run' : J.st === 'ok' ? 'ok' : 'bad') + '">' + ic(J.st === 'run' ? 'clock' : J.st === 'ok' ? 'check' : 'x', 20) + '<b>PLC 확인</b><span>' + (J.st === 'run' ? '래더 처리 기다리는 중 · ' + el2 + '초' : esc(J.detail || J.msg || '')) + '</span></div>' +
      '<div class="res ' + st3[0] + '"><b>' + st3[1] + '</b>' + (J.st === 'run' ? '' : '<span>' + el2 + '초 · ' + esc(J.msg || '') + '</span>') + '</div></div>' +
      (J.st === 'run' ? '' : '<div class="cact"><a class="btn" data-go="ct:cancel">닫기</a></div>');
  }
  return h + '</div>';
}
function ctToastHtml() { var t = CT.toast; return t && Date.now() - t.t < 5000 ? '<div class="ctst ' + t.kind + '">' + esc(t.msg) + '</div>' : ''; }
function renderCtl() {
  if (CT.arm && !CT.job && Date.now() - CT.arm.t > 20000) CT.arm = null;   // 20초 안에 실행하지 않으면 취소(SBO 선택 해제)
  put('cmh', ic('line', 24, 'phi') + '<b>라인</b><span class="sub">첫 화면과 같은 장면 · 구역을 누르면 그 설비 명령이 오른쪽 위로</span><span class="sp"></span>' +
    (estop ? '<span class="sc bad">◆ 비상정지</span>' : '') + (S.zone ? '<a class="btn sm" data-go="ct:sel:">고른 구역 풀기</a>' : ''));
  put('cmap', ctMap()); put('cah', ctAuthHead()); put('cam', ctMode()); put('caf', ctLogin());
  var lp = ctLineParts(); put('clh', lp[0]); put('clb', lp[1]); put('clbt', lp[2]);
  var R = ctEqRows(); put('ceq', ctEqFrame(R)); R.forEach(function (r) { put('cqn-' + r.k, '<b>' + r.name + '</b><small' + (r.hot ? ' class="hot"' : '') + '>' + r.state + '</small>'); put('cqb-' + r.k, ctBtn(r.k, 'sm')); });
  put('calm', ctAlarms()); put('clog', ctLog()); put('csheet', ctSheet()); put('ctoast', ctToastHtml());
  if (CT.arm && !CT.job) put('csct', Math.max(0, 20 - Math.floor((Date.now() - CT.arm.t) / 1000)) + '초 안에 누르지 않으면 취소');
}
function ctAction(g, a) {
  var p = g.split(':'), k = p[0], v = p.slice(1).join(':');
  if (k === 'sel') { el._twGo(v, '', 'ctl'); return el._twRender(); }
  if (k === 'arm') {
    if (!CCMD[v]) return;
    if (v === 'alarm_reset' && !ctWhy(v)) { CT.arm = { cmd: v, t: Date.now() - 1000, from: ctFrom(v) }; CT.job = null; return ctAction('exec'); }   // 되돌릴 수 있는 명령(원인이 남으면 다시 켜짐)은 확인 단계 없이 바로 · 결과만
    CT.arm = { cmd: v, t: Date.now(), from: ctFrom(v) }; CT.job = null; return el._twRender();
  }
  if (k === 'cancel') { if (CT.job && CT.job.st === 'run') return; CT.arm = null; CT.job = null; return el._twRender(); }
  if (k === 'exec') {
    var A = CT.arm; if (!A || (CT.job && CT.job.st === 'run')) return;
    if (Date.now() - A.t < 400) return;   // 빠른 더블클릭 한 번으로 고르기 · 실행이 같이 되지 않게
    var J = CT.job = { cmd: A.cmd, st: 'run', t0: Date.now() }; el._twRender();
    var tick = setInterval(function () { if (CT.job !== J || J.st !== 'run') return clearInterval(tick); ctRedraw(true); }, 250);
    ctApi('/api/cmd', { cmd: A.cmd }).then(function (j) {
      J.st = j.ok ? 'ok' : 'bad'; J.msg = j.msg || ''; J.detail = j.detail || ''; J.code = j._code; J.ms = Date.now() - J.t0; ctPoll(); ctRedraw(true);
      if (j.ok) setTimeout(function () { if (CT.job === J) { CT.arm = null; CT.job = null; ctRedraw(true); } }, 4000);
    }, function () { J.st = 'bad'; J.msg = '조작 서버에 연결되지 않습니다'; J.ms = Date.now() - J.t0; ctRedraw(true); });
    return;
  }
  if (k === 'login') {
    var id = (el.querySelector('.ct-id') || {}).value, pin = (el.querySelector('.ct-pin') || {}).value;
    if (!id || !pin) return ctToast('ID와 PIN을 넣으세요', 'warn');
    ctApi('/api/login', { user: id, pin: pin }).then(function (j) {
      if (!j.ok) { var pi = el.querySelector('.ct-pin'); if (pi) pi.value = ''; return ctToast(j.msg || '로그인 실패', 'bad'); }
      CT.token = j.token; CT.me = { user: j.user, name: j.name, role: j.role, role_ko: j.role_ko };
      try { sessionStorage.setItem('sc2b_token', j.token); } catch (e) { }
      ctToast(j.name + ' 로그인', 'ok'); ctPoll();
    }, function () { ctToast('조작 서버에 연결되지 않습니다', 'bad'); });
    return;
  }
  if (k === 'logout') { ctApi('/api/logout', {}).then(null, function () { }).then(function () { CT.token = ''; CT.me = null; try { sessionStorage.removeItem('sc2b_token'); } catch (e) { } ctPoll(); ctRedraw(true); }); return; }
  if (k === 'mode') { ctApi('/api/mode', { remote: v === '1' }).then(function (j) { ctToast(j.ok ? (j.remote ? '원격 모드' : '현장 모드') : (j.msg || '실패'), j.ok ? 'ok' : 'bad'); ctPoll(); }, function () { ctToast('조작 서버에 연결되지 않습니다', 'bad'); }); return; }
  if (k === 'ack') {
    CT.acked[v] = 1; el._twRender();
    ctApi('/api/ack', { alarm_id: +v }).then(function (j) { if (!j.ok) delete CT.acked[v]; ctToast(j.msg || (j.ok ? '확인' : '실패'), j.ok ? 'ok' : j._code === 409 ? 'warn' : 'bad'); },
      function () { delete CT.acked[v]; ctToast('조작 서버에 연결되지 않습니다', 'bad'); });
  }
}
function ctKeyDown(ev) {
  if (ev.key === 'Escape' && CT.arm && !(CT.job && CT.job.st === 'run')) { CT.arm = null; CT.job = null; el._twRender(); }
  else if (ev.key === 'Enter' && ev.target && ev.target.classList && (ev.target.classList.contains('ct-pin') || ev.target.classList.contains('ct-id'))) ctAction('login');
}

// ── 첫 화면(몰입형): 장면 층은 그대로 두고 위에 얹은 것만 바꿈 ──
function stageKey() { return HL.map(function (x) { return x.g + ':' + x.lv + ':' + (x.un ? 1 : 0); }).join(','); }
function stageHtml() {
  var h = '<img class="base" src="' + A_('base.jpg') + '">';
  ZONES.forEach(function (z) { var s = SHAPES[z.id]; if (s) h += '<img class="hv" data-hv="' + z.id + '" src="' + A_('hv_' + z.id + '.png') + '" style="left:' + s.bbox[0] + 'px;top:' + s.bbox[1] + 'px">'; });
  HL.forEach(function (x) { var s = SHAPES[x.g]; if (s) h += '<img class="hl ' + x.lv + (x.un ? ' blink' : '') + '" src="' + A_('hl_' + x.g + '.png') + '" style="left:' + s.bbox[0] + 'px;top:' + s.bbox[1] + 'px">'; });
  return h;
}
function hitSvg() {
  return '<svg class="hit" width="1920" height="1080">' + ZONES.map(function (z) { var s = SHAPES[z.id]; return s ? '<polygon data-go="izone:' + z.id + '" data-hz="' + z.id + '" points="' + s.hull.map(function (q) { return q.join(','); }).join(' ') + '"/>' : ''; }).join('') + '</svg>';
}
function lblY(s) { return Math.max(s.bbox[1] - 14, estop || stale ? 196 : 128); }   // 이름표 아래 끝(위 막대 · 띠에 가리지 않게)
function lblW(z, v) { return 50 + z.sn.length * 20 + 64 + (v === 'idle' ? 0 : 84) + 26; }
function lblRect(z) { var s = SHAPES[z.id]; if (!s) return null; var v = ZST[z.id], w = lblW(z, v), cx = (s.bbox[0] + s.bbox[2]) / 2, y = lblY(s); return [cx - w / 2, y - 46, cx + w / 2, y]; }
function lblHtml(z) {
  var s = SHAPES[z.id]; if (!s) return '';
  var v = ZST[z.id], tag = v === 'idle' ? '' : '<i class="' + v + '">' + SN[v][0] + ' ' + (v === 'run' ? '진행' : SN[v][1]) + '</i>';
  return '<a class="lbl ' + v + (S.izone === z.id ? ' sel' : '') + (stale ? ' old' : '') + '" data-go="izone:' + z.id + '" style="left:' + Math.round((s.bbox[0] + s.bbox[2]) / 2) + 'px;top:' + lblY(s) + 'px">' +
    no(z) + esc(z.sn) + '<b>' + num(L[z.c]) + '팩</b>' + tag + '<em>›</em></a>';
}
function spread(list, h) {   // 팩 칩끼리 겹치면 위로 비켜 놓기(칩 = 아래 가운데 기준)
  var done = [];
  list.forEach(function (c) {
    c.w = 30 + String(c.t).length * h * 0.36 + 16;
    for (var k = 0; k < 6; k++) { if (!done.some(function (p) { return Math.abs(p.x - c.x) < (p.w + c.w) / 2 + 4 && Math.abs(p.y - c.y) < h + 4; })) break; c.y -= h + 6; }
    done.push(c);
  });
  return list;
}
function chipHtml(c) { return '<a class="pchip' + (c.hot ? ' hot' : '') + (stale ? ' old' : '') + '" data-go="pack:' + esc(c.pid) + '" style="left:' + Math.round(c.x) + 'px;top:' + Math.round(c.y) + 'px">' + esc(c.t) + '<em>›</em></a>'; }
function immChips() {
  var P = OVI.packat || {}, list = [];
  ['IN', 'INSP', 'RT', 'ISO', 'F2'].forEach(function (k) { pz(k).forEach(function (p, i) { var q = P[k] && P[k][i]; if (q) list.push({ x: q[0] * 0.75, y: q[1] * 0.75, t: p.plc_no, pid: p.pack_id, hot: k === 'ISO' }); }); });
  RK.filter(function (r) { return r.packs; }).forEach(function (r) {
    var q = P.RACK && P.RACK[num(r.slot) - 1]; if (!q) return;
    String(r.packs).split(',').forEach(function (n) { var pk = pkByNo(n); list.push({ x: q[0] * 0.75, y: q[1] * 0.75, t: n, pid: pk ? pk.pack_id : '', hot: r.hot }); });
  });
  return spread(list, 34).map(chipHtml).join('');
}
function tipsHtml(paneled) {   // 문제 설비 옆 말풍선: 그 설비의 알람 글(설비마다 다름)
  var h = '', seen = {}, labs = ZONES.map(lblRect).filter(Boolean), right = paneled ? 1416 + 170 - 16 : 1880, topMin = estop || stale ? 160 : 92;
  HL.forEach(function (x) {
    var s = SHAPES[x.g]; if (!s) return; var k = x.al ? x.al.key : x.g; if (seen[k]) return; seen[k] = 1;
    var A = x.al, bm = bMatch(A), title = A ? A.what : '알람', body = A ? (bm && B.who ? B.who : (A.pk ? 'PACK ' + A.pk + ' · ' : '') + A.at + ' 발생') + ' · ' + (A.un ? '미확인' : '확인됨') : '';
    var w = 360, th = 92, cand = [[s.bbox[2] + 18, s.bbox[1] - 10], [s.bbox[2] + 18, s.bbox[1] + 50], [s.bbox[0] - 18 - w, s.bbox[1] - 10], [s.bbox[0] - 18 - w, s.bbox[1] + 50], [s.bbox[0], s.bbox[1] - th - 50]];
    var pick = cand.filter(function (c) {
      var r = [c[0], Math.max(topMin, c[1]), c[0] + w, Math.max(topMin, c[1]) + th];
      return r[0] >= 16 && r[2] <= right && !labs.some(function (l) { return r[0] < l[2] && r[2] > l[0] && r[1] < l[3] && r[3] > l[1]; });
    })[0] || cand[0];
    h += '<div class="tip ' + x.lv + '" style="left:' + Math.round(pick[0]) + 'px;top:' + Math.round(Math.max(topMin, pick[1])) + 'px;width:' + w + 'px"><b>' + (x.lv === 'bad' ? '◆ ' : '▲ ') + esc(title) + '</b>' + esc(body) + '</div>';
  });
  return h;
}
function immOv(paneled) { return ZONES.map(lblHtml).join('') + immChips() + tipsHtml(paneled); }
function kpiHtml() {
  var y = N.yield_pct == null ? null : +N.yield_pct;
  var it = [['투입', num(N.packs_in), '팩'], ['완료', num(N.done), '/ ' + num(N.packs_in)], ['GOOD', num(N.good), '팩'], ['NG', num(N.ng), '팩'], ['격리', num(N.iso), '팩'], ['수율', y == null ? '—' : y.toFixed(1), '%']];
  return '<div class="glass ikpi' + (stale ? ' old' : '') + '"><div class="ihh"><b>이 운전</b>' + (stale ? '<span class="otag">' + LASTRX + ' 기준</span>' : '<small>' + esc(FO.started || '') + ' 시작</small>') + '</div><div class="kg">' +
    it.map(function (k) { return '<div><span>' + k[0] + '</span><b>' + k[1] + '<small>' + k[2] + '</small></b></div>'; }).join('') + '</div>' +
    (y == null ? '' : '<div class="ynote">목표 85% · ' + (y < 85 ? '<b>' + (y - 85).toFixed(1).replace('-', '−') + '%p</b>' : '달성') + '</div>') + '</div>';
}
function immAlarms() {
  var list = ALX.slice(0, 3);
  return '<div class="glass ial' + (stale ? ' old' : '') + '"><div class="ihh"><b>알람</b><small>미확인 먼저 · 누르면 그 설비</small><a class="btn" data-go="theme:alarm">전체 ' + AL.length + '건 <em>›</em></a></div>' +
    (list.length ? list.map(function (x) {
      var go = x.act ? 'asel:' + x.key : ZB[x.zone] ? 'izone:' + x.zone : 'theme:alarm';
      return '<a class="iar' + (x.un ? ' un' : '') + '" data-go="' + esc(go) + '"><span class="sh ' + (x.act ? x.lv : 'past') + '">' + esc(x.a.shape) + '</span><span>' + esc(x.at) + '</span><span class="t">' + esc(x.text) + '</span><span class="s">' + esc(x.a.state) + '</span>' +
        '<span class="ack' + (x.un ? ' u ' + x.lv : '') + '">' + (x.un ? '미확인' : '✓ 확인됨') + '</span><em>›</em></a>';
    }).join('') : '<div class="iempty">이 운전 알람 없음</div>') + '</div>';
}
function incMode() {   // 사건 패널: 구역을 누르면 그 구역, 문제 때는 저절로(접으면 같은 알람 동안 접힌 채), 알약을 누르면 다시
  if (S.izone) return 'zone';
  var open = S.iforce || el.dataset.iclosed !== AKEY;
  if (stale) return open ? 'feed' : '';
  return ACT.length && open ? 'alarm' : '';
}
function ir(k, v) { return '<div class="ir"><span>' + k + '</span><div>' + escU(v) + '</div></div>'; }
function impact(X) {
  if (estop) return '라인 전체 정지 · 진행 중 팩 ' + num(N.in_process) + '팩';
  var w = []; ZONES.forEach(function (z) { if (z.id !== X.zone) z.now.forEach(function (k) { if (chip(L[k])) w = w.concat(chip(L[k]).split(' · ')); }); });
  return w.length ? '다른 곳 팩 ' + w.length + '개 대기 · ' + w.join(' · ') : '다른 구역 영향 없음';
}
function whyEvents(X) {   // 이 알람의 직전 신호: 사건 일지에서 이 알람 발생(같은 시각) 앞 2건 + 알람
  if (!EVR.length || !X.at) return null;
  var ev = EVR.slice().sort(function (a, b) { return num(a.seq) - num(b.seq); }), i = -1, out;
  for (var k = ev.length - 1; k >= 0; k--) if (ev[k].event_type === 'alarm.raised' && ev[k].at === X.at) { i = k; break; }
  if (i >= 0) out = ev.slice(Math.max(0, i - 2), i + 1);
  else { out = ev.filter(function (e) { return (e.at || '') <= X.at; }).slice(-2); out.push({ at: X.at, event_type: 'alarm.raised', station_code: '', entity_id: '' }); }
  return out.map(function (e) {
    var z = ST2Z[e.station_code], d = z ? ZB[z].sn : e.station_code === '2B-LINE' ? '라인 전체' : (e.station_code || '');
    var m = /P\d{4}-0*(\d+)/.exec(e.entity_id || ''); if (m) d += (d ? ' · ' : '') + 'PACK ' + m[1];
    return [e.at || '', EVN[e.event_type] || e.event_type, d, e.event_type === 'alarm.raised'];
  });
}
function bandAlarm() { return stale ? null : (ACT.filter(function (x) { return x.zone === 'LINE'; })[0] || ACT[0] || null); }
function alarmDetail(X, list) {
  var bm = bMatch(X), banded = (estop || stale) && X === bandAlarm(), grp = X.grp, p = X.pk ? pkByNo(X.pk) : null;
  if (!p && bm) { var mm = /PACK (\d+)/.exec(B.who || ''); if (mm) p = pkByNo(mm[1]); }
  var h = '<div class="ih ' + X.lv + '"><span class="tt">' + esc(X.a.shape) + ' ' + esc(whereName(X)) + ' · ' + esc(X.what) + '</span><a class="x" data-go="iclose" title="접기">×</a></div><div class="scr">';
  if (list.length > 1) h += '<div class="isec">지금 알람 ' + list.length + '건<small>누르면 아래에 자세히</small></div>' + list.map(function (x) {
    return '<a class="ili' + (x.key === X.key ? ' on' : '') + '" data-go="asel:' + esc(x.key) + '"><span class="sh ' + x.lv + '">' + esc(x.a.shape) + '</span><span class="t">' + esc(whereName(x) + ' · ' + x.what) + '</span><span class="u' + (x.un ? ' un ' + x.lv : '') + '">' + (x.un ? '미확인' : '✓') + '</span><em>›</em></a>'; }).join('') +
    '<div class="isec">' + esc(X.a.shape) + ' ' + esc(whereName(X)) + ' · ' + esc(X.what) + '</div>';
  h += ir('무엇', X.what + (bm && B.note ? ' — ' + B.note : '')) + ir('어디', whereName(X) + (grp ? ' · ' + GROUPNAME[grp] : '')) + ir('언제', (X.at || '—') + ' 발생 · ' + (X.un ? '미확인' : '확인됨')) +
    ir('대상', bm ? (B.who || '—') : X.pk ? 'PACK ' + X.pk : '—') + ir('영향', impact(X));
  var why = whyEvents(X);
  h += '<div class="isec">왜 · 직전 신호<small>사건 일지 · 시간 순</small></div>' + (why ? why.map(function (w) { return '<div class="itl' + (w[3] ? ' last' : '') + '"><i></i><b>' + esc(w[0]) + '</b> ' + esc(w[1]) + (w[2] ? '<em>' + esc(w[2]) + '</em>' : '') + '</div>'; }).join('') : '<div class="inone">이 운전의 사건 일지 기록 없음</div>');
  var steps = bm ? [B.step1, B.step2, B.step3].filter(Boolean) : [];
  if (banded && steps.length) h += '<div class="isec">할 일<small>위 띠 1 · 2 · 3</small></div>';
  else h += '<div class="isec">할 일</div>' + (steps.length ? steps.map(function (s, i) { return '<div class="istp"><em>' + (i + 1) + '</em>' + esc(s) + '</div>'; }).join('') : '<div class="inone">HMI 알람 화면의 안내를 따름</div>');
  h += '</div><div class="ibtn">' + (ZB[X.zone] ? '<a class="btn" data-go="zone:' + X.zone + '" title="구역 상세">' + no(ZB[X.zone]) + esc(ZB[X.zone].sn) + ' <em>›</em></a>' : '') +
    (p ? '<a class="btn" data-go="pack:' + esc(p.pack_id) + '" title="팩 기록">PACK ' + esc(p.plc_no) + ' <em>›</em></a>' : '') + '<a class="btn" data-go="theme:event">사건 일지 <em>›</em></a></div>';
  return h;
}
function feedDetail() {
  var h = '<div class="ih feed"><span class="tt">○ 데이터 수신 · 수신 끊김</span><a class="x" data-go="iclose" title="접기">×</a></div><div class="scr">';
  h += ir('무엇', '수신 끊김' + (B.note ? ' — ' + B.note : '')) + ir('어디', '데이터 수신(번역기 · DB 연결)') + ir('언제', '마지막 수신 ' + LASTRX + ' · ' + ago(N.feed_age)) +
    ir('영향', '알 수 없음 — 라인 상태 · 숫자 · 팩 위치는 ' + LASTRX + ' 기준');
  h += '<div class="isec">할 일<small>위 띠 1 · 2</small></div>';
  if (ACT.length) h += '<div class="isec">끊기기 전 활성 알람 ' + ACT.length + '건<small>' + LASTRX + ' 기준</small></div>' + ACT.map(function (x) { return '<div class="ili old"><span class="sh past">' + esc(x.a.shape) + '</span><span class="t">' + esc(whereName(x) + ' · ' + x.what) + '</span><span class="u">' + (x.un ? '미확인' : '✓') + '</span></div>'; }).join('');
  return h + '</div><div class="ibtn"><a class="btn" data-go="theme:coll">수집 상태 <em>›</em></a><a class="btn" data-go="theme:event">사건 일지 <em>›</em></a></div>';
}
function zoneSummary(id) {
  var z = ZB[id], s = ZST[id], now = z.now.map(function (k) { return chip(L[k]); }).filter(Boolean).join(' · ');
  var rec = TL.filter(function (t) { return z.st.indexOf(t.station_code) >= 0; }).sort(function (a, b) { return a.at < b.at ? 1 : -1; }).slice(0, 4);
  var h = '<div class="ih ok">' + no(z) + '<span class="tt">' + esc(z.name) + '</span>' + sc(s) + '<a class="x" data-go="iclose" title="접기">×</a></div><div class="scr">';
  h += ir('지나간 팩', num(L[z.c]) + '팩') + ir('지금 팩', now || '—') + ir('상태', SN[s][1] + (stale ? ' (' + LASTRX + ' 기준)' : ''));
  if (rec.length) h += '<div class="isec">최근 기록<small>이 구역 · 최신순</small></div>' + rec.map(function (t) { return '<div class="itl"><i></i><b>' + esc(t.at) + '</b> ' + esc(t.stage) + '<em>PACK ' + esc((PKB[t.pack_id] || {}).plc_no || '') + (t.detail ? ' · ' + escU(t.detail) : '') + '</em></div>'; }).join('');
  return h + '</div><div class="ibtn"><a class="btn" data-go="zone:' + id + '">' + no(z) + esc(z.sn) + ' 상세 <em>›</em></a>' +
    (Object.keys(CCMD).some(function (k) { return CCMD[k].zone === id; }) ? '<a class="btn" data-go="ctlz:' + id + '">' + ic('ctl', 20) + '이 구역 조작 <em>›</em></a>' : '') + '</div>';   // (12-07) 같은 조작 창으로
}
function incHtml(mode) {
  if (!mode) return '<div class="glass iopen">' + (ACT.length || stale ? '사건 패널 접힘 · 위 알람 알약으로 다시 열기' : '구역 이름표를 누르면 그 구역 요약') + '</div>';
  var h = '<div class="glass inc">';
  if (mode === 'feed') h += feedDetail();
  else {
    var list = mode === 'zone' ? zAlarms(S.izone).concat(ACT.filter(function (x) { return x.zone === 'LINE'; })) : ACT;
    var X = (S.asel && list.filter(function (x) { return x.key === S.asel; })[0]) || list[0] || null;
    h += X ? alarmDetail(X, list) : zoneSummary(S.izone);
  }
  return h + '</div>';
}
function bandHtml() {   // 라인 전체 정지 · 수신 끊김: 위쪽 띠(할 일은 여기에만)
  if (!estop && !stale) return '';
  var X = bandAlarm(), bm = stale || bMatch(X), steps = bm ? [B.step1, B.step2, B.step3].filter(Boolean) : [];
  var loc = stale ? (B.loc || '데이터 수신') : '라인 전체', what = stale ? (B.what || '수신 끊김') : X ? X.what : '라인 정지', who = stale ? '마지막 수신 ' + LASTRX + ' · ' + ago(N.feed_age) : bm ? (B.who || '') : '';
  return '<div class="iband' + (stale ? ' feed' : '') + '"><span class="bl">' + esc(loc) + '</span><b>' + (stale ? '○ ' : '◆ ') + esc(what) + '</b><span class="bw">' + esc(who) + '</span><span class="sp"></span>' +
    (steps.length ? '<span class="btd">할 일</span>' + steps.map(function (s, i) { return '<span class="bst"><em>' + (i + 1) + '</em>' + esc(s) + '</span>'; }).join('<i>→</i>') : '') + '</div>';
}
function legendHtml() {
  return '<div class="ilg"><span><i class="sw-n">6팩</i>지나간 팩 수</span><span><i class="sw-c">101</i>지금 있는 팩</span><span><i class="sw-h"></i>빨간 윤곽 = 지금 알람 설비</span>' +
    (HL.some(function (x) { return x.lv === 'warn'; }) ? '<span><i class="sw-h w"></i>노란 윤곽 = 경고</span>' : '') + '</div>';
}
function renderImm() {
  var imm = el._pgEl.querySelector('.imm'), mode = incMode(), paneled = !!mode;
  var cls = 'imm' + (estop || stale ? ' dim banded' : '') + (paneled ? ' paneled' : '');
  if (imm.className !== cls) imm.className = cls;
  var stg = imm.querySelector('.stage'), k = stageKey();
  if (stg._k !== k) { stg.innerHTML = stageHtml(); stg._k = k; }
  stg.querySelectorAll('img.hv').forEach(function (i) { i.classList.toggle('on', i.dataset.hv === S.izone); });
  put('ov', immOv(paneled)); put('band', bandHtml()); put('kpi', kpiHtml()); put('al', immAlarms()); put('inc', incHtml(mode)); put('lg', legendHtml());
}

// ── 구역 상세(단색 다크): 구역 띠 · 확대 렌더 + 문제 설비 윤곽 + 카드(연결선) · 이 구역 알람 · 지난 팩 ──
var ZW = 1390, ZH = 542, CW = 320;
var AGRP = { IN: { rfid: 'IN_RFID', conv: 'IN_RFID', pack: 'IN_RFID' }, ASRS: { ca: 'ASRS_CRANE_A', rack: 'ASRS_RACK', cb: 'ASRS_CRANE_B' }, ISO: { rail: 'ISO_RAIL' },
  INSP: { head: 'INSP_STATION', conv: 'INSP_STATION' }, RT: { head: 'RT_STATION', conv: 'RT_STATION' }, F2: { sort: 'F2_SORT', elev: 'F2_SORT' } };   // 카드 연결점 → 강조 묶음(빨간 선)
function zbandHtml() {
  return ZONES.map(function (z) {
    var s = ZST[z.id], cur = z.id === S.zone;
    return '<a class="ztab ' + s + (cur ? ' cur' : '') + '"' + (cur ? '' : ' data-go="zone:' + z.id + '"') + '>' + no(z) + ic(z.ic, 24, 'zi') + '<span class="zt"><b>' + esc(z.sn) + '</b><small>' + SN[s][0] + ' ' + SN[s][1] + ' · ' + num(L[z.c]) + '팩</small></span>' + (cur ? '' : '<em>›</em>') + '</a>';
  }).join('');
}
function zgeo(id) {   // 구역 렌더를 패널에 채우되, 연결점들이 가운데 오게 세로 위치를 고름(머리줄은 넘지 않음)
  var o = OVZ[id] || {}, oW = o.W || 1290, oH = o.H || 806, s = Math.max(ZW / oW, ZH / oH), iw = oW * s, ih = oH * s, A = (o.anchor || {})[id] || {};
  var ys = Object.keys(A).map(function (k) { return A[k][1] * s; }), cy = ys.length ? (Math.min.apply(null, ys) + Math.max.apply(null, ys)) / 2 : ih / 2;
  return { s: s, iw: iw, ih: ih, x0: Math.round((ZW - iw) / 2), y0: Math.round(clamp(ZH / 2 - cy, ZH - ih, 0)), A: A, o: o };
}
function zimgHtml(id, g) {
  var sh = ZSH[id] || {}, h = '<div class="zimg" style="left:' + g.x0 + 'px;top:' + g.y0 + 'px;width:' + Math.round(g.iw) + 'px;height:' + Math.round(g.ih) + 'px"><img class="zb" src="' + A_('zone_' + id + '.jpg') + '">';
  HL.filter(function (x) { return x.z === id; }).forEach(function (x) { var b = sh[x.g]; if (b) h += '<img class="hl ' + x.lv + (x.un ? ' blink' : '') + '" src="' + A_('zhl_' + id + '_' + x.g + '.png') + '" style="left:' + Math.round(b.bbox[0] * g.s) + 'px;top:' + Math.round(b.bbox[1] * g.s) + 'px;width:' + Math.round((b.bbox[2] - b.bbox[0]) * g.s) + 'px">'; });
  return h + '</div>';
}
function segX(a, b, c, d) {   // 두 선분이 만나나(닿음 포함)
  function o(p, q, r) { var v = (q[1] - p[1]) * (r[0] - q[0]) - (q[0] - p[0]) * (r[1] - q[1]); return Math.abs(v) < 1e-6 ? 0 : v > 0 ? 1 : 2; }
  function on(p, q, r) { return Math.min(p[0], r[0]) - 1e-6 <= q[0] && q[0] <= Math.max(p[0], r[0]) + 1e-6 && Math.min(p[1], r[1]) - 1e-6 <= q[1] && q[1] <= Math.max(p[1], r[1]) + 1e-6; }
  var o1 = o(a, b, c), o2 = o(a, b, d), o3 = o(c, d, a), o4 = o(c, d, b);
  if (o1 !== o2 && o3 !== o4) return true;
  return (o1 === 0 && on(a, c, b)) || (o2 === 0 && on(a, d, b)) || (o3 === 0 && on(c, a, d)) || (o4 === 0 && on(c, b, d));
}
function segRect(a, b, R) { var x1 = Math.min(a[0], b[0]), x2 = Math.max(a[0], b[0]), y1 = Math.min(a[1], b[1]), y2 = Math.max(a[1], b[1]); return x2 > R.x + 1 && x1 < R.x + R.w - 1 && y2 > R.y + 1 && y1 < R.y + R.h - 1; }
function route(R, a) {   // 카드 → 연결점 꺾은선(가로 → 세로). 연결점이 카드 밑이면 null
  if (a[0] >= R.x + R.w) { var y = clamp(a[1], R.y + 23, R.y + R.h - 18); return [[R.x + R.w, y], [a[0], y], a]; }
  if (a[0] <= R.x) { var y2 = clamp(a[1], R.y + 23, R.y + R.h - 18); return [[R.x, y2], [a[0], y2], a]; }
  var x = clamp(a[0], R.x + 24, R.x + R.w - 24);
  if (a[1] < R.y) return [[x, R.y], [x, a[1]], a];
  if (a[1] > R.y + R.h) return [[x, R.y + R.h], [x, a[1]], a];
  return null;
}
function layout(cards, g) {   // 카드 4칸(왼 · 오른 × 위 · 아래)에 놓는 24가지를 다 보고, 선이 서로 안 겹치고 짧은 것을 고름
  var M = 16, SL = ['LT', 'RT', 'LB', 'RB'], perms = [], best = null;
  cards.forEach(function (c) { c.h = 46 + c.rows.length * 36 + 8; var a = c.line && g.A[c.a]; c.ap = a ? [g.x0 + a[0] * g.s, g.y0 + a[1] * g.s] : null; });
  (function pm(a, rest) { if (!rest.length) { perms.push(a); return; } rest.forEach(function (v, i) { pm(a.concat([v]), rest.slice(0, i).concat(rest.slice(i + 1))); }); })([], [0, 1, 2, 3]);
  perms.forEach(function (pp) {
    var R = cards.map(function (c, i) { var s = SL[pp[i]]; return { x: s[0] === 'L' ? M : ZW - CW - M, y: s[1] === 'T' ? M : ZH - M - c.h, w: CW, h: c.h }; }), cost = 0;
    var paths = cards.map(function (c, i) { if (!c.ap) return null; var p = route(R[i], c.ap); if (!p) cost += 1e6; return p; });
    cards.forEach(function (c) { if (c.ap) R.forEach(function (r) { if (c.ap[0] > r.x - 8 && c.ap[0] < r.x + r.w + 8 && c.ap[1] > r.y - 8 && c.ap[1] < r.y + r.h + 8) cost += 1e6; }); });
    paths.forEach(function (p, i) {
      if (!p) return;
      for (var k = 1; k < p.length; k++) { cost += Math.abs(p[k][0] - p[k - 1][0]) + Math.abs(p[k][1] - p[k - 1][1]); R.forEach(function (r, j) { if (j !== i && segRect(p[k - 1], p[k], r)) cost += 5e3; }); }
      paths.forEach(function (q, j) { if (j <= i || !q) return; for (var a = 1; a < p.length; a++) for (var b = 1; b < q.length; b++) if (segX(p[a - 1], p[a], q[b - 1], q[b])) cost += 1e4; });
    });
    if (!best || cost < best.cost) best = { cost: cost, R: R, paths: paths };
  });
  cards.forEach(function (c, i) { c.R = best.R[i]; c.path = best.paths[i]; });
}
function pcard(c) {
  return '<div class="pcard ' + c.k + (c.lvl ? ' ' + c.lvl : '') + (stale ? ' old' : '') + '" style="left:' + c.R.x + 'px;top:' + c.R.y + 'px;width:' + CW + 'px"><div class="pch">' + ic(c.ic, 22) + '<span>' + esc(c.t) + '</span>' +
    (c.lvl ? '<i class="lv ' + c.lvl + '">' + (c.lvl === 'bad' ? '◆ 알람' : '▲ 경고') + '</i>' : '') + '</div>' +
    c.rows.map(function (r) { return '<div class="pcr"><span>' + esc(r[0]) + '</span><b class="' + (r[2] || '') + '">' + escU(r[1]) + '</b></div>'; }).join('') + '</div>';
}
function zoneChips(id, g) {
  var pa = g.o.packat || [], list = [];
  function at(q) { return [g.x0 + q[0] * g.s, g.y0 + q[1] * g.s]; }
  if (id === 'ASRS') RK.filter(function (r) { return r.packs; }).forEach(function (r) { var q = pa[num(r.slot) - 1]; if (q) String(r.packs).split(',').forEach(function (n) { var pk = pkByNo(n), xy = at(q); list.push({ x: xy[0], y: xy[1], t: n, pid: pk ? pk.pack_id : '', hot: r.hot }); }); });
  else pz(id).forEach(function (p, i) { if (pa[i]) { var xy = at(pa[i]); list.push({ x: xy[0], y: xy[1], t: p.plc_no, pid: p.pack_id, hot: id === 'ISO' }); } });
  return spread(list, 28).map(chipHtml).join('');
}
function zovHtml(id, g) {
  var cards = zoneCards(id), badG = {}, ag = AGRP[id] || {}, svg = svgOpen(ZW, ZH).replace('style="display:block"', 'class="zl"'), topL = '';
  HL.forEach(function (x) { if (x.z === id) badG[x.g] = x.lv; });
  cards.forEach(function (c) { c.line = c.k !== 'k-in' && !!c.a; c.lvl = c.a && ag[c.a] && badG[ag[c.a]] ? badG[ag[c.a]] : ''; });
  layout(cards, g);
  cards.forEach(function (c) {
    if (!c.path) return;
    var d = 'M' + c.path.map(function (p) { return p[0].toFixed(1) + ' ' + p[1].toFixed(1); }).join('L'), col = c.lvl === 'bad' ? '#FF5C5C' : c.lvl === 'warn' ? '#FFC24A' : '#F2F5FA', e = c.path[c.path.length - 1];
    var s = '<path d="' + d + '" fill="none" stroke="#0A0F1C" stroke-opacity=".5" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/><path d="' + d + '" fill="none" stroke="' + col + '" stroke-width="3" stroke-linejoin="round"/>' +
      '<circle cx="' + e[0].toFixed(1) + '" cy="' + e[1].toFixed(1) + '" r="7" fill="#0A0F1C" stroke="' + col + '" stroke-width="3"/>';
    if (c.lvl) topL += s; else svg += s;   // 문제 설비로 가는 선은 맨 위에
  });
  return svg + topL + '</svg>' + zoneChips(id, g) + cards.map(pcard).join('');
}
function zoneCards(id) {   // 카드: k(종류: k-eq 설비 · k-ms 측정 · k-in 기준/정보 — 기준/정보는 선 없음) · ic · t(제목) · rows · a(연결점)
  var p4 = PK.filter(function (p) { return +p.pack_type === 4; }).length, p6 = PK.filter(function (p) { return +p.pack_type === 6; }).length;
  var now = ZB[id].now.map(function (k) { return chip(L[k]); }).filter(Boolean).join(' · ') || '—', zAct = zAlarms(id).length > 0;
  var lastIn = PK.length ? PK[PK.length - 1] : null, c4 = CRB[4] || {}, c6 = CRB[6] || {};
  function vc(t, kk) { return num(t[kk]) > 1 ? 'past-ng' : ''; }   // 지난 측정값이 NG 경계를 넘음 → 차분한 빨강
  if (id === 'IN') return [
    { k: 'k-eq', ic: 'conv', t: '입고 컨베이어', a: 'conv', rows: [['지나간 팩', num(L.c_in) + '팩'], ['4S / 6S', p4 + ' / ' + p6 + '팩'], ['마지막 입고', lastIn ? lastIn.reg : '—']] },
    { k: 'k-ms', ic: 'scan', t: 'RFID ① 리더', a: 'rfid', rows: [['읽은 팩', num(L.c_in) + '팩'], ['마지막', lastIn ? 'PACK ' + lastIn.plc_no : '—'], ['팩 전압', lastIn ? lastPart(tlDetail(lastIn.pack_id, '입고 · RFID①')) || '—' : '—']] },
    { k: 'k-eq', ic: 'pack', t: '지금 컨베이어 위', a: 'pack', rows: [['팩', now]] },
    { k: 'k-in', ic: 'clock', t: '다음 구간 · AS/RS', a: 'next', rows: [['입고 → 보관 평균', sec(avg(PK.map(function (p) { return p.to_storage_s; })))], ['가장 길었던', sec(mx(PK.map(function (p) { return p.to_storage_s; })))]] }];
  if (id === 'ASRS') {
    var used = RK.filter(function (r) { return r.t != null; }).length, tmax = mx(RK.map(function (r) { return r.t; })), hotN = RK.filter(function (r) { return r.hot; }).length;
    var prio = TL.filter(function (t) { return t.stage === '우선 인출 (격리)'; }).length;
    return [
      { k: 'k-eq', ic: 'crane', t: '크레인 A · 입고', a: 'ca', rows: [['옮긴 팩', num(L.c_asa) + '팩'], ['입고 → 보관 평균', sec(avg(PK.map(function (p) { return p.to_storage_s; })))]] },
      { k: 'k-ms', ic: 'shelf', t: '랙 24칸 · 보관 온도', a: 'rack', rows: [['쓴 칸', used + ' / 24칸'], ['지금 보관', chip(L.now_rack) || '—'], ['최고 온도', tmax == null ? '—' : tmax.toFixed(1) + ' °C', tmax != null && tmax > HOT ? (zAct ? 'now-bad' : 'past-iso') : ''], ['발열 칸', hotN + '칸']] },
      { k: 'k-eq', ic: 'crane', t: '크레인 B · 출고', a: 'cb', rows: [['꺼낸 팩', num(L.c_asb) + '팩'], ['우선 인출(격리)', prio + '팩']] },
      { k: 'k-in', ic: 'ruler', t: '보관 시간 · 기준', a: 'hot', rows: [['평균 보관', sec(avg(PK.map(function (p) { return p.storage_s; })))], ['가장 길었던', sec(mx(PK.map(function (p) { return p.storage_s; })))], ['발열 기준', '> ' + HOT.toFixed(1) + ' °C']] }];
  }
  if (id === 'ISO') {
    var isoP = PK.filter(function (p) { return p.result === 'ISO'; }), li = isoP[isoP.length - 1], ltmp = li ? tempOf(tlDetail(li.pack_id, 'AS/RS 보관')) : null;
    var got = TL.filter(function (t) { return t.stage === '격리 수거'; }).length;
    return [
      { k: 'k-eq', ic: 'rail', t: '격리 레일', a: 'rail', rows: [['격리한 팩', num(L.c_iso) + '팩'], ['지금 레일 위', chip(L.now_iso) || '—']] },
      { k: 'k-ms', ic: 'therm', t: '발열 판정', a: 'tt', rows: [['최근 격리', li ? 'PACK ' + li.plc_no : '—'], ['보관 온도', ltmp || '—', ltmp ? 'past-iso' : ''], ['기준', '> ' + HOT.toFixed(1) + ' °C']] },
      { k: 'k-in', ic: 'list', t: '처리', a: 'rem', rows: [['사람이 할 일', 'HMI 수거 완료'], ['수거한 팩', got + '팩']] }];
  }
  if (id === 'INSP' || id === 'RT') {
    var stc = id === 'INSP' ? '2B-INSP' : '2B-RT', ts = TS.filter(function (t) { return t.station_code === stc; }), t = ts[ts.length - 1] || {};
    var pass = ts.filter(function (r) { return r.verdict_name === 'PASS'; }).length, rtn = ts.filter(function (r) { return r.verdict_name === 'RETEST'; }).length;
    var cards = [
      { k: 'k-ms', ic: 'gauge', t: (id === 'INSP' ? '검사기' : '재검사기') + ' · 최근 값', a: 'head', rows: t.pack_id ? [['팩', 'PACK ' + t.plc_no + ' · ' + t.pack_type + 'S'], ['ΔV', t.dv_mv + ' mV', vc(t, 'dv_ratio')], ['IR', (+t.ir_mohm).toFixed(2) + ' mΩ', vc(t, 'ir_ratio')], ['온도', (+t.temp_c).toFixed(1) + ' °C', vc(t, 'temp_ratio')], ['판정', t.verdict_name, /^NG/.test(t.verdict_name || '') ? 'past-ng' : '']] : [['검사', '아직 없음']] },
      { k: 'k-eq', ic: 'conv', t: id === 'INSP' ? '메인 검사 라인' : '재검사 라인', a: 'conv', rows: [['검사', ts.length + '회'], ['PASS', pass + '회'], [id === 'INSP' ? 'RETEST' : 'NG', (id === 'INSP' ? rtn : ts.length - pass) + '회'], ['지금', chip(L[ZB[id].now[0]]) || '—']] },
      { k: 'k-in', ic: 'ruler', t: '판정 기준 · 4S / 6S', a: '', rows: [['ΔV PASS', c4.dv_warn_mv + ' / ' + c6.dv_warn_mv + ' mV 이하'], ['ΔV NG', c4.dv_ng_mv + ' / ' + c6.dv_ng_mv + ' mV 초과'], ['IR PASS', (num(c4.ir_warn_uohm) / 1000).toFixed(2) + ' / ' + (num(c6.ir_warn_uohm) / 1000).toFixed(2) + ' mΩ'], ['온도 NG', '> ' + (num(c4.temp_ng_x10) / 10).toFixed(1) + ' °C']] }];
    if (id === 'INSP') cards.push({ k: 'k-eq', ic: 'next', t: '다음 · 턴테이블 2', a: 'tt', rows: [['출고 → 검사 평균', sec(avg(PK.map(function (p) { return p.to_test_s; })))], ['검사 → 출하 평균', sec(avg(PK.map(function (p) { return p.to_out_s; })))]] });
    else cards.push({ k: 'k-in', ic: 'ruler', t: '재검사 규칙', a: '', rows: [['재검 횟수', '최대 ' + num(c4.retest_limit) + '회'], ['재검 전 정치', '20 s'], ['회복(PASS)', num(N.retest_recovered) + '팩']] });
    return cards;
  }
  var ngc = {}; PK.filter(function (p) { return p.result === 'NG'; }).forEach(function (p) { ngc[p.ng_cause || '기타'] = (ngc[p.ng_cause || '기타'] || 0) + 1; });
  return [
    { k: 'k-eq', ic: 'up', t: '엘리베이터', a: 'elev', rows: [['올린 팩', num(L.c_e1) + '팩']] },
    { k: 'k-eq', ic: 'pallet', t: 'GOOD 팔레타이저', a: 'pal', rows: [['출하', num(L.c_pal) + '팩'], ['검사 → 출하 평균', sec(avg(PK.map(function (p) { return p.to_out_s; })))]] },
    { k: 'k-eq', ic: 'conv', t: '2층 분류', a: 'sort', rows: [['분류한 팩', num(L.c_sort) + '팩'], ['지금', chip(L.now_sort) || '—']] },
    { k: 'k-eq', ic: 'out', t: 'NG 배출', a: 'ng', rows: [['NG', num(L.c_ng) + '팩'], ['원인', Object.keys(ngc).map(function (k) { return k + ' ' + ngc[k] + '팩'; }).join(' · ') || '—']] }];
}
function alertBox(X) {   // 구역 · 팩 화면 오른쪽: 이 구역/팩에 걸린 알람(없으면 안 보임)
  var bm = bMatch(X), steps = bm ? [B.step1, B.step2, B.step3].filter(Boolean) : [];
  return '<div class="abox ' + X.lv + '"><div class="ah"><span class="sh">' + esc(X.a.shape) + '</span><b>' + esc(whereName(X)) + ' · ' + esc(X.what) + '</b></div>' +
    '<div class="aw">' + esc(bm ? (B.who || '') : X.pk ? 'PACK ' + X.pk : '') + '</div>' + steps.map(function (s, i) { return '<div class="as"><em>' + (i + 1) + '</em>' + esc(s) + '</div>'; }).join('') +
    '<div class="am">' + esc((X.at || '—') + ' 발생 · ' + (X.un ? '미확인' : '확인됨') + (bm && B.note ? ' · ' + B.note : '')) + '</div>' +
    (ACT.length > 1 ? '<a class="btn sm" data-go="alarm">지금 알람 ' + ACT.length + '건 · 사건 패널 <em>›</em></a>' : '') + '</div>';
}
function feedBox() {
  return '<div class="abox feed"><div class="ah"><span class="sh">○</span><b>데이터 수신 · 수신 끊김</b></div><div class="aw">마지막 수신 ' + LASTRX + ' · ' + ago(N.feed_age) + '</div>' +
    [B.step1, B.step2, B.step3].filter(Boolean).map(function (s, i) { return '<div class="as"><em>' + (i + 1) + '</em>' + esc(s) + '</div>'; }).join('') + '<div class="am">이 화면의 숫자 · 팩 위치는 ' + LASTRX + ' 기준</div></div>';
}
function alarmRows(F) {
  return F.map(function (x) {
    var op = S.aopen === x.key, p = x.pk ? pkByNo(x.pk) : null;
    return '<div class="ar' + (x.un ? ' un' : '') + (op ? ' op' : '') + '" data-aopen="' + esc(x.key) + '"><span class="sh ' + (x.act ? x.lv : 'past') + '">' + esc(x.a.shape) + '</span><div class="am2"><div class="l1"><b>' + esc(x.at) + '</b><span>' + esc(x.a.state) + '</span><span class="ck' + (x.un ? ' u ' + x.lv : '') + '">' + (x.un ? '미확인' : '✓ 확인됨') + '</span></div><div class="tx">' + esc(x.text) + '</div></div><em class="ex">' + (op ? '▾' : '▸') + '</em></div>' +
      (op ? '<div class="ad">' + (p ? '<a class="btn sm" data-go="pack:' + esc(p.pack_id) + '">PACK ' + esc(p.plc_no) + ' 기록 <em>›</em></a>' : '') + (ZB[x.zone] && !(PAGE === 'zone' && S.zone === x.zone) ? '<a class="btn sm" data-go="zone:' + x.zone + '">' + esc(ZB[x.zone].sn) + ' 상세 <em>›</em></a>' : '') +
        (x.act ? '<a class="btn sm" data-go="asel:' + esc(x.key) + '">사건 패널 <em>›</em></a>' : '<span>복귀한 알람</span>') + '</div>' : '');
  }).join('');
}
function alarmPanel(scope, id) {   // 이 구역 · 이 팩 알람만(기본) / 전체 / 미확인
  var mine = scope === 'zone' ? ALX.filter(function (x) { return x.zone === id || x.zone === 'LINE'; })
    : ALX.filter(function (x) { var n = String(PKB[id].plc_no); return x.pk === n || (bMatch(x) && new RegExp('PACK ' + n + '(\\D|$)').test(B.who || '')); });
  var un = ALX.filter(function (x) { return x.un; }), af = S.af || 'mine', F = af === 'all' ? ALX : af === 'un' ? un : mine;
  var chips = [['mine', scope === 'zone' ? '이 구역' : '이 팩', mine.length], ['all', '전체', ALX.length], ['un', '미확인', un.length]].map(function (c) { return '<a class="fc' + (af === c[0] ? ' on' : '') + '" data-af="' + c[0] + '">' + c[1] + ' <b>' + c[2] + '</b></a>'; }).join('');
  return '<div class="ph">' + ic('bell', 22, 'phi') + '<b>알람</b><span class="sp"></span><div class="fcs">' + chips + '</div></div><div class="tb scr">' + (alarmRows(F) || '<div class="empty">' + (af === 'mine' ? (scope === 'zone' ? '이 구역' : '이 팩') + ' 알람 없음' : '해당 알람 없음') + '</div>') + '</div>';
}
var GRID_P = 'grid-template-columns:22px minmax(104px,1.1fr) minmax(46px,.5fr) minmax(118px,1.2fr) minmax(170px,1.8fr) minmax(84px,.9fr) minmax(84px,.9fr) minmax(84px,.8fr) minmax(62px,.6fr)';
function packTable(list) {
  var cnt = { all: list.length, GOOD: 0, NG: 0, ISO: 0, RUN: 0 }; list.forEach(function (p) { cnt[rkey(p)]++; });
  var pf = S.pf || 'all', F = list.filter(function (p) { return pf === 'all' || rkey(p) === pf; });
  var chips = [['all', '전체', ''], ['GOOD', 'GOOD', 'GOOD'], ['NG', 'NG', 'NG'], ['ISO', '격리', 'ISO'], ['RUN', '진행 중', 'RUN']].map(function (c) { return '<a class="fc' + (pf === c[0] ? ' on' : '') + '" data-pf="' + c[0] + '">' + (c[2] ? '<i class="dot ' + c[2] + '"></i>' : '') + c[1] + ' <b>' + cnt[c[0]] + '</b></a>'; }).join('');
  var hd = '<div class="tr hd" style="' + GRID_P + '"><span></span><span>팩</span><span>종류</span><span>판정</span><span>지금 · 마지막 위치</span><span>입고</span><span>끝</span><span class="n">리드타임</span><span class="n">보관</span></div>';
  var body = F.map(function (p) {
    var op = S.open === p.pack_id, tl = TLB[p.pack_id] || [];
    return '<div class="tr rw' + (op ? ' op' : '') + '" data-open="' + esc(p.pack_id) + '" style="' + GRID_P + '"><span class="ex">' + (op ? '▾' : '▸') + '</span><b>PACK ' + esc(p.plc_no) + '</b><span>' + esc(p.pack_type) + 'S</span>' + rsTag(p) +
      '<span>' + esc(locName(p)) + '</span><span>' + esc(p.reg || '—') + '</span><span>' + esc(p.out_at || '—') + '</span><span class="n">' + sec(p.lead_s) + '</span><span class="n">' + sec(p.storage_s) + '</span></div>' +
      (op ? '<div class="trx"><div class="mini">' + tl.map(function (t, i) { return (i ? '<i>→</i>' : '') + '<span><b>' + esc(t.stage) + '</b> ' + esc(t.at) + (t.detail ? ' · ' + escU(t.detail) : '') + '</span>'; }).join('') + '</div><a class="btn sm" data-go="pack:' + esc(p.pack_id) + '">PACK ' + esc(p.plc_no) + ' 자세히 <em>›</em></a></div>' : '');
  }).join('');
  return '<div class="ph">' + ic('pack', 22, 'phi') + '<b>이 구역을 지난 팩</b><span class="sub">줄을 누르면 지나간 길이 펼쳐짐</span><span class="sp"></span>' + (stale ? '<span class="otag">' + LASTRX + ' 기준</span>' : '') + '<div class="fcs">' + chips + '</div></div><div class="tb scr">' + hd + (body || '<div class="empty">해당 팩 없음</div>') + '</div>';
}
function zoneRecent(id) {   // 이 구역에서 일어난 일(단계 단위, 최신순) — 팩 표는 팩 단위
  var z = ZB[id], rec = TL.filter(function (t) { return z.st.indexOf(t.station_code) >= 0; }).sort(function (a, b) { return a.at < b.at ? 1 : a.at > b.at ? -1 : 0; });
  return '<div class="ph">' + ic('clock', 22, 'phi') + '<b>이 구역 최근 기록</b><span class="sub">최신순 · 누르면 그 팩</span>' + (stale ? '<span class="sp"></span><span class="otag">' + LASTRX + ' 기준</span>' : '') + '</div><div class="tb scr">' +
    (rec.length ? rec.map(function (t) { var p = PKB[t.pack_id] || {}; return '<a class="rr" data-go="pack:' + esc(t.pack_id) + '"><b>' + esc(t.at) + '</b><span>' + esc(t.stage) + '</span><span class="pk">PACK ' + esc(p.plc_no || '') + '</span><em>›</em>' + (t.detail ? '<small>' + escU(t.detail) + '</small>' : '') + '</a>'; }).join('') : '<div class="empty">이 구역 기록 없음</div>') + '</div>';
}
function rackGrid() {   // 랙 24칸(6열 × 4단, 칸 = (단-1)*6 + 열): 이 운전 최고 보관 온도 · 지금 보관 중인 팩 — 예전 관제 화면에서 옮겨 옴
  var R = {}; RK.forEach(function (r) { R[num(r.slot)] = r; });
  var now = zAlarms('ASRS').length > 0, used = 0, hotN = 0, h = '<span></span>';
  for (var c = 1; c <= 6; c++) h += '<span class="ch">' + c + '열</span>';
  for (var lv = 4; lv >= 1; lv--) {
    h += '<span class="rl">' + lv + '단</span>';
    for (var c2 = 1; c2 <= 6; c2++) {
      var s = (lv - 1) * 6 + c2, r = R[s] || {}, pk = r.packs ? String(r.packs).split(',') : [], has = r.t != null, hot = has && !!r.hot;
      if (has) used++; if (hot) hotN++;
      var first = pk.length ? pkByNo(pk[0]) : null, cls = 'cell' + (has ? ' used' : '') + (hot ? ' hot' + (now && pk.length ? ' now' : '') : '') + (pk.length ? ' pk' : '') + (stale ? ' old' : '');
      h += '<' + (first ? 'a data-go="pack:' + esc(first.pack_id) + '"' : 'span') + ' class="' + cls + '" title="' + s + '번 칸">' +
        (pk.length ? '<b>' + esc(pk.join('·')) + '</b>' : '') + '<i>' + (has ? f1(r.t, 1) + '°' : '') + '</i></' + (first ? 'a' : 'span') + '>';
    }
  }
  h += '<span></span><span class="grp">4S</span><span class="grp">6S</span>';
  return '<div class="ph">' + ic('shelf', 22, 'phi') + '<b>랙 24칸 · 보관 온도</b><span class="sub">' + used + '칸 씀 · 발열 ' + hotN + '칸</span><span class="sp"></span>' + (stale ? '<span class="otag">' + LASTRX + ' 기준</span>' : '') + '</div>' +
    '<div class="rk">' + h + '</div><div class="rkl"><span><b>101</b> 지금 보관 중</span><span><i class="sw"></i>숫자 = 이 운전 최고 보관 온도</span><span><i class="sw hot"></i>발열 &gt; ' + HOT.toFixed(1) + ' °C</span></div>';
}
function critPlot(id) {   // 판정 기준 대비 점그림: 이 운전의 검사 값을 NG 경계(1.0)에 나눠 한 줄에 — 예전 관제 화면에서 옮겨 옴
  var stc = id === 'INSP' ? '2B-INSP' : '2B-RT', ts = TS.slice(), W = 430, x0 = 70, x1 = 410, sx = function (v) { return x0 + (x1 - x0) * clamp(+v || 0, 0, 1.3) / 1.3; };
  var rowsDef = [['ΔV', 'dv_ratio'], ['IR', 'ir_ratio'], ['온도', 'temp_ratio']], top = 34, gap = 46, Hs = top + gap * 3 + 26;
  var s = svgOpen(W, Hs) + T(x0, 20, '0', 13, '#95A1B8', 'middle') + T(sx(0.5), 20, '0.5', 13, '#95A1B8', 'middle') + T(sx(1), 20, '1.0 NG 경계', 13, '#F2A3A7', 'middle', 600);
  s += '<path d="M' + sx(1).toFixed(1) + ' 28V' + (top + gap * 3 - 6) + '" stroke="#E0868B" stroke-width="2" stroke-dasharray="6 5"/>';
  rowsDef.forEach(function (rw, i) {
    var y = top + 10 + i * gap;
    s += T(16, y + 6, rw[0], 16, '#F2F5FA', 'start', 600) + '<rect x="' + x0 + '" y="' + (y - 9) + '" width="' + (x1 - x0) + '" height="18" rx="9" fill="#26324B"/>';
    ts.forEach(function (r) {
      var v = num(r[rw[1]]), mine = r.station_code === stc, ng = v > 1, cx = sx(v).toFixed(1), col = ng ? '#E0868B' : mine ? '#C9D2E3' : '#95A1B8';
      s += mine ? '<circle cx="' + cx + '" cy="' + y + '" r="7" fill="' + col + '" stroke="#1A2438" stroke-width="2"/>' : '<circle cx="' + cx + '" cy="' + y + '" r="6" fill="none" stroke="' + col + '" stroke-width="2.5"/>';
    });
  });
  var mineN = ts.filter(function (r) { return r.station_code === stc; }).length, ngN = ts.filter(function (r) { return r.station_code === stc && (num(r.dv_ratio) > 1 || num(r.ir_ratio) > 1 || num(r.temp_ratio) > 1); }).length;
  s += T(16, Hs - 6, (id === 'INSP' ? '● 메인 검사 ○ 재검사' : '● 재검사 ○ 메인 검사') + ' · 점 = 검사 1회', 13, '#A9B4C8') + '</svg>';
  return '<div class="ph">' + ic('ruler', 22, 'phi') + '<b>판정 기준 대비</b><span class="sub">' + (id === 'INSP' ? '메인 검사' : '재검사') + ' ' + mineN + '회 · 경계 넘음 ' + ngN + '회</span><span class="sp"></span>' + (stale ? '<span class="otag">' + LASTRX + ' 기준</span>' : '') + '</div>' +
    '<div class="cp">' + (ts.length ? s : '<div class="empty">이 운전 검사 기록 없음</div>') + '</div>';
}
function renderZone() {
  var id = S.zone, z = ZB[id], g = zgeo(id);
  put('zband', zbandHtml());
  put('zh', no(z) + ic(z.ic, 24, 'phi') + '<b>' + esc(z.name) + ' · 설비 상세</b><span class="sub">카드 왼쪽 띠 <i class="kk k-eq"></i>설비 <i class="kk k-ms"></i>측정 <i class="kk k-in"></i>기준 · 정보 · 빨간 선 = 지금 알람 설비로</span><span class="sp"></span>' + (stale ? '<span class="otag">' + LASTRX + ' 기준</span>' : '') +
    (Object.keys(CCMD).some(function (k) { return CCMD[k].zone === z.id; }) ? '<a class="btn sm" data-go="view:ctl">' + ic('ctl', 18) + '이 구역 조작 <em>›</em></a>' : ''));   // (12-07) 그 구역 명령으로
  put('zimg', zimgHtml(id, g)); put('zov', zovHtml(id, g));
  var xs = ACT.filter(function (x) { return x.zone === id || x.zone === 'LINE'; });
  put('zbox', stale ? feedBox() : xs.length ? alertBox(xs[0]) : '');
  put('zal', alarmPanel('zone', id)); put('zx', id === 'ASRS' ? rackGrid() : id === 'INSP' || id === 'RT' ? critPlot(id) : ''); put('zrec', zoneRecent(id));
  var through = {}; TL.forEach(function (t) { if (z.st.indexOf(t.station_code) >= 0) through[t.pack_id] = 1; });
  put('zt', packTable(PK.filter(function (p) { return through[p.pack_id]; })));
}

// ── 팩 화면: 지나간 길 + 시간 막대 + 검사 값 · 팩 정보 · 사건 기록 · 이 팩 알람 ──
function packRoute() {
  var p = PKB[S.pack], tl = TLB[S.pack] || [], vis = {}, res = rkey(p), W = ZW, s = svgOpen(W, ZH);
  tl.forEach(function (t) { if (t.station_code && ST2Z[t.station_code]) vis[ST2Z[t.station_code]] = t.at; });
  s += '<defs><marker id="ra" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1L9 5L1 9" fill="none" stroke="#C3CCDB" stroke-width="1.8"/></marker></defs>';
  // ① 지나간 길: 구역 상자(같은 간격) + 구간 시간(상자 사이 위쪽)
  var nodes, segs, y = 40, NW = 150, NH = 74;
  if (res === 'ISO') { nodes = [['IN', '입고'], ['ASRS', 'AS/RS 보관'], ['ISO', '우선 인출 → 격리'], ['OUT', '격리 수거']]; segs = [['IN', 'ASRS', p.to_storage_s, '입고 → 보관'], ['ASRS', 'ISO', p.storage_s, '보관(발열)'], ['ISO', 'OUT', null, '']]; }
  else { nodes = [['IN', '입고'], ['ASRS', 'AS/RS 보관'], ['INSP', '메인 검사'], ['RT', '재검사'], ['F2', '2층 분류'], ['OUT', res === 'NG' ? 'NG 배출' : 'GOOD 출하']]; segs = [['IN', 'ASRS', p.to_storage_s, '입고 → 보관'], ['ASRS', 'INSP', p.storage_s, '보관'], ['INSP', 'RT', null, ''], ['RT', 'F2', null, ''], ['F2', 'OUT', null, '']]; }
  vis.OUT = p.out_at || null;
  var step = (W - 80 - NW) / (nodes.length - 1), NX = {};
  nodes.forEach(function (n, i) { n[2] = Math.round(40 + i * step); NX[n[0]] = n[2]; });
  segs.forEach(function (g) {
    var a = NX[g[0]] + NW, b = NX[g[1]], on = vis[g[0]] && vis[g[1]];
    if (g[0] === 'INSP' && g[1] === 'RT' && !vis.RT) { b = NX.F2; on = vis.INSP && vis.F2; }   // 재검사 없이 바로 2층
    if (g[0] === 'RT' && g[1] === 'F2' && !vis.RT) return;
    s += '<path d="M' + (a + 6) + ' ' + (y + NH / 2) + 'H' + (b - 8) + '" stroke="' + (on ? '#E1E7F2' : '#56627E') + '" stroke-width="' + (on ? 2.5 : 1.8) + '"' + (on ? '' : ' stroke-dasharray="6 5"') + ' marker-end="url(#ra)" fill="none"/>';
    if (g[2] != null) s += T((a + b) / 2, y + NH / 2 - 26, g[3], 14, '#A9B4C8', 'middle') + T((a + b) / 2, y + NH / 2 - 8, Math.round(g[2]) + 's', 16, '#F2F5FA', 'middle', 700);
  });
  nodes.forEach(function (n) {
    var on = !!vis[n[0]], last = n[0] === 'OUT' && on, skip = n[0] === 'RT' && !on && !!vis.F2, link = on && ZB[n[0]], cx = n[2] + NW / 2;
    var fill = last ? (res === 'NG' ? '#3A2229' : res === 'ISO' ? '#3A3020' : '#26324B') : on ? '#26324B' : '#141C2E';
    var stroke = last ? (res === 'NG' ? '#E0868B' : res === 'ISO' ? '#D6AA5A' : '#C3CCDB') : link ? '#7C93F5' : '#4A5672';
    var col = last ? (res === 'NG' ? '#E0868B' : res === 'ISO' ? '#D6AA5A' : '#F2F5FA') : on ? '#F2F5FA' : '#95A1B8';
    s += '<g' + (link ? ' data-go="zone:' + n[0] + '" style="cursor:pointer"' : '') + '><rect x="' + n[2] + '" y="' + y + '" width="' + NW + '" height="' + NH + '" rx="10" fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + (on ? 2 : 1.5) + '"' + (on ? '' : ' stroke-dasharray="5 4"') + '/>' +
      T(cx, y + 32, n[1] + (link ? ' ›' : ''), n[1].length > 7 ? 16 : 18, link ? '#DCE3FD' : col, 'middle', 700) + T(cx, y + 57, on ? vis[n[0]] : skip ? '거치지 않음' : '아직', 15, on ? '#A9B4C8' : '#95A1B8', 'middle') + '</g>';
  });
  // ② 시간 막대(이 팩이 어디서 시간을 썼나)
  var segT = [['입고 → 보관 이송', p.to_storage_s, '#4F6283'], ['랙 보관', p.storage_s, '#16746A'], ['출고 → 검사', p.to_test_s, '#5E6E8E'], ['검사 · 재검', p.test_s, '#5F4FC2'], ['검사 → 끝', p.to_out_s, '#4B566D']].filter(function (k) { return k[1] != null && +k[1] > 0; });
  var tot = segT.reduce(function (a, k) { return a + +k[1]; }, 0), gx = 40, gw = W - 80, gy = 182, xx = gx;
  s += T(40, gy - 16, '시간 막대 · 이 팩이 시간을 쓴 곳', 16, '#F2F5FA', 'start', 700) + T(W - 40, gy - 16, '입고 → 끝 ' + sec(p.lead_s), 15, '#A9B4C8', 'end', 700);
  segT.forEach(function (k) { var w = tot ? gw * k[1] / tot : 0; s += '<rect x="' + xx.toFixed(1) + '" y="' + gy + '" width="' + Math.max(w - 2, 1).toFixed(1) + '" height="34" rx="5" fill="' + k[2] + '"/>' + (w > 56 ? T(xx + w / 2, gy + 23, Math.round(k[1]) + 's', 15, '#FFFFFF', 'middle', 700) : ''); xx += w; });
  segT.forEach(function (k, i) { var lx = gx + i * gw / Math.max(segT.length, 1); s += '<rect x="' + lx + '" y="' + (gy + 48) + '" width="14" height="14" rx="3" fill="' + k[2] + '"/>' + T(lx + 20, gy + 60, k[0] + ' ' + Math.round(k[1]) + 's', 15, '#C3CCDB'); });
  if (!segT.length) s += T(40, gy + 22, '시간 기록 없음', 15, '#95A1B8');
  // ③ 검사 값: NG 경계 대비(1.0 = 경계), 메인 · 재검 나란히
  var ts = TS.filter(function (r) { return r.pack_id === S.pack; }), c = CRB[+p.pack_type] || {}, ty0 = 288, x0 = 170, Lw = 940;
  var sx = function (v) { return x0 + Lw * Math.min(Math.max(v, 0), 1.3) / 1.3; };
  s += T(40, ty0, '검사 값 · NG 경계 대비', 16, '#F2F5FA', 'start', 700) + T(40, ty0 + 22, ts.length ? '점 = 검사 1회 · 흰 점 = 마지막 · 붉은 점 = 경계를 넘음' : res === 'ISO' ? '검사 전에 격리되어 검사 기록이 없습니다' : '아직 검사 기록이 없습니다', 14, '#A9B4C8');
  if (ts.length) {
    var top = ty0 + 48, bot = top + 3 * 50 - 14;
    [0, 0.5, 1].forEach(function (v) { s += '<path d="M' + sx(v) + ' ' + (top - 8) + 'V' + bot + '" stroke="' + (v === 1 ? '#E0868B' : '#34425F') + '" stroke-width="' + (v === 1 ? 2 : 1) + '"' + (v === 1 ? ' stroke-dasharray="6 4"' : '') + '/>' + T(sx(v), bot + 20, v === 1 ? 'NG 경계' : v === 0 ? '0' : '경계의 50%', 14, v === 1 ? '#E0868B' : '#95A1B8', 'middle', v === 1 ? 700 : 400); });
    [['ΔV', 'dv_ratio', 'dv_mv', ' mV', 0, c.dv_ng_mv + ' mV'], ['IR', 'ir_ratio', 'ir_mohm', ' mΩ', 2, (num(c.ir_ng_uohm) / 1000).toFixed(2) + ' mΩ'], ['온도', 'temp_ratio', 'temp_c', ' °C', 1, (num(c.temp_ng_x10) / 10).toFixed(1) + ' °C']].forEach(function (k, i) {
      var yy = top + i * 50, xs = ts.map(function (r) { return sx(+r[k[1]]); }), xm = Math.max.apply(null, xs);
      s += T(x0 - 18, yy + 17, k[0], 16, '#F2F5FA', 'end', 700) + '<rect x="' + x0 + '" y="' + (yy + 2) + '" width="' + Lw + '" height="20" rx="10" fill="#26324B"/>' + T(x0 + Lw + 18, yy + 17, '경계 ' + k[5], 15, '#A9B4C8');
      ts.forEach(function (r, j) {
        var v = +r[k[1]], x = sx(v), left = ts.length > 1 && x < xm, col = v > 1 ? '#E0868B' : j === ts.length - 1 ? '#F2F5FA' : '#7D89A3';
        s += '<circle cx="' + x + '" cy="' + (yy + 12) + '" r="9" fill="' + col + '" stroke="#1A2438" stroke-width="2"/>' + T(left ? x - 14 : x + 14, yy + 18, (r.station_code === '2B-RT' ? '재검 ' : '메인 ') + (+r[k[2]]).toFixed(k[4]) + k[3], 15, '#D5DCE8', left ? 'end' : 'start', 700);
      });
    });
    var lastT = ts[ts.length - 1], why = [];
    if (num(lastT.dv_ratio) > 1) why.push('ΔV ' + lastT.dv_mv + ' mV > ' + c.dv_ng_mv + ' mV');
    if (num(lastT.ir_ratio) > 1) why.push('IR ' + (+lastT.ir_mohm).toFixed(2) + ' mΩ > ' + (num(c.ir_ng_uohm) / 1000).toFixed(2) + ' mΩ');
    if (num(lastT.temp_ratio) > 1) why.push('온도 ' + (+lastT.temp_c).toFixed(1) + ' °C > ' + (num(c.temp_ng_x10) / 10).toFixed(1) + ' °C');
    s += T(40, bot + 52, '판정 근거: ' + (why.length ? why.join(' · ') + ' → ' + rtxt(p) : '모든 값이 경계 안 → ' + rtxt(p)), 16, why.length ? '#E0868B' : '#D5DCE8', 'start', 700);
  }
  return s + '</svg>';
}
function packInfo() {
  var p = PKB[S.pack], rk = tlDetail(S.pack, 'AS/RS 보관') || '—', v = lastPart(tlDetail(S.pack, '입고 · RFID①')) || '—';
  return '<div class="pnl pinf"><div class="ph">' + ic('pack', 22, 'phi') + '<b>팩 정보</b><span class="sub">' + esc(p.pack_id) + '</span><span class="sp"></span>' + rsTag(p) + '</div><div class="kv">' +
    [['종류', p.pack_type + 'S'], ['입고 · 전압', (p.reg || '—') + ' · ' + v], ['랙 칸 · 보관 온도', rk], ['보관 시간', sec(p.storage_s)], ['지금 위치', locName(p)], ['리드타임(입고 → 끝)', sec(p.lead_s)]].map(function (r) { return '<div class="pcr"><span>' + r[0] + '</span><b>' + escU(r[1]) + '</b></div>'; }).join('') +
    (stale ? '<div class="kvn"><span class="otag">' + LASTRX + ' 기준</span></div>' : '') + '</div></div>';
}
function packEvents() {
  var tl = TLB[S.pack] || [], G2 = 'grid-template-columns:minmax(90px,.8fr) minmax(150px,1.3fr) minmax(170px,1.4fr) minmax(0,3fr)';
  return '<div class="ph">' + ic('route', 22, 'phi') + '<b>PACK ' + esc(PKB[S.pack].plc_no) + ' · 사건 기록</b><span class="sub">시간 순 · 위치를 누르면 그 구역 상세</span></div><div class="tb scr"><div class="tr hd" style="' + G2 + '"><span>시각</span><span>단계</span><span>위치</span><span>내용</span></div>' +
    tl.map(function (t) { var z = ST2Z[t.station_code]; return '<div class="tr" style="' + G2 + '"><b>' + esc(t.at) + '</b><span>' + esc(t.stage) + '</span><span>' + (z ? '<a class="lk" data-go="zone:' + z + '">' + no(ZB[z]) + esc(ZB[z].sn) + ' <em>›</em></a>' : '—') + '</span><span>' + escU(t.detail || '') + '</span></div>'; }).join('') + '</div>';
}
function renderPack() {
  var p = PKB[S.pack], n = String(p.plc_no);
  put('pr', '<div class="ph">' + ic('route', 22, 'phi') + '<b>PACK ' + esc(n) + ' · ' + esc(p.pack_type) + 'S · 지나간 길</b><span class="sub">파란 테두리 구역을 누르면 그 구역 상세</span><span class="sp"></span>' + rsTag(p) + '</div><div class="pb">' + packRoute() + '</div>');
  var xs = ACT.filter(function (x) { return x.pk === n || x.zone === 'LINE' || (bMatch(x) && new RegExp('PACK ' + n + '(\\D|$)').test(B.who || '')); });
  put('pi', (stale ? feedBox() : xs.length ? alertBox(xs[0]) : '') + packInfo());
  put('pe', packEvents()); put('pa', alarmPanel('pack', S.pack));
}

// ── 데이터 화면: 받아 오는 데이터를 주제별로(왼쪽 주제 · 오른쪽 표). 주제 그룹 색 = 카드 종류 색과 같은 뜻 ──
var THEMES = [
  { grp: '생산 흐름', id: 'pack', ic: 'pack', name: '팩', src: 'post_pack · post_result', desc: '팩마다 종류 · 판정 · 지금 위치 · 리드타임', rows: function () { return PK; },
    cols: [['팩', function (r) { return 'PACK ' + r.plc_no; }, 90, 'b'], ['팩 ID', 'pack_id', 140], ['종류', function (r) { return r.pack_type + 'S'; }, 56], ['판정', function (r) { return rtxt(r); }, 110, 'rs'], ['지금 · 마지막 위치', function (r) { return locName(r); }, 170], ['입고', 'reg', 84], ['끝', 'out_at', 84], ['입고→보관 s', 'to_storage_s', 100, 'n'], ['보관 s', 'storage_s', 70, 'n'], ['리드타임 s', 'lead_s', 90, 'n']],
    filters: [['all', '전체'], ['GOOD', 'GOOD'], ['NG', 'NG'], ['ISO', '격리'], ['RUN', '진행 중']], ff: function (r, f) { return rkey(r) === f; },
    kpis: function (rs) { return [['팩', rs.length + '팩'], ['GOOD', rs.filter(function (r) { return r.result === 'GOOD'; }).length + '팩'], ['NG', rs.filter(function (r) { return r.result === 'NG'; }).length + '팩'], ['격리', rs.filter(function (r) { return r.result === 'ISO'; }).length + '팩'], ['평균 리드타임', sec(avg(rs.map(function (r) { return r.lead_s; })))]]; },
    go: function (r) { return 'pack:' + r.pack_id; } },
  { grp: '생산 흐름', id: 'move', ic: 'route', name: '이동 기록', src: 'v_2b_pack_timeline', desc: '팩이 구역을 지날 때마다 한 줄(시간 순)', rows: function () { return TL.slice().sort(function (a, b) { return a.at < b.at ? -1 : a.at > b.at ? 1 : 0; }); },
    cols: [['시각', 'at', 84, 'b'], ['팩', function (r) { return PKB[r.pack_id] ? 'PACK ' + PKB[r.pack_id].plc_no : r.pack_id; }, 90], ['단계', 'stage', 160], ['구역', function (r) { var z = ST2Z[r.station_code]; return z ? ZB[z].name : '—'; }, 170], ['내용', 'detail', 0]],
    filters: [['all', '전체'], ['IN', '입고'], ['ASRS', 'AS/RS'], ['ISO', '격리'], ['INSP', '메인 검사'], ['RT', '재검사'], ['F2', '2층']], ff: function (r, f) { return ST2Z[r.station_code] === f; },
    kpis: function (rs) { var u = {}; rs.forEach(function (r) { u[r.pack_id] = 1; }); return [['기록', rs.length + '줄'], ['팩', Object.keys(u).length + '팩'], ['처음', rs.length ? rs[0].at : '—'], ['마지막', rs.length ? rs[rs.length - 1].at : '—']]; },
    go: function (r) { return 'pack:' + r.pack_id; } },
  { grp: '생산 흐름', id: 'store', ic: 'shelf', name: '보관', src: 'v_2b_rack (post_storage)', desc: 'AS/RS 랙에 넣고 꺼낸 기록 · 보관 온도', rows: function () { return STR; },
    cols: [['팩', function (r) { return 'PACK ' + r.plc_no; }, 90, 'b'], ['칸', 'rack_slot', 50, 'n'], ['열 · 단', function (r) { return r.rack_col + '열 ' + r.rack_row + '단'; }, 90], ['넣음', 'stored', 84], ['꺼냄', 'retrieved', 84], ['보관 s', 'dwell_s', 80, 'n'], ['보관 온도 °C', function (r) { return f1(r.storage_temp_c, 1); }, 110, 'n'], ['발열', function (r) { return r.hot ? '발열(> ' + HOT.toFixed(1) + ' °C)' : '—'; }, 150, 'hot']],
    filters: [['all', '전체'], ['hot', '발열'], ['in', '보관 중']], ff: function (r, f) { return f === 'hot' ? !!r.hot : !r.retrieved; },
    kpis: function (rs) { return [['보관 기록', rs.length + '건'], ['평균 보관', sec(avg(rs.map(function (r) { return r.dwell_s; })))], ['최고 온도', f1(mx(rs.map(function (r) { return r.storage_temp_c; })), 1) + ' °C'], ['발열', rs.filter(function (r) { return r.hot; }).length + '건'], ['기준', '> ' + HOT.toFixed(1) + ' °C']]; },
    go: function (r) { return r.pack_id ? 'pack:' + r.pack_id : ''; } },
  { grp: '품질', id: 'test', ic: 'gauge', name: '검사', src: 'v_2b_test (post_test)', desc: '메인 검사 · 재검사 측정값(ΔV · IR · 온도)과 판정', rows: function () { return TS; },
    cols: [['시각', 'at', 84, 'b'], ['팩', function (r) { return 'PACK ' + r.plc_no; }, 90], ['종류', function (r) { return r.pack_type + 'S'; }, 56], ['검사기', function (r) { return r.station_code === '2B-RT' ? '재검사' : '메인 검사'; }, 96], ['ΔV mV', 'dv_mv', 80, 'n'], ['IR mΩ', function (r) { return f1(r.ir_mohm, 2); }, 80, 'n'], ['온도 °C', function (r) { return f1(r.temp_c, 1); }, 80, 'n'], ['판정', 'verdict_name', 110, 'vd'], ['NG 경계 대비 최대', function (r) { return Math.round(100 * Math.max(num(r.dv_ratio), num(r.ir_ratio), num(r.temp_ratio))) + '%'; }, 190, 'rat']],
    filters: [['all', '전체'], ['main', '메인 검사'], ['rt', '재검사'], ['np', 'PASS 아님']], ff: function (r, f) { return f === 'main' ? r.station_code !== '2B-RT' : f === 'rt' ? r.station_code === '2B-RT' : r.verdict_name !== 'PASS'; },
    kpis: function (rs) { return [['검사', rs.length + '회'], ['PASS', rs.filter(function (r) { return r.verdict_name === 'PASS'; }).length + '회'], ['PASS 아님', rs.filter(function (r) { return r.verdict_name !== 'PASS'; }).length + '회'], ['평균 ΔV', f1(avg(rs.map(function (r) { return r.dv_mv; })), 0) + ' mV'], ['평균 온도', f1(avg(rs.map(function (r) { return r.temp_c; })), 1) + ' °C']]; },
    go: function (r) { return 'pack:' + r.pack_id; } },
  { grp: '품질', id: 'crit', ic: 'ruler', name: '판정 기준', src: 'post_criteria', desc: '팩 종류별 PASS · 재검 · NG 경계(지금 쓰는 판)', rows: function () { return CR; },
    cols: [['종류', function (r) { return r.pack_type + 'S'; }, 70, 'b'], ['ΔV PASS ≤ mV', 'dv_warn_mv', 120, 'n'], ['ΔV NG > mV', 'dv_ng_mv', 110, 'n'], ['IR PASS ≤ mΩ', function (r) { return f1(num(r.ir_warn_uohm) / 1000, 2); }, 120, 'n'], ['IR NG > mΩ', function (r) { return f1(num(r.ir_ng_uohm) / 1000, 2); }, 110, 'n'], ['온도 NG > °C', function (r) { return f1(num(r.temp_ng_x10) / 10, 1); }, 120, 'n'], ['보관 발열 > °C', function (r) { return f1(num(r.storage_hot_x10) / 10, 1); }, 130, 'n'], ['재검 횟수', 'retest_limit', 90, 'n']],
    filters: [], kpis: function (rs) { return [['기준 판', rs.length + '개'], ['온도 NG', '> ' + f1(num((rs[0] || {}).temp_ng_x10) / 10, 1) + ' °C'], ['보관 발열', '> ' + HOT.toFixed(1) + ' °C'], ['재검', '최대 ' + num((rs[0] || {}).retest_limit) + '회']]; } },
  { grp: '운영 · 알람', id: 'alarm', ic: 'bell', name: '알람', src: 'alarm (v_2b_alarm_list)', desc: '발생 · 확인 · 복귀(ISA-18.2 순서: 미확인 먼저)', rows: function () { return AL; },
    cols: [['', 'shape', 30, 'shape'], ['시각', 'at_kst', 84, 'b'], ['내용', 'text', 0], ['상태', 'state', 80], ['확인', function (r) { return isUn(r) ? '미확인' : '✓ 확인됨'; }, 110, 'ack']],
    filters: [['all', '전체'], ['un', '미확인'], ['ok', '복귀']], ff: function (r, f) { return f === 'un' ? isUn(r) : r.state === '복귀'; },
    kpis: function (rs) { return [['알람', rs.length + '건'], ['미확인', rs.filter(isUn).length + '건'], ['활성', rs.filter(function (r) { return r.state !== '복귀'; }).length + '건'], ['복귀', rs.filter(function (r) { return r.state === '복귀'; }).length + '건']]; },
    go: function (r) { var w = alarmWhere(r.text), m = /PACK (\d+)/.exec(r.text || ''), pk = m ? pkByNo(m[1]) : null; return pk ? 'pack:' + pk.pack_id : ZB[w.zone] ? 'zone:' + w.zone : ''; } },
  { grp: '운영 · 알람', id: 'event', ic: 'doc', name: '사건 일지', src: 'event_log', desc: '번역기가 보낸 원본 사건(순번 · 받은 지연 · 내용)', rows: function () { return EVR; },
    cols: [['순번', 'seq', 60, 'n'], ['시각', 'at', 84, 'b'], ['사건', 'event_type', 170, 'mono'], ['위치', 'station_code', 90], ['대상', 'entity_id', 130], ['지연 s', 'lag_s', 70, 'n'], ['내용', 'payload', 0, 'mono']],
    filters: [['all', '전체'], ['pack', '팩'], ['alarm', '알람'], ['run', '운전 · 라인']], ff: function (r, f) { var t = r.event_type || ''; return f === 'pack' ? t.indexOf('pack.') === 0 : f === 'alarm' ? t.indexOf('alarm.') === 0 : (t.indexOf('run.') === 0 || t.indexOf('line.') === 0 || t.indexOf('batch.') === 0); },
    kpis: function (rs) { var ty = {}; rs.forEach(function (r) { ty[r.event_type] = 1; }); var sq = rs.map(function (r) { return +r.seq; }), gap = sq.length ? Math.max.apply(null, sq) - sq.length : 0; return [['사건', rs.length + '건'], ['종류', Object.keys(ty).length + '가지'], ['빠진 순번', Math.max(0, gap) + '개'], ['평균 지연', f1(avg(rs.map(function (r) { return r.lag_s; })), 1) + ' s'], ['최대 지연', f1(mx(rs.map(function (r) { return r.lag_s; })), 1) + ' s']]; } },
  { grp: '운영 · 알람', id: 'coll', ic: 'signal', name: '수집 상태', src: 'collector_health', desc: '번역기가 30초마다 남기는 상태(읽기 · 밀림 · 실패)', rows: function () { return CHR; },
    cols: [['보고', 'at', 84, 'b'], ['수집기', 'collector', 160], ['읽기', 'polls', 80, 'n'], ['사건', 'events', 80, 'n'], ['잃음', 'lost', 70, 'n'], ['밀림', 'outbox_pending', 70, 'n'], ['실패', 'outbox_dead', 70, 'n'], ['일지 지연 s', 'journal_lag_s', 100, 'n']],
    filters: [], kpis: function (rs) { return [['보고', rs.length + '건'], ['마지막', rs.length ? rs[0].at : '—'], ['밀림 최대', (mx(rs.map(function (r) { return r.outbox_pending; })) || 0) + '건'], ['실패', (mx(rs.map(function (r) { return r.outbox_dead; })) || 0) + '건'], ['수신', FEEDW[N.feed_status] || '—']]; } }];
var THB = {}; THEMES.forEach(function (t) { THB[t.id] = t; });
var GK = { '생산 흐름': 'k-eq', '품질': 'k-ms', '운영 · 알람': 'k-in' };
function themeList() {
  var last = '', h = '';
  THEMES.forEach(function (t) {
    if (t.grp !== last) { h += '<div class="thg ' + GK[t.grp] + '"><i></i>' + esc(t.grp) + '</div>'; last = t.grp; }
    var on = S.theme === t.id;
    h += '<a class="thm ' + GK[t.grp] + (on ? ' on' : '') + '"' + (on ? '' : ' data-go="theme:' + t.id + '"') + '><span class="ib">' + ic(t.ic, 24) + '</span><span class="nm"><b>' + esc(t.name) + '</b><span>' + esc(t.desc) + '</span></span><span class="ct">' + t.rows().length + '</span>' + (on ? '' : '<em>›</em>') + '</a>';
  });
  return '<div class="ph">' + ic('db', 22, 'phi') + '<b>데이터 주제</b><span class="sub">운전 #' + esc(N.run_id) + ' 기준</span></div><div class="tb scr thl">' + h + '<div class="finfo">' + esc(FO.info || '') + '</div></div>';
}
function cellv(r, c) { var v = typeof c[1] === 'function' ? c[1](r) : r[c[1]]; return v == null || v === '' ? '—' : v; }
function themeView() {
  var t = THB[S.theme], all = t.rows(), df = S.df || 'all', gk = GK[t.grp];
  var rs = df === 'all' || !t.ff ? all : all.filter(function (r) { return t.ff(r, df); });
  var chips = (t.filters || []).map(function (f) { var n = f[0] === 'all' ? all.length : all.filter(function (r) { return t.ff(r, f[0]); }).length; return '<a class="fc' + (df === f[0] ? ' on' : '') + '" data-df="' + f[0] + '">' + esc(f[1]) + ' <b>' + n + '</b></a>'; }).join('');
  var cols = t.cols.concat(t.go ? [['', function () { return ''; }, 0, 'go']] : []);
  var gridc = 'grid-template-columns:' + cols.map(function (c) { var w = Math.round((c[2] || 0) * 1.2); return c[3] === 'go' ? '20px' : w ? 'minmax(' + Math.round(w * 0.85) + 'px,' + w + 'fr)' : 'minmax(220px,420fr)'; }).join(' ');
  var hd = '<div class="tr hd" style="' + gridc + '">' + cols.map(function (c) { return '<span' + (c[3] === 'n' ? ' class="n"' : '') + '>' + esc(c[0]) + '</span>'; }).join('') + '</div>';
  var body = rs.map(function (r) {
    var g = t.go ? t.go(r) : '';
    return '<div class="tr' + (g ? ' rw' : '') + '"' + (g ? ' data-go="' + esc(g) + '"' : '') + ' style="' + gridc + '">' + cols.map(function (c) {
      var k = c[3] || '';
      if (k === 'go') return g ? '<em class="go">›</em>' : '<span></span>';
      var v = cellv(r, c);
      if (k === 'n') return '<span class="n">' + esc(v) + '</span>';
      if (k === 'mono') return '<span class="mono" title="' + esc(v) + '">' + esc(v) + '</span>';
      if (k === 'rs') return rsTag(r);
      if (k === 'vd') return '<span class="rs ' + (v === 'PASS' ? 'GOOD' : /^NG/.test(v) ? 'NG' : 'PLAIN') + '">' + esc(v) + '</span>';
      if (k === 'hot') return '<span class="' + (r.hot ? 'hotv' : 'dim') + '">' + esc(v) + '</span>';
      if (k === 'rat') { var pc = parseInt(v, 10); return '<span class="rat"><i><i style="width:' + Math.min(100, pc / 1.3).toFixed(0) + '%" class="' + (pc > 100 ? 'ov' : '') + '"></i></i><b>' + esc(v) + '</b></span>'; }
      if (k === 'shape') { var x = ALX.filter(function (a) { return a.a === r; })[0]; return '<span class="sh ' + (r.state === '복귀' ? 'past' : x ? x.lv : 'warn') + '">' + esc(v) + '</span>'; }
      if (k === 'ack') { var xa = ALX.filter(function (a) { return a.a === r; })[0]; return '<span class="ck' + (isUn(r) ? ' u ' + (xa ? xa.lv : 'bad') : '') + '">' + esc(v) + '</span>'; }
      if (k === 'b') return '<b>' + esc(v) + '</b>';
      return '<span title="' + esc(v) + '">' + escU(v) + '</span>';
    }).join('') + '</div>';
  }).join('');
  var kp = t.kpis(rs);
  return '<div class="ph"><span class="ib ' + gk + '">' + ic(t.ic, 22) + '</span><b>' + esc(t.name) + '</b><span class="sub">' + esc(t.desc) + '</span><span class="sp"></span><span class="src">' + esc(t.src) + '</span></div>' +
    '<div class="dk ' + gk + '" style="grid-template-columns:repeat(' + kp.length + ',minmax(0,1fr))">' + kp.map(function (k) { return '<div><span>' + esc(k[0]) + '</span><b>' + esc(k[1]) + '</b></div>'; }).join('') + '</div>' +
    (chips ? '<div class="fbar"><div class="fcs">' + chips + '</div><span class="cnt">' + rs.length + '줄' + (t.go ? ' · 줄을 누르면 관련 ' + (t.id === 'alarm' ? '구역 · 팩' : '팩') + ' 화면' : '') + '</span></div>' : '') +
    '<div class="tb scr">' + hd + (body || '<div class="empty">해당 데이터 없음</div>') + '</div>';
}
function renderData() { put('tl', themeList()); put('tv', themeView()); }

// ── 그리기: 틀(위 막대 · 화면 칸)은 남기고 바뀐 칸만 다시 씀 ──
function host() { return el.closest('section') || el.parentElement; }
function fit() {
  var h = host(), fb = el.querySelector('.tw-fit'), pg = el.querySelector('.tw'); if (!h || !fb || !pg) return;
  var w = h.clientWidth, hh = h.clientHeight; if (!w || !hh) return;
  var s = Math.min(w / 1920, hh / 1080); pg.style.transform = 'scale(' + s + ')'; fb.style.width = Math.floor(1920 * s) + 'px'; fb.style.height = Math.floor(1080 * s) + 'px';
}
function frame() {
  if (el._tw && el.contains(el._tw)) return;
  el.innerHTML = '<div class="tw-fit"><div class="tw" style="view-transition-name:tw3"><div class="tbar"><div class="brand"><span class="logo">2B</span><span>후공정 디지털 트윈</span></div>' +
    '<nav class="tnav" data-s="nav"></nav><div class="crumb" data-s="crumb"></div><div class="tsp"></div><div class="tzs" data-s="zs"></div><div class="tauth" data-s="auth"></div><div class="tpill" data-s="pill"></div><div class="tst" data-s="st"></div><div class="trun" data-s="run"></div></div><div class="pg"></div></div></div>';
  el._tw = el.querySelector('.tw'); el._pgEl = el.querySelector('.pg'); el._pg = '';
}
function skel(p) {
  if (p === 'imm') return '<div class="imm"><div class="world"><div class="stage"></div>' + hitSvg() + '<div class="ov" data-s="ov"></div></div><div data-s="band"></div><div data-s="kpi"></div><div data-s="al"></div><div data-s="inc"></div><div data-s="lg"></div></div>';
  if (p === 'zone') return '<div class="zband" data-s="zband"></div><div class="grid gz"><div class="pnl zsc"><div class="ph" data-s="zh"></div><div class="pb"><div data-s="zimg"></div><div class="zov" data-s="zov"></div></div></div>' +
    '<div class="col"><div data-s="zbox"></div><div class="pnl fl" data-s="zal"></div><div class="pnl zx" data-s="zx"></div><div class="pnl fl" data-s="zrec"></div></div><div class="pnl" data-s="zt"></div></div>';
  if (p === 'pack') return '<div class="grid gp"><div class="pnl" data-s="pr"></div><div class="col" data-s="pi"></div><div class="pnl" data-s="pe"></div><div class="pnl" data-s="pa"></div></div>';
  if (p === 'ctl') return '<div class="grid gc"><div class="pnl cmap"><div class="ph" data-s="cmh"></div><div class="pb" data-s="cmap"></div></div>' +
    '<div class="pnl calm" data-s="calm"></div><div class="pnl clog" data-s="clog"></div>' +
    '<div class="col cside"><div class="pnl cauth"><div data-s="cah"></div><div class="cab"><div data-s="cam"></div><div data-s="caf"></div></div></div><div class="pnl cline"><div class="ph" data-s="clh"></div><div class="cfb"><div data-s="clb"></div><div class="cbts" data-s="clbt"></div></div></div><div class="pnl fl" data-s="ceq"></div></div></div>' +
    '<div data-s="csheet"></div><div data-s="ctoast"></div>';
  return '<div class="grid gd"><div class="pnl" data-s="tl"></div><div class="pnl" data-s="tv"></div></div>';
}
function put(name, html) {   // 같은 내용이면 손대지 않음(애니메이션 · 스크롤 유지), 바뀌면 그 칸만
  var n = el._tw.querySelector('[data-s="' + name + '"]'); if (!n || n._h === html) return;
  var sc = []; n.querySelectorAll('.scr').forEach(function (t) { sc.push(t.scrollTop); });
  n.innerHTML = html; n._h = html;
  n.querySelectorAll('.scr').forEach(function (t, i) { if (sc[i]) t.scrollTop = sc[i]; });
}
function hints() {   // 넘치는 표 · 목록: 아래에 '▾ n줄 더' (키오스크는 스크롤 막대가 잘 안 보여서)
  el.querySelectorAll('.scr').forEach(function (t) {
    var p = t.parentNode; if (!p) return;
    var m = null; for (var i = 0; i < p.children.length; i++) if (p.children[i].classList.contains('mh')) m = p.children[i];
    var more = t.scrollHeight - t.clientHeight - t.scrollTop;
    if (more > 8) {
      if (!m) { m = document.createElement('div'); m.className = 'mh'; p.insertBefore(m, t.nextSibling); }
      var r = t.classList.contains('tb') ? t.querySelector('.tr:not(.hd), .ar, .thm, .rr') : null, txt = r ? '▾ 아래로 ' + Math.max(1, Math.round(more / (r.offsetHeight || 44))) + '줄 더' : '▾ 아래로 더 있음';
      if (m.textContent !== txt) m.innerHTML = '<span>' + txt + '</span>';
    } else if (m) p.removeChild(m);
  });
}
function render() {
  var d = el.dataset;
  S = { zone: d.zone || '', pack: d.pack || '', view: d.view || '', theme: d.theme || 'pack', df: d.df || 'all', af: d.af || '', pf: d.pf || 'all', open: d.open || '', aopen: d.aopen || '', izone: d.izone || '', asel: d.asel || '', iforce: d.iforce || '' };
  if (S.zone && !ZB[S.zone]) S.zone = '';
  if (S.pack && !PKB[S.pack]) S.pack = '';
  if (S.izone && !ZB[S.izone]) S.izone = '';
  if (!THB[S.theme]) S.theme = 'pack';
  frame();
  PAGE = S.view === 'ctl' ? 'ctl' : S.view === 'data' ? 'data' : S.pack ? 'pack' : S.zone ? 'zone' : 'imm';
  el._twAkey = AKEY; el._twPage = PAGE;
  var cls = 'tw p-' + PAGE + (stale ? ' stale' : '');
  if (el._tw.className !== cls) el._tw.className = cls;
  if (el._pg !== PAGE) { el._pgEl.innerHTML = skel(PAGE); el._pg = PAGE; }
  put('nav', tNav()); put('crumb', tCrumb()); put('zs', tZs()); put('auth', tAuth()); put('pill', tPill()); put('st', tSt()); put('run', tRun());
  var rn = el._tw.querySelector('.trun'); if (rn && rn.title !== (FO.info || '')) rn.title = FO.info || '';
  if (PAGE === 'imm') renderImm(); else if (PAGE === 'zone') renderZone(); else if (PAGE === 'pack') renderPack(); else if (PAGE === 'ctl') renderCtl(); else renderData();
  if (el._restore) { var r = el._restore; el._restore = null; el._pgEl.querySelectorAll('.scr').forEach(function (t, i) { if (r[i]) t.scrollTop = r[i]; }); }
  hints(); fit();
}
el._twRender = render; el._twHints = hints; el._twGo = go; el._twBack = back; el._twSync = syncFromUrl; el._twCt = ctAction; el._twCtKey = ctKeyDown;
el._twNav = function () {   // 화면이 바뀌는 이동만: 짧은 확대 + 서서히(View Transition, 없으면 0.25초 페이드)
  if (document.startViewTransition && !el._vtOn) {
    el._vtOn = 1;
    var drawn = false, draw = function () { if (drawn) return; drawn = true; el._twRender(); }, done = function () { el._vtOn = 0; };
    try {
      var t = document.startViewTransition(draw); t.finished.then(done, done);
      setTimeout(function () { if (!drawn) { try { t.skipTransition(); } catch (e) { } draw(); done(); } }, 300);   // 화면이 안 그려지는 상태(백그라운드 등)에서도 이동은 꼭 되게
      return;
    } catch (e) { done(); }
  }
  el._twRender(); var pg = el._pgEl; if (pg) { pg.classList.remove('enter'); void pg.offsetWidth; pg.classList.add('enter'); }
};
if (!el._twBound) {
  el._twBound = true;
  el.addEventListener('click', function (ev) {
    var a = ev.target.closest('[data-go],[data-pf],[data-af],[data-df],[data-open],[data-aopen]'); if (!a || !el.contains(a)) return;
    var d = el.dataset, g = a.getAttribute('data-go');
    if (g) {
      if (g === 'home') { el._twGo('', ''); return el._twNav(); }
      if (g === 'back') { el._twBack(); return el._twNav(); }
      if (g.indexOf('zone:') === 0) { el._twGo(g.slice(5), ''); return el._twNav(); }
      if (g.indexOf('pack:') === 0) { if (!g.slice(5)) return; el._twGo('', g.slice(5)); return el._twNav(); }
      if (g === 'view:data') { el._twGo('', '', 'data', d.theme || 'pack'); return el._twNav(); }
      if (g === 'view:ctl') { el._twGo(el._twPage === 'zone' ? d.zone : '', '', 'ctl'); return el._twNav(); }   // (12-07) 조작 — 구역 상세에서 오면 그 구역을 고른 채로
      if (g.indexOf('ctlz:') === 0) { el._twGo(g.slice(5), '', 'ctl'); return el._twNav(); }
      if (g.indexOf('ct:') === 0) { if (el._twCt) el._twCt(g.slice(3), a); return; }
      if (g.indexOf('theme:') === 0) { el._twGo('', '', 'data', g.slice(6)); return el._twNav(); }
      if (g === 'alarm' || g.indexOf('asel:') === 0) {   // 알람 알약 · 알람 줄: 어느 화면에서든 첫 화면 사건 패널로
        var away = el._twPage !== 'imm'; if (away) el._twGo('', '');
        d.iforce = '1'; d.iclosed = ''; d.izone = ''; d.asel = g === 'alarm' ? '' : g.slice(5);
        return away ? el._twNav() : el._twRender();
      }
      if (g.indexOf('izone:') === 0) { d.izone = g.slice(6); d.asel = ''; return el._twRender(); }   // 첫 화면 안에서 사건 패널만 바꿈(주소 그대로)
      if (g === 'iclose') { d.izone = ''; d.asel = ''; d.iforce = ''; d.iclosed = el._twAkey || ''; return el._twRender(); }
      if (g.indexOf('link:') === 0) { try { (el._twG || {}).locationService.push(g.slice(5) + '?var-run_id=' + encodeURIComponent(el._twRun || '')); } catch (e) { } return; }
      return;
    }
    if (a.dataset.pf) { d.pf = a.dataset.pf; d.open = ''; }
    else if (a.dataset.df) d.df = a.dataset.df;
    else if (a.dataset.af) { d.af = a.dataset.af; d.aopen = ''; }
    else if (a.dataset.open) d.open = d.open === a.dataset.open ? '' : a.dataset.open;
    else if (a.dataset.aopen) d.aopen = d.aopen === a.dataset.aopen ? '' : a.dataset.aopen;
    el._twRender();
  });
  function hov(ev, on) {   // 마우스를 올린 구역: 흰 윤곽(다시 그리지 않고 그림 하나만 켬)
    var t = ev.target.closest('[data-hz],.lbl[data-go]'); if (!t || !el.contains(t)) return;
    var z = t.getAttribute('data-hz') || (t.getAttribute('data-go') || '').replace('izone:', ''), im = el.querySelector('img[data-hv="' + z + '"]');
    if (im) im.classList.toggle('hov', on);
  }
  el.addEventListener('mouseover', function (ev) { hov(ev, true); });
  el.addEventListener('mouseout', function (ev) { hov(ev, false); });
  el.addEventListener('scroll', function (ev) { var t = ev.target; if (t && t.classList && t.classList.contains('scr') && el._twHints) el._twHints(); }, true);
  el.addEventListener('keydown', function (ev) { if (el._twCtKey) el._twCtKey(ev); });   // (12-07) PIN 칸 Enter = 로그인
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && document.body.contains(el) && el._twCtKey) el._twCtKey(ev); });   // Esc = 실행 확인 취소
}
el._twG = G; el._twRun = getVar('run_id');
if (!el._twPop) {   // 브라우저 뒤로 · 앞으로: 주소가 바뀌면 바로(새 데이터를 기다리지 않음)
  el._twPop = true;
  window.addEventListener('popstate', function () { setTimeout(function () { if (!document.body.contains(el)) return; if (el._twSync()) el._twNav(); }, 60); });
}
render();
var ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(fit) : null; if (ro && host()) ro.observe(host());
return function () { if (ro) ro.disconnect(); };
