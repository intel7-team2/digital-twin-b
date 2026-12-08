# -*- coding: utf-8 -*-
"""2B 메인 화면 '다음 판'(최종 시안) — 그림이 필요한 곳만 Grafana Canvas로, 나머지는 기본 패널(혼합 방식).
지금 메인(cellect-2b-main)은 그대로 두고 따로 만든다.
사용: py -3.12 grafana/build_main_next.py → grafana/dashboards/2b/cellect-2b-main-next.json (Grafana가 30초 안에 다시 읽음)
키오스크: http://127.0.0.1:3301/d/cellect-2b-main-next?kiosk&_dash.hideVariables&_dash.hideTimePicker&_dash.hideLinks

고치는 법 — 화면을 손으로 끌어 고치지 않는다(이 파일이 원본, 대시보드 편집 꺼 둠):
  색 · 글자 크기      → TOK
  패널 위치 · 크기     → GRID (Grafana 24칸 · 1칸 높이 38px · 1920×1080 키오스크)
  라인 스테이션 · 흐름 → STATIONS · FLOWS (한 줄 = 상자 하나 / 선 하나)
  할 일 문구          → DB 표 post_alarm_guide (화면 코드 아님)
  숫자 · 상태 계산     → schema/09의 v_2b_* 뷰 (화면은 SELECT만)
"""
import io, json, os
H = os.path.dirname(os.path.abspath(__file__))
DS = {"type": "grafana-postgresql-datasource", "uid": "battery-db"}
RUN = "$run_id"

# ── TOK: 색 · 글자 (fio_shots/scada_style_1130/디자인규칙_최종시안.md와 같은 값) ──────
TOK = dict(tile="#1f232a", sub="#1b1e24", line="#4a515c", box="#20242b", boxline="#3a404a",
           t1="#eef0f4", t2="#aab0ba", t3="#8f96a3", label="#c3c8d1", navy="#1E2A4F", navy_t="#c9d3f0",
           red="#C62F2E", amber="#EF9F27", ng="#c98b8b", iso="#c9a25a", feed="#2b3038", okbar="#181b1f",
           f_big=72, f_num=38, f_title=28, f_l=22, f_m=20, f_s=16, f_xs=14)
# ── GRID: 패널 위치 (x, y, w, h) — 27칸 ──────────────────────────────────────
GRID = dict(header=(0, 0, 24, 2), banner=(0, 2, 24, 3), gauge=(0, 5, 4, 6), kpi=(4, 5, 20, 6),
            line=(0, 11, 24, 8), rack=(0, 19, 7, 7), judge=(7, 19, 9, 7), alarm=(16, 19, 8, 7), footer=(0, 26, 24, 1))
PX_W = 1888 / 24
def inner(key):            # 패널 안쪽 크기(px): 가로 · 세로
    x, y, w, h = GRID[key]
    return round(w * PX_W - 34), h * 38 - 8 - 16
# ── STATIONS: (키, 이름, 지나간 팩 칸, 빨강 칸, 지금 팩 칩 칸, 줄 0 위 · 1 아래, 열 0~7) ──
STATIONS = [("IN", "입고", "c_in", "hl_in", "now_in", 0, 0), ("ASA", "크레인 A", "c_asa", "hl_asa", None, 0, 1),
            ("RACK", "랙 보관", "c_rack", "hl_rack", "now_rack", 0, 2), ("ASB", "크레인 B", "c_asb", "hl_asb", None, 0, 3),
            ("INSP", "메인 검사", "c_insp", "hl_insp", "now_insp", 0, 4), ("E1", "엘리베이터", "c_e1", None, None, 0, 5),
            ("SORT", "2층 분류", "c_sort", "hl_sort", "now_sort", 0, 6), ("PAL", "GOOD 출하", "c_pal", None, None, 0, 7),
            ("ISO", "발열 격리", "c_iso", "hl_iso", "now_iso", 1, 3), ("RT", "재검사", "c_rt", "hl_rt", "now_rt", 1, 4),
            ("NG", "NG 배출", "c_ng", None, None, 1, 7)]
