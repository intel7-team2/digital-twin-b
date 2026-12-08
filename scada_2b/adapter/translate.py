# -*- coding: utf-8 -*-
"""2B 번역기 (2단계) — 사건 일지(우리 말)를 설정 파일대로 공용 DB 말로 바꿔 보낸다.

  라인 ──(우리 말로 바로 적기)──▶ 사건 일지 outbox_2b.db ──(이 번역기, 뒤에서 따로)──▶ 보낼 곳(지금: 로컬 PG 5434)

- 바꾸는 규칙은 모두 설정 파일(config_*.toml)에서 읽는다: 보낼 곳 · 팩 번호 · 단위 · 스테이션 · 사건 이름 · 알람 코드 · 목적.
- 사건마다 event_log에 event_id(일지와 같은 번호)를 먼저 넣고, 처음 들어간 사건일 때만 post_* · 설비 상태를 고친다
  → 몇 번을 다시 보내도 한 번만 들어간다(battery-db 규칙: 같은 event_id로 다시 보내기).
  기존 행을 고치는 사건(랙 출고 · 출하 · 알람 해제)은 고칠 행이 없으면 오류로 돌려 '실패'에 둔다(조용히 '보냄'이 되지 않게).
- 12-01 2A 방식에 맞춤(팀 확인 필요):
  · 알람은 alarm 표에 직접 쓰지 않는다. event_log에 alarm.raised · alarm.acked · alarm.cleared(payload code · priority · station · what · by)만 넣고
    battery-db 08_event_projection.sql 트리거가 alarm 행을 만든다. 우리 해제 1건 = acked 다음 cleared 2행(cleared는 파생 사건 번호 uuid5(사건 번호/alarm.cleared)).
    트리거가 옮기다 실패하면(event_projection.error) 그 사건을 '실패'로 둔다(조용히 알람이 빠지지 않게).
  · event_log.seq = 운전 안 순번(run.start = 1, 일지 순서대로 빈틈 없이, 해제는 2칸). 다시 보내도 같은 번호 → 06의 v_event_gaps로 빠진 사건이 보인다.
  · 수신 상태는 06의 collector_health에 30초마다 1행(2A 수집기와 같은 표 · 같은 끊김 기준 90초).
  · 보낼 곳에 06 · 08이 없으면 시작하지 않는다.
- 보낼 곳에는 한 번 접속해서 계속 쓴다(psql 하나를 띄워 둠 — battery-db server.md '연결은 한 번 열어서 계속 쓴다').
- 오류는 번호(SQLSTATE)로 나눈다: 연결 · 서버 자원 · 권한 · 시간 초과 = '보낼 곳 문제' → 기다렸다 다시(사건은 일지에 그대로, 라인은 영향 없음),
  그 밖 = '형식 문제' → 그 사건만 '실패'로 두고 나머지는 계속(설정을 고친 뒤 --retry-failed).
- 비밀번호는 명령줄에 넣지 않는다(접속 정보에서 떼어 PGPASSWORD로만 넘김 — 프로세스 목록에 안 보이게).

사용
  py -3.12 translate.py config_local.toml                  밀린 사건을 다 보내고 끝
  py -3.12 translate.py config_local.toml --follow         계속 보냄(Ctrl+C로 끝). --until-end <이름>: 그 운전이 끝나고 다 보내면 끝
  py -3.12 translate.py config_local.toml --status         운전별 보냄 · 밀림 · 실패 수
  py -3.12 translate.py config_local.toml --show 5         밀린 사건 5건을 '우리 말 → 공용 DB 말'로 보여 주기만(보내지 않음)
  py -3.12 translate.py config_local.toml --resend         이 보낼 곳의 '보냄' 표시를 지우고 처음부터(중복은 event_id가 막음)
  py -3.12 translate.py config_local.toml --retry-failed   실패 표시만 지우고 다시
"""
import argparse, datetime as dt, json, os, queue, re, subprocess, sys, threading, time, tomllib
from urllib.parse import urlsplit, urlunsplit
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outbox import open_outbox, event_id, get_meta, OUTBOX, NS
import uuid

KST = dt.timezone(dt.timedelta(hours=9))
# 보낼 곳 문제(기다렸다 다시): 08 연결 · 40 교착/직렬화 · 53 자원 부족 · 55 잠금 · 57 관리자 중단/시간 초과 · 58 시스템 · XX 내부 · 25006 읽기 전용 · 42501 권한
DEST_CLASSES = ("08", "40", "53", "55", "57", "58", "XX")
DEST_CODES = ("25006", "42501")


class ConnLost(Exception):
    """보낼 곳 문제(서버 꺼짐 · 터널 끊김 · 자원 · 권한 · 시간 초과) — 사건은 일지에 그대로, 나중에 다시"""


def dec(b):
    """psql 문구: 서버 오류는 UTF-8, psql 자체 문구(접속 실패 · '위치' 같은 머리말)는 윈도 한국어 코드(cp949)"""
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("cp949", "replace")


