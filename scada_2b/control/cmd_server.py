# -*- coding: utf-8 -*-
"""2B SCADA 원격 조작 서버(12-07). Grafana 조작 화면(cellect-2b-control) ↔ MX OPC(PLC).

래더는 고치지 않는다. HMI와 자동 실행 스크립트(opc_outside.py)가 이미 쓰는 비트만 쓴다.
  운전 시작 M1950 SET (조작반 시작과 같은 결과, opc_outside.py와 같은 방식)  · 운전 정지 M1950 RST (정지 버튼과 같음)
  알람 리셋 M1960 (래더 W04가 끔) · 격리 팩 수거 완료 M1963 (V04가 끔) · 랙 LOCK 해제 M1961 (W06) · 카운터 리셋 M1920 (W05)
비상정지는 조작반(실물 회로) 몫이라 원격 명령에 넣지 않는다.

지키는 것
  - 이 PC(127.0.0.1)에서만 받음. 요청은 Grafana(3301) 화면에서만(CORS). 같은 포트에 두 번 못 띄움
  - 로그인: 계정 파일은 저장소 밖(기본 ~/.scada_2b/operators.json, 환경 변수 SCADA2B_OPERATORS). PIN은 해시만.
    운전원 = 시작 · 정지 · 알람 · 수거, 관리자 = + LOCK 해제 · 카운터 리셋. 조작(POST)이 30분 없으면 로그아웃
  - 원격/현장 모드: 처음엔 현장. 로그인한 사람이 원격으로 바꿔야 명령이 들어감. 로그인한 사람이 아무도 없으면 현장으로 돌아감
  - 인터록: 명령마다 PLC 값을 장치에서 바로 읽어 조건 확인 → 쓰기 → 래더가 처리했는지 다시 읽어 확인.
    운전 정지는 조건 없이 보냄(값을 못 읽어도 막지 않음)
  - 기록: SQLite(control/scada_commands.db)에 먼저, 그다음 공유 DB event_log(hmi.command · alarm.acked). DB가 꺼져도 명령 응답은 감
실행: py -3.12 scada_2b/control/cmd_server.py [--port 8792] [--no-db]
환경 변수(시험용): SCADA2B_DSN(기본 로컬 5434 battery) · SCADA2B_SESSION_S(기본 1800) · SCADA2B_OPERATORS
"""
import ctypes, hashlib, json, os, secrets, socket, sqlite3, subprocess, sys, time, uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(H, "..", "..", "line")))   # plc_link (final: line/)
import plc_link as P                                                   # noqa: E402

PORT = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8792
USE_DB = "--no-db" not in sys.argv
ORIGINS = {"http://127.0.0.1:3301", "http://localhost:3301"}
import shutil                                                         # noqa: E402
# psql: 환경 변수 SCADA2B_PSQL → 이 PC 경로 → PATH의 psql (12-08: 다른 PC에서도)
PSQL = next((c for c in (os.environ.get("SCADA2B_PSQL"), r"D:\seojung\tools\pg16\pgsql\bin\psql.exe")
             if c and os.path.isfile(c)), None) or shutil.which("psql") or "psql"
DSN = os.environ.get("SCADA2B_DSN", "host=127.0.0.1 port=5434 dbname=battery user=postgres")   # 로컬 시험 DB(운영 DB 아님)
ROLE = "writer_2b"
RELAY = ("127.0.0.1", 5000)                                            # HMI 중계 서버(hmi_mc_relay.py)
SESSION_S = int(os.environ.get("SCADA2B_SESSION_S", "1800"))
OPS_FILE = os.environ.get("SCADA2B_OPERATORS", os.path.join(os.path.expanduser("~"), ".scada_2b", "operators.json"))

# ── PLC 번지 ────────────────────────────────────────────────
STATUS = ["M1950", "X1500", "X1501", "X1502", "X1503", "M1500", "M1690", "M1800", "M1959",
          "M1951", "M1952", "M1953", "M1954", "M1955", "M1956", "M1957", "M1958",
          "M1960", "M1961", "M1962", "M1963", "M1964", "M1920", "D1540", "D1900", "D1901", "D1902", "D1903", "D1904"]
