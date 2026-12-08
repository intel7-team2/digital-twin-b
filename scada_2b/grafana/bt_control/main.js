// 2B 원격 조작 — Business Text 판 afterRender (12-07). SCADA의 조작 · 감시 화면.
// 조작 서버 control/cmd_server.py(127.0.0.1:8792): 로그인 · 원격/현장 모드 · 인터록 · PLC 쓰기 · 기록
// 공유 DB 쿼리(build_control_bt.py): F 기록 수신 상태 · A 열린 알람 · C 조작 기록(event_log hmi.command · alarm.acked)
// 5초마다 Grafana가 다시 그려도 입력칸 · 누름 상태가 지워지지 않게 처음 한 번만 틀을 만들고 칸 내용만 바꿈.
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
var API = 'http://127.0.0.1:8792';
var W = window.__sc2b || (window.__sc2b = { token: null, me: null, st: null, up: false, arm: null, armT: 0, toast: null, busy: false });
try { if (!W.token) W.token = sessionStorage.getItem('sc2b_token'); } catch (e) { }
W.db = { F: rows('F')[0] || {}, A: rows('A'), C: rows('C') };

function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
function $(id) { return document.getElementById(id); }
function on(v) { return v === true || v === 1 || v === -1 || (typeof v === 'number' && v !== 0); }
function mmss(s) { s = Math.max(0, Math.round(+s || 0)); var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ':' + ('0' + m).slice(-2) : m) + ':' + ('0' + x).slice(-2); }
function ago(s) { if (s == null) return '—'; s = Math.max(0, Math.round(+s)); if (s < 120) return s + '초'; if (s < 7200) return Math.round(s / 60) + '분'; if (s < 172800) return Math.round(s / 3600) + '시간'; return Math.round(s / 86400) + '일'; }

var CMDS = [
  { k: 'start', t: '운전 시작', b: 'M1950 켬', role: 'operator', cls: 'go' },
  { k: 'stop', t: '운전 정지', b: 'M1950 끔', role: 'operator', cls: 'halt' },
  { k: 'alarm_reset', t: '알람 리셋', b: 'M1960 · 래더 알람 해제', role: 'operator' },
  { k: 'iso_pickup', t: '격리 팩 수거 완료', b: 'M1963 · 레일 끝 팔레트 치움', role: 'operator' },
  { k: 'lock_release', t: '랙 LOCK 해제', b: 'M1961 · 정지 중만', role: 'engineer' },
  { k: 'counter_reset', t: '카운터 리셋', b: 'M1920 · 정지 중만', role: 'engineer' }
];
var RANK = { viewer: 0, operator: 1, engineer: 2 };
var STN = { '2B-IN': '입고', '2B-ASA': '크레인 A', '2B-ASB': '크레인 B', '2B-ISO': '발열 격리', '2B-INSP': '메인 검사', '2B-RT': '재검사', '2B-PAL': '팔레타이저', '2B-NG': 'NG 벨트', '2B-LINE': '라인 전체' };

// ── 틀(처음 한 번) ──
var root = $('sc2b');
if (!root || !el.contains(root)) {
  el.innerHTML =
    '<div id="sc2b" class="sc">' +
    '<div class="top"><div class="ttl"><span class="tag">2B</span>원격 조작<small>SCADA 감시 · 조작 · 기록</small></div>' +
    '<div class="comm" id="sc-comm"></div><div class="login" id="sc-login"></div></div>' +
    '<div class="g3"><section class="card" id="sc-line"></section><section class="card" id="sc-mode"></section><section class="card" id="sc-cmds"></section></div>' +
    '<div class="g2"><section class="card" id="sc-alarm"></section><section class="card" id="sc-log"></section></div>' +
    '<div class="toast" id="sc-toast"></div></div>';
  root = $('sc2b');
  root.addEventListener('click', onClick);
  root.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target && /^sc-(id|pin)$/.test(e.target.id)) login(); });
  W.loginDrawn = null;
}

