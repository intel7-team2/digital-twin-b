# -*- coding: utf-8 -*-
"""2B 사건 일지 기록기 (1단계)

라인 프로그램(래더 · 중계 · 계측 엔진)은 건드리지 않는다. 라인이 이미 남기는 기록을 '읽기만' 해서
우리 말로 된 사건 일지(outbox)에 한 줄씩 적는다. 공용 DB 형식은 여기서 신경 쓰지 않는다(번역기 몫).

읽는 것(읽기만)
  serve_<이름>.db   계측 엔진 DB: packs · storage_heat · measurements · results · batches · rfid_failures
  serve_<이름>.log  계측 엔진 기록: 랙 칸 번호('[보관] PACK-0101 칸 1')
  <이름>.log        중계 기록: C 인계 · 카운터 D1900~D1902 · 운전 M1950 · PLC 알람 M1951~M1958 · 비상정지 M1500
                    + run_live.sh가 WATCHX로 더 기록하게 한 번지: HMI 격리 수거 M1963 · 알람 확인 M1960 · 조작반 리셋 X1503 · 비상정지 X1500
                    (중계는 M 비트가 켜질 때만 '알람 Mxxxx'로 남기고 꺼질 때는 안 남김 → 해제는 확인 · 리셋 · X1500 복귀로 판단)
쓰는 것
  ../outbox/outbox_2b.db 의 events · runs · meta(journal: 살아 있음, 행 하나를 덮어씀)

사건 종류(우리 말, 고정)
  run.start · run.end · line.state(운전 · 정지 · 비상정지) · plc.alarm / plc.alarm_off
  pack.handoff(C 인계) · pack.stored(랙 보관) · pack.retrieved(랙 출고, 근사) · pack.measured(계측 1건)
  pack.result(최종 판정) · pack.out(분류 · 출하 / 격리 수거) · line.count_extra(PLC가 셌는데 짝지을 팩이 없음)
  heat.alarm(보관 중 발열 — 랙 보관 때) / heat.alarm_off(격리 팩 수거 또는 운전 끝)   ← 12-01: 번역기가 알람을 event_log로만 보내게 되어
                                                                                         발열 알람 켜짐 · 꺼짐도 일지 사건으로 따로 적음
  batch.end(회차 끝) · rfid.fail(RFID 판독 실패)

운전 키 = '<이름>@<첫 C 인계 시각>'(계측 엔진 DB 내용) → 기록 폴더를 복사하거나 다른 PC에서 다시 적어도 같은 키 · 같은 사건 번호.

사용
  py -3.12 journal.py v9e --scene V7_plc_2 --ladder "B_v7 (v3 297회로)"   끝난 운전을 한 번에 옮김(끝까지 적음)
  py -3.12 journal.py jr1 --follow --scene V7_plc_2 ...                     운전 중 1초마다 따라 적음, 중계 기록에 '결과:'가 나오면 끝
"""
import argparse, datetime as dt, io, json, os, re, sqlite3, sys, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from outbox import open_outbox, event_id, put_meta, OUTBOX

KST = dt.timezone(dt.timedelta(hours=9))
SEC = dt.timedelta(seconds=1)
ALARM_NAMES = {   # plc/v3/io_alloc_v3.md
    "M1500": "비상정지", "M1951": "박스 크기 불일치", "M1952": "RFID① 오류", "M1953": "RFID② 오류", "M1954": "RFID③ 오류",
    "M1955": "계측 엔진 응답 없음(메인 검사)", "M1956": "계측 엔진 응답 없음(재검사)", "M1957": "계측 엔진 응답 없음(격리 기록)",
    "M1958": "박스 벨트 상자 걸림"}
RANK = {"run.start": 0, "line.state": 1, "pack.handoff": 2, "pack.stored": 3, "heat.alarm": 3.5, "pack.retrieved": 4, "pack.measured": 5,
        "pack.result": 6, "pack.out": 7, "heat.alarm_off": 7.5, "line.count_extra": 8, "plc.alarm": 9, "plc.alarm_off": 10,
        "batch.end": 11, "rfid.fail": 12, "run.end": 13}


def kst(s):
    return dt.datetime.fromisoformat(s).replace(tzinfo=KST)


