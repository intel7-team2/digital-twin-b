-- 2B(후공정) SCADA · 분석 뷰 — 시안 (11-30, 12-01 2A 방식에 맞춤). 11_2b.sql 다음에 실행. 여러 번 실행해도 된다.
-- (12-01 파일 번호: 예전 09_2b_views.sql. IR은 µΩ 정수 ir_uohm → 화면에는 mΩ로, 수신 상태는 06의 v_collector_status)
-- battery-db 규칙: 지표 계산은 뷰 한 곳에서, Grafana 패널은 SELECT 몇 줄로 (07_scada_views.sql과 같은 방식)
--
--   v_2b_run_kpi       운전(sim_run)별 투입 · GOOD · NG · 격리 · 수율 · 재검 회복 · 보관 시간
--   v_2b_test          검사 1건 + 그때 판정 기준 (점 그래프 + 기준 띠)
--   v_2b_rack          보관 1건 + 랙 위치(열 · 단) · 보관 시간 (시점별 랙 지도)
--   v_2b_ng_cause      운전별 NG · 격리 원인
--   v_2b_pack_timeline 팩 하나의 단계 (입고 → 보관 → 검사 → 분류 → 출하/격리)
--   v_2b_cell_trace    2B 팩 → 생산 공정 팩 → 셀 → 2A 검사 (src_pack_id가 연결된 팩만)

BEGIN;

CREATE OR REPLACE VIEW v_2b_run_kpi AS
WITH p AS (
    SELECT pp.run_id, pp.pack_id, pp.pack_type, pp.registered_at,
           r.result, r.ng_cause, r.decided_at, r.out_at,
           (SELECT max(attempt) FROM post_test t WHERE t.pack_id = pp.pack_id)                      AS attempts,
           (SELECT t.verdict FROM post_test t WHERE t.pack_id = pp.pack_id ORDER BY attempt DESC LIMIT 1) AS last_verdict,
           (SELECT extract(epoch FROM s.retrieved_at - s.stored_at) FROM post_storage s
             WHERE s.pack_id = pp.pack_id ORDER BY s.stored_at DESC LIMIT 1)                           AS dwell_s
    FROM post_pack pp
    LEFT JOIN post_result r ON r.pack_id = pp.pack_id
)
SELECT s.run_id, s.purpose, s.started_at, s.ended_at, s.scene_version, s.ladder_version,
       count(p.pack_id)                                              AS packs_in,
       count(*) FILTER (WHERE p.pack_type = 4)                       AS packs_4s,
       count(*) FILTER (WHERE p.pack_type = 6)                       AS packs_6s,
       count(*) FILTER (WHERE p.result = 'GOOD')                     AS good,
       count(*) FILTER (WHERE p.result = 'NG')                       AS ng,
       count(*) FILTER (WHERE p.result = 'ISO')                      AS iso,
       count(p.pack_id) FILTER (WHERE p.result IS NULL)              AS in_process,   -- 11-30: count(*)면 팩 없는 운전도 1로 셌음
       -- 수율 = GOOD / 판정 끝난 팩(격리 포함). HMI 운전 현황 수율과 같은 정의
       round(100.0 * count(*) FILTER (WHERE p.result = 'GOOD')
             / nullif(count(*) FILTER (WHERE p.result IS NOT NULL), 0), 1) AS yield_pct,
       count(*) FILTER (WHERE p.attempts >= 2)                       AS retested,
       count(*) FILTER (WHERE p.attempts >= 2 AND p.result = 'GOOD') AS retest_recovered,
       round(avg(p.dwell_s)::numeric, 0)                             AS avg_dwell_s,
       round(3600.0 * (count(p.pack_id) - 1)
             / nullif(extract(epoch FROM max(p.registered_at) - min(p.registered_at)), 0), 1) AS packs_per_hour,
       max(greatest(p.decided_at, p.out_at, p.registered_at))       AS last_event_at
FROM sim_run s
LEFT JOIN p ON p.run_id = s.run_id
WHERE s.line = '2B'
GROUP BY s.run_id;

CREATE OR REPLACE VIEW v_2b_test AS
SELECT t.measured_at, pp.run_id, s.purpose, t.pack_id, pp.plc_no, pp.pack_type,
       pp.pack_type || 'S' AS pack_kind, t.station_code, t.attempt,
       t.dv_mv, round(t.ir_uohm / 1000.0, 2) AS ir_mohm, round(t.temp_x10 / 10.0, 1) AS temp_c,
       t.verdict,
       (ARRAY['PASS', 'RETEST', 'NG-DV', 'NG-IR', 'NG-TEMP'])[t.verdict] AS verdict_name,
       c.dv_warn_mv, c.dv_ng_mv,
       round(c.ir_warn_uohm / 1000.0, 2) AS ir_warn_mohm, round(c.ir_ng_uohm / 1000.0, 2) AS ir_ng_mohm,
       round(c.temp_ng_x10 / 10.0, 1)   AS temp_ng_c,
       -- 기준 대비 비율 (1.0 = NG 경계). 4S · 6S를 한 그래프에 그릴 때
       round(t.dv_mv::numeric / c.dv_ng_mv, 3)     AS dv_ratio,
       round(t.ir_uohm::numeric / c.ir_ng_uohm, 3) AS ir_ratio,
       round(t.temp_x10::numeric / c.temp_ng_x10, 3) AS temp_ratio
