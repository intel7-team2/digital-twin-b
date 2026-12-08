"""운전이 끝난 뒤(중계 HOLD 중) 비상정지를 한 번 눌렀다 떼고 알람 확인까지(12-01, 보고서 HMI 알람 화면용).
중계(opc_outside)는 입력이 바뀔 때만 쓰므로 여기서 쓴 X1500 · X1503 값이 유지됨. 사용: py -3.12 estop_once.py [누르는 초]"""
import sys, time, os
hold = float(sys.argv[1]) if len(sys.argv) > 1 else 6
sys.argv = [sys.argv[0], "1", "1"]
src = open(__file__.replace("estop_once.py", "opc_outside.py"), encoding="utf-8").read()
exec(src.split("L = Link(")[0])
L = Link(device="CSIM", source=P.OPC_DS_CACHE)
print("전", L.read_many(["X1500", "M1500", "M1950", "D1900", "D1901", "D1902"]), flush=True)
L.write("X1500", 0); print("비상정지 누름 X1500=0", flush=True); time.sleep(hold)
print("누른 중", L.read_many(["X1500", "M1500", "M1950"]), flush=True)
L.write("X1500", 1); print("비상정지 뗌 X1500=1", flush=True); time.sleep(3)
L.write("X1503", 1); time.sleep(0.8); L.write("X1503", 0); print("리셋 짧게(알람 확인) X1503", flush=True); time.sleep(2)
print("후", L.read_many(["X1500", "M1500", "M1950", "D1900", "D1901", "D1902"]), flush=True)
