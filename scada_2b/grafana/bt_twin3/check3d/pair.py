# -*- coding: utf-8 -*-
"""설비 묶음마다 Factory I/O(왼쪽) · Blender(오른쪽)를 4방향으로 나란히 → check3d/pair_<묶음>.jpg
사용: py -3.12 pair.py [묶음 ...]"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__))
V = [v for v in json.load(open(os.path.join(H, "views.json"), encoding="utf-8")) if v["name"].rsplit("_", 1)[-1] in ("FL", "FR", "BR", "BL")]
T = sys.argv[1:] or sorted({v["name"].rsplit("_", 1)[0] for v in V})
NAME = {"FL": "앞 왼쪽", "FR": "앞 오른쪽", "BR": "뒤 오른쪽", "BL": "뒤 왼쪽"}
f = ImageFont.truetype("malgunbd.ttf", 20)
w, h = 800, 420
for t in T:
    S = Image.new("RGB", (w * 2 + 30, (h + 36) * 4 + 10), (11, 18, 34)); d = ImageDraw.Draw(S)
    for i, a in enumerate(["FL", "FR", "BR", "BL"]):
        n = f"{t}_{a}"; y = 10 + i * (h + 36)
        fp, bp = os.path.join(H, "fio", n + ".jpg"), os.path.join(H, "bl", n + ".png")
        if os.path.exists(fp):
            S.paste(Image.open(fp).convert("RGB").crop((0, 72, 1620, 1000)).resize((w, int(w * 928 / 1620))).crop((0, 0, w, h)), (10, y + 30))
        if os.path.exists(bp):
            b = Image.open(bp).convert("RGBA"); bg = Image.new("RGBA", b.size, (120, 124, 130, 255)); bg.alpha_composite(b)
            # Blender는 창 전체(1009 높이)를 그렸으므로 Factory I/O와 같은 영역(위 49 px · 오른쪽 팔레트 제외)으로 자름
            sx = b.width / 1920; bb = bg.convert("RGB").crop((0, int(49 * sx), int(1620 * sx), int((49 + 928) * sx)))
            S.paste(bb.resize((w, int(w * 928 / 1620))).crop((0, 0, w, h)), (w + 20, y + 30))
        d.text((10, y + 4), f"{t} · {NAME[a]} — 왼쪽 Factory I/O · 오른쪽 지금 Blender", fill=(232, 237, 246), font=f)
    S.save(os.path.join(H, f"pair_{t}.jpg"), quality=86); print("만듦", t)
