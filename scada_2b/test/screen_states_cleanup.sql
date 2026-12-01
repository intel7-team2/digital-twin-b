-- 화면 시험 운전(purpose = 'screen-test')과 화면 시험 수신 상태 행(detail.collector = 'screen-test')만 지운다.
BEGIN;
CREATE TEMP TABLE rs ON COMMIT DROP AS SELECT run_id FROM sim_run WHERE line = '2B' AND purpose = 'screen-test';
DELETE FROM collector_health WHERE run_id IN (SELECT run_id FROM rs) OR (line = '2B' AND detail->>'collector' = 'screen-test');
DELETE FROM alarm           WHERE run_id IN (SELECT run_id FROM rs);
DELETE FROM equipment_state WHERE run_id IN (SELECT run_id FROM rs);
DELETE FROM event_log       WHERE run_id IN (SELECT run_id FROM rs);
DELETE FROM post_result  WHERE pack_id IN (SELECT pack_id FROM post_pack WHERE run_id IN (SELECT run_id FROM rs));
DELETE FROM post_test    WHERE pack_id IN (SELECT pack_id FROM post_pack WHERE run_id IN (SELECT run_id FROM rs));
DELETE FROM post_storage WHERE pack_id IN (SELECT pack_id FROM post_pack WHERE run_id IN (SELECT run_id FROM rs));
DELETE FROM post_pack    WHERE run_id IN (SELECT run_id FROM rs);
DELETE FROM sim_run      WHERE run_id IN (SELECT run_id FROM rs);
COMMIT;