function api(path, body) {
  var o = { method: body ? 'POST' : 'GET', headers: {}, cache: 'no-store' };
  if (W.token) o.headers['X-Token'] = W.token;
  if (body) { o.headers['Content-Type'] = 'application/json'; o.body = JSON.stringify(body); }
  return fetch(API + path, o).then(function (r) { return r.json().then(function (j) { j._code = r.status; return j; }); });
}
function toast(msg, kind) { W.toast = { msg: msg, kind: kind || 'info', t: Date.now() }; drawToast(); }
function drawToast() {
  var t = $('sc-toast'); if (!t) return;
  if (!W.toast || Date.now() - W.toast.t > 6000) { t.className = 'toast'; t.textContent = ''; return; }
  t.className = 'toast show ' + W.toast.kind; t.textContent = W.toast.msg;
}

function poll() {
  if (!$('sc2b')) { clearInterval(W.timer); W.timer = null; return; }
  var sent = W.token;                                               // 로그인 직전에 보낸 요청의 답이 늦게 와서 새 토큰을 지우지 않게
  api('/api/status').then(function (st) {
    W.st = st; W.up = true;
    if (W.token === sent) {
      W.me = st.me;
      if (!st.me && sent) { W.token = null; try { sessionStorage.removeItem('sc2b_token'); } catch (e) { } }
    }
    drawAll();
  }).catch(function () { W.up = false; drawAll(); });
}

function drawAll() { drawComm(); drawLogin(); drawLine(); drawMode(); drawCmds(); drawAlarm(); drawLog(); drawToast(); }

function chip(name, ok, txt) { return '<span class="cc ' + (ok === true ? 'ok' : ok === false ? 'bad' : 'mid') + '"><i></i>' + name + ' <b>' + esc(txt) + '</b></span>'; }
function drawComm() {
  var st = W.st || {}, F = W.db.F || {}, fs = String(F.status || '');
  var feedOk = /^(RUNNING|IDLE)$/.test(fs) ? true : fs ? false : null;
  var feedTxt = { RUNNING: '정상', IDLE: '대기', OFF: '꺼짐', STALE: '끊김', JOURNAL_STALE: '기록기 멈춤', FAILED: '전송 실패', BACKLOG: '밀림', NO_COLLECTOR: '없음' }[fs] || '—';
  if (feedOk === false && F.age_s != null) feedTxt += ' · ' + ago(F.age_s) + ' 전';
  $('sc-comm').innerHTML =
    chip('PLC(MX OPC)', W.up ? !!st.opc : null, W.up ? (st.opc ? '연결' : '끊김') : '—') +
    chip('HMI 중계', W.up ? !!st.relay : null, W.up ? (st.relay ? '연결' : '끊김') : '—') +
    chip('기록 수신', feedOk, feedTxt) +
    chip('조작 서버', W.up, W.up ? '연결' : '꺼짐');
}

function drawLogin() {
  var box = $('sc-login'), me = W.me, key = me ? 'in:' + me.user : (W.up ? 'out' : 'down');
  if (W.loginDrawn === key) return;                                  // 입력 중인 글자가 지워지지 않게 바뀔 때만 다시 그림
  W.loginDrawn = key;
  if (!W.up) { box.innerHTML = '<span class="muted">조작 서버가 꺼져 있어 보기만 됩니다</span>'; return; }
  if (me) { box.innerHTML = '<span class="who"><b>' + esc(me.name) + '</b> · ' + esc(me.role_ko) + '</span><button class="btn sm" data-act="logout">로그아웃</button>'; return; }
  box.innerHTML = '<input id="sc-id" placeholder="ID" autocomplete="username" maxlength="20">' +
    '<input id="sc-pin" type="password" placeholder="PIN" inputmode="numeric" autocomplete="current-password" maxlength="12">' +
    '<button class="btn sm pri" data-act="login">로그인</button>';
}

