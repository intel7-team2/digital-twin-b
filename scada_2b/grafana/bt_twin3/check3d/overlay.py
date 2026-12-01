# -*- coding: utf-8 -*-
"""같은 카메라로 찍은 Factory I/O 사진 위에 Blender 모델 윤곽(하늘색 선)을 겹쳐 → check3d/ov_<묶음>.jpg
카메라가 같으므로 선이 실제 설비와 어긋나면 우리 모델의 크기 · 위치 · 모양이 틀린 것.
사용: py -3.12 overlay.py [묶음 ...]"""
import json, os, sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
H = os.path.dirname(os.path.abspath(__file__))
V = [v for v in json.load(open(os.path.join(H, "views.json"), encoding="utf-8")) if v["name"].rsplit("_", 1)[-1] in ("FL", "FR", "BR", "BL")]
T = sys.argv[1:] or sorted({v["name"].rsplit("_", 1)[0] for v in V})
NAME = {"FL": "앞 왼쪽", "FR": "앞 오른쪽", "BR": "뒤 오른쪽", "BL": "뒤 왼쪽"}
f = ImageFont.truetype("malgunbd.ttf", 20)
W, Hh = 960, 504   # Factory I/O 화면(1920×1009, 창 위 23 px부터)의 절반 = Blender 렌더 크기


def edges(bl):
    a = bl.getchannel("A"); g = bl.convert("L")
    e1 = a.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 40 else 0)           # 바깥 윤곽
    e2 = g.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 60 else 0)           # 안쪽 모서리
    e2 = ImageChops.multiply(e2, a.point(lambda v: 255 if v > 200 else 0))
    return ImageChops.lighter(e1, e2).filter(ImageFilter.MaxFilter(3))


for t in T:
    S = Image.new("RGB", (W * 2 + 30, (Hh + 36) * 2 + 10), (11, 18, 34)); d = ImageDraw.Draw(S)
    for i, a in enumerate(["FL", "FR", "BR", "BL"]):
        n = f"{t}_{a}"; x = 10 + (i % 2) * (W + 10); y = 10 + (i // 2) * (Hh + 36)
        fio = Image.open(os.path.join(H, "fio", n + ".jpg")).convert("RGB").crop((0, 23, 1920, 1032)).resize((W, Hh))
        bl = Image.open(os.path.join(H, "bl", n + ".png")).convert("RGBA").resize((W, Hh))
        e = edges(bl)
        fio = Image.blend(fio, Image.new("RGB", fio.size, (0, 0, 0)), 0.25)
        fio.paste(Image.new("RGB", fio.size, (40, 230, 255)), (0, 0), e)
        S.paste(fio, (x, y + 30)); d.text((x, y + 4), f"{t} · {NAME[a]} — 사진 = Factory I/O, 하늘색 선 = 지금 Blender 모델", fill=(232, 237, 246), font=f)
    S.save(os.path.join(H, f"ov_{t}.jpg"), quality=86); print("만듦", t)
