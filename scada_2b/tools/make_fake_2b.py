# -*- coding: utf-8 -*-
"""2B 화면 개발용 데이터(sim_run.purpose = 'fake')를 우리 실제 PLC 시험 기록에서 만든다.
원본: 계측 엔진 DB(serve_<이름>.db: packs · storage_heat · measurements · results · batches) + 중계 기록(<이름>.log: 입고 · 카운터 · HMI 수거 시각).
출력: test/fake_2b_runs.sql (운전마다 DO 블록 1개, 실행할 때마다 새 run_id), test/fake_2b_cleanup.sql
사용: py -3.12 tools/make_fake_2b.py
근사한 값(원본에 없는 것): 랙 칸(4S 1~3열 · 6S 4~6열 빈칸 순서), 출고 시각(첫 검사 30초 전 · 격리는 격리 기록 20초 전),
설비 상태(운전 시작~끝 busy). 나머지 시각 · 계측값 · 판정은 원본 그대로.
12-01: 팩 ID P<run>-<6자리> · IR µΩ(ir_uohm = 우리 기록 ×10) · 알람 message '<위치> · <내용>'(08 트리거와 같은 꼴).
가짜 운전(purpose fake)은 08 트리거가 옮기지 않으므로 알람을 직접 넣는다(battery-db fake_run.sql과 같은 방식)."""
import datetime as dt, io, json, os, re, sqlite3, sys
sys.stdout.reconfigure(encoding="utf-8")
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FS = r"D:\seojung\fio_shots"
RUNS = [  # (기록 이름, 씬, 래더, 설명)
    ("v9e",      "V7_plc_2", "B_v7 (v3 297회로)",  "11-28 연속 운전 18팩 · 운전 기록 2건"),
    ("hmi1",     "V7_plc_2", "B_v7 (v3 297회로)",  "11-28 HMI 켠 6팩"),
    ("demo1130", "V7_plc_2", "B_v7 (v3 297회로)",  "11-30 시연 구성 6팩"),
    ("mount3",   "V7_plc_3", "B_v7m (NG 놓기 854)", "11-30 보강판 16팩"),
    ("spin1",    "V7_plc_3", "B_v7m (NG 놓기 854)", "11-30 보강판 6팩 · 턴테이블 신호 확인"),
]
KST = dt.timezone(dt.timedelta(hours=9))
def ts(s): return dt.datetime.fromisoformat(s).replace(tzinfo=KST)
def q(x): return "NULL" if x is None else ("'" + str(x).replace("'", "''") + "'")
def tq(t): return q(t.isoformat(timespec="seconds")) + "::timestamptz"

def parse_log(path):
    t0 = dt.datetime.fromtimestamp(os.stat(path).st_ctime, KST).replace(microsecond=0)
    reg, cnt, last, press = {}, {"D1900": [], "D1901": [], "D1902": []}, {}, []
    tmax = 0.0
    for line in io.open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"\s*([\d.]+)s (.*)", line)
        if not m: continue
        s, rest = float(m.group(1)), m.group(2); tmax = max(tmax, s)
        m2 = re.match(r"C 인계: PACK (\d+)", rest)
        if m2: reg.setdefault(int(m2.group(1)), t0 + dt.timedelta(seconds=s))
        m3 = re.match(r"\s*(D190[012]) = (\d+)", rest)
        if m3:
            k, v = m3.group(1), int(m3.group(2))
            if v > last.get(k, 0): cnt[k] += [t0 + dt.timedelta(seconds=s)] * (v - last.get(k, 0))
            last[k] = v
        if "HMI M1963 누름" in rest: press.append(t0 + dt.timedelta(seconds=s))
    return t0, t0 + dt.timedelta(seconds=tmax), reg, cnt, press

out = ["-- 2B 화면 개발용 데이터 (purpose = 'fake'). make_fake_2b.py가 우리 실제 PLC 시험 기록에서 만듦 — 직접 고치지 말 것.",
       "-- 실행할 때마다 운전이 새로 생긴다. 지우기: test/fake_2b_cleanup.sql",
       "BEGIN;"]
