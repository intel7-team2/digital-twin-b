# -*- coding: utf-8 -*-
"""3D 모델 점검용 시점 목록: 설비 묶음 9개 × 4방향(앞 왼쪽 · 앞 오른쪽 · 뒤 오른쪽 · 뒤 왼쪽).
좌표는 씬 파일 단위(1 = 0.125 m). Factory I/O 카메라 좌표 = 씬 좌표 ÷ 10, Blender = X -x·S · Y -z·S · Z y·S.
Factory I/O(Unity)는 앞 = +z 쪽에서 -z를 바라봄(입고가 왼쪽)."""
import json, math, os
H = os.path.dirname(os.path.abspath(__file__))
# 이름: (기준점 x, y, z, 거리(씬 단위), 위 각도)
TARGETS = {
    "asrs": (266, 22, 150, 120, 30), "elev": (93, 22, 152, 75, 28), "f2up": (125, 26, 125, 105, 32),
    "insp": (208, 4, 168, 85, 32), "in": (311, 6, 196, 70, 32), "iso": (214, 5, 203, 48, 32),
    "rt": (136, 4, 123, 62, 16), "walk": (150, 12, 206, 80, 30), "ctrl": (204, 12, 206, 32, 22)}
AZ = {"FL": -45, "FR": 45, "BR": 135, "BL": -135}   # 0 = 앞(+z)


def views():
    out = []
    for t, (x, y, z, d, el) in TARGETS.items():
        for a, az in AZ.items():
            r, e = math.radians(az), math.radians(el)
            cam = (x + d * math.sin(r) * math.cos(e), y + d * math.sin(e), z + d * math.cos(r) * math.cos(e))
            out.append({"name": f"{t}_{a}", "cam": [round(c, 2) for c in cam], "piv": [x, y, z]})
    return out


if __name__ == "__main__":
    v = views(); json.dump(v, open(os.path.join(H, "views.json"), "w", encoding="utf-8"), indent=0); print(len(v), "시점")
