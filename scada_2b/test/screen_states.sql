-- 다음 판 메인 화면 시험용 운전 3개 (purpose = 'screen-test') — 로컬 DB에서만. 지우기: screen_states_cleanup.sql
--   A 메인 검사 응답 없음(ENGINE_TIMEOUT, 위치 있는 문제) · B 비상정지(ESTOP, 라인 전체) · C 수신 끊김(알람 없음)
--   시각은 실행한 때(now()) 기준. 상태 띠가 A · B를 보이려면 수신 상태(collector_health 최신 행)가 '방금'이어야 함(아래 맨 끝 INSERT),
--   C를 보려면 screen_states_feed_lost.sql 로 그 행을 100초 전으로(끊김 기준 = 06 v_collector_status 90초).
-- 12-01: 팩 ID P<run>-<6자리> · IR µΩ(ir_uohm) · 알람 message '<위치> · <내용>'(08 트리거와 같은 꼴) · 수신 상태 collector_health
--        씬 · 래더는 지금 메인(보강판) V7_plc_3 · B_v7m. 알람은 화면 시험용이라 관리자가 직접 넣음(번역기는 08 트리거로만 넣음).
BEGIN;
DO $$
DECLARE r integer; c4 integer; c6 integer; t0 timestamptz; sc text; i integer;
BEGIN
  SELECT id INTO c4 FROM post_criteria WHERE pack_type = 4 ORDER BY valid_from DESC LIMIT 1;
  SELECT id INTO c6 FROM post_criteria WHERE pack_type = 6 ORDER BY valid_from DESC LIMIT 1;
  FOREACH sc IN ARRAY ARRAY['A', 'B', 'C'] LOOP
    t0 := now() - interval '12 minutes';
    INSERT INTO sim_run (line, purpose, scene_version, ladder_version, started_at, note)
    VALUES ('2B', 'screen-test', 'V7_plc_3', 'B_v7m', t0,
            '화면 시험 ' || sc || ' · ' || CASE sc WHEN 'A' THEN '메인 검사 응답 없음' WHEN 'B' THEN '비상정지' ELSE '수신 끊김' END)
    RETURNING run_id INTO r;
    -- 팩 101~106 (102만 6S)
    FOR i IN 101..106 LOOP
      INSERT INTO post_pack (pack_id, run_id, plc_no, pack_type, handoff_mv, registered_at)
      VALUES (format('P%s-%s', lpad(r::text, 4, '0'), lpad(i::text, 6, '0')), r, i, CASE WHEN i = 102 THEN 6 ELSE 4 END, 14800, t0 + (i - 101) * interval '90 seconds');
    END LOOP;
    -- 101 · 102: 보관 → 검사 PASS → GOOD 출하
    INSERT INTO post_storage (pack_id, rack_slot, stored_at, retrieved_at, storage_temp_x10, hot, retrieved_est) VALUES
      (format('P%s-000101', lpad(r::text, 4, '0')), 1, t0 + interval '100 s', t0 + interval '175 s', 303, false, true),
      (format('P%s-000102', lpad(r::text, 4, '0')), 4, t0 + interval '190 s', t0 + interval '270 s', 305, false, true);
    INSERT INTO post_test (pack_id, station_code, attempt, dv_mv, ir_uohm, temp_x10, verdict, criteria_id, measured_at) VALUES
      (format('P%s-000101', lpad(r::text, 4, '0')), '2B-INSP', 1, 178, 6010, 243, 1, c4, t0 + interval '205 s'),
      (format('P%s-000102', lpad(r::text, 4, '0')), '2B-INSP', 1, 381, 12950, 247, 1, c6, t0 + interval '300 s');
    INSERT INTO post_result (pack_id, result, ng_cause, decided_at, out_station, out_at) VALUES
      (format('P%s-000101', lpad(r::text, 4, '0')), 'GOOD', NULL, t0 + interval '205 s', '2B-PAL', t0 + interval '300 s');
    IF sc = 'B' THEN   -- B: 102는 판정만 나고 2층으로 가는 중
      INSERT INTO post_result (pack_id, result, ng_cause, decided_at) VALUES (format('P%s-000102', lpad(r::text, 4, '0')), 'GOOD', NULL, t0 + interval '300 s');
    ELSE
      INSERT INTO post_result (pack_id, result, ng_cause, decided_at, out_station, out_at) VALUES
        (format('P%s-000102', lpad(r::text, 4, '0')), 'GOOD', NULL, t0 + interval '300 s', '2B-PAL', t0 + interval '400 s');
    END IF;
    -- 104: 보관 중 발열 → 격리 → HMI 수거
    INSERT INTO post_storage (pack_id, rack_slot, stored_at, retrieved_at, storage_temp_x10, hot, retrieved_est) VALUES
      (format('P%s-000104', lpad(r::text, 4, '0')), 2, t0 + interval '380 s', t0 + interval '420 s', 438, true, true);
    INSERT INTO post_result (pack_id, result, ng_cause, decided_at, out_station, out_at) VALUES
      (format('P%s-000104', lpad(r::text, 4, '0')), 'ISO', 'HEAT', t0 + interval '440 s', '2B-ISO', t0 + interval '470 s');
    INSERT INTO alarm (station_code, run_id, code, severity, message, raised_at, acked_at, acked_by, cleared_at)
    VALUES ('2B-ASA', r, 'HEAT_ISO', 2, '랙 보관 · 발열 43.8 °C · PACK 104 격리', t0 + interval '380 s', t0 + interval '470 s', 'HMI', t0 + interval '470 s');
    -- 103: 랙에서 꺼내 메인 검사 위치 · 105 · 106: 랙 보관 중
    INSERT INTO post_storage (pack_id, rack_slot, stored_at, retrieved_at, storage_temp_x10, hot, retrieved_est) VALUES
      (format('P%s-000103', lpad(r::text, 4, '0')), 3, t0 + interval '300 s', now() - interval '40 s', 325, false, true),
      (format('P%s-000105', lpad(r::text, 4, '0')), 1, t0 + interval '470 s', NULL, 326, false, false),
      (format('P%s-000106', lpad(r::text, 4, '0')), 5, t0 + interval '560 s', NULL, 349, false, false);
    -- 설비 상태 · 알람
    INSERT INTO equipment_state (station_code, run_id, state, started_at, ended_at)
    VALUES ('2B-LINE', r, CASE WHEN sc = 'B' THEN 'stopped' ELSE 'busy' END, now() - interval '30 s', now());
    IF sc = 'A' THEN
      INSERT INTO alarm (station_code, run_id, code, severity, message, raised_at)
      VALUES ('2B-INSP', r, 'ENGINE_TIMEOUT', 2, '메인 검사 · 계측 엔진 응답 없음(메인 검사) (M1955)', now() - interval '18 s');
    ELSIF sc = 'B' THEN
      INSERT INTO alarm (station_code, run_id, code, severity, message, raised_at)
      VALUES ('2B-LINE', r, 'ESTOP', 3, '라인 전체 · 비상정지 (M1500)', now() - interval '25 s');
    END IF;
    RAISE NOTICE '화면 시험 % = 운전 %', sc, r;
  END LOOP;
END $$;
-- 수신 상태를 '방금'으로(A · B가 수신 끊김에 가려지지 않게). 화면 시험 행은 detail.collector = 'screen-test'(지우기 쉽게)
INSERT INTO collector_health (line, run_id, api_client, started_at, last_poll_at, polls, events, outbox_pending, outbox_dead, upload_backoff_s, detail)
VALUES ('2B', NULL, NULL, now() - interval '12 minutes', now(), 0, 0, 0, 0, 0,
        '{"collector": "screen-test", "journal_run": "screen-test", "journal_following": true}'::jsonb);
COMMIT;