function row(k, v, cls) { return '<div class="kv"><span>' + k + '</span><b class="' + (cls || '') + '">' + v + '</b></div>'; }
function drawLine() {
  var st = W.st, box = $('sc-line');
  if (!W.up || !st || !st.opc) { box.innerHTML = '<h3>라인 상태 <small>PLC</small></h3><div class="empty">' + (W.up ? 'PLC(MX OPC)에 연결되지 않습니다' : '조작 서버가 꺼져 있습니다') + '</div>'; return; }
  var p = st.plc || {}, run = on(p.M1950), es = on(p.M1500) || p.X1500 === 0 || p.X1500 === false;
  var big = es ? ['비상정지', 'bad'] : run ? ['운전 중', 'ok'] : ['정지', 'mid'];
  var al = (st.alarms || []).map(function (a) { return '<span class="al">' + esc(a.text) + ' <em>' + a.dev + '</em></span>'; }).join('');
  var y = p.D1904 != null ? (p.D1904 / 10).toFixed(1) + '%' : '—';
  box.innerHTML = '<h3>라인 상태 <small>PLC 실시간 · ' + esc(st.at || '') + '</small></h3>' +
    '<div class="big ' + big[1] + '">' + big[0] + '<small>운전 시간 ' + mmss(p.D1540) + '</small></div>' +
    '<div class="cnt"><div><span>GOOD</span><b>' + (p.D1900 == null ? '—' : p.D1900) + '</b></div><div><span>NG</span><b>' + (p.D1901 == null ? '—' : p.D1901) +
    '</b></div><div><span>격리</span><b>' + (p.D1902 == null ? '—' : p.D1902) + '</b></div><div><span>합계</span><b>' + (p.D1903 == null ? '—' : p.D1903) + '</b></div><div><span>수율</span><b>' + y + '</b></div></div>' +
    row('조작반 비상정지', p.X1500 == null ? '?' : p.X1500 ? '풀림' : '눌림', p.X1500 == null ? 'warn' : p.X1500 ? '' : 'bad') +
    row('조작반 정지 버튼', p.X1502 == null ? '?' : p.X1502 ? '풀림' : '눌림', p.X1502 == null || !p.X1502 ? 'warn' : '') +
    row('초기화', on(p.M1962) ? '진행 중' : '아님', on(p.M1962) ? 'warn' : '') +
    '<div class="als">' + (al || '<span class="muted">PLC 알람 없음</span>') + '</div>';
}

function drawMode() {
  var st = W.st || {}, me = W.me, box = $('sc-mode'), rem = !!st.remote;
  box.innerHTML = '<h3>조작 모드 <small>원격 명령을 받을지</small></h3>' +
    '<div class="seg"><button class="' + (!rem ? 'cur' : '') + '" data-act="mode" data-v="0"' + (me && W.up ? '' : ' disabled') + '>현장</button>' +
    '<button class="' + (rem ? 'cur rem' : '') + '" data-act="mode" data-v="1"' + (me && W.up ? '' : ' disabled') + '>원격</button></div>' +
    '<p class="note">' + (rem ? '<b class="warn">원격 조작 중</b> · ' + esc(st.remote_by || '') + ' ' + esc(st.remote_at || '') + '에 바꿈'
      : '현장 모드: 원격 명령은 모두 막힙니다') + '</p>' +
    '<ul class="rules"><li>조작은 로그인한 사람만, 모든 조작은 기록됩니다</li><li>명령마다 PLC 값을 다시 읽어 조건 확인 → 쓰기 → 처리 확인</li>' +
    '<li>비상정지는 조작반 버튼으로만(원격 명령 없음)</li></ul>';
}

