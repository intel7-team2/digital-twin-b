# -*- coding: utf-8 -*-
"""치수 재기: Factory I/O 사진 위에 가정한 3D 상자 · 선을 같은 카메라로 그려 실제 모서리와 맞는지 본다.
좌표는 Factory I/O 세계(m) = 씬 좌표 × 0.125 (X 오른쪽 · Y 위 · Z 앞). 카메라 = views.json, 세로 화각 48°, 화면 1920×1009(창 위 23 px부터).
사용(파이썬에서): from wire import draw; draw("asrs_FL", [("box", (x0,x1,y0,y1,z0,z1), (r,g,b)), ("line", [(x,y,z), ...], (r,g,b))], "출력.jpg")"""
import json, math, os
from PIL import Image, ImageDraw
H = os.path.dirname(os.path.abspath(__file__))
V = {v["name"]: v for v in json.load(open(os.path.join(H, "views.json"), encoding="utf-8"))}
FOV, VH, Y0 = 48.0, 1009, 23


def cam(view):
    C = [c * 0.125 for c in V[view]["cam"]]; P = [c * 0.125 for c in V[view]["piv"]]
    f = [P[i] - C[i] for i in range(3)]; n = math.sqrt(sum(a * a for a in f)); f = [a / n for a in f]
    up = (0, 1, 0)
    r = (up[1] * f[2] - up[2] * f[1], up[2] * f[0] - up[0] * f[2], up[0] * f[1] - up[1] * f[0]); n = math.sqrt(sum(a * a for a in r)); r = [a / n for a in r]
    u = (f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0])
    return C, f, r, u


def proj(view, X):
    C, f, r, u = cam(view)
    d = [X[i] - C[i] for i in range(3)]
    xc = sum(d[i] * r[i] for i in range(3)); yc = sum(d[i] * u[i] for i in range(3)); zc = sum(d[i] * f[i] for i in range(3))
    if zc <= 0.05: return None
    k = (VH / 2) / math.tan(math.radians(FOV) / 2)
    return 960 + xc / zc * k, Y0 + VH / 2 - yc / zc * k


def draw(view, items, out, crop=None):
    im = Image.open(os.path.join(H, "fio", view + ".jpg")).convert("RGB"); d = ImageDraw.Draw(im)
    def seg(a, b, col, w=2):
        pa, pb = proj(view, a), proj(view, b)
        if pa and pb: d.line([pa, pb], fill=col, width=w)
    for kind, g, col in items:
        if kind == "box":
            x0, x1, y0, y1, z0, z1 = g
            P = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
            for i in range(8):
                for j in range(i + 1, 8):
                    if sum(P[i][k] != P[j][k] for k in range(3)) == 1: seg(P[i], P[j], col)
        elif kind == "line":
            for a, b in zip(g, g[1:]): seg(a, b, col)
        elif kind == "pt":
            p = proj(view, g)
            if p: d.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], outline=col, width=2)
    if crop: im = im.crop(crop)
    im.save(out, quality=88)