def split_password(dsn):
    """접속 정보에서 비밀번호를 떼어 냄 → (비밀번호 없는 접속 정보, 비밀번호). 'k=v ...' 꼴과 postgresql:// 꼴 모두."""
    if dsn.startswith(("postgres://", "postgresql://")):
        u = urlsplit(dsn)
        if u.password is None:
            return dsn, None
        host = u.hostname + (f":{u.port}" if u.port else "")
        net = (f"{u.username}@" if u.username else "") + host
        return urlunsplit((u.scheme, net, u.path, u.query, u.fragment)), u.password
    m = re.search(r"(?:^|\s)password\s*=\s*('(?:[^'\\]|\\.)*'|\S+)", dsn)
    if not m:
        return dsn, None
    pw = m.group(1)
    if pw.startswith("'"):
        pw = re.sub(r"\\(.)", r"\1", pw[1:-1])
    return (dsn[:m.start()] + dsn[m.end():]).strip(), pw


# ── 보낼 곳: psql 하나를 띄워 두고 계속 씀 ───────────────────────────────────
def find_psql(configured=None):
    """psql 위치: 환경 변수 SCADA2B_PSQL → 설정 파일 [dest] psql(그 파일이 있을 때) → PATH의 psql (12-08: 다른 PC에서도 받아서 쓰게)"""
    import shutil
    for c in (os.environ.get("SCADA2B_PSQL"), configured, shutil.which("psql")):
        if c and (os.path.isfile(c) or shutil.which(c)):
            return c
    sys.exit("[번역기] psql을 찾지 못함 — PostgreSQL bin 폴더를 PATH에 넣거나 환경 변수 SCADA2B_PSQL에 psql.exe 위치를 주세요")


class PsqlSession:
    def __init__(self, d):
        self.psql = find_psql(d.get("psql"))
        dsn = os.environ.get(d["dsn_env"], "") if d.get("dsn_env") else d["dsn"]
        if not dsn:
            sys.exit(f"[번역기] 환경 변수 {d.get('dsn_env')}에 접속 정보가 없음")
        self.dsn, self.password = split_password(dsn)
        self.role = d.get("set_role")          # 로컬 시험: 공용 DB와 같은 권한(writer_2b)으로 넣어 보기
        self.p, self.q, self.n = None, None, 0

    def close(self):
        if self.p:
            try:
                self.p.kill()
            except OSError:
                pass
        self.p = None

    def _start(self):
        env = {**os.environ, "PGCLIENTENCODING": "UTF8", "PGCONNECT_TIMEOUT": "5"}
        if self.password:
            env["PGPASSWORD"] = self.password
        try:
            self.p = subprocess.Popen([self.psql, "-X", "-q", "-A", "-t", "-v", "VERBOSITY=verbose", "-d", self.dsn],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        except OSError as e:
            raise ConnLost(f"psql 실행 못 함: {e}")
        self.q = queue.Queue()
        threading.Thread(target=lambda p, q: [q.put(x) for x in iter(p.stdout.readline, b"")] + [q.put(None)],
                         args=(self.p, self.q), daemon=True).start()
        state, out, err = self._exec("SET statement_timeout = '60s';" + (f" SET ROLE {self.role};" if self.role else ""), tx=False)
        if state:
            self.close()
            raise ConnLost(err)

    def _exec(self, sql, tx=True, timeout=120):
        self.n += 1
        mark = f"__2B_END_{self.n}__"
        sql = sql.rstrip()
        if not sql.endswith(";"):          # ';'가 없으면 psql이 문장을 쥐고 있다가 끝 표시(\echo)부터 내보냄 → 결과가 다음 번에 섞임
            sql += ";"
        body = (f"BEGIN;\n{sql}\nCOMMIT;\n" if tx else sql + "\n") + f"\\echo {mark}\n"
        try:
            self.p.stdin.write(body.encode("utf-8"))
            self.p.stdin.flush()
        except (OSError, ValueError) as e:
            self.close()
            raise ConnLost(f"psql 끊김: {e}")
        lines, deadline = [], time.time() + timeout
        while True:
            try:
                raw = self.q.get(timeout=max(0.1, deadline - time.time()))
            except queue.Empty:
                self.close()
                raise ConnLost(f"응답 시간 초과({timeout}초)")
            if raw is None:
                self.close()
                raise ConnLost(" / ".join(l for l in lines if l.strip())[-300:] or "psql이 끝남(연결 끊김)")
            line = dec(raw).rstrip("\r\n")
            if line == mark:
                break
            lines.append(line)
        m = next((re.search(r"(?:ERROR|FATAL):\s+([0-9A-Z]{5}):\s*(.*)", l) for l in lines if re.search(r"(?:ERROR|FATAL):", l)), None)
        if m:
            return m.group(1), lines, f"{m.group(1)} {m.group(2)}"
        if any("ERROR:" in l or "FATAL:" in l for l in lines):
            return "?????", lines, next(l for l in lines if "ERROR:" in l or "FATAL:" in l)
        return None, lines, ""

    def run(self, sql, tx=True):
        """→ (None, 출력 줄) 성공 · ('형식', 오류) 형식 문제. 보낼 곳 문제는 ConnLost."""
        if self.p is None or self.p.poll() is not None:
            self._start()
        state, lines, err = self._exec(sql, tx)
        if state is None:
            return None, lines
        if state.startswith(DEST_CLASSES) or state in DEST_CODES:
            raise ConnLost(err)
        return "형식", err


# ── 바꾸는 규칙(설정 파일을 읽어서) ─────────────────────────────────────────
def lit(x):
    if x is None:
        return "NULL"
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, (int, float)):
        return str(x)
    return "'" + str(x).replace("'", "''") + "'"


