# -*- coding: utf-8 -*-
"""2B 회귀 확인 — 설정 파일이나 번역기를 고친 뒤 '값이 그대로인지' 몇 초 만에 확인한다(실제 PLC를 다시 돌리지 않음).

1) 지난 실제 PLC 시험을 사건 일지에 옮긴다(이미 있으면 그대로 — 사건 번호가 같아 두 번 적히지 않음)
2) 번역기로 밀린 사건을 보낸다 — 설정의 [dest] allow_test_writes = true인 곳에만(battery-db: 운영 DB 쓰기 시험 금지)
3) 운전마다 원본(계측 엔진 DB + 중계 기록)과 보낸 곳을 비교한다
   - 개수: 팩 · GOOD · NG · 격리 · 검사 · 재검사 팩 (11-30 시안 운전이 있으면 그것도)
   - 팩마다: 입고 시각 · 종류 · 랙 칸 · 보관 시각 · 보관 온도 · 발열 · 검사(차수 · ΔV · IR · 온도 · 판정 · 시각 · 판정 기준 있음)
             · 결과 · 원인 · 판정 시각 · 출하 시각(일지와 같고 판정보다 늦음) · 출고 ≥ 보관
   - 알람: 발열 격리 수 = 격리 팩 수 · PLC 알람 수 = 중계 기록 · 끝난 운전은 열린 알람 0 (12-01: alarm 행은 08 트리거가 만듦)
   - 운전: 끝 시각 있음 · 설비 상태 마지막이 idle · 열린 busy 없음
   - 일지에서 보낸 사건 → 보낸 곳 event_log 행 수(해제는 2행 — 빠짐 · 중복 없음)
   - 12-01: 운전 안 순번 seq가 1부터 빈틈 없음(06 v_event_gaps 0건) · 08 트리거 옮기기 실패(v_projection_errors) 0건

사용
  py -3.12 check.py config_local.toml                      (끝 코드 0 = 모두 같음, 1 = 다른 곳 있음)
  py -3.12 check.py config_local.toml --runs jr1 --no-load  (일지에 이미 있는 운전만 비교 — 운영 DB에도 읽기만 하므로 됨)
"""
import argparse, json, os, sqlite3, subprocess, sys, tomllib
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from outbox import open_outbox, event_id, OUTBOX
from translate import PsqlSession, lit, Rules
from journal import read_relay, read_slots

FOLDER = os.environ.get("SCADA2B_RUN_DIR", r"D:\seojung\fio_shots")   # 다른 PC는 환경 변수 SCADA2B_RUN_DIR
PAST = [  # (이름, 씬, 래더, 메모) — 지난 실제 PLC 시험
    ("v9e", "V7_plc_2", "B_v7 (v3 297회로)", "11-28 연속 운전 18팩 · 운전 기록 2건"),
    ("demo1", "V7_plc_2", "B_v7 (v3 297회로)", "11-28 시연 리허설 · 비상정지 1회 · HMI 수거"),
    ("hmi1", "V7_plc_2", "B_v7 (v3 297회로)", "11-28 HMI 켠 6팩"),
    ("demo1130", "V7_plc_2", "B_v7 (v3 297회로)", "11-30 시연 구성 6팩"),
    ("mount3", "V7_plc_3", "B_v7m (NG 놓기 854)", "11-30 보강판 16팩"),
    ("spin1", "V7_plc_3", "B_v7m (NG 놓기 854)", "11-30 보강판 6팩 · 턴테이블 신호 확인"),
    ("jr1", "V7_plc_2", "B_v7 (v3 297회로)", "11-30 사건 일지 · 번역기 첫 실제 운전(중간에 DB 2분 끔)"),
    ("jr2", "V7_plc_2", "B_v7 (v3 297회로)", "11-30 고친 일지 · 번역기 확인(run_live.sh · 비상정지 1회)"),
]
KST_FMT = "'YYYY-MM-DD\"T\"HH24:MI:SS'"


def kst(col):
    return f"to_char({col} AT TIME ZONE 'Asia/Seoul', {KST_FMT})"


class DB:
    def __init__(self, cfg):
        d = {k: v for k, v in cfg["dest"].items() if k != "set_role"}   # 비교는 읽기만(뷰 권한 때문에 역할 바꾸지 않음)
        self.s = PsqlSession(d)

    def rows(self, sql):
        state, out = self.s.run(sql, tx=False)
        if state:
            sys.exit(f"[확인] 조회 실패: {out}")
        return [l.split("|") for l in out if l.strip()]


