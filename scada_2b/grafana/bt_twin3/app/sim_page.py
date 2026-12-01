# -*- coding: utf-8 -*-
"""로컬 확인용: 운전 기록(harness 페이지) 위에 '운전 중간' 상황을 덮어써 팩 칩 · 강조 위치를 본다(DB는 안 건드림).
사용: py -3.12 sim_page.py [원본 운전=43] [multi] → _harness_runsim.html (shot.py는 RUN=sim)
      multi를 붙이면 활성 알람 2건(랙 발열 ◆ 미확인 + 재검사 ▲ 확인됨) → _harness_runsim2.html (RUN=sim2)
띠(B) · 라인(L) · 알람 표(A) · 사건 일지(EV)를 같은 알람으로 맞춰 둠(화면이 '지금 활성 알람' 하나를 기준으로 그리므로)."""
import io, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if a != "multi"]
multi = "multi" in sys.argv[1:]
run = args[0] if args else "43"
t = io.open(os.path.join(H, f"_harness_run{run}.html"), encoding="utf-8").read()
m = re.search(r"var SER = (\[.*?\]);\n", t, re.S)
S = json.loads(m.group(1))
F = {s["refId"]: s for s in S}
def col(ref, name): return next(f for f in F[ref]["fields"] if f["name"] == name)["values"]
def add_rows(ref, rows, front=False):   # 표(refId)에 줄 넣기
    s = F[ref]
    for f in s["fields"]:
        vals = [r.get(f["name"]) for r in rows]
        f["values"] = vals + f["values"] if front else f["values"] + vals
    s["length"] += len(rows)
# 팩 위치: 101·102 랙, 103 메인 검사, 104 격리 레일, 105 재검사, 106 입고
loc = col("P", "loc"); res = col("P", "result")
for i, l in enumerate(["2B-RACK", "2B-RACK", "2B-INSP", "2B-ISO", "2B-RT", "2B-IN"]):
    loc[i] = l; res[i] = None if l != "2B-ISO" else "ISO"
packs = col("R", "packs"); hot = col("R", "hot")
for i in range(len(packs)): packs[i] = None
packs[0] = "101"; packs[9] = "102"; hot[9] = True
L = {f["name"]: f for f in F["L"]["fields"]}
for k, v in {"now_rack": "● 101 · 102", "now_insp": "● 103", "now_iso": "● 104", "now_rt": "● 105", "now_in": "● 106", "hl_rack": 1}.items():
    L[k]["values"][0] = v
if multi: L["hl_rt"]["values"][0] = 1
B = {f["name"]: f for f in F["B"]["fields"]}
for k, v in {"kind": "ALARM", "loc": "랙 보관", "what": "랙 발열 · 3열 1단", "who": "PACK 102 · 보관 44.1 °C", "step1": "우선 인출 확인", "step2": "HMI 알람 확인", "step3": None,
             "note": "격리 레일로 보냄", "meta": "HEAT_RACK · 13:52:10 발생 · 미확인" + (" · 외 1건" if multi else "")}.items():
    B[k]["values"][0] = v
# 알람 표: 미확인 먼저 · 최신순(v_2b_alarm_list와 같은 순서)
al = [{"shape": "◆", "at_kst": "13:52:10", "text": "랙 보관 · 랙 발열 · 3열 1단", "state": "활성", "ack": "미확인", "unacked": True}]
if multi: al.append({"shape": "▲", "at_kst": "13:53:40", "text": "재검사 · 재검 대기 길어짐", "state": "활성", "ack": "확인", "unacked": False})
add_rows("A", al, front=True)
# 사건 일지: 알람 직전 신호(랙 보관 · 온도) + 알람 발생
add_rows("EV", [{"seq": 27.2, "event_type": "pack.stored", "station_code": "2B-ASA", "entity_id": "P0043-000102", "at": "13:51:58", "lag_s": 0.4, "payload": "{\"slot\": 10, \"temp_x10\": 412}"},
                {"seq": 27.4, "event_type": "pack.heat_measured", "station_code": "2B-ASA", "entity_id": "P0043-000102", "at": "13:52:08", "lag_s": 0.3, "payload": "{\"temp_x10\": 441}"},
                {"seq": 27.6, "event_type": "alarm.raised", "station_code": "2B-ASA", "entity_id": "P0043-000102", "at": "13:52:10", "lag_s": 0.3, "payload": "{\"code\": \"HEAT_RACK\", \"slot\": 10}"}])
t = t[:m.start(1)] + json.dumps(S, ensure_ascii=False) + t[m.end(1):]
out = "_harness_runsim2.html" if multi else "_harness_runsim.html"
io.open(os.path.join(H, out), "w", encoding="utf-8").write(t)
print("만듦", out)
