# -*- coding: utf-8 -*-
"""트윈 3판 그림 · 글꼴 넣기: main.js의 자리표(__ASSETS__ · __SHAPES__ · __OVI__ · __OVZ__ · __ZSH__ · __FONTS__ · __AV__)를 실제 값으로 바꾼다.
그림은 data URI로 코드 안에 들어가고, 화면에서는 처음 한 번만 blob 주소로 풀어 둠(main.js A_()).
글꼴(Pretendard 400 · 600 · 700, SIL OFL 1.1)도 data URI로 넣고, 화면에서 처음 한 번만 FontFace로 등록(Business Text CSS 칸은 @font-face를 못 씀).
  글꼴 위치: app/fonts/ 가 있으면 그것, 없으면 환경 변수 PRETENDARD_DIR, 그것도 없으면 D:\\seojung\\tools\\fonts\\pretendard
build_twin3_bt.py(Grafana)와 harness.py(로컬 확인)가 같이 씀."""
import base64, hashlib, io, json, os
H = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(os.path.dirname(H), "render_imm", "web")
ZONES = ["IN", "ASRS", "ISO", "INSP", "RT", "F2"]
# 문제 표시 단위 = v_2b_line_now의 hl_* (main.js HLMAP과 같아야 함)
GROUPS = {"IN_RFID": "IN", "ASRS_CRANE_A": "ASRS", "ASRS_RACK": "ASRS", "ASRS_CRANE_B": "ASRS", "ISO_RAIL": "ISO",
          "INSP_STATION": "INSP", "RT_STATION": "RT", "F2_SORT": "F2"}
FONT_W = {"400": "Regular", "600": "SemiBold", "700": "Bold"}


def _font_dir():
    for d in [os.path.join(H, "fonts"), os.environ.get("PRETENDARD_DIR", ""), r"D:\seojung\tools\fonts\pretendard"]:
        if d and os.path.isfile(os.path.join(d, "Pretendard-Regular.subset.woff2")):
            return d
    raise SystemExit("Pretendard 글꼴(Pretendard-*.subset.woff2)을 찾지 못함 — app/fonts 또는 PRETENDARD_DIR")


def _uri(fn):
    b = open(os.path.join(WEB, fn), "rb").read()
    mt = "image/jpeg" if fn.endswith(".jpg") else "image/png"
    return "data:" + mt + ";base64," + base64.b64encode(b).decode("ascii")


def fonts():
    d = _font_dir()
    return {w: "data:font/woff2;base64," + base64.b64encode(open(os.path.join(d, f"Pretendard-{n}.subset.woff2"), "rb").read()).decode("ascii")
            for w, n in FONT_W.items()}


def payload():
    files = ["base.jpg"] + ["hv_%s.png" % z for z in ZONES] + ["hl_%s.png" % g for g in GROUPS] + \
            ["zone_%s.jpg" % z for z in ZONES] + ["zhl_%s_%s.png" % (z, g) for g, z in GROUPS.items()]
    assets = {f: _uri(f) for f in files}
    sh = json.load(open(os.path.join(WEB, "shapes.json"), encoding="utf-8"))
    shapes = {}
    for z in ZONES: shapes[z] = {"bbox": sh[z]["bbox"], "hull": sh[z]["hull"], "top": sh[z]["top"]}
    for g in GROUPS: shapes[g] = {"bbox": sh[g]["bbox"]}
    ov = json.load(open(os.path.join(os.path.dirname(WEB), "overlay.json"), encoding="utf-8"))["IMM"]
    ovi = {"packat": ov["packat"]}
    ovz = json.load(open(os.path.join(WEB, "ovz.json"), encoding="utf-8"))
    zs = json.load(open(os.path.join(WEB, "zshapes.json"), encoding="utf-8"))
    zsh = {z: {g: zs[z][g] for g, zz in GROUPS.items() if zz == z and g in zs.get(z, {})} for z in ZONES}
    av = hashlib.md5("".join(assets[f] for f in files).encode("ascii")).hexdigest()[:10]
    return {"__ASSETS__": assets, "__SHAPES__": shapes, "__OVI__": ovi, "__OVZ__": ovz, "__ZSH__": zsh, "__FONTS__": fonts(), "__AV__": av}


def embed(js):
    p = payload()
    for k in ["__ASSETS__", "__SHAPES__", "__OVI__", "__OVZ__", "__ZSH__", "__FONTS__"]:
        assert js.count(k) == 1, k
        js = js.replace(k, json.dumps(p[k], ensure_ascii=False, separators=(",", ":")))
    assert js.count("__AV__") == 1
    return js.replace("__AV__", p["__AV__"])


if __name__ == "__main__":
    p = payload()
    tot = sum(len(v) for v in p["__ASSETS__"].values())
    ft = sum(len(v) for v in p["__FONTS__"].values())
    print(len(p["__ASSETS__"]), "장 · data URI", round(tot / 1024), "KB · 글꼴", round(ft / 1024), "KB · 판", p["__AV__"])