FROM post_test t
JOIN post_pack pp        ON pp.pack_id = t.pack_id
LEFT JOIN sim_run s      ON s.run_id = pp.run_id
LEFT JOIN post_criteria c ON c.id = t.criteria_id;

CREATE OR REPLACE VIEW v_2b_rack AS
SELECT st.id, pp.run_id, s.purpose, st.pack_id, pp.plc_no, pp.pack_type, st.rack_slot,
       1 + (st.rack_slot - 1) % 6  AS rack_col,      -- 열 1~6 (1~3열 4S, 4~6열 6S)
       1 + (st.rack_slot - 1) / 6  AS rack_row,      -- 단 1~4
       st.stored_at, st.retrieved_at,
       round(extract(epoch FROM coalesce(st.retrieved_at, now()) - st.stored_at))::integer AS dwell_s,
       round(st.storage_temp_x10 / 10.0, 1) AS storage_temp_c, st.hot,
       st.retrieved_est                     -- true = 출고 시각 근사(라인이 출고 순간을 남기지 않음)
FROM post_storage st
JOIN post_pack pp   ON pp.pack_id = st.pack_id
LEFT JOIN sim_run s ON s.run_id = pp.run_id;

CREATE OR REPLACE VIEW v_2b_ng_cause AS
SELECT pp.run_id, s.purpose, r.result,
       CASE r.ng_cause WHEN 'DV' THEN 'ΔV' WHEN 'IR' THEN 'AC-IR' WHEN 'TEMP' THEN '검사 온도' WHEN 'HEAT' THEN '보관 발열' END AS cause,
       count(*) AS packs
FROM post_result r
JOIN post_pack pp   ON pp.pack_id = r.pack_id
LEFT JOIN sim_run s ON s.run_id = pp.run_id
WHERE r.result IN ('NG', 'ISO')
GROUP BY 1, 2, 3, 4;

CREATE OR REPLACE VIEW v_2b_pack_timeline AS
SELECT pp.pack_id, pp.run_id, pp.registered_at AS at, 1 AS step, '입고 · RFID①' AS stage, '2B-IN' AS station_code,
       concat_ws(' · ', pp.pack_type || 'S', 'PACK ' || pp.plc_no,
                 CASE WHEN pp.handoff_mv IS NOT NULL THEN round(pp.handoff_mv / 1000.0, 3) || ' V' END,
                 CASE WHEN pp.src_pack_id IS NOT NULL THEN '생산 공정 ' || pp.src_pack_id END) AS detail
FROM post_pack pp
UNION ALL
SELECT st.pack_id, pp.run_id, st.stored_at, 2, 'AS/RS 보관', '2B-ASA',
       concat_ws(' · ', st.rack_col || '열 ' || st.rack_row || '단', st.storage_temp_c || ' °C',
                 CASE WHEN st.hot THEN '발열' END)
FROM v_2b_rack st JOIN post_pack pp ON pp.pack_id = st.pack_id
UNION ALL
SELECT st.pack_id, pp.run_id, st.retrieved_at, 3, CASE WHEN st.hot THEN '우선 인출 (격리)' ELSE '출고' END, '2B-ASB',
       '보관 ' || st.dwell_s || ' s'
FROM v_2b_rack st JOIN post_pack pp ON pp.pack_id = st.pack_id
WHERE st.retrieved_at IS NOT NULL
UNION ALL
SELECT t.pack_id, t.run_id, t.measured_at, 3 + t.attempt, CASE WHEN t.attempt > 1 THEN '재검사' ELSE '메인 검사' END, t.station_code,
       concat_ws(' · ', t.verdict_name, 'ΔV ' || t.dv_mv || ' mV', 'IR ' || t.ir_mohm || ' mΩ', t.temp_c || ' °C')
FROM v_2b_test t
UNION ALL
SELECT r.pack_id, pp.run_id, r.decided_at, 7, '판정 ' || r.result, NULL,
       CASE r.ng_cause WHEN 'DV' THEN 'ΔV' WHEN 'IR' THEN 'AC-IR' WHEN 'TEMP' THEN '검사 온도' WHEN 'HEAT' THEN '보관 발열' END
