# -*- coding: utf-8 -*-
"""로컬 확인 페이지(또는 Grafana 주소)를 1920×1080으로 찍는다.
사용: py -3.12 shot.py <출력 폴더> <이름=주소뒤쪽> ...   예) shot.py D:\\out L1= L2_INSP=?var-zone=INSP
주소 뒤쪽이 http로 시작하면 그 주소를 그대로 씀(Grafana)."""
import os, shutil, subprocess, sys, tempfile, uuid
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
H = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[1]
base = "file:///" + os.path.join(H, "_harness_run" + os.environ.get("RUN", "43") + ".html").replace("\\", "/")
for a in sys.argv[2:]:
    name, q = a.split("=", 1)
    url = q if q.startswith("http") else base + q
    prof = os.path.join(tempfile.gettempdir(), "edge_shot_" + uuid.uuid4().hex[:8])
    r = subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--window-size=1920,1080",
                        "--virtual-time-budget=" + os.environ.get("VTB", "4000"), "--user-data-dir=" + prof,
                        "--screenshot=" + os.path.join(out, name + ".png"), url], capture_output=True, text=True, encoding="utf-8", errors="replace")
    shutil.rmtree(prof, ignore_errors=True)   # 임시 프로필을 남기지 않음(쌓이면 C 드라이브가 참)
    print(name, "OK" if "bytes written" in (r.stdout + r.stderr) else "실패 " + (r.stderr[-300:] if r.stderr else ""))
