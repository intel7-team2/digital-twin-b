# -*- coding: utf-8 -*-
"""디자인 테마 목업 3가지(같은 내용 · 다른 모양) — 고르기용. 바탕 = Blender 렌더(render_front/L1.png) + 겹칠 자리(overlay.json).
상황: 메인 검사 계측 응답 없음(화면 시험 #39) — 문제 구역을 누른 상태(사건 패널이 열림).
색 규칙(dataviz 스킬 + 팀 규칙): 상태색은 good #0ca30c · warning #fab219 · serious #ec835a · critical #d03b3b, 늘 아이콘 + 글자와 함께.
  정상은 회색(색 없음), 지난 결과(NG · 격리)는 차분한 색 + 글자. 글자는 잉크색만(계열색으로 글자 안 씀).
사용: py -3.12 mockups.py → mock_A.html · mock_B.html · mock_C.html (Edge headless로 캡처)"""
import base64, io, json, os
H = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(H, "render_front")
OV = json.load(open(os.path.join(R, "overlay.json"), encoding="utf-8"))["L1"]
IMG = "data:image/png;base64," + base64.b64encode(open(os.path.join(R, "L1.png"), "rb").read()).decode()
RW, RH = OV["W"], OV["H"]

ZN = {"IN": "입고 · RFID ①", "ASRS": "AS/RS", "ISO": "발열 격리", "INSP": "메인 검사", "RT": "재검사", "F2": "2층 분류"}
CNT = {"IN": 6, "ASRS": 6, "ISO": 1, "INSP": 2, "RT": 0, "F2": 2}
BAD = "INSP"
NOW = {"RACK": ["105", "106"], "INSP": ["103"]}


def twin(w, h, dark_labels=True, glass=False):
    """렌더 + 겹치기(구역 · 이름표 · 문제 강조 · 지금 팩)를 w×h에 맞춰 넣은 SVG"""
    s = min(w / RW, h / RH); ox, oy = (w - RW * s) / 2, (h - RH * s) / 2
    P = lambda p: (ox + p[0] * s, oy + p[1] * s)
    out = f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" style="display:block">'
    out += f'<image href="{IMG}" x="{ox:.1f}" y="{oy:.1f}" width="{RW * s:.1f}" height="{RH * s:.1f}"/>'
    for z, polys in OV["zones"].items():
        for poly in polys:
            pts = " ".join(f"{P(q)[0]:.1f},{P(q)[1]:.1f}" for q in poly)
            if z == BAD:
                out += f'<polygon points="{pts}" fill="rgba(208,59,59,0.30)" stroke="#d03b3b" stroke-width="3" stroke-linejoin="round"/>'
            else:
                out += f'<polygon class="zp" points="{pts}" fill="rgba(255,255,255,0.0)" stroke="rgba(255,255,255,0.0)" stroke-width="2"/>'
    # 지금 있는 팩(크림 칩)
    def chip(p, t):
        x, y = P(p); wv = 16 + len(t) * 8
        return f'<g><rect x="{x - wv / 2:.1f}" y="{y - 24:.1f}" width="{wv}" height="18" rx="9" fill="#FCF1D8" stroke="#8B7349"/><text x="{x:.1f}" y="{y - 11:.1f}" font-size="11" font-weight="700" fill="#3B2F17" text-anchor="middle">{t}</text></g>'
    out += chip(OV["packat"]["INSP"][0], "103") + chip(OV["packat"]["RACK"][0], "105") + chip(OV["packat"]["RACK"][3], "106")
    # 이름표
    for z, p in OV["label"].items():
        x, y = P(p); bad = z == BAD; nm = ZN[z]; v = str(CNT[z])
        wv = 26 + len(nm) * 13 + len(v) * 8 + (44 if bad else 0)
        if bad:
            out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="18" fill="none" stroke="#d03b3b" stroke-width="3" opacity=".6"/><circle cx="{x:.1f}" cy="{y:.1f}" r="30" fill="none" stroke="#d03b3b" stroke-width="2" opacity=".3"/>'
        bg = "#d03b3b" if bad else ("rgba(14,22,40,.88)" if dark_labels else "#FFFFFF")
        fg = "#FFFFFF" if (bad or dark_labels) else "#0E1A33"
        out += f'<path d="M{x:.1f} {y - 6:.1f}V{y - 30:.1f}" stroke="{"#d03b3b" if bad else "#FFFFFF"}" stroke-width="1.5" opacity=".9"/><circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{"#d03b3b" if bad else "#FFFFFF"}"/>'
        out += f'<rect x="{x - wv / 2:.1f}" y="{y - 56:.1f}" width="{wv}" height="26" rx="13" fill="{bg}" stroke="rgba(255,255,255,.25)"/>'
        out += f'<text x="{x - wv / 2 + 12:.1f}" y="{y - 38:.1f}" font-size="13" font-weight="700" fill="{fg}">{("◆ " if bad else "")}{nm}<tspan dx="8" fill="{fg}" opacity=".75">{v}</tspan>{"<tspan dx=8>이상</tspan>" if bad else ""}</text>'
    # 문제 말풍선(누르면 열린 상태)
    bx, by = P(OV["label"][BAD])
    out += f'<g transform="translate({bx + 40:.1f} {by - 150:.1f})"><rect width="250" height="66" rx="10" fill="#FFFFFF" stroke="#d03b3b" stroke-width="2"/>' \
           f'<text x="14" y="26" font-size="14" font-weight="700" fill="#0B0B0B">◆ 계측 응답 없음</text><text x="14" y="48" font-size="12" fill="#52514E">PACK 103 · 검사 위치 · 18초째 대기</text></g>' \
           f'<path d="M{bx + 40:.1f} {by - 100:.1f}L{bx + 6:.1f} {by - 58:.1f}" stroke="#d03b3b" stroke-width="2"/>'
    return out + "</svg>"


