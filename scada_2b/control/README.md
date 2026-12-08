# 2B 원격 조작(SCADA 조작층) — 12-07

Grafana 대시보드는 지금까지 **감시 · 이력**만 했습니다. 이 폴더는 **조작(Control)** 을 더해 SCADA 구성(수집 · 감시 · 조작 · 기록)을 갖춥니다.

```
Grafana 05 원격 조작 화면 ──(로그인 · 명령)──▶ cmd_server.py (127.0.0.1:8792) ──MX OPC──▶ GX Simulator2(PLC) ──▶ Factory I/O
        ▲                                                │
        └──────── 공유 DB(PostgreSQL) event_log ◀───────┘  (hmi.command · alarm.acked 기록)
```

## 래더를 고치지 않은 이유와 쓰는 비트

HMI(WinGP)와 자동 실행 스크립트(`test_results/B_v6_d23/opc_outside.py`)가 이미 쓰고 시험을 통과한 비트만 씁니다. 최종 라인(V7_plc_3 + B_v7m)은 그대로입니다.

| 명령 | 비트 | 래더 쪽 | 권한 | 조건(인터록) |
|---|---|---|---|---|
| 운전 시작 | M1950 SET | 조작반 시작과 같은 결과 | 운전원 | 정지 상태 · 비상정지 풀림(X1500) · 정지 버튼 풀림(X1502) · M1500 아님 · 초기화 중 아님 |
| 운전 정지 | M1950 RST | 정지 버튼과 같음 | 운전원 | 운전 중 |
| 알람 리셋 | M1960 | W04가 끔, 알람 M1951~M1958 해제 | 운전원 | 없음 |
| 격리 팩 수거 완료 | M1963 | V04가 끔, 레일 끝 팔레트 치움 | 운전원 | 없음 |
| 랙 LOCK 해제 | M1961 | W06이 끔 | 관리자 | 정지 중 |
| 카운터 리셋 | M1920 | W05가 끔 | 관리자 | 정지 중 |

비상정지는 조작반(실물 안전 회로) 몫이라 원격 명령에 넣지 않았습니다.

## 지키는 것

- **현장/원격 모드**: 서버는 현장 모드로 켜집니다. 로그인한 사람이 원격으로 바꿔야 명령이 들어갑니다.
- **로그인 · 권한**: 계정 파일은 저장소 밖 `~/.scada_2b/operators.json`(환경 변수 `SCADA2B_OPERATORS`, PIN은 해시만). 예시는 `operators.example.json`. 계정 만들기 · 바꾸기: `py -3.12 scada_2b/control/make_operator.py <ID> operator|engineer [--name 이름]`(PIN은 물어서 받음, `--list` · `--delete <ID>`). 5번 틀리면 1분 막힘. 조작(POST)이 30분 없으면 로그아웃(화면을 열어 두기만 해서는 연장 안 됨), 로그인한 사람이 없으면 자동으로 현장 모드.
- **명령마다**: PLC 값을 장치에서 바로 읽어 조건 확인 → 쓰기 → 래더가 처리했는지 다시 읽어 확인(시작 · 정지는 1초 유지까지).
- **화면**: 두 번 눌러야 실행(3초 안). 막힌 버튼에는 이유(현장 모드 · 운전 중 · 관리자 권한 등)를 적음.
- **기록**: 로그인 · 모드 · 명령(거부 포함) · 알람 확인을 SQLite `scada_commands.db`(먼저)와 공유 DB `event_log`(`hmi.command` · `alarm.acked`)에 남김. 알람 확인은 누른 알람을 만든 사건의 entity_id(팩 · 셀)를 같이 보내고, battery-db 08(12/1 판 이상 필요)이 같은 entity 알람을 골라 `acked_at/acked_by`로 옮김. 같은 entity의 더 새 알람이 있으면 그것부터.
- **받는 곳**: 127.0.0.1만, 요청 출처는 Grafana(3301)만(CORS).

## 시험

`py -3.12 scada_2b/control/test_cmd_server.py [--plc] [--db]` — 시험 계정 · 서버(8793)를 스스로 만들어 거부 · 권한 · 출처 · 세션 · 포트 · (--plc 정지 쓰기) · (--db 알람 확인 순서 · DB 꺼짐) 35가지.

## 실행

```
py -3.12 scada_2b/control/cmd_server.py            # 기본 포트 8792(8765는 dtwin_hub)
py -3.12 scada_2b/grafana/build_control_bt.py       # 화면 JSON → dashboards/2b/cellect-2b-control.json
```
화면: `http://127.0.0.1:3301/d/cellect-2b-control?kiosk`

## 다음 단계(실물 PLC로 갈 때)

- 원격/현장 선택을 PLC 입력(조작반 선택 스위치)으로: 지금은 서버 안 상태. 실물에서는 래더가 원격 명령 비트를 '원격'일 때만 받게.
- 시작 · 정지 원격 명령 비트를 따로(M19xx) 두고 래더에서 조작반 시작 · 정지와 OR: 지금은 M1950을 직접 씀(자동 실행 스크립트와 같은 방식).
- Grafana 로그인(팀 계정)과 서버 로그인을 하나로.