ALARMS = {"M1500": "비상정지", "M1690": "보관 중 이상 발열", "M1800": "재검사 라인 만차", "M1951": "박스 크기 불일치",
          "M1952": "RFID① 입고 판독 오류", "M1953": "RFID② 메인 검사 판독 오류", "M1954": "RFID③ 재검사 판독 오류",
          "M1955": "계측 엔진 응답 없음(메인 검사)", "M1956": "계측 엔진 응답 없음(재검사)", "M1957": "계측 엔진 응답 없음(격리 기록)",
          "M1958": "박스 벨트 상자 걸림"}
# 명령: 쓸 값 · 필요한 권한 · 조건(번지, 값, 안 맞을 때 이유) · 처리 확인(번지, 기대값, 초)
CMDS = {
    "start": {"label": "운전 시작", "role": "operator", "write": [("M1950", 1)],
              "need": [("M1950", 0, "이미 운전 중"), ("X1500", 1, "조작반 비상정지가 눌려 있음"), ("X1502", 1, "조작반 정지 버튼이 눌려 있음"),
                       ("M1500", 0, "비상정지 상태"), ("M1962", 0, "초기화 중")],
              "check": ("M1950", 1, 2.0)},
    "stop": {"label": "운전 정지", "role": "operator", "write": [("M1950", 0)], "need": [], "check": ("M1950", 0, 2.0)},
    "alarm_reset": {"label": "알람 리셋", "role": "operator", "write": [("M1960", 1)], "need": [], "check": ("M1960", 0, 3.0)},
    "iso_pickup": {"label": "격리 팩 수거 완료", "role": "operator", "write": [("M1963", 1)], "need": [], "check": ("M1963", 0, 6.0)},
    "lock_release": {"label": "랙 LOCK 해제", "role": "engineer", "write": [("M1961", 1)],
                     "need": [("M1950", 0, "운전 중에는 안 됨(정지 뒤)")], "check": ("M1961", 0, 3.0)},
    "counter_reset": {"label": "카운터 리셋", "role": "engineer", "write": [("M1920", 1)],
                      "need": [("M1950", 0, "운전 중에는 안 됨(정지 뒤)")], "check": ("M1920", 0, 3.0)},
}
RANK = {"viewer": 0, "operator": 1, "engineer": 2}
ROLE_KO = {"operator": "운전원", "engineer": "관리자"}
# 수거 · 알람 리셋을 누르면 그 알람을 본 것으로 보고 PLC에 쓰기 전에 누른 사람 이름으로 먼저 확인(alarm.acked).
# (12-07 시험: 먼저 확인하지 않으면 기록기가 M1963 · M1960 비트만 보고 확인자를 'HMI'로 적음)
PRE_ACK = {"iso_pickup": "a.code = 'HEAT_ISO'", "alarm_reset": "a.code <> 'HEAT_ISO'"}


