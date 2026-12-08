# -*- coding: utf-8 -*-
"""사건 일지 · 번역기 단위 시험(라인 · DB 없이, 가짜 기록으로). 사용: py -3.12 -m unittest test_adapter -v  (이 폴더에서)
11-30 점검에서 나온 문제를 그대로 시험으로 남김 — 고친 규칙이 다시 깨지면 여기서 먼저 걸린다."""
import datetime as dt, io, json, os, sys, tempfile, tomllib, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import journal as J
import translate as X

KST = J.KST
T0 = dt.datetime(2026, 11, 30, 10, 0, 0, tzinfo=KST)


def relay(lines):
    f = tempfile.NamedTemporaryFile("w", suffix=".log", delete=False, encoding="utf-8", newline="\n")
    f.write("".join(l + "\n" for l in lines))
    f.close()
    try:
        return J.read_relay(f.name)
    finally:
        os.unlink(f.name)


def at(s):
    return J.iso(T0 + dt.timedelta(seconds=s))


def db(packs, res=(), meas=(), heat=(), rfid=()):
    return {"packs": {p: (p, at(0), n, "SMALL", 14800) for p, n in packs},
            "heat": {p: (p, at(s), t, hot, 0) for p, s, t, hot in heat},
            "meas": [(i + 1, at(s), p, stn, 4, rc, 100, 600, 250, v) for i, (p, s, stn, rc, v) in enumerate(meas)],
            "res": {p: (p, at(s), 1, 4, r, c, 1, 0) for p, s, r, c in res},
            "batches": [], "rfid": [(i + 1, at(s), 1, 1, None, "") for i, s in enumerate(rfid)]}


def kinds(ev, kind):
    return [e for e in ev if e[1] == kind]