def do_block(body, declare=""):
    """DO 블록. 내용에 같은 꼬리표가 있으면 다른 꼬리표로(값 안의 $ev$ 때문에 깨지지 않게)."""
    tag, i = "$ev$", 0
    while tag in body:
        i += 1
        tag = f"$ev{i}$"
    return f"DO {tag} DECLARE v_n integer;{declare} BEGIN\n{body}\nEND {tag};"


OFF_KINDS = ("plc.alarm_off", "heat.alarm_off")   # 해제 1건 = event_log 2행(alarm.acked → alarm.cleared)


def derived_id(eid, what):
    """파생 사건 번호(해제의 두 번째 행) — 일지 사건 번호에서 정해지므로 다시 보내도 같다"""
    return str(uuid.uuid5(NS, f"{eid}/{what}"))


class Rules:
    def __init__(self, cfg):
        self.c = cfg
        off = cfg["units"]["source_offset"]
        sign = 1 if off[0] == "+" else -1
        hh, mm = off[1:].split(":")
        self.tz = dt.timezone(sign * dt.timedelta(hours=int(hh), minutes=int(mm)))
        self.client = cfg["run"].get("api_client") or None   # 직접 SQL이면 비움(battery-db 05_api.sql)

    def utc(self, at):
        t = dt.datetime.fromisoformat(at).replace(tzinfo=self.tz).astimezone(dt.timezone.utc)
        return lit(t.strftime("%Y-%m-%d %H:%M:%S+00")) + "::timestamptz"

    def pack_id(self, run_id, pack):
        return self.c["ids"]["pack"].format(run=run_id, pack=pack)

    def ir(self, v):
        """우리 기록(0.01 mΩ 정수) → 보낼 곳 단위. uohm = µΩ 정수(12-01) · x100 = 그대로 · mohm = mΩ 정수"""
        mode = self.c["units"]["ir"]
        return v if mode == "x100" else v * 10 if mode == "uohm" else round(v / 100)

    def st(self, key):
        return self.c["stations"][key]

    def st_name(self, code):
        return self.c.get("station_names", {}).get(code, code)

    def etype(self, kind):
        return self.c["event_types"][kind]

    @staticmethod
    def rows(kind):
        """사건 1건이 event_log에 만드는 행 수 — 운전 안 순번(seq)을 일지에서 미리 정하려고. 해제는 acked + cleared 2행"""
        return 2 if kind in OFF_KINDS else 1

    @staticmethod
    def strict(what):
        """바로 앞 UPDATE가 고친 행이 없으면 오류(P0002) → 이 사건은 '실패'로, 앞 사건을 고쳐 다시 보내면 같이 들어감"""
        return [f"GET DIAGNOSTICS v_n = ROW_COUNT;",
                f"IF v_n = 0 THEN RAISE EXCEPTION '2B 번역기: 고칠 행 없음 — %', {lit(what)} USING ERRCODE = 'P0002'; END IF;"]

    @staticmethod
    def projected(eid, already_acked=None):
        """08 트리거가 이 행을 alarm 표로 옮겼는지. 못 옮겼으면(event_projection.error) 오류(P0003) → 이 사건은 '실패'(조용히 알람이 빠지지 않게).
        already_acked=(run, code): 해제 앞 행(alarm.acked)용. 조작 화면에서 먼저 '확인'한 알람이면 08(12/1판)이 확인을 건너뜀
        ('skip: no open alarm') → 같은 운전 · 코드에 확인된 채 열린 알람이 있으면 통과(12-07 운전 #57에서 발견). 뒤 cleared는 그대로 엄격히 봄"""
        ok = f"SELECT 1 FROM event_projection WHERE event_id = {lit(eid)} AND target = 'alarm' AND error IS NULL"
        if already_acked:
            run, code = already_acked
            ok = (f"{ok}) AND NOT (EXISTS (SELECT 1 FROM event_projection WHERE event_id = {lit(eid)} AND target = 'skip: no open alarm' AND error IS NULL)"
                  f" AND EXISTS (SELECT 1 FROM alarm WHERE run_id = {run} AND code = {lit(code)} AND cleared_at IS NULL AND acked_at IS NOT NULL)")
        return [f"IF NOT EXISTS ({ok}) THEN",
                f"  RAISE EXCEPTION '2B 번역기: 알람이 alarm 표로 옮겨지지 않음(08 트리거) — %', "
                f"coalesce((SELECT coalesce(error, target) FROM event_projection WHERE event_id = {lit(eid)}), '옮긴 기록 없음') USING ERRCODE = 'P0003';",
                "END IF;"]

    def log_row(self, eid, station, etype, P, run, payload, A, seq):
        """event_log 1행(같은 사건 번호면 넣지 않음). 둘째 줄(VALUES) 끝은 api_client"""
        return ("INSERT INTO event_log (event_id, source, station_code, event_type, entity_id, run_id, payload, occurred_at, seq, api_client)\n"
                f"VALUES ({lit(eid)}, {lit(self.c['run']['line'])}, {lit(station)}, {lit(etype)}, {P}, {run}, "
                f"{lit(json.dumps(payload, ensure_ascii=False))}::jsonb, {A}, {lit(seq)}, {lit(self.client)})\n"
                "ON CONFLICT (event_id) DO NOTHING;")

    def state_sql(self, run, state, A):
        """설비 상태 한 칸. 지난 운전을 나중에 넣는 중이면(더 나중 상태가 열려 있음) 지금 열린 상태는 건드리지 않고 닫힌 구간으로만."""
        L = lit(self.st("line"))
        return [f"UPDATE equipment_state SET ended_at = GREATEST(started_at, {A}) WHERE id = (SELECT id FROM equipment_state "
                f"WHERE station_code = {L} AND run_id = {run} ORDER BY started_at DESC, id DESC LIMIT 1) AND (ended_at IS NULL OR ended_at < {A});",
                f"IF EXISTS (SELECT 1 FROM equipment_state WHERE station_code = {L} AND ended_at IS NULL AND started_at > {A}) THEN",
                f"  INSERT INTO equipment_state (station_code, run_id, state, started_at, ended_at) VALUES ({L}, {run}, {lit(state)}, {A}, {A});",
                "ELSE",
                f"  UPDATE equipment_state SET ended_at = GREATEST(started_at, {A}) WHERE station_code = {L} AND ended_at IS NULL;",
                f"  INSERT INTO equipment_state (station_code, run_id, state, started_at) VALUES ({L}, {run}, {lit(state)}, {A});",
                "END IF;"]

    def run_start(self, ev, seq=1):
        """운전 시작: sim_run 한 줄 + event_log(순번 1). 공용 DB 운전 번호(run_id)를 'RUNID=' 줄로 돌려받는다."""
        _, eid, run_key, kind, pack, at, data = ev
        c, d = self.c, json.loads(data)
        purpose = c["purpose"].get(d.get("purpose") or "", d.get("purpose") or "test")
        note = f"사건 일지 {run_key}" + (f" · {d['note']}" if d.get("note") else "")
        body = "\n".join([
            f"IF NOT EXISTS (SELECT 1 FROM event_log WHERE event_id = {lit(eid)}) THEN",
            f"  INSERT INTO sim_run (line, purpose, scene_version, ladder_version, started_at, note, api_client)",
            f"  VALUES ({lit(c['run']['line'])}, {lit(purpose)}, {lit(d.get('scene'))}, {lit(d.get('ladder'))}, {self.utc(at)}, {lit(note)}, {lit(self.client)})",
            "  RETURNING run_id INTO v_run;",
            "  " + self.log_row(eid, self.st("line"), self.etype(kind), "NULL", "v_run", d, self.utc(at), seq),
            "END IF;"])
        return do_block(body, " v_run integer;") + f"\nSELECT 'RUNID=' || run_id FROM event_log WHERE event_id = {lit(eid)};"

    def alarm_off(self, eid, station, P, run, code, by, A, seq, what):
        """해제(우리 1건): 앞 행 alarm.acked는 이미 넣음 → 열린 알람이 있는지 확인 → alarm.cleared(파생) → 둘 다 옮겨졌는지 확인.
        08 트리거는 '같은 운전 · 같은 코드의 가장 최근 열린 알람'을 닫는다(행 번호로 고르지 않음)."""
        clr = derived_id(eid, "alarm.cleared")
        nxt = seq + 1 if seq is not None else None
        return ([f"IF NOT EXISTS (SELECT 1 FROM alarm WHERE run_id = {run} AND code = {lit(code)} AND cleared_at IS NULL) THEN",
                 f"  RAISE EXCEPTION '2B 번역기: 고칠 행 없음 — %', {lit(what)} USING ERRCODE = 'P0002';",
                 "END IF;"]
                + self.projected(eid, already_acked=(run, code))
                + [self.log_row(clr, station, self.etype("alarm.clear"), P, run, {"code": code, "by": by, "acked_event": eid}, A, nxt)]
                + self.projected(clr))

    def event(self, ev, run, seq=None):
        """사건 1건 → SQL. event_log에 처음 들어갈 때만(IF FOUND) 나머지 표를 고친다. 보내지 않을 사건이면 None.
        seq = 이 사건의 운전 안 순번(해제는 seq · seq+1 두 칸)."""
        _, eid, run_key, kind, pack, at, data = ev
        c, d = self.c, json.loads(data)
        A = self.utc(at)
        P = lit(self.pack_id(run, pack)) if pack is not None else "NULL"
        al = c["alarm"]
        payload = dict(d)
        body, station, etype = [], self.st("line"), self.etype(kind)
        if kind == "line.state":
            # 공용 DB 말로 같은 상태가 이어지면(비상정지 → 정지 = stopped → stopped) 새 줄을 만들지 않음
            stt = c["line_states"][d["state"]]
            body = [f"IF NOT EXISTS (SELECT 1 FROM equipment_state WHERE station_code = {lit(self.st('line'))} AND run_id = {run} "
                    f"AND ended_at IS NULL AND state = {lit(stt)}) THEN"] + ["  " + b for b in self.state_sql(run, stt, A)] + ["END IF;"]
        elif kind in ("plc.alarm", "plc.alarm_off"):
            # 알람은 event_log만 — alarm 행은 08 트리거가 만든다(2A와 같은 길). message = '<station> · <what>'
            pa = c["plc_alarms"][d["bit"]]
            station = self.st(pa["station"])
            if kind == "plc.alarm":
                payload = {**d, "code": pa["code"], "priority": pa["priority"], "station": self.st_name(station), "what": f"{d['name']} ({d['bit']})"}
                body = self.projected(eid)
            else:
                payload = {**d, "code": pa["code"]}
                body = self.alarm_off(eid, station, P, run, pa["code"], d["by"], A, seq, f"알람 {d['bit']} {d['on_at']}")
        elif kind == "heat.alarm":
            station = self.st("rack_in")
            payload = {**d, "code": al["code"], "priority": al["priority"], "station": al["station"],
                       "what": al["message"].format(temp=d["temp_x10"] / 10, pack=pack), "pack": pack}
            body = self.projected(eid)
        elif kind == "heat.alarm_off":
            station = self.st("rack_in")
            by = al["acked_by"] if d.get("how") == "hmi" else al["acked_by_run_end"]
            payload = {**d, "code": al["code"], "by": by, "pack": pack}
            body = self.alarm_off(eid, station, P, run, al["code"], by, A, seq, f"발열 알람 {self.pack_id(run, pack)}")
        elif kind == "pack.handoff":
            station = self.st("handoff")
            body = [f"INSERT INTO post_pack (pack_id, run_id, plc_no, pack_type, handoff_mv, registered_at) VALUES ({P}, {run}, {pack}, {d['cells']}, {lit(d['mv'])}, {A}) ON CONFLICT (pack_id) DO NOTHING;"]
        elif kind == "pack.stored":
            station = self.st("rack_in")
            body = [f"INSERT INTO post_storage (pack_id, rack_slot, stored_at, storage_temp_x10, hot) VALUES ({P}, {d['slot']}, {A}, {lit(d.get('temp_x10'))}, {lit(bool(d.get('hot')))});"]
        elif kind == "pack.retrieved":
            station = self.st("rack_out")
            body = [f"UPDATE post_storage SET retrieved_at = GREATEST(stored_at, {A}), retrieved_est = {lit(bool(d.get('approx')))} WHERE pack_id = {P} AND retrieved_at IS NULL;"] \
                + self.strict(f"랙 보관 {self.pack_id(run, pack)}")
        elif kind == "pack.measured":
            station = self.st(f"station{d['station']}")
            col = c["units"]["ir_column"]
            payload = {k: v for k, v in d.items() if k != "ir_x100"}
            payload[col] = self.ir(d["ir_x100"])          # payload도 보낼 곳 단위로(µΩ)
            if d["station"] in c["codes"]["test_stations"]:
                # 판정 기준: 검사 시각에 유효했던 기준(보낼 때 최신이 아님)
                crit = (f"(SELECT id FROM post_criteria WHERE pack_type = {d['cells']} AND valid_from <= {A} "
                        f"ORDER BY valid_from DESC, id DESC LIMIT 1)")
                body = [f"INSERT INTO post_test (pack_id, station_code, attempt, dv_mv, {col}, temp_x10, verdict, criteria_id, measured_at) "
                        f"VALUES ({P}, {lit(station)}, {d['attempt']}, {d['dv_mv']}, {self.ir(d['ir_x100'])}, {d['temp_x10']}, {d['verdict']}, {crit}, {A}) ON CONFLICT (pack_id, attempt) DO NOTHING;"]
            else:
                etype = self.etype("pack.heat")
        elif kind == "pack.result":
            station = self.st(f"station{d['station']}")
            cause = c["codes"]["iso_cause"] if d["result"] == "ISO" else d.get("cause")
            body = [f"INSERT INTO post_result (pack_id, result, ng_cause, decided_at) VALUES ({P}, {lit(d['result'])}, {lit(cause)}, {A}) ON CONFLICT (pack_id) DO NOTHING;"]
        elif kind == "pack.out":
            station = self.st({"GOOD": "good_out", "NG": "ng_out", "ISO": "iso_out"}[d["result"]])
            body = [f"UPDATE post_result SET out_station = {lit(station)}, out_at = {A} WHERE pack_id = {P} AND out_at IS NULL;"] \
                + self.strict(f"판정 {self.pack_id(run, pack)}")
        elif kind == "line.count_extra":
            station = self.st({"GOOD": "good_out", "NG": "ng_out", "ISO": "iso_out"}[d["result"]])
        elif kind == "rfid.fail":
            station = self.st({1: "handoff", 2: "station1", 3: "station2"}.get(d.get("station"), "line"))
        elif kind == "run.end":
            # 열린 발열 알람은 일지가 운전 끝에 heat.alarm_off로 닫음(12-01 — 예전엔 여기서 alarm 표를 직접 고침)
            body = [f"UPDATE sim_run SET ended_at = GREATEST(started_at, {A}) WHERE run_id = {run} AND ended_at IS NULL;"] \
                + self.state_sql(run, "idle", A)
        # batch.end 는 event_log만
        lines = "\n".join("  " + b for b in body)
        return do_block(self.log_row(eid, station, etype, P, run, payload, A, seq) + f"\nIF FOUND THEN\n{lines}\nEND IF;")