def iso(t):
    return t.astimezone(KST).replace(tzinfo=None).isoformat(timespec="seconds")


def read_relay(path):
    """중계 기록 → dict. 운전 중에는 마지막 줄이 쓰다 만 줄일 수 있어 줄바꿈으로 끝난 줄만 본다."""
    R = {"smax": 0.0, "reg": {}, "cnt": {"D1900": [], "D1901": [], "D1902": []}, "base": {}, "hmi": [], "press_tool": [],
         "alarms": [], "acks": [], "x1500": [], "tool": [], "m1950": [], "done": False}
    last = {}
    with io.open(path, encoding="utf-8", errors="replace", newline="") as f:
        text = f.read()
    for line in text.splitlines(keepends=True):
        if not line.endswith("\n"):
            break
        if line.startswith("결과:"):
            R["done"] = True
        m = re.match(r"\s*([\d.]+)s (.*)", line)
        if not m:
            continue
        s, rest = float(m.group(1)), m.group(2).rstrip()
        R["smax"] = max(R["smax"], s)
        if (m2 := re.match(r"C 인계: PACK (\d+)(?: 판정 계획 (\S+))?", rest)):
            R["reg"].setdefault(int(m2.group(1)), (s, m2.group(2)))
        elif (m3 := re.match(r"\s*(D190[012]) = (\d+)", rest)):
            k, v = m3.group(1), int(m3.group(2))
            if k not in last:
                R["base"][k] = v                 # 처음 본 값 = 시작값(지난 회차가 남긴 수는 세지 않음)
            elif v > last[k]:
                R["cnt"][k] += [s] * (v - last[k])
            last[k] = v
        elif (m4 := re.match(r"\s*알람 (M\d+)$", rest)):
            b = m4.group(1)
            if b == "M1963":
                R["hmi"].append(s)               # HMI '격리 팩 수거 완료'(사람이 누름 · 시험 도구가 누름 모두)
            elif b == "M1960":
                R["acks"].append((s, "HMI 알람 확인 M1960"))
            elif b in ALARM_NAMES:
                R["alarms"].append((s, b))
        elif (m5 := re.match(r"\s*X1503 = 1$", rest)):
            R["acks"].append((s, "조작반 리셋 X1503"))
        elif (m6 := re.match(r"\s*X1500 = (\d)$", rest)):
            R["x1500"].append((s, int(m6.group(1))))
        elif (m7 := re.match(r"\s*M1950 = (\d)$", rest)):
            R["m1950"].append((s, int(m7.group(1))))
        elif "HMI M1963 누름" in rest:
            R["press_tool"].append(s)            # 시험 도구 PRESS(옛 기록 — WATCHX에 M1963이 없을 때)
        elif re.match(r"\*\* X150[02] 누름", rest):
            R["tool"].append((s, "press"))
        elif rest.startswith("** 다시 시작"):
            R["tool"].append((s, "restart"))
    R["acks"].sort()
    return R


def read_slots(path):
    if not os.path.exists(path):
        return {}
    with io.open(path, encoding="utf-8", errors="replace") as f:
        return {int(p): int(k) for p, k in re.findall(r"\[보관\] PACK-(\d+) 칸 (\d+)", f.read())}


def read_serve(path):
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5)
    try:
        q = lambda sql: list(c.execute(sql))
        return {
            "packs": {r[0]: r for r in q("SELECT pack_id, c_ts, cell_count, box, pack_mv FROM packs")},
            "heat": {r[0]: r for r in q("SELECT pack_id, ts, temp_x10, hot, forced FROM storage_heat")},
            "meas": q("SELECT id, ts, pack_id, station, cell_count, retest_count, dv_mv, ir_x100, temp_x10, verdict FROM measurements ORDER BY id"),
            "res": {r[0]: r for r in q("SELECT pack_id, ts, station, cell_count, result, ng_cause, verdict, retest_count FROM results")},
            "batches": q("SELECT id, ts, pack_from, pack_to, packs, good, ng, iso, yield_x10 FROM batches ORDER BY id"),
            "rfid": q("SELECT id, ts, station, status, serial, note FROM rfid_failures ORDER BY id"),
        }
    finally:
        c.close()


