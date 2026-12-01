# -*- coding: utf-8 -*-
"""Blender 마스크(render_imm/masks/*.png: 그 설비만 흰색 · 알파) → 대시보드용 강조 그림 + 누르는 영역 다각형.
  hl_<묶음>.png : 문제 표시(빨간 반투명 채움 + 선명한 윤곽 + 바깥 빛 번짐), 1920×1080
  hv_<구역>.png : 마우스를 올렸을 때(흰 윤곽 + 옅은 채움)
  shapes.json   : 묶음 · 구역마다 감싸는 다각형(누르는 영역) · 무게중심(이름표 자리)
  base.jpg      : 몰입형 바탕(남색 위에 렌더)
사용: py -3.12 masks_post.py [render_imm 폴더]"""
import json, os, sys
from PIL import Image, ImageChops, ImageFilter
H = os.path.dirname(os.path.abspath(__file__))
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(H, "render_imm")
OUT = os.path.join(R, "web"); os.makedirs(OUT, exist_ok=True)
W, Hh = 1920, 1080
BG = (16, 25, 48)
im = Image.open(os.path.join(R, "IMM.png")).convert("RGBA")
bg = Image.new("RGBA", im.size, BG + (255,)); bg.alpha_composite(im)
bg.convert("RGB").resize((W, Hh), Image.LANCZOS).save(os.path.join(OUT, "base.jpg"), quality=86, optimize=True, progressive=True)


def hull(points):
    pts = sorted(set(points))
    if len(pts) < 3: return pts
    def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


shapes = {}
md = os.path.join(R, "masks")
for f in sorted(os.listdir(md)):
    if not f.endswith(".png"): continue
    key = f[:-4]
    a = Image.open(os.path.join(md, f)).getchannel("A").resize((W, Hh), Image.LANCZOS)
    a = a.point(lambda v: 255 if v > 40 else int(v * 255 / 40))
    if not a.getbbox(): continue
    dil = a.filter(ImageFilter.MaxFilter(7))
    ring = ImageChops.subtract(dil, a.filter(ImageFilter.MinFilter(3)))
    glow = a.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(12))
    red = (208, 59, 59)
    # 문제 표시: 빛 번짐(옅게) → 채움(반투명) → 윤곽(선명)
    out = Image.new("RGBA", (W, Hh), red + (0,))
    def layer(alpha, k, col=red):
        L = Image.new("RGBA", (W, Hh), col + (0,)); L.putalpha(alpha.point(lambda v: int(v * k))); return L
    out.alpha_composite(layer(glow, 0.55)); out.alpha_composite(layer(a, 0.42, (232, 70, 70))); out.alpha_composite(layer(ring, 1.0, (255, 96, 96)))
    out.crop(out.getbbox()).save(os.path.join(OUT, "hl_" + key + ".png"), optimize=True)
    # 마우스: 흰 윤곽 + 옅은 채움
    hv = Image.new("RGBA", (W, Hh), (255, 255, 255, 0)); hv.alpha_composite(layer(a, 0.10, (255, 255, 255))); hv.alpha_composite(layer(ring, 0.95, (210, 228, 255)))
    hv.crop(hv.getbbox()).save(os.path.join(OUT, "hv_" + key + ".png"), optimize=True)
    # 누르는 영역(감싸는 다각형) · 자리
    bb = out.getbbox(); sm = a.resize((W // 6, Hh // 6))
    px = sm.load(); pts = [(x * 6, y * 6) for y in range(sm.size[1]) for x in range(sm.size[0]) if px[x, y] > 60]
    hl = hull(pts) if pts else []
    cx = sum(p[0] for p in pts) / len(pts) if pts else 0; cy = sum(p[1] for p in pts) / len(pts) if pts else 0
    top = min(pts, key=lambda p: p[1]) if pts else (0, 0)
    shapes[key] = {"bbox": list(bb), "hull": hl, "center": [round(cx), round(cy)], "top": list(top), "px": len(pts)}
json.dump(shapes, open(os.path.join(OUT, "shapes.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(len(shapes), "묶음 · 구역", sorted(shapes))
