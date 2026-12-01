# 2B 사건 일지 + 번역기 (11-30, 12-01 2A 방식에 맞춤 · 팀 합의 전 · 로컬에서만)

> **12-01 바뀐 것(2A에 맞춤, 팀 확인 필요 — 자세히는 `../DB_정렬_1201.md`)**: 팩 ID `P<run 4자리>-<PLC 번호 6자리>` · IR µΩ 정수(`ir_uohm`) ·
> 알람은 `event_log`의 `alarm.raised` · `alarm.acked` · `alarm.cleared`만 넣고 battery-db `08_event_projection.sql` 트리거가 `alarm` 행을 만듦 ·
> 수신 상태는 06 `collector_health`에 30초마다 1행 · `event_log.seq` = 운전 안 순번(06 `v_event_gaps`로 빠진 사건이 보임) · 보낼 곳에 06 · 08이 없으면 번역기가 시작하지 않음.
> 스키마 파일 번호도 09 · 10으로(battery-db에 06 · 08이 생김). 기본 실행 씬 · 래더는 지금 메인(보강판) V7_plc_3 · B_v7m.

공용 DB(battery-db) 규칙이 아직 안 정해졌고 앞으로 바뀔 수 있어서, **라인과 공용 DB 사이를 두 단계로 나눴다.**

```
라인(래더 · 중계 · 계측 엔진) ── 그대로, 고치지 않음
   │ 이미 남기는 기록: serve_<이름>.db · serve_<이름>.log · <이름>.log
   │ (+ run_live.sh가 중계의 기존 옵션 WATCHX로 M1963 · M1960 · X1503 · X1500 변화를 더 남기게 함)
   ▼
① 사건 일지 기록기 journal.py ── 기록을 읽기만 해서 '우리 말'로 일지에 적음(이 PC 안, 빠르고 끊길 일 없음)
   │ outbox/outbox_2b.db
   ▼
② 번역기 translate.py + 설정 파일 config_*.toml ── 뒤에서 따로, 공용 DB 말로 바꿔 묶어 보냄
   │ 한 번 접속해서 계속 씀 · 보낼 곳 문제면 기다렸다 다시 · 형식 문제인 사건만 '실패'로 빼고 계속
   ▼
보낼 곳: 지금 = 로컬 PostgreSQL 5434(battery) · 실패 시험 = battery_test → 합의 뒤 = 공용 DB(설정 파일의 [dest]만 바꿈)
```

| 바뀌는 것 | 고치는 곳 | 라인 · 일지 |
|---|---|---|
| 보낼 곳(로컬 → 공용 DB, DB 직접 ↔ API) | `config_*.toml` `[dest]` (API면 번역기에 보낼 곳 한 종류 추가) | 그대로 |
| 팩 번호 규칙(안건 A14) | `[ids] pack` | 그대로 |
| IR 단위(µΩ ↔ 0.01 mΩ ↔ mΩ) | `[units] ir` · `ir_column` | 그대로 |
| 스테이션 · 사건 이름(알람 4종은 08 트리거 이름 그대로) | `[stations]` · `[station_names]` · `[event_types]` | 그대로 |
| PLC 알람 코드 · 우선순위 · 설비 상태 말 | `[plc_alarms]` · `[alarm]` · `[line_states]` | 그대로 |
| 시간대 · 운전 목적 말 | `[units] source_offset` · `[purpose]` | 그대로 |

고친 뒤에는 **`check.py`로 몇 초 만에 확인**한다(지난 실제 PLC 시험 8회를 다시 보내 팩마다 값 · 시각 · 알람 · 설비 상태가 원본과 같은지). 라인은 안 건드렸으니 실제 PLC 회귀 시험을 다시 할 필요가 없다.

## 파일