class Journal(unittest.TestCase):
    def test_counter_start_value_not_counted(self):
        # 지난 회차가 남긴 카운터 3은 출하가 아님(검토 1번: 8.8초에 출하 3건이 생기던 문제)
        R = relay(["   8.4s   D1900 = 3", "   9.0s C 인계: PACK 101 판정 계획 1", "  20.0s   D1900 = 0", " 300.0s   D1900 = 1"])
        self.assertEqual(R["base"]["D1900"], 3)
        self.assertEqual(R["cnt"]["D1900"], [300.0])

    def test_extra_count_does_not_shift_packs(self):
        # RFID 실패 상자(판정 없음)를 PLC가 먼저 세도, 그 시각엔 판정 난 팩이 없으니 짝 없음 → 뒤 팩이 밀리지 않음
        R = relay(["   9.0s C 인계: PACK 101", "  10.0s C 인계: PACK 102", "   8.0s   D1901 = 0",
                   " 100.0s   D1901 = 1", " 400.0s   D1901 = 2", " 500.0s   D1901 = 3", "결과: 끝"])
        d = db([(101, 4), (102, 4)], res=[(101, 350, "NG", "DV"), (102, 450, "NG", "IR")], rfid=[90])
        ev = J.derive({}, T0, R, {}, d, final=True)
        outs = {e[2]: e[3] for e in kinds(ev, "pack.out")}
        self.assertEqual(outs, {101: T0 + dt.timedelta(seconds=400), 102: T0 + dt.timedelta(seconds=500)})
        self.assertEqual(len(kinds(ev, "line.count_extra")), 1)
        self.assertIn("RFID 판독 실패 1건", kinds(ev, "pack.out")[0][4]["match"])

    def test_out_never_before_decision(self):
        R = relay(["   9.0s C 인계: PACK 101", "   8.0s   D1900 = 0", " 100.0s   D1900 = 1", "결과: 끝"])
        d = db([(101, 4)], res=[(101, 200, "GOOD", None)])
        ev = J.derive({}, T0, R, {}, d, final=True)
        self.assertEqual(kinds(ev, "pack.out"), [])            # 판정(200초)보다 앞선 카운트(100초)는 짝짓지 않음

    def test_hmi_press_watchx_preferred_no_double(self):
        # 시험 도구 PRESS 줄과 WATCHX 'M1963' 줄이 같이 있어도 수거는 1번
        R = relay(["   9.0s C 인계: PACK 101", " 290.0s ** HMI M1963 누름 (D1902=1 뒤 8s)", " 290.2s   알람 M1963", "결과: 끝"])
        d = db([(101, 4)], res=[(101, 250, "ISO", "TEMP")])
        ev = J.derive({}, T0, R, {}, d, final=True)
        self.assertEqual([e[3] for e in kinds(ev, "pack.out")], [T0 + dt.timedelta(seconds=290.2)])

    def test_alarm_cleared_by_reset_and_estop_states(self):
        R = relay(["   6.8s 운전 시작(M1950 SET)", "   8.4s   M1950 = 1", " 100.0s   알람 M1958", " 160.0s   X1503 = 1",
                   " 200.0s ** X1500 누름 (Y1914=1)", " 201.0s   알람 M1500", " 201.1s   M1950 = 0", " 209.0s   M1950 = 1",
                   " 211.0s ** 다시 시작 M1950=1", " 300.0s   알람 M1955", "결과: 끝"])
        ev = J.derive({}, T0, R, {}, db([]), final=True)
        offs = {e[4]["bit"]: (e[3], e[4]["by"]) for e in kinds(ev, "plc.alarm_off")}
        self.assertEqual(offs["M1958"], (T0 + dt.timedelta(seconds=160), "조작반 리셋 X1503"))
        self.assertEqual(offs["M1500"][0], T0 + dt.timedelta(seconds=209))   # 다시 시작 중 먼저 온 M1950 = 1
        self.assertTrue(offs["M1955"][1].startswith("운전 끝"))               # 끝까지 확인 없음
        self.assertEqual([e[4]["state"] for e in kinds(ev, "line.state")], ["운전", "비상정지", "운전"])

    def test_no_run_end_until_final(self):
        R = relay(["   9.0s C 인계: PACK 101"])
        self.assertEqual(kinds(J.derive({}, T0, R, {}, db([(101, 4)]), final=False, now=T0), "run.end"), [])

    def test_heat_alarm_on_and_off_by_hmi(self):
        # 12-01: 발열 알람 켜짐(랙 보관) · 꺼짐(HMI 격리 수거)을 일지 사건으로 따로 → 번역기는 event_log로만
        R = relay(["   9.0s C 인계: PACK 101", " 290.0s   알람 M1963", "결과: 끝"])
        d = db([(101, 4)], heat=[(101, 100, 438, 1)], res=[(101, 250, "ISO", "TEMP")])
        ev = J.derive({}, T0, R, {101: 2}, d, final=True)
        self.assertEqual([(e[2], e[3]) for e in kinds(ev, "heat.alarm")], [(101, T0 + dt.timedelta(seconds=100))])
        off = kinds(ev, "heat.alarm_off")
        self.assertEqual([(e[2], e[3], e[4]["how"]) for e in off], [(101, T0 + dt.timedelta(seconds=290), "hmi")])

    def test_heat_alarm_closed_at_run_end_only_when_final(self):
        R = relay(["   9.0s C 인계: PACK 101", " 400.0s   D1900 = 0"])
        d = db([(101, 4)], heat=[(101, 100, 438, 1)], res=[(101, 250, "ISO", "TEMP")])
        self.assertEqual(kinds(J.derive({}, T0, R, {101: 2}, d, final=False, now=T0 + dt.timedelta(seconds=500)), "heat.alarm_off"), [])
        off = kinds(J.derive({}, T0, R, {101: 2}, d, final=True), "heat.alarm_off")
        self.assertEqual([e[4]["how"] for e in off], ["run_end"])

    def test_same_records_same_keys(self):
        R = relay(["   9.0s C 인계: PACK 101", "결과: 끝"])
        d = db([(101, 4)], heat=[(101, 100, 300, 0)], meas=[(101, 150, 1, 0, 1)], res=[(101, 150, "GOOD", None)])
        a = [e[0] for e in J.derive({}, T0, R, {101: 3}, d, final=True)]
        b = [e[0] for e in J.derive({}, T0, R, {101: 3}, d, final=True)]
        self.assertEqual(a, b)