function blockReason(c) {
  var st = W.st, me = W.me;
  if (!W.up) return '조작 서버 꺼짐';
  if (!me) return '로그인 필요';
  if ((RANK[me.role] || 0) < RANK[c.role]) return '관리자 권한';
  if (!st || !st.opc) return 'PLC 연결 없음';
  if (!st.remote) return '현장 모드';
  var p = st.plc || {}, run = on(p.M1950);
  if (c.k === 'start') {
    if (p.M1950 == null || p.X1500 == null || p.X1502 == null) return 'PLC 값 읽기 실패';
    if (run) return '운전 중'; if (!p.X1500 || on(p.M1500)) return '비상정지'; if (!p.X1502) return '정지 버튼 눌림'; if (on(p.M1962)) return '초기화 중';
  }
  if (c.k === 'stop' && p.M1950 != null && !run) return '정지 상태';   // 운전 비트를 못 읽으면 정지는 막지 않음
  if ((c.k === 'lock_release' || c.k === 'counter_reset') && run) return '운전 중';
  return '';
}
function drawCmds() {
  var box = $('sc-cmds'), now = Date.now();
  if (W.arm && now - W.armT > 3000) W.arm = null;
  box.innerHTML = '<h3>명령 <small>두 번 눌러 실행</small></h3><div class="cmds">' + CMDS.map(function (c) {
    var why = blockReason(c), armed = W.arm === c.k && !why;
    return '<button class="cmd ' + (c.cls || '') + (armed ? ' armed' : '') + '" data-act="cmd" data-k="' + c.k + '"' + (why || W.busy ? ' disabled' : '') + '>' +
      '<b>' + (armed ? '한 번 더 눌러 실행' : c.t) + '</b><small>' + (why ? '<em>' + why + '</em>' : esc(c.b)) + '</small></button>';
  }).join('') + '</div>';
}

function drawAlarm() {
  var A = W.db.A || [], me = W.me, box = $('sc-alarm');
  var pr = { 3: ['◆', '긴급', 'p3'], 2: ['▲', '높음', 'p2'], 1: ['●', '보통', 'p1'] };
  // battery-db 08: 같은 운전 · 코드 · 대상(entity, 팩 · 셀)의 가장 최근 미확인 알람을 확인하므로 확인 버튼은 그 알람에만(서버도 막음)
  var newest = {};
  A.forEach(function (a) { if (!a.acked_at) { var k = a.run_id + '/' + a.code + '/' + (a.ent || ''); if (!newest[k] || +a.id > +newest[k]) newest[k] = a.id; } });
  var body = A.length ? A.map(function (a) {
    var p = pr[a.severity] || pr[1], acked = !!a.acked_at, top = newest[a.run_id + '/' + a.code + '/' + (a.ent || '')] === a.id;
    return '<tr class="' + (acked ? 'ack' : 'new') + '"><td class="' + p[2] + '">' + p[0] + ' ' + p[1] + '</td><td>' + esc(a.at_kst) + '</td><td>' + esc(STN[a.station_code] || a.station_code || '') +
      '</td><td class="msg">' + esc(a.message) + ' <em>#' + a.run_id + '</em></td><td>' + ago(a.age_s) + '</td><td>' +
      (acked ? '확인 · ' + esc(a.acked_by || '') : (me && W.up && top ? '<button class="btn sm" data-act="ack" data-id="' + a.id + '">확인</button>'
        : '<span class="muted">' + (top ? '미확인' : '미확인 · 새 알람 먼저') + '</span>')) + '</td></tr>';
  }).join('') : '<tr><td colspan="6" class="empty">열린 알람 없음</td></tr>';
  box.innerHTML = '<h3>열린 알람 <small>미확인 먼저 · 확인 = 봤다는 기록, PLC 알람 끄기는 ‘알람 리셋’</small></h3>' +
    '<table><thead><tr><th>우선순위</th><th>발생</th><th>위치</th><th>내용</th><th>지속</th><th>상태</th></tr></thead><tbody>' + body + '</tbody></table>';
}

