# 내린 대시보드(12-06)

Grafana 목록에서 내린 이전 판입니다. `provisioning`이 읽는 `dashboards/2b` 밖에 두어 올라가지 않습니다.

| 파일 | 무엇 | 대신 쓰는 것 |
|---|---|---|
| cellect-2b-main-bt.json | 관제(Business Text) | 트윈 3판(cellect-2b-twin3) — 랙 24칸 · 판정 기준 점그림을 구역 상세로 옮김 |
| cellect-2b-main-next.json | 관제 시안(Canvas) | 트윈 3판 |
| cellect-2b-twin.json · cellect-2b-twin2.json | 트윈 1 · 2판 시제품 | 트윈 3판 |

플러그인 없이 도는 기본 패널판(cellect-2b-main · quality · storage · flow)은 `dashboards/2b`에 그대로 둡니다(팀 Grafana에 Business Text를 못 깔 때 대비).
| cellect-2b-control.json | 원격 조작(따로 만든 첫 판, 12-07) | 트윈 3판 '조작' 탭(`?var-view=ctl`) — 같은 프로그램 안에서 |
