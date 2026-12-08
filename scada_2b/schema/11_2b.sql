-- 2B(후공정 디지털 트윈 · digital-twin-b) 테이블 · 스테이션 · 권한 — 시안 (11-30 처음, 12-01 2A 방식에 맞춤 · 팀 합의 전)
-- battery-db의 01~08 다음에 실행(06_collector.sql · 08_event_projection.sql 필요). 여러 번 실행해도 된다 (IF NOT EXISTS · ON CONFLICT).
--   psql -d battery -f 11_2b.sql      (권한 부분은 관리자 계정으로)
--   12-07 파일 번호: battery-db에 09_pack_binding · 10_2a_lane_box(2A)가 생겨서 2B는 11 · 12.
--   (이전) 12-01 파일 번호: battery-db에 06(수집기) · 08(이벤트 → 테이블)이 생겨서 2B는 09 · 10 (예전 08_2b · 09_2b_views)
--
-- 기준 (battery-db docs/architecture-proposal.md §4 "새 라인 붙이기")
--   * 2B는 이 파일의 post_* 테이블만 쓴다. 팩 라인(pack, pack_slot, pack_inspection) · 2A 테이블은 읽기만.
--   * 공통 테이블(sim_run, event_log, equipment_state)에는 line/source = '2B' 행을 추가한다.
--     → 07_scada_views.sql의 v_feed_freshness · v_alarm_active · v_alert_signals가 2B도 그대로 보여 준다.
--   * 알람은 2A와 같은 길(12-01): event_log에 alarm.raised · alarm.acked · alarm.cleared만 넣고,
--     alarm 행은 08_event_projection.sql 트리거가 만든다(2B 번역기는 alarm 표에 직접 쓰지 않음).
--   * 수집기 상태는 2A와 같은 표(12-01): 06의 collector_health에 30초마다 1행 → v_collector_status (예전 post_collector는 없앰).
--   * event_log.seq = 운전 안 순번(1부터 빈틈 없이) → 06의 v_event_gaps가 2B 빠진 사건도 보여 준다.
--   * 이력은 지우지 않는다. 상태 변화는 행 추가 (예외: 보관 끝 시각 · 출하 시각처럼 '끝'을 채우는 열).
--   * DB에는 사건만 쓴다 (보관 · 검사 · 분류). PLC 주기값은 쌓지 않는다.
--
-- 12-01 2A에 맞춘 것 (팀 확인 필요)
--   [ID]   2B 팩 ID = 'P<run 4자리>-<PLC 팩 번호 6자리>' (예 P0020-000103). 2A 셀 ID 'R<run 4자리>-<PLC 번호 6자리>'와 같은 모양,
--          2A 상자 ID 제안 'B<run>-<등급><3자리>'와 겹치지 않게 (예전 'B<run>-<4자리>'는 상자 ID와 헷갈림).
--   [단위] IR = ir_uohm (µΩ 정수, 10.07 mΩ = 10070). 2A의 ir_mohm · ocv_mv처럼 '정수 + 이름에 단위'.
--          공용 규칙(mΩ 정수)보다 작은 단위인 이유: 팩 판정이 10.00 / 10.07 mΩ처럼 0.01 mΩ에서 갈림. 온도는 0.1 °C 정수(temp_x10).
-- 미정 (정할 것)
--   [A14]  생산 공정 팩과의 연결: src_pack_id는 생산 공정 pack_id 형식이 정해질 때까지 NULL.
--   2B 쓰기 범위(문서상 '미정') · API(write:2b)로 쓸지 직접 SQL로 쓸지 · 온도 단위(temp_x10) 공용 규칙 추가 여부.

-- 06 · 08이 먼저 있어야 함
DO $$
BEGIN
    IF to_regclass('public.collector_health') IS NULL OR to_regclass('public.event_projection') IS NULL THEN
        RAISE EXCEPTION '11_2b.sql: battery-db 06_collector.sql · 08_event_projection.sql을 먼저 적용하세요';
    END IF;