# FLOWS: (보내는 곳, 받는 곳, 꺾는 점) — 꺾는 점 x · y는 (보내는 점 → 받는 점) 사이 비율
FLOWS = [("IN", "ASA", None), ("ASA", "RACK", None), ("RACK", "ASB", None), ("ASB", "INSP", None), ("INSP", "E1", None),
         ("E1", "SORT", None), ("SORT", "PAL", None), ("ASB", "ISO", None), ("INSP", "RT", None),
         ("RT", "E1", [{"x": 1, "y": 0}]), ("SORT", "NG", [{"x": 0.45, "y": 0}, {"x": 0.45, "y": 1}])]
FLOOR_SPLIT = 5.5          # 1층 | 2층 경계(열)

_id = [0]
def nid():
    _id[0] += 1
    return _id[0]


def q(sql):
    return {"datasource": DS, "refId": "A", "rawQuery": True, "editorMode": "code", "format": "table", "rawSql": " ".join(sql.split())}


# ── Canvas 부품 ─────────────────────────────────────────────────────────────
def el(kind, name, l, t, w, h, text=None, field=None, size=None, color=None, cfield=None, bg=None, bgf=None,
       border=None, bf=None, bw=0, r=0, align="center", valign="middle", conns=None):
    e = {"type": kind, "name": name,
         "config": {"text": {"mode": "field", "field": field, "fixed": ""} if field else {"mode": "fixed", "fixed": text or ""},
                    "color": {"field": cfield, "fixed": color or TOK["t1"]} if cfield else {"fixed": color or TOK["t1"]},
                    "size": size or TOK["f_m"], "align": align, "valign": valign},
         "background": {"color": {"field": bgf, "fixed": bg or "transparent"} if bgf else {"fixed": bg or "transparent"}},
         "border": {"color": {"field": bf, "fixed": border or "transparent"} if bf else {"fixed": border or "transparent"},
                    "width": bw, "radius": r},
         "constraint": {"horizontal": "left", "vertical": "top"},
         "placement": {"left": round(l), "top": round(t), "width": round(w), "height": round(h), "rotation": 0}}
    if conns:
        e["connections"] = conns
    return e


def link(target, s, t, vertices=None):
    c = {"source": s, "target": t, "targetName": target, "color": {"fixed": TOK["line"]}, "size": {"fixed": 3, "min": 1, "max": 10},
         "path": "straight", "direction": {"fixed": "forward"}, "radius": {"fixed": 10}}
    if vertices:
        c["vertices"] = vertices
    return c


def thresh(regex, steps):  # 주의: Grafana 이름 패턴은 '/…/' 꼴이 아니면 '전체 일치'
    return {"matcher": {"id": "byRegexp", "options": regex},
            "properties": [{"id": "color", "value": {"mode": "thresholds"}}, {"id": "thresholds", "value": {"mode": "absolute", "steps": steps}}]}


def step01(regex, off, on):
    return thresh(regex, [{"color": off, "value": None}, {"color": on, "value": 1}])


def chips(regex):          # 글자가 있으면 흰 칩, 없으면 투명
    return {"matcher": {"id": "byRegexp", "options": regex},
            "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": TOK["t1"]}},
                           {"id": "mappings", "value": [{"type": "special", "options": {"match": "null+nan", "result": {"color": "transparent", "index": 0}}},
                                                        {"type": "special", "options": {"match": "empty", "result": {"color": "transparent", "index": 1}}}]}]}


def canvas(key, sql, elements, overrides=(), transparent=False):
    x, y, w, h = GRID[key]
    return {"id": nid(), "type": "canvas", "title": "", "datasource": DS, "transparent": transparent,
            "gridPos": {"x": x, "y": y, "w": w, "h": h}, "targets": [q(sql)],
            "fieldConfig": {"defaults": {"color": {"mode": "fixed", "fixedColor": TOK["t1"]}}, "overrides": list(overrides)},
            "options": {"inlineEditing": False, "showAdvancedTypes": True, "panZoom": False, "infinitePan": False,
                        "root": {"type": "frame", "name": "root", "elements": elements,
                                 "background": {"color": {"fixed": "transparent"}}, "border": {"color": {"fixed": "transparent"}},
                                 "constraint": {"horizontal": "left", "vertical": "top"}, "placement": {}}}}


