# -*- coding: utf-8 -*-
"""2B Grafana 대시보드 JSON 만들기 (시안). 패널은 12_2b_views.sql의 뷰만 읽는다(12-01 번호 바뀜, 예전 09_2b_views).
사용: py -3.12 grafana/build_dashboards.py  → grafana/dashboards/2b/*.json
데이터 소스는 2A와 같은 이름 · UID 'battery-db' (대시보드 JSON을 팀끼리 가져다 쓸 수 있게)."""
import io, json, os
H = os.path.dirname(os.path.abspath(__file__))
DS = {"type": "grafana-postgresql-datasource", "uid": "battery-db"}
GREEN, AMBER, RED, BLUE, GREY = "#159A6C", "#F2B705", "#D9480F", "#4F7DF3", "#8F9BBB"
_id = [0]


def nid():
    _id[0] += 1
    return _id[0]


def q(sql, fmt="table", ref="A"):
    return {"datasource": DS, "refId": ref, "rawQuery": True, "editorMode": "code", "format": fmt, "rawSql": " ".join(sql.split())}


def stat(title, sql, x, y, w=4, h=4, unit="none", color=BLUE, thresholds=None, decimals=None, text_mode="value", desc=""):
    steps = thresholds or [{"color": color, "value": None}]
    p = {"id": nid(), "type": "stat", "title": title, "description": desc, "datasource": DS, "gridPos": {"x": x, "y": y, "w": w, "h": h},
         "targets": [q(sql)],
         "fieldConfig": {"defaults": {"unit": unit, "color": {"mode": "thresholds"}, "thresholds": {"mode": "absolute", "steps": steps},
                                      "noValue": "미수집"}, "overrides": []},
         "options": {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "/.*/", "values": False}, "colorMode": "background",
                     "graphMode": "none", "textMode": text_mode, "justifyMode": "center", "orientation": "auto", "wideLayout": True}}
    if decimals is not None:
        p["fieldConfig"]["defaults"]["decimals"] = decimals
    return p


def table(title, sql, x, y, w, h, overrides=None, desc="", sort=None, novalue="기록 없음"):
    p = {"id": nid(), "type": "table", "title": title, "description": desc, "datasource": DS, "gridPos": {"x": x, "y": y, "w": w, "h": h},
         "targets": [q(sql)],
         "fieldConfig": {"defaults": {"custom": {"align": "center", "cellOptions": {"type": "auto"}, "inspect": False, "minWidth": 50}, "noValue": novalue},
                         "overrides": overrides or []},
         "options": {"showHeader": True, "cellHeight": "sm", "footer": {"show": False}}}
    if sort:
        p["options"]["sortBy"] = [{"displayName": sort, "desc": False}]
    return p


def color_col(name, steps, unit=None, mode="color-background"):
    props = [{"id": "custom.cellOptions", "value": {"type": mode, "mode": "basic"}},
             {"id": "thresholds", "value": {"mode": "absolute", "steps": steps}}, {"id": "color", "value": {"mode": "thresholds"}}]
    if unit:
        props.append({"id": "unit", "value": unit})
    return {"matcher": {"id": "byName", "options": name}, "properties": props}


def text_color(name, mapping):
    return {"matcher": {"id": "byName", "options": name},
            "properties": [{"id": "custom.cellOptions", "value": {"type": "color-text"}},
                           {"id": "mappings", "value": [{"type": "value", "options": {k: {"color": v, "index": i} for i, (k, v) in enumerate(mapping.items())}}]}]}


RUN = "$run_id"
EST = ("크레인 A 입고 → 크레인 B 출고. 출고 시각은 근사 — 라인이 출고 순간을 남기지 않아 '첫 검사 30초 전'(격리는 '격리 판정 20초 전')으로 둠 "
       "(post_storage.retrieved_est = true).")
RUN_VAR = {"name": "run_id", "label": "운전", "type": "query", "datasource": DS, "refresh": 1, "sort": 0, "includeAll": False, "multi": False,
           "query": "SELECT run_id AS __value, '#' || run_id || ' · ' || to_char(started_at AT TIME ZONE 'Asia/Seoul', 'MM-DD HH24:MI') || ' · ' "
                    "|| coalesce(scene_version, '') || CASE WHEN purpose = 'fake' THEN ' · 시험 기록' ELSE '' END AS __text "
                    "FROM sim_run WHERE line = '2B' ORDER BY run_id DESC",
           "definition": "2B 운전 목록", "current": {}, "options": [], "hide": 0}