def alarm_spans(R, final):
    """PLC 알람 켜짐 → 꺼짐 짝. 래더 알람은 '알람 확인(M1960) · 조작반 리셋(X1503)'까지 걸려 있음,
    비상정지(M1500 = NOT X1500)는 X1500 복귀(없으면 시험 도구 '다시 시작' · M1950 = 1). 끝까지 없으면 운전 끝으로."""
    spans, n = [], {}
    for s, b in sorted(R["alarms"]):
        k = n[b] = n.get(b, 0) + 1
        if b == "M1500":
            # X1500 복귀가 기록돼 있으면 그것, 없으면 '운전 다시 시작(M1950 = 1)' · 시험 도구 '다시 시작' 중 먼저 온 것
            off = next(((t, "비상정지 풀림 X1500") for t, v in R["x1500"] if t > s and v == 1), None) \
                or min([c for c in (next(((t, "다시 시작(시험 도구)") for t, w in R["tool"] if t > s and w == "restart"), None),
                                    next(((t, "운전 다시 시작 M1950") for t, v in R["m1950"] if t > s and v == 1), None)) if c],
                       default=None)
        else:
            off = next(((t, by) for t, by in R["acks"] if t > s), None)
        if off is None and final:
            off = (R["smax"], "운전 끝(해제 기록 없음)")
        spans.append((b, k, s, off))
    return spans