class Link(P.OpcDirectLink):
    """opc_outside.py의 Link와 같음(여러 번지 한 번에). source를 고를 수 있고, 값을 꺼내다 실패해도 메모리를 풂."""
    def read_many(self, devs, source=None):
        source = P.OPC_DS_CACHE if source is None else source
        with self._lock:
            hs = (ctypes.c_ulong * len(devs))(*[self._item(d)[0] for d in devs])
            st, err = ctypes.POINTER(P._ITEMSTATE)(), ctypes.POINTER(ctypes.c_long)()
            hr = self._call(self._sio, 3, ctypes.c_ulong, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong),
                            ctypes.POINTER(ctypes.POINTER(P._ITEMSTATE)), ctypes.POINTER(ctypes.POINTER(ctypes.c_long)))(
                self._sio, source, len(devs), hs, ctypes.byref(st), ctypes.byref(err))
            if hr not in (0, 1) or not st:
                raise P.LinkError(f"일괄 읽기 실패 0x{hr & 0xFFFFFFFF:08X}")
            out = {}
            try:
                for i, d in enumerate(devs):
                    try:
                        out[d] = self._value(st[i].val) if (err[i] == 0 and st[i].q == P.QUALITY_GOOD) else None
                    finally:
                        ctypes.windll.oleaut32.VariantClear(ctypes.byref(st[i].val))
            finally:
                self._ole32.CoTaskMemFree(st); self._ole32.CoTaskMemFree(err)
            return out

    def write_many(self, pairs):
        if not pairs: return []
        with self._lock:
            hs = (ctypes.c_ulong * len(pairs))(); vs = (P._VARIANT * len(pairs))()
            for i, (d, value) in enumerate(pairs):
                h, vt = self._item(d); hs[i] = h; vt = vt if vt in P._VT_FMT else 2; vs[i].vt = vt
                fmt = P._VT_FMT[vt]
                v = (-1 if value else 0) if vt == 11 else (int(value) & {"<H": 0xFFFF, "<I": 0xFFFFFFFF, "<B": 0xFF}[fmt] if fmt in ("<H", "<I", "<B") else int(value))
                P.struct.pack_into(fmt, vs[i].v, 0, v)
            err = ctypes.POINTER(ctypes.c_long)()
            hr = self._call(self._sio, 4, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(P._VARIANT),
                            ctypes.POINTER(ctypes.POINTER(ctypes.c_long)))(self._sio, len(pairs), hs, vs, ctypes.byref(err))
            bad = [pairs[i][0] for i in range(len(pairs)) if err and err[i]] if err else [d for d, _ in pairs]
            if err: self._ole32.CoTaskMemFree(err)
            return bad


def b(v):
    return None if v is None else (1 if (v is True or (isinstance(v, (int, float)) and v != 0)) else 0)


# ── 상태 ────────────────────────────────────────────────────
S = {"link": None, "opc_err": None, "remote": False, "remote_by": None, "remote_at": None,
     "relay": None, "relay_at": 0.0, "fail": {}, "started": time.time()}
TOKENS = {}                                                            # 토큰 → {user, role, name, exp}


def link():
    if S["link"] is None:
        S["link"] = Link(device="CSIM", source=P.OPC_DS_CACHE)
    return S["link"]


def drop_link():
    l, S["link"] = S["link"], None
    if l is not None:
        try:
            l.close()                                                  # 끊길 때마다 MX OPC에 그룹이 남지 않게
        except Exception:
            pass


def read(devs, device=False):
    try:
        v = link().read_many(devs, P.OPC_DS_DEVICE if device else P.OPC_DS_CACHE)
        S["opc_err"] = None
        return v
    except Exception as e:                                             # MX OPC가 끊기면 다음 요청에 다시 붙음
        S["opc_err"] = str(e)[:200]; drop_link()
        return None


def write(pairs):
    try:
        return link().write_many(pairs)
    except Exception as e:
        S["opc_err"] = str(e)[:200]; drop_link()
        return [d for d, _ in pairs]


def relay_ok():
    if time.time() - S["relay_at"] > 10:
        try:
            with socket.create_connection(RELAY, timeout=0.5):
                S["relay"] = True
        except OSError:
            S["relay"] = False
        S["relay_at"] = time.time()
    return S["relay"]


# ── 사람 · 기록 ─────────────────────────────────────────────
def operators():
    try:
        return json.load(open(OPS_FILE, encoding="utf-8"))["operators"]
    except (OSError, ValueError, KeyError):
        return {}


def pin_ok(rec, pin):
    if "pin_sha256" not in rec:
        return False                                                   # 원문 PIN은 받지 않음(해시만)
    return secrets.compare_digest(hashlib.sha256((rec.get("salt", "") + pin).encode()).hexdigest(), rec["pin_sha256"])


