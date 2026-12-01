# -*- coding: utf-8 -*-
"""2B 디지털 트윈 3판 — Business Text(12-01). 첫 화면 = 몰입형(Blender 렌더 · 문제 설비 윤곽 강조 · 사건 패널),
  구역 상세 · 팩 화면 · 데이터 화면 = 단색 다크. 그림(약 1.4 MB)은 대시보드 안에 들어 있어 따로 올릴 파일 없음.
필요: Business Text 플러그인(marcusolsson-dynamictext-panel 6.x, 무료 · Apache-2.0) · Grafana 12.3 이상. Grafana 보안 설정 변경 없음.
사용: py -3.12 grafana/build_twin3_bt.py → grafana/dashboards/2b/cellect-2b-twin3.json
주소: http://127.0.0.1:3301/d/cellect-2b-twin3?kiosk&_dash.hideVariables&_dash.hideTimePicker&_dash.hideLinks
      단계: var-zone(IN · ASRS · ISO · INSP · RT · F2) · var-pack(팩 ID) · var-view=data & var-theme(pack · move · store · test · crit · alarm · event · coll)

고치는 곳: 모양 · 동작 → bt_twin3/app/main.js · style.css, 쿼리 → bt_twin3/app/queries.py, 숫자 · 문구 → schema/10_2b_views.sql
그림: bt_twin3/blender_fio.py(Blender) → masks_post.py · zones_post.py → render_imm/web → bt_twin3/app/assets.py가 코드에 넣음
로컬 확인(Grafana 없이): bt_twin3/app/harness.py <운전> → _harness_run<운전>.html, 캡처 bt_twin3/app/shot.py
"""
import io, json, os, sys
H = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(H, "bt_twin3", "app")
sys.path.insert(0, APP)
from queries import queries
from assets import embed
DS = {"type": "grafana-postgresql-datasource", "uid": "battery-db"}
CSS = io.open(os.path.join(APP, "style.css"), encoding="utf-8").read()
JS = embed(io.open(os.path.join(APP, "main.js"), encoding="utf-8").read())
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


dash = {"uid": "cellect-2b-twin3", "title": "Cellect 2B · 디지털 트윈 (3판 · 몰입형)", "tags": ["2B", "검토용", "business-text", "twin"],
        "timezone": "Asia/Seoul", "editable": False, "graphTooltip": 0, "refresh": "5s", "schemaVersion": 41,
        "time": {"from": "now-6h", "to": "now"},
        "templating": {"list": [RUN_VAR, tbox("zone", "구역"), tbox("pack", "팩"), tbox("view", "화면"), tbox("theme", "데이터 주제")]},
        "panels": [panel], "links": []}
out = os.path.join(H, "dashboards", "2b", "cellect-2b-twin3.json")
io.open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(dash, ensure_ascii=False))
print("저장", out, round(os.path.getsize(out) / 1024), "KB")
