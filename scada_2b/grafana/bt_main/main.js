// 2B 메인 — Business Text 판 (afterRender 코드). 최종 시안(fio_shots/scada_style_1130/최종시안_원본.html)을 그대로 옮기고
// 시안의 고정 값 대신 DB 뷰 값을 씀. 쿼리 refId: N 요약 · B 상태 띠 · L 라인 · R 랙 · T 검사 · A 알람 · F 꼬리말.
// 고치는 곳: 모양은 이 파일, 숫자 · 문구는 schema/12_2b_views.sql, 쿼리는 build_main_bt.py. 만든 뒤 build_main_bt.py 실행.
var el = context.element;
var SER = (context.panelData && context.panelData.series) || [];
function rows(ref) {
  var f = null;
  for (var i = 0; i < SER.length; i++) if (SER[i].refId === ref) { f = SER[i]; break; }
  if (!f || !f.fields || !f.fields.length) return [];
  var n = f.length != null ? f.length : f.fields[0].values.length, out = [];
  for (var r = 0; r < n; r++) {
    var o = {};
    f.fields.forEach(function (fd) { o[fd.name] = fd.values.get ? fd.values.get(r) : fd.values[r]; });
    out.push(o);
  }
  return out;
}
var N = rows('N')[0] || {}, B = rows('B')[0] || {}, Lr = rows('L')[0] || {}, RK = rows('R'), TS = rows('T'), AL = rows('A'), FO = rows('F')[0] || {};
if (!rows('N').length) { el.innerHTML = '<div class="bt-empty">운전을 고르세요 — 이 운전의 기록이 아직 없습니다</div>'; return; }

var RED = '#C62F2E', AMB = '#EF9F27', T1 = '#eef0f4', T2 = '#aab0ba', T3 = '#8f96a3', LN = '#4a515c', DOT_NG = '#c98b8b', DOT_ISO = '#c9a25a';
var TARGET = 85, kind = B.kind || 'OK', stale = kind === 'FEED';
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
function num(v) { return v == null || v === '' ? 0 : +v; }
function ago(s) {
  if (s == null) return '—'; s = Math.max(0, Math.round(+s));
  if (s < 120) return s + '초 전'; if (s < 7200) return Math.round(s / 60) + '분 전'; return Math.round(s / 3600) + '시간 전';
}
var FEEDW = { RUNNING: '정상', IDLE: '정상', OFF: '꺼짐', STALE: '끊김', JOURNAL_STALE: '기록기 멈춤', FAILED: '전송 실패', BACKLOG: '밀림', NO_COLLECTOR: '없음' };
function chip(v) { return v ? String(v).replace(/^●\s*/, '') : ''; }

// ── DB 값 → 시안의 D ──
var rackD = {}, occD = {};
RK.forEach(function (r) {
  var st = num(r.st), t = r.txt == null ? '' : String(r.txt);
  if (st === 3) occD[r.slot] = t.replace(/,/g, '·');
  else if (st >= 1) rackD[r.slot] = [/°$/.test(t) ? t + 'C' : t, st === 2 ? 1 : 0];
});
var dv = [], ir = [], tp = [], nMain = 0, nRt = 0;
TS.forEach(function (t) {
  if (t.dv_ratio != null) dv.push(+t.dv_ratio); if (t.ir_ratio != null) ir.push(+t.ir_ratio); if (t.temp_ratio != null) tp.push(+t.temp_ratio);
  if (t.station_code === '2B-RT') nRt++; else nMain++;
});
var rtN = num(N.retested);
var D = {
  line: N.line_label || '—', feed: (FEEDW[N.feed_status] || '—') + ' · ' + ago(N.feed_age),
  packs: '투입 ' + num(N.packs_in) + ' · 진행 ' + num(N.in_process),
  done: num(N.done), inp: num(N.packs_in), good: num(N.good), ng: num(N.ng), iso: num(N.iso),
  yld: N.yield_pct == null ? null : +N.yield_pct, rt: rtN ? rtN + ' · 회복 ' + num(N.retest_recovered) : '0',
  dwell: N.avg_dwell_s == null ? '—' : Math.round(+N.avg_dwell_s) + '초', dwellEst: !!N.dwell_est,
  cnt: { IN: Lr.c_in, ASA: Lr.c_asa, RACK: Lr.c_rack, ASB: Lr.c_asb, ISO: Lr.c_iso, INSP: Lr.c_insp, RT: Lr.c_rt, E1: Lr.c_e1, SORT: Lr.c_sort, PAL: Lr.c_pal, NG: Lr.c_ng },
  hl: { IN: Lr.hl_in, ASA: Lr.hl_asa, RACK: Lr.hl_rack, ASB: Lr.hl_asb, ISO: Lr.hl_iso, INSP: Lr.hl_insp, RT: Lr.hl_rt, SORT: Lr.hl_sort },
  chips: { IN: chip(Lr.now_in), RACK: chip(Lr.now_rack), INSP: chip(Lr.now_insp), RT: chip(Lr.now_rt), SORT: chip(Lr.now_sort), ISO: chip(Lr.now_iso) },
  estop: num(Lr.dim_line) === 1 && !stale,
  rack: rackD, occ: occD, tests: { dv: dv, ir: ir, tp: tp }, tsub: nMain || nRt ? '메인 ' + nMain + (nRt ? ' + 재검 ' + nRt : '') : '검사 없음'
};
var anyHl = Object.keys(D.hl).some(function (k) { return num(D.hl[k]) === 1; });

