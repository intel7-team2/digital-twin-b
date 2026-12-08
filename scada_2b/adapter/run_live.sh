# 실제 PLC 운전 한 번 + 사건 일지 기록기 + 번역기를 같이 띄운다.
# 라인 스크립트(test_results/B_v6_d23/run_real.sh)는 고치지 않고 그대로 부른다 — 일지 · 번역기는 라인 기록을 읽기만 함.
#
# 사용(Git Bash): bash run_live.sh <이름> [팩 계획] [설정 파일]
#   예) LIMIT=1000 KEEPUNTIL=Y1929 PRESS="M1963@D1902=1:8" bash run_live.sh jr2 1,1L,1,H,1,1
#   환경 변수: run_real.sh 것은 그대로 넘어감(SCENE · LIMIT · KEEPUNTIL · PRESS · HOLD · MODE · ESTOP ...)
#             LADDER(일지에 남길 래더 이름) · PURPOSE(시험 · 시연) · NOTE
# 중계가 더 기록하는 번지(WATCHX, 라인 코드 변경 없음 — 중계의 기존 옵션):
#   M1963 HMI 격리 수거(사람이 누른 것도) · M1960 HMI 알람 확인 · X1503 조작반 리셋 · X1500 비상정지 버튼
# 기록: <OUT>/<이름>_journal.txt(일지) · <이름>_translate.txt(번역기) — 라인 기록은 run_real.sh와 같음
set -u
N=${1:?이름}; PLAN=${2:-1,1L,1,H,1,1}; CFG=${3:-config_local.toml}
HERE=$(cd "$(dirname "$0")" && pwd)
RR="$(cd "$(dirname "$0")/../.." && pwd)/line/run_real.sh"   # final: 실행 스크립트는 line/
export OUT=${OUT:-D:/seojung/fio_shots}
# 기본 = 지금 메인(12-01 보강판): 씬 V7_plc_3 + 래더 B_v7m(NG 놓기 854). GX Simulator2에는 B_v7m.gxw를 열어 시뮬레이션을 켜 둘 것
# (옛 판으로 돌리려면 SCENE=V7_plc_2.factoryio LADDER="B_v7 (v3 297회로)" + GX에 B_v7.gxw)
export SCENE=${SCENE:-V7_plc_3.factoryio}
export PYTHONIOENCODING=utf-8
export WATCHX="M1963,M1960,X1503,X1500${WATCHX:+,$WATCHX}"
LADDER=${LADDER:-B_v7m (NG 놓기 854)}
JARGS=(--folder "$OUT" --scene "${SCENE%.factoryio}" --ladder "$LADDER" --purpose "${PURPOSE:-시험}" --note "${NOTE:-}")

stop_helpers() {   # 남은 일지 기록기 · 번역기 정리(py.exe가 띄운 python.exe까지)
  powershell -NoProfile -Command "Get-CimInstance Win32_Process | ?{ \$_.Name -match '^(py|python)\.exe$' -and \$_.CommandLine -match '(journal|translate)\.py' -and \$_.CommandLine -match '(\s|\")$N(\s|\"|$)|--until-end $N' } | %{ Stop-Process -Id \$_.ProcessId -Force -ErrorAction SilentlyContinue }"
}
trap 'echo "중단 — 일지 기록기 · 번역기 정리"; stop_helpers; exit 130' INT TERM

# 1. 일지 기록기 · 번역기 먼저(중계 기록이 새로 생기면 따라 적기 시작, 운전이 끝나고 다 보내면 스스로 끝)
py -3.12 -u "$HERE/journal.py" "$N" --follow "${JARGS[@]}" > "$OUT/${N}_journal.txt" 2>&1 &
J=$!
py -3.12 -u "$HERE/translate.py" "$HERE/$CFG" --follow --until-end "$N" > "$OUT/${N}_translate.txt" 2>&1 &
T=$!
echo "일지 기록기 · 번역기 시작 → $OUT/${N}_journal.txt · ${N}_translate.txt (중계 추가 기록 WATCHX=$WATCHX)"

# 2. 라인(그대로)
bash "$RR" "$N" "${ESTOP:-}" "$PLAN"
RC=$?
echo "라인 끝(코드 $RC) — 일지 · 번역기 마무리 기다림"

# 3. 일지 · 번역기가 스스로 끝날 때까지 최대 2분, 그래도 남아 있으면 정리
for i in $(seq 1 120); do
  kill -0 $J 2>/dev/null || kill -0 $T 2>/dev/null || break
  sleep 1
done
stop_helpers
# 4. 마무리: 일지를 한 번 더 통째로 적고(기록기가 중간에 멈췄어도 빠진 사건 · 운전 끝을 채움 — 같은 사건 번호라 중복 없음) 밀린 것 보냄
py -3.12 "$HERE/journal.py" "$N" "${JARGS[@]}" | tee -a "$OUT/${N}_journal.txt"
py -3.12 "$HERE/translate.py" "$HERE/$CFG" | tee -a "$OUT/${N}_translate.txt"
tail -2 "$OUT/${N}_journal.txt"
py -3.12 "$HERE/translate.py" "$HERE/$CFG" --status | grep -E "운전 키|^  $N@|실패"
exit $RC
