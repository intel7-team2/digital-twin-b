# -*- coding: utf-8 -*-
"""원격 조작 서버 시험(12-07). 시험용 계정 파일 · 서버를 스스로 만들어 띄우고 끝나면 끈다(쓰는 중인 8792 서버는 건드리지 않음).
사용: py -3.12 scada_2b/control/test_cmd_server.py              기본: 거부 · 권한 · 출처 · 세션 · 포트(PLC 읽기만, DB 끔)
      ... --plc        + 운전 정지를 PLC에 실제로 씀(M1950 → 0, 두 번) — 라인이 쉬는 중일 때만
      ... --db         + 시험 DB(battery_test, 로컬 5434)에 알람 2개를 만들어 '새 알람부터 확인'을 시험하고 지움
"""
import hashlib, json, os, secrets, subprocess, sys, tempfile, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.abspath(__file__))
SERVER = os.path.join(H, "cmd_server.py")
import shutil
PSQL = next((c for c in (os.environ.get("SCADA2B_PSQL"), r"D:\seojung\tools\pg16\pgsql\bin\psql.exe")
             if c and os.path.isfile(c)), None) or shutil.which("psql") or "psql"   # cmd_server.py와 같은 순서
TEST_DSN = "host=127.0.0.1 port=5434 dbname=battery_test user=postgres"
G = "http://127.0.0.1:3301"
R = []


def chk(name, got, want):
    ok = got == want; R.append(ok); print(("통과" if ok else "실패"), name, "→", got, "" if ok else f"(기대 {want})", flush=True)


def make_ops(path):
    pins = {}
    ops = {}
    for u, role in (("t_op", "operator"), ("t_eng", "engineer")):
        pin = f"{secrets.randbelow(10**6):06d}"; salt = secrets.token_hex(8); pins[u] = pin
        ops[u] = {"name": u, "role": role, "salt": salt, "pin_sha256": hashlib.sha256((salt + pin).encode()).hexdigest()}
    json.dump({"operators": ops}, open(path, "w", encoding="utf-8"))
    return pins


