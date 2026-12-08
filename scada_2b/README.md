# 2B(후공정) SCADA 시안 — battery-db 붙이기 (11-30, 12-01 2A 방식에 맞춤 · 팀 합의 전)

공용 DB(battery-db)에 2B 라인을 붙이는 **시안**이다. 이 PC 안의 로컬 PostgreSQL · Grafana에서만 확인했고, 공용 DB · 팀 Grafana · battery-db 저장소에는 아무것도 쓰지 않았다. 올리기 전에 DB 담당 · 팀장과 합의할 것(아래 "정할 것").

**12-01:** battery-db에 06(수집기 상태 · 순번) · 08(event_log → 알람 · 셀 트리거)이 새로 들어와 2B를 2A 방식에 맞췄다 — 무엇을 왜 맞췄는지 · 미정 목록 · 검증 결과 · 올리는 순서는 **`DB_정렬_1201.md`**(팀 공유용).

## 들어 있는 것

| 파일 | 내용 |
|---|---|
| `schema/11_2b.sql` | 2B 테이블 5개(`post_criteria` · `post_pack` · `post_storage` · `post_test` · `post_result`) + 알람 안내표 `post_alarm_guide`, 스테이션 11개, `writer_2b` 권한. battery-db 01~08 다음에 실행(06 · 08 없으면 멈춤). 예전 이름 08_2b.sql |
| `schema/12_2b_views.sql` | 지표 뷰 10개(`v_2b_run_kpi` · `v_2b_test` · `v_2b_rack` · `v_2b_ng_cause` · `v_2b_pack_timeline` · `v_2b_cell_trace` · `v_2b_pack_leadtime` · `v_2b_flow` · `v_2b_flow_nodes` · `v_2b_flow_edges`) + 수신 상태 `v_2b_feed`(06 `v_collector_status`) + 다음 판 메인 화면용 6개. 예전 이름 09_2b_views.sql |
| `tools/make_fake_2b.py` → `test/fake_2b_runs.sql` | 화면 개발용 데이터(`purpose = 'fake'`). 우리 실제 PLC 시험 5회(v9e · hmi1 · demo1130 · mount3 · spin1, 52팩)의 계측 엔진 DB + 중계 기록에서 옮김 |
| `test/fake_2b_cleanup.sql` | 2B 가짜 운전만 지움(2A · 팩 라인 데이터는 그대로) |
| `test/screen_states*.sql` | 다음 판 메인 화면 시험(메인 검사 응답 없음 · 비상정지 · 수신 끊김). `_feed_ok`(수신 '방금' — 찍기 직전에) · `_feed_lost`(100초 전으로) · `_cleanup` |
| `grafana/build_dashboards.py` → `grafana/dashboards/2b/*.json` | 대시보드 4장 (아래) |
| `grafana/provisioning/` · `grafana.ini` · `Start-Grafana-2B.ps1` | 2A와 같은 데이터 소스 이름 · UID `battery-db`, 포트 3301 |
| `screens/` | 시안 화면 캡처 |
| `adapter/` | **사건 일지 + 번역기**(라인 기록 → 우리 말 일지 → 설정 파일대로 바꿔 보냄). 설명은 `adapter/README.md` |
| `outbox/outbox_2b.db` | 사건 일지 파일(일지 기록기가 적고 번역기가 읽음) |

## 대시보드 (Grafana 폴더 'Cellect 2B SCADA', 위쪽 메뉴로 이동 · 운전 선택이 이어짐)

| 화면 | 내용 |
|---|---|
| 01 메인 · 운전 총괄 | 운전 · 데이터 종류 · 2B 수신 상태 · 열린 알람 · 라인 상태 / 투입 · GOOD · NG · 격리 · 수율 · 재검 회복 / 판정 도넛 · 랙 24칸 지도 · NG 원인 · 보관 시간 · 시간당 처리 / 알람 이력 · 운전 비교(운전 번호를 누르면 이동) |
| 02 품질 · 추적 | ΔV · IR · 온도를 NG 기준 대비 %로(4S · 6S 같은 눈금, PASS · RETEST · NG 띠) / 검사 원본 / 팩 단계 추적 / 셀까지 거슬러 올라가기(A14 연결 후) |
| 03 보관 · 격리 | 보관 팩 · 평균 · 최장 보관 시간 · 최고 보관 온도 · 격리 수 · 발열 → 수거 확인 시간 / 팩별 보관 온도(41 °C 선) · 보관 시간 / 랙 칸 사용 기록 · 발열 격리 이력 / 보관 온도 분포(전체 운전) |
| 04 흐름 · 리드타임 | 평균 · 최장 리드타임 · 입고 간격 · 재검사로 늘어난 시간 / 공정 흐름도(지나간 팩 수) / 운전 진행 누계(경과 분) / 팩별 리드타임 구성(입고 → 보관 → 출고 → 검사 → 출하) |

