# -*- coding: utf-8 -*-
"""2B 메인 — Business Text 판(12-01). 최종 시안 HTML을 Business Text 패널 하나로 그대로 그림.
필요: Grafana 플러그인 Business Text(marcusolsson-dynamictext-panel, Grafana Labs, Apache-2.0, 무료) 6.x · Grafana 12.3 이상.
  설치: grafana cli --pluginsDir <플러그인 폴더> plugins install marcusolsson-dynamictext-panel → Grafana 다시 시작
사용: py -3.12 grafana/build_main_bt.py → grafana/dashboards/2b/cellect-2b-main-bt.json (Grafana가 30초 안에 다시 읽음)
키오스크: http://127.0.0.1:3301/d/cellect-2b-main-bt?kiosk&_dash.hideVariables&_dash.hideTimePicker&_dash.hideLinks

고치는 곳 — 화면을 손으로 끌어 고치지 않는다(이 파일이 원본, 대시보드 편집 꺼 둠):
  모양 · 색 · 배치   → bt_main/main.js (시안 원본 fio_shots/scada_style_1130/최종시안_원본.html과 같은 함수 · 같은 값)
  숫자 · 상태 · 문구 → schema/12_2b_views.sql의 v_2b_* 뷰 · post_alarm_guide 표 (화면은 SELECT만)
  쿼리             → 아래 Q (refId N · B · L · R · T · A · F)
HTML 정리(sanitize)는 템플릿에만 걸리고 afterRender 코드가 만든 화면에는 안 걸림 → Grafana 보안 설정은 바꾸지 않음.
"""
import io, json, os
H = os.path.dirname(os.path.abspath(__file__))
DS = {"type": "grafana-postgresql-datasource", "uid": "battery-db"}
RUN = "$run_id"
Q = {
    "N": f"""SELECT n.*, f.status AS feed_status, f.age_s AS feed_age
             FROM v_2b_now n LEFT JOIN v_2b_feed f ON true WHERE n.run_id = {RUN}""",
    "B": f"SELECT kind, loc, what, who, step1, step2, step3, note, meta FROM v_2b_banner WHERE run_id = {RUN}",
    "L": f"SELECT * FROM v_2b_line_now WHERE run_id = {RUN}",
    "R": f"""WITH u AS (SELECT rack_slot AS slot, max(storage_temp_c) AS t, bool_or(hot) AS hot FROM v_2b_rack WHERE run_id = {RUN} GROUP BY 1),
               o AS (SELECT s.rack_slot AS slot, string_agg(p.plc_no::text, ',' ORDER BY p.plc_no) AS packs
                     FROM post_storage s JOIN v_2b_pack_now p USING (pack_id)
                     WHERE p.run_id = {RUN} AND p.loc = '2B-RACK' AND s.retrieved_at IS NULL GROUP BY 1)
             SELECT n AS slot, CASE WHEN o.packs IS NOT NULL THEN 3 WHEN u.hot THEN 2 WHEN u.t IS NOT NULL THEN 1 ELSE 0 END AS st,
                    coalesce(o.packs, to_char(u.t, 'FM90.0') || '°') AS txt
             FROM generate_series(1, 24) n LEFT JOIN u ON u.slot = n LEFT JOIN o ON o.slot = n ORDER BY n""",
    "T": f"SELECT station_code, dv_ratio, ir_ratio, temp_ratio FROM v_2b_test WHERE run_id = {RUN} ORDER BY measured_at",
    "A": f"""SELECT shape, at_kst, text, state, ack, unacked FROM v_2b_alarm_list WHERE run_id = {RUN}
             ORDER BY unacked DESC, raised_at DESC LIMIT 3""",
    "F": f"""SELECT '운전 #' || run_id || ' · ' || to_char(started_at AT TIME ZONE 'Asia/Seoul', 'MM-DD HH24:MI') || ' 시작 · 씬 '
                    || coalesce(scene_version, '') || ' · 래더 ' || coalesce(ladder_version, '') AS info FROM sim_run WHERE run_id = {RUN}""",
}
# 패널 안 글자 · 카드 기본 모양(시안의 <style>과 같음). '&' = 패널 안쪽 뿌리
CSS = """
& { padding: 0 !important; overflow: hidden !important; height: 100%; display: flex; align-items: center; justify-content: center; }
& > div { width: auto; }
.bt-fit { overflow: hidden; position: relative; margin: 0 auto; }
.bt-page { width: 1920px; height: 1080px; transform-origin: 0 0; background: #0f1115; color: #eef0f4;
           font-family: "Malgun Gothic", "Segoe UI", sans-serif; line-height: normal; }
.bt-page .wrap { padding: 16px 24px 0; }
.bt-page .card { background: #181b21; border: 1px solid #2a2f37; border-radius: 16px; padding: 20px 24px; box-sizing: border-box; }
.bt-page .ct { display: flex; justify-content: space-between; align-items: baseline; font-size: 20px; font-weight: 700; line-height: 1; margin-bottom: 14px; }
.bt-page .ct small { font-size: 16px; font-weight: 400; color: #aab0ba; }
.bt-page .row { display: flex; gap: 12px; }
.bt-page .b { font-weight: 700; }
.bt-page p, .bt-page div { margin: 0; }
.bt-empty { font-size: 22px; color: #aab0ba; padding: 40px; }
"""
JS = io.open(os.path.join(H, "bt_main", "main.js"), encoding="utf-8").read()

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
dash = {"uid": "cellect-2b-main-bt", "title": "Cellect 2B · 01 메인 (Business Text 판)", "tags": ["2B", "검토용", "business-text"],
        "timezone": "Asia/Seoul", "editable": False, "graphTooltip": 0, "refresh": "5s", "schemaVersion": 41,
        "time": {"from": "now-6h", "to": "now"}, "templating": {"list": [RUN_VAR]}, "panels": [panel], "links": []}
out = os.path.join(H, "dashboards", "archive_2b", "cellect-2b-main-bt.json")
io.open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(dash, ensure_ascii=False, indent=1))
print("저장", out)
