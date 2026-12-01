# -*- coding: utf-8 -*-
"""2B 후공정 라인 — Blender 점토풍 렌더링(대시보드 바탕 그림) + 겹칠 자리(픽셀 좌표) JSON.
실행: blender.exe -b --factory-startup -P blender_line.py -- <출력 폴더> [all|L1|IN|ASRS|ISO|INSP|RT|F2] [샘플 수]
  → <출력>/L1.png · <구역>.png(투명 바탕) + overlay.json(구역 바닥 다각형 · 이름표 · 카드 연결점 · 팩 자리, 픽셀 좌표)
좌표: 그림 2판(art.js)과 같은 (x = 흐름 방향, y = 앞쪽 +, z = 위). Blender Y = -y.
화풍: 둥근 모서리(베벨) · 무광 파스텔 · 떠 있는 흰 받침 · 부드러운 해 그림자. 상태(빨강)는 그림에 안 칠함 — 대시보드가 겹쳐 그림.
"""
import bpy, json, math, os, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "render")
WHICH = argv[1] if len(argv) > 1 else "all"
SAMPLES = int(argv[2]) if len(argv) > 2 else 96
os.makedirs(OUT, exist_ok=True)

# ── 장면 비우기 ──
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ── 재질(무광 파스텔) ──
def hexc(h, a=1.0):
    h = h.lstrip("#"); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4   # sRGB → 선형
    return (f(r), f(g), f(b), a)
MATS = {}
def mat(name, col, rough=0.55, emit=None):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = hexc(col); p.inputs["Roughness"].default_value = rough
    for k in ("Specular IOR Level", "Specular"):
        if k in p.inputs: p.inputs[k].default_value = 0.25; break
    if emit:
        for k in ("Emission Color", "Emission"):
            if k in p.inputs: p.inputs[k].default_value = hexc(emit); break
        if "Emission Strength" in p.inputs: p.inputs["Emission Strength"].default_value = 2.0
    MATS[name] = m; return m
C = {"base": "#FBFCFE", "tile": "#BFD3F5", "navy": "#2F3B68", "cobalt": "#5470E6", "light": "#B8C5D8", "steel": "#8E9FB7", "shelf": "#E3EAF4", "plat": "#EEF2F8",
     "belt": "#3E465A", "roller": "#2A3142", "wood": "#D9C29A", "screen": "#16213E", "glow": "#5EEAD4", "pad": "#DDE4EE"}

ZONE_OBJS = {}   # 구역 → 물체(카메라 맞춤용)
CUR = [""]
def zone(z): CUR[0] = z

def _finish(o, m, bevel):
    o.data.materials.append(mat(m, C[m]))
    if bevel:
        b = o.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = 3; b.limit_method = "ANGLE"
    if CUR[0]: ZONE_OBJS.setdefault(CUR[0], []).append(o)
    return o