| 파일 | 하는 일 |
|---|---|
| `journal.py` | ① 사건 일지 기록기. `--follow`면 운전 중 1초마다 따라 적고, 중계 기록에 '결과:'가 나오면 끝(`--attach`: 진행 중 운전에 다시 붙기) |
| `translate.py` | ② 번역기. `--follow` · `--until-end` · `--status` · `--show N`(보내지 않고 바뀐 모양만 보기) · `--resend` · `--retry-failed` |
| `config_local.toml` | 지금 쓰는 설정(로컬 battery). `set_role = "writer_2b"` — 공용 DB 쓰기 계정 권한으로만 넣어 봄 |
| `config_test.toml` | 시험 DB(battery_test) — check.py · 실패 시험이 마음대로 쓰고 지워도 되는 곳 |
| `config_shared.example.toml` | 공용 DB용 예시. 접속 정보는 환경 변수 `BATTERY_DB_DSN`, 비밀번호는 pgpass.conf(파일에 안 씀), `allow_test_writes = false` |
| `check.py` | 회귀 확인. 시험 기록을 넣는 것은 `allow_test_writes = true`인 곳에만(운영 DB 쓰기 시험 금지) |
| `test_adapter.py` | 단위 시험 21개(`py -3.12 -m unittest test_adapter`) — 11-30 점검 · 12-01 2A 맞춤에서 나온 규칙을 시험으로 남김 |
| `run_live.sh` | 실제 PLC 운전 + 일지 + 번역기를 같이(라인 스크립트 `run_real.sh`는 그대로 부름). 기본 씬 V7_plc_3 · 래더 이름 B_v7m(12-01 메인) — GX에 B_v7m.gxw를 열어 둘 것 |
| `outbox.py` | 일지 파일 형식(두 프로그램이 같이 씀) |

## 사건 일지(우리 말, 고정)

| 사건 | 어디서 | 메모 |
|---|---|---|
| `run.start` · `run.end` | 중계 기록 시작 · '결과:' | 운전 키 = `<이름>@<첫 C 인계 시각>`(계측 엔진 DB 내용 — 복사해도 같은 키) |
| `line.state` | 중계 `M1950` · `알람 M1500` | 운전 · 정지 · 비상정지 |
| `plc.alarm` · `plc.alarm_off` | 중계 `알람 M1951~M1958` · `M1500` | 중계는 켜질 때만 남김 → 해제 = 알람 확인 M1960 · 조작반 리셋 X1503(래더 알람), X1500 복귀(비상정지, 없으면 다시 시작). 끝까지 없으면 운전 끝 |
| `heat.alarm` · `heat.alarm_off` | 계측 엔진 발열 기록 · 격리 수거(M1963) | 12-01 추가. 보관 중 발열 알람 켜짐(랙 보관 때) · 꺼짐(격리 팩 수거, 기록이 없으면 운전 끝). 예전엔 번역기가 alarm 표를 직접 고쳤음 |
| `pack.handoff` · `pack.stored` · `pack.measured` · `pack.result` | 계측 엔진 DB | 랙 칸은 계측 엔진 기록의 실제 값 |
| `pack.retrieved` | 근사 | 라인이 출고 순간을 남기지 않음 → 첫 검사 30초 전 · 격리 판정 20초 전. DB에 `retrieved_est = true`, 화면에 '(근사)' |
| `pack.out` | 카운터 D1900 · D1901 / 격리는 `알람 M1963`(없으면 시험 도구 PRESS 줄) | 카운터가 오를 때 **그 시각까지 판정이 난** 같은 결과의 팩 중 가장 먼저 판정된 팩에 짝지음. 시작값은 세지 않음. RFID 판독 실패가 있던 운전은 '틀릴 수 있음' 표시 |
| `line.count_extra` | 카운터 | PLC가 셌는데 짝지을 팩이 없음(RFID 판독 실패 상자 등) |
| `batch.end` · `rfid.fail` | 계측 엔진 DB | |

시각은 한국 시각, 값 단위도 계측 엔진 그대로(IR 0.01 mΩ). 사건 번호 = uuid5(2B 이름공간, `<운전 키>/<대상>`).

## 보낼 때 지키는 것