# ── 보내기 ────────────────────────────────────────────────────────────────
class Sender:
    def __init__(self, cfg, ob):
        self.cfg, self.ob, self.name = cfg, ob, cfg["name"]
        self.rules, self.dest, self.runs = Rules(cfg), PsqlSession(cfg["dest"]), {}
        self.last_sent, self.last_report, self.report_ok, self.kinds = None, 0.0, True, {}
        self.started = dt.datetime.now(dt.timezone.utc)      # collector_health.started_at(아래 수는 이때부터 누적)
        self.polls, self.sent_total, self.checked = 0, 0, False

    def check_dest(self):
        """보낼 곳에 battery-db 06(collector_health) · 08(event_projection 트리거)이 있는지 — 없으면 알람 · 수신 상태가 안 들어가므로 시작하지 않음"""
        if self.checked:
            return
        state, out = self.dest.run("SELECT 'CHK=' || (to_regclass('public.event_projection') IS NOT NULL "
                                   "AND to_regclass('public.collector_health') IS NOT NULL "
                                   "AND EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'event_log_project'));", tx=False)
        if state or not any(l == "CHK=true" for l in out):
            sys.exit("[번역기] 보낼 곳에 battery-db 06_collector.sql · 08_event_projection.sql이 없음 — 먼저 적용하세요"
                     "(2B 알람은 08 트리거가 alarm 표로 옮기고, 수신 상태는 06 collector_health에 씀)" + (f": {out}" if state else ""))
        self.checked = True

    def seq_map(self, run_keys):
        """운전 안 순번: 일지에 적힌 순서대로 1부터, 사건마다 event_log 행 수만큼(해제 2칸). 일지는 지우지 않고 뒤에만 붙이므로 다시 계산해도 같다."""
        m = {}
        for rk in run_keys:
            n = 1
            for eid, kind in self.ob.execute("SELECT event_id, kind FROM events WHERE run_key = ? ORDER BY seq", (rk,)):
                m[eid] = n
                n += self.rules.rows(kind)
        return m

    def pending(self):
        return list(self.ob.execute(
            "SELECT seq, event_id, run_key, kind, pack, at, data FROM events e "
            "WHERE NOT EXISTS (SELECT 1 FROM sent s WHERE s.dest = ? AND s.event_id = e.event_id) "
            "AND NOT EXISTS (SELECT 1 FROM failed f WHERE f.dest = ? AND f.event_id = e.event_id) ORDER BY seq",
            (self.name, self.name)))

    def n_failed(self):
        return self.ob.execute("SELECT count(*) FROM failed WHERE dest = ?", (self.name,)).fetchone()[0]

    def mark(self, evs, note=None):
        now = dt.datetime.now().isoformat(timespec="seconds")
        self.ob.executemany("INSERT OR REPLACE INTO sent (dest, event_id, sent_at, note) VALUES (?, ?, ?, ?)",
                            [(self.name, e[1], now, note) for e in evs])
        self.ob.commit()
        for e in evs:
            if note is None and e[3] != "run.start":
                self.kinds[e[3]] = self.kinds.get(e[3], 0) + 1

    def fail(self, ev, err):
        self.ob.execute("INSERT OR REPLACE INTO failed (dest, event_id, error, failed_at) VALUES (?, ?, ?, ?)",
                        (self.name, ev[1], err[-800:], dt.datetime.now().isoformat(timespec="seconds")))
        self.ob.commit()
        print(f"[번역기] 실패(형식 문제) seq {ev[0]} {ev[3]} PACK {ev[4]}: {err}", flush=True)

    def run_id(self, run_key):
        if run_key not in self.runs:
            state, out = self.dest.run(f"SELECT 'RUNID=' || run_id FROM event_log WHERE event_id = {lit(event_id(run_key, 'run.start'))};", tx=False)
            rid = next((l[6:] for l in out if l.startswith("RUNID=")), None) if state is None else None
            if rid:
                self.runs[run_key] = int(rid)
        return self.runs.get(run_key)

    def flush(self, items):
        """items = [(사건, SQL)]. 한 트랜잭션으로. 형식 문제면 하나씩 나눠 범인만 '실패'로."""
        if not items:
            return 0
        state, out = self.dest.run("\n".join(s for _, s in items))
        if state is None:
            self.mark([e for e, _ in items])
            self.last_sent = dt.datetime.now(dt.timezone.utc)
            return len(items)
        if len(items) == 1:
            self.fail(items[0][0], out)
            return 0
        return sum(self.flush([it]) for it in items)

    def send_all(self):
        """밀린 사건을 일지 순서대로 묶어 보냄. 보낸 수를 돌려줌. 보낼 곳 문제면 ConnLost."""
        sent, batch = 0, []
        self.kinds = {}
        self.polls += 1
        pend = self.pending()
        order = self.seq_map({e[2] for e in pend})
        for ev in pend:
            seq, eid, run_key, kind, pack, at, data = ev
            if kind == "run.start":
                sent += self.flush(batch); batch = []
                state, out = self.dest.run(self.rules.run_start(ev, order[eid]))
                rid = next((l[6:] for l in out if l.startswith("RUNID=")), None) if state is None else None
                if rid:
                    self.runs[run_key] = int(rid)
                    self.mark([ev]); sent += 1
                    print(f"[번역기] 운전 {run_key} → 보낼 곳 운전 번호 {rid}", flush=True)
                else:
                    self.fail(ev, out if state else "운전 번호를 돌려받지 못함")
                continue
            run = self.run_id(run_key)
            if run is None:
                self.fail(ev, "운전 시작 사건이 보낼 곳에 없음(run.start 실패 · 보낼 곳 초기화?) — --resend로 다시")
                continue
            sql = self.rules.event(ev, run, order[eid])
            if sql is None:
                self.mark([ev], "보내지 않음(설정)")
                continue
            batch.append((ev, sql))
            if len(batch) >= self.cfg["send"]["batch"]:
                sent += self.flush(batch); batch = []
        sent += self.flush(batch)
        self.sent_total += sent
        if sent:
            print(f"[번역기] {dt.datetime.now():%H:%M:%S} 보냄 {sent}건 ({' · '.join(f'{k} {v}' for k, v in self.kinds.items())})", flush=True)
        return sent

    def report(self, force=False):
        """수신 상태 1행(06 collector_health, 2A 수집기와 같은 표 · 30초마다). 못 쓰면 한 번 알리고 그만(사건 보내기는 계속).
        2B에 맞춘 칸: last_poll_at = 일지 기록기가 라인 기록을 마지막으로 읽은 시각 · polls = 번역기가 일지를 본 횟수 · events = 보낸 사건 수
        · outbox_pending = 밀린 사건 · outbox_dead = 형식 문제로 못 넣은 사건 · PLC 쪽 칸(lost · torn_skipped · resyncs · plc_overflow)은 2B에 없어 0."""
        if not self.report_ok or (not force and time.time() - self.last_report < self.cfg["send"]["status_s"]):
            return
        self.last_report = time.time()
        j = get_meta(self.ob, "journal") or {}
        ja = j.get("alive_at")
        rk = j.get("run_key")
        run = self.runs.get(rk) if rk else None
        if rk and run is None:
            run = self.run_id(rk)
        detail = {"collector": self.cfg["run"]["collector"], "journal_run": rk, "journal_following": bool(j.get("following")),
                  "last_sent_at": self.last_sent.isoformat(timespec="seconds") if self.last_sent else None}
        sql = ("INSERT INTO collector_health (line, run_id, api_client, started_at, last_poll_at, polls, events, outbox_pending, outbox_dead, upload_backoff_s, detail) "
               f"VALUES ({lit(self.cfg['run']['line'])}, {lit(run)}, {lit(self.rules.client)}, "
               f"{lit(self.started.strftime('%Y-%m-%d %H:%M:%S+00'))}::timestamptz, {self.rules.utc(ja) if ja else 'NULL'}, "
               f"{self.polls}, {self.sent_total}, {len(self.pending())}, {self.n_failed()}, 0, "
               f"{lit(json.dumps(detail, ensure_ascii=False))}::jsonb);")
        state, out = self.dest.run(sql)
        if state:
            self.report_ok = False
            print(f"[번역기] 수신 상태(collector_health)에 못 씀 — 상태 보고는 끔: {out}", flush=True)