FROM post_result r JOIN post_pack pp ON pp.pack_id = r.pack_id
UNION ALL
SELECT r.pack_id, pp.run_id, r.out_at, 8,
       CASE r.result WHEN 'GOOD' THEN '출하 (팔레타이저)' WHEN 'NG' THEN 'NG 벨트' ELSE '격리 수거' END, r.out_station, NULL
FROM post_result r JOIN post_pack pp ON pp.pack_id = r.pack_id
WHERE r.out_at IS NOT NULL;

-- 셀까지 거슬러 올라가기 (src_pack_id 합의 후 채워짐). 01~02의 v_pack_trace를 그대로 이어 붙인다
CREATE OR REPLACE VIEW v_2b_cell_trace AS
SELECT pp.pack_id AS post_pack_id, pp.run_id, r.result AS post_result,
       t.pack_id AS src_pack_id, t.pack_status, t.slot_no, t.cell_id, t.lot_code, t.grade,
       t.source_box_id, t.ocv_mv, t.ir_mohm, t.tester
FROM post_pack pp
JOIN v_pack_trace t        ON t.pack_id = pp.src_pack_id
LEFT JOIN post_result r    ON r.pack_id = pp.pack_id;

-- ── 흐름 · 추이 (04 화면) ────────────────────────────────────────────────────
-- 팩 하나의 구간별 시간(초): 입고 → 보관 → 출고 → 첫 검사 → 판정 → 출하/배출/수거
CREATE OR REPLACE VIEW v_2b_pack_leadtime AS
SELECT pp.run_id, s.purpose, pp.pack_id, pp.plc_no, pp.pack_type, r.result,
       pp.registered_at, st.stored_at, st.retrieved_at, ft.first_test_at, r.decided_at, r.out_at,
       round(extract(epoch FROM st.stored_at - pp.registered_at))::integer                       AS to_storage_s,
       round(extract(epoch FROM st.retrieved_at - st.stored_at))::integer                        AS storage_s,
       round(extract(epoch FROM ft.first_test_at - st.retrieved_at))::integer                    AS to_test_s,
       round(extract(epoch FROM r.decided_at - coalesce(ft.first_test_at, st.retrieved_at)))::integer AS test_s,
       round(extract(epoch FROM r.out_at - r.decided_at))::integer                               AS to_out_s,
       round(extract(epoch FROM coalesce(r.out_at, r.decided_at) - pp.registered_at))::integer   AS lead_s,
       st.retrieved_est                                                                          -- true = 보관 · 출고 → 검사 구간이 근사
FROM post_pack pp
LEFT JOIN sim_run s ON s.run_id = pp.run_id
LEFT JOIN LATERAL (SELECT * FROM post_storage x WHERE x.pack_id = pp.pack_id ORDER BY x.stored_at DESC LIMIT 1) st ON true
LEFT JOIN LATERAL (SELECT min(measured_at) AS first_test_at FROM post_test t WHERE t.pack_id = pp.pack_id) ft ON true
LEFT JOIN post_result r ON r.pack_id = pp.pack_id;

-- 운전 안 누계: 입고 · GOOD 출하 · NG 배출 · 격리 (시계열 패널: time · metric · value)
CREATE OR REPLACE VIEW v_2b_flow AS
WITH e AS (
    SELECT pp.run_id, pp.registered_at AS at, '입고' AS kind, pp.plc_no FROM post_pack pp
    UNION ALL
    SELECT pp.run_id, coalesce(r.out_at, r.decided_at),
           CASE r.result WHEN 'GOOD' THEN 'GOOD 출하' WHEN 'NG' THEN 'NG 배출' ELSE '발열 격리' END, pp.plc_no
    FROM post_result r JOIN post_pack pp ON pp.pack_id = r.pack_id
)
SELECT e.run_id, s.purpose, e.at, e.kind, e.plc_no,
       count(*) OVER (PARTITION BY e.run_id, e.kind ORDER BY e.at, e.plc_no ROWS UNBOUNDED PRECEDING) AS cum,
       round(extract(epoch FROM e.at - min(e.at) OVER (PARTITION BY e.run_id)) / 60.0, 2)            AS elapsed_min
FROM e LEFT JOIN sim_run s ON s.run_id = e.run_id;