summary = []
for name, scene, ladder, note in RUNS:
    db, log = os.path.join(FS, f"serve_{name}.db"), os.path.join(FS, f"{name}.log")
    c = sqlite3.connect(db)
    packs = {r[0]: r for r in c.execute("SELECT pack_id, c_ts, cell_count, box, pack_mv FROM packs")}
    heat = {r[0]: r for r in c.execute("SELECT pack_id, ts, temp_x10, hot FROM storage_heat")}
    meas = list(c.execute("SELECT ts, pack_id, station, cell_count, retest_count, dv_mv, ir_x100, temp_x10, verdict FROM measurements ORDER BY ts, id"))
    res = {r[0]: r for r in c.execute("SELECT pack_id, ts, result, ng_cause FROM results")}
    t0, t1, reg, cnt, press = parse_log(log)
    pids = sorted(p for p in packs if p in reg)
    # 분류 · 출하 시각: 카운터가 오른 순서대로 같은 결과의 팩에 배정
    out_at = {}
    for kind, key in (("GOOD", "D1900"), ("NG", "D1901"), ("ISO", "D1902")):
        order = sorted((p for p in pids if p in res and res[p][2] == kind), key=lambda p: res[p][1])
        times = cnt[key] if kind != "ISO" else press
        for p, t in zip(order, times): out_at[p] = t
    # 랙 칸 (근사): 4S 1~3열, 6S 4~6열, 빈칸 중 앞 번호
    occ = []  # (slot, stored, retrieved)
    first_meas = {}
    for m in meas:
        if m[2] != 0: first_meas.setdefault(m[1], ts(m[0]))
    rows = []
    for p in pids:
        n = packs[p][2]
        stored = ts(heat[p][1]) if p in heat else reg[p] + dt.timedelta(seconds=120)
        if p in res and res[p][2] == "ISO": retrieved = ts(res[p][1]) - dt.timedelta(seconds=20)
        elif p in first_meas: retrieved = first_meas[p] - dt.timedelta(seconds=30)
        else: retrieved = None
        if retrieved and retrieved < stored: retrieved = stored + dt.timedelta(seconds=5)
        cols = (1, 2, 3) if n == 4 else (4, 5, 6)
        busy = {s for s, a, b in occ if a <= stored and (b is None or b > stored)}
        slot = next((r - 1) * 6 + cl for r in (1, 2, 3, 4) for cl in cols if (r - 1) * 6 + cl not in busy)
        occ.append((slot, stored, retrieved)); rows.append((p, slot, stored, retrieved))
    B = lambda p: f"format('P%s-%s', lpad(v_run::text, 4, '0'), {q(f'{p:06d}')})"   # 12-01 팩 ID P<run 4자리>-<6자리>(2A 셀 ID 모양)
    L = [f"-- {name}: {note}",
         "DO $$", "DECLARE v_run integer; c4 integer; c6 integer;", "BEGIN",
         f"    INSERT INTO sim_run (line, purpose, scene_version, ladder_version, started_at, ended_at, note, api_client)",
         f"    VALUES ('2B', 'fake', {q(scene)}, {q(ladder)}, {tq(t0)}, {tq(t1)}, {q('실제 PLC 시험 ' + name + ' 기록에서 옮김 · ' + note)}, 'fake-2b')",
         "    RETURNING run_id INTO v_run;",
         "    SELECT id INTO c4 FROM post_criteria WHERE pack_type = 4 ORDER BY valid_from DESC, id DESC LIMIT 1;",
         "    SELECT id INTO c6 FROM post_criteria WHERE pack_type = 6 ORDER BY valid_from DESC, id DESC LIMIT 1;"]
    ev = []  # (station, type, pack, at, payload)
    for p, slot, stored, retrieved in rows:
        n, mv = packs[p][2], packs[p][4]
        L.append(f"    INSERT INTO post_pack (pack_id, run_id, plc_no, pack_type, handoff_mv, registered_at) VALUES ({B(p)}, v_run, {p}, {n}, {mv}, {tq(reg[p])});")
        ev.append(("2B-IN", "pack.registered", p, reg[p], {"plc_no": p, "cells": n, "mv": mv}))
        tmp, hot = (heat[p][2], bool(heat[p][3])) if p in heat else (None, False)
        L.append(f"    INSERT INTO post_storage (pack_id, rack_slot, stored_at, retrieved_at, storage_temp_x10, hot) VALUES ({B(p)}, {slot}, {tq(stored)}, {tq(retrieved) if retrieved else 'NULL'}, {tmp if tmp is not None else 'NULL'}, {str(hot).lower()});")
        ev.append(("2B-ASA", "pack.stored", p, stored, {"slot": slot, "temp_x10": tmp, "hot": hot}))
        if retrieved: ev.append(("2B-ASB", "pack.retrieved", p, retrieved, {"slot": slot}))
    for m in meas:
        t, p, stn, n, rc, dv, ir, tp, v = m
        if p not in reg or stn == 0: continue   # station 0 = 격리 기록(보관 온도만, 검사 아님)
        L.append(f"    INSERT INTO post_test (pack_id, station_code, attempt, dv_mv, ir_uohm, temp_x10, verdict, criteria_id, measured_at) VALUES ({B(p)}, {q('2B-RT' if stn == 2 else '2B-INSP')}, {rc + 1}, {dv}, {ir * 10}, {tp}, {v}, {'c6' if n == 6 else 'c4'}, {tq(ts(t))}) ON CONFLICT DO NOTHING;")
        ev.append(("2B-RT" if stn == 2 else "2B-INSP", "pack.tested", p, ts(t), {"attempt": rc + 1, "dv_mv": dv, "ir_uohm": ir * 10, "temp_x10": tp, "verdict": v}))
    for p in pids:
        if p not in res: continue
        _, t, r, cause = res[p]
        cause = "HEAT" if r == "ISO" else cause
        stn = {"GOOD": "2B-PAL", "NG": "2B-NG", "ISO": "2B-ISO"}[r]
        L.append(f"    INSERT INTO post_result (pack_id, result, ng_cause, decided_at, out_station, out_at) VALUES ({B(p)}, {q(r)}, {q(cause)}, {tq(ts(t))}, {q(stn)}, {tq(out_at[p]) if p in out_at else 'NULL'});")
        ev.append(("2B-INSP" if r != "ISO" else "2B-ISO", "pack.result", p, ts(t), {"result": r, "cause": cause}))
        if p in out_at: ev.append((stn, "pack.out", p, out_at[p], {"result": r}))
        if r == "ISO":  # 발열 격리 알람: 보관 중 발열 판정 → HMI '격리 팩 수거 완료'로 확인 · 해제
            raised = ts(heat[p][1]) if p in heat else ts(t)
            done, who = out_at.get(p), "HMI"
            if not done:  # 실제 HMI로 수거한 운전(hmi1 · demo1130)은 누른 시각이 기록에 없음 → 운전 끝으로 닫음
                done, who = t1, "HMI (수거 시각 기록 없음 → 운전 끝)"
            L.append(f"    INSERT INTO alarm (station_code, run_id, code, severity, message, raised_at, acked_at, acked_by, cleared_at) VALUES ('2B-ASA', v_run, 'HEAT_ISO', 2, {q(f'랙 보관 · 발열 {heat[p][2] / 10:.1f} °C · PACK {p} 격리')}, {tq(raised)}, {tq(done)}, {q(who)}, {tq(done)});")
    # 설비 상태: 라인 전체 busy (운전 시작 ~ 마지막 사건)
    last = max([e[3] for e in ev] + [t1])
    L.append(f"    UPDATE equipment_state SET ended_at = {tq(min(reg.values()))} WHERE station_code = '2B-LINE' AND ended_at IS NULL;")
    L.append(f"    INSERT INTO equipment_state (station_code, run_id, state, started_at, ended_at) VALUES ('2B-LINE', v_run, 'busy', {tq(min(reg.values()))}, {tq(last)});")
    L.append(f"    INSERT INTO equipment_state (station_code, run_id, state, started_at) VALUES ('2B-LINE', v_run, 'idle', {tq(last)});")
    for i, (stn, typ, p, at, pay) in enumerate(sorted(ev, key=lambda e: e[3])):
        L.append(f"    INSERT INTO event_log (event_id, source, station_code, event_type, entity_id, run_id, payload, occurred_at, received_at, api_client) VALUES (md5('fake-2b/' || v_run || '/{i}')::uuid, '2B', {q(stn)}, {q(typ)}, {B(p)}, v_run, {q(json.dumps(pay, ensure_ascii=False))}::jsonb, {tq(at)}, {tq(at + dt.timedelta(seconds=1))}, 'fake-2b');")
    L += ["END $$;", ""]
    out += L
    g = sum(1 for p in pids if p in res and res[p][2] == "GOOD"); ngc = sum(1 for p in pids if p in res and res[p][2] == "NG"); iso = sum(1 for p in pids if p in res and res[p][2] == "ISO")
    summary.append(f"  {name}: {t0:%m-%d %H:%M} · 팩 {len(pids)} (GOOD {g} · NG {ngc} · 격리 {iso}) · 검사 {sum(1 for m in meas if m[1] in reg)} · 이벤트 {len(ev)}")