panels = []
# ── 머리줄 (남색 띠) ─────────────────────────────────────────────────────────
W, Hh = inner("header")
hdr = [el("rectangle", "bar", 0, 0, W, Hh + 16, bg=TOK["navy"], r=14),
       el("text", "title", 24, 0, 600, Hh + 16, text="Cellect 2B · 후공정 라인", size=TOK["f_title"], align="left")]
xr = W - 24
for lab, fld, wd in (("팩", "packs", 260), ("수신", "feed", 300), ("라인", "line_label", 300)):
    xr -= wd
    hdr += [el("text", "l_" + fld, xr, 4, wd, 18, text=lab, size=TOK["f_xs"], color=TOK["navy_t"], align="right"),
            el("text", fld, xr, 22, wd, 32, field=fld, size=TOK["f_l"], align="right")]
    xr -= 40
panels.append(canvas("header", f"""SELECT n.line_label, f.label AS feed, '투입 ' || n.packs_in || ' · 진행 ' || n.in_process AS packs
                                FROM v_2b_now n CROSS JOIN v_2b_feed f WHERE n.run_id = {RUN}""", hdr, transparent=True))
# ── 상태 띠: k 0 이상 없음 · 1 알람 · 2 수신 끊김 ─────────────────────────────
W, Hb = inner("banner")
ban = [el("rectangle", "bg", 0, 0, W, Hb + 16, bg=TOK["okbar"], bgf="k", border="#2a2f37", bw=1, r=14),
       el("rectangle", "loc", 24, 24, 210, 60, field="loc", size=TOK["f_title"], color=TOK["red"], cfield="k", bgf="lb", r=12),
       el("text", "okwhat", 24, 0, 320, Hb + 16, field="okwhat", size=30, align="left"),
       el("text", "okwho", 330, 0, 900, Hb + 16, field="okwho", size=TOK["f_m"], color=TOK["t2"], align="left"),
       el("text", "what", 256, 12, 700, 46, field="what", size=32, align="left"),
       el("text", "who", 256, 58, 760, 36, field="who", size=TOK["f_l"], align="left")]
xr = W - 24
for i in (3, 2, 1):
    wd = 250
    xr -= wd
    ban.append(el("rectangle", f"st{i}", xr, 14, wd, 46, field=f"step{i}", size=TOK["f_m"], bf=f"s{i}", bw=2, r=12))
    xr -= 12
ban += [el("text", "todo", xr - 80, 14, 80, 46, field="todo", size=TOK["f_m"], align="right"),
        el("text", "meta", W - 24 - 1100, 68, 1100, 28, field="meta", size=TOK["f_xs"], align="right")]
panels.append(canvas("banner", f"""SELECT CASE kind WHEN 'OK' THEN 0 WHEN 'ALARM' THEN 1 ELSE 2 END AS k, (kind <> 'OK')::int AS lb,
        CASE WHEN kind = 'OK' THEN '●  ' || what ELSE ' ' END AS okwhat, CASE WHEN kind = 'OK' THEN who ELSE ' ' END AS okwho,
        CASE WHEN kind <> 'OK' THEN what ELSE ' ' END AS what, CASE WHEN kind <> 'OK' THEN who ELSE ' ' END AS who, loc,
        step1, step2, step3, coalesce(NULLIF(concat_ws(' · ', note, NULLIF(meta, '')), ''), ' ') AS meta,
        (step1 IS NOT NULL)::int AS s1, (step2 IS NOT NULL)::int AS s2, (step3 IS NOT NULL)::int AS s3,
        CASE WHEN kind <> 'OK' THEN '할 일' ELSE ' ' END AS todo
    FROM v_2b_banner WHERE run_id = {RUN}""", ban,
    [thresh("k", [{"color": TOK["okbar"], "value": None}, {"color": TOK["red"], "value": 1}, {"color": TOK["feed"], "value": 2}]),
     step01("lb", "transparent", "#ffffff"), step01("s[123]", "transparent", "#ffffff")], transparent=True))