function svg(w, h, b) { return '<svg width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '" xmlns="http://www.w3.org/2000/svg" font-family="Malgun Gothic">' + b + '</svg>'; }
function tx(x, y, s, sz, c, a, w) { return '<text x="' + x + '" y="' + y + '" font-size="' + sz + '" fill="' + c + '" text-anchor="' + (a || 'middle') + '" font-weight="' + (w || 400) + '">' + esc(s) + '</text>'; }

// ── 머리줄 64 ──
function header() {
  function it(l, v) { return '<div style="text-align:right"><div style="font-size:16px;color:#c9d3f0;line-height:1.2">' + l + '</div><div class="b" style="font-size:24px;line-height:1.2">' + esc(v) + '</div></div>'; }
  return '<div style="height:64px;box-sizing:border-box;display:flex;align-items:center;justify-content:space-between;padding:0 24px;border-radius:16px;background:#1E2A4F;margin-bottom:12px">' +
    '<div><span class="b" style="font-size:32px">Cellect 2B</span><span style="font-size:24px;color:#c9d3f0"> · 후공정 라인</span></div>' +
    '<div class="row" style="gap:48px">' + it('라인', D.line) + it('수신', D.feed) + it('팩', D.packs) + '</div></div>';
}
// ── 상태 띠 116 고정: OK 이상 없음 · ALARM 빨강 · FEED 빗금 ──
function band() {
  if (kind !== 'ALARM' && kind !== 'FEED')
    return '<div class="card" style="height:116px;display:flex;align-items:center;gap:20px;margin-bottom:12px"><span style="width:16px;height:16px;border-radius:50%;background:#7d838e"></span>' +
      '<span class="b" style="font-size:32px">' + esc(B.what || '이상 없음') + '</span><span style="font-size:20px;color:' + T2 + ';margin-left:8px">' + esc(B.who || '') + '</span></div>';
  var bg = stale ? 'repeating-linear-gradient(135deg,#2b3038 0 14px,#23272e 14px 28px)' : RED, locC = stale ? '#23272e' : RED;
  var steps = [B.step1, B.step2, B.step3].filter(function (s) { return s; });
  var st = steps.map(function (t, i) {
    return '<div style="display:flex;align-items:center;gap:10px;border:2px solid #fff;border-radius:12px;padding:6px 14px 6px 8px;font-size:24px;font-weight:700;color:#fff;white-space:nowrap">' +
      '<span style="width:30px;height:30px;border-radius:50%;background:#fff;color:' + locC + ';font-size:16px;display:flex;align-items:center;justify-content:center;flex:none">' + (i + 1) + '</span>' + esc(t) + '</div>';
  }).join('<span style="color:#fff;font-size:24px">›</span>');
  var meta = [B.note, B.meta].filter(function (s) { return s; }).join(' · ');
  return '<div style="height:116px;box-sizing:border-box;display:flex;align-items:center;gap:24px;padding:0 24px;margin-bottom:12px;border-radius:16px;background:' + bg + '">' +
    '<div class="b" style="font-size:32px;color:' + locC + ';background:#fff;border-radius:12px;padding:10px 20px;white-space:nowrap">' + esc(B.loc || '') + '</div>' +
    '<div style="min-width:420px"><div class="b" style="font-size:32px;line-height:1.25;color:#fff">' + esc(B.what || '') + '</div><div class="b" style="font-size:24px;line-height:1.3;color:#fff">' + esc(B.who || '') + '</div></div>' +
    '<div style="margin-left:auto;display:flex;flex-direction:column;align-items:flex-end;gap:8px">' +
    (st ? '<div style="display:flex;align-items:center;gap:10px"><span class="b" style="font-size:20px;color:#fff;margin-right:4px">할 일</span>' + st + '</div>' : '') +
    '<div style="font-size:16px;color:#fff">' + esc(meta) + '</div></div></div>';
}
// ── 수율 · 결과 ──
function donut() {
  var r = 82, sw = 22, c = 2 * Math.PI * r, v = D.yld == null ? 0 : D.yld, col = D.yld == null ? T3 : v < TARGET ? AMB : '#cfd3da', cx = r + sw, W = 2 * (r + sw);
  return svg(W, W, '<circle cx="' + cx + '" cy="' + cx + '" r="' + r + '" fill="none" stroke="#333a44" stroke-width="' + sw + '"/>' +
    '<circle cx="' + cx + '" cy="' + cx + '" r="' + r + '" fill="none" stroke="' + col + '" stroke-width="' + sw + '" stroke-dasharray="' + (c * v / 100) + ' ' + c + '" transform="rotate(-90 ' + cx + ' ' + cx + ')"/>' +
    '<path d="M' + cx + ' 0V' + (sw * 2) + '" stroke="#fff" stroke-width="4" transform="rotate(' + (360 * TARGET / 100) + ' ' + cx + ' ' + cx + ')"/>' +
    tx(cx, cx + 8, D.yld == null ? '—' : (v >= 100 ? '100' : v.toFixed(1)) + '%', 44, col, 'middle', 700) + tx(cx, cx + 38, '수율', 20, T2));
}
function kpi() {
  var low = D.yld != null && D.yld < TARGET, gap = D.yld == null ? '' : (D.yld - TARGET).toFixed(1).replace('-', '−');
  var gtxt = D.yld == null ? '목표 85%' : low ? '목표 85% · ' + gap + '%p' : '목표 85% 달성';
  var tiles = [['GOOD', D.good, '#cfd3da'], ['NG', D.ng, DOT_NG], ['발열 격리', D.iso, DOT_ISO]].map(function (k) {
    return '<div style="flex:1;background:#1f232a;border-radius:12px;padding:14px 24px;box-sizing:border-box;height:124px">' +
      '<div style="display:flex;align-items:center;gap:10px;font-size:20px;font-weight:700;line-height:1"><span style="width:12px;height:12px;border-radius:50%;background:' + k[2] + '"></span>' + k[0] + '</div>' +
      '<div style="display:flex;align-items:baseline;gap:8px;margin-top:6px"><span class="b" style="font-size:76px;line-height:1">' + k[1] + '</span><span style="font-size:20px;color:' + T2 + '">팩</span></div></div>';
  }).join('');
  var subs = [['완료 / 투입', D.done + ' / ' + D.inp], ['재검사', D.rt], [D.dwellEst ? '평균 보관 (근사)' : '평균 보관', D.dwell]].map(function (k) {
    return '<div style="flex:1;display:flex;align-items:baseline;justify-content:space-between;background:#1b1e24;border-radius:12px;padding:10px 24px;height:60px;box-sizing:border-box">' +
      '<span style="font-size:20px;color:' + T2 + ';font-weight:700">' + k[0] + '</span><span class="b" style="font-size:32px;line-height:1">' + esc(k[1]) + '</span></div>';
  }).join('');
  return '<div class="card" style="height:236px;display:flex;align-items:center;gap:32px;margin-bottom:12px;' + (stale ? 'opacity:.5' : '') + '">' +
    '<div style="display:flex;flex-direction:column;align-items:center;gap:4px">' + donut() + '<div style="font-size:16px;color:' + (low ? AMB : T2) + '" class="b">' + gtxt + '</div></div>' +
    '<div style="flex:1;display:flex;flex-direction:column;gap:12px"><div class="row">' + tiles + '</div><div class="row">' + subs + '</div></div></div>';
}
// ── 라인 그림: 같은 간격 · 같은 크기 · 방향 화살표 ──
function lineplan() {
  var W = 1822, H = 240, bw = 150, bh = 84, step = (W - 48 - bw) / 7, cx = function (i) { return 24 + bw / 2 + i * step; }, y1 = 78, y2 = 190, s = '';
  var cols = ['IN', 'ASA', 'RACK', 'ASB', 'INSP', 'E1', 'SORT'], nm = { IN: '입고', ASA: '크레인 A', RACK: '랙 보관', ASB: '크레인 B', INSP: '메인 검사', E1: '엘리베이터', SORT: '2층 분류' };
  var fx = (cx(5) + cx(6)) / 2, ox = cx(7);
  s += '<defs><marker id="bt-ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10Z" fill="' + LN + '"/></marker></defs>';
  s += '<rect x="0" y="0" width="' + W + '" height="' + H + '" rx="12" fill="#15181d"/><rect x="' + fx + '" y="0" width="' + (W - fx) + '" height="' + H + '" fill="#1a1d23"/><path d="M' + fx + ' 0V' + H + '" stroke="#2a2f37" stroke-width="2"/>';
  s += tx(16, H - 14, '1층', 20, '#7d838e', 'start', 700) + tx(fx + 16, H - 14, '2층', 20, '#7d838e', 'start', 700);
  var g = '';
  function L(d) { g += '<path d="' + d + '" stroke="' + LN + '" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round" marker-end="url(#bt-ar)"/>'; }
  for (var i = 0; i < 6; i++) L('M' + (cx(i) + bw / 2 + 4) + ' ' + y1 + 'H' + (cx(i + 1) - bw / 2 - 8));
  L('M' + cx(3) + ' ' + (y1 + bh / 2 + 4) + 'V' + (y2 - bh / 2 - 8)); L('M' + cx(4) + ' ' + (y1 + bh / 2 + 4) + 'V' + (y2 - bh / 2 - 8));
  L('M' + (cx(4) + bw / 2 + 4) + ' ' + y2 + 'H' + (cx(5) - 16) + 'Q' + cx(5) + ' ' + y2 + ' ' + cx(5) + ' ' + (y2 - 16) + 'V' + (y1 + bh / 2 + 8));
  var sx = (cx(6) + ox) / 2, gy = 62, ny = 184;
  g += '<path d="M' + (cx(6) + bw / 2 + 4) + ' ' + y1 + 'H' + sx + '" stroke="' + LN + '" stroke-width="6" stroke-linecap="round"/>';
  L('M' + sx + ' ' + y1 + 'V' + (gy + 0.01) + 'H' + (ox - bw / 2 - 8)); L('M' + sx + ' ' + y1 + 'V' + ny + 'H' + (ox - bw / 2 - 8));
  function box(x, y, name, n, hl) {
    var f = hl ? RED : '#20242b', bd = hl ? RED : '#3a404a', nc = hl ? '#fff' : T1, lc = hl ? '#fff' : '#c3c8d1';
    return '<rect x="' + (x - bw / 2) + '" y="' + (y - bh / 2) + '" width="' + bw + '" height="' + bh + '" rx="16" fill="' + f + '" stroke="' + bd + '" stroke-width="2"/>' +
      tx(x, y - 12, name, 20, lc, 'middle', 700) + tx(x, y + 30, n == null ? '0' : n, 40, nc, 'middle', 700);
  }
  cols.forEach(function (k, i) { g += box(cx(i), y1, nm[k], D.cnt[k], num(D.hl[k]) === 1); });
  g += box(cx(3), y2, '발열 격리', D.cnt.ISO, num(D.hl.ISO) === 1) + box(cx(4), y2, '재검사', D.cnt.RT, num(D.hl.RT) === 1);
  g += box(ox, gy, 'GOOD 출하', D.cnt.PAL) + box(ox, ny, 'NG 배출', D.cnt.NG);
  s += '<g opacity="' + (D.estop || stale ? .45 : 1) + '">' + g + '</g>';
  // 흰 칩 = 지금 있는 팩 (윗줄은 상자 위, 아랫줄은 상자 오른쪽)
  var pos = { IN: [cx(0), y1, 0], RACK: [cx(2), y1, 0], INSP: [cx(4), y1, 0], SORT: [cx(6), y1, 0], ISO: [cx(3), y2, 1], RT: [cx(4), y2, 1] };
  for (var k in D.chips) {
    if (!D.chips[k] || !pos[k]) continue;
    var p = pos[k], t = '● ' + D.chips[k], w = 22 + t.length * 11;
    if (p[2]) s += '<rect x="' + (p[0] + bw / 2 + 10) + '" y="' + (p[1] - 14) + '" width="' + w + '" height="28" rx="14" fill="#eef0f4"/>' + tx(p[0] + bw / 2 + 10 + w / 2, p[1] + 6, t, 16, '#0f1115', 'middle', 700);
    else s += '<rect x="' + (p[0] - w / 2) + '" y="' + (p[1] - bh / 2 - 33) + '" width="' + w + '" height="28" rx="14" fill="#eef0f4"/>' + tx(p[0], p[1] - bh / 2 - 13, t, 16, '#0f1115', 'middle', 700);
  }
  if (D.estop) s += '<rect x="' + (cx(1) - 10) + '" y="' + (y2 - 22) + '" width="300" height="44" rx="22" fill="#2a2f37"/>' + tx(cx(1) + 140, y2 + 7, '라인 전체 정지 중', 20, T1, 'middle', 700);
  return svg(W, H, s);
}
// ── 아래 줄: 랙 7 · 판정 9 · 알람 8 ──
function rack() {
  var cw = 70, ch = 28, g = 8, mid = 16, s = '', X = function (c) { return c * (cw + g) + (c >= 3 ? mid : 0); };
  for (var r = 0; r < 4; r++) for (var c = 0; c < 6; c++) {
    var sl = (3 - r) * 6 + c + 1, x = X(c), y = r * (ch + g), R = D.rack[sl], O = D.occ[sl], f = 'none', st = '#2f343d', lb = '';
    if (R) { st = R[1] ? DOT_ISO : '#5b616c'; lb = tx(x + cw / 2, y + ch / 2 + 6, R[0], 16, R[1] ? DOT_ISO : T1, 'middle', 700); }
    if (O) { f = '#2f343d'; st = '#eef0f4'; lb = tx(x + cw / 2, y + ch / 2 + (O.length > 5 ? 5 : 6), O, O.length > 5 ? 13 : 16, T1, 'middle', 700); }  // 한 칸에 팩 둘(103·104)이면 글자 줄임
    s += '<rect x="' + x + '" y="' + y + '" width="' + cw + '" height="' + ch + '" rx="8" fill="' + f + '" stroke="' + st + '" stroke-width="2"/>' + lb;
  }
  var W = X(5) + cw, H = 4 * (ch + g) - g;
  return svg(W, H + 26, s + tx(X(1) + cw / 2, H + 21, '4S', 16, T2) + tx(X(4) + cw / 2, H + 21, '6S', 16, T2));
}
function dots() {
  var W = 640, x0 = 64, L = W - x0 - 40, sc = function (v) { return x0 + L * Math.min(v, 1.2) / 1.2; }, s = '';
  var rws = [['ΔV', D.tests.dv], ['IR', D.tests.ir], ['온도', D.tests.tp]];
  [0, 0.5, 1.0].forEach(function (t) { s += '<path d="M' + sc(t) + ' 4V138" stroke="' + (t == 1 ? DOT_NG : '#2f343d') + '" stroke-width="' + (t == 1 ? 2 : 1) + '"/>' + tx(sc(t), 154, t == 1 ? '1.0 NG 경계' : t.toFixed(1), 16, t == 1 ? DOT_NG : T3); });
  rws.forEach(function (r, i) {
    var y = 12 + i * 44, placed = [];
    s += tx(x0 - 14, y + 18, r[0], 20, T1, 'end', 700) + '<rect x="' + x0 + '" y="' + y + '" width="' + L + '" height="28" rx="14" fill="#22262d" opacity=".9"/>';
    r[1].slice().sort(function (a, b) { return a - b; }).forEach(function (v) {
      var x = sc(v), k = placed.filter(function (p) { return Math.abs(p - x) < 16; }).length; placed.push(x);
      var dy = k == 0 ? 0 : (k % 2 ? -8 : 8);
      s += '<circle cx="' + x + '" cy="' + (y + 14 + dy) + '" r="8" fill="' + (v > 1 ? DOT_NG : '#cfd3da') + '" stroke="#181b21" stroke-width="2"/>';
    });
  });
  return svg(W, 160, s);
}
function alarms() {
  var G = 'display:grid;grid-template-columns:28px 96px 1fr 56px 76px;gap:0 10px;';
  if (!AL.length) return '<div style="font-size:20px;color:' + T2 + ';padding:12px">이 운전 알람 없음</div>';
  return '<div style="' + G + 'font-size:16px;color:' + T3 + ';padding:0 12px 6px"><span></span><span>시각</span><span>내용</span><span>상태</span><span>확인</span></div>' +
    AL.map(function (r) {
      var on = r.unacked === true || r.unacked === 1 || r.unacked === 'true';
      return '<div style="' + G + 'align-items:center;padding:8px 12px;border-radius:8px;margin-top:6px;background:' + (on ? '#2a2f37' : '#1f232a') + ';font-size:20px;color:' + (on ? T1 : T2) + '">' +
        '<span style="font-size:18px">' + esc(r.shape) + '</span><span class="b">' + esc(r.at_kst) + '</span><span' + (on ? ' class="b"' : '') + ' style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">' + esc(r.text) + '</span><span style="font-size:16px">' + esc(r.state) + '</span>' +
        '<span style="font-size:16px;text-align:center;' + (on ? 'border:2px solid #fff;border-radius:8px;color:#fff;font-weight:700' : '') + '">' + esc(r.ack) + '</span></div>';
    }).join('');
}
var html = header() + band() + kpi() +
  '<div class="card" style="height:314px;margin-bottom:12px"><div class="ct">라인 · 지나간 팩<small>상자 숫자 = 지나간 팩 · 흰 칩 = 지금 있는 팩' + (anyHl ? ' · 빨강 = 지금 문제인 곳' : '') + '</small></div>' + lineplan() + '</div>' +
  '<div class="row" style="height:238px' + (stale ? ';opacity:.5' : '') + '"><div class="card" style="flex:7"><div class="ct">AS/RS 랙<small>칸 = 이 운전 최고 보관 °C · 흰 칸 = 지금 보관 중</small></div>' + rack() + '</div>' +
  '<div class="card" style="flex:9"><div class="ct">판정 기준 대비<small>점 = 검사 1건 · ' + esc(D.tsub) + '</small></div>' + dots() + '</div>' +
  '<div class="card" style="flex:8"><div class="ct">알람<small>미확인 먼저 · 최신순 · ◆ 비상 ▲ 경고</small></div>' + alarms() + '</div></div>' +
  '<div style="font-size:16px;color:' + T3 + ';text-align:right;margin-top:6px">' + esc(FO.info || '') + '</div>';

// 1920×1080 한 장을 패널 크기에 맞춰 줄이거나 늘림(비율 유지, 가운데)
el.innerHTML = '<div class="bt-fit"><div class="bt-page"><div class="wrap">' + html + '</div></div></div>';
var fitBox = el.querySelector('.bt-fit'), page = el.querySelector('.bt-page');
function host() { var h = el.closest('section') || el.parentElement; return h; }
function fit() {
  var h = host(); if (!h) return;
  var w = h.clientWidth, hh = h.clientHeight; if (!w || !hh) return;
  var s = Math.min(w / 1920, hh / 1080);
  page.style.transform = 'scale(' + s + ')';
  fitBox.style.width = Math.floor(1920 * s) + 'px'; fitBox.style.height = Math.floor(1080 * s) + 'px';
}
fit();
var ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(fit) : null;
if (ro && host()) ro.observe(host());
return function () { if (ro) ro.disconnect(); };