DBF = os.path.join(H, "scada_commands.db")
_db = sqlite3.connect(DBF, timeout=5)
_db.execute("""CREATE TABLE IF NOT EXISTS cmd_log (id INTEGER PRIMARY KEY, at TEXT, who TEXT, role TEXT, kind TEXT, cmd TEXT,
               label TEXT, result TEXT, detail TEXT, before TEXT, after TEXT, event_id TEXT)""")
_db.commit()


def sql_lit(s):
    return "NULL" if s is None else "'" + str(s).replace("'", "''") + "'"


def pg(sql, role=True):
    """psql 한 번. (성공, 출력, 오류). psql이 없거나 DB가 꺼져도 예외를 밖으로 내지 않음"""
    if not USE_DB:
        return False, "", "DB 끔(--no-db)"
    try:
        r = subprocess.run([PSQL, "-X", "-q", "-t", "-A", "-F", "\t", "-v", "ON_ERROR_STOP=1", "-d", DSN],
                           input=(f"SET ROLE {ROLE};\n" if role else "") + sql + "\n", capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=dict(os.environ, PGCLIENTENCODING="UTF8"), timeout=10)
    except (OSError, subprocess.SubprocessError) as e:
        return False, "", f"psql 실행 실패: {e}"[:200]
    if r.returncode != 0:
        return False, r.stdout, (r.stderr.strip()[-200:] or f"psql {r.returncode}")
    return True, r.stdout, None


def sqlite_log(row):
    try:
        cur = _db.execute("INSERT INTO cmd_log (at, who, role, kind, cmd, label, result, detail, before, after, event_id) "
                          "VALUES (?,?,?,?,?,?,?,?,?,?,?)", row)
        _db.commit()
        return cur.lastrowid
    except sqlite3.Error as e:
        print("SQLite 기록 실패", e, flush=True)
        return None


def latest_run_sql():
    return "(SELECT max(run_id) FROM sim_run WHERE line = '2B')"


def record(who, role, kind, cmd, label, result, detail="", before=None, after=None, station="2B-LINE", run="latest"):
    """SQLite에 먼저 한 줄 → 공유 DB event_log hmi.command 한 줄(08_event_projection '그 밖 hmi.command → event_log에만')"""
    eid = str(uuid.uuid4())
    at = time.strftime("%Y-%m-%d %H:%M:%S")
    rid = sqlite_log((at, who, role, kind, cmd, label, result, detail,
                      json.dumps(before, ensure_ascii=False) if before else None, json.dumps(after, ensure_ascii=False) if after else None, None))
    payload = {"via": "scada", "kind": kind, "cmd": cmd, "label": label, "by": who, "role": role, "result": result, "detail": detail}
    run_sql = latest_run_sql() if run == "latest" else ("NULL" if run is None else str(int(run)))
    ok, _, err = pg("INSERT INTO event_log (event_id, source, station_code, event_type, entity_id, run_id, payload, occurred_at, api_client)\n"
                    f"VALUES ({sql_lit(eid)}, '2B', {sql_lit(station)}, 'hmi.command', NULL, {run_sql}, "
                    f"{sql_lit(json.dumps(payload, ensure_ascii=False))}::jsonb, now(), '');")
    if rid is not None:
        try:
            _db.execute("UPDATE cmd_log SET event_id = ?, detail = ? WHERE id = ?",
                        (eid if ok else None, detail + ("" if ok else f" · DB 기록 실패: {err}"), rid))
            _db.commit()
        except sqlite3.Error:
            pass
    print(f"[{at}] {who}({role}) {kind} {label}: {result} {detail}" + ("" if ok else f" · DB 기록 실패 {err}"), flush=True)
    return err


