# -*- coding: utf-8 -*-
"""2B 디지털 트윈 뷰 — Business Text 시제품(12-01). 라인 전체(L1) → 구역(L2) → 팩 하나(L3)로 눌러 들어감.
필요: Business Text 플러그인(marcusolsson-dynamictext-panel 6.x, 무료) · Grafana 12.3 이상.
사용: py -3.12 grafana/build_twin_bt.py → grafana/dashboards/2b/cellect-2b-twin.json
주소: http://127.0.0.1:3301/d/cellect-2b-twin?kiosk&_dash.hideVariables&_dash.hideTimePicker&_dash.hideLinks&theme=light
      단계는 var-zone(IN · ASRS · ISO · INSP · RT · F2) · var-pack(팩 ID)로 바로 열 수 있음(뒤로 가기 · 공유)

고치는 곳: 모양 · 동작 → bt_twin/main.js, 배경 그림 → bt_twin/line_hero.jpg(Factory I/O 보강판 전체, 발표 4쪽과 같은 사진),
          숫자 · 문구 → schema/12_2b_views.sql(화면은 SELECT만), 쿼리 → 아래 Q
"""
import base64, io, json, os
H = os.path.dirname(os.path.abspath(__file__))
DS = {"type": "grafana-postgresql-datasource", "uid": "battery-db"}
RUN = "$run_id"
KST = "AT TIME ZONE 'Asia/Seoul'"
Q = {
    "N": f"SELECT n.*, f.status AS feed_status, f.age_s AS feed_age FROM v_2b_now n LEFT JOIN v_2b_feed f ON true WHERE n.run_id = {RUN}",
    "B": f"SELECT kind, loc, what, who, step1, step2, step3, note, meta FROM v_2b_banner WHERE run_id = {RUN}",
    "L": f"SELECT * FROM v_2b_line_now WHERE run_id = {RUN}",
    "R": f"""WITH u AS (SELECT rack_slot AS slot, max(storage_temp_c) AS t, bool_or(hot) AS hot FROM v_2b_rack WHERE run_id = {RUN} GROUP BY 1),
               o AS (SELECT s.rack_slot AS slot, string_agg(p.plc_no::text, ',' ORDER BY p.plc_no) AS packs
                     FROM post_storage s JOIN v_2b_pack_now p USING (pack_id)
                     WHERE p.run_id = {RUN} AND p.loc = '2B-RACK' AND s.retrieved_at IS NULL GROUP BY 1)
             SELECT n AS slot, u.t, coalesce(u.hot, false) AS hot, o.packs
             FROM generate_series(1, 24) n LEFT JOIN u ON u.slot = n LEFT JOIN o ON o.slot = n ORDER BY n""",
    "T": f"""SELECT pack_id, plc_no, station_code, attempt, dv_mv, ir_mohm, temp_c, verdict_name, dv_ratio, ir_ratio, temp_ratio,
                    to_char(measured_at {KST}, 'HH24:MI:SS') AS at FROM v_2b_test WHERE run_id = {RUN} ORDER BY measured_at""",
    "A": f"SELECT shape, at_kst, text, state, ack, unacked FROM v_2b_alarm_list WHERE run_id = {RUN} ORDER BY unacked DESC, raised_at DESC",
    "P": f"""SELECT p.pack_id, p.plc_no, p.pack_type, to_char(p.registered_at {KST}, 'HH24:MI:SS') AS reg, r.result, r.ng_cause, r.out_station, n.loc
             FROM post_pack p LEFT JOIN post_result r USING (pack_id) LEFT JOIN v_2b_pack_now n USING (pack_id)
             WHERE p.run_id = {RUN} ORDER BY p.plc_no""",
    "TL": f"""SELECT pack_id, step, stage, station_code, detail, to_char(at {KST}, 'HH24:MI:SS') AS at
              FROM v_2b_pack_timeline WHERE run_id = {RUN} ORDER BY pack_id, at, step""",
    "F": f"""SELECT '운전 #' || run_id || ' · ' || to_char(started_at {KST}, 'MM-DD HH24:MI') || ' 시작 · 씬 ' || coalesce(scene_version, '')
                    || ' · 래더 ' || coalesce(ladder_version, '') AS info, to_char(started_at {KST}, 'MM-DD HH24:MI') AS started
             FROM sim_run WHERE run_id = {RUN}""",
}
CSS = io.open(os.path.join(H, "bt_twin", "style.css"), encoding="utf-8").read()
img = base64.b64encode(io.open(os.path.join(H, "bt_twin", "line_hero.jpg"), "rb").read()).decode()
JS = io.open(os.path.join(H, "bt_twin", "main.js"), encoding="utf-8").read().replace("__IMG__", "data:image/jpeg;base64," + img)

panel = {"id": 1, "type": "marcusolsson-dynamictext-panel", "title": "", "transparent": True, "datasource": DS,
         "gridPos": {"x": 0, "y": 0, "w": 24, "h": 28},
         "targets": [{"datasource": DS, "refId": k, "rawQuery": True, "editorMode": "code", "format": "table", "rawSql": " ".join(v.split())}
                     for k, v in Q.items()],
         "options": {"renderMode": "data", "content": "<div></div>", "defaultContent": "운전을 고르세요",
                     "editor": {"format": "none", "language": "html"}, "editors": ["afterRender", "styles"],
                     "helpers": "", "afterRender": JS, "styles": CSS, "wrap": False,
                     "contentPartials": [], "externalStyles": [], "status": ""}}
RUN_VAR = {"name": "run_id", "label": "운전", "type": "query", "datasource": DS, "refresh": 1, "sort": 0, "includeAll": False, "multi": False,
           "query": "SELECT run_id AS __value, '#' || run_id || ' · ' || to_char(started_at AT TIME ZONE 'Asia/Seoul', 'MM-DD HH24:MI') || ' · ' "
                    "|| coalesce(scene_version, '') || CASE WHEN purpose <> 'test' THEN ' · ' || purpose ELSE '' END AS __text "
                    "FROM sim_run WHERE line = '2B' ORDER BY run_id DESC",
           "definition": "2B 운전 목록", "current": {}, "options": [], "hide": 0}
def tbox(name, label):   # 화면 단계 — 숨김(주소로만)
    return {"name": name, "label": label, "type": "textbox", "query": "", "current": {"text": "", "value": ""}, "options": [], "hide": 2}
dash = {"uid": "cellect-2b-twin", "title": "Cellect 2B · 디지털 트윈 (시제품)", "tags": ["2B", "검토용", "business-text", "twin"],
        "timezone": "Asia/Seoul", "editable": False, "graphTooltip": 0, "refresh": "5s", "schemaVersion": 41,
        "time": {"from": "now-6h", "to": "now"}, "templating": {"list": [RUN_VAR, tbox("zone", "구역"), tbox("pack", "팩")]},
        "panels": [panel], "links": []}
out = os.path.join(H, "dashboards", "archive_2b", "cellect-2b-twin.json")
io.open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(dash, ensure_ascii=False))
print("저장", out, round(os.path.getsize(out) / 1024), "KB")