# ── 수율: 원형 게이지 (Grafana 13 기본 패널) ──────────────────────────────────
x, y, w, h = GRID["gauge"]
panels.append({"id": nid(), "type": "gauge", "title": "수율 · 목표 85%", "datasource": DS, "gridPos": {"x": x, "y": y, "w": w, "h": h},
               "targets": [q(f"SELECT yield_pct FROM v_2b_now WHERE run_id = {RUN}")],
               "fieldConfig": {"defaults": {"unit": "percent", "decimals": 1, "min": 0, "max": 100, "color": {"mode": "thresholds"},
                                            "thresholds": {"mode": "absolute", "steps": [{"color": TOK["amber"], "value": None}, {"color": "#cfd3da", "value": 85}]}},
                               "overrides": []},
               "options": {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}, "shape": "circle", "barWidthFactor": 0.2,
                           "segmentCount": 1, "segmentSpacing": 0.3, "barShape": "flat", "endpointMarker": "none", "sparkline": False,
                           "showThresholdMarkers": True, "showThresholdLabels": False, "textMode": "value", "orientation": "auto",
                           "effects": {"barGlow": False, "centerGlow": False, "rounded": False, "spotlight": False, "gradient": False},
                           "text": {"valueSize": 40}, "sizing": "auto", "minVizWidth": 75, "minVizHeight": 75}})
# ── 결과 숫자 칸 (GOOD · NG · 발열 격리 + 완료 · 재검사 · 보관) ───────────────────
W, Hk = inner("kpi")
tw = (W - 2 * 12) / 3
kpi = []
for i, (lab, fld, dot) in enumerate((("GOOD", "good", "#cfd3da"), ("NG", "ng", TOK["ng"]), ("발열 격리", "iso", TOK["iso"]))):
    x0 = i * (tw + 12)
    kpi += [el("rectangle", "t_" + fld, x0, 0, tw, 128, bg=TOK["tile"], r=12),
            el("ellipse", "d_" + fld, x0 + 22, 20, 12, 12, bg=dot),
            el("text", "l_" + fld, x0 + 42, 8, 300, 36, text=lab, size=TOK["f_m"], align="left"),
            el("text", "u_" + fld, x0 + tw - 84, 8, 64, 36, text="팩", size=TOK["f_s"], color=TOK["t2"], align="right"),
            el("text", fld, x0 + 18, 42, tw - 40, 80, field=fld, size=TOK["f_big"], align="left")]
for i, (lab, fld) in enumerate((("완료 / 투입", "s_done"), ("재검사", "s_rt"), ("평균 보관 (근사)", "s_dwell"))):
    x0 = i * (tw + 12)
    kpi += [el("rectangle", "b_" + fld, x0, 140, tw, Hk - 140, bg=TOK["sub"], r=12),
            el("text", "l_" + fld, x0 + 22, 140, 300, Hk - 140, text=lab, size=TOK["f_m"], color=TOK["t2"], align="left"),
            el("text", fld, x0 + tw - 22 - 300, 140, 300, Hk - 140, field=fld, size=30, align="right")]
panels.append(canvas("kpi", f"""SELECT good, ng, iso, done || ' / ' || packs_in AS s_done, retested || ' · 회복 ' || retest_recovered AS s_rt,
                              coalesce(avg_dwell_s || '초', '—') AS s_dwell FROM v_2b_now WHERE run_id = {RUN}""", kpi))
# ── 라인 그림 ───────────────────────────────────────────────────────────────
W, Hl = inner("line")
bw_, bh_ = 150, 84
stepx = (W - 32 - bw_) / 7
cx = lambda col: 16 + bw_ / 2 + col * stepx
rowy = (38 + 30 + bh_ / 2, 38 + 30 + bh_ + 40 + bh_ / 2)          # 제목 40 · 칩 30 · 윗줄 · 간격 32 · 아랫줄
fx = (cx(int(FLOOR_SPLIT)) + cx(int(FLOOR_SPLIT) + 1)) / 2
lin = [el("text", "ttl", 8, 0, 900, 32, text="라인 · 지나간 팩 (상자 숫자) · 흰 칩 = 지금 있는 팩", size=TOK["f_m"], color=TOK["label"], align="left"),
       el("rectangle", "fl1", 0, 36, fx, Hl - 36, bg="#15181d", r=12), el("rectangle", "fl2", fx, 36, W - fx, Hl - 36, bg="#1a1d23", r=12),
       el("text", "f1", fx - 60, 40, 52, 24, text="1층", size=TOK["f_s"], color="#7d838e"),
       el("text", "f2", W - 60, 40, 52, 24, text="2층", size=TOK["f_s"], color="#7d838e")]
