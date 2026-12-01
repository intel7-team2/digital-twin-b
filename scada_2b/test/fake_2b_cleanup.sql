-- 2B 가짜 운전(purpose = 'fake', line = '2B')만 지운다. 2A · 팩 라인 데이터는 건드리지 않음.
BEGIN;
CREATE TEMP TABLE r2b ON COMMIT DROP AS SELECT run_id FROM sim_run WHERE line = '2B' AND purpose = 'fake';
DELETE FROM event_log       WHERE run_id IN (SELECT run_id FROM r2b);
DELETE FROM alarm           WHERE run_id IN (SELECT run_id FROM r2b);
DELETE FROM equipment_state WHERE run_id IN (SELECT run_id FROM r2b);
DELETE FROM post_result  WHERE pack_id IN (SELECT pack_id FROM post_pack WHERE run_id IN (SELECT run_id FROM r2b));
DELETE FROM post_test    WHERE pack_id IN (SELECT pack_id FROM post_pack WHERE run_id IN (SELECT run_id FROM r2b));
DELETE FROM post_storage WHERE pack_id IN (SELECT pack_id FROM post_pack WHERE run_id IN (SELECT run_id FROM r2b));
DELETE FROM post_pack    WHERE run_id IN (SELECT run_id FROM r2b);
DELETE FROM sim_run      WHERE run_id IN (SELECT run_id FROM r2b);
COMMIT;
