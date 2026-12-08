# -*- coding: utf-8 -*-
"""scada_2b 로컬 백업: 시안 폴더 + 다시 만들 때 필요한 운전 기록 + 로컬 DB 덤프 → 바탕화면(C:) 압축 하나.
SQLite(일지 · 계측 엔진 DB · Grafana)는 파일 복사 대신 백업 기능으로(쓰는 중이어도 온전한 사본)."""
import datetime as dt, hashlib, io, os, shutil, sqlite3, subprocess, sys, zipfile
sys.stdout.reconfigure(encoding="utf-8")
SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # scada_2b
RUNS_DIR = r"D:\seojung\fio_shots"
RUNS = ["v9e", "demo1", "hmi1", "demo1130", "mount3", "spin1", "jr1", "jr2"]
BIN = r"D:\seojung\tools\pg16\pgsql\bin"
STAMP = dt.datetime.now().strftime("%m%d_%H%M")
STAGE = os.path.join(os.environ.get("TEMP", r"C:\Windows\Temp"), f"scada_2b_backup_stage_{STAMP}")   # 임시 폴더에서 모아 압축
DEST_DIR = r"C:\Users\user\Desktop\B조_발표자료_1130\백업"
ZIP = os.path.join(DEST_DIR, f"scada_2b_백업_{STAMP}.zip")


def sqlite_copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    s = sqlite3.connect(f"file:{src}?mode=ro", uri=True)
    d = sqlite3.connect(dst)
    s.backup(d)
    d.execute("PRAGMA journal_mode = DELETE")    # 사본은 파일 하나로
    d.close(); s.close()


count = {"scada_2b": 0, "sqlite": 0, "runs": 0}
# 1. scada_2b (캐시 · 검색 색인 빼고, .db는 백업 기능으로)
for root, dirs, files in os.walk(SRC):
    dirs[:] = [x for x in dirs if x not in ("__pycache__", "unified-search")]
    for f in files:
        sp = os.path.join(root, f)
        rel = os.path.relpath(sp, SRC)
        dp = os.path.join(STAGE, "scada_2b", rel)
        if f.endswith((".db-wal", ".db-shm")):
            continue
        if f.endswith(".db"):
            sqlite_copy(sp, dp); count["sqlite"] += 1
        else:
            os.makedirs(os.path.dirname(dp), exist_ok=True); shutil.copy2(sp, dp); count["scada_2b"] += 1
# 2. 운전 기록(일지를 다시 만들 때 원본)
for n in RUNS:
    for f in (f"serve_{n}.db", f"serve_{n}.log", f"{n}.log", f"{n}_check.txt", f"{n}_run.txt", f"{n}_live.txt", f"{n}_journal.txt", f"{n}_translate.txt"):
        sp = os.path.join(RUNS_DIR, f)
        if not os.path.exists(sp):
            continue
        dp = os.path.join(STAGE, "운전기록", f)
        if f.endswith(".db"):
            sqlite_copy(sp, dp); count["sqlite"] += 1
        else:
            os.makedirs(os.path.dirname(dp), exist_ok=True); shutil.copy2(sp, dp)
        count["runs"] += 1
# 3. 로컬 DB 덤프(pg_restore로 되살림)
os.makedirs(os.path.join(STAGE, "로컬DB"), exist_ok=True)
for db in ("battery", "battery_test"):
    out = os.path.join(STAGE, "로컬DB", f"{db}.dump")
    subprocess.run([os.path.join(BIN, "pg_dump.exe"), "-h", "127.0.0.1", "-p", "5434", "-U", "postgres", "-Fc", "-f", out, db], check=True)
# 4. 읽어보기
io.open(os.path.join(STAGE, "읽어보기.md"), "w", encoding="utf-8").write(f"""# scada_2b 로컬 백업 ({dt.datetime.now():%Y-%m-%d %H:%M})

2B SCADA 시안 + 사건 일지 · 번역기. 팀 합의 전이라 저장소(digital-twin-b)에 커밋하지 않은 것을 이 PC의 다른 드라이브(C: 바탕화면)에 둔 사본.
원본 위치: `D:\\seojung\\digital-twin-b\\scada_2b\\` (저장소 안, untracked)

| 폴더 | 내용 |
|---|---|
| `scada_2b/` | 시안 전체 — schema(09 · 10, 12-01 번호 바뀜) · adapter(일지 기록기 · 번역기 · 설정 · check.py · 단위 시험 · run_live.sh) · grafana(대시보드 4장 · 설정) · outbox(사건 일지, 예전 일지 old1130 · old1201 포함) · DB_정렬_1201.md · test · screens · README |
| `운전기록/` | 일지를 다시 만들 때 쓰는 원본: 실제 PLC 시험 {len(RUNS)}회({' · '.join(RUNS)})의 계측 엔진 DB · 기록, 중계 기록 |
| `로컬DB/` | 로컬 PostgreSQL(포트 5434) battery · battery_test 덤프(pg_dump -Fc) |

SQLite 파일(.db)은 백업 기능으로 만든 온전한 사본(쓰는 중이던 내용까지 한 파일에).

## 되살리기

1. `scada_2b/`를 `D:\\seojung\\digital-twin-b\\scada_2b\\`로 복사
2. `운전기록/`의 파일을 `D:\\seojung\\fio_shots\\`로 복사(같은 이름이 있으면 그대로 두기)
3. 로컬 DB: `createdb -h 127.0.0.1 -p 5434 -U postgres battery` 뒤 `pg_restore -h 127.0.0.1 -p 5434 -U postgres -d battery 로컬DB\\battery.dump` (battery_test도 같음)
   — DB 없이도 됨: battery-db 01~08(06 · 08 꼭) + scada_2b/schema 09 · 10을 실행하고 `py -3.12 adapter/check.py adapter/config_local.toml`(지난 시험을 일지에 옮겨 다시 보냄)
4. 확인: `cd scada_2b/adapter` → `py -3.12 -m unittest test_adapter`(21개 통과) → `py -3.12 check.py config_local.toml --no-load`
""")
# 5. 압축 · 확인값
os.makedirs(DEST_DIR, exist_ok=True)
n_files = 0
with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for root, dirs, files in os.walk(STAGE):
        for f in files:
            p = os.path.join(root, f)
            z.write(p, os.path.relpath(p, STAGE)); n_files += 1
with zipfile.ZipFile(ZIP) as z:
    bad = z.testzip()
h = hashlib.sha256(open(ZIP, "rb").read()).hexdigest()
print(f"압축 {ZIP}")
print(f"  파일 {n_files}개 · {os.path.getsize(ZIP) / 1e6:.1f} MB · 압축 검사 {'이상 없음' if bad is None else '깨진 파일 ' + bad}")
print(f"  scada_2b 일반 파일 {count['scada_2b']} · SQLite 사본 {count['sqlite']} · 운전 기록 {count['runs']} · DB 덤프 2")
print(f"  SHA-256 {h}")
print(f"STAGE={STAGE}")