def dashboard(uid, title, panels, variables, refresh="30s", tags=("2B", "시안")):
    return {"uid": uid, "title": title, "tags": list(tags), "timezone": "Asia/Seoul", "editable": True, "graphTooltip": 1,
            "refresh": refresh, "schemaVersion": 41, "time": {"from": "now-7d", "to": "now"},
            "templating": {"list": variables}, "panels": panels,
            "links": [{"title": "01 메인", "type": "link", "url": "/d/cellect-2b-main?${run_id:queryparam}", "icon": "dashboard"},
                      {"title": "02 품질 · 추적", "type": "link", "url": "/d/cellect-2b-quality?${run_id:queryparam}", "icon": "dashboard"},
                      {"title": "03 보관 · 격리", "type": "link", "url": "/d/cellect-2b-storage?${run_id:queryparam}", "icon": "dashboard"},
                      {"title": "04 흐름 · 리드타임", "type": "link", "url": "/d/cellect-2b-flow?${run_id:queryparam}", "icon": "dashboard"},
                      {"title": "트윈 · 조작", "type": "link", "url": "/d/cellect-2b-twin3?var-view=ctl", "icon": "dashboard"}]}


def feed_stat():
    """2B 수신 상태: v_2b_feed(수집기 행 + 열린 운전) — '라인 쉼'과 '수신 끊김'을 구분"""
    p = stat("2B 수신 상태", "SELECT label FROM v_2b_feed", 10, 0, 4, 3, color=GREY,
             desc="v_2b_feed: 번역기가 30초마다 남기는 수신 상태(collector_health · v_collector_status, 2A와 같은 표 · 90초 넘으면 끊김) + 열린 운전. 운전 중 · 수신 정상 / 라인 쉼 · 수집기 정상(초록), "
                  "밀림 · 실패 사건(노랑), 수신 끊김(운전 중) · 일지 기록기 멈춤(빨강), 라인 · 수집기 꺼짐(회색)")
    p["fieldConfig"]["defaults"]["mappings"] = [
        {"type": "regex", "options": {"pattern": pat, "result": {"color": col, "index": i}}}
        for i, (pat, col) in enumerate([("^운전 중.*", GREEN), ("^라인 쉼.*", GREEN), ("^(밀림|실패).*", AMBER),
                                        ("^(수신 끊김|일지 기록기).*", RED), ("^라인 · 수집기 꺼짐$", GREY)])]
    return p