-- 공정 흐름도 (Node graph): 스테이션 = 지나간 팩 수, 화살표 = 그 길로 간 팩 수
CREATE OR REPLACE VIEW v_2b_flow_edges AS
WITH p AS (
    SELECT pp.run_id, pp.pack_id, r.result,
           EXISTS (SELECT 1 FROM post_storage x WHERE x.pack_id = pp.pack_id)                    AS stored,
           EXISTS (SELECT 1 FROM post_storage x WHERE x.pack_id = pp.pack_id AND x.retrieved_at IS NOT NULL) AS retrieved,
           EXISTS (SELECT 1 FROM post_test t WHERE t.pack_id = pp.pack_id AND t.attempt = 1)     AS tested,
           EXISTS (SELECT 1 FROM post_test t WHERE t.pack_id = pp.pack_id AND t.attempt >= 2)    AS retested
    FROM post_pack pp LEFT JOIN post_result r ON r.pack_id = pp.pack_id
),
e(run_id, source, target, packs) AS (
    SELECT run_id, '2B-IN',   '2B-ASA',  count(*) FILTER (WHERE stored)                         FROM p GROUP BY run_id UNION ALL
    SELECT run_id, '2B-ASA',  '2B-ASB',  count(*) FILTER (WHERE retrieved)                      FROM p GROUP BY run_id UNION ALL
    SELECT run_id, '2B-ASB',  '2B-ISO',  count(*) FILTER (WHERE result = 'ISO')                 FROM p GROUP BY run_id UNION ALL
    SELECT run_id, '2B-ASB',  '2B-INSP', count(*) FILTER (WHERE tested)                         FROM p GROUP BY run_id UNION ALL
    SELECT run_id, '2B-INSP', '2B-RT',   count(*) FILTER (WHERE retested)                       FROM p GROUP BY run_id UNION ALL
    SELECT run_id, '2B-INSP', '2B-E1',   count(*) FILTER (WHERE tested AND NOT retested AND result IN ('GOOD', 'NG')) FROM p GROUP BY run_id UNION ALL
    SELECT run_id, '2B-RT',   '2B-E1',   count(*) FILTER (WHERE retested AND result IN ('GOOD', 'NG')) FROM p GROUP BY run_id UNION ALL
    SELECT run_id, '2B-E1',   '2B-SORT', count(*) FILTER (WHERE result IN ('GOOD', 'NG'))       FROM p GROUP BY run_id UNION ALL
    SELECT run_id, '2B-SORT', '2B-PAL',  count(*) FILTER (WHERE result = 'GOOD')                FROM p GROUP BY run_id UNION ALL
    SELECT run_id, '2B-SORT', '2B-NG',   count(*) FILTER (WHERE result = 'NG')                  FROM p GROUP BY run_id
)
SELECT run_id, source || '>' || target AS id, source, target, packs FROM e;

CREATE OR REPLACE VIEW v_2b_flow_nodes AS
WITH n AS (
    SELECT run_id, source AS station_code, packs FROM v_2b_flow_edges WHERE source = '2B-IN'
    UNION ALL
    SELECT run_id, target, sum(packs) FROM v_2b_flow_edges GROUP BY run_id, target
)
SELECT n.run_id, n.station_code AS id, s.name AS title, s.kind AS subtitle,
       max(n.packs)::integer AS packs,
       CASE WHEN n.station_code IN ('2B-NG') THEN 'red' WHEN n.station_code IN ('2B-ISO') THEN 'orange'
            WHEN n.station_code IN ('2B-PAL') THEN 'green' WHEN n.station_code IN ('2B-RT') THEN 'yellow' ELSE 'blue' END AS color
FROM n JOIN station s ON s.station_code = n.station_code
GROUP BY n.run_id, n.station_code, s.name, s.kind, s.sort_order
ORDER BY n.run_id, s.sort_order;

GRANT SELECT ON v_2b_run_kpi, v_2b_test, v_2b_rack, v_2b_ng_cause, v_2b_pack_timeline, v_2b_cell_trace,
                v_2b_pack_leadtime, v_2b_flow, v_2b_flow_edges, v_2b_flow_nodes
      TO reader, writer_2a, writer_pack, writer_2b;