## 공용 DB 규칙 · 무료 한도에 맞춘 것

- **한 테이블 = 한 팀:** 2B는 `post_*`만 쓴다. 팩 라인(`pack` · `pack_slot` · `pack_inspection`)은 읽기만. 공통 표(`sim_run` · `event_log` · `equipment_state`)에는 `line/source = '2B'` 행 추가, `alarm`은 2A와 같이 08 트리거가 `event_log`를 보고 만듦(12-01) → 07의 수신 상태 · 열린 알람 · 알림 신호가 2B도 그대로 동작
- **수집기 상태 · 빠진 사건(12-01, 2A와 같음):** 06 `collector_health` 30초마다 1행 · `event_log.seq` 운전 안 순번 → `v_collector_status` · `v_event_gaps`가 2B도 보여 줌
- **사건만:** 입고 · 보관 · 검사 · 분류 · 출하 때 1행씩. PLC 주기값 없음. 팩 1개 ≈ 10~12행(16팩 운전 ≈ 200행)
- **서버 부담:** 지표는 뷰에서 계산하고 패널은 SELECT 몇 줄. 데이터 소스 동시 연결 **2개**(`grafana` 계정 5개는 2A · 2B가 같이 씀), 메인 30초 갱신, 품질 · 추적은 수동
- **쓰기(나중 수집기):** 터널 너머 1행씩은 초당 약 22행 → 팩 단위로 묶어 API로, 끊기면 모아서 다시(같은 `event_id`)

## 정할 것 (DB 담당 · 팀장)

**12-01 2A에 맞춘 것(팀 확인 필요):** 파일 번호 09 · 10 · 알람은 08 트리거로 · 수신 상태는 06 `collector_health` · `event_log.seq` 순번 · IR `ir_uohm`(µΩ 정수, 10.07 mΩ = 10070 — 팩 판정이 0.01 mΩ에서 갈려 mΩ 정수로는 안 됨) · 2B 팩 ID `P<run 4자리>-<PLC 번호 6자리>`(2A 셀 ID 모양, 상자 ID `B…`와 안 겹침).

**미정(그대로 미정):**

1. 2B가 쓸 범위 = 이 시안의 `post_*` + 공통 표 2B 행으로 할지 (battery-db 문서 "2B가 DB에 쓸 것: 미정")
2. **생산 공정 팩과의 연결(안건 A14):** `post_pack.src_pack_id` 칸만 있고 NULL — 생산 공정 `pack_id` 형식이 정해지면 채움. 이어지면 `v_2b_cell_trace`로 셀 · 2A 검사값까지 추적됨(지금은 비어 있는 것이 정상)
3. 쓰는 길: API(`write:2b`, 지금 API는 2A · 팩만 받음) 또는 DB 직접(지금 시안)
4. 온도 단위(0.1 °C 정수 `temp_x10`)를 공용 규칙에 넣을지
5. 올리는 곳: battery-db `schema/` + `grafana/2b/` (문서 §3 · §4 제안대로)

## 다른 PC에서 받아서 띄우기 (12-08)

가짜 운전 5회(52팩)로 대시보드 5장과 트윈 3판을 보는 데까지. 라인(Factory I/O · GX Simulator2 · MX OPC)은 없어도 됨.

**준비물:** Python 3.12 · PostgreSQL 16(Windows zip의 `pgsql\bin`) · Grafana 13.x(Windows zip) · battery-db 저장소(intel7-team2/battery-db, `schema/01~10`). 이 저장소(digital-twin-b)와 battery-db를 같은 폴더 아래에 받으면 battery-db 위치를 따로 안 줘도 됨.