# ── 01 메인 · 운전 총괄 ───────────────────────────────────────────────────────
_id[0] = 0
K = f"FROM v_2b_run_kpi WHERE run_id = {RUN}"
main = [
    stat("선택 운전", f"SELECT '#' || run_id || ' · ' || coalesce(scene_version, '') AS v {K}", 0, 0, 6, 3, text_mode="value", color="#1E2A4F"),
    stat("데이터 종류", f"SELECT CASE WHEN purpose = 'fake' THEN '시험 기록 (fake)' ELSE '실데이터' END AS v {K}", 6, 0, 4, 3, color="#2A3866",
         desc="purpose = 'fake' 는 우리 실제 PLC 시험 기록을 옮긴 화면 개발용 데이터"),
    feed_stat(),
    stat("열린 알람 (2B)", "SELECT count(*) FROM v_alarm_active WHERE line = '2B'", 14, 0, 4, 3,
         thresholds=[{"color": GREEN, "value": None}, {"color": AMBER, "value": 1}, {"color": RED, "value": 3}]),
    stat("라인 상태", "SELECT state FROM v_station_now WHERE station_code = '2B-LINE'", 18, 0, 6, 3, color=GREY),

    stat("투입 팩", f"SELECT packs_in {K}", 0, 3, 4, 4, color=BLUE),
    stat("GOOD", f"SELECT good {K}", 4, 3, 4, 4, color=GREEN),
    stat("NG", f"SELECT ng {K}", 8, 3, 4, 4, color=RED),
    stat("발열 격리", f"SELECT iso {K}", 12, 3, 4, 4, color=AMBER),
    stat("수율 (격리 포함)", f"SELECT yield_pct {K}", 16, 3, 4, 4, unit="percent", decimals=1,
         thresholds=[{"color": RED, "value": None}, {"color": AMBER, "value": 70}, {"color": GREEN, "value": 85}],
         desc="GOOD / 판정 끝난 팩(GOOD + NG + 격리). HMI 운전 현황 수율과 같은 정의"),
    stat("재검 회복", f"SELECT retest_recovered || ' / ' || retested AS v {K}", 20, 3, 4, 4, color="#2A3866",
         desc="재검사를 받은 팩 중 GOOD으로 돌아온 팩"),

    {"id": nid(), "type": "piechart", "title": "판정 구성", "datasource": DS, "gridPos": {"x": 0, "y": 7, "w": 6, "h": 9},
     "targets": [q(f"SELECT good AS \"GOOD\", ng AS \"NG\", iso AS \"발열 격리\" {K}")],
     "fieldConfig": {"defaults": {"color": {"mode": "fixed"}}, "overrides": [
         {"matcher": {"id": "byName", "options": n}, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": c}}]}
         for n, c in (("GOOD", GREEN), ("NG", RED), ("발열 격리", AMBER))]},
     "options": {"pieType": "donut", "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                 "legend": {"displayMode": "list", "placement": "bottom", "values": ["value"]}, "displayLabels": ["value"]}},

    table("AS/RS 랙 24칸 · 이 운전의 보관 기록 (칸 = 최고 보관 온도 °C)",
          f"""SELECT r.rack_row AS "단",
                 max(CASE WHEN rack_col = 1 THEN storage_temp_c END) AS "1열 4S", max(CASE WHEN rack_col = 2 THEN storage_temp_c END) AS "2열 4S",
                 max(CASE WHEN rack_col = 3 THEN storage_temp_c END) AS "3열 4S", max(CASE WHEN rack_col = 4 THEN storage_temp_c END) AS "4열 6S",
                 max(CASE WHEN rack_col = 5 THEN storage_temp_c END) AS "5열 6S", max(CASE WHEN rack_col = 6 THEN storage_temp_c END) AS "6열 6S"
              FROM generate_series(1, 4) g(rack_row)
              LEFT JOIN v_2b_rack r ON r.rack_row = g.rack_row AND r.run_id = {RUN}
              GROUP BY 1 ORDER BY 1 DESC""".replace("r.rack_row AS", "g.rack_row AS"),
          6, 7, 10, 9,
          overrides=[color_col(c, [{"color": "#2A3866", "value": None}, {"color": BLUE, "value": 1}, {"color": AMBER, "value": 35}, {"color": RED, "value": 41}], unit="celsius")
                     for c in ("1열 4S", "2열 4S", "3열 4S", "4열 6S", "5열 6S", "6열 6S")],
          novalue="", desc="관통형 랙: 크레인 A 입고 → 크레인 B 출고. 칸 값 = 이 운전에서 그 칸에 보관된 팩의 최고 보관 온도. 41 °C 이상이면 발열 → 우선 인출 · 격리. (칸 위치는 시험 기록에 없어 4S 1~3열 · 6S 4~6열 빈칸 순서로 근사)"),

    table("NG · 격리 원인", f"SELECT result AS \"결과\", cause AS \"원인\", packs AS \"팩\" FROM v_2b_ng_cause WHERE run_id = {RUN} ORDER BY packs DESC",
          16, 7, 8, 4, overrides=[text_color("결과", {"NG": RED, "ISO": AMBER})]),
    stat("평균 보관 시간 (근사)", f"SELECT avg_dwell_s {K}", 16, 11, 4, 5, unit="s", color="#2A3866", desc=EST),
    stat("시간당 처리", f"SELECT packs_per_hour {K}", 20, 11, 4, 5, unit="none", decimals=1, color="#2A3866", desc="팩 / 시간 (입고 간격 기준)"),

    table("알람 이력 (이 운전)",
          f"""SELECT a.raised_at AS "발생", a.code AS "코드", a.station_code AS "위치", a.message AS "내용",
                    a.acked_at AS "확인", a.acked_by AS "확인자", a.cleared_at AS "해제"
              FROM alarm a WHERE a.run_id = {RUN} ORDER BY a.raised_at DESC""", 0, 16, 14, 7),
    table("운전 비교 (2B 전체)",
          """SELECT run_id AS rid, '#' || run_id AS "운전", to_char(started_at AT TIME ZONE 'Asia/Seoul', 'MM-DD HH24:MI') AS "시작", scene_version AS "씬",
                    packs_in AS "투입", good AS "GOOD", ng AS "NG", iso AS "격리", yield_pct AS "수율 %", retested AS "재검"
             FROM v_2b_run_kpi ORDER BY run_id DESC""", 14, 16, 10, 7,
          overrides=[color_col("수율 %", [{"color": RED, "value": None}, {"color": AMBER, "value": 70}, {"color": GREEN, "value": 85}], mode="color-text"),
                     {"matcher": {"id": "byName", "options": "rid"}, "properties": [{"id": "custom.hidden", "value": True}]},
                     {"matcher": {"id": "byName", "options": "운전"}, "properties": [{"id": "links", "value": [
                         {"title": "이 운전 보기", "url": "/d/cellect-2b-main?var-run_id=${__data.fields.rid}"},
                         {"title": "이 운전 흐름 · 리드타임", "url": "/d/cellect-2b-flow?var-run_id=${__data.fields.rid}"}]}]}],
          desc="운전 번호를 누르면 그 운전으로 이동"),
]

# ── 02 품질 · 추적 ────────────────────────────────────────────────────────────
_id[0] = 100
PACK_VAR = {"name": "pack_id", "label": "팩", "type": "query", "datasource": DS, "refresh": 2, "sort": 0, "includeAll": False, "multi": False,
            "query": "SELECT pack_id AS __value, 'PACK ' || plc_no || ' · ' || pack_type || 'S' || coalesce(' · ' || r.result, '') AS __text "
                     "FROM post_pack p LEFT JOIN post_result r USING (pack_id) WHERE run_id = $run_id ORDER BY plc_no",
            "definition": "선택 운전의 팩", "current": {}, "options": [], "hide": 0}


def ratio_bar(title, col, warn, x, y, w, desc):
    steps = [{"color": GREEN, "value": None}] + ([{"color": AMBER, "value": warn}] if warn else []) + [{"color": RED, "value": 100}]
    return {"id": nid(), "type": "barchart", "title": title, "description": desc, "datasource": DS, "gridPos": {"x": x, "y": y, "w": w, "h": 8},
            "targets": [q(f"""SELECT 'PACK ' || plc_no || ' ' || pack_kind || CASE WHEN attempt > 1 THEN ' 재검' ELSE '' END AS "팩",
                                    round(100 * {col}, 1) AS "NG 기준 대비 %"
                             FROM v_2b_test WHERE run_id = {RUN} ORDER BY measured_at""")],
            "fieldConfig": {"defaults": {"unit": "percent", "min": 0, "max": 130, "color": {"mode": "thresholds"},
                                         "thresholds": {"mode": "absolute", "steps": steps},
                                         "custom": {"thresholdsStyle": {"mode": "dashed+area"}, "fillOpacity": 85, "lineWidth": 0}}, "overrides": []},
            "options": {"orientation": "vertical", "xTickLabelRotation": -45, "showValue": "auto", "barWidth": 0.8, "colorByField": "NG 기준 대비 %",
                        "legend": {"showLegend": False}, "tooltip": {"mode": "single"}}}


quality = [
    ratio_bar("ΔV (자기방전) · NG 기준 대비", "dv_ratio", 53.3, 0, 0, 8,
              "4S 320 / 600 mV, 6S 480 / 900 mV → 둘 다 53.3 % 넘으면 RETEST, 100 % 넘으면 NG. 4S · 6S를 같은 눈금으로"),
    ratio_bar("AC-IR (내부저항) · NG 기준 대비", "ir_ratio", 78.1, 8, 0, 8,
              "4S 10.00 / 12.80 mΩ, 6S 16.50 / 21.12 mΩ → 둘 다 78.1 % 넘으면 RETEST, 100 % 넘으면 NG"),
    ratio_bar("검사 온도 · NG 기준 대비", "temp_ratio", None, 16, 0, 8, "4S · 6S 공통 38.0 °C 넘으면 NG (판정 순서: 온도 → ΔV → IR)"),

    table("검사 원본 (선택 운전)",
          f"""SELECT measured_at AS "시각", 'PACK ' || plc_no AS "팩", pack_kind AS "종류", station_code AS "검사기", attempt AS "회",
                     dv_mv AS "ΔV mV", ir_mohm AS "IR mΩ", temp_c AS "온도 °C", verdict_name AS "판정"
              FROM v_2b_test WHERE run_id = {RUN} ORDER BY measured_at""", 0, 8, 14, 10,
          overrides=[text_color("판정", {"PASS": GREEN, "RETEST": AMBER, "NG-DV": RED, "NG-IR": RED, "NG-TEMP": RED})]),
    table("팩 추적 · $pack_id",
          """SELECT at AS "시각", stage AS "단계", station_code AS "위치", detail AS "내용"
             FROM v_2b_pack_timeline WHERE pack_id = '$pack_id' ORDER BY at, step""", 14, 8, 10, 10, novalue="",
          desc="입고(RFID①) → AS/RS 보관 → 출고 → 메인 검사 → (재검사) → 판정 → 출하 · NG 배출 · 격리 수거"),
    table("셀까지 거슬러 올라가기 · $pack_id (생산 공정 · 전공정)",
          """SELECT src_pack_id AS "생산 공정 팩", slot_no AS "슬롯", cell_id AS "셀", lot_code AS "LOT", grade AS "등급",
                    ocv_mv AS "OCV mV", ir_mohm AS "IR mΩ", tester AS "2A 검사기"
             FROM v_2b_cell_trace WHERE post_pack_id = '$pack_id' ORDER BY slot_no""", 0, 18, 24, 6,
          desc="post_pack.src_pack_id(안건 A14)가 연결되면 생산 공정 팩 → 셀 → 2A 검사값이 이어진다. 지금은 연결 전이라 비어 있는 것이 정상"),
]

# ── 03 보관 · 격리 ────────────────────────────────────────────────────────────
_id[0] = 200
R = f"FROM v_2b_rack WHERE run_id = {RUN}"
TEMP_STEPS = [{"color": GREEN, "value": None}, {"color": AMBER, "value": 35}, {"color": RED, "value": 41}]


def bars(title, sql, x, y, w, h, unit, steps=None, color=BLUE, extra=None, desc=""):
    d = {"unit": unit, "custom": {"fillOpacity": 85, "lineWidth": 0}}
    if steps:
        d.update({"color": {"mode": "thresholds"}, "thresholds": {"mode": "absolute", "steps": steps}})
        d["custom"]["thresholdsStyle"] = {"mode": "dashed"}
    else:
        d["color"] = {"mode": "fixed", "fixedColor": color}
    d.update(extra or {})
    return {"id": nid(), "type": "barchart", "title": title, "description": desc, "datasource": DS, "gridPos": {"x": x, "y": y, "w": w, "h": h},
            "targets": [q(sql)], "fieldConfig": {"defaults": d, "overrides": []},
            "options": {"orientation": "vertical", "xTickLabelRotation": -45, "showValue": "auto", "barWidth": 0.8,
                        "legend": {"showLegend": False}, "tooltip": {"mode": "single"}, **({"colorByField": sql.split('AS "')[-1].split('"')[0]} if steps else {})}}


storage = [
    stat("보관한 팩", f"SELECT count(*) {R}", 0, 0, 4, 4, color=BLUE),
    stat("평균 보관 시간 (근사)", f"SELECT round(avg(extract(epoch FROM retrieved_at - stored_at))) {R}", 4, 0, 4, 4, unit="s", color="#2A3866",
         desc=EST + " 시뮬레이션은 에이징을 1분대로 줄여 둠"),
    stat("최장 보관 시간 (근사)", f"SELECT max(extract(epoch FROM retrieved_at - stored_at)) {R}", 8, 0, 4, 4, unit="s", color="#2A3866", desc=EST),
    stat("최고 보관 온도", f"SELECT max(storage_temp_c) {R}", 12, 0, 4, 4, unit="celsius", decimals=1, thresholds=TEMP_STEPS),
    stat("발열 격리", f"SELECT count(*) FILTER (WHERE hot) {R}", 16, 0, 4, 4,
         thresholds=[{"color": GREEN, "value": None}, {"color": AMBER, "value": 1}]),
    stat("발열 → 수거 확인", f"SELECT round(avg(extract(epoch FROM acked_at - raised_at))) FROM alarm WHERE run_id = {RUN} AND code = 'HEAT_ISO'",
         20, 0, 4, 4, unit="s", color="#2A3866", desc="발열 알람 발생 → HMI '격리 팩 수거 완료' 확인까지 평균"),
    bars("팩별 보관 온도 (41 °C 이상 = 발열 → 우선 인출 · 격리)",
         f"""SELECT 'PACK ' || plc_no || ' ' || pack_type || 'S' AS "팩", storage_temp_c AS "보관 온도" {R} ORDER BY stored_at""",
         0, 4, 12, 9, "celsius", steps=TEMP_STEPS, extra={"min": 20, "max": 46}),
    bars("팩별 보관 시간 (출고 시각 근사)", f"""SELECT 'PACK ' || plc_no || ' ' || pack_type || 'S' AS "팩", extract(epoch FROM retrieved_at - stored_at) AS "보관 시간" {R} ORDER BY stored_at""",
         12, 4, 12, 9, "s"),
    table("랙 칸 사용 기록",
          f"""SELECT rack_slot AS "칸", rack_col || '열 ' || rack_row || '단' AS "위치", 'PACK ' || plc_no AS "팩", pack_type || 'S' AS "종류",
                     stored_at AS "입고", retrieved_at AS "출고", CASE WHEN retrieved_est THEN '근사' ELSE '' END AS "출고 시각", dwell_s AS "보관 s", storage_temp_c AS "온도 °C",
                     CASE WHEN hot THEN '발열' ELSE '' END AS "상태"
              {R} ORDER BY stored_at""", 0, 13, 14, 9,
          overrides=[color_col("온도 °C", TEMP_STEPS, mode="color-text"), text_color("상태", {"발열": RED})], novalue=""),
    table("발열 격리 이력",
          f"""SELECT 'PACK ' || r.plc_no AS "팩", r.storage_temp_c AS "보관 °C", r.stored_at AS "입고", r.retrieved_at AS "우선 인출",
                     pr.decided_at AS "격리 판정", a.acked_by AS "확인", round(extract(epoch FROM a.acked_at - a.raised_at)) AS "알람→확인 s"
              FROM v_2b_rack r JOIN post_result pr ON pr.pack_id = r.pack_id
              LEFT JOIN alarm a ON a.run_id = r.run_id AND a.code = 'HEAT_ISO' AND a.message LIKE '%PACK ' || r.plc_no || ' %'
              WHERE r.run_id = {RUN} AND r.hot ORDER BY r.stored_at""", 14, 13, 10, 9, novalue=""),
    {"id": nid(), "type": "histogram", "title": "보관 온도 분포 (2B 전체 운전) — 정상 25~35 °C · 발열 41~45 °C", "datasource": DS,
     "gridPos": {"x": 0, "y": 22, "w": 24, "h": 7},
     "targets": [q("""SELECT storage_temp_c AS "보관 온도" FROM v_2b_rack WHERE storage_temp_c IS NOT NULL""")],
     "fieldConfig": {"defaults": {"unit": "celsius", "color": {"mode": "fixed", "fixedColor": BLUE}, "custom": {"fillOpacity": 80, "lineWidth": 1}}, "overrides": []},
     "options": {"bucketSize": 1, "combine": False, "legend": {"showLegend": False}}},
]

# ── 04 흐름 · 리드타임 ────────────────────────────────────────────────────────
_id[0] = 300
LT = f"FROM v_2b_pack_leadtime WHERE run_id = {RUN}"


def fixed_colors(pairs):
    return [{"matcher": {"id": "byName", "options": n}, "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": c}}]} for n, c in pairs]


