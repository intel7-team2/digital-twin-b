# -*- coding: utf-8 -*-
"""캡처 여러 장을 2열 종합 그림 한 장으로. 사용: py -3.12 sheet.py <출력.jpg> <파일=제목> ..."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
out = sys.argv[1]; items = [a.split("=", 1) for a in sys.argv[2:]]
W, H, pad, top = 960, 540, 16, 44
rows = (len(items) + 1) // 2
sheet = Image.new("RGB", (W * 2 + pad * 3, (H + top + pad) * rows + pad), (11, 18, 34))
d = ImageDraw.Draw(sheet); f = ImageFont.truetype("malgunbd.ttf", 22)
for i, (fn, cap) in enumerate(items):
    x = pad + (i % 2) * (W + pad); y = pad + (i // 2) * (H + top + pad)
    d.text((x, y + 8), cap, fill=(232, 237, 246), font=f)
    sheet.paste(Image.open(fn).convert("RGB").resize((W, H), Image.LANCZOS), (x, y + top))
sheet.save(out, quality=88); print(out)
