# -*- coding: utf-8 -*-
"""Factory I/O 씬(.factoryio)에서 부품 목록(종류 · 위치 · 방향)을 뽑아 JSON으로. Blender 장면 만들기(blender_line.py)의 원본.
사용: py -3.12 fio_parts.py [씬 파일] [출력 json]"""
import json, math, os, sys, xml.etree.ElementTree as ET
H = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scene", "V7_plc_3.factoryio")
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(H, "fio_parts.json")
root = ET.parse(src).getroot()
parts = []
for ob in root.iter("Object"):
    px = ob.find("Proxy")
    if px is None:
        continue
    p = px.find("Position"); f = px.find("Forward"); r = px.find("Right")
    fx, fz = float(f.get("X")), float(f.get("Z"))
    parts.append({"prefab": px.get("PrefabName"), "key": px.get("Key"),
                  "x": float(p.get("X")), "y": float(p.get("Y")), "z": float(p.get("Z")),
                  "fwd": [fx, float(f.get("Y")), fz], "right": [float(r.get("X")), float(r.get("Y")), float(r.get("Z"))],
                  "yaw": round(math.degrees(math.atan2(fx, fz)), 1),
                  "fine_pos": (ob.find("Proxy/FinePosition").text if ob.find("Proxy/FinePosition") is not None else "0"),
                  "io": [g.get("Description") for g in ob.iter("GroupIO")][:1]})
json.dump(parts, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(parts), "부품 →", out)