flow = [
    stat("평균 리드타임 (입고 → 출하)", f"SELECT round(avg(lead_s)) {LT}", 0, 0, 6, 4, unit="s", color="#2A3866"),
    stat("최장 리드타임", f"SELECT max(lead_s) {LT}", 6, 0, 6, 4, unit="s", color="#2A3866"),
    stat("평균 입고 간격", f"SELECT round(avg(gap)) FROM (SELECT extract(epoch FROM registered_at - lag(registered_at) OVER (ORDER BY registered_at)) AS gap {LT}) g",
         12, 0, 6, 4, unit="s", color="#2A3866", desc="생산 공정에서 팩이 들어오는 간격"),
    stat("재검사로 늘어난 시간 (평균)", f"SELECT round(avg(test_s) FILTER (WHERE test_s > 0)) {LT}", 18, 0, 6, 4, unit="s", color=AMBER,
         desc="RETEST 팩이 메인 검사 → 재검사 판정까지 더 쓴 시간"),
    {"id": nid(), "type": "trend", "title": "운전 진행 · 누계 (가로축 = 운전 시작부터 분)", "datasource": DS, "gridPos": {"x": 0, "y": 13, "w": 9, "h": 12},
     "targets": [q(f"""SELECT elapsed_min + 0.0001 * row_number() OVER (ORDER BY at, kind) AS "경과 분",
                              count(*) FILTER (WHERE kind = '입고')      OVER w AS "입고",
                              count(*) FILTER (WHERE kind = 'GOOD 출하') OVER w AS "GOOD 출하",
                              count(*) FILTER (WHERE kind = 'NG 배출')   OVER w AS "NG 배출",
                              count(*) FILTER (WHERE kind = '발열 격리') OVER w AS "발열 격리"
                       FROM v_2b_flow WHERE run_id = {RUN}
                       WINDOW w AS (ORDER BY at, kind ROWS UNBOUNDED PRECEDING) ORDER BY at, kind""")],
     "fieldConfig": {"defaults": {"custom": {"drawStyle": "line", "lineInterpolation": "stepAfter", "lineWidth": 2, "fillOpacity": 0, "showPoints": "never"}},
                     "overrides": fixed_colors((("입고", BLUE), ("GOOD 출하", GREEN), ("NG 배출", RED), ("발열 격리", AMBER)))},
     "options": {"xField": "경과 분", "legend": {"showLegend": True, "displayMode": "list", "placement": "bottom"}, "tooltip": {"mode": "multi"}}},
    {"id": nid(), "type": "nodeGraph", "title": "공정 흐름 (기록 기반 · 숫자 = 지나간 팩)", "datasource": DS, "gridPos": {"x": 0, "y": 4, "w": 24, "h": 9},
     "targets": [q(f"SELECT id, title, subtitle, packs::text || '팩' AS mainstat, color FROM v_2b_flow_nodes WHERE run_id = {RUN}", ref="nodes"),
                 q(f"SELECT id, source, target, packs::text || '팩' AS mainstat FROM v_2b_flow_edges WHERE run_id = {RUN} AND packs > 0", ref="edges")],
     "fieldConfig": {"defaults": {"decimals": 0, "unit": "none"}, "overrides": []},
     "options": {"nodes": {}, "edges": {}, "zoomMode": "cooperative", "layoutAlgorithm": "layered"}},
    {"id": nid(), "type": "barchart", "title": "팩별 리드타임 구성 (초)", "datasource": DS, "gridPos": {"x": 9, "y": 13, "w": 15, "h": 12},
     "targets": [q(f"""SELECT 'PACK ' || plc_no || ' ' || pack_type || 'S · ' || coalesce(result, '진행 중') AS "팩",
                              to_storage_s AS "입고 → 보관", storage_s AS "보관(근사)", to_test_s AS "출고 → 검사(근사)",
                              test_s AS "검사 · 재검사", to_out_s AS "판정 → 출하/배출"
                       {LT} ORDER BY registered_at""")],
     "fieldConfig": {"defaults": {"unit": "s", "custom": {"fillOpacity": 90, "lineWidth": 0}},
                     "overrides": fixed_colors((("입고 → 보관", "#9DB7FF"), ("보관", BLUE), ("출고 → 검사", "#6F86B8"),
                                                ("검사 · 재검사", AMBER), ("판정 → 출하/배출", GREEN)))},
     "options": {"orientation": "horizontal", "stacking": "normal", "showValue": "never", "barWidth": 0.7,
                 "legend": {"showLegend": True, "displayMode": "list", "placement": "bottom"}, "tooltip": {"mode": "multi"}}},
]

os.makedirs(os.path.join(H, "dashboards", "2b"), exist_ok=True)
for uid, title, panels, vars_, refresh in (("cellect-2b-main", "Cellect 2B · 01 메인 · 운전 총괄", main, [RUN_VAR], "30s"),
                                          ("cellect-2b-quality", "Cellect 2B · 02 품질 · 추적", quality, [RUN_VAR, PACK_VAR], ""),
                                          ("cellect-2b-storage", "Cellect 2B · 03 보관 · 격리", storage, [RUN_VAR], ""),
                                          ("cellect-2b-flow", "Cellect 2B · 04 흐름 · 리드타임", flow, [RUN_VAR], "")):
    p = os.path.join(H, "dashboards", "2b", uid + ".json")
    io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(dashboard(uid, title, panels, vars_, refresh), ensure_ascii=False, indent=1))
    print("저장", p, len(panels), "패널")