def status(ob, name):
    print(f"보낼 곳 '{name}'")
    print(f"  {'운전 키':<32}{'사건':>6}{'보냄':>6}{'밀림':>6}{'실패':>6}")
    for rk, n, s, f in ob.execute(
            "SELECT e.run_key, count(*), count(s.event_id), count(f.event_id) FROM events e "
            "LEFT JOIN sent s ON s.dest = ? AND s.event_id = e.event_id "
            "LEFT JOIN failed f ON f.dest = ? AND f.event_id = e.event_id GROUP BY e.run_key ORDER BY min(e.seq)", (name, name)):
        print(f"  {rk:<32}{n:>6}{s:>6}{n - s - f:>6}{f:>6}")
    for eid, err in ob.execute("SELECT event_id, error FROM failed WHERE dest = ? LIMIT 5", (name,)):
        print(f"  실패 {eid}: {err}")


def main():
    ap = argparse.ArgumentParser(description="2B 번역기 — 사건 일지를 설정 파일대로 바꿔 보냄")
    ap.add_argument("config")
    ap.add_argument("--outbox", default=OUTBOX)
    ap.add_argument("--follow", action="store_true")
    ap.add_argument("--until-end", default=None, help="--follow: 이 이름의 운전이 끝나고 다 보내면 끝")
    ap.add_argument("--max-min", type=float, default=240, help="--follow 최대 시간(분)")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--show", type=int, default=None, help="밀린 사건 N건을 바꿔 보여 주기만(보내지 않음)")
    ap.add_argument("--resend", action="store_true")
    ap.add_argument("--retry-failed", action="store_true")
    a = ap.parse_args()
    with open(a.config, "rb") as f:
        cfg = tomllib.load(f)
    ob = open_outbox(a.outbox)
    name = cfg["name"]
    if a.status:
        return status(ob, name)
    if a.resend or a.retry_failed:
        if a.resend:
            ob.execute("DELETE FROM sent WHERE dest = ?", (name,))
        ob.execute("DELETE FROM failed WHERE dest = ?", (name,))
        ob.commit()
        print(f"[번역기] '{name}' {'보냄 · 실패' if a.resend else '실패'} 표시를 지움 — 이어서 다시 보냄")
    s = Sender(cfg, ob)
    if a.show is not None:
        pend = s.pending()[:a.show]
        order = s.seq_map({e[2] for e in pend})
        for ev in pend:
            print(f"── 우리 말(일지 seq {ev[0]}): {ev[3]} PACK {ev[4]} · {ev[5]} (한국 시각) · {ev[6]}")
            run = 0
            if ev[3] != "run.start":
                try:
                    run = s.runs.get(ev[2]) or s.run_id(ev[2]) or 0
                except ConnLost:
                    run = 0
            print(s.rules.run_start(ev, order[ev[1]]) if ev[3] == "run.start" else (s.rules.event(ev, run, order[ev[1]]) or "(설정상 보내지 않음)"))
        return
    started, t_start = dt.datetime.now().isoformat(timespec="seconds"), time.time()
    wait_i = 0
    try:
        while True:
            try:
                s.check_dest()
                s.send_all()
                s.report(force=not a.follow)
                wait_i = 0
            except ConnLost as e:
                w = cfg["send"]["retry_s"][min(wait_i, len(cfg["send"]["retry_s"]) - 1)]
                print(f"[번역기] {dt.datetime.now():%H:%M:%S} 보낼 곳 문제({str(e)[-160:]}) — {w}초 뒤 다시 · "
                      f"일지에 밀린 사건 {len(s.pending())}건(라인은 영향 없음)", flush=True)
                wait_i += 1
                if not a.follow and wait_i > len(cfg["send"]["retry_s"]):
                    sys.exit(1)
                time.sleep(w)
                continue
            if not a.follow:
                return
            if a.until_end:
                done = ob.execute("SELECT 1 FROM events e WHERE e.kind = 'run.end' AND e.run_key LIKE ? AND e.written_at >= ? "
                                  "AND (EXISTS (SELECT 1 FROM sent s WHERE s.dest = ? AND s.event_id = e.event_id) "
                                  "  OR EXISTS (SELECT 1 FROM failed f WHERE f.dest = ? AND f.event_id = e.event_id)) LIMIT 1",
                                  (a.until_end + "@%", started, name, name)).fetchone()
                if done and not s.pending():
                    s.report(force=True)
                    print(f"[번역기] 운전 {a.until_end} 끝까지 다 보냄(실패 {s.n_failed()}건) — 끝", flush=True)
                    return
            if time.time() - t_start > a.max_min * 60:
                print(f"[번역기] {a.max_min:.0f}분이 지나 멈춤 — 밀린 사건 {len(s.pending())}건은 다음에 보냄", flush=True)
                return
            time.sleep(cfg["send"]["poll_s"])
    finally:
        s.dest.close()


if __name__ == "__main__":
    main()