def pre_ack(sess, name):
    cond = PRE_ACK.get(name)
    if not cond or not USE_DB:
        return 0, None
    # entity_id = 그 알람을 만든 사건의 팩 · 셀 번호(battery-db 08 12/1 판: 같은 entity 알람을 먼저 고름)
    ok, out, err = pg("WITH ins AS (INSERT INTO event_log (event_id, source, station_code, event_type, entity_id, run_id, payload, occurred_at, api_client)\n"
                      "SELECT gen_random_uuid(), '2B', coalesce(a.station_code, '2B-LINE'), 'alarm.acked', re.entity_id, a.run_id, "
                      f"jsonb_build_object('code', a.code, 'by', {sql_lit(sess['user'])}, 'via', 'scada', 'with', {sql_lit(name)}), now(), '' "
                      "FROM alarm a LEFT JOIN event_log re ON re.event_id = a.event_id "
                      f"WHERE a.run_id = {latest_run_sql()} AND a.acked_at IS NULL AND a.cleared_at IS NULL AND {cond} "
                      "RETURNING 1) SELECT count(*) FROM ins;")
    if not ok:
        return 0, err
    last = out.strip().splitlines()[-1] if out.strip() else "0"
    return (int(last) if last.isdigit() else 0), None


# ── 세션 · 모드 ─────────────────────────────────────────────
def sweep():
    """만료된 토큰을 지우고, 로그인한 사람이 아무도 없는데 원격이면 현장으로 되돌림"""
    now = time.time()
    for t in [t for t, s in TOKENS.items() if s["exp"] <= now]:
        s = TOKENS.pop(t)
        record(s["user"], s["role"], "login", "expire", "자동 로그아웃", "완료", f"{SESSION_S // 60}분 동안 조작 없음", run=None)
    if S["remote"] and not TOKENS:
        S["remote"], S["remote_by"], S["remote_at"] = False, "자동", time.strftime("%H:%M:%S")
        record("system", "-", "mode", "local", "현장 모드", "완료", "로그인한 사람이 없어 자동으로 현장")


# ── 명령 ────────────────────────────────────────────────────
def run_cmd(sess, name):
    c = CMDS.get(name)
    if not c:
        return 400, {"ok": False, "msg": "없는 명령"}
    who, role = sess["user"], sess["role"]
    if RANK.get(role, 0) < RANK[c["role"]]:
        record(who, role, "command", name, c["label"], "거부", "권한 없음(" + ROLE_KO[c["role"]] + " 필요)")
        return 403, {"ok": False, "msg": f"{ROLE_KO[c['role']]} 권한이 필요합니다"}
    if not S["remote"]:
        record(who, role, "command", name, c["label"], "거부", "현장 모드")
        return 409, {"ok": False, "msg": "현장 모드입니다. 원격으로 바꾼 뒤 조작하세요"}
    devs = sorted({d for d, _, _ in c["need"]} | {c["check"][0]})
    before = read(devs, device=True)
    if before is None and c["need"]:
        record(who, role, "command", name, c["label"], "실패", "PLC 읽기 실패: " + str(S["opc_err"]))
        return 503, {"ok": False, "msg": "PLC(MX OPC)에 연결되지 않습니다"}
    before = before or {}
    why = []
    for d, want, msg in c["need"]:
        v = before.get(d)
        if v is None:
            why.append(f"{d} 값을 읽지 못함")
        elif b(v) != want:
            why.append(msg)
    if why:
        record(who, role, "command", name, c["label"], "거부", "인터록: " + ", ".join(why), before)
        return 409, {"ok": False, "msg": "인터록: " + ", ".join(why), "before": before}
    n_ack, ack_err = pre_ack(sess, name)
    ack_note = (f" · 알람 {n_ack}건 먼저 확인" if n_ack else "") + (f" · 알람 확인 기록 실패: {ack_err[:80]}" if ack_err else "")
    bad = write(c["write"])
    if bad:
        record(who, role, "command", name, c["label"], "실패", f"쓰기 실패 {bad}" + ack_note, before)
        return 500, {"ok": False, "msg": f"PLC 쓰기 실패 {bad}" + ack_note}
    dev, want, wait = c["check"]
    t0 = time.time(); after = None
    while time.time() - t0 < wait:
        time.sleep(0.25)
        after = read([dev], device=True) or {}
        if b(after.get(dev)) == want and (name not in ("start", "stop") or time.time() - t0 >= 1.0):
            break                                                       # 시작 · 정지는 1초 동안 유지되는지까지 봄
    ok = after is not None and b(after.get(dev)) == want
    ms = int((time.time() - t0) * 1000)
    detail = (f"{dev} → {want} 확인 {ms} ms" if ok else f"{dev}가 {wait:.0f}초 안에 {want}이 안 됨(지금 {after.get(dev) if after else '?'})") + ack_note
    record(who, role, "command", name, c["label"], "완료" if ok else "확인 안 됨", detail, before, after)
    done = c["label"] if c["label"].endswith("완료") else c["label"] + " 완료"
    return 200, {"ok": ok, "msg": done if ok else f"{c['label']}: PLC 처리 확인 안 됨", "detail": detail}