INCIDENT = [("무엇", "계측 응답 없음 — 메인 검사가 계측 엔진(serve)의 판정을 10초 넘게 못 받음"), ("어디", "메인 검사 · 4 m 롤러 컨베이어 · RFID ② 앞 스토퍼(대기 중)"),
            ("언제", "09:57:23 발생 · 18초째 · 미확인"), ("영향", "뒤 팩 2개(105 · 106) 랙에서 대기 · 라인 전체 정지 아님")]
WHY = [("09:57:05", "PACK 103 도착", "검사 센서 감지 · RFID ② 읽음"), ("09:57:06", "계측 요청 보냄", "D1700 ← 요청"), ("09:57:16", "응답 없음 10초", "제한 시간 초과"), ("09:57:23", "알람 발생", "ENGINE_TIMEOUT · HMI 표시")]
STEPS = ["계측 엔진(serve) 확인 · 다시 켜기", "HMI에서 알람 확인", "응답이 오면 검사가 자동으로 이어짐"]
KPI = [("투입", "6", ""), ("완료", "3", "/ 6"), ("GOOD", "2", ""), ("NG", "0", ""), ("격리", "1", ""), ("수율", "66.7", "%")]
ALARMS = [("◆", "09:57:23", "메인 검사 · 계측 응답 없음", "활성", "미확인", "crit"), ("▲", "09:52:01", "발열 격리 · PACK 104", "복귀", "확인", "past")]