def source(name, stations):
    """원본: 계측 엔진 DB + 중계 기록(인계된 팩만)"""
    R = read_relay(os.path.join(FOLDER, f"{name}.log"))
    slots = read_slots(os.path.join(FOLDER, f"serve_{name}.log"))
    c = sqlite3.connect(f"file:{os.path.join(FOLDER, f'serve_{name}.db')}?mode=ro", uri=True)
    packs = {r[0]: r for r in c.execute("SELECT pack_id, cell_count FROM packs") if r[0] in R["reg"]}
    heat = {r[0]: r for r in c.execute("SELECT pack_id, ts, temp_x10, hot FROM storage_heat")}
    res = {r[0]: r for r in c.execute("SELECT pack_id, ts, result, ng_cause FROM results")}
    meas = [r for r in c.execute("SELECT pack_id, station, retest_count, dv_mv, ir_x100, temp_x10, verdict, ts FROM measurements ORDER BY id")
            if r[0] in packs and r[1] in stations]
    c.close()
    cnt = {"팩": len(packs), "GOOD": sum(res.get(p, [0, 0, 0])[2] == "GOOD" for p in packs),
           "NG": sum(res.get(p, [0, 0, 0])[2] == "NG" for p in packs), "격리": sum(res.get(p, [0, 0, 0])[2] == "ISO" for p in packs),
           "검사": len(meas), "재검사 팩": len({m[0] for m in meas if m[2] >= 1})}
    return R, slots, packs, heat, res, meas, cnt