END $$;

BEGIN;

-- ── 판정 기준 (팩 종류별). 바뀔 때마다 새 행. 검사 1건에는 '검사 시각에 유효했던' 기준을 붙인다
--    (valid_from <= measured_at 중 최신 — 보낼 때 최신이 아님. 기준을 바꾼 뒤 지난 검사를 다시 보내도 옛 기준이 붙음) ──
CREATE TABLE IF NOT EXISTS post_criteria (
    id              integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pack_type       smallint NOT NULL CHECK (pack_type IN (4, 6)),   -- 4S / 6S
    dv_warn_mv      integer  NOT NULL,     -- 이하 PASS, 넘으면 RETEST
    dv_ng_mv        integer  NOT NULL,     -- 넘으면 NG
    ir_warn_uohm    integer  NOT NULL,     -- µΩ (10000 = 10.00 mΩ)
    ir_ng_uohm      integer  NOT NULL,
    temp_ng_x10     smallint NOT NULL,     -- 검사 온도 NG (0.1 °C)
    storage_hot_x10 smallint NOT NULL,     -- 보관 중 발열 → 격리 (0.1 °C)
    retest_limit    smallint NOT NULL DEFAULT 1,
    valid_from      timestamptz NOT NULL DEFAULT now(),
    changed_by      text,
    source          text
);

-- ── 2B 입고(RFID①)된 팩 1개 = 1행 ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS post_pack (
    pack_id        text PRIMARY KEY,                     -- 'P<run 4자리>-<PLC 팩 번호 6자리>' (2A 셀 ID와 같은 모양, 운전 안에서만 유일한 PLC 번호를 run으로 구분)
    run_id         integer REFERENCES sim_run,
    plc_no         integer,                              -- PLC · RFID의 팩 번호 (예: 105)
    src_pack_id    text REFERENCES pack,                 -- [A14 미정] 생산 공정 팩. 생산 공정 pack_id 형식이 정해질 때까지 NULL
    pack_type      smallint NOT NULL CHECK (pack_type IN (4, 6)),
    handoff_mv     integer,                              -- 인계받은 팩 전압
    registered_at  timestamptz NOT NULL                  -- RFID① 등록
);
CREATE INDEX IF NOT EXISTS post_pack_run_idx ON post_pack (run_id, registered_at);

-- ── AS/RS 보관 1회 = 1행 (끝나면 retrieved_at) ─────────────────────────────────
CREATE TABLE IF NOT EXISTS post_storage (
    id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pack_id           text NOT NULL REFERENCES post_pack,
    rack_slot         smallint NOT NULL CHECK (rack_slot BETWEEN 1 AND 24),   -- 6열 × 4단, (단-1)*6 + 열
    stored_at         timestamptz NOT NULL,              -- 크레인 A 입고
    retrieved_at      timestamptz,                       -- 크레인 B 출고 (격리 인출 포함)
    storage_temp_x10  smallint,                          -- 보관 온도 (계측 엔진)
    hot               boolean NOT NULL DEFAULT false,    -- 발열 → 우선 인출 · 격리
    retrieved_est     boolean NOT NULL DEFAULT false,    -- true = 출고 시각이 근사(라인이 출고 순간을 남기지 않음: 첫 검사 30초 전 · 격리 판정 20초 전)
    CHECK (retrieved_at IS NULL OR retrieved_at >= stored_at)
);
CREATE INDEX IF NOT EXISTS post_storage_pack_idx ON post_storage (pack_id);
CREATE INDEX IF NOT EXISTS post_storage_slot_idx ON post_storage (rack_slot, stored_at);

