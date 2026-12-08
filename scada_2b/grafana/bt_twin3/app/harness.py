# -*- coding: utf-8 -*-
"""로컬 확인용: 로컬 DB(5434)에서 운전 하나의 쿼리 결과를 뽑아, Grafana 없이 같은 main.js를 돌리는 HTML을 만든다.
사용: py -3.12 harness.py 43 [출력 html]  → 브라우저 · Edge headless로 열기(주소에 ?var-zone=INSP 처럼 단계 지정 가능)"""
import io, json, os, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from queries import queries
from assets import embed

PSQL = r"D:\seojung\tools\pg16\pgsql\bin\psql.exe"
run = sys.argv[1] if len(sys.argv) > 1 else "43"
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(H, f"_harness_run{run}.html")
series = []
QS = queries(run, "'data'")
QS.update({k: v for k, v in queries(run, "'ctl'").items() if k in ("CA", "CL")})   # (12-07) 조작 화면 쿼리도 채움
for ref, sql in QS.items():
    f = tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False, encoding="utf-8")
    f.write(f"SELECT coalesce(json_agg(_q), '[]') FROM ({sql}) _q;"); f.close()
    r = subprocess.run([PSQL, "-h", "127.0.0.1", "-p", "5434", "-U", "postgres", "-d", "battery", "-At", "-f", f.name],
                       capture_output=True, env=dict(os.environ, PGCLIENTENCODING="UTF8"))
    os.unlink(f.name)
    if r.returncode:
        sys.exit(f"{ref} 실패: {r.stderr.decode('utf-8', 'replace')}")
    rows = json.loads(r.stdout.decode("utf-8"))
    cols = list(rows[0].keys()) if rows else []
    series.append({"refId": ref, "length": len(rows), "fields": [{"name": c, "values": [x[c] for x in rows]} for c in cols]})
css = io.open(os.path.join(H, "style.css"), encoding="utf-8").read().replace("& {", "#root {", 1)
js = embed(io.open(os.path.join(H, "main.js"), encoding="utf-8").read())
mockp = os.path.join(H, "mock_ctl.js")   # (12-07) 조작 화면 확인용: ?mock=상태 이름이면 조작 서버 대신 가짜 응답(실제 서버 · PLC 안 건드림)
mock = io.open(mockp, encoding="utf-8").read() if os.path.exists(mockp) else ""
html = f"""<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;background:#0B1222}} section{{width:1920px;height:1080px;position:relative}} {css}</style></head>
<body><section><div id="root"></div></section><script>{mock}</script><script>
var SER = {json.dumps(series, ensure_ascii=False)};
var Q = new URLSearchParams(location.search);
var ctx = {{ element: document.getElementById('root'), panelData: {{ series: SER }},
  grafana: {{ replaceVariables: function (s) {{ var m = /\\$\\{{(\\w+)\\}}/.exec(s); return m ? (m[1] === 'run_id' ? '{run}' : (Q.get('var-' + m[1]) || '')) : s; }},
             locationService: {{ partial: function (o) {{ for (var k in o) {{ if (o[k]) Q.set(k, o[k]); else Q.delete(k); }} history.replaceState(null, '', '?' + Q.toString()); }}, push: function () {{}} }} }} }};
if (Q.get('izone')) ctx.element.dataset.izone = Q.get('izone');   // 확인용: 첫 화면 사건 패널에 구역 하나 열어 두기
(new Function('context', {json.dumps(js, ensure_ascii=False)}))(ctx);
</script></body></html>"""
io.open(out, "w", encoding="utf-8").write(html)
print("만듦", out)