def box(x, y, z, w, d, h, m, bevel=0.035):
    """그림 좌표 상자: x..x+w, y..y+d(앞 +), z..z+h"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x + w / 2, -(y + d / 2), z + h / 2))
    o = bpy.context.active_object; o.scale = (w, d, h)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(o, m, min(bevel, w / 3, d / 3, h / 3) if bevel else 0)

def cyl(x, y, z, r, h, m, axis="Z", bevel=0.03, verts=40):
    rot = {"Z": (0, 0, 0), "X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0)}[axis]
    loc = {"Z": (x, -y, z + h / 2), "X": (x + h / 2, -y, z), "Y": (x, -(y + h / 2), z)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    return _finish(o, m, min(bevel, r / 3, h / 3) if bevel else 0)

# ── 부품 ──
def conv(x, y, L, alongY=False):
    W, z = 1.0, 0.85
    if not alongY:
        for lx, ly in ((x + 0.2, y + 0.15), (x + L - 0.35, y + 0.15), (x + 0.2, y + W - 0.3), (x + L - 0.35, y + W - 0.3)): box(lx, ly, 0, 0.18, 0.18, z, "navy", 0.03)
        box(x, y, z, L, W, 0.24, "light"); box(x + 0.1, y + 0.12, z + 0.2, L - 0.2, W - 0.24, 0.08, "belt", 0.02)
        cyl(x + 0.12, y + 0.5, z + 0.2, 0.12, W - 0.1, "roller", "Y", 0.01, 24); cyl(x + L - 0.12, y + 0.5, z + 0.2, 0.12, W - 0.1, "roller", "Y", 0.01, 24)
    else:
        for lx, ly in ((x + 0.15, y + 0.2), (x + W - 0.3, y + 0.2), (x + 0.15, y + L - 0.35), (x + W - 0.3, y + L - 0.35)): box(lx, ly, 0, 0.18, 0.18, z, "navy", 0.03)
        box(x, y, z, W, L, 0.24, "light"); box(x + 0.12, y + 0.1, z + 0.2, W - 0.24, L - 0.2, 0.08, "belt", 0.02)
        cyl(x + 0.5, y + 0.12, z + 0.2, 0.12, W - 0.1, "roller", "X", 0.01, 24); cyl(x + 0.5, y + L - 0.12, z + 0.2, 0.12, W - 0.1, "roller", "X", 0.01, 24)
    # 롤러 축(Y 방향 컨베이어도 같은 모양) — 위 두 줄의 끝 롤러가 'X' 축이면 위치 보정
def turntable(x, y):
    cyl(x, y, 0, 0.3, 0.85, "navy"); cyl(x, y, 0.85, 0.82, 0.22, "light"); cyl(x, y, 1.07, 0.6, 0.03, "pad", bevel=0)
    box(x - 0.55, y - 0.45, 1.08, 1.1, 0.9, 0.05, "belt", 0.02)
def gate(x, y, wy, h, screen=True):
    box(x, y - 0.35, 0, 0.24, 0.24, h, "navy"); box(x, y + wy + 0.1, 0, 0.24, 0.24, h, "navy")
    box(x - 0.1, y - 0.4, h, 0.44, wy + 0.8, 0.32, "cobalt", 0.06)
    box(x - 0.05, y + wy / 2 - 0.25, h - 0.55, 0.34, 0.5, 0.55, "cobalt", 0.05)
    if screen:
        box(x + 0.3, y + wy / 2 - 0.18, h - 0.45, 0.04, 0.36, 0.26, "screen", 0.01)
        box(x + 0.33, y + wy / 2 - 0.12, h - 0.3, 0.01, 0.24, 0.03, "glow", 0)
def tile(rects):
    for (x0, y0), (x1, y1) in rects: box(x0 + 0.08, y0 + 0.08, -0.12, x1 - x0 - 0.16, y1 - y0 - 0.16, 0.12, "tile", 0.08)

# ── 받침(떠 있는 흰 판) + 구역 바닥 ──
TILES = {"IN": [((-0.7, -1.3), (6.7, 1.9))], "ASRS": [((6.4, -8.4), (11.0, 1.9))], "ISO": [((12.0, 1.5), (14.4, 5.8))],
         "INSP": [((11.2, -4.9), (22.3, -2.7)), ((11.2, -2.7), (14.4, 1.3))], "RT": [((20.3, -7.3), (25.6, -5.0))],
         "F2": [((17.0, -12.3), (29.3, -7.5)), ((25.8, -7.5), (29.3, -2.6)), ((22.5, -4.9), (25.8, -2.6))]}
zone("")
box(-1.6, -13.0, -0.75, 31.6, 19.4, 0.6, "base", 0.35)
for z, rs in TILES.items(): zone(z); tile(rs)

# ── 입고 + RFID ──
zone("IN"); conv(0, 0, 6.2); gate(3.0, 0, 1.0, 2.1)
# ── AS/RS ──
zone("ASRS")
box(6.85, -8.0, 0, 0.12, 9.4, 0.08, "navy", 0.02); box(10.2, -8.0, 0, 0.12, 9.4, 0.08, "navy", 0.02)
for yy in (-7.6, -5.7, -3.8, -1.9, 0): box(7.6, yy, 0, 0.12, 0.12, 5.0, "steel", 0.02); box(9.6, yy, 0, 0.12, 0.12, 5.0, "steel", 0.02)
for lv in range(4): box(7.6, -7.6, 0.95 + lv * 1.05, 2.12, 7.72, 0.08, "shelf", 0.02)
box(7.6, -7.6, 5.0, 2.12, 7.72, 0.1, "steel", 0.03)
box(6.65, 0.35, 0, 0.42, 0.42, 5.6, "navy"); box(6.5, 0.2, 1.3, 0.72, 0.72, 0.55, "cobalt", 0.06)
box(10.0, 0.35, 0, 0.42, 0.42, 5.6, "navy"); box(9.85, 0.2, 2.4, 0.72, 0.72, 0.55, "cobalt", 0.06)
# ── 출고 → TT1 → 검사 쪽 ──
zone("INSP"); conv(10.6, 0, 1.9); turntable(13.2, 0.5); conv(12.7, -3.3, 3.2, True); turntable(13.2, -3.8)
conv(14.0, -4.3, 6.6); gate(16.9, -4.3, 1.0, 2.4); turntable(21.3, -3.8)
# ── 격리 레일 ──
zone("ISO"); conv(12.7, 1.4, 3.2, True); box(12.6, 4.7, 0, 1.2, 0.7, 1.35, "navy"); box(12.7, 4.6, 1.35, 1.0, 0.5, 0.16, "cobalt")
# ── 재검사 ──
zone("RT"); conv(20.8, -5.6, 1.1, True); conv(20.8, -6.7, 4.7); gate(23.0, -6.7, 1.0, 2.1)
# ── 엘리베이터 + 2층 ──
zone("F2"); conv(22.1, -4.3, 4.3)
for qx, qy in ((26.7, -7.6), (28.5, -7.6), (26.7, -3.5), (28.5, -3.5)): box(qx, qy, 0, 0.24, 0.24, 7.2, "navy")
for lz in (1.6, 3.4, 5.2, 7.0): box(26.7, -7.6, lz, 2.04, 0.14, 0.14, "navy", 0.03); box(26.7, -3.5, lz, 2.04, 0.14, 0.14, "navy", 0.03)
box(26.95, -6.4, 4.35, 1.5, 1.8, 0.32, "cobalt", 0.06)
for qx, qy in ((17.5, -11.6), (25.1, -11.6), (17.5, -8.0), (25.1, -8.0)): box(qx, qy, 0, 0.16, 0.16, 4.2, "steel", 0.02)
box(17.4, -11.7, 4.2, 8.0, 3.9, 0.16, "plat", 0.05)
box(19.2, -9.4, 4.36, 7.4, 1.0, 0.22, "light"); box(19.3, -9.3, 4.52, 7.2, 0.8, 0.07, "belt", 0.02)
box(22.2, -9.5, 4.58, 0.16, 1.2, 0.5, "navy", 0.02)
box(21.7, -11.6, 4.36, 1.0, 2.2, 0.22, "light"); box(21.8, -11.5, 4.52, 0.8, 2.0, 0.07, "belt", 0.02)
box(17.8, -9.6, 4.36, 1.35, 1.35, 0.22, "wood")
box(17.6, -10.0, 4.36, 0.14, 0.14, 2.2, "navy", 0.02); box(19.3, -10.0, 4.36, 0.14, 0.14, 2.2, "navy", 0.02); box(17.6, -10.0, 6.56, 1.84, 0.14, 0.14, "cobalt", 0.03)
box(18.3, -9.95, 5.6, 0.3, 0.3, 0.96, "cobalt", 0.04)
zone("")

# ── 그림자 받는 바닥(투명 바탕에 그림자만) ──
bpy.ops.mesh.primitive_plane_add(size=120, location=(14, 3, -0.76)); sh = bpy.context.active_object
try: sh.is_shadow_catcher = True
except Exception: pass

# ── 빛: 하늘색 주변광 + 해(부드러운 그림자) + 보조광 ──
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = hexc("#DCE6FF"); bg.inputs[1].default_value = 0.45
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(52), math.radians(-18), math.radians(-35))); sun = bpy.context.active_object
sun.data.energy = 2.8; sun.data.angle = math.radians(22)
bpy.ops.object.light_add(type="AREA", location=(14, 18, 16)); fill = bpy.context.active_object
fill.data.energy = 350; fill.data.size = 24; fill.rotation_euler = (math.radians(-40), 0, math.radians(180))

# ── 렌더 설정(Cycles, Intel Arc 있으면 GPU) ──
sc.render.engine = "CYCLES"
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    for dev in ("ONEAPI", "CUDA", "OPTIX", "HIP"):
        try:
            pr.compute_device_type = dev; pr.get_devices()
            if any(d.type == dev for d in pr.devices):
                for d in pr.devices: d.use = True
                sc.cycles.device = "GPU"; print("렌더 장치", dev); break
        except Exception: continue
except Exception as e: print("GPU 설정 실패 → CPU", e)
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"

# ── 카메라: 앞에서 살짝 왼쪽 · 위에서(직교) ──
cam_d = bpy.data.cameras.new("cam"); cam_d.type = "ORTHO"; cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
EL, AZ = math.radians(float(os.environ.get("EL", "34"))), math.radians(float(os.environ.get("AZ", "-34")))
fwd = Vector((math.sin(AZ) * math.cos(EL) * -1, math.cos(AZ) * math.cos(EL), -math.sin(EL))).normalized()   # 앞(-Y)에서 안쪽(+Y)으로 내려다봄
def aim(center, objs, W, H, margin):
    cam.location = Vector(center) - fwd * 80
    cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted(); xs, ys = [], []
    for o in objs:
        for c in o.bound_box:
            p = inv @ (o.matrix_world @ Vector(c)); xs.append(p.x); ys.append(p.y)
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    cam.location = cam.matrix_world @ Vector((cx, cy, 0))
    dx, dy = max(xs) - min(xs), max(ys) - min(ys)
    cam_d.ortho_scale = max(dx, dy * W / H) * margin
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    bpy.context.view_layer.update()

def px(pt):   # 그림 좌표(x, y앞+, z) → 픽셀
    v = world_to_camera_view(sc, cam, Vector((pt[0], -pt[1], pt[2])))
    return [round(v.x * sc.render.resolution_x, 1), round((1 - v.y) * sc.render.resolution_y, 1)]

ANCH = {"IN": {"conv": [1.5, 0.5, 1.1], "rfid": [3.1, 0.5, 2.3], "pack": [4.9, 0.5, 1.5], "next": [6.1, 0.5, 1.1]},
        "ASRS": {"ca": [6.85, 0.55, 4.2], "rack": [8.6, -4.0, 5.1], "cb": [10.2, 0.55, 4.2], "hot": [8.6, -7.0, 1.2]},
        "ISO": {"rail": [13.2, 3.0, 1.1], "tt": [13.2, 0.5, 1.1], "rem": [13.2, 5.0, 1.4]},
        "INSP": {"head": [17.0, -3.8, 2.6], "conv": [15.0, -3.8, 1.1], "tt": [21.3, -3.8, 1.1], "pack": [16.9, -3.8, 1.4]},
        "RT": {"head": [23.1, -6.2, 2.3], "stop": [22.0, -6.2, 1.1], "conv": [21.3, -6.2, 1.1], "out": [25.3, -6.2, 1.1]},
        "F2": {"elev": [27.7, -5.5, 6.2], "sort": [22.3, -8.9, 5.0], "pal": [18.5, -9.0, 5.0], "ng": [22.2, -10.8, 4.6]}}
LABEL = {"IN": [1.5, 0.5, 2.6], "ASRS": [8.6, -3.5, 5.8], "ISO": [13.2, 3.6, 1.9], "INSP": [17.8, -3.8, 3.2], "RT": [24.6, -6.2, 1.8], "F2": [21.0, -10.0, 5.4]}
PACKAT = {"IN": [[4.9 - i * 1.0, 0.5, 1.3] for i in range(4)], "INSP": [[16.9 - i * 1.0, -3.8, 1.3] for i in range(3)],
          "RT": [[22.7 - i * 1.0, -6.2, 1.3] for i in range(3)], "ISO": [[13.2, 2.6 + i * 0.9, 1.3] for i in range(3)],
          "F2": [[24.0 - i * 1.0, -8.9, 4.8] for i in range(4)],
          "RACK": [[8.65, -7.3 + (s % 6) * 1.25 + 0.25, 1.25 + (s // 6) * 1.05] for s in range(24)]}

def overlay():
    o = {"W": sc.render.resolution_x, "H": sc.render.resolution_y, "zones": {}, "label": {}, "anchor": {}, "packat": {}}
    for z, rs in TILES.items():
        o["zones"][z] = [[px((x0, y0, 0)), px((x1, y0, 0)), px((x1, y1, 0)), px((x0, y1, 0))] for (x0, y0), (x1, y1) in rs]
    for z, p in LABEL.items(): o["label"][z] = px(p)
    for z, a in ANCH.items(): o["anchor"][z] = {k: px(v) for k, v in a.items()}
    for z, ps in PACKAT.items(): o["packat"][z] = [px(p) for p in ps]
    return o

ALL = [ob for ob in sc.objects if ob.type == "MESH" and ob != sh]
RES = {}
jobs = ["L1"] + list(TILES) if WHICH == "all" else [WHICH]
for j in jobs:
    if j == "L1":
        aim((14, 3, 1), ALL, 2576, 1144, 1.02)
    else:
        objs = ZONE_OBJS.get(j, []) + [ob for ob in ALL if ob.name.startswith("Cube") and False]
        xs = [ob.matrix_world @ Vector(c) for ob in objs for c in ob.bound_box]
        ctr = sum(xs, Vector()) / len(xs)
        aim(ctr, objs, 1380, 1000, 1.35)
    sc.render.filepath = os.path.join(OUT, j + ".png")
    bpy.ops.render.render(write_still=True)
    RES[j] = overlay(); print("렌더", j, sc.render.filepath)
old = {}
jp = os.path.join(OUT, "overlay.json")
if os.path.exists(jp):
    try: old = json.load(open(jp, encoding="utf-8"))
    except Exception: old = {}
old.update(RES)
json.dump(old, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("겹칠 자리", jp)