function drawLog() {
  var C = W.db.C || [], box = $('sc-log');
  var body = C.length ? C.map(function (c) {
    var r = String(c.result || ''), cls = r === '완료' ? 'ok' : r === '거부' ? 'warn' : r ? 'bad' : '';
    return '<tr><td>' + esc(c.at) + '</td><td>' + esc(c.who) + '</td><td>' + esc(c.label) + '</td><td class="' + cls + '">' + esc(r) + '</td><td class="msg">' + esc(c.detail) + '</td></tr>';
  }).join('') : '<tr><td colspan="5" class="empty">조작 기록 없음</td></tr>';
  box.innerHTML = '<h3>조작 기록 <small>공유 DB event_log · 누가 · 언제 · 무엇</small></h3>' +
    '<table><thead><tr><th>시각</th><th>누가</th><th>무엇</th><th>결과</th><th>내용</th></tr></thead><tbody>' + body + '</tbody></table>';
}

function login() {
  var id = ($('sc-id') || {}).value, pin = ($('sc-pin') || {}).value;
  if (!id || !pin) { toast('ID와 PIN을 넣으세요', 'warn'); return; }
  api('/api/login', { user: id, pin: pin }).then(function (j) {
    if (!j.ok) { toast(j.msg || '로그인 실패', 'bad'); var p = $('sc-pin'); if (p) p.value = ''; return; }
    W.token = j.token; W.me = { user: j.user, name: j.name, role: j.role, role_ko: j.role_ko };
    try { sessionStorage.setItem('sc2b_token', j.token); } catch (e) { }
    toast(j.name + ' 로그인', 'ok'); poll();
  }).catch(function () { toast('조작 서버에 연결되지 않습니다', 'bad'); });
}

function onClick(e) {
  var t = e.target.closest ? e.target.closest('[data-act]') : null;
  if (!t || t.disabled) return;
  var act = t.getAttribute('data-act');
  if (act === 'login') return login();
  if (act === 'logout') { api('/api/logout', {}).finally(function () { W.token = null; W.me = null; try { sessionStorage.removeItem('sc2b_token'); } catch (x) { } poll(); }); return; }
  if (act === 'mode') {
    api('/api/mode', { remote: t.getAttribute('data-v') === '1' }).then(function (j) { toast(j.ok ? (j.remote ? '원격 모드' : '현장 모드') : (j.msg || '실패'), j.ok ? 'ok' : 'bad'); poll(); })
      .catch(function () { toast('조작 서버에 연결되지 않습니다', 'bad'); });
    return;
  }
  if (act === 'ack') {
    t.disabled = true;
    api('/api/ack', { alarm_id: +t.getAttribute('data-id') }).then(function (j) { toast(j.msg || (j.ok ? '확인' : '실패'), j.ok ? 'ok' : (j._code === 409 ? 'warn' : 'bad')); })
      .catch(function () { t.disabled = false; toast('조작 서버에 연결되지 않습니다', 'bad'); });
    return;
  }
  if (act === 'cmd') {
    var k = t.getAttribute('data-k');
    if (W.arm !== k || Date.now() - W.armT > 3000) { W.arm = k; W.armT = Date.now(); drawCmds(); setTimeout(drawCmds, 3100); return; }
    if (Date.now() - W.armT < 400) return;                            // 빠른 더블클릭 한 번으로 실행되지 않게(두 번째 누름은 0.4초 뒤부터)
    W.arm = null; W.busy = true; drawCmds();
    var c = CMDS.filter(function (x) { return x.k === k; })[0];
    toast(c.t + ' 보내는 중…', 'info');
    api('/api/cmd', { cmd: k }).then(function (j) {
      W.busy = false; toast((j.msg || '') + (j.detail ? ' · ' + j.detail : ''), j.ok ? 'ok' : (j._code === 409 ? 'warn' : 'bad')); poll();
    }).catch(function () { W.busy = false; toast('조작 서버에 연결되지 않습니다', 'bad'); drawCmds(); });
  }
}

if (W.timer) clearInterval(W.timer);
W.timer = setInterval(poll, 2000);
drawAll(); poll();