pos = {k: (cx(col), rowy[row]) for k, _, _, _, _, row, col in STATIONS}
conns = {}
for a, b, vtx in FLOWS:
    (ax, ay), (bx, by) = pos[a], pos[b]
    if abs(ay - by) < 1:
        s, t = {"x": 1, "y": 0}, {"x": -1, "y": 0}
    elif abs(ax - bx) < 1:
        s, t = {"x": 0, "y": -1}, {"x": 0, "y": 1}
    elif b == "E1":
        s, t = {"x": 1, "y": 0}, {"x": 0, "y": -1}
    else:
        s, t = {"x": 1, "y": 0}, {"x": -1, "y": 0}
    conns.setdefault(a, []).append(link(b, s, t, vtx))
for k, name, cf, hf, nf, row, col in STATIONS:
    x0, y0 = pos[k]
    lin.append(el("rectangle", k, x0 - bw_ / 2, y0 - bh_ / 2, bw_, bh_, text=name, size=18, color=TOK["label"], valign="top",
                  bg=TOK["box"], bgf=hf, border=TOK["boxline"], bw=2, r=16, conns=conns.get(k)))
    lin.append(el("text", k + "_n", x0 - bw_ / 2, y0 - 8, bw_, 46, field=cf, size=TOK["f_num"]))
lin.append(el("rectangle", "dim", 0, 36, W, Hl - 36, bgf="dim_line", r=12))
for k, name, cf, hf, nf, row, col in STATIONS:
    if nf:
        x0, y0 = pos[k]
        lin.append(el("rectangle", "chip_" + k, x0 - 70, y0 - bh_ / 2 - 30, 140, 26, field=nf, size=15, color="#0f1115", bgf=nf, r=13))
panels.append(canvas("line", f"SELECT * FROM v_2b_line_now WHERE run_id = {RUN}", lin,
                     [step01("hl_.*", TOK["box"], TOK["red"]), step01("dim_line", "transparent", "rgba(17,18,23,0.62)"), chips("now_.*")]))
# ── 랙 24칸: s 0 빈칸 · 1 쓴 칸 · 2 발열 · 3 지금 보관 중 ───────────────────────
W, Hr = inner("rack")
cols = ", ".join(f"max(CASE WHEN slot = {n} THEN st END) AS s{n}, max(CASE WHEN slot = {n} THEN txt END) AS r{n}, "
                 f"max(CASE WHEN slot = {n} AND st = 3 THEN 1 ELSE 0 END) AS o{n}" for n in range(1, 25))
rack_sql = f"""WITH u AS (SELECT rack_slot AS slot, max(storage_temp_c) AS t, bool_or(hot) AS hot FROM v_2b_rack WHERE run_id = {RUN} GROUP BY 1),
  o AS (SELECT s.rack_slot AS slot, string_agg(p.plc_no::text, ',') AS packs FROM post_storage s JOIN v_2b_pack_now p USING (pack_id)
        WHERE p.run_id = {RUN} AND p.loc = '2B-RACK' AND s.retrieved_at IS NULL GROUP BY 1),
  g AS (SELECT n AS slot, CASE WHEN o.packs IS NOT NULL THEN 3 WHEN u.hot THEN 2 WHEN u.t IS NOT NULL THEN 1 ELSE 0 END AS st,
               coalesce(o.packs, to_char(u.t, 'FM90.0') || '°') AS txt
        FROM generate_series(1, 24) n LEFT JOIN u ON u.slot = n LEFT JOIN o ON o.slot = n)
  SELECT {cols} FROM g"""
cw, ch, gap, mid = 68, 30, 8, 14
ox = (W - (6 * cw + 5 * gap + mid)) / 2
rk = [el("text", "rt", 8, 0, 200, 32, text="AS/RS 랙", size=TOK["f_m"], color=TOK["label"], align="left"),
      el("text", "rl", W - 8 - 300, 0, 300, 32, text="칸 = 최고 °C · 흰 칸 = 지금 보관", size=TOK["f_xs"], color=TOK["t2"], align="right")]