-- ── 종합 검사 1회 = 1행 (재검사는 attempt 2, station 2B-RT) ───────────────────
CREATE TABLE IF NOT EXISTS post_test (
    id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pack_id       text NOT NULL REFERENCES post_pack,
    station_code  text NOT NULL REFERENCES station,
    attempt       smallint NOT NULL DEFAULT 1,
    dv_mv         integer,                               -- 자기방전 ΔV
    ir_uohm       integer,                               -- AC-IR, µΩ (10070 = 10.07 mΩ)
    temp_x10      smallint,                              -- 0.1 °C
    verdict       smallint NOT NULL CHECK (verdict BETWEEN 1 AND 5),  -- 1 PASS 2 RETEST 3 NG-DV 4 NG-IR 5 NG-TEMP
    criteria_id   integer REFERENCES post_criteria,
    measured_at   timestamptz NOT NULL,
    UNIQUE (pack_id, attempt)
);
CREATE INDEX IF NOT EXISTS post_test_time_idx ON post_test (measured_at);

-- ── 최종 분류 1팩 1행 (출하 · 배출되면 out_at) ────────────────────────────────
CREATE TABLE IF NOT EXISTS post_result (
    pack_id      text PRIMARY KEY REFERENCES post_pack,
    result       text NOT NULL CHECK (result IN ('GOOD', 'NG', 'ISO')),   -- ISO = 보관 중 발열 격리
    ng_cause     text CHECK (ng_cause IN ('DV', 'IR', 'TEMP', 'HEAT')),   -- HEAT = 보관 발열
    decided_at   timestamptz NOT NULL,
    out_station  text REFERENCES station,                -- 2B-PAL(GOOD) · 2B-NG · 2B-ISO
    out_at       timestamptz                              -- 2층 분류 · 격리 수거 시각
);

-- ── 알람 안내 (12-01 다음 판 메인 화면 상태 띠: 무엇이 · 할 일). 코드마다 1행 — 문구는 여기만 고치면 화면이 바뀐다 ──
CREATE TABLE IF NOT EXISTS post_alarm_guide (
    code   text PRIMARY KEY,     -- alarm.code (공통 표) · FEED_LOST(수신 끊김)는 화면 전용
    title  text NOT NULL,        -- 무엇이 (상태 띠 큰 글자)
    step1  text, step2 text, step3 text,   -- 할 일 (최대 3단계)
    note   text                  -- 결과 안내 (번호 없이 작게)
);
INSERT INTO post_alarm_guide (code, title, step1, step2, step3, note) VALUES
    ('ESTOP',          '비상정지',            '비상정지 해제',            '리셋 (알람 확인)',           '운전 시작', NULL),
    ('ENGINE_TIMEOUT', '계측 응답 없음',      '계측 엔진(serve) 확인',    'HMI 알람 확인',              NULL,        '응답이 오면 검사가 자동으로 이어짐'),
    ('BOX_JAM',        '박스 벨트 상자 걸림', '걸린 상자 빼기',           'HMI 알람 확인',              NULL,        NULL),
    ('RFID_ERR',       'RFID 판독 실패',      '태그 · 리더 확인',         'HMI 알람 확인 (다시 읽기)',  NULL,        '못 읽은 팩은 NG로 빠짐'),
    ('BOX_SIZE',       '박스 크기 불일치',    '상자 크기 · 인계 정보 확인','HMI 알람 확인',             NULL,        NULL),
    ('HEAT_ISO',       '보관 중 발열',        '격리 레일에서 팩 수거',    'HMI 「격리 팩 수거 완료」',  NULL,        '크레인 B가 그 팩을 먼저 꺼냄'),
    ('FEED_LOST',      '수신 끊김',           '일지 기록기 · 번역기 확인','DB 연결(터널) 확인',         NULL,        '라인은 계속 돌고 있을 수 있음 — 아래 값은 마지막 수신 기준')
ON CONFLICT (code) DO NOTHING;