- **한 번만 들어감:** 사건마다 `event_log`에 같은 사건 번호를 먼저 넣고(`ON CONFLICT DO NOTHING`), 처음 들어간 사건일 때만 `post_*` · 설비 상태를 고친다(알람은 08 트리거가 `event_log` 행을 보고 만듦). 끊겼다 다시 보내도, `--resend`로 처음부터 다시 보내도 건수가 그대로.
- **조용히 사라지지 않음:** 기존 행을 고치는 사건(랙 출고 · 출하 · 알람 해제)은 고칠 행이 없으면 오류(P0002)로 '실패'에 둔다. 앞 사건을 고쳐 `--retry-failed`하면 순서대로 같이 들어간다. 08 트리거가 알람을 옮기지 못하면(`event_projection.error`) 그 사건도 오류(P0003)로 '실패'에 둔다.
- **오류 구분(SQLSTATE):** 연결 08 · 교착 40 · 자원 53 · 잠금 55 · 중단/시간 초과 57 · 시스템 58 · 내부 XX · 읽기 전용 25006 · 권한 42501 = 보낼 곳 문제 → 기다렸다 다시(실패로 빼지 않음). 그 밖 = 형식 문제 → 그 사건만 '실패'.
- **판정 기준:** 검사 시각에 유효했던 기준(`valid_from <= measured_at`). 초기 기준은 11-27부터 유효.
- **설비 상태:** 지난 운전을 나중에 넣을 때 지금 열린 상태를 닫지 않음(닫힌 구간으로만 넣음).
- **운전 안 순번(12-01):** `event_log.seq` = 일지 순서대로 1부터(해제는 acked · cleared 2칸). 일지는 뒤에만 붙으므로 다시 보내도 같은 번호 → 실패로 빠진 사건이 있으면 06 `v_event_gaps`에 빈칸으로 보임.
- **수신 상태(12-01):** 2A 수집기와 같은 06 `collector_health`에 30초마다 1행(2A도 같은 방식, 90초 넘게 없으면 끊김) → `v_2b_feed`가 '운전 중 · 수신 정상 / 라인 쉼 / 수신 끊김 / 일지 기록기 멈춤 / 밀림 · 실패 / 꺼짐'을 구분. 예전 `post_collector`(행 하나 덮어쓰기)는 없앰.
- **공용 규칙:** 연결은 한 번 열어 계속 씀 · 직접 SQL이면 `api_client` 비움 · 비밀번호는 명령줄에 넣지 않음(PGPASSWORD로만) · writer_2b 권한은 post_*에 넣기 + '끝'을 채우는 열(retrieved_at · retrieved_est · out_station · out_at)만 고치기 · alarm 표에는 쓰기 권한 없음(트리거가 씀).

## 사용

```bash
cd D:/seojung/digital-twin-b/scada_2b/adapter
# 실제 PLC 운전과 같이(Git Bash)
LIMIT=1000 KEEPUNTIL=Y1929 PRESS="M1963@D1902=1:8" bash run_live.sh jr3 1,1L,1,H,1,1
# 끝난 운전을 나중에 옮기기(씬 · 래더는 그 운전에 실제로 쓴 것 — 11-28 v9e는 옛 판 V7_plc_2 · B_v7)
py -3.12 journal.py v9e --scene V7_plc_2 --ladder "B_v7 (v3 297회로)"
py -3.12 translate.py config_local.toml
# 설정 · 코드를 고친 뒤 확인
py -3.12 -m unittest test_adapter
py -3.12 check.py config_local.toml
```

## 11-30 확인한 것

- 1차(저녁): 지난 시험 5회 개수 비교 · `--resend` 중복 없음 · 실제 PLC `jr1` + 운전 중 DB 2분 끔(라인 그대로, 켜자 밀린 9건).
- 점검(밤, 독립 검토 포함)에서 나온 것을 고친 뒤:
  - 단위 시험 14개 통과.
  - 지난 실제 PLC 시험 7회(v9e · demo1(비상정지) · hmi1 · demo1130 · mount3 · spin1 · jr1, 64팩, 사건 437건)를 writer_2b 권한으로 넣음 → 팩마다 값 · 시각 · 알람 · 설비 상태 508개 항목이 원본과 모두 같음, 시안 운전과 개수도 같음.
  - battery_test에서 실패 시험: 랙 보관 스테이션 오타 → 랙 보관 6건(FK) + 랙 출고 6건('고칠 행 없음')만 실패, 나머지 29건 정상 → 설정 고쳐 `--retry-failed` → 12건 들어감, 발열 알람도 수거 시각으로 닫힘, 50개 항목 같음.
  - 권한 없는 계정(reader)으로 보내기 → 42501을 보낼 곳 문제로 처리, 실패로 빠진 사건 0 · 밀린 사건 41.
  - 실제 PLC `jr2`(V7_plc_2 + B_v7, 6팩, 비상정지 1회, `run_live.sh`): 라인 GOOD 4 · NG 1 · 격리 1 · 가장 긴 주기 0.44 s, 사건 46건 실패 0.
    비상정지 알람 ESTOP 발생 → X1500 복귀 시각(WATCHX)에 해제, 라인 상태 busy → stopped → busy, HMI 격리 수거(M1963)를 중계가 직접 잡아 발열 알람 확인 · 격리 팩 출하 시각 들어감,
    '살아 있음' 행 없이 수신 상태 '운전 중 · 수신 정상' → 끝난 뒤 '라인 쉼 · 수집기 정상'. 끝난 뒤 일지를 통째로 다시 적어도 빠진 사건 0.
  - 마지막 전체 비교: 지난 실제 PLC 시험 8회(jr2 포함) 548개 항목 모두 같음. Grafana 읽기 계정으로 v_2b_feed 질의 확인(처음엔 뷰 권한 빠져 있어 09에 GRANT 추가).