-- ── 2B 수신 상태: '라인이 쉬는 중'과 '수집이 끊김'을 구분 (06 collector_health 최신 행 + 열린 운전) ──────────
-- event_log 신선도(v_feed_freshness)만 보면 운전이 끝나면 늘 '끊김'으로 보임 → 2B 화면은 이 뷰를 씀
-- 12-01: 예전 post_collector(행 하나 덮어쓰기) 대신 2A와 같은 collector_health(30초마다 1행). 끊김 기준도 2A와 같음(v_collector_status.stale = 90초).
--   번역기 행: last_poll_at = 일지 기록기가 라인 기록을 마지막으로 읽은 시각, outbox_pending = 밀린 사건, outbox_dead = 형식 문제로 못 넣은 사건,
--             detail = {collector, journal_run, journal_following, last_sent_at}
CREATE OR REPLACE VIEW v_2b_feed AS
WITH c AS (SELECT s.*, h.detail
           FROM v_collector_status s
           LEFT JOIN LATERAL (SELECT detail FROM collector_health h
                              WHERE h.line = s.line AND h.api_client IS NOT DISTINCT FROM s.api_client AND h.reported_at = s.reported_at
                              ORDER BY h.id DESC LIMIT 1) h ON true
           WHERE s.line = '2B' ORDER BY s.reported_at DESC LIMIT 1),
     r AS (SELECT run_id FROM sim_run WHERE line = '2B' AND ended_at IS NULL AND purpose <> 'fake' ORDER BY started_at DESC LIMIT 1),
     e AS (SELECT max(received_at) AS last_received_at FROM event_log WHERE source = '2B'),
     v AS (
        SELECT CASE
                 WHEN c.reported_at IS NULL                                                  THEN 'NO_COLLECTOR'
                 WHEN c.stale AND r.run_id IS NOT NULL                                       THEN 'STALE'
                 WHEN c.stale                                                                THEN 'OFF'
                 -- 12-01 고침: last_poll_at은 30초마다 오는 보고에만 실리므로 now()와 비교하면 보고 직전마다 '멈춤'으로 깜빡임(live1201에서 발견)
                 --   → 보고한 시각(reported_at) 기준으로 일지가 30초 넘게 못 읽었을 때만. 보고 자체가 끊기면 위 c.stale(90초)이 잡음
                 WHEN coalesce((c.detail->>'journal_following')::boolean, false)
                      AND c.reported_at - c.last_poll_at > interval '30 seconds'             THEN 'JOURNAL_STALE'
                 WHEN c.outbox_dead > 0                                                      THEN 'FAILED'
                 WHEN c.outbox_pending > 50                                                  THEN 'BACKLOG'
                 WHEN r.run_id IS NOT NULL                                                   THEN 'RUNNING'
                 ELSE 'IDLE' END AS status,
               c.detail->>'collector' AS collector, c.reported_at AS last_seen_at,
               round(extract(epoch FROM now() - c.reported_at))::integer AS age_s,
               c.outbox_pending AS backlog, c.outbox_dead AS failed,
               coalesce((c.detail->>'journal_following')::boolean, false) AS journal_following, c.detail->>'journal_run' AS journal_run,
               c.last_poll_at AS journal_alive_at, (c.detail->>'last_sent_at')::timestamptz AS last_sent_at,
               r.run_id AS open_run_id, e.last_received_at
        FROM (SELECT 1) one LEFT JOIN c ON true LEFT JOIN r ON true LEFT JOIN e ON true)
SELECT v.*,
       CASE v.status WHEN 'RUNNING'       THEN '운전 중 · 수신 정상'
                     WHEN 'IDLE'          THEN '라인 쉼 · 수집기 정상'
                     WHEN 'OFF'           THEN '라인 · 수집기 꺼짐'
                     WHEN 'STALE'         THEN '수신 끊김 (운전 중)'
                     WHEN 'JOURNAL_STALE' THEN '일지 기록기 멈춤'
                     WHEN 'FAILED'        THEN '실패 사건 ' || v.failed || '건'
                     WHEN 'BACKLOG'       THEN '밀림 ' || v.backlog || '건'
                     ELSE '수집기 기록 없음' END AS label
FROM v;
GRANT SELECT ON v_2b_feed TO reader, writer_2a, writer_pack, writer_2b;


-- ════ 12-01 다음 판 메인 화면(최종 시안 · 9_최종시안_4가지상태.png)용 '지금 상태' 뷰 ════════════════════
-- 화면 패널은 아래 뷰를 SELECT만 한다. 문구(무엇이 · 할 일)는 11_2b.sql의 post_alarm_guide.

-- 스테이션 짧은 이름(화면용). 2B-RACK은 랙 보관 자리(스테이션 표에는 없음)
CREATE OR REPLACE VIEW v_2b_station_label AS
SELECT * FROM (VALUES ('2B-IN', '입고'), ('2B-ASA', '크레인 A'), ('2B-RACK', '랙 보관'), ('2B-ASB', '크레인 B'), ('2B-ISO', '발열 격리'),
                      ('2B-INSP', '메인 검사'), ('2B-RT', '재검사'), ('2B-E1', '엘리베이터'), ('2B-SORT', '2층 분류'),
                      ('2B-PAL', 'GOOD 출하'), ('2B-NG', 'NG 배출'), ('2B-LINE', '라인 전체')) v(station_code, short_name);

