# -*- coding: utf-8 -*-
"""사건 일지(outbox) 파일 하나를 기록기(journal.py)와 번역기(translate.py)가 같이 쓴다.
기록기는 events · runs · meta(journal)에 '적기만', 번역기는 sent · failed · meta(translator)에 '보낸 표시만' 한다."""
import json, os, sqlite3, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
OUTBOX = os.path.join(os.path.dirname(HERE), "outbox", "outbox_2b.db")
# 사건 번호 이름공간: 2B 사건 번호는 항상 uuid5(이 값, '<운전 키>/<대상>') — 다시 읽어도, 다시 보내도 같은 번호
NS = uuid.uuid5(uuid.NAMESPACE_URL, "https://github.com/intel7-team2/digital-twin-b#2B")

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (                 -- 사건 일지(우리 말). 한 번 적은 줄은 고치지 않는다
    seq        INTEGER PRIMARY KEY AUTOINCREMENT,   -- 적은 순서(번역기는 이 순서대로 보냄)
    event_id   TEXT NOT NULL UNIQUE,                -- uuid5(NS, '<운전 키>/<키>')
    run_key    TEXT NOT NULL,                       -- '<이름>@<C 인계 시각>' (기록 내용에서 정함 — 파일을 복사해도 같음)
    kind       TEXT NOT NULL,                       -- run.start · pack.handoff · pack.stored · ... (우리 말, 고정)
    pack       INTEGER,                             -- 우리 PLC 팩 번호(101 ...)
    at         TEXT NOT NULL,                       -- 현장 시각(한국 시각, 우리 기록 그대로)
    data       TEXT NOT NULL,                       -- 우리 값(JSON, 단위도 우리 그대로)
    written_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (                   -- 운전 키와 중계 시작 시각(처음 정한 값을 계속 씀)
    run_key   TEXT PRIMARY KEY,
    name      TEXT NOT NULL,
    t0        TEXT NOT NULL,                        -- 중계 시작(한국 시각)
    t0_from   TEXT NOT NULL                         -- 어떻게 정했나(파일 만든 시각 · 운전 중 거꾸로 셈 · 마지막 수정 시각)
);
CREATE TABLE IF NOT EXISTS sent (                   -- 번역기: 보낸 표시(보낼 곳마다 따로)
    dest TEXT NOT NULL, event_id TEXT NOT NULL, sent_at TEXT NOT NULL, note TEXT,
    PRIMARY KEY (dest, event_id)
);
CREATE TABLE IF NOT EXISTS failed (                 -- 번역기: 형식 문제로 못 넣은 사건(설정을 고친 뒤 --retry-failed)
    dest TEXT NOT NULL, event_id TEXT NOT NULL, error TEXT, failed_at TEXT NOT NULL,
    PRIMARY KEY (dest, event_id)
);
CREATE TABLE IF NOT EXISTS meta (                   -- 살아 있음 · 진행 상태(행 하나를 덮어씀 — 쌓지 않음)
    key TEXT PRIMARY KEY, value TEXT NOT NULL
);
"""


def event_id(run_key, key):
    return str(uuid.uuid5(NS, f"{run_key}/{key}"))


def open_outbox(path=OUTBOX):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    c = sqlite3.connect(path, timeout=10)
    c.execute("PRAGMA journal_mode = WAL")   # 기록기 · 번역기가 동시에 열어도 됨
    c.execute("PRAGMA busy_timeout = 10000")
    c.executescript(SCHEMA)
    return c


def put_meta(c, key, value):
    c.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, json.dumps(value, ensure_ascii=False)))
    c.commit()


def get_meta(c, key):
    r = c.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return json.loads(r[0]) if r else None