def compare(db, ob, cfg, name):
    """→ (같음?, 개수 원본, 개수 보낸 곳, 개수 시안, 다른 곳 목록, 비교한 항목 수, 사건 수 (일지, DB))"""
    row = ob.execute("SELECT run_key FROM runs WHERE name = ? ORDER BY rowid DESC LIMIT 1", (name,)).fetchone()
    if not row:
        return False, None, None, None, ["일지에 없음"], 0, (0, 0)
    rk = row[0]
    rid = db.rows(f"SELECT run_id FROM event_log WHERE event_id = {lit(event_id(rk, 'run.start'))}")
    if not rid:
        return False, None, None, None, ["보낸 곳에 운전 없음"], 0, (0, 0)
    rid = int(rid[0][0])
    R, slots, packs, heat, res, meas, src = source(name, cfg["codes"]["test_stations"])
    B = lambda p: cfg["ids"]["pack"].format(run=rid, pack=p)
    k = db.rows(f"SELECT packs_in, good, ng, iso, retested FROM v_2b_run_kpi WHERE run_id = {rid}")[0]
    nt = db.rows(f"SELECT count(*) FROM post_test t JOIN post_pack p USING (pack_id) WHERE p.run_id = {rid}")[0][0]
    got = dict(zip(["팩", "GOOD", "NG", "격리", "재검사 팩"], map(int, k)), 검사=int(nt))
    fake = db.rows(f"SELECT k.packs_in, k.good, k.ng, k.iso, k.retested, (SELECT count(*) FROM post_test t JOIN post_pack p USING (pack_id) WHERE p.run_id = s.run_id) "
                   f"FROM sim_run s JOIN v_2b_run_kpi k USING (run_id) WHERE s.line = '2B' AND s.purpose = 'fake' "
                   f"AND s.note LIKE {lit('실제 PLC 시험 ' + name + ' 기록%')} ORDER BY s.run_id DESC LIMIT 1")
    fk = dict(zip(["팩", "GOOD", "NG", "격리", "재검사 팩", "검사"], map(int, fake[0]))) if fake else None
    diff, n = [], 0

    def chk(what, a, b):
        nonlocal n
        n += 1
        if a != b:
            diff.append(f"{what}: 원본 {a} · 보낸 곳 {b}")

    for key in src:
        chk(f"개수 {key}", src[key], got[key])
    T0 = R["reg"]
    # 팩마다
    pk = {r[0]: r for r in db.rows(f"SELECT plc_no, pack_type, {kst('registered_at')} FROM post_pack WHERE run_id = {rid}")}
    st = {r[0]: r for r in db.rows(f"SELECT p.plc_no, s.rack_slot, {kst('s.stored_at')}, s.storage_temp_x10, s.hot, {kst('s.retrieved_at')}, "
                                    f"s.retrieved_at >= s.stored_at FROM post_storage s JOIN post_pack p USING (pack_id) WHERE p.run_id = {rid}")}
    ts = db.rows(f"SELECT p.plc_no, t.attempt, t.dv_mv, t.{cfg['units']['ir_column']}, t.temp_x10, t.verdict, {kst('t.measured_at')}, t.criteria_id IS NOT NULL "
                 f"FROM post_test t JOIN post_pack p USING (pack_id) WHERE p.run_id = {rid}")
    rs = {r[0]: r for r in db.rows(f"SELECT p.plc_no, r.result, coalesce(r.ng_cause, ''), {kst('r.decided_at')}, coalesce({kst('r.out_at')}, ''), "
                                   f"coalesce(r.out_at >= r.decided_at, true) FROM post_result r JOIN post_pack p USING (pack_id) WHERE p.run_id = {rid}")}
    outs = {e[0]: e[1] for e in ob.execute("SELECT pack, at FROM events WHERE run_key = ? AND kind = 'pack.out'", (rk,))}
    ir = Rules(cfg).ir
    for p, (_, cells) in packs.items():
        g = pk.get(str(p))
        chk(f"PACK {p} 입고", (str(cells),), tuple(g[1:2]) if g else None)
        if p in heat:
            h, s = heat[p], st.get(str(p))
            want = (str(slots[p]) if p in slots else None, h[1], str(h[2]), "t" if h[3] else "f")
            chk(f"PACK {p} 보관", want if slots.get(p) else want[1:], (tuple(s[1:5]) if slots.get(p) else tuple(s[2:5])) if s else None)
            if s and s[5]:
                chk(f"PACK {p} 출고 ≥ 보관", "t", s[6])
        if p in res:
            r = res[p]
            cause = cfg["codes"]["iso_cause"] if r[2] == "ISO" else (r[3] or "")
            g = rs.get(str(p))
            chk(f"PACK {p} 판정", (r[2], cause, r[1]), tuple(g[1:4]) if g else None)
            if p in outs:
                chk(f"PACK {p} 출하 시각", outs[p], g[4] if g else None)
                chk(f"PACK {p} 출하 ≥ 판정", "t", g[5] if g else None)
    want_t = sorted((str(m[0]), str(m[2] + 1), str(m[3]), str(ir(m[4])), str(m[5]), str(m[6]), m[7], "t") for m in meas)
    chk("검사 값 · 시각 · 기준(전체)", want_t, sorted(tuple(t) for t in ts))
    # 알람 · 운전 · 설비 상태
    al = db.rows(f"SELECT code, count(*), count(*) FILTER (WHERE cleared_at IS NULL) FROM alarm WHERE run_id = {rid} GROUP BY code")
    ac = {a[0]: (int(a[1]), int(a[2])) for a in al}
    chk("발열 격리 알람 수", src["격리"], ac.get(cfg["alarm"]["code"], (0, 0))[0])
    plc_codes = {v["code"] for v in cfg["plc_alarms"].values()}
    chk("PLC 알람 수", len(R["alarms"]), sum(v[0] for c, v in ac.items() if c in plc_codes))
    chk("열린 알람(끝난 운전)", 0, sum(v[1] for v in ac.values()))
    ended = db.rows(f"SELECT ended_at IS NOT NULL FROM sim_run WHERE run_id = {rid}")[0][0]
    chk("운전 끝 시각 있음", "t", ended)
    es = db.rows(f"SELECT state, ended_at IS NULL FROM equipment_state WHERE run_id = {rid} AND station_code = {lit(cfg['stations']['line'])} ORDER BY started_at DESC, id DESC")
    chk("설비 상태 마지막", "idle", es[0][0] if es else None)
    chk("열린 busy", 0, sum(1 for e in es if e[0] == "busy" and e[1] == "t"))
    sent_kinds = [k for (k,) in ob.execute("SELECT e.kind FROM events e JOIN sent s ON s.dest = ? AND s.event_id = e.event_id "
                                           "WHERE e.run_key = ? AND s.note IS NULL", (cfg["name"], rk))]
    n_sent = sum(Rules.rows(k) for k in sent_kinds)          # 해제는 event_log 2행(acked + cleared)
    # 12-07: 원격 조작 서버(control/cmd_server.py)가 남긴 행(payload via = scada: hmi.command · 먼저 확인한 alarm.acked)은
    #        사건 일지에서 온 것이 아니고 순번(seq)도 없으므로 일지 대조에서 빼고 따로 셈
    NOT_SCADA = "AND coalesce(payload->>'via', '') <> 'scada'"
    n_db = int(db.rows(f"SELECT count(*) FROM event_log WHERE run_id = {rid} AND source = {lit(cfg['run']['line'])} {NOT_SCADA}")[0][0])
    chk("일지 → DB 사건 행 수", n_sent, n_db)
    n_scada = int(db.rows(f"SELECT count(*) FROM event_log WHERE run_id = {rid} AND source = {lit(cfg['run']['line'])} "
                          f"AND payload->>'via' = 'scada'")[0][0])
    if n_scada:
        print(f"            · 원격 조작 서버 기록 {n_scada}건(일지 대조에서 뺌)")
    # 운전 안 순번: 1부터 빈틈 없음 · 같은 번호 없음 · 06 v_event_gaps 0건
    sq = db.rows(f"SELECT count(*), count(DISTINCT seq), min(seq), max(seq), count(*) FILTER (WHERE seq IS NULL) "
                 f"FROM event_log WHERE run_id = {rid} AND source = {lit(cfg['run']['line'])} {NOT_SCADA}")[0]
    chk("순번 1부터 빈틈 · 겹침 없음", (str(n_db), str(n_db), "1", str(n_db), "0"), tuple(sq))
    chk("v_event_gaps 2B 빈칸", "0", db.rows(f"SELECT count(*) FROM v_event_gaps WHERE run_id = {rid}")[0][0])
    # 08 트리거: 알람 행 옮기기 실패 0 · 알람 사건은 모두 alarm으로 옮겨짐
    chk("v_projection_errors", "0", db.rows(f"SELECT count(*) FROM v_projection_errors WHERE run_id = {rid}")[0][0])
    # (12-07 운전 #57) 조작 화면이 먼저 '확인'한 알람이면 08(12/1판)이 라인 쪽 acked를 건너뜀('skip: no open alarm') — 그 경우는 옮김으로 셈
    pj = db.rows(f"SELECT count(*), count(*) FILTER (WHERE p.target = 'alarm' OR (l.event_type = 'alarm.acked' AND p.target = 'skip: no open alarm' "
                 f"AND EXISTS (SELECT 1 FROM event_log s WHERE s.run_id = l.run_id AND s.event_type = 'alarm.acked' AND s.payload->>'via' = 'scada' "
                 f"AND s.payload->>'code' = l.payload->>'code' AND s.occurred_at <= l.occurred_at))) "
                 f"FROM event_log l LEFT JOIN event_projection p USING (event_id) "
                 f"WHERE l.run_id = {rid} AND l.source = {lit(cfg['run']['line'])} AND l.event_type LIKE 'alarm.%'")[0]
    chk("알람 사건 → alarm 표로 옮김", pj[0], pj[1])
    if fk:
        for key in src:
            chk(f"시안 개수 {key}", src[key], fk[key])
    return not diff, src, got, fk, diff, n, (n_sent, n_db), rid