```powershell
# 1) DB: 새 폴더에 PostgreSQL을 127.0.0.1:5434로 띄우고 battery-db 표 → 2B 표 · 뷰 → 가짜 운전까지 넣음(6초쯤, 여러 번 해도 됨)
powershell -ExecutionPolicy Bypass -File scada_2b\tools\Setup-LocalDB-2B.ps1 -PgBin C:\work\pgsql\bin -BatteryDb C:\work\battery-db -DataDir C:\work\pgdata_2b
# 2) Grafana: 처음 한 번 Business Text 플러그인을 받아 설치(트윈 3판이 씀) → http://127.0.0.1:3301/d/cellect-2b-main
powershell -ExecutionPolicy Bypass -File scada_2b\grafana\Start-Grafana-2B.ps1 -GrafanaHome C:\work\grafana-13.3.1
#    점검만: 위 줄 끝에 -CheckOnly (Grafana · 플러그인 · 대시보드 폴더만 보고 띄우지 않음)
```

- PC를 다시 켠 뒤 DB만 다시 띄울 때: `C:\work\pgsql\bin\pg_ctl.exe -D C:\work\pgdata_2b -o "-p 5434 -c listen_addresses=127.0.0.1" -l C:\work\pgdata_2b\pg.log start`
- 위치를 매번 안 주려면 환경 변수: `PG_BIN`(PostgreSQL bin) · `BATTERY_DB_REPO` · `GRAFANA_HOME`
- 인터넷이 막힌 PC: 플러그인 폴더 `marcusolsson-dynamictext-panel`을 다른 PC에서 받아 `scada_2b\grafana\.local\plugins\` 안에 넣음
- **번역기 · 사건 일지(`adapter/`):** psql은 설정 파일 경로 → 없으면 환경 변수 `SCADA2B_PSQL` → PATH의 psql 순서로 찾음. 운전 기록 폴더는 `SCADA2B_RUN_DIR`(기본 D:\seojung\fio_shots). 실시간으로 받으려면 라인이 도는 PC에서(`adapter/run_live.sh`)
- **원격 조작 서버(`control/`):** 라인이 도는 PC에서만 의미가 있음(MX OPC로 PLC에 씀). 계정은 `py -3.12 scada_2b/control/make_operator.py <ID> operator|engineer` (PIN은 물어서 받고 해시만 저장, 계정 파일은 저장소 밖 `~/.scada_2b/operators.json`)
- 가짜 운전을 다시 만드는 `tools/make_fake_2b.py`는 이 PC의 시험 기록(D:\seojung\fio_shots)을 읽으므로 다른 PC에서는 쓰지 않음 — `test/fake_2b_runs.sql`이 결과물

## 로컬에서 다시 띄우기 (이 PC)

```powershell
# PostgreSQL (D:\seojung\tools\pg16, 데이터 D:\seojung\tools\pgdata, 포트 5434 — 팀 터널 5433과 겹치지 않게)
D:\seojung\tools\pg16\pgsql\bin\pg_ctl.exe -D D:\seojung\tools\pgdata -o "-p 5434 -c listen_addresses=127.0.0.1" -l D:\seojung\tools\pg.log start
# Grafana → http://127.0.0.1:3301/d/cellect-2b-main
powershell -ExecutionPolicy Bypass -File D:\seojung\digital-twin-b\scada_2b\grafana\Start-Grafana-2B.ps1
```

DB를 처음부터 만들 때: battery-db `schema/01~10`(06 · 08 꼭) → `schema/11_2b.sql` → `schema/12_2b_views.sql`.
  - 12-07: 공용 서버처럼 표 주인은 `battery`(08 트리거 함수가 battery 권한으로 sim_run을 읽음 — postgres 주인이면 writer_2b 전송이 'permission denied for table sim_run'으로 막힘). battery-db 최신(ff3bcfe, 08 12/1 판: 알람 확인을 같은 entity 먼저)으로 새 DB를 만들어 지난 실시간 운전 13회 모두 같음 확인.

데이터를 다시 만들 때: `py -3.12 tools/make_fake_2b.py` → `psql -p 5434 -U postgres -d battery -f test/fake_2b_cleanup.sql -f test/fake_2b_runs.sql`

## 근사한 값 (가짜 데이터)

시험 기록에 없는 것만 근사했다: 랙 칸(4S 1~3열 · 6S 4~6열 빈칸 순서), 출고 시각(첫 검사 30초 전 · 격리는 격리 기록 20초 전), 설비 상태(운전 시작~끝 busy), HMI로 직접 수거한 운전(hmi1 · demo1130)의 수거 시각(운전 끝으로). 팩 · 계측값 · 판정 · 입고 · 분류 시각은 원본 그대로.