def alarm_ack(sess, alarm_id):
    """공유 DB 알람 확인(ISA-18.2 '확인' = 사람이 봤다는 기록). PLC 알람을 끄는 것은 '알람 리셋'(M1960).
    battery-db 08(12/1 판)은 같은 운전 · 같은 코드의 열린 알람 중 '알람을 만든 사건과 entity_id(팩 · 셀)가 같은 것 → 가장 최근 것'을
    확인한다. 그래서 누른 알람의 entity_id를 같이 보내고, 같은 entity의 더 새 알람이 있을 때만 그것부터 확인하게 함."""
    try:
        aid = int(alarm_id)
    except (TypeError, ValueError):
        return 400, {"ok": False, "msg": "알람 번호가 없습니다"}
    if not USE_DB:
        return 503, {"ok": False, "msg": "DB 끔"}
    ok, out, err = pg("SELECT a.run_id, a.code, coalesce(a.station_code, '2B-LINE'), a.message, coalesce(re.entity_id, ''), "
                      "(SELECT count(*) FROM alarm b LEFT JOIN event_log rb ON rb.event_id = b.event_id "
                      " WHERE b.run_id IS NOT DISTINCT FROM a.run_id AND b.code = a.code AND rb.entity_id IS NOT DISTINCT FROM re.entity_id "
                      " AND b.acked_at IS NULL AND b.cleared_at IS NULL AND (b.raised_at, b.id) > (a.raised_at, a.id)) "
                      f"FROM alarm a JOIN sim_run r USING (run_id) LEFT JOIN event_log re ON re.event_id = a.event_id "
                      f"WHERE a.id = {aid} AND r.line = '2B' AND a.acked_at IS NULL AND a.cleared_at IS NULL;")
    if not ok:
        return 503, {"ok": False, "msg": "DB 읽기 실패: " + (err or "")[:120]}
    row = out.strip().split("\t") if out.strip() else None
    if not row or len(row) < 6:
        return 404, {"ok": False, "msg": "확인할 알람이 없습니다(이미 확인했거나 해제됨)"}
    run_id, code, station, message, entity, newer = row[0], row[1], row[2], row[3], row[4] or None, row[5]
    if newer.isdigit() and int(newer) > 0:
        return 409, {"ok": False, "msg": f"같은 대상에 같은 종류({code}) 더 새 알람이 있습니다. 새 알람부터 확인하세요"}
    eid = str(uuid.uuid4())
    ok, _, err = pg("INSERT INTO event_log (event_id, source, station_code, event_type, entity_id, run_id, payload, occurred_at, api_client)\n"
                    f"VALUES ({sql_lit(eid)}, '2B', {sql_lit(station)}, 'alarm.acked', {sql_lit(entity)}, {int(run_id)}, "
                    f"{sql_lit(json.dumps({'code': code, 'by': sess['user'], 'via': 'scada'}, ensure_ascii=False))}::jsonb, now(), '');")
    if not ok:
        sqlite_log((time.strftime("%Y-%m-%d %H:%M:%S"), sess["user"], sess["role"], "alarm_ack", code, "알람 확인", "실패",
                    f"#{aid} DB 쓰기 실패: {err}", None, None, None))
        return 500, {"ok": False, "msg": "DB 쓰기 실패: " + (err or "")[:120]}
    sqlite_log((time.strftime("%Y-%m-%d %H:%M:%S"), sess["user"], sess["role"], "alarm_ack", code, "알람 확인", "완료",
                f"#{aid} {message}", None, None, eid))
    print(f"[{time.strftime('%H:%M:%S')}] {sess['user']} 알람 확인 #{aid} {code}", flush=True)
    return 200, {"ok": True, "msg": f"알람 확인: {message}"}


