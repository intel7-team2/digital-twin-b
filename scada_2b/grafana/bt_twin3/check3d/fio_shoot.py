# -*- coding: utf-8 -*-
"""Factory I/O를 시점별 씬 사본으로 열어 화면을 찍는다(원본 V7_plc_3.factoryio는 읽기만).
사용: py -3.12 fio_shoot.py [시점 이름 ...]   (없으면 views.json 전부)  → check3d/fio/<이름>.jpg
씬 사본: scene/tmp_cam3d.factoryio (매번 덮어씀 · 커밋 금지 대상)"""
import ctypes, json, os, re, socket, struct, subprocess, sys, time
ctypes.windll.user32.SetProcessDPIAware()
from PIL import ImageGrab
H = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))   # 저장소 맨 위
sys.path.insert(0, os.path.join(R, "line"))   # fio_scene (final: line/)
import fio_scene as F
EXE = r"C:\Program Files (x86)\Real Games\Factory IO\Factory IO.exe"
SRC = os.path.join(R, "scene", "V7_plc_3.factoryio")
DST = os.path.join(R, "scene", "tmp_cam3d.factoryio")
OUT = os.path.join(H, "fio"); os.makedirs(OUT, exist_ok=True)
base = F.load(SRC)
V = json.load(open(os.path.join(H, "views.json"), encoding="utf-8"))
want = set(sys.argv[1:])


def modbus_ok():
    try:
        s = socket.create_connection(("127.0.0.1", 502), 1); s.settimeout(1)
        s.sendall(struct.pack(">HHHBBHH", 1, 0, 6, 1, 2, 0, 1)); ok = len(s.recv(20)) >= 9; s.close(); return ok
    except Exception:
        return False


for v in V:
    if want and v["name"] not in want: continue
    K = float(os.environ.get("K", "0.125"))   # 카메라 좌표 = 씬 좌표 × 0.125 m(위에서 내려다본 시험 사진의 턴테이블 위치로 확인)
    cx, cy, cz = [c * K for c in v["cam"]]; px, py, pz = [c * K for c in v["piv"]]
    t2, n = re.subn(r'(<CameraPosition Name="Current" Type="OrbitCamera">\s*<Data>\s*)<CameraPosition X="[^"]*" Y="[^"]*" Z="[^"]*" />(\s*)<PivotPosition X="[^"]*" Y="[^"]*" Z="[^"]*" />',
                    lambda m: f'{m.group(1)}<CameraPosition X="{cx:.3f}" Y="{cy:.3f}" Z="{cz:.3f}" />{m.group(2)}<PivotPosition X="{px:.3f}" Y="{py:.3f}" Z="{pz:.3f}" />', base, count=1)
    assert n == 1
    F.save(DST, t2, SRC)
    subprocess.run(["taskkill", "/IM", "Factory IO.exe", "/F"], capture_output=True); time.sleep(3)
    subprocess.Popen([EXE, "load:" + DST.replace("\\", "/")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t0 = time.time()
    while time.time() - t0 < 60 and not modbus_ok(): time.sleep(1)
    time.sleep(6)   # 그림자 · 화면이 다 그려질 때까지
    ImageGrab.grab().convert("RGB").save(os.path.join(OUT, v["name"] + ".jpg"), quality=88)
    print(v["name"], "찍음", round(time.time() - t0, 1), "s", flush=True)
print("끝")