def derive(info, t0, R, slots, db, final, now=None):
    """기록 → 사건 목록 [(키, 종류, 팩, 시각, 값)]. 같은 기록이면 항상 같은 목록(키가 같으면 일지에 한 번만)."""
    T = lambda s: t0 + dt.timedelta(seconds=s)
    ev = [("run.start", "run.start", None, t0, info)]
    reg = R["reg"]
    pids = sorted(p for p in reg if p in db["packs"])
    # 라인 상태: 운전(M1950) · 비상정지(M1500 켜짐 ~ 풀림)
    spans = alarm_spans(R, final)
    pts = [(s, 0, v) for s, v in R["m1950"]] + [(s, 1, 1) for b, k, s, off in spans if b == "M1500"] \
        + [(off[0], 1, 0) for b, k, s, off in spans if b == "M1500" and off and not off[1].startswith("운전 끝")]
    run_, es, cur, n = 0, 0, None, 0
    for s, typ, v in sorted(pts):
        if typ == 0:
            run_ = v
        else:
            es = v
        st = "비상정지" if es else ("운전" if run_ else "정지")
        if st != cur:
            n, cur = n + 1, st
            ev.append((f"state/{n}", "line.state", None, T(s), {"state": st}))
    for b, k, s, off in spans:
        ev.append((f"alarm/{b}/{k}", "plc.alarm", None, T(s), {"bit": b, "name": ALARM_NAMES[b], "nth": k}))
        if off:
            ev.append((f"alarm_off/{b}/{k}", "plc.alarm_off", None, T(off[0]), {"bit": b, "nth": k, "on_at": iso(T(s)), "by": off[1]}))
    for p in pids:
        _, _, n_, box, mv = db["packs"][p]
        ev.append((f"handoff/{p}", "pack.handoff", p, T(reg[p][0]), {"cells": n_, "box": box, "mv": mv, "plan": reg[p][1]}))
    # 랙 보관: 칸 번호는 계측 엔진 기록에서. 안 보이면 운전 중에는 15초 기다리고, 그래도 없으면 빈칸 근사
    stored, retrieved = {}, {}
    for p in pids:
        if p not in db["heat"]:
            continue
        _, t, temp, hot, forced = db["heat"][p]
        at, slot, d = kst(t), slots.get(p), {"temp_x10": temp, "hot": bool(hot), "forced": bool(forced)}
        if slot is None:
            if not final and now is not None and (now - at).total_seconds() < 15:
                continue
            busy = {sl for q_, (a_, sl) in stored.items() if q_ not in retrieved or retrieved[q_] > at}
            cols = (1, 2, 3) if db["packs"][p][2] == 4 else (4, 5, 6)
            slot = next((r * 6 + cl for r in range(4) for cl in cols if r * 6 + cl not in busy), 1)
            d["slot_approx"] = "계측 엔진 기록에 칸 번호 없음 → 빈칸 근사"
        d = {"slot": slot, **d}
        stored[p] = (at, slot)
        ev.append((f"stored/{p}", "pack.stored", p, at, d))
        if hot:   # 보관 중 발열 알람 켜짐(꺼짐은 아래 격리 수거 · 운전 끝)
            ev.append((f"heat/{p}", "heat.alarm", p, at, {"temp_x10": temp, "slot": slot}))
        # 랙 출고 시각은 라인 기록에 없음 → 근사(첫 검사 30초 전 · 격리는 격리 판정 20초 전)
        first = next((m for m in db["meas"] if m[2] == p and m[3] != 0), None)
        r = db["res"].get(p)
        if r and r[4] == "ISO":
            rt, rule = kst(r[1]) - 20 * SEC, "격리 판정 20초 전(근사)"
        elif first:
            rt, rule = kst(first[1]) - 30 * SEC, "첫 검사 30초 전(근사)"
        else:
            continue
        if rt < at:
            rt = at + 5 * SEC
        retrieved[p] = rt
        ev.append((f"retrieved/{p}", "pack.retrieved", p, rt, {"slot": slot, "approx": rule}))
    for mid, t, p, stn, n_, rc, dv, ir, temp, v in db["meas"]:
        if p in reg:
            ev.append((f"measured/{mid}", "pack.measured", p, kst(t),
                       {"station": stn, "cells": n_, "attempt": rc + 1, "dv_mv": dv, "ir_x100": ir, "temp_x10": temp, "verdict": v}))
    for p in pids:
        if p in db["res"]:
            _, t, stn, n_, r, cause, v, rc = db["res"][p]
            ev.append((f"result/{p}", "pack.result", p, kst(t),
                       {"result": r, "cause": cause, "station": stn, "verdict": v, "retest_count": rc}))
    # 분류 · 출하: 카운터가 1 오를 때마다, 그 시각까지 판정이 난 같은 결과의 팩 중 가장 먼저 판정된 팩에 짝지음.
    # 짝지을 팩이 없으면(RFID 판독 실패 팩처럼 PLC만 센 상자) line.count_extra. RFID 실패가 있던 운전은 짝이 틀릴 수 있다고 표시.
    note = "카운터 순서로 짝지음" + (f" — RFID 판독 실패 {len(db['rfid'])}건이 있어 틀릴 수 있음" if db["rfid"] else "")
    hmi = R["hmi"] if R["hmi"] else R["press_tool"]
    hot_packs = {p for p in stored if db["heat"][p][3]}   # 발열 알람이 켜진 팩(일지에 heat.alarm을 적은 팩)
    heat_off = {}
    for kind, by, times in (("GOOD", "D1900", R["cnt"]["D1900"]), ("NG", "D1901", R["cnt"]["D1901"]),
                            ("ISO", "HMI M1963", hmi)):
        order = sorted((p for p in pids if p in db["res"] and db["res"][p][4] == kind), key=lambda p: (db["res"][p][1], p))
        used = set()
        for i, s in enumerate(times, 1):
            p = next((q for q in order if q not in used and kst(db["res"][q][1]) <= T(s) + 2 * SEC), None)
            if p is None:
                if final or (now is not None and (now - T(s)).total_seconds() > 60):
                    ev.append((f"extra/{kind}/{i}", "line.count_extra", None, T(s), {"result": kind, "by": by, "nth": i}))
                continue
            used.add(p)
            ev.append((f"out/{kind}/{i}", "pack.out", p, T(s), {"result": kind, "by": by, "nth": i, "match": note}))
            if kind == "ISO" and p in hot_packs:   # 격리 팩 수거 = 발열 알람 확인 · 해제
                heat_off[p] = T(s)
                ev.append((f"heat_off/{p}", "heat.alarm_off", p, T(s), {"how": "hmi", "by": by}))
    for bid, t, a, b, n_, g, ng, iso_, y in db["batches"]:
        ev.append((f"batch/{bid}", "batch.end", None, kst(t),
                   {"pack_from": a, "pack_to": b, "packs": n_, "good": g, "ng": ng, "iso": iso_, "yield_x10": y}))
    for rid, t, stn, status, serial, note_ in db["rfid"]:
        ev.append((f"rfid/{rid}", "rfid.fail", None, kst(t), {"station": stn, "status": status, "serial": serial, "note": note_}))
    if final:
        end = max([T(R["smax"])] + [e[3] for e in ev])
        for p in sorted(hot_packs - set(heat_off)):   # 수거 기록이 없는 발열 알람은 운전 끝에 닫음(열린 알람이 영영 남지 않게)
            ev.append((f"heat_off/{p}", "heat.alarm_off", p, end, {"how": "run_end", "by": "운전 끝(수거 기록 없음)"}))
        ev.append(("run.end", "run.end", None, end, {"complete": R["done"], "relay_s": R["smax"], "counter_base": R["base"]}))
    return ev