def page(theme):
    t = {"A": dict(page="#0B1222", panel="#121C30", line="rgba(255,255,255,.08)", ink="#EEF1F6", ink2="#A9B3C4", muted="#7C879A", acc="#5873E6", chip="#1A2640", hero="#0E1730"),
         "B": dict(page="#F2F4F8", panel="#FFFFFF", line="#DFE4EC", ink="#0B1324", ink2="#4A5568", muted="#8A94A6", acc="#3F5BD8", chip="#EEF2F8", hero="#16203E"),
         "C": dict(page="#0B1222", panel="rgba(16,24,44,.72)", line="rgba(255,255,255,.12)", ink="#F2F5FA", ink2="#B8C2D3", muted="#8892A6", acc="#7C93F5", chip="rgba(255,255,255,.08)", hero="transparent")}[theme]
    css = f"""*{{box-sizing:border-box}} body{{margin:0;width:1920px;height:1080px;overflow:hidden;background:{t['page']};color:{t['ink']};font-family:"Malgun Gothic","Segoe UI",system-ui,sans-serif}}
.pn{{background:{t['panel']};border:1px solid {t['line']};border-radius:12px;{"backdrop-filter:blur(14px);" if theme == "C" else ""}}}
.h{{display:flex;align-items:center;gap:10px;padding:12px 16px;border-bottom:1px solid {t['line']};font-weight:700;font-size:15px}} .h small{{font-weight:400;color:{t['ink2']};font-size:12px}}
.k{{display:flex;flex-direction:column;gap:2px;padding:12px 16px}} .k span{{font-size:12px;color:{t['ink2']}}} .k b{{font-size:30px;line-height:1.1}} .k b small{{font-size:14px;color:{t['ink2']};font-weight:400;margin-left:3px}}
.st{{display:inline-flex;align-items:center;gap:5px;font-size:12px;font-weight:700;border-radius:999px;padding:2px 9px}}
.crit{{background:#d03b3b;color:#fff}} .idle{{background:{t['chip']};color:{t['ink2']}}} .past{{color:{t['ink2']}}}
.row{{display:grid;grid-template-columns:64px 1fr;gap:10px;padding:8px 16px;border-top:1px solid {t['line']};font-size:13px}} .row span{{color:{t['ink2']}}}
.tl{{position:relative;padding:4px 16px 4px 34px;font-size:13px}} .tl:before{{content:"";position:absolute;left:19px;top:0;bottom:0;width:2px;background:{t['line']}}}
.tl i{{position:absolute;left:14px;top:10px;width:12px;height:12px;border-radius:50%;background:{t['panel']};border:2px solid {t['muted']}}} .tl.last i{{border-color:#d03b3b;background:#d03b3b}}
.tl b{{font-variant-numeric:tabular-nums}} .tl em{{font-style:normal;color:{t['ink2']};display:block;font-size:12px}}
.stp{{display:flex;gap:10px;align-items:center;margin:6px 16px;padding:8px 12px;border:1px solid {t['line']};border-radius:8px;font-size:13px;font-weight:700}} .stp em{{font-style:normal;width:22px;height:22px;border-radius:50%;background:{t['acc']};color:#fff;display:flex;align-items:center;justify-content:center;font-size:12px}}
.btn{{display:inline-flex;align-items:center;justify-content:center;height:34px;padding:0 14px;border-radius:8px;font-size:13px;font-weight:700}}
.al{{display:grid;grid-template-columns:18px 70px 1fr 40px 54px;gap:8px;align-items:center;padding:9px 16px;border-top:1px solid {t['line']};font-size:13px}}"""
    kpi = "".join(f'<div class="k"><span>{a}</span><b>{b}<small>{c}</small></b></div>' for a, b, c in KPI)
    inc = "".join(f'<div class="row"><span>{a}</span><div>{b}</div></div>' for a, b in INCIDENT)
    why = "".join(f'<div class="tl{" last" if i == len(WHY) - 1 else ""}"><i></i><b>{a}</b> {b}<em>{c}</em></div>' for i, (a, b, c) in enumerate(WHY))
    stp = "".join(f'<div class="stp"><em>{i + 1}</em>{s}</div>' for i, s in enumerate(STEPS))
    al = "".join(f'<div class="al"><span style="color:{"#d03b3b" if c == "crit" else t["muted"]}">{a}</span><span style="font-variant-numeric:tabular-nums">{b}</span><span{" style=font-weight:700" if c == "crit" else ""}>{x}</span><span style="color:{t["ink2"]}">{y}</span><span class="st {"crit" if c == "crit" else "idle"}">{z}</span></div>' for a, b, x, y, z, c in ALARMS)
    zl = "".join(f'<div class="al" style="grid-template-columns:1fr 70px 40px"><span style="font-weight:700">{ZN[z]}</span><span class="st {"crit" if z == BAD else "idle"}">{"◆ 이상" if z == BAD else "● 대기"}</span><span style="text-align:right;color:{t["ink2"]}">{CNT[z]}</span></div>' for z in ZN)
    incident = f'''<div class="pn" style="display:flex;flex-direction:column;overflow:hidden">
<div class="h" style="background:#d03b3b;color:#fff;border:0"><span>◆ 사건 · 메인 검사</span><small style="color:#fff;opacity:.85">누른 구역의 상황</small><span style="margin-left:auto;font-size:12px;background:#fff;color:#d03b3b;border-radius:999px;padding:2px 9px">미확인 18초</span></div>
{inc}<div class="h" style="border-top:1px solid {t['line']}">왜 · 직전 신호<small>시간 순</small></div>{why}
<div class="h" style="border-top:1px solid {t['line']}">할 일</div>{stp}
<div style="display:flex;gap:8px;padding:10px 16px 14px"><span class="btn" style="background:{t['acc']};color:#fff">메인 검사 상세 ›</span><span class="btn" style="border:1px solid {t['line']}">PACK 103 기록</span><span class="btn" style="border:1px solid {t['line']}">사건 일지</span></div></div>'''
    top = f'''<div style="display:flex;align-items:center;gap:18px;height:60px;padding:0 22px;{"background:#0E1A33;color:#fff" if theme == "B" else "border-bottom:1px solid " + t['line']}">
<b style="font-size:19px">Cellect 2B <span style="font-weight:400;opacity:.7">후공정 디지털 트윈</span></b><span style="opacity:.6">라인 전체 › 메인 검사</span>
<span style="margin-left:auto;display:flex;gap:6px;font-size:12px"><span class="st idle">● 대기 4</span><span class="st idle">◐ 진행 1</span><span class="st crit">◆ 이상 1</span></span>
<span style="font-size:13px;opacity:.75">운전 #39 · 수신 정상 1초 전</span></div>'''
    if theme == "A":
        body = f'''{top}<div style="display:grid;grid-template-columns:1fr 440px;grid-template-rows:auto 1fr;gap:14px;padding:14px 20px;height:1020px">
<div class="pn" style="overflow:hidden;background:{t['hero']}">{twin(1418, 640)}</div>{incident}
<div style="display:grid;grid-template-columns:2fr 1.2fr 1.4fr;gap:14px"><div class="pn"><div class="h">이 운전<small>#39 · 09:45 시작</small></div><div style="display:grid;grid-template-columns:repeat(6,1fr)">{kpi}</div></div>
<div class="pn"><div class="h">구역 상태</div>{zl}</div><div class="pn"><div class="h">알람<small>미확인 먼저</small></div>{al}</div></div></div>'''
    elif theme == "B":
        body = f'''{top}<div style="display:grid;grid-template-columns:1fr 440px;grid-template-rows:auto 1fr;gap:16px;padding:16px 22px;height:1020px">
<div style="border-radius:14px;overflow:hidden;background:{t['hero']};box-shadow:0 10px 30px rgba(14,26,51,.25)">{twin(1414, 640)}</div>{incident}
<div style="display:grid;grid-template-columns:2fr 1.2fr 1.4fr;gap:16px"><div class="pn"><div class="h">이 운전<small>#39 · 09:45 시작</small></div><div style="display:grid;grid-template-columns:repeat(6,1fr)">{kpi}</div></div>
<div class="pn"><div class="h">구역 상태</div>{zl}</div><div class="pn"><div class="h">알람<small>미확인 먼저</small></div>{al}</div></div></div>'''
    else:
        body = f'''<div style="position:absolute;inset:0">{twin(1920, 1080)}</div><div style="position:relative">{top}</div>
<div style="position:absolute;right:22px;top:76px;width:420px;bottom:22px">{incident}</div>
<div class="pn" style="position:absolute;left:22px;top:76px;width:300px"><div class="h">이 운전<small>#39</small></div><div style="display:grid;grid-template-columns:1fr 1fr">{kpi}</div></div>
<div class="pn" style="position:absolute;left:22px;bottom:22px;width:900px"><div class="h">알람<small>미확인 먼저</small></div>{al}</div>'''
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body style="position:relative">{body}</body></html>'


for th in "ABC":
    io.open(os.path.join(H, f"mock_{th}.html"), "w", encoding="utf-8").write(page(th))
print("목업 3개")
