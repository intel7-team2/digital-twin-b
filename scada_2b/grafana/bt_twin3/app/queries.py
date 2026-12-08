# -*- coding: utf-8 -*-
"""2B 디지털 트윈 3판 — 패널 쿼리(refId → SQL). build_twin3_bt.py(Grafana)와 harness.py(로컬 확인)가 같이 씀. 화면은 뷰 SELECT만.
데이터 화면 전용(ST · CH)은 데이터 화면을 볼 때만, 사건 일지(EV)는 평소엔 최근 80건만(첫 화면 '왜 · 직전 신호'용)."""
KST = "AT TIME ZONE 'Asia/Seoul'"


def queries(run="$run_id", view="${view:sqlstring}"):
    data = f"{view} = 'data'"
    ctl = f"{view} = 'ctl'"                     # (12-07) 조작 화면을 볼 때만
    return {
        # 조작 화면: 열린 2B 알람(모든 운전, 확인 버튼용 id · 알람을 만든 사건의 대상) · 원격 조작 기록(event_log, via = scada)
        "CA": f"""SELECT a.id, a.run_id, a.code, a.severity, a.message, a.station_code, coalesce(re.entity_id, '') AS ent,
                         to_char(a.raised_at {KST}, 'MM-DD HH24:MI:SS') AS at, extract(epoch FROM now() - a.raised_at)::int AS age_s,
                         a.acked_at IS NOT NULL AS acked, a.acked_by
                  FROM alarm a JOIN sim_run r USING (run_id) LEFT JOIN event_log re ON re.event_id = a.event_id
                  WHERE r.line = '2B' AND a.cleared_at IS NULL AND {ctl}
                  ORDER BY (a.acked_at IS NULL) DESC, a.severity DESC, a.raised_at DESC LIMIT 8""",
        "CL": f"""SELECT to_char(occurred_at {KST}, 'MM-DD HH24:MI:SS') AS at, payload->>'by' AS who, payload->>'kind' AS kind,
                         CASE WHEN event_type = 'alarm.acked' THEN '알람 확인 · ' || (payload->>'code') ELSE payload->>'label' END AS label,
                         CASE WHEN event_type = 'alarm.acked' THEN '완료' ELSE payload->>'result' END AS result, payload->>'detail' AS detail
                  FROM event_log WHERE source = '2B' AND payload->>'via' = 'scada' AND event_type IN ('hmi.command', 'alarm.acked') AND {ctl}
                  ORDER BY occurred_at DESC LIMIT 12""",
        "N": f"SELECT n.*, f.status AS feed_status, f.age_s AS feed_age FROM v_2b_now n LEFT JOIN v_2b_feed f ON true WHERE n.run_id = {run}",
        "B": f"SELECT kind, loc, what, who, step1, step2, step3, note, meta FROM v_2b_banner WHERE run_id = {run}",
        "L": f"SELECT * FROM v_2b_line_now WHERE run_id = {run}",
        "R": f"""WITH u AS (SELECT rack_slot AS slot, max(storage_temp_c) AS t, bool_or(hot) AS hot FROM v_2b_rack WHERE run_id = {run} GROUP BY 1),
                   o AS (SELECT s.rack_slot AS slot, string_agg(p.plc_no::text, ',' ORDER BY p.plc_no) AS packs
                         FROM post_storage s JOIN v_2b_pack_now p USING (pack_id)
                         WHERE p.run_id = {run} AND p.loc = '2B-RACK' AND s.retrieved_at IS NULL GROUP BY 1)
                 SELECT n AS slot, u.t, coalesce(u.hot, false) AS hot, o.packs
                 FROM generate_series(1, 24) n LEFT JOIN u ON u.slot = n LEFT JOIN o ON o.slot = n ORDER BY n""",
        "T": f"""SELECT pack_id, plc_no, pack_type, station_code, attempt, dv_mv, ir_mohm, temp_c, verdict_name, dv_ratio, ir_ratio, temp_ratio,
                        to_char(measured_at {KST}, 'HH24:MI:SS') AS at FROM v_2b_test WHERE run_id = {run} ORDER BY measured_at""",
        "A": f"SELECT shape, at_kst, text, state, ack, unacked FROM v_2b_alarm_list WHERE run_id = {run} ORDER BY unacked DESC, raised_at DESC",
        "P": f"""SELECT p.pack_id, p.plc_no, p.pack_type, to_char(p.registered_at {KST}, 'HH24:MI:SS') AS reg, r.result, r.ng_cause, r.out_station,
                        to_char(r.out_at {KST}, 'HH24:MI:SS') AS out_at, n.loc, lt.to_storage_s, lt.storage_s, lt.to_test_s, lt.test_s, lt.to_out_s, lt.lead_s
                 FROM post_pack p LEFT JOIN post_result r USING (pack_id) LEFT JOIN v_2b_pack_now n USING (pack_id)
                 LEFT JOIN v_2b_pack_leadtime lt USING (pack_id)
                 WHERE p.run_id = {run} ORDER BY p.plc_no""",
        "TL": f"""SELECT pack_id, step, stage, station_code, detail, to_char(at {KST}, 'HH24:MI:SS') AS at
                  FROM v_2b_pack_timeline WHERE run_id = {run} ORDER BY pack_id, at, step""",
        "C": """SELECT DISTINCT ON (pack_type) pack_type, dv_warn_mv, dv_ng_mv, ir_warn_uohm, ir_ng_uohm, temp_ng_x10, storage_hot_x10, retest_limit
                FROM post_criteria ORDER BY pack_type, valid_from DESC""",
        # 데이터 화면(주제별 보기)용 원본에 가까운 표
        "ST": f"""SELECT plc_no, pack_id, rack_slot, rack_col, rack_row, to_char(stored_at {KST}, 'HH24:MI:SS') AS stored, to_char(retrieved_at {KST}, 'HH24:MI:SS') AS retrieved,
                         dwell_s, storage_temp_c, hot FROM v_2b_rack WHERE run_id = {run} AND {data} ORDER BY stored_at""",
        "EV": f"""SELECT * FROM (SELECT seq, event_type, station_code, entity_id, to_char(occurred_at {KST}, 'HH24:MI:SS') AS at,
                         round(extract(epoch FROM received_at - occurred_at)::numeric, 1) AS lag_s, left(payload::text, 140) AS payload
                  FROM event_log WHERE source = '2B' AND run_id = {run} ORDER BY seq DESC LIMIT CASE WHEN {data} THEN NULL ELSE 80 END) _e ORDER BY seq""",
        "CH": f"""SELECT id, to_char(reported_at {KST}, 'HH24:MI:SS') AS at, polls, events, lost, outbox_pending, outbox_dead,
                         round(extract(epoch FROM reported_at - last_poll_at))::int AS journal_lag_s, detail->>'collector' AS collector
                  FROM collector_health WHERE line = '2B' AND run_id = {run} AND {data} ORDER BY reported_at DESC LIMIT 80""",
        "F": f"""SELECT run_id, '운전 #' || run_id || ' · ' || to_char(started_at {KST}, 'MM-DD HH24:MI') || ' 시작 · 씬 ' || coalesce(scene_version, '')
                        || ' · 래더 ' || coalesce(ladder_version, '') AS info, to_char(started_at {KST}, 'MM-DD HH24:MI') AS started,
                        scene_version, ladder_version, purpose
                 FROM sim_run WHERE run_id = {run}""",
    }