## 12-01 확인한 것(2A 방식에 맞춘 뒤, 로컬)

- 단위 시험 21개 통과.
- 로컬 battery: 2B 부분만 지우고 새 09 · 10 + battery-db 06 · 08 적용 → 가짜 5회 · 지난 실제 PLC 시험 8회(일지를 새로 적음, 사건 501건 → event_log 514행) · 화면 시험 3개 다시 넣음.
  `check.py` 8회 590개 항목 모두 같음(순번 빈틈 · 겹침 0, `v_event_gaps` 0, `v_projection_errors` 0, 알람 사건은 모두 alarm으로 옮겨짐).
- 08 트리거가 만든 알람 13행이 어젯밤(번역기가 직접 쓴) 알람과 칸마다 같음(코드 · 위치 · 심각도 · 발생 · 확인 · 확인한 것 · 해제). message만 '<위치> · <내용>' 꼴로 바뀜.
- battery_test: 크레인 A 스테이션 오타 → 해당 사건 158건만 실패 · 343건 정상 → 고쳐 `--retry-failed` → 8회 모두 같음. `--resend` 501건 → 행 수 그대로(중복 0).
  트리거가 알람을 못 옮기게(권한 회수) → 알람 2건 P0003 · 해제 2건 P0002로 '실패', 그동안 `v_event_gaps`에 빈칸 4 → 되돌려 다시 보내기 → 빈칸 0 · 같음. 06 · 08 없는 DB에는 번역기가 시작하지 않음.
- 계속 모드: collector_health 30초마다 1행, `v_collector_status` 2B 끊김 아님. 2A 공용 뷰(`v_alarm_active` · `v_feed_freshness`)에도 2B가 나옴.
- Grafana(로컬 3301): 2B 대시보드 5장 패널 SQL 전부 오류 0, 다음 판 초안 화면 시험 3상태(메인 검사 · 비상정지 · 수신 끊김) 전과 같음(`../screens/다음판_시험3상태_1201.jpg`).
- 실제 PLC로는 아직 안 돌림(새 번역기 · 일지로 run_live.sh 한 번 필요).

## 아직 아닌 것

- 공용 DB에는 아무것도 보내지 않았다(합의 전). API로 보내기로 정하면 번역기에 `kind = "api"` 보낼 곳을 추가해야 한다(지금 공용 API `/events`는 2B를 받지 않고 event_log만 채움).
- 랙 출고 시각은 근사. 분류 순간의 PACK ID도 라인이 남기지 않아 출하 짝짓기는 카운터 순서(RFID 판독 실패가 있으면 틀릴 수 있음). 둘 다 근본적으로는 라인 기록 추가가 필요 → 라인 변경이라 실제 PLC 회귀 시험 필요.
- 11-28 hmi1 · 11-30 demo1130은 사람이 누른 HMI 수거가 기록에 없어(그때는 WATCHX 없음) 격리 팩 출하 시각이 비어 있다. 앞으로의 운전은 run_live.sh가 M1963을 남긴다.
- 크레인 · 검사기 · 분류 로봇별 설비 상태는 아직 없음(라인 전체 운전 · 정지 · 비상정지만).
