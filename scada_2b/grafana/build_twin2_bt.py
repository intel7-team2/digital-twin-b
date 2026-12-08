# -*- coding: utf-8 -*-
"""2B 디지털 트윈 2판 — Business Text 시제품(12-01). 사진 없이 SVG로 그림.
  라인 전체(단순 입체 · 구성도 전환) → 구역 상세(입체 설비 + 매개변수 카드) → 팩 하나(지나간 길 · 시간 막대 · 판정 근거)
  + 데이터 화면(받아 오는 데이터를 주제별로: 팩 · 이동 기록 · 보관 · 검사 · 판정 기준 · 알람 · 사건 일지 · 수집 상태)
필요: Business Text 플러그인(marcusolsson-dynamictext-panel 6.x, 무료) · Grafana 12.3 이상.
사용: py -3.12 grafana/build_twin2_bt.py → grafana/dashboards/2b/cellect-2b-twin2.json
주소: http://127.0.0.1:3301/d/cellect-2b-twin2?kiosk&_dash.hideVariables&_dash.hideTimePicker&_dash.hideLinks
      단계: var-zone(IN · ASRS · ISO · INSP · RT · F2) · var-pack(팩 ID) · var-view=data & var-theme(pack · move · store · test · crit · alarm · event · coll)

고치는 곳: 모양 · 동작 → bt_twin2/main.js · style.css, 쿼리 → bt_twin2/queries.py, 숫자 · 문구 → schema/12_2b_views.sql
로컬 확인(Grafana 없이): bt_twin2/harness.py <운전> → _harness_run<운전>.html, 캡처 bt_twin2/shot.py
"""
import io, json, os, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "bt_twin2"))
from queries import queries
DS = {"type": "grafana-postgresql-datasource", "uid": "battery-db"}
CSS = io.open(os.path.join(H, "bt_twin2", "style.css"), encoding="utf-8").read()
JS = io.open(os.path.join(H, "bt_twin2", "main.js"), encoding="utf-8").read()
panel = {"id": 1, "type": "marcusolsson-dynamictext-panel", "title": "", "transparent": True, "datasource": DS,
         "gridPos": {"x": 0, "y": 0, "w": 24, "h": 28},
         "targets": [{"datasource": DS, "refId": k, "rawQuery": True, "editorMode": "code", "format": "table", "rawSql": " ".join(v.split())}
                     for k, v in queries().items()],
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


dash = {"uid": "cellect-2b-twin2", "title": "Cellect 2B · 디지털 트윈 (시제품 2판)", "tags": ["2B", "검토용", "business-text", "twin"],
        "timezone": "Asia/Seoul", "editable": False, "graphTooltip": 0, "refresh": "5s", "schemaVersion": 41,
        "time": {"from": "now-6h", "to": "now"},
        "templating": {"list": [RUN_VAR, tbox("zone", "구역"), tbox("pack", "팩"), tbox("view", "화면"), tbox("theme", "데이터 주제")]},
        "panels": [panel], "links": []}
out = os.path.join(H, "dashboards", "archive_2b", "cellect-2b-twin2.json")
io.open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(dash, ensure_ascii=False))
print("저장", out, round(os.path.getsize(out) / 1024), "KB")