-- 팩 하나가 지금 어디 있나 (기록으로 짐작: 출하 · 판정 · 검사 · 출고 · 보관 순으로 가장 마지막 단계)
CREATE OR REPLACE VIEW v_2b_pack_now AS
SELECT pp.run_id, pp.pack_id, pp.plc_no, pp.pack_type,
       CASE WHEN r.out_at IS NOT NULL                   THEN 'DONE'
            WHEN r.result = 'ISO'                       THEN '2B-ISO'    -- 격리 레일에서 수거 기다림
            WHEN r.result IN ('GOOD', 'NG')             THEN '2B-SORT'   -- 판정 끝 · 엘리베이터 · 2층 분류로
            WHEN t.attempts >= 1 AND t.last_verdict > 1 THEN '2B-RT'     -- 재검사 기다림
            WHEN t.attempts >= 1                        THEN '2B-SORT'
            WHEN st.retrieved_at IS NOT NULL            THEN '2B-INSP'
            WHEN st.stored_at IS NOT NULL               THEN '2B-RACK'
            ELSE '2B-IN' END AS loc,
       coalesce(r.out_at, r.decided_at, st.retrieved_at, st.stored_at, pp.registered_at) AS since
FROM post_pack pp
LEFT JOIN post_result r ON r.pack_id = pp.pack_id
LEFT JOIN LATERAL (SELECT stored_at, retrieved_at FROM post_storage x WHERE x.pack_id = pp.pack_id ORDER BY stored_at DESC LIMIT 1) st ON true
LEFT JOIN LATERAL (SELECT max(attempt) AS attempts, (array_agg(verdict ORDER BY attempt DESC))[1] AS last_verdict
                   FROM post_test y WHERE y.pack_id = pp.pack_id) t ON true;

-- 운전 하나의 지금 숫자 (머리줄 · 수율 · 결과 칸)
CREATE OR REPLACE VIEW v_2b_now AS
SELECT k.run_id, k.purpose, k.started_at, k.ended_at,
       CASE st.state WHEN 'busy' THEN '운전 중' WHEN 'idle' THEN '대기' WHEN 'stopped' THEN '정지'
                     WHEN 'fault' THEN '고장' WHEN 'blocked' THEN '막힘' WHEN 'starved' THEN '팩 기다림' ELSE '기록 없음' END
       || CASE WHEN es.n > 0 THEN ' · 비상정지' WHEN st.state = 'busy' AND al.n > 0 THEN ' · 대기' ELSE '' END AS line_label,
       k.packs_in, k.good + k.ng + k.iso AS done, coalesce(pn.in_process, 0) AS in_process,
       k.good, k.ng, k.iso, k.yield_pct, k.retested, k.retest_recovered,
       k.avg_dwell_s, coalesce(est.any_est, false) AS dwell_est
FROM v_2b_run_kpi k
LEFT JOIN LATERAL (SELECT state FROM equipment_state e WHERE e.station_code = '2B-LINE' AND e.run_id = k.run_id ORDER BY started_at DESC, id DESC LIMIT 1) st ON true
LEFT JOIN LATERAL (SELECT count(*) AS n FROM alarm a WHERE a.run_id = k.run_id AND a.code = 'ESTOP' AND a.cleared_at IS NULL) es ON true
LEFT JOIN LATERAL (SELECT count(*) AS n FROM alarm a WHERE a.run_id = k.run_id AND a.cleared_at IS NULL) al ON true
LEFT JOIN LATERAL (SELECT count(*) FILTER (WHERE loc <> 'DONE') AS in_process FROM v_2b_pack_now p WHERE p.run_id = k.run_id) pn ON true
LEFT JOIN LATERAL (SELECT bool_or(s.retrieved_est) AS any_est FROM post_storage s JOIN post_pack pp USING (pack_id) WHERE pp.run_id = k.run_id) est ON true;

-- 라인 그림 한 줄(운전마다 1행): 상자 숫자(지나간 팩) · 흰 칩(지금 있는 팩) · 빨강(지금 문제인 스테이션) · 흐림(라인 전체 문제)
CREATE OR REPLACE VIEW v_2b_line_now AS
WITH e AS (SELECT run_id,
                  max(packs) FILTER (WHERE id = '2B-IN>2B-ASA')   AS c_asa,
                  max(packs) FILTER (WHERE id = '2B-ASA>2B-ASB')  AS c_asb,
                  max(packs) FILTER (WHERE id = '2B-ASB>2B-ISO')  AS c_iso,
                  max(packs) FILTER (WHERE id = '2B-ASB>2B-INSP') AS c_insp,
                  max(packs) FILTER (WHERE id = '2B-INSP>2B-RT')  AS c_rt,
                  max(packs) FILTER (WHERE id = '2B-E1>2B-SORT')  AS c_sort,
                  max(packs) FILTER (WHERE id = '2B-SORT>2B-PAL') AS c_pal,
                  max(packs) FILTER (WHERE id = '2B-SORT>2B-NG')  AS c_ng
           FROM v_2b_flow_edges GROUP BY run_id),