def status():
    v = read(STATUS) or {}
    if v and any(v.get(d) is None for d in ("X1500", "X1502")):      # 캐시에 아직 없으면 장치에서 한 번
        v.update({k: x for k, x in (read(["X1500", "X1501", "X1502", "X1503"], device=True) or {}).items() if x is not None})
    al = [{"dev": d, "text": t} for d, t in ALARMS.items() if b(v.get(d)) == 1]
    return {"opc": S["opc_err"] is None and any(x is not None for x in v.values()), "opc_err": S["opc_err"], "relay": relay_ok(),
            "plc": {k: v.get(k) for k in STATUS}, "alarms": al,
            "remote": S["remote"], "remote_by": S["remote_by"], "remote_at": S["remote_at"],
            "server_up_s": int(time.time() - S["started"]), "at": time.strftime("%H:%M:%S")}


def log_rows(n=15):
    try:
        cur = _db.execute("SELECT at, who, role, kind, label, result, detail FROM cmd_log ORDER BY id DESC LIMIT ?", (n,))
        return [dict(zip(("at", "who", "role", "kind", "label", "result", "detail"), r)) for r in cur.fetchall()]
    except sqlite3.Error:
        return []


# ── HTTP ────────────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):
    server_version = "scada2b/1"
    timeout = 5                                                        # 열어 두고 안 보내는 연결이 한 줄 서버를 막지 않게

    def log_message(self, *a):
        pass

    def _cors(self):
        o = self.headers.get("Origin")
        if o in ORIGINS:
            self.send_header("Access-Control-Allow-Origin", o)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Token")

    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self._cors()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _origin_ok(self):
        o = self.headers.get("Origin")
        return o is None or o in ORIGINS                               # 다른 웹 페이지에서 보낸 요청은 막음

    def _sess(self, extend):
        sweep()
        s = TOKENS.get(self.headers.get("X-Token", ""))
        if s and extend:
            s["exp"] = time.time() + SESSION_S                         # 조작(POST)할 때만 연장 — 화면이 열려 있기만 해서는 연장 안 됨
        return s

    def do_OPTIONS(self):
        self.send_response(204 if self._origin_ok() else 403)
        self._cors()
        self.send_header("Access-Control-Max-Age", "600")
        self.end_headers()

    def do_GET(self):
        try:
            if not self._origin_ok():
                return self._send(403, {"ok": False})
            p = urlparse(self.path).path
            if p == "/api/status":
                st = status(); s = self._sess(extend=False)
                st["me"] = {"user": s["user"], "name": s["name"], "role": s["role"], "role_ko": ROLE_KO.get(s["role"], s["role"]),
                            "left_s": int(s["exp"] - time.time())} if s else None
                return self._send(200, st)
            if p == "/api/log":
                return self._send(200, {"rows": log_rows()})
            if p == "/api/commands":
                return self._send(200, {k: {"label": c["label"], "role": c["role"]} for k, c in CMDS.items()})
            return self._send(404, {"ok": False})
        except Exception as e:                                         # 한 요청의 오류가 서버를 멈추지 않게
            print("GET 오류", repr(e)[:300], flush=True)
            try:
                return self._send(500, {"ok": False, "msg": "서버 오류: " + str(e)[:120]})
            except Exception:
                pass

    def do_POST(self):
        try:
            return self._post()
        except Exception as e:
            print("POST 오류", repr(e)[:300], flush=True)
            try:
                return self._send(500, {"ok": False, "msg": "서버 오류: " + str(e)[:120]})
            except Exception:
                pass

    def _post(self):
        if not self._origin_ok():
            return self._send(403, {"ok": False})
        p = urlparse(self.path).path
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n else {}
            if not isinstance(body, dict):
                raise ValueError
        except Exception:
            return self._send(400, {"ok": False, "msg": "요청 형식 오류"})
        if p == "/api/login":
            u = str(body.get("user", "")).strip()[:40]; pin = str(body.get("pin", ""))[:40]
            f = S["fail"].get(u, [0, 0])
            if f[0] >= 5 and time.time() - f[1] < 60:
                return self._send(429, {"ok": False, "msg": "5번 틀려 1분 동안 막힘"})
            if f[0] >= 5:
                f = [0, 0]                                             # 1분 지나면 다시 5번
            rec = operators().get(u)
            if not rec or not pin_ok(rec, pin):
                S["fail"][u] = [f[0] + 1, time.time()]
                record(u or "?", "-", "login", "login", "로그인", "실패", "ID 또는 PIN 틀림", run=None)
                return self._send(401, {"ok": False, "msg": "ID 또는 PIN이 맞지 않습니다"})
            S["fail"].pop(u, None)
            t = secrets.token_hex(16)
            TOKENS[t] = {"user": u, "name": rec.get("name", u), "role": rec.get("role", "operator"), "exp": time.time() + SESSION_S}
            record(u, rec.get("role", "operator"), "login", "login", "로그인", "완료", run=None)
            return self._send(200, {"ok": True, "token": t, "user": u, "name": rec.get("name", u), "role": rec.get("role"),
                                    "role_ko": ROLE_KO.get(rec.get("role"), rec.get("role"))})
        s = self._sess(extend=True)
        if not s:
            return self._send(401, {"ok": False, "msg": "로그인이 필요합니다"})
        if p == "/api/logout":
            TOKENS.pop(self.headers.get("X-Token", ""), None)
            record(s["user"], s["role"], "login", "logout", "로그아웃", "완료", run=None)
            sweep()                                                    # 마지막 사람이 나가면 현장으로
            return self._send(200, {"ok": True})
        if p == "/api/mode":
            want = bool(body.get("remote"))
            S["remote"], S["remote_by"], S["remote_at"] = want, s["user"], time.strftime("%H:%M:%S")
            record(s["user"], s["role"], "mode", "remote" if want else "local", "원격 모드" if want else "현장 모드", "완료")
            return self._send(200, {"ok": True, "remote": want})
        if p == "/api/cmd":
            code, res = run_cmd(s, str(body.get("cmd", "")))
            return self._send(code, res)
        if p == "/api/ack":
            code, res = alarm_ack(s, body.get("alarm_id"))
            return self._send(code, res)
        return self._send(404, {"ok": False})


if __name__ == "__main__":
    if not operators():
        print(f"계정 파일이 없습니다: {OPS_FILE} (operators.example.json 참고). 로그인 없이는 조작이 안 됩니다.", flush=True)
    HTTPServer.allow_reuse_address = False                             # Windows에서 같은 포트에 두 번 붙지 않게
    try:
        srv = HTTPServer(("127.0.0.1", PORT), Handler)                 # 한 줄로 처리(OPC COM은 한 스레드에서만)
    except OSError as e:
        print(f"포트 {PORT}를 열 수 없습니다(이미 켜져 있나?): {e}", flush=True)
        sys.exit(2)
    print(f"2B 원격 조작 서버 http://127.0.0.1:{PORT} · 현장 모드로 시작 · DB {'기록' if USE_DB else '끔'} · 계정 {OPS_FILE}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
