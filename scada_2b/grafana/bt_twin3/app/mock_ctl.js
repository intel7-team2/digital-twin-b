// 조작 화면 확인용 가짜 조작 서버(harness.py가 ?mock=상태 이름일 때만 넣음). 실제 서버 · PLC는 건드리지 않음.
// 상태: local(로그인 전) · remote(원격 조작 중) · arm(실행 확인 시트) · sending(보내는 중) · done(완료) · fail(인터록 거부) · estop(비상정지) · iso(격리 대기) · down(서버 꺼짐)
(function () {
  var q = new URLSearchParams(location.search), m = q.get('mock');
  if (!m) return;
  var plc = { M1950: 1, X1500: 1, X1501: 0, X1502: 1, X1503: 0, M1500: 0, M1690: 0, M1800: 0, M1959: 0, M1951: 0, M1952: 0, M1953: 0, M1954: 0, M1955: 0,
              M1956: 0, M1957: 0, M1958: 0, M1960: 0, M1961: 0, M1962: 0, M1963: 0, M1964: 0, M1920: 0, D1540: 437, D1900: 2, D1901: 0, D1902: 0, D1903: 3, D1904: 666 };
  var alarms = [], me = { user: 'op1', name: '운전원 1', role: 'operator', role_ko: '운전원', left_s: 1680 }, remote = true;
  if (m === 'local') { me = null; remote = false; }
  if (m === 'estop') { plc.M1950 = 0; plc.X1500 = 0; plc.M1500 = 1; plc.M1959 = 1; alarms = [{ dev: 'M1500', text: '비상정지' }]; }
  if (m === 'iso') { plc.M1690 = 1; plc.D1902 = 1; alarms = [{ dev: 'M1690', text: '보관 중 이상 발열' }]; }
  window.SC2B_MOCK = {
    down: m === 'down',
    preset: m === 'arm' ? { arm: 'stop' } : m === 'sending' ? { arm: 'stop', job: { cmd: 'stop', st: 'run', t0: Date.now() - 600 } }
      : m === 'done' ? { arm: 'iso_pickup', job: { cmd: 'iso_pickup', st: 'ok', t0: Date.now() - 3400, msg: '격리 팩 수거 완료', detail: 'M1963 → 0 확인 3352 ms · 알람 1건 먼저 확인' } }
      : m === 'fail' ? { arm: 'start', job: { cmd: 'start', st: 'bad', t0: Date.now() - 900, msg: '인터록: 조작반 정지 버튼이 눌려 있음', code: 409 } } : null,
    api: function (path, body) {
      if (m === 'down') throw new Error('down');
      if (path === '/api/status') return { opc: true, opc_err: null, relay: true, plc: plc, alarms: alarms, remote: remote, remote_by: 'op1', remote_at: '11:17:23', at: '11:24:40', me: me };
      if (path === '/api/login') return { ok: true, token: 'mock', user: 'op1', name: '운전원 1', role: 'operator', role_ko: '운전원' };
      if (path === '/api/mode') { remote = !!body.remote; return { ok: true, remote: remote }; }
      if (path === '/api/cmd') return { ok: true, msg: '완료', detail: '가짜 응답' };
      return { ok: true };
    }
  };
})();