def write(ob, run_key, evs):
    now = iso(dt.datetime.now(KST))
    rows = [(event_id(run_key, k), run_key, kind, p, iso(at), json.dumps(d, ensure_ascii=False), now)
            for k, kind, p, at, d in sorted(evs, key=lambda e: (e[3], RANK[e[1]], e[2] or 0, e[0]))]
    before = ob.total_changes
    ob.executemany("INSERT OR IGNORE INTO events (event_id, run_key, kind, pack, at, data, written_at) VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
    ob.commit()
    return ob.total_changes - before


def run_key_for(ob, name, db, t0_guess, t0_from):
    """운전 키는 계측 엔진 DB의 첫 C 인계 시각으로(복사해도 같음). 중계 시작 시각은 처음 정한 값을 계속 씀."""
    first = min((kst(r[1]) for r in db["packs"].values()), default=t0_guess)
    key = f"{name}@{first:%Y%m%dT%H%M%S}"
    r = ob.execute("SELECT t0 FROM runs WHERE run_key = ?", (key,)).fetchone()
    if r:
        return key, kst(r[0])
    ob.execute("INSERT INTO runs (run_key, name, t0, t0_from) VALUES (?, ?, ?, ?)", (key, name, iso(t0_guess), t0_from))
    ob.commit()
    return key, t0_guess


def file_t0(path, smax):
    """끝난 기록의 중계 시작 시각: 파일 만든 시각. 복사본이면(만든 시각이 내용보다 늦음) 마지막 수정 시각 − 마지막 초로 근사."""
    st = os.stat(path)
    if st.st_ctime <= st.st_mtime - smax + 5:
        return dt.datetime.fromtimestamp(st.st_ctime, KST).replace(microsecond=0), "중계 기록 파일 만든 시각"
    return dt.datetime.fromtimestamp(st.st_mtime - smax, KST).replace(microsecond=0), "복사본: 마지막 수정 − 마지막 초(근사)"


def main():
    ap = argparse.ArgumentParser(description="2B 사건 일지 기록기 — 라인 기록을 읽어 우리 말로 일지에 적음(라인은 건드리지 않음)")
    ap.add_argument("name", help="운전 이름(run_real.sh에 준 이름)")
    ap.add_argument("--folder", default=os.environ.get("SCADA2B_RUN_DIR", r"D:\seojung\fio_shots"),
                    help="운전 기록 폴더(run_real.sh OUT). 다른 PC는 환경 변수 SCADA2B_RUN_DIR")
    ap.add_argument("--outbox", default=OUTBOX)
    ap.add_argument("--scene", default=None)
    ap.add_argument("--ladder", default=None)
    ap.add_argument("--purpose", default="시험", help="시험 · 시연 (번역기 설정에서 공용 DB 말로 바꿈)")
    ap.add_argument("--note", default="")
    ap.add_argument("--follow", action="store_true", help="운전 중 따라가며 적음(1초마다)")
    ap.add_argument("--attach", action="store_true", help="--follow: 이미 진행 중인 중계 기록에 붙음(기록기를 다시 띄울 때)")
    ap.add_argument("--max-min", type=float, default=240, help="--follow 최대 시간(분). 넘으면 끝 사건 없이 멈춤 → 나중에 한 번에 옮기기로 마무리")
    a = ap.parse_args()
    relay_p = os.path.join(a.folder, f"{a.name}.log")
    serve_db, serve_log = os.path.join(a.folder, f"serve_{a.name}.db"), os.path.join(a.folder, f"serve_{a.name}.log")
    info = {"name": a.name, "purpose": a.purpose, "scene": a.scene, "ladder": a.ladder, "note": a.note}
    ob = open_outbox(a.outbox)
    started = time.time()

    if not a.follow:                              # 한 번에: 끝까지 적음(운전 끝 사건 포함)
        R = read_relay(relay_p)
        db = read_serve(serve_db)
        t0g, how = file_t0(relay_p, R["smax"])
        key, t0 = run_key_for(ob, a.name, db, t0g, how)
        evs = derive({**info, "t0_from": how}, t0, R, read_slots(serve_log), db, final=True)
        n = write(ob, key, evs)
        put_meta(ob, "journal", {"run_key": key, "following": False, "alive_at": iso(dt.datetime.now(KST)), "done": True})
        print(f"[일지] {key}: 사건 {len(evs)}건 중 새로 적음 {n}건 → {a.outbox}")
        return

    # 운전 중: 중계 기록이 새로 생길 때까지 기다림(run_real.sh가 점검 · 초기화 · 씬 열기 뒤에 만든다)
    print(f"[일지] {a.name}: 중계 기록 {relay_p} 기다리는 중", flush=True)
    while True:
        if os.path.exists(relay_p) and os.path.getsize(relay_p) > 0 and (a.attach or os.path.getmtime(relay_p) >= started - 5):
            break
        if time.time() - started > a.max_min * 60:
            sys.exit("[일지] 중계 기록이 생기지 않음 — 끝")
        time.sleep(0.5)
    R = read_relay(relay_p)
    est = time.time() - R["smax"]          # 처음 본 순간의 마지막 초로 거꾸로 셈(파일 만든 시각이 이상하면 이 값)
    ctime = os.stat(relay_p).st_ctime
    t0g, how = (ctime, "중계 기록 파일 만든 시각") if abs(ctime - est) < 10 else (est, "운전 중 거꾸로 셈")
    db = None
    while db is None:
        try:
            db = read_serve(serve_db)
        except sqlite3.Error as e:
            print(f"[일지] 계측 엔진 DB 읽기 잠시 실패: {e}", flush=True)
            time.sleep(1)
    key, t0 = run_key_for(ob, a.name, db, dt.datetime.fromtimestamp(t0g, KST).replace(microsecond=0), how)
    print(f"[일지] {key} 따라 적기 시작", flush=True)
    total, done_at = 0, None
    while True:
        now = dt.datetime.now(KST)
        R = read_relay(relay_p)
        if R["done"] and done_at is None:
            done_at = time.time()             # '결과:'가 나온 뒤 3초 더(계측 엔진의 마지막 기록까지)
        final = done_at is not None and time.time() - done_at > 3
        try:
            db = read_serve(serve_db)
        except sqlite3.Error as e:            # 계측 엔진이 쓰는 중이면 지난 값으로 계속
            print(f"[일지] 계측 엔진 DB 읽기 잠시 실패(지난 값으로 계속): {e}", flush=True)
            if final:
                time.sleep(1)
                continue
        evs = derive({**info, "t0_from": how}, t0, R, read_slots(serve_log), db, final=final, now=now)
        n = write(ob, key, evs)
        put_meta(ob, "journal", {"run_key": key, "following": not final, "alive_at": iso(now), "relay_s": R["smax"], "done": final})
        if n:
            total += n
            kinds = [r[0] for r in ob.execute("SELECT kind FROM events WHERE run_key = ? ORDER BY seq DESC LIMIT ?", (key, n))]
            print(f"[일지] {now:%H:%M:%S} +{n} ({', '.join(reversed(kinds))})", flush=True)
        if final:
            print(f"[일지] {key} 끝 — 이번에 적은 사건 {total}건", flush=True)
            return
        if time.time() - started > a.max_min * 60:
            print(f"[일지] {a.max_min:.0f}분이 지나 멈춤 — 운전 끝 사건은 적지 않음. 중계가 끝나면 'journal.py {a.name}'(한 번에)로 마무리", flush=True)
            put_meta(ob, "journal", {"run_key": key, "following": False, "alive_at": iso(now), "done": False})
            sys.exit(2)
        time.sleep(1)


if __name__ == "__main__":
    main()