n AS (SELECT run_id,
             count(*) AS c_in,
             '● ' || string_agg(plc_no::text, ' · ' ORDER BY plc_no) FILTER (WHERE loc = '2B-IN')   AS now_in,
             '● ' || string_agg(plc_no::text, ' · ' ORDER BY plc_no) FILTER (WHERE loc = '2B-RACK') AS now_rack,
             '● ' || string_agg(plc_no::text, ' · ' ORDER BY plc_no) FILTER (WHERE loc = '2B-INSP') AS now_insp,
             '● ' || string_agg(plc_no::text, ' · ' ORDER BY plc_no) FILTER (WHERE loc = '2B-RT')   AS now_rt,
             '● ' || string_agg(plc_no::text, ' · ' ORDER BY plc_no) FILTER (WHERE loc = '2B-SORT') AS now_sort,
             '● ' || string_agg(plc_no::text, ' · ' ORDER BY plc_no) FILTER (WHERE loc = '2B-ISO')  AS now_iso
      FROM v_2b_pack_now GROUP BY run_id),
a AS (SELECT run_id,
             max(CASE WHEN station_code = '2B-IN' THEN 1 ELSE 0 END)                         AS hl_in,
             max(CASE WHEN station_code = '2B-ASA' AND code <> 'HEAT_ISO' THEN 1 ELSE 0 END) AS hl_asa,
             max(CASE WHEN code = 'HEAT_ISO' THEN 1 ELSE 0 END)                              AS hl_rack,
             max(CASE WHEN station_code = '2B-ASB' THEN 1 ELSE 0 END)                        AS hl_asb,
             max(CASE WHEN station_code = '2B-ISO' THEN 1 ELSE 0 END)                        AS hl_iso,
             max(CASE WHEN station_code = '2B-INSP' THEN 1 ELSE 0 END)                       AS hl_insp,
             max(CASE WHEN station_code = '2B-RT' THEN 1 ELSE 0 END)                         AS hl_rt,
             max(CASE WHEN station_code IN ('2B-E1', '2B-SORT') THEN 1 ELSE 0 END)           AS hl_sort,
             max(CASE WHEN station_code = '2B-LINE' THEN 1 ELSE 0 END)                       AS dim_line
      FROM alarm WHERE cleared_at IS NULL AND station_code LIKE '2B-%' GROUP BY run_id)
SELECT s.run_id,
       coalesce(n.c_in, 0) AS c_in, coalesce(e.c_asa, 0) AS c_asa, coalesce(e.c_asa, 0) AS c_rack, coalesce(e.c_asb, 0) AS c_asb,
       coalesce(e.c_iso, 0) AS c_iso, coalesce(e.c_insp, 0) AS c_insp, coalesce(e.c_rt, 0) AS c_rt,
       coalesce(e.c_sort, 0) AS c_e1, coalesce(e.c_sort, 0) AS c_sort, coalesce(e.c_pal, 0) AS c_pal, coalesce(e.c_ng, 0) AS c_ng,
       n.now_in, n.now_rack, n.now_insp, n.now_rt, n.now_sort, n.now_iso,
       coalesce(a.hl_in, 0) AS hl_in, coalesce(a.hl_asa, 0) AS hl_asa, coalesce(a.hl_rack, 0) AS hl_rack, coalesce(a.hl_asb, 0) AS hl_asb,
       coalesce(a.hl_iso, 0) AS hl_iso, coalesce(a.hl_insp, 0) AS hl_insp, coalesce(a.hl_rt, 0) AS hl_rt, coalesce(a.hl_sort, 0) AS hl_sort,
       coalesce(a.dim_line, 0) AS dim_line
FROM sim_run s
LEFT JOIN e ON e.run_id = s.run_id LEFT JOIN n ON n.run_id = s.run_id LEFT JOIN a ON a.run_id = s.run_id
WHERE s.line = '2B';

-- 상태 띠(운전마다 1행): 수신 끊김 > 미확인 · 높은 심각도 · 최신 알람 > 이상 없음
CREATE OR REPLACE VIEW v_2b_banner AS
WITH top AS (
    SELECT DISTINCT ON (a.run_id) a.run_id, a.code, a.station_code, a.severity, a.message, a.raised_at, a.acked_at,
           count(*) OVER (PARTITION BY a.run_id) AS n_active
    FROM alarm a JOIN sim_run s ON s.run_id = a.run_id AND s.line = '2B'
    WHERE a.cleared_at IS NULL
    ORDER BY a.run_id, (a.acked_at IS NULL) DESC, a.severity DESC, a.raised_at DESC),