-- ── 스테이션 (Factory I/O V7 배치 기준) ───────────────────────────────────────
INSERT INTO station (station_code, line, name, kind, lane, sort_order) VALUES
    ('2B-IN',    '2B', '입고 · RFID①',          'infeed',   NULL, 210),
    ('2B-ASA',   '2B', 'AS/RS 크레인 A (입고)',  'storage',  1,    220),
    ('2B-ASB',   '2B', 'AS/RS 크레인 B (출고)',  'storage',  2,    225),
    ('2B-ISO',   '2B', '발열 격리 레일',         'remover',  NULL, 230),
    ('2B-INSP',  '2B', '메인 검사 · RFID②',      'tester',   NULL, 240),
    ('2B-RT',    '2B', '재검사 · RFID③',         'retest',   NULL, 250),
    ('2B-E1',    '2B', '엘리베이터 E1',          'elevator', NULL, 260),
    ('2B-SORT',  '2B', '2층 분류 (직교 로봇)',   'sorter',   NULL, 270),
    ('2B-PAL',   '2B', '팔레타이저 (GOOD 출하)', 'packer',   NULL, 280),
    ('2B-NG',    '2B', 'NG 벨트',                'remover',  NULL, 285),
    ('2B-LINE',  '2B', '2B 라인 전체',           'line',     NULL, 299)
ON CONFLICT (station_code) DO NOTHING;

-- ── 판정 기준 초기값 (measurement_engine.py limits() · HOT_T와 같음, IR은 µΩ) ─────────────
-- valid_from = 11-27(6S IR 여유 A16을 정한 날). 그 전 시험은 이 기준 밖이라 기준 없이(NULL) 들어감
INSERT INTO post_criteria (pack_type, dv_warn_mv, dv_ng_mv, ir_warn_uohm, ir_ng_uohm, temp_ng_x10, storage_hot_x10, source, valid_from)
SELECT * FROM (VALUES
    (4::smallint, 320, 600, 10000, 12800, 380::smallint, 410::smallint, 'measurement_engine.py 11-28', '2026-11-27 00:00+09'::timestamptz),
    (6::smallint, 480, 900, 16500, 21120, 380::smallint, 410::smallint, 'measurement_engine.py 11-28 (6S IR 연결부 여유 10%)', '2026-11-27 00:00+09'::timestamptz)
) v
WHERE NOT EXISTS (SELECT 1 FROM post_criteria);

COMMIT;

-- ── 권한 (관리자가 실행. 04_roles.sql과 같은 방식) ─────────────────────────────
BEGIN;
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'writer_2b') THEN CREATE ROLE writer_2b LOGIN; END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'reader')    THEN CREATE ROLE reader    LOGIN; END IF;
END $$;
GRANT USAGE ON SCHEMA public TO writer_2b;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO writer_2b;     -- 06 · 08의 collector_health · v_collector_status · v_event_gaps · v_projection_errors 포함
GRANT SELECT ON post_criteria, post_pack, post_storage, post_test, post_result, post_alarm_guide TO reader;
GRANT INSERT ON event_log, equipment_state, sim_run TO writer_2b;
GRANT UPDATE (ended_at)                       ON equipment_state TO writer_2b;
GRANT UPDATE (ended_at, note)                 ON sim_run         TO writer_2b;
-- 알람은 08 트리거(event_log → alarm)가 씀 → 2B가 alarm에 직접 넣거나 고칠 권한은 없음(12-01, 예전 시안에서 준 것 회수)
REVOKE INSERT, UPDATE ON alarm FROM writer_2b;
-- 수집기 상태: 2A와 같은 표에 행 추가만(06)
GRANT INSERT ON collector_health TO writer_2b;
GRANT USAGE ON SEQUENCE collector_health_id_seq TO writer_2b;
-- post_*: 넣기만, 고치는 것은 '끝'을 채우는 열만(11-30 좁힘)
REVOKE UPDATE ON post_criteria, post_pack, post_storage, post_test, post_result FROM writer_2b;
GRANT INSERT ON post_criteria, post_pack, post_storage, post_test, post_result TO writer_2b;
GRANT UPDATE (retrieved_at, retrieved_est) ON post_storage TO writer_2b;
GRANT UPDATE (out_station, out_at)         ON post_result  TO writer_2b;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO writer_2b;
COMMIT;