for n in range(1, 25):
    c, rr = (n - 1) % 6, 3 - (n - 1) // 6
    x0, y0 = ox + c * (cw + gap) + (mid if c >= 3 else 0), 42 + rr * (ch + gap)
    rk.append(el("rectangle", f"c{n}", x0, y0, cw, ch, field=f"r{n}", size=15, cfield=f"s{n}", bf=f"s{n}", bw=2, r=8, bgf=f"o{n}"))
yl = 42 + 4 * (ch + gap)
rk += [el("text", "4s", ox, yl, 3 * cw + 2 * gap, 22, text="4S", size=TOK["f_xs"], color=TOK["t2"]),
       el("text", "6s", ox + 3 * (cw + gap) + mid, yl, 3 * cw + 2 * gap, 22, text="6S", size=TOK["f_xs"], color=TOK["t2"])]
SL = "([1-9]|1[0-9]|2[0-4])"
panels.append(canvas("rack", rack_sql, rk, [thresh("s" + SL, [{"color": "#2f343d", "value": None}, {"color": TOK["t3"], "value": 1},
                                                                {"color": TOK["iso"], "value": 2}, {"color": TOK["t1"], "value": 3}]),
                                          step01("o" + SL, "transparent", "#2f343d")]))
# ── 판정 기준 대비: 점그림(XY, 기본 패널) ────────────────────────────────────
x, y, w, h = GRID["judge"]
jsql = f"""SELECT x, y, x AS c FROM (
    SELECT 100 * dv_ratio AS x, 3 + 0.14 * (row_number() OVER (ORDER BY dv_ratio) % 3 - 1) AS y FROM v_2b_test WHERE run_id = {RUN}
    UNION ALL SELECT 100 * ir_ratio, 2 + 0.14 * (row_number() OVER (ORDER BY ir_ratio) % 3 - 1) FROM v_2b_test WHERE run_id = {RUN}
    UNION ALL SELECT 100 * temp_ratio, 1 + 0.14 * (row_number() OVER (ORDER BY temp_ratio) % 3 - 1) FROM v_2b_test WHERE run_id = {RUN}) z"""
panels.append({"id": nid(), "type": "xychart", "title": "판정 기준 대비 · 점 = 검사 1건 · 위 ΔV · 가운데 IR · 아래 온도 · 100% = NG 경계",
               "datasource": DS, "gridPos": {"x": x, "y": y, "w": w, "h": h}, "targets": [q(jsql)],
               "fieldConfig": {"defaults": {"custom": {"show": "points", "pointSize": {"fixed": 14}, "pointShape": "circle", "fillOpacity": 95,
                                                       "axisBorderShow": False, "lineWidth": 0},
                                            "color": {"mode": "fixed", "fixedColor": "#cfd3da"}},
                               "overrides": [
                                   {"matcher": {"id": "byName", "options": "x"},
                                    "properties": [{"id": "min", "value": 0}, {"id": "max", "value": 120}, {"id": "unit", "value": "percent"}, {"id": "displayName", "value": " "},
                                                   {"id": "thresholds", "value": {"mode": "absolute", "steps": [{"color": "transparent", "value": None}, {"color": TOK["ng"], "value": 100}]}},
                                                   {"id": "custom.thresholdsStyle", "value": {"mode": "dashed"}}]},
                                   {"matcher": {"id": "byName", "options": "y"},
                                    "properties": [{"id": "min", "value": 0.5}, {"id": "max", "value": 3.5}, {"id": "custom.axisPlacement", "value": "hidden"}]},
                                   {"matcher": {"id": "byName", "options": "c"},
                                    "properties": [{"id": "color", "value": {"mode": "thresholds"}},
                                                   {"id": "thresholds", "value": {"mode": "absolute", "steps": [{"color": "#cfd3da", "value": None}, {"color": TOK["ng"], "value": 100}]}}]}]},
               "options": {"mapping": "manual",
                           "series": [{"frame": {"matcher": {"id": "byIndex", "options": 0}}, "x": {"matcher": {"id": "byName", "options": "x"}},
                                       "y": {"matcher": {"id": "byName", "options": "y"}}, "color": {"matcher": {"id": "byName", "options": "c"}}}],
                           "legend": {"showLegend": False, "displayMode": "list", "placement": "bottom", "calcs": []},
                           "tooltip": {"mode": "none", "sort": "none"}}})
