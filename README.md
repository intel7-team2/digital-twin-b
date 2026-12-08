# 디지털 트윈 2B · 배터리 팩 후공정 가상 라인 (최종판)

디지털 트윈 4조(B조) · 2026.11.17 ~ 12.08

18650 셀 4S · 6S 배터리 팩의 후공정을 가상 라인으로 만들었습니다. 후공정은 보관(에이징), 종합 검사(ΔV · IR · 온도), 분류 · 출하입니다.
Factory I/O 3D 라인을 GX Simulator2(MELSEC-Q) 래더로 움직이고, Python 계측 엔진이 판정합니다.
현장 화면은 WinGP HMI 4화면, 기록과 화면은 SCADA(PostgreSQL + Grafana 트윈 대시보드)입니다.

> 이 `final` 브랜치는 **12-08 발표 기준 최종판만** 정리한 것입니다. 개발 중 옛 버전(V6 씬, 래더 v1 · v2, 옛 MX OPC, 옛 발표 시안 · 보고서, 2D/3D 시뮬레이터, 환경 시험 사진)은 `main` 브랜치 기록에 그대로 있습니다.

## 제출 자료 (`제출자료/`)

| 파일 | 내용 |
|---|---|
| `디지털 트윈 2B 발표_최종판_1208.html` | 발표 23장. 브라우저로 열면 인터넷 없이 재생(→ · Space 다음, ← 이전, F 전체 화면, N 발표자 메모) |
| `디지털 트윈 2B 결과보고서.hwpx` | 결과보고서(12-07 최종) |
| `디지털 트윈 2B 계획서.hwp` | 계획서 |
| `시연영상_V3.mp4` · `시연영상_V3_자막.srt` | 시연 영상 V3(약 7분, 1080p) · 자막 |

## 최종 구성

| 항목 | 최종판 | 위치 |
|---|---|---|
| 3D 라인(Factory I/O) | 씬 `V7_plc_3`(6구역 · 라인 ↔ PLC 신호 158개, 12-01 보강판) | `scene/V7_plc_3.factoryio` |
| PLC 래더 | v3 · 297회로 · 2,920스텝 · 프로그램 10개(GX Works2, Q03UDE 시뮬레이션) | 원본 `plc/v3/` · GX 프로젝트 `plc/gx/B_v7.gxw` |
| PC ↔ PLC 통로 | MX OPC Server 프로젝트 v7g(태그 634개, 장치 이름 CSIM) | `plc/mxopc/MXOPC_B_v7g.mdb` |
| HMI | WinGP(GP-Pro EX) 4화면: 01 운전 현황, 02 검사, 03 AS/RS·격리, 04 알람·통신 | `hmi/HMI_v2_1123.prx` |
| 계측 엔진 | RFID로 받은 PACK ID로 ΔV · IR · 온도(가상값)를 만들어 판정 · 기록 | `engine/measurement_engine.py` |
| 실행 · 중계 | Factory I/O ↔ MX OPC 중계, 시험 전 점검, PLC 초기화, 한 회차 실행 | `line/` |
| SCADA | 사건 일지 · 번역기 → PostgreSQL → Grafana 대시보드 5장 + 트윈 3판, 원격 조작 서버 | `scada_2b/` |

## 폴더

```
제출자료/   발표 · 보고서 · 계획서 · 시연 영상
docs/       시연 절차 · 결정 기록(확인필요_및_논의사항.md) · 시연 영상 로드맵
scene/      최종 씬 V7_plc_3 · tools/(씬을 여는 open_scene.sh, 씬을 만들던 스크립트, pyModbusTCP 대체 모듈)
plc/        v3/(래더 명령어 목록 · IL · 스텝 표 · I/O 할당표 560번지 · 만드는 스크립트) · gx/(GX 프로젝트 · 불러오기 CSV)
            mxopc/(MX OPC 프로젝트) · ladder_design_v6.md(처음 설계서) · mnemonic_to_gxw_csv.py(명령어 목록 → GX CSV)
hmi/        WinGP 프로젝트 · 작화 결과 · design/(화면 설계 그림) · hmi_mc_relay.py(WinGP ↔ PLC 중계) · 부품표
engine/     계측 엔진
line/       run_real.sh(한 회차) · opc_outside.py(중계) · real_preflight.py(점검) · opc_reset.py(초기화)
            softplc.py(소프트 PLC, 래더 논리 확인) · plc_link.py · fio_scene.py · mxopc_db.py
scada_2b/   SCADA · 트윈 대시보드(자세한 것은 scada_2b/README.md)
video/      시연 영상을 만든 스크립트
```