def main():
    ap = argparse.ArgumentParser(description="2B 회귀 확인")
    ap.add_argument("config")
    ap.add_argument("--outbox", default=OUTBOX)
    ap.add_argument("--runs", default=None, help="비교할 운전 이름(쉼표). 기본 = 지난 실제 PLC 시험 전부")
    ap.add_argument("--no-load", action="store_true", help="일지에 옮기기 · 보내기를 건너뛰고 비교만(읽기만)")
    a = ap.parse_args()
    with open(a.config, "rb") as f:
        cfg = tomllib.load(f)
    names = a.runs.split(",") if a.runs else [r[0] for r in PAST]
    py = sys.executable
    if not a.no_load:
        if not cfg["dest"].get("allow_test_writes"):
            sys.exit(f"[확인] '{cfg['name']}'은 시험 기록을 넣으면 안 되는 곳(allow_test_writes = false) — 운영 DB 쓰기 시험 금지. --no-load로 비교만 하거나 battery_test에서")
        for name, scene, ladder, note in PAST:
            if name in names:
                subprocess.run([py, os.path.join(HERE, "journal.py"), name, "--scene", scene, "--ladder", ladder,
                                "--note", f"지난 실제 PLC 시험 · {note}", "--outbox", a.outbox], check=True)
        r = subprocess.run([py, os.path.join(HERE, "translate.py"), a.config, "--outbox", a.outbox])
        if r.returncode:
            sys.exit("[확인] 번역기가 보내지 못함(보낼 곳 연결 확인)")
    ob = open_outbox(a.outbox)
    db = DB(cfg)
    keys = ["팩", "GOOD", "NG", "격리", "검사", "재검사 팩"]
    ok_all = True
    print()
    print(f"{'운전':<10}{'비교':<12}" + "".join(f"{k:>7}" for k in keys) + f"{'사건 일지→DB':>13}  값 비교")
    for name in names:
        res = compare(db, ob, cfg, name)
        same, src, got, fk, diff, n, (ns, nd) = res[:7]
        ok_all &= same
        if src is None:
            print(f"{name:<10}{diff[0]}")
            continue
        print(f"{name:<10}{'원본':<12}" + "".join(f"{src[k]:>7}" for k in keys))
        print(f"{'':<10}{f'보낸 곳 {res[7]}':<12}" + "".join(f"{got[k]:>7}" for k in keys) + f"{f'{ns} → {nd}':>13}  "
              + (f"{n}개 항목 모두 같음" if same else f"{len(diff)}/{n}개 다름"))
        if fk:
            print(f"{'':<10}{'시안':<12}" + "".join(f"{fk[k]:>7}" for k in keys))
        for d in diff[:6]:
            print(f"{'':<12}✗ {d}")
    db.s.close()
    print()
    print("결과: 모두 같음" if ok_all else "결과: 다른 곳 있음 — 위 ✗ 확인")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