out.append("COMMIT;")
os.makedirs(os.path.join(H, "test"), exist_ok=True)
io.open(os.path.join(H, "test", "fake_2b_runs.sql"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
io.open(os.path.join(H, "test", "fake_2b_cleanup.sql"), "w", encoding="utf-8", newline="\n").write("""-- 2B 가짜 운전(purpose = 'fake', line = '2B')만 지운다. 2A · 팩 라인 데이터는 건드리지 않음.
BEGIN;
CREATE TEMP TABLE r2b ON COMMIT DROP AS SELECT run_id FROM sim_run WHERE line = '2B' AND purpose = 'fake';
DELETE FROM event_log       WHERE run_id IN (SELECT run_id FROM r2b);
DELETE FROM alarm           WHERE run_id IN (SELECT run_id FROM r2b);
DELETE FROM equipment_state WHERE run_id IN (SELECT run_id FROM r2b);
DELETE FROM post_result  WHERE pack_id IN (SELECT pack_id FROM post_pack WHERE run_id IN (SELECT run_id FROM r2b));
DELETE FROM post_test    WHERE pack_id IN (SELECT pack_id FROM post_pack WHERE run_id IN (SELECT run_id FROM r2b));
DELETE FROM post_storage WHERE pack_id IN (SELECT pack_id FROM post_pack WHERE run_id IN (SELECT run_id FROM r2b));
DELETE FROM post_pack    WHERE run_id IN (SELECT run_id FROM r2b);
DELETE FROM sim_run      WHERE run_id IN (SELECT run_id FROM r2b);
COMMIT;
""")
print("저장 test/fake_2b_runs.sql")
print("\n".join(summary))
