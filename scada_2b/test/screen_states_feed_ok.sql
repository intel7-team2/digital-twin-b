-- 화면 시험: 수신 상태를 다시 '방금'으로(수신 끊김 화면에서 되돌리기 · 화면 시험 A · B를 찍기 직전에).
-- 90초가 지나면 '수신 끊김'(v_2b_feed STALE)으로 바뀌므로 찍기 바로 전에 실행(12-01 고친 뒤: 30초마다 '멈춤'으로 깜빡이지 않음).
INSERT INTO collector_health (line, run_id, api_client, started_at, last_poll_at, polls, events, outbox_pending, outbox_dead, upload_backoff_s, detail)
VALUES ('2B', NULL, NULL, now() - interval '12 minutes', now(), 0, 0, 0, 0, 0,
        '{"collector": "screen-test", "journal_run": "screen-test", "journal_following": true}'::jsonb);
