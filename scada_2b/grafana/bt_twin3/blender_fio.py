# -*- coding: utf-8 -*-
"""2B 후공정 라인 — Factory I/O 씬(V7_plc_3) 부품 267개를 실제 위치 · 방향 그대로 Blender로 옮겨 점토풍 렌더링.
실행: blender.exe -b --factory-startup -P blender_fio.py -- <출력 폴더> [L1|zones|all] [샘플 수]
  입력: fio_parts.json(fio_parts.py가 씬 파일에서 뽑음)
  출력: L1.png(라인 전체) · <구역>.png(구역 확대) + overlay.json(구역 바닥 · 이름표 · 카드 연결점 · 팩 자리 → 픽셀 좌표)
좌표: Factory I/O 1칸 = 0.125 m, (x, y위, z) → Blender (X = -x, Y = -z, Z = y) — Factory I/O 화면처럼 입고가 왼쪽, 격리 레일이 앞쪽.
부품 모양은 Factory I/O 부품을 본뜬 단순화(롤러 하나하나 · 다리 · 측면 틀 · 센서 · 반사판 · 펜스 망까지). 안 보이는 쪽 설비도 모두 넣음.
색: 무광 파스텔(설비 = 밝은 회색 틀 + 코발트 기계 + 남색 다리), 상태색(빨강 · 주황 · 초록)은 그림에 안 씀 — 경광등 · 비상정지도 꺼진 색.
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

H = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(H, "render_fio")
WHICH = argv[1] if len(argv) > 1 else "L1"
SAMPLES = int(argv[2]) if len(argv) > 2 else 64
EL, AZ = math.radians(float(os.environ.get("EL", "42"))), math.radians(float(os.environ.get("AZ", "-14")))
os.makedirs(OUT, exist_ok=True)
S = 0.125
PARTS = json.load(open(os.path.join(H, "fio_parts.json"), encoding="utf-8"))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ── 재질 ──
def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]
MAT = {}
def M(name):
    if name in MAT: return MAT[name]
    spec = {"floor": ("#22335E", .85), "frame": ("#F5F7FB", .45), "roller": ("#A3AFC0", .3), "belt": ("#3E465A", .7), "leg": ("#3A4870", .5),
            "cobalt": ("#5873E6", .4), "navy": ("#4B5E8C", .45), "light": ("#EEF2F7", .6), "steel": ("#8C9BB0", .4), "grate": ("#E8EDF4", .7),
            "dark": ("#1B2338", .5), "screen": ("#101A33", .3), "glow": ("#67E8F9", .3), "cabinet": ("#E3E8EF", .5), "lamp": ("#F1F5F9", .2),
            "pad": ("#4A5368", .8), "grating": ("#56658A", .7), "truss": ("#5A6C98", .45), "deco": ("#B9C2CE", .6), "mirror": ("#E8EEF6", .15), "wood": ("#D8C39C", .8), "fence": ("#9FB2CC", .4)}[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = lin(spec[0]); p.inputs["Roughness"].default_value = spec[1]
    if name == "glow":
        p.inputs["Emission Color"].default_value = lin("#67E8F9"); p.inputs["Emission Strength"].default_value = 3.0
    if name in ("mesh", "glass"):
        pass
    MAT[name] = m; return m
def glass(name, col, alpha):
    if name in MAT: return MAT[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = lin(col); p.inputs["Alpha"].default_value = alpha; p.inputs["Roughness"].default_value = 0.3
    try: m.blend_method = "BLEND"
    except Exception: pass
    MAT[name] = m; return m

# ── 기본 도형(부품 좌표계: 앞 = +Y, 오른쪽 = +X, 위 = +Z, 원점 = 부품 위치 바닥 기준) ──
ZONE = [""]; ZOBJ = {}; GRP = [""]
PY = [0]
def _mk(mesh_obj, mat, parent, bevel):
    o = mesh_obj
    if isinstance(mat, str): o.data.materials.append(M(mat))
    else: o.data.materials.append(mat)
    if bevel:
        b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 2; b.limit_method = "ANGLE"
    o.parent = parent
    if ZONE[0]: ZOBJ.setdefault(ZONE[0], []).append(o)
    o["zone"] = ZONE[0]; o["grp"] = GRP[0]; o["py"] = PY[0]   # 마스크(윤곽) 렌더용 표시 · 부품 높이(Factory I/O y)
    return o
def bx(par, cx, cy, cz0, w, d, h, mat, bevel=0.02):
    """부품 좌표 (cx, cy) 중심, 바닥 cz0, 크기 w(X) × d(Y) × h(Z)"""
    me = bpy.data.meshes.new("b"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("b", me); sc.collection.objects.link(o)
    o.scale = (w, d, h); o.location = (cx, cy, cz0 + h / 2)
    return _mk(o, mat, par, min(bevel, w / 3, d / 3, h / 3) if bevel else 0)
def cy_(par, cx, cy, cz0, r, h, mat, axis="Z", verts=24, bevel=0.0):
    me = bpy.data.meshes.new("c"); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=h); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("c", me); sc.collection.objects.link(o)
    if axis == "X": o.rotation_euler = (0, math.pi / 2, 0); o.location = (cx, cy, cz0)
    elif axis == "Y": o.rotation_euler = (math.pi / 2, 0, 0); o.location = (cx, cy, cz0)
    else: o.location = (cx, cy, cz0 + h / 2)
    return _mk(o, mat, par, bevel)
def part_root(p):
    e = bpy.data.objects.new(p["prefab"], None); sc.collection.objects.link(e)
    fx, fz = p["fwd"][0], p["fwd"][2]
    e.location = (-p["x"] * S, -p["z"] * S, 0)
    e.rotation_euler = (0, 0, math.atan2(fx, -fz))
    return e

# ── 부품 모양 ──
def conveyor(par, L, top, kind="roller", W=0.9):
    """L 길이(앞 방향) · top = 벨트 윗면 높이(바닥 기준). 다리는 바닥(또는 아래 판)까지"""
    body = 0.16; z0 = top - body; legb = max(0.0, top - 0.55)
    for sx in (-W / 2 + 0.03, W / 2 - 0.03):
        bx(par, sx, 0, z0, 0.05, L, body, "frame", 0.015)
    for yy in [-L / 2 + 0.15, L / 2 - 0.15] + ([0] if L > 3 else []):
        for sx in (-W / 2 + 0.08, W / 2 - 0.08): bx(par, sx, yy, legb, 0.06, 0.06, z0 - legb, "leg", 0.01)
        bx(par, 0, yy, legb + 0.12, W - 0.16, 0.04, 0.04, "leg", 0.01)
    if kind == "roller":
        n = int(L / 0.125)
        for i in range(n): cy_(par, 0, -L / 2 + 0.0625 + i * 0.125, top - 0.03, 0.03, W - 0.1, "roller", "X", 12)
    else:
        bx(par, 0, 0, top - 0.04, W - 0.1, L - 0.1, 0.04, "belt", 0.01)
        for yy in (-L / 2 + 0.06, L / 2 - 0.06): cy_(par, 0, yy, top - 0.05, 0.05, W - 0.08, "roller", "X", 16)
def build(p):
    k, y = p["prefab"], p["y"] * S
    par = part_root(p)
    if k in ("RollerConveyor2M", "RollerConveyor4M", "BeltConveyor2M", "LoadingConveyor"):
        L = 4.0 if k.endswith("4M") else 2.0
        conveyor(par, L, y + 0.32, "belt" if k.startswith("Belt") else "roller")
        if k == "LoadingConveyor": bx(par, 0, L / 2 - 0.1, y + 0.32, 0.9, 0.08, 0.12, "cobalt", 0.01)
    elif k == "CurvedRollerConveyor":   # 90° 굽은 롤러: 중심선 반지름 1.375 m, 폭 0.9 m (씬에서 양쪽 직선 끝에 맞춰 잼)
        top = y + 0.32; R = 1.375; cxl, cyl = -0.875, 0.875
        for i in range(12):
            a = math.radians(-90 + 3.75 + i * 7.5); c, s_ = math.cos(a), math.sin(a)
            o = cy_(par, cxl + R * c, cyl + R * s_, top - 0.03, 0.03, 0.82, "roller", "X", 10); o.rotation_euler = (0, math.pi / 2, a)
        for r in (R - 0.45, R + 0.45):
            n = 12
            for i in range(n):
                a = math.radians(-90 + (i + 0.5) * 90 / n); L = r * math.radians(90 / n) * 1.05
                o = bx(par, cxl + r * math.cos(a), cyl + r * math.sin(a), top - 0.16, 0.05, L, 0.16, "frame", 0.005); o.rotation_euler = (0, 0, a)
        for a in (-70, -20):
            for r in (R - 0.38, R + 0.38): bx(par, cxl + r * math.cos(math.radians(a)), cyl + r * math.sin(math.radians(a)), 0, 0.06, 0.06, top - 0.16, "leg", 0.01)
    elif k == "Turntable":
        top = y + 0.32
        o = cy_(par, 0, 0, 0, 1.05 / math.cos(math.radians(22.5)), top - 0.22, "navy", verts=8, bevel=0.02); o.rotation_euler = (0, 0, math.radians(22.5))   # 팔각 받침(맞변 2.1 m)
        cy_(par, 0, 0, top - 0.22, 0.9, 0.06, "light", verts=48, bevel=0.01)
        conveyor(par, 1.6, top, "roller", 0.9)
    elif k == "RollerStop":
        bx(par, 0, 0, y + 0.2, 0.86, 0.06, 0.16, "cobalt", 0.01)
    elif k == "Rack":   # 3칸 × 9단 선반 한 덩이(길이 3.375 m · 깊이 1.2 m · 높이 7.3 m) — Factory I/O 같은 카메라로 잼
        Lr, D, Hh, P0, PP = 3.375, 1.2, 7.3, 0.45, 0.8
        ys = [-Lr / 2 + 0.06 + i * (Lr - 0.12) / 3 for i in range(4)]   # 끝 기둥을 조금 안쪽으로 — 옆 랙 기둥과 같은 자리에 겹치면 렌더가 검게 깨짐
        for yy in ys:
            for xx in (-D / 2, D / 2): bx(par, xx, yy, 0, 0.09, 0.09, Hh, "steel", 0.01)
        bw = Lr / 3; n = 9; dz = (Hh - 0.4) / n; L = math.hypot(bw, dz); ang = math.atan2(bw, dz)
        for bay in range(3):   # 긴 면 가새: 칸마다 위아래로 지그재그(Factory I/O처럼 앞에서 보임)
            yc = ys[bay] + bw / 2
            for i in range(n):
                o = bx(par, 0, yc, 0.2 + i * dz + dz / 2 - L / 2, 0.045, 0.045, L, "steel", 0); o.rotation_euler = (ang * (1 if (i + bay) % 2 else -1), 0, 0)
        for xx in (-D / 2, D / 2): bx(par, xx, 0, Hh - 0.08, 0.08, Lr, 0.08, "steel", 0)
        for lv in range(9):
            z = P0 + lv * PP
            for b in range(3):
                yc = ys[b] + Lr / 6
                for dy in (-0.32, 0.32): bx(par, 0, yc + dy, z, D + 0.1, 0.07, 0.07, "cobalt", 0.005)   # 받침 팔 한 쌍
    elif k == "StackerCrane":   # 격자(트러스) 문틀: 레일 14 m · 높이 9 m, 승강 기둥은 대기 위치(입고 · 출고 컨베이어 쪽, 앞쪽 -Y)
        Lrail, Hc, T = 14.0, 9.0, 0.5
        bx(par, 0, 0, 0, 0.2, Lrail + 0.5, 0.08, "navy", 0.01)
        bx(par, 0, 0, Hc - 0.45, T, Lrail + T, 0.45, "truss", 0.02)
        for yy in (-Lrail / 2, Lrail / 2):
            for dx in (-T / 2, T / 2):
                for dy in (-T / 2, T / 2): bx(par, dx, yy + dy, 0, 0.07, 0.07, Hc - 0.45, "truss", 0)
            n = 9; dz = (Hc - 0.6) / n
            for i in range(n):
                z0 = 0.1 + i * dz
                for dx in (-T / 2, T / 2):   # 옆면 X 가새
                    L = math.hypot(T, dz)
                    for sgn in (1, -1):
                        o = bx(par, dx, yy, z0 + dz / 2 - L / 2, 0.035, 0.035, L, "truss", 0); o.rotation_euler = (sgn * math.atan2(T, dz), 0, 0)
                bx(par, 0, yy, z0, T, T, 0.05, "truss", 0)
        my = -4.75   # 대기 위치(55) = 입고 컨베이어 앞
        bx(par, 0, my, 0.08, 0.9, 1.6, 0.4, "navy", 0.04)
        for dy in (-0.3, 0.3): bx(par, 0, my + dy, 0.48, 0.42, 0.42, Hc - 1.0, "cobalt", 0.04)
        bx(par, 0, my, 1.1, 1.1, 1.3, 0.35, "cobalt", 0.04)
        for xx in (-0.28, 0.28): bx(par, xx, my, 1.25, 0.08, 1.9, 0.05, "steel", 0.01)
    elif k == "Elevator":   # 2층으로 올리는 탑(폭 2.1 m · 높이 8 m, 면마다 X 가새) + 가운데 승강 기둥 + 운반대
        Hh, Wd = 8.0, 2.1; rings = (0.0, 2.75, 5.4, Hh - 0.12)
        for xx in (-Wd / 2, Wd / 2):
            for yy in (-Wd / 2, Wd / 2): bx(par, xx, yy, 0, 0.14, 0.14, Hh, "navy", 0.01)
        for z in rings:
            for (xx, yy, w, d) in ((0, -Wd / 2, Wd, 0.12), (0, Wd / 2, Wd, 0.12), (-Wd / 2, 0, 0.12, Wd), (Wd / 2, 0, 0.12, Wd)): bx(par, xx, yy, z, w, d, 0.12, "navy", 0.01)
        for z0, z1 in zip(rings, rings[1:]):
            dz = z1 - z0; L = math.hypot(Wd, dz); ang = math.atan2(Wd, dz)
            for yy in (-Wd / 2, Wd / 2):
                for sgn in (1, -1):
                    o = bx(par, 0, yy, z0 + dz / 2 - L / 2 + 0.06, 0.06, 0.06, L, "navy", 0); o.rotation_euler = (0, sgn * ang, 0)
            for xx in (-Wd / 2, Wd / 2):
                for sgn in (1, -1):
                    o = bx(par, xx, 0, z0 + dz / 2 - L / 2 + 0.06, 0.06, 0.06, L, "navy", 0); o.rotation_euler = (sgn * ang, 0, 0)
        bx(par, 0, 0.55, 0, 0.5, 0.45, Hh, "dark", 0.02)   # 승강 기둥(벨트)
        bx(par, 0, 0.55, Hh, 0.6, 0.6, 0.35, "cobalt", 0.03)   # 위 모터
        bx(par, 0, -0.1, 3.15, 1.4, 1.4, 0.12, "cobalt", 0.03); conveyor(par, 1.2, 3.55, "roller", 0.9)
    elif k == "PickNPlace":   # 4다리 문틀(2.4 m × 2.4 m, 2층 바닥 위) + 위 테 + 가운데 보 + 수직 팔 · 집게
        top = y + 0.5; Wf = 2.4
        for xx in (-Wf / 2, Wf / 2):
            for yy in (-Wf / 2, Wf / 2): bx(par, xx, yy, top - 2.1, 0.16, 0.16, 2.1, "navy", 0.01)
        for (xx, yy, w, d) in ((0, -Wf / 2, Wf, 0.18), (0, Wf / 2, Wf, 0.18), (-Wf / 2, 0, 0.18, Wf), (Wf / 2, 0, 0.18, Wf)): bx(par, xx, yy, top - 0.2, w, d, 0.2, "cobalt", 0.02)
        bx(par, 0, 0, top - 0.18, Wf, 0.24, 0.18, "cobalt", 0.02)
        bx(par, 0.2, 0, top - 1.1, 0.16, 0.16, 1.0, "steel", 0.01); bx(par, 0.2, 0, top - 1.22, 0.45, 0.32, 0.12, "cobalt", 0.02)
    elif k == "Palletizer":   # 닫힌 함(1.8 m × 1.8 m · 바닥 ~ 4 m) + 위 입구 테
        W, Hh = 1.8, 4.0
        bx(par, 0, 0, 0, W, W, Hh, "navy", 0.04)
        bx(par, 0, 0, Hh, W - 0.3, W - 0.3, 0.04, "dark", 0.01)
        bx(par, 0, W / 2 + 0.005, 1.0, 0.9, 0.01, 1.6, "cobalt", 0)   # 앞 문
    elif k in ("PlatformL", "PlatformM", "PlatformS"):
        w, d = {"PlatformL": (3.0, 2.0), "PlatformM": (1.0, 1.0), "PlatformS": (0.5, 0.5)}[k]
        top = (p["y"] + 1) * S
        bx(par, 0, 0, top - 0.1, w, d, 0.08, "grating", 0.005)
        for (xx, yy, ww, dd) in ((0, -d / 2, w, 0.06), (0, d / 2, w, 0.06), (-w / 2, 0, 0.06, d), (w / 2, 0, 0.06, d)): bx(par, xx, yy, top - 0.14, ww, dd, 0.14, "navy", 0)
        for i in range(1, int(w / 0.5)): bx(par, -w / 2 + i * 0.5, 0, top - 0.13, 0.04, d - 0.05, 0.1, "navy", 0)
    elif k == "PlatformPillar":
        bx(par, 0, 0, max(0, y - 0.69), 0.14, 0.14, 1.38, "steel", 0.01)
    elif k in ("Safeguard", "SafeguardL"):   # 펜스: 얇은 틀 + 반투명 망
        Lf, Hf = 2.1, (1.5 if k == "Safeguard" else 2.5)
        for yy in (-Lf / 2, Lf / 2): bx(par, 0, yy, 0, 0.05, 0.05, Hf, "fence", 0)
        bx(par, 0, 0, Hf - 0.04, 0.04, Lf, 0.04, "fence", 0); bx(par, 0, 0, 0.1, 0.04, Lf, 0.04, "fence", 0)
        bx(par, 0, 0, 0.12, 0.01, Lf, Hf - 0.18, glass("mesh", "#C9DBF5", 0.07), 0)
    elif k in ("HandrailXL", "HandrailM", "CornerHandrail", "StairsHandrail"):
        Lh = {"HandrailXL": 2.9, "HandrailM": 1.0, "CornerHandrail": 1.0, "StairsHandrail": 2.0}[k]; base = y - 0.55
        bx(par, 0, 0, base + 0.95, 0.05, Lh, 0.05, "steel", 0); bx(par, 0, 0, base + 0.5, 0.03, Lh, 0.03, "steel", 0)
        for i in range(int(Lh / 1.0) + 1): bx(par, 0, -Lh / 2 + i * min(1.0, Lh), base, 0.05, 0.05, 1.0, "steel", 0)
    elif k == "Stairs":
        for i in range(10): bx(par, 0, -1.0 + i * 0.2, 0.15 * i + 0.1, 0.95, 0.22, 0.04, "grating", 0.005)
        for xx in (-0.5, 0.5):
            o = bx(par, xx, 0, 0.05, 0.06, 2.3, 0.18, "navy", 0); o.rotation_euler = (math.atan2(1.5, 2.0), 0, 0); o.location.z += 0.75
    elif k == "Column":
        Hc = max(0.25, (p["y"] * 2) * S); bx(par, 0, 0, 0, 0.14, 0.14, Hc, "steel", 0.01)
    elif k == "ElectricSwitchboard":
        bx(par, 0, 0.12, y - 0.4, 0.6, 0.25, 0.75, "cabinet", 0.03); bx(par, 0, 0.255, y - 0.25, 0.02, 0.02, 0.45, "steel", 0)
    elif k == "DigitalDisplay":
        bx(par, 0, 0.18, y - 0.12, 0.5, 0.06, 0.25, "screen", 0.01); bx(par, -0.05, 0.215, y - 0.03, 0.3, 0.005, 0.06, "glow", 0)
    elif k == "WarningLight":   # 경광등 — 꺼진 흰색(상태색은 대시보드가 겹쳐 표시)
        cy_(par, 0, 0, y - 0.4, 0.03, 0.4, "steel", verts=12)
        for i in range(3): cy_(par, 0, 0, y + i * 0.1, 0.06, 0.09, "lamp", verts=16)
    elif k in ("StartPushButton", "StopPushButton", "ResetPushButton", "EmergencyStopButton"):
        cy_(par, 0, 0.0, y, 0.04 if k != "EmergencyStopButton" else 0.06, 0.05, "navy", "Y", 16)
    elif k == "RetroreflectivePhotoelectricSensor" or k == "DiffusePhotoelectricSensor":
        bx(par, 0, 0, y - 0.05, 0.08, 0.1, 0.12, "cobalt", 0.01); bx(par, 0, 0, 0, 0.03, 0.03, max(0.05, y - 0.05), "steel", 0)
    elif k == "RetroreflectiveMirror":
        bx(par, 0, 0, y - 0.05, 0.1, 0.02, 0.1, "mirror", 0.005); bx(par, 0, 0, 0, 0.03, 0.03, max(0.05, y - 0.05), "steel", 0)
    elif k == "InductiveSensor":
        cy_(par, 0, 0, y - 0.04, 0.03, 0.12, "cobalt", "Y", 12)
    elif k == "RFIDReader":
        bx(par, 0, 0, 0, 0.05, 0.05, y + 0.05, "steel", 0); bx(par, 0, 0, y, 0.32, 0.08, 0.32, "cobalt", 0.02); bx(par, 0, 0.045, y + 0.08, 0.2, 0.01, 0.16, "glow", 0)
    elif k == "Remover":   # Factory I/O에서 보이지 않는 감지 영역 → 그리지 않음
        pass
    elif k in ("LightCurtainEmitter", "LightCurtainReceiver"):
        bx(par, 0, 0, 0, 0.08, 0.08, 1.6, "navy", 0.01)
    elif k == "MetalCorner":
        bx(par, 0, 0, y - 0.05, 0.12, 0.12, 0.03, "steel", 0)
    elif k == "Tank":
        cy_(par, 0, 0, 0, 1.2, 4.2, "deco", verts=40, bevel=0.05)
    elif k == "MachiningCenter":
        bx(par, 0, 0, 0, 2.4, 2.0, 2.3, "deco", 0.06); bx(par, 0, 1.01, 0.8, 1.2, 0.02, 0.9, glass("win", "#BFD3F0", 0.5), 0)
    return par

# ── 구역(겹칠 자리 · 확대 카메라용): Factory I/O 좌표(x, z) 사각형들 ──
ZONES = {"IN": [(290, 340, 178, 192)], "ASRS": [(243, 290, 120, 192)], "ISO": [(212, 226, 193, 210)],
         "INSP": [(175, 241, 145, 192)], "RT": [(118, 162, 112, 145)], "F2": [(86, 175, 66, 170)]}
NOZONE = ("Safeguard", "SafeguardL", "Column", "ElectricSwitchboard", "DigitalDisplay", "WarningLight", "StartPushButton", "StopPushButton",
          "ResetPushButton", "EmergencyStopButton", "LightCurtainEmitter", "LightCurtainReceiver", "HandrailXL", "HandrailM", "CornerHandrail",
          "StairsHandrail", "Stairs")
def zone_of(p):
    """부품 → 구역(실제 흐름 기준): 입고 · AS/RS · 격리 · 메인 검사 · 재검사(갈래) · 2층(합류 · 엘리베이터 · 2층 · 팔레타이저)"""
    x, z, k = p["x"], p["z"], p["prefab"]
    if k in NOZONE: return ""
    if z >= 196 and x < 205: return ""                       # 앞쪽 통로
    if x >= 290: return "IN"
    if x >= 243: return "ASRS"
    if 212 <= x <= 226 and z >= 193: return "ISO"
    if 175 <= x <= 242 and 145 <= z <= 192: return "INSP"
    if (118 <= x <= 162 and 110 <= z <= 145) or (k == "Turntable" and x == 156): return "RT"
    if x < 175 and z < 196: return "F2"
    return ""
def group_of(p, zn):
    """문제 표시 단위(설비 묶음) — 대시보드는 v_2b_line_now의 hl_* 표시로 고름"""
    x, z, k = p["x"], p["z"], p["prefab"]
    if zn == "IN": return "IN_RFID" if x >= 316 else "IN_LINE"
    if zn == "ASRS":
        if k == "StackerCrane": return "ASRS_CRANE_A" if x > 266 else "ASRS_CRANE_B"
        return "ASRS_RACK" if k == "Rack" else "ASRS_LOAD"
    if zn == "ISO": return "ISO_RAIL"
    if zn == "INSP": return "INSP_STATION" if 179 <= x <= 211 else "INSP_LINE"
    if zn == "RT": return "RT_STATION" if 126 <= x <= 146 and z <= 124 else "RT_LINE"
    if zn == "F2":
        if k == "Elevator" or x <= 100: return "F2_ELEV"
        if k == "Palletizer" or z < 100: return "F2_PAL"
        return "F2_SORT" if p["y"] >= 20 else "F2_LINE"
    return ""

# 바닥(옅은 판) + 구역 바닥(조금 더 진한 판)
ZONE[0] = ""
fl = bx(None, -(212) * S, -(151) * S, -0.08, 286 * S, 150 * S, 0.08, "floor", 0)
# 구역 바닥판이 겹치는 곳(재검사 ⊂ 2층)은 같은 높이면 렌더가 검게 깨짐 → 넓은 판을 아래, 좁은 판을 위로 조금씩 올림
ZRANK = {z: i for i, z in enumerate(sorted(ZONES, key=lambda k: -sum((r[1] - r[0]) * (r[3] - r[2]) for r in ZONES[k])))}
for zid, rs in ZONES.items():
    ZONE[0] = zid
    for (x0, x1, z0, z1) in rs:
        o = bx(None, -(x0 + x1) / 2 * S, -(z0 + z1) / 2 * S, -0.075 + 0.004 * ZRANK[zid], (x1 - x0) * S, (z1 - z0) * S, 0.08, glass("zf_" + zid, "#3B5596", 1.0), 0.03)
        o["zone"] = ""; o["zfloor"] = zid   # 바닥판: 겹칠 자리 계산(ZOBJ)에는 쓰고, 설비 윤곽 마스크에서는 뺌
for p in PARTS:
    if p["prefab"] == "Emitter": continue
    if not (72 <= p["x"] <= 352 and 78 <= p["z"] <= 224): continue   # 펜스 바깥 꾸밈(탱크 · 가공기 · 바깥 랙)은 라인 그림에서 뺌
    ZONE[0] = zone_of(p); GRP[0] = group_of(p, ZONE[0]); PY[0] = p["y"]; build(p)
ZONE[0] = ""; GRP[0] = ""; PY[0] = 0

# ── 빛 · 렌더 ──
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = lin("#DCE6FF"); bg.inputs[1].default_value = 0.45
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(48), math.radians(-20), math.radians(-30))); sun = bpy.context.active_object
sun.data.energy = 3.0; sun.data.angle = math.radians(16)
sc.render.engine = "CYCLES"
try:
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "ONEAPI"; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = "GPU"
except Exception as e: print("GPU 실패 → CPU", e)
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"

PERSP = os.environ.get("CAM", "persp") == "persp"   # 원근(Factory I/O 화면처럼 랙 · 크레인이 기울어 보임) / ortho
LENS = float(os.environ.get("LENS", "28"))
cam_d = bpy.data.cameras.new("cam"); cam_d.type = "PERSP" if PERSP else "ORTHO"; cam_d.lens = LENS; cam_d.clip_end = 500
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
fwd = Vector((-math.sin(AZ) * math.cos(EL), math.cos(AZ) * math.cos(EL), -math.sin(EL))).normalized()
def aim_box(pts, W, H, margin):
    if PERSP: return aim_persp(pts, W, H, margin)
    return aim_ortho(pts, W, H, margin)
def aim_persp(pts, W, H, margin):
    """원근 카메라: 방향은 고정, 모든 점이 화면 안(여백 margin)에 들 때까지 거리를 이분 탐색 + 가운데 맞춤"""
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    ctr = sum(pts, Vector()) / len(pts)
    cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
    lo, hi = 2.0, 300.0
    for _ in range(40):
        d = (lo + hi) / 2; cam.location = ctr - fwd * d; bpy.context.view_layer.update()
        for _k in range(3):   # 화면 가운데로 옮기기
            vs = [world_to_camera_view(sc, cam, v) for v in pts]
            cx = (min(v.x for v in vs) + max(v.x for v in vs)) / 2 - 0.5; cy = (min(v.y for v in vs) + max(v.y for v in vs)) / 2 - 0.5
            R = cam.matrix_world.to_3x3(); cam.location = cam.location + R @ Vector((cx * d * 0.9, cy * d * 0.9 * H / W, 0)); bpy.context.view_layer.update()
        vs = [world_to_camera_view(sc, cam, v) for v in pts]
        m = (margin - 1) / 2
        ok = all(-0.0 + m <= v.x <= 1.0 - m and m <= v.y <= 1.0 - m and v.z > 0 for v in vs)
        if ok: hi = d
        else: lo = d
    cam.location = ctr - fwd * hi; bpy.context.view_layer.update()
    for _k in range(4):
        vs = [world_to_camera_view(sc, cam, v) for v in pts]
        cx = (min(v.x for v in vs) + max(v.x for v in vs)) / 2 - 0.5; cy = (min(v.y for v in vs) + max(v.y for v in vs)) / 2 - 0.5
        R = cam.matrix_world.to_3x3(); cam.location = cam.location + R @ Vector((cx * hi * 0.9, cy * hi * 0.9 * H / W, 0)); bpy.context.view_layer.update()
def aim_ortho(pts, W, H, margin):
    ctr = sum(pts, Vector()) / len(pts)
    cam.location = ctr - fwd * 120; cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler(); bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted(); q = [inv @ v for v in pts]
    xs, ys = [v.x for v in q], [v.y for v in q]
    cam.location = cam.matrix_world @ Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 0))
    cam_d.ortho_scale = max(max(xs) - min(xs), (max(ys) - min(ys)) * W / H) * margin
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    bpy.context.view_layer.update()
def box_pts(x0, x1, z0, z1, h=4.5):
    return [Vector((-x * S, -z * S, hh)) for x in (x0, x1) for z in (z0, z1) for hh in (0, h)]
def px(x, z, h):
    v = world_to_camera_view(sc, cam, Vector((-x * S, -z * S, h)))
    return [round(v.x * sc.render.resolution_x, 1), round((1 - v.y) * sc.render.resolution_y, 1)]
ANCH = {"IN": {"conv": (314, 184, 0.6), "rfid": (321, 188, 0.7), "pack": (305, 184, 0.8), "next": (290, 184, 0.6)},
        "ASRS": {"ca": (276, 146, 4.5), "rack": (266, 150, 6.0), "cb": (256, 146, 4.5), "hot": (266, 163, 1.0)},
        "ISO": {"rail": (219, 198, 0.6), "tt": (219, 184, 0.6), "rem": (219, 204, 0.4)},
        "INSP": {"head": (186, 157, 0.9), "conv": (200, 153, 0.6), "tt": (156, 153, 0.6), "pack": (190, 153, 0.8)},
        "RT": {"head": (137, 122, 0.8), "stop": (133, 118, 0.5), "conv": (145, 118, 0.6), "out": (122, 130, 0.6)},
        "F2": {"elev": (93, 152, 4.0), "sort": (127, 150, 4.6), "pal": (129, 92, 2.6), "ng": (136, 144, 3.7)}}
LABEL = {"IN": (315, 184, 1.6), "ASRS": (266, 150, 6.4), "ISO": (219, 202, 1.2), "INSP": (200, 155, 1.6), "RT": (140, 125, 1.6), "F2": (120, 150, 5.0)}
PACKAT = {"IN": [(305 - i * 8, 184, 0.75) for i in range(4)], "INSP": [(188 - i * 8, 153, 0.75) for i in range(3)], "RT": [(140 - i * 8, 118, 0.75) for i in range(3)],
          "ISO": [(219, 196 + i * 5, 0.75) for i in range(3)], "F2": [(115 + i * 8, 153, 3.8) for i in range(4)],
          "RACK": [(266, (136 if s % 6 < 3 else 163) + (s % 3 - 1) * 9, 0.45 + 0.35 + (s // 6) * 0.8) for s in range(24)]}
def overlay():
    o = {"W": sc.render.resolution_x, "H": sc.render.resolution_y, "zones": {}, "label": {}, "anchor": {}, "packat": {}}
    for z, rs in ZONES.items(): o["zones"][z] = [[px(x0, z0, 0), px(x1, z0, 0), px(x1, z1, 0), px(x0, z1, 0)] for (x0, x1, z0, z1) in rs]
    for z, p in LABEL.items(): o["label"][z] = px(*p)
    for z, a in ANCH.items(): o["anchor"][z] = {k: px(*v) for k, v in a.items()}
    for z, ps in PACKAT.items(): o["packat"][z] = [px(*p) for p in ps]
    return o
RES = {}
jobs = [] if WHICH in ("zones3", "views") else ["L1"] if WHICH == "L1" else ["IMM"] if WHICH == "imm" else list(ZONES) if WHICH == "zones" else ["L1"] + list(ZONES)
for j in jobs:
    if j == "L1": aim_box(box_pts(74, 350, 80, 222, 5.0), 2576, 1144, 1.03)
    elif j == "IMM": aim_box(box_pts(74, 350, 80, 222, 5.0), 2560, 1440, float(os.environ.get("IMM_MARGIN", "1.10")))
    else:
        rs = ZONES[j]; x0 = min(r[0] for r in rs); x1 = max(r[1] for r in rs); z0 = min(r[2] for r in rs); z1 = max(r[3] for r in rs)
        aim_box(box_pts(x0, x1, z0, z1, 6.5 if j in ("ASRS", "F2") else 2.5), 1380, 1000, 1.12)
    sc.render.filepath = os.path.join(OUT, j + ".png"); bpy.ops.render.render(write_still=True)
    RES[j] = overlay(); print("렌더", j)
jp = os.path.join(OUT, "overlay.json"); old = json.load(open(jp, encoding="utf-8")) if os.path.exists(jp) else {}
old.update(RES); json.dump(old, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("겹칠 자리", jp)

# ── 설비 윤곽 마스크: 그 설비만 흰색, 나머지는 가리개(앞에 있으면 가림 · 안 그려짐) → 화면에 실제로 보이는 부분만 ──
if WHICH == "imm":
    hold = bpy.data.materials.new("hold"); hold.use_nodes = True; nt = hold.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new("ShaderNodeOutputMaterial"); h_ = nt.nodes.new("ShaderNodeHoldout"); nt.links.new(h_.outputs[0], o_.inputs[0])
    white = bpy.data.materials.new("white"); white.use_nodes = True; nt = white.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new("ShaderNodeOutputMaterial"); e_ = nt.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (1, 1, 1, 1); nt.links.new(e_.outputs[0], o_.inputs[0])
    meshes = [o for o in sc.objects if o.type == "MESH"]
    orig = {o.name: [s.material for s in o.material_slots] for o in meshes}
    hidden0 = {o.name: o.hide_render for o in meshes}
    keys = sorted({o.get("grp", "") for o in meshes} - {""}) + list(ZONES)
    sc.cycles.samples = 12; sc.cycles.use_denoising = False
    md = os.path.join(OUT, "masks"); os.makedirs(md, exist_ok=True)
    for key in keys:
        for o in meshes:
            mats = [s.material for s in o.material_slots]
            if any(m is not None and m.name.startswith("mesh") for m in mats) or o.name.startswith("Plane"):
                o.hide_render = True; continue   # 펜스 망 · 그림자 바닥은 마스크에서 뺌
            sel = o.get("grp") == key or o.get("zone") == key
            for s in o.material_slots: s.material = white if sel else hold
        sc.render.filepath = os.path.join(md, key + ".png"); bpy.ops.render.render(write_still=True); print("마스크", key)
    for o in meshes:
        for s, m in zip(o.material_slots, orig[o.name]): s.material = m
        o.hide_render = hidden0[o.name]

# ── 작업 zones3: 구역 확대 그림 + 그 구역 설비 묶음 마스크(구역 상세 화면용) ──
if WHICH == "zones3":
    hold = bpy.data.materials.new("hold3"); hold.use_nodes = True; nt = hold.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new("ShaderNodeOutputMaterial"); h_ = nt.nodes.new("ShaderNodeHoldout"); nt.links.new(h_.outputs[0], o_.inputs[0])
    white = bpy.data.materials.new("white3"); white.use_nodes = True; nt = white.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new("ShaderNodeOutputMaterial"); e_ = nt.nodes.new("ShaderNodeEmission"); e_.inputs[0].default_value = (1, 1, 1, 1); nt.links.new(e_.outputs[0], o_.inputs[0])
    meshes = [o for o in sc.objects if o.type == "MESH"]
    orig = {o.name: [s.material for s in o.material_slots] for o in meshes}; hidden0 = {o.name: o.hide_render for o in meshes}
    BOX = {"IN": (288, 342, 176, 196, 2.0), "ASRS": (240, 292, 116, 196, 7.2), "ISO": (204, 234, 176, 212, 1.6),
           "INSP": (150, 242, 140, 192, 2.4), "RT": (112, 164, 108, 160, 1.6), "F2": (84, 176, 64, 172, 6.0)}
    RES3 = {}
    ONLY = [s for s in os.environ.get("ONLY", "").split(",") if s]
    for zid, (x0, x1, z0, z1, hh) in BOX.items():
        if ONLY and zid not in ONLY: continue
        aim_box(box_pts(x0, x1, z0, z1, hh), 1600, 1000, 1.08)
        sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
        for o in meshes:
            for s, m in zip(o.material_slots, orig[o.name]): s.material = m
            o.hide_render = hidden0[o.name] or (zid == "RT" and o.get("py", 0) >= 10)   # 재검사 확대: 위를 가리는 2층(받침대 · 벨트 · 기둥 윗단) 숨김
        sc.render.filepath = os.path.join(OUT, "zone_" + zid + ".png"); bpy.ops.render.render(write_still=True)
        RES3[zid] = overlay(); print("구역 렌더", zid)
        groups = sorted({o.get("grp", "") for o in meshes if o.get("zone") == zid} - {""})
        sc.cycles.samples = 12; sc.cycles.use_denoising = False
        md = os.path.join(OUT, "zmasks_" + zid); os.makedirs(md, exist_ok=True)
        for key in groups + [zid]:
            for o in meshes:
                mats = [s.material for s in o.material_slots]
                if any(m is not None and m.name.startswith("mesh") for m in mats) or o.name.startswith("Plane"):
                    o.hide_render = True; continue
                sel = o.get("grp") == key or o.get("zone") == key
                for s in o.material_slots: s.material = white if sel else hold
            sc.render.filepath = os.path.join(md, key + ".png"); bpy.ops.render.render(write_still=True)
        print("구역 마스크", zid, groups)
    for o in meshes:
        for s, m in zip(o.material_slots, orig[o.name]): s.material = m
        o.hide_render = hidden0[o.name]
    jp3 = os.path.join(OUT, "overlay_zones.json")
    if ONLY and os.path.exists(jp3): RES3 = dict(json.load(open(jp3, encoding="utf-8")), **RES3)
    json.dump(RES3, open(jp3, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("겹칠 자리", jp3)

# ── 작업 views: 3D 모델 점검 — Factory I/O 사진과 같은 카메라(위치 · 기준점 · 화각)로 렌더 ──
if WHICH == "views":
    V = json.load(open(os.environ["VIEWS"], encoding="utf-8")); ONLYV = [s for s in os.environ.get("ONLY", "").split(",") if s]
    cam_d.type = "PERSP"; cam_d.sensor_fit = "VERTICAL"; cam_d.angle_y = math.radians(float(os.environ.get("FOVV", "60")))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, int(os.environ.get("VH", "1009")), 50
    sc.cycles.samples = SAMPLES
    for v in V:
        if ONLYV and v["name"] not in ONLYV: continue
        c = Vector((-v["cam"][0] * S, -v["cam"][2] * S, v["cam"][1] * S)); pv = Vector((-v["piv"][0] * S, -v["piv"][2] * S, v["piv"][1] * S))
        cam.location = c; cam.rotation_euler = (pv - c).to_track_quat("-Z", "Y").to_euler(); bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUT, v["name"] + ".png"); bpy.ops.render.render(write_still=True); print("시점", v["name"], flush=True)
