# -*- coding: utf-8 -*-
"""Blender 구역 확대 렌더(render_imm/zone_<구역>.png · zmasks_<구역>/<묶음>.png · overlay_zones.json) → 구역 상세 화면용 그림.
  web/zone_<구역>.jpg      : 단색 다크 패널 색(#121C33) 위에 합친 확대 그림, 1290×806(패널 너비)
  web/zhl_<구역>_<묶음>.png : 문제 표시(빨간 반투명 채움 + 윤곽 + 빛 번짐), 같은 배율로 잘라 둠
  web/zshapes.json         : {구역: {묶음: {bbox}}}  (1290×806 기준)
  web/ovz.json             : {구역: {W, H, anchor: {구역: {이름: [x, y]}}, packat}}  (카드 연결선 · 팩 자리)
사용: py -3.12 zones_post.py [render_imm 폴더]"""
import json, os, sys
from PIL import Image, ImageChops, ImageFilter
H = os.path.dirname(os.path.abspath(__file__))
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, "render_imm")
OUT = os.path.join(R, "web"); os.makedirs(OUT, exist_ok=True)
W, Hh = 1290, 806
PANEL = (18, 28, 51)
RED = (208, 59, 59)
ov = json.load(open(os.path.join(R, "overlay_zones.json"), encoding="utf-8"))
zsh, ovz = {}, {}
for zid, o in ov.items():
    f = W / o["W"]
    im = Image.open(os.path.join(R, "zone_" + zid + ".png")).convert("RGBA")
    bg = Image.new("RGBA", im.size, PANEL + (255,)); bg.alpha_composite(im)
    bg.convert("RGB").resize((W, Hh), Image.LANCZOS).save(os.path.join(OUT, "zone_" + zid + ".jpg"), quality=84, optimize=True, progressive=True)
    sc = lambda p: [round(p[0] * f, 1), round(p[1] * f, 1)]
    pk = o.get("packat", {})
    ovz[zid] = {"W": W, "H": Hh, "anchor": {zid: {k: sc(v) for k, v in o["anchor"].get(zid, {}).items()}},
                "packat": [sc(p) for p in pk.get("RACK" if zid == "ASRS" else zid, [])]}
    zsh[zid] = {}
    md = os.path.join(R, "zmasks_" + zid)
    for fn in sorted(os.listdir(md)):
        key = fn[:-4]
        if key == zid: continue
        a = Image.open(os.path.join(md, fn)).getchannel("A").resize((W, Hh), Image.LANCZOS)
        a = a.point(lambda v: 255 if v > 40 else int(v * 255 / 40))
        if not a.getbbox(): continue
        ring = ImageChops.subtract(a.filter(ImageFilter.MaxFilter(7)), a.filter(ImageFilter.MinFilter(3)))
        glow = a.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(14))
        out = Image.new("RGBA", (W, Hh), RED + (0,))
        def layer(alpha, k, col=RED):
            L = Image.new("RGBA", (W, Hh), col + (0,)); L.putalpha(alpha.point(lambda v: int(v * k))); return L
        out.alpha_composite(layer(glow, 0.55)); out.alpha_composite(layer(a, 0.40, (232, 70, 70))); out.alpha_composite(layer(ring, 1.0, (255, 96, 96)))
        bb = out.getbbox()
        out.crop(bb).save(os.path.join(OUT, "zhl_" + zid + "_" + key + ".png"), optimize=True)
        zsh[zid][key] = {"bbox": list(bb)}
json.dump(zsh, open(os.path.join(OUT, "zshapes.json"), "w", encoding="utf-8"), ensure_ascii=False)
json.dump(ovz, open(os.path.join(OUT, "ovz.json"), "w", encoding="utf-8"), ensure_ascii=False)
print({z: sorted(v) for z, v in zsh.items()})