def start(port, extra_env=None, args=()):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", **(extra_env or {}))
    p = subprocess.Popen([sys.executable, "-u", SERVER, "--port", str(port), *args], env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    for _ in range(40):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/commands", timeout=1); return p
        except Exception:
            if p.poll() is not None: return p
            time.sleep(0.25)
    return p


def caller(port):
    def call(path, body=None, tok=None, origin=G, method=None, raw=None):
        h = {"Content-Type": "application/json"}
        if origin: h["Origin"] = origin
        if tok: h["X-Token"] = tok
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(f"http://127.0.0.1:{port}" + path, data=data, headers=h, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.headers.get("Access-Control-Allow-Origin"), (json.load(r) if r.status != 204 else {})
        except urllib.error.HTTPError as e:
            try: j = json.load(e)
            except Exception: j = {}
            return e.code, e.headers.get("Access-Control-Allow-Origin"), j
    return call


def psql(sql):
    r = subprocess.run([PSQL, "-X", "-q", "-t", "-A", "-v", "ON_ERROR_STOP=1", "-d", TEST_DSN], input=sql, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=dict(os.environ, PGCLIENTENCODING="UTF8"), timeout=20)
    if r.returncode: raise RuntimeError(r.stderr)
    return r.stdout.strip()


def main():
    tmp = tempfile.mkdtemp(prefix="scada2b_test_")
    ops = os.path.join(tmp, "operators.json"); pins = make_ops(ops)
    env = {"SCADA2B_OPERATORS": ops, "SCADA2B_SESSION_S": "4"}
    procs = []
    try:
        # ── 1. 기본(DB 끔, 세션 4초) ──
        p = start(8793, env, ["--no-db"]); procs.append(p); call = caller(8793)
        s = call("/api/status"); chk("상태 읽기(PLC 연결)", (s[0], s[2].get("opc"), s[2].get("remote")), (200, True, False))
        chk("다른 사이트에서 상태 읽기", call("/api/status", origin="http://evil.example")[0], 403)
        chk("다른 사이트에서 명령", call("/api/cmd", {"cmd": "stop"}, origin="http://evil.example")[0], 403)
        chk("사전 요청(Grafana)", call("/api/cmd", method="OPTIONS")[:2], (204, G))
        chk("사전 요청(다른 사이트)", call("/api/cmd", method="OPTIONS", origin="http://evil.example")[0], 403)
        chk("로그인 없이 명령", call("/api/cmd", {"cmd": "stop"})[0], 401)
        chk("Origin 없는 요청도 로그인 필요", call("/api/cmd", {"cmd": "stop"}, origin=None)[0], 401)
        chk("가짜 토큰", call("/api/cmd", {"cmd": "stop"}, tok="0" * 32)[0], 401)
        chk("틀린 PIN 5번 → 6번째 막힘", [call("/api/login", {"user": "nobody", "pin": "000000"})[0] for _ in range(6)], [401] * 5 + [429])
        chk("형식 오류 요청", call("/api/login", raw=b"{not json")[0], 400)
        chk("배열 요청", call("/api/login", raw=b"[1,2]")[0], 400)
        tok = call("/api/login", {"user": "t_op", "pin": pins["t_op"]})[2].get("token")
        chk("운전원 로그인", bool(tok), True)
        chk("현장 모드에서 시작 거부", (lambda r: (r[0], r[2]["msg"][:5]))(call("/api/cmd", {"cmd": "start"}, tok)), (409, "현장 모드"))
        chk("운전원이 카운터 리셋", call("/api/cmd", {"cmd": "counter_reset"}, tok)[0], 403)
        chk("없는 명령", call("/api/cmd", {"cmd": "rm -rf"}, tok)[0], 400)
        chk("알람 번호 형식 오류", call("/api/ack", {"alarm_id": "1; DROP TABLE alarm"}, tok)[0], 400)
        chk("없는 주소", call("/api/zzz", tok=tok)[0], 404)
        # 세션: 화면이 상태만 물어서는 연장되지 않음(4초) · 아무도 없으면 원격 → 현장
        chk("원격으로 바꿈", call("/api/mode", {"remote": True}, tok)[2].get("remote"), True)
        for _ in range(6):
            call("/api/status", tok=tok); time.sleep(1)
        st = call("/api/status", tok=tok)[2]
        chk("상태만 물으면 4초 뒤 로그아웃", st.get("me"), None)
        chk("로그인한 사람이 없으면 현장으로", st.get("remote"), False)
        chk("만료된 토큰으로 명령", call("/api/cmd", {"cmd": "stop"}, tok)[0], 401)
        tok = call("/api/login", {"user": "t_op", "pin": pins["t_op"]})[2].get("token")
        call("/api/mode", {"remote": True}, tok); call("/api/logout", {}, tok)
        chk("마지막 사람이 로그아웃하면 현장으로", call("/api/status")[2].get("remote"), False)
        # 같은 포트 두 번
        p2 = start(8793, env, ["--no-db"])
        try:
            rc = p2.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p2.kill(); rc = "안 꺼짐"
        chk("같은 포트에 두 번 못 띄움", rc, 2)
        # 연결만 열고 안 보내도 서버가 안 멈춤(5초 제한)
        import socket
        sk = socket.create_connection(("127.0.0.1", 8793)); t0 = time.time()
        chk("열어 둔 연결이 있어도 다음 요청 처리", call("/api/commands")[0], 200)
        chk("  · 기다린 시간 6초 이하", time.time() - t0 <= 6.5, True); sk.close()

        if "--plc" in sys.argv:
            env2 = dict(env, SCADA2B_SESSION_S="600")
            p.terminate(); p.wait(5)
            p = start(8793, env2, ["--no-db"]); procs.append(p); call = caller(8793)
            tok = call("/api/login", {"user": "t_op", "pin": pins["t_op"]})[2].get("token"); call("/api/mode", {"remote": True}, tok)
            r1 = call("/api/cmd", {"cmd": "stop"}, tok); r2 = call("/api/cmd", {"cmd": "stop"}, tok)
            chk("운전 정지(PLC 씀)", (r1[0], r1[2].get("ok")), (200, True))
            chk("이미 정지여도 정지는 막지 않음", (r2[0], r2[2].get("ok")), (200, True))
            call("/api/logout", {}, tok)

        if "--db" in sys.argv:
            p.terminate(); p.wait(5)
            env3 = dict(env, SCADA2B_SESSION_S="600", SCADA2B_DSN=TEST_DSN)
            run = psql("SELECT max(run_id) FROM sim_run WHERE line = '2B';")
            assert run.isdigit(), "battery_test에 2B 운전이 없음"
            ids = psql(f"INSERT INTO alarm (station_code, run_id, code, severity, message, raised_at) VALUES "
                       f"('2B-LINE', {run}, 'TEST_DUP', 1, '시험 알람 먼저', now() - interval '1 minute'), "
                       f"('2B-LINE', {run}, 'TEST_DUP', 1, '시험 알람 나중', now()) RETURNING id;").split()
            try:
                p = start(8793, env3); procs.append(p); call = caller(8793)
                tok = call("/api/login", {"user": "t_op", "pin": pins["t_op"]})[2].get("token")
                chk("오래된 알람 먼저 확인 → 막힘", call("/api/ack", {"alarm_id": int(ids[0])}, tok)[0], 409)
                chk("새 알람 확인", call("/api/ack", {"alarm_id": int(ids[1])}, tok)[0], 200)
                chk("그다음 오래된 알람 확인", call("/api/ack", {"alarm_id": int(ids[0])}, tok)[0], 200)
                chk("DB 확인자 · 순서", psql(f"SELECT string_agg(acked_by, ',' ORDER BY id) FROM alarm WHERE id IN ({ids[0]}, {ids[1]});"), "t_op,t_op")
                chk("같은 알람 두 번 확인", call("/api/ack", {"alarm_id": int(ids[1])}, tok)[0], 404)
                # battery-db 08(12/1 판): 알람 발생 사건으로 만든 알람은 대상(entity)이 남음 → 대상이 다르면 오래된 알람도 그것만 정확히 확인
                ev = psql("INSERT INTO event_log (event_id, source, station_code, event_type, entity_id, run_id, payload, occurred_at) VALUES "
                          f"(gen_random_uuid(), '2B', '2B-ISO', 'alarm.raised', 'TEST-PACK-A', {run}, "
                          "'{\"code\": \"TEST_ENT\", \"priority\": \"MEDIUM\", \"station\": \"시험\", \"what\": \"대상 A\"}', now() - interval '1 minute'), "
                          f"(gen_random_uuid(), '2B', '2B-ISO', 'alarm.raised', 'TEST-PACK-B', {run}, "
                          "'{\"code\": \"TEST_ENT\", \"priority\": \"MEDIUM\", \"station\": \"시험\", \"what\": \"대상 B\"}', now()) RETURNING event_id;").split()
                ent = psql("SELECT string_agg(id::text, ' ' ORDER BY raised_at) FROM alarm WHERE code = 'TEST_ENT';").split()
                chk("발생 사건 → 알람 2개(대상 남음)", len(ent), 2)
                if len(ent) == 2:
                    chk("대상이 다르면 오래된 알람 확인 됨", call("/api/ack", {"alarm_id": int(ent[0])}, tok)[0], 200)
                    chk("  · 누른 알람만 확인됨", psql(f"SELECT string_agg(coalesce(acked_by, '-'), ',' ORDER BY raised_at) FROM alarm WHERE code = 'TEST_ENT';"), "t_op,-")
                call("/api/logout", {}, tok)
            finally:                                                   # 이 시험이 만든 행만 지움(시험 DB)
                psql(f"DELETE FROM event_log WHERE source = '2B' AND (payload->>'code' IN ('TEST_DUP', 'TEST_ENT') OR (payload->>'via' = 'scada' "
                     f"AND payload->>'by' IN ('t_op', 't_eng', 'nobody', 'system'))); "
                     f"DELETE FROM alarm WHERE id IN ({ids[0]}, {ids[1]}) OR code = 'TEST_ENT';")
            # DB가 꺼져 있어도(없는 포트) 로그인 · 응답은 됨
            p.terminate(); p.wait(5)
            p = start(8793, dict(env3, SCADA2B_DSN="host=127.0.0.1 port=5499 dbname=x user=x connect_timeout=2")); procs.append(p); call = caller(8793)
            r = call("/api/login", {"user": "t_op", "pin": pins["t_op"]})
            chk("DB가 꺼져도 로그인 됨", (r[0], bool(r[2].get("token"))), (200, True))
            chk("DB가 꺼지면 알람 확인은 503", call("/api/ack", {"alarm_id": 1}, r[2].get("token"))[0], 503)
    finally:
        for q in procs:
            if q.poll() is None:
                q.terminate()
                try: q.wait(5)
                except subprocess.TimeoutExpired: q.kill()
        try:
            os.remove(ops); os.rmdir(tmp)
        except OSError:
            pass
    print(f"\n{sum(R)}/{len(R)} 통과", flush=True)
    sys.exit(0 if all(R) else 1)


if __name__ == "__main__":
    main()
