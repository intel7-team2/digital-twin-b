-- 수신 끊김 화면 보기: 화면 시험 수신 상태 행(최근 것 모두)을 100초 전으로 — 번역기가 100초 전에 멈춘 것처럼(06 v_collector_status 끊김 기준 90초).
-- 되돌리기: screen_states_feed_ok.sql. (진짜 번역기가 돌고 있으면 그 행이 최신이라 끊김으로 안 보임 — 화면 시험 전용)
UPDATE collector_health SET reported_at = now() - interval '100 seconds', last_poll_at = now() - interval '102 seconds'
WHERE line = '2B' AND detail->>'collector' = 'screen-test' AND reported_at > now() - interval '100 seconds';