## 돌리는 순서 (라인이 깔린 Windows PC)

필요한 것: Factory I/O · GX Works2(GX Simulator2) · MX OPC Server · WinGP(GP-Pro EX) · Python 3.12 · Git Bash

1. GX Works2로 `plc/gx/B_v7.gxw`를 열고 시뮬레이션 시작(PLC 쓰기)
2. MX OPC Server 실행 프로젝트를 `plc/mxopc/MXOPC_B_v7g.mdb`로(관리자 권한, 서비스 다시 시작)
3. HMI 중계: `py -3.12 hmi/hmi_mc_relay.py --backend opc --opc-device CSIM --opc-source cache` → WinGP로 `hmi/HMI_v2_1123.prx` 실행
4. 한 회차: Git Bash에서 `bash line/run_real.sh <이름>`
   - 순서: 점검 → PLC 초기화 → 씬 새로 열기 → 계측 엔진 → 중계
   - 기록은 환경 변수 `OUT`(기본 `D:/seojung/fio_shots`)에 남습니다.
   - 비상정지 계획, 팩 계획, 연속 운전 같은 옵션은 `line/run_real.sh` 머리 설명에 있습니다.
5. SCADA 화면: `scada_2b/README.md`
   - 라인이 없는 PC에서 가짜 운전 데이터로 화면만 볼 때: `scada_2b/tools/Setup-LocalDB-2B.ps1` → `scada_2b/grafana/Start-Grafana-2B.ps1`

시험 전 점검만 따로: `py -3.12 line/real_preflight.py --scene V7_plc_3.factoryio`

이 점검은 읽기만 합니다. MX OPC 프로젝트, 태그, 씬 번지 겹침, GX, Factory I/O, HMI 중계를 확인합니다.

## main에서 옮긴 위치 (12-08)

| main | final |
|---|---|
| `test_results/B_v6_d23/`(run_real.sh · opc_outside.py 등 실행 도구) | `line/` |
| `plc_link.py` · `computer_use/fio_scene.py` · `mxopc_db.py` · `fio_io_map_v6.csv` | `line/` |
| `measurement_engine.py` | `engine/` |
| `hmi_mc_relay.py` · `hmi_counter_monitor.py` · `test_results/HMI_v2_1123.prx` | `hmi/` |
| `factoryio_test/V7_plc_3.factoryio` · `test_results/a28_1123/` | `scene/` · `scene/tools/` |
| `test_results/B_v7/B_v7.gxw` · `V3_*.csv` · `test_results/MXOPC_B_v7g.mdb` | `plc/gx/` · `plc/gx/csv/` · `plc/mxopc/` |
| `디지털 트윈 4조/`(발표 최종판 · 보고서 · 계획서 · 영상) | `제출자료/` |
| `시연_절차.md` · `확인필요_및_논의사항.md` · `시연_영상_로드맵.md` | `docs/` |

옮기면서 스크립트 안의 고정 경로(`D:\seojung\digital-twin-b\...`)를 저장소 기준 상대 경로로 바꿨습니다. `docs/`와 각 폴더의 예전 기록 글에 나오는 경로는 그때 기준입니다.

## 이 판에 넣지 않은 것

- V2(TT4 모서리 · 2층 한 칸 · 물탱크 살수): 발표 뒤 따로 정리합니다. 씬 V7_plc_4~6, MX OPC v7h~, 래더 tt4가 이에 해당합니다.
- 생산 공정(로봇 프로젝트) 공유 DB와의 실제 연결(안건 A14): 시안까지만 했습니다. 설명은 `scada_2b/DB_정렬_1201.md`에 있습니다.