b AS (
    SELECT s.run_id AS rid, s.ended_at, t.code, t.station_code, t.severity, t.message, t.raised_at, t.acked_at, t.n_active,
           (f.status IN ('STALE', 'JOURNAL_STALE') AND s.ended_at IS NULL) AS feed_lost, f.last_seen_at, f.age_s,
           (SELECT count(*) FROM alarm x WHERE x.run_id = s.run_id) AS n_all,
           (SELECT string_agg(p.plc_no::text, ' · ' ORDER BY p.plc_no) FROM v_2b_pack_now p
             WHERE p.run_id = s.run_id AND p.loc = t.station_code) AS packs_here,
           (SELECT count(*) FROM v_2b_pack_now p WHERE p.run_id = s.run_id AND p.loc <> 'DONE') AS in_process,
           round(extract(epoch FROM now() - t.raised_at))::integer AS el
    FROM sim_run s LEFT JOIN top t ON t.run_id = s.run_id CROSS JOIN v_2b_feed f
    WHERE s.line = '2B')
SELECT b.rid AS run_id,
       CASE WHEN b.feed_lost THEN 'FEED' WHEN b.code IS NOT NULL THEN 'ALARM' ELSE 'OK' END AS kind,
       CASE WHEN b.feed_lost THEN '데이터 수신' WHEN b.code = 'HEAT_ISO' THEN '랙 보관'
            WHEN b.code IS NOT NULL THEN coalesce(lb.short_name, b.station_code) ELSE '' END AS loc,
       CASE WHEN b.feed_lost THEN gf.title WHEN b.code IS NOT NULL THEN coalesce(g.title, b.message) ELSE '이상 없음' END AS what,
       CASE WHEN b.feed_lost THEN '마지막 수신 ' || to_char(b.last_seen_at AT TIME ZONE 'Asia/Seoul', 'HH24:MI:SS') || ' · ' || b.age_s || '초 전'
            WHEN b.code = 'ESTOP' THEN '조작반 비상정지 버튼 · 진행 중 팩 ' || b.in_process
            WHEN b.code = 'HEAT_ISO' THEN b.message
            WHEN b.code IS NOT NULL THEN coalesce('PACK ' || b.packs_here || ' · ', '') || '대기 '
                 || CASE WHEN b.el < 60 THEN b.el || '초' ELSE (b.el / 60) || '분 ' || (b.el % 60) || '초' END
            ELSE '열린 알람 0 · 이 운전 알람 ' || b.n_all || '건 모두 복귀 · 확인' END AS who,
       CASE WHEN b.feed_lost THEN gf.step1 ELSE g.step1 END AS step1,
       CASE WHEN b.feed_lost THEN gf.step2 ELSE g.step2 END AS step2,
       CASE WHEN b.feed_lost THEN gf.step3 ELSE g.step3 END AS step3,
       CASE WHEN b.feed_lost THEN gf.note  ELSE g.note  END AS note,
       CASE WHEN b.code IS NOT NULL THEN b.code || ' · ' || to_char(b.raised_at AT TIME ZONE 'Asia/Seoul', 'HH24:MI:SS') || ' 발생 · '
                 || CASE WHEN b.acked_at IS NULL THEN '미확인' ELSE '확인' END
                 || CASE WHEN b.n_active > 1 THEN ' · 외 ' || (b.n_active - 1) || '건' ELSE '' END ELSE '' END AS meta,
       b.severity, b.n_active
FROM b
LEFT JOIN post_alarm_guide g  ON g.code = b.code
LEFT JOIN post_alarm_guide gf ON gf.code = 'FEED_LOST'
LEFT JOIN v_2b_station_label lb ON lb.station_code = b.station_code;

-- 알람 표 (ISA-18.2: 상태 활성/복귀 · 확인 따로, 미확인 먼저 · 최신순, 우선순위는 모양)
CREATE OR REPLACE VIEW v_2b_alarm_list AS
SELECT a.run_id, a.raised_at,
       CASE a.severity WHEN 3 THEN '◆' WHEN 2 THEN '▲' ELSE '●' END AS shape,
       to_char(a.raised_at AT TIME ZONE 'Asia/Seoul', 'HH24:MI:SS') AS at_kst,
       CASE WHEN a.code = 'HEAT_ISO' THEN '발열 격리 · PACK ' || coalesce(substring(a.message FROM 'PACK ([0-9]+)'), '?')
            ELSE coalesce(lb.short_name || ' · ', '') || coalesce(g.title, a.message) END AS text,
       CASE WHEN a.cleared_at IS NULL THEN '활성' ELSE '복귀' END AS state,
       CASE WHEN a.acked_at IS NULL THEN '미확인' ELSE '확인' END AS ack,
       (a.acked_at IS NULL) AS unacked
FROM alarm a
JOIN sim_run s ON s.run_id = a.run_id AND s.line = '2B'
LEFT JOIN post_alarm_guide g ON g.code = a.code
LEFT JOIN v_2b_station_label lb ON lb.station_code = a.station_code;

GRANT SELECT ON v_2b_station_label, v_2b_pack_now, v_2b_now, v_2b_line_now, v_2b_banner, v_2b_alarm_list TO reader, writer_2a, writer_pack, writer_2b;

COMMIT;