# ── 알람 표 (기본 패널): 미확인 먼저 · 최신순 ───────────────────────────────────
x, y, w, h = GRID["alarm"]
panels.append({"id": nid(), "type": "table", "title": "알람 · 미확인 먼저 · 최신순 · ◆ 비상 ▲ 경고", "datasource": DS,
               "gridPos": {"x": x, "y": y, "w": w, "h": h},
               "targets": [q(f"""SELECT shape AS " ", at_kst AS "시각", text AS "내용", state AS "상태", ack AS "확인"
                                FROM v_2b_alarm_list WHERE run_id = {RUN} ORDER BY unacked DESC, raised_at DESC LIMIT 4""")],
               "fieldConfig": {"defaults": {"custom": {"align": "left", "cellOptions": {"type": "color-text"}, "inspect": False},
                                            "color": {"mode": "fixed", "fixedColor": TOK["t2"]}, "noValue": "알람 없음"},
                               "overrides": [{"matcher": {"id": "byName", "options": "확인"},
                                              "properties": [{"id": "custom.cellOptions", "value": {"type": "color-background", "mode": "basic"}},
                                                             {"id": "custom.width", "value": 92}, {"id": "custom.align", "value": "center"},
                                                             {"id": "mappings", "value": [{"type": "value", "options": {
                                                                 "미확인": {"color": "#eef0f4", "index": 0}, "확인": {"color": "transparent", "index": 1}}}]}]},
                                             {"matcher": {"id": "byName", "options": " "}, "properties": [{"id": "custom.width", "value": 34}]},
                                             {"matcher": {"id": "byName", "options": "시각"}, "properties": [{"id": "custom.width", "value": 96}]},
                                             {"matcher": {"id": "byName", "options": "상태"}, "properties": [{"id": "custom.width", "value": 62}]}]},
               "options": {"showHeader": True, "cellHeight": "lg", "footer": {"show": False}}})
# ── 꼬리말 ──────────────────────────────────────────────────────────────────
W, Hf = inner("footer")
panels.append(canvas("footer", f"""SELECT '운전 #' || run_id || ' · ' || to_char(started_at AT TIME ZONE 'Asia/Seoul', 'MM-DD HH24:MI') || ' 시작 · 씬 '
                                   || coalesce(scene_version, '') || ' · 래더 ' || coalesce(ladder_version, '') AS info FROM sim_run WHERE run_id = {RUN}""",
                     [el("text", "info", 0, -8, W, Hf + 16, field="info", size=TOK["f_xs"], color=TOK["t3"], align="right")], transparent=True))

RUN_VAR = {"name": "run_id", "label": "운전", "type": "query", "datasource": DS, "refresh": 1, "sort": 0, "includeAll": False, "multi": False,
           "query": "SELECT run_id AS __value, '#' || run_id || ' · ' || to_char(started_at AT TIME ZONE 'Asia/Seoul', 'MM-DD HH24:MI') || ' · ' "
                    "|| coalesce(scene_version, '') || CASE WHEN purpose <> 'test' THEN ' · ' || purpose ELSE '' END AS __text "
                    "FROM sim_run WHERE line = '2B' ORDER BY run_id DESC",
           "definition": "2B 운전 목록", "current": {}, "options": [], "hide": 0}
dash = {"uid": "cellect-2b-main-next", "title": "Cellect 2B · 01 메인 (다음 판 · 검토용)", "tags": ["2B", "검토용"], "timezone": "Asia/Seoul",
        "editable": False, "graphTooltip": 0, "refresh": "5s", "schemaVersion": 41, "time": {"from": "now-6h", "to": "now"},
        "templating": {"list": [RUN_VAR]}, "panels": panels, "links": []}
out = os.path.join(H, "dashboards", "archive_2b", "cellect-2b-main-next.json")
io.open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(dash, ensure_ascii=False, indent=1))
print("저장", out, len(panels), "패널")
