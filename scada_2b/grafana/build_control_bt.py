# -*- coding: utf-8 -*-
"""(보관 · 12-07 오후 트윈 3판 '조작' 탭으로 합침) 2B 05 원격 조작 — Business Text 판(12-07). SCADA의 조작 · 감시 화면.
조작은 control/cmd_server.py(127.0.0.1:8792)가 받고(로그인 · 원격/현장 모드 · 인터록 · PLC 쓰기 · 기록), 이 화면은 그 서버와 공유 DB를 함께 봄.
사용: py -3.12 grafana/build_control_bt.py → grafana/dashboards/2b/cellect-2b-control.json (Grafana가 30초 안에 다시 읽음)
고치는 곳: 모양 · 동작 = bt_control/main.js, 쿼리 = 아래 Q(F 기록 수신 · A 열린 알람 · C 조작 기록)."""
import io, json, os
H = os.path.dirname(os.path.abspath(__file__))
DS = {"type": "grafana-postgresql-datasource", "uid": "battery-db"}
Q = {
    "F": "SELECT status, age_s FROM v_2b_feed",
    "A": """SELECT a.id, a.run_id, a.code, a.severity, a.message, a.station_code, coalesce(re.entity_id, '') AS ent,
                   to_char(a.raised_at AT TIME ZONE 'Asia/Seoul', 'MM-DD HH24:MI:SS') AS at_kst,
                   extract(epoch FROM now() - a.raised_at)::int AS age_s, a.acked_at, a.acked_by
            FROM alarm a JOIN sim_run r USING (run_id) LEFT JOIN event_log re ON re.event_id = a.event_id
            WHERE r.line = '2B' AND a.cleared_at IS NULL
            ORDER BY (a.acked_at IS NULL) DESC, a.severity DESC, a.raised_at DESC LIMIT 6""",
    "C": """SELECT to_char(occurred_at AT TIME ZONE 'Asia/Seoul', 'MM-DD HH24:MI:SS') AS at,
                   payload->>'by' AS who,
                   CASE WHEN event_type = 'alarm.acked' THEN '알람 확인 · ' || (payload->>'code') ELSE payload->>'label' END AS label,
                   CASE WHEN event_type = 'alarm.acked' THEN '완료' ELSE payload->>'result' END AS result,
                   payload->>'detail' AS detail
            FROM event_log
            WHERE source = '2B' AND payload->>'via' = 'scada' AND event_type IN ('hmi.command', 'alarm.acked')
            ORDER BY occurred_at DESC LIMIT 8""",
}
CSS = """
& { padding: 0 !important; overflow: auto !important; height: 100%; }
.sc { background: #0f1115; color: #eef0f4; font-family: "Malgun Gothic", "Segoe UI", sans-serif; font-size: 15px; line-height: 1.35;
      padding: 14px 18px 18px; box-sizing: border-box; min-height: 100%; position: relative; }
.sc * { box-sizing: border-box; }
.sc h3 { margin: 0 0 12px; font-size: 17px; font-weight: 700; display: flex; align-items: baseline; gap: 10px; }
.sc h3 small, .sc .ttl small { font-size: 13px; font-weight: 400; color: #8f96a3; }
.sc .muted { color: #8f96a3; } .sc .empty { color: #8f96a3; padding: 14px 4px; text-align: center; }
.sc .top { display: flex; align-items: center; gap: 18px; margin-bottom: 14px; flex-wrap: wrap; }
.sc .ttl { font-size: 22px; font-weight: 700; display: flex; align-items: baseline; gap: 10px; }
.sc .tag { background: #eef0f4; color: #0f1115; border-radius: 8px; padding: 2px 8px; font-size: 17px; margin-right: 2px; }
.sc .comm { display: flex; gap: 8px; flex-wrap: wrap; flex: 1; }
.sc .cc { display: inline-flex; align-items: center; gap: 6px; border: 1px solid #2a2f37; background: #181b21; border-radius: 999px; padding: 5px 12px; font-size: 13px; color: #aab0ba; }
.sc .cc b { color: #eef0f4; font-weight: 600; } .sc .cc i { width: 9px; height: 9px; border-radius: 50%; background: #6b7280; }
.sc .cc.ok i { background: #3fb68b; } .sc .cc.bad { border-color: #7a2f2e; } .sc .cc.bad i { background: #E24B4A; } .sc .cc.bad b { color: #ffb4b3; }
.sc .login { display: flex; gap: 8px; align-items: center; }
.sc .login input { background: #0f1115; border: 1px solid #3a414c; color: #eef0f4; border-radius: 8px; padding: 7px 10px; width: 110px; font-size: 14px; }
.sc .who { color: #aab0ba; } .sc .who b { color: #eef0f4; }
.sc .btn { background: #232833; color: #eef0f4; border: 1px solid #3a414c; border-radius: 8px; padding: 7px 14px; font-size: 14px; cursor: pointer; }
.sc .btn.sm { padding: 5px 12px; font-size: 13px; } .sc .btn.pri { background: #2f6fed; border-color: #2f6fed; }
.sc .btn:disabled { opacity: .45; cursor: default; }
.sc .g3 { display: grid; grid-template-columns: 1.15fr 0.85fr 1.25fr; gap: 14px; margin-bottom: 14px; }
.sc .g2 { display: grid; grid-template-columns: 1.1fr 0.9fr; gap: 14px; }
.sc .card { background: #181b21; border: 1px solid #2a2f37; border-radius: 14px; padding: 16px 18px; min-width: 0; }
.sc .big { font-size: 30px; font-weight: 800; display: flex; align-items: baseline; gap: 12px; margin-bottom: 12px; }
.sc .big small { font-size: 14px; font-weight: 400; color: #aab0ba; }
.sc .big.ok { color: #3fb68b; } .sc .big.bad { color: #E24B4A; } .sc .big.mid { color: #cfd3da; }
.sc .cnt { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; margin-bottom: 12px; }
.sc .cnt div { background: #12151a; border-radius: 10px; padding: 8px 10px; } .sc .cnt span { display: block; font-size: 12px; color: #8f96a3; }
.sc .cnt b { font-size: 22px; }
.sc .kv { display: flex; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid #22262e; font-size: 14px; }
.sc .kv span { color: #aab0ba; } .sc .bad { color: #ff8a88; } .sc .warn { color: #EF9F27; } .sc .ok { color: #3fb68b; }
.sc .als { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.sc .al { background: #3a1d1d; border: 1px solid #7a2f2e; color: #ffd0cf; border-radius: 8px; padding: 4px 10px; font-size: 13px; } .sc .al em { color: #c98b8b; font-style: normal; }
.sc .seg { display: grid; grid-template-columns: 1fr 1fr; background: #12151a; border-radius: 12px; padding: 4px; gap: 4px; margin-bottom: 12px; }
.sc .seg button { background: transparent; color: #aab0ba; border: 0; border-radius: 9px; padding: 14px 0; font-size: 18px; font-weight: 700; cursor: pointer; }
.sc .seg button.cur { background: #2a3140; color: #eef0f4; } .sc .seg button.cur.rem { background: #8a5a12; color: #fff3dc; }
.sc .seg button:disabled { cursor: default; }
.sc .note { margin: 0 0 10px; font-size: 14px; color: #cfd3da; }
.sc .rules { margin: 0; padding-left: 18px; color: #8f96a3; font-size: 13px; } .sc .rules li { margin: 3px 0; }
.sc .cmds { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.sc .cmd { text-align: left; background: #232833; border: 1px solid #3a414c; color: #eef0f4; border-radius: 12px; padding: 12px 14px; cursor: pointer; min-height: 64px; }
.sc .cmd b { display: block; font-size: 17px; } .sc .cmd small { display: block; font-size: 12px; color: #8f96a3; margin-top: 4px; }
.sc .cmd small em { font-style: normal; color: #EF9F27; }
.sc .cmd.go:not(:disabled) { border-color: #2e9d62; } .sc .cmd.go:not(:disabled) b { color: #6fdca3; }
.sc .cmd.halt:not(:disabled) { border-color: #c2412f; } .sc .cmd.halt:not(:disabled) b { color: #ff9b8f; }
.sc .cmd.armed { background: #8a5a12; border-color: #EF9F27; } .sc .cmd.armed b { color: #fff3dc; }
.sc .cmd:disabled { opacity: .5; cursor: default; }
.sc table { width: 100%; border-collapse: collapse; font-size: 14px; table-layout: auto; }
.sc th { text-align: left; color: #8f96a3; font-weight: 400; font-size: 12px; padding: 4px 8px; border-bottom: 1px solid #2a2f37; white-space: nowrap; }
.sc td { padding: 7px 8px; border-bottom: 1px solid #22262e; white-space: nowrap; vertical-align: middle; }
.sc td.msg { white-space: normal; } .sc td em { color: #8f96a3; font-style: normal; font-size: 12px; }
.sc tr.new td { color: #eef0f4; } .sc tr.ack td { color: #8f96a3; }
.sc .p3 { color: #ff8a88; font-weight: 700; } .sc .p2 { color: #EF9F27; font-weight: 700; } .sc .p1 { color: #cfd3da; }
.sc .toast { position: absolute; right: 18px; bottom: 16px; max-width: 640px; padding: 10px 16px; border-radius: 10px; font-size: 14px; opacity: 0; transition: opacity .2s; pointer-events: none; }
.sc .toast.show { opacity: 1; } .sc .toast.info { background: #22324d; } .sc .toast.ok { background: #1d4031; } .sc .toast.warn { background: #4a3512; } .sc .toast.bad { background: #4a1d1d; }
"""
JS = io.open(os.path.join(H, "bt_control", "main.js"), encoding="utf-8").read()
panel = {"id": 1, "type": "marcusolsson-dynamictext-panel", "title": "", "transparent": True, "datasource": DS,
         "gridPos": {"x": 0, "y": 0, "w": 24, "h": 31},
         "targets": [{"datasource": DS, "refId": k, "rawQuery": True, "editorMode": "code", "format": "table", "rawSql": " ".join(v.split())}
                     for k, v in Q.items()],
         "options": {"renderMode": "data", "content": "<div></div>", "defaultContent": "<div></div>",
                     "editor": {"format": "none", "language": "html"}, "editors": ["afterRender", "styles"],
                     "helpers": "", "afterRender": JS, "styles": CSS, "wrap": False,
                     "contentPartials": [], "externalStyles": [], "status": ""}}
links = [{"title": t, "type": "link", "url": f"/d/{u}", "icon": "dashboard", "keepTime": True, "includeVars": False, "targetBlank": False}
         for t, u in (("트윈", "cellect-2b-twin3"), ("01 메인", "cellect-2b-main"), ("02 품질 · 추적", "cellect-2b-quality"),
                      ("03 보관 · 격리", "cellect-2b-storage"), ("04 흐름 · 리드타임", "cellect-2b-flow"))]
dash = {"uid": "cellect-2b-control", "title": "Cellect 2B · 05 원격 조작", "tags": ["2B", "SCADA", "조작", "business-text"],
        "timezone": "Asia/Seoul", "editable": False, "graphTooltip": 0, "refresh": "5s", "schemaVersion": 41,
        "time": {"from": "now-6h", "to": "now"}, "templating": {"list": []}, "panels": [panel], "links": links}
out = os.path.join(H, "dashboards", "archive_2b", "cellect-2b-control.json")   # 12-07 오후: 트윈 3판 '조작' 탭으로 합쳐 보관
io.open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(dash, ensure_ascii=False, indent=1))
print("저장", out)