CFG = tomllib.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config_local.toml"), "rb"))


class Translator(unittest.TestCase):
    def test_password_never_on_command_line(self):
        self.assertEqual(X.split_password("host=h port=5433 dbname=battery user=w password=s3cr'et x=1"),
                         ("host=h port=5433 dbname=battery user=w x=1", "s3cr'et"))
        self.assertEqual(X.split_password("host=h password='a b\\'c' user=w"), ("host=h user=w", "a b'c"))
        self.assertEqual(X.split_password("postgresql://w:pw@127.0.0.1:5433/battery"), ("postgresql://w@127.0.0.1:5433/battery", "pw"))
        self.assertEqual(X.split_password("host=h user=w"), ("host=h user=w", None))

    def test_dollar_tag_in_value(self):
        sql = X.do_block("SELECT '$ev$';")
        self.assertTrue(sql.startswith("DO $ev1$"))

    def ev(self, kind, data, pack=101):
        return (1, "00000000-0000-0000-0000-000000000001", "x@1", kind, pack, "2026-11-30T10:00:00", json.dumps(data, ensure_ascii=False))

    def test_update_events_fail_when_nothing_to_update(self):
        r = X.Rules(CFG)
        for kind, data in (("pack.retrieved", {"slot": 1, "approx": "근사"}), ("pack.out", {"result": "GOOD"}),
                           ("plc.alarm_off", {"bit": "M1958", "on_at": "2026-11-30T09:59:00", "by": "리셋"}),
                           ("heat.alarm_off", {"how": "hmi", "by": "HMI M1963"})):
            self.assertIn("ERRCODE = 'P0002'", r.event(self.ev(kind, data), 7, 5), kind)

    # ── 12-01 2A 방식에 맞춘 규칙 ──
    def test_pack_id_matches_2a_cell_id_shape(self):
        self.assertEqual(X.Rules(CFG).pack_id(20, 103), "P0020-000103")   # 2A 셀 R<run 4>-<6>, 상자 B<run>-<등급><3>과 겹치지 않음

    def test_ir_in_uohm(self):
        r = X.Rules(CFG)
        self.assertEqual(r.ir(1007), 10070)                               # 우리 기록 0.01 mΩ → µΩ
        sql = r.event(self.ev("pack.measured", {"station": 1, "cells": 4, "attempt": 1, "dv_mv": 1, "ir_x100": 1007, "temp_x10": 1, "verdict": 2}), 7, 3)
        self.assertIn("ir_uohm", sql)
        self.assertIn('"ir_uohm": 10070', sql)                           # payload도 µΩ
        self.assertNotIn("ir_x100", sql)

    def test_alarm_only_through_event_log(self):
        sql = X.Rules(CFG).event(self.ev("plc.alarm", {"bit": "M1500", "name": "비상정지", "nth": 1}, None), 7, 4)
        self.assertNotIn("INSERT INTO alarm", sql)
        self.assertNotIn("UPDATE alarm", sql)
        self.assertIn("'alarm.raised'", sql)
        self.assertIn('"code": "ESTOP"', sql)
        self.assertIn('"priority": "EMERGENCY"', sql)                    # 08 트리거 → 심각도 3
        self.assertIn("event_projection", sql)                            # 옮기기 실패면 '실패'로

    def test_alarm_off_is_acked_then_cleared(self):
        ev = self.ev("plc.alarm_off", {"bit": "M1958", "nth": 1, "on_at": "2026-11-30T09:59:00", "by": "조작반 리셋 X1503"}, None)
        sql = X.Rules(CFG).event(ev, 7, 9)
        a, c = sql.index("'alarm.acked'"), sql.index("'alarm.cleared'")
        self.assertLess(a, c)                                             # 08 트리거: 확인(acked)은 열린 알람에만 → 먼저
        self.assertIn(X.derived_id(ev[1], "alarm.cleared"), sql)          # 파생 사건 번호는 정해진 값(다시 보내도 같음)
        self.assertIn(", 9, NULL)", sql)                                  # acked 순번 9
        self.assertIn(", 10, NULL)", sql)                                 # cleared 순번 10
        self.assertNotIn("UPDATE alarm", sql)

    def test_alarm_off_after_scada_ack(self):
        # 12-07 운전 #57: 조작 화면에서 먼저 '확인'한 알람은 08이 우리 acked를 건너뜀 → 실패로 두지 않고 cleared까지 감
        ev = self.ev("heat.alarm_off", {"how": "hmi", "by": "HMI M1963"}, 104)
        sql = X.Rules(CFG).event(ev, 7, 9)
        a, c = sql.index("'alarm.acked'"), sql.index("'alarm.cleared'")
        skip = sql.index("'skip: no open alarm'")
        self.assertLess(a, skip); self.assertLess(skip, c)                # 건너뜀 허용은 acked 확인에만
        self.assertIn("acked_at IS NOT NULL", sql)                        # 이미 확인된 채 열린 알람이 있을 때만
        self.assertEqual(sql.count("'skip: no open alarm'"), 1)           # cleared 확인은 그대로 엄격

    def test_seq_per_run_without_gaps(self):
        f = tempfile.NamedTemporaryFile(suffix=".db", delete=False); f.close()
        try:
            ob = X.open_outbox(f.name)
            rows = [("run.start", None), ("pack.handoff", 101), ("plc.alarm", None), ("plc.alarm_off", None), ("pack.out", 101)]
            for i, (k, p) in enumerate(rows):
                ob.execute("INSERT INTO events (event_id, run_key, kind, pack, at, data, written_at) VALUES (?, 'x@1', ?, ?, ?, '{}', '')",
                           (f"e{i}", k, p, f"2026-11-30T10:00:0{i}"))
            ob.commit()
            m = X.Sender(CFG, ob).seq_map({"x@1"})
            self.assertEqual([m[f"e{i}"] for i in range(5)], [1, 2, 3, 4, 6])   # 해제는 2칸(acked · cleared)
            ob.close()
        finally:
            os.unlink(f.name)

    def test_criteria_at_measurement_time(self):
        sql = X.Rules(CFG).event(self.ev("pack.measured", {"station": 1, "cells": 4, "attempt": 1, "dv_mv": 1, "ir_x100": 1, "temp_x10": 1, "verdict": 1}), 7, 2)
        self.assertIn("valid_from <= '2026-11-30 01:00:00+00'", sql)

    def test_backfill_does_not_close_newer_state(self):
        sql = X.Rules(CFG).event(self.ev("line.state", {"state": "운전"}, None), 7)
        self.assertIn("started_at >", sql)                    # 더 나중 상태가 열려 있으면 닫힌 구간으로만

    def test_direct_sql_leaves_api_client_null(self):
        sql = X.Rules(CFG).event(self.ev("batch.end", {}, None), 7)
        self.assertTrue(sql.rstrip().split("\n")[2].rstrip().endswith("NULL)"))

    def test_sqlstate_classes(self):
        self.assertTrue("57014".startswith(X.DEST_CLASSES))   # statement_timeout → 보낼 곳 문제(격리 안 함)
        self.assertIn("42501", X.DEST_CODES)                  # 권한 → 보낼 곳 문제
        self.assertFalse("23503".startswith(X.DEST_CLASSES))  # FK → 형식 문제


if __name__ == "__main__":
    unittest.main()
