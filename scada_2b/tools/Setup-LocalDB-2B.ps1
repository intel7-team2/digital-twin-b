# 2B SCADA 로컬 시험 DB 만들기 (12-08, 다른 PC에서 받아서 바로 띄우기용)
#   battery-db 표(01~10) → 2B 표(11) · 뷰(12) → 화면 개발용 가짜 운전 5회(52팩)까지 넣음. 공용 DB에는 아무것도 하지 않음.
#   준비: PostgreSQL 16 bin 폴더(psql · initdb · pg_ctl), battery-db 저장소를 받은 폴더(intel7-team2/battery-db)
# 쓰는 법(PowerShell):
#   새 DB 폴더를 만들어 5434 포트로 띄우고 채움:
#     powershell -ExecutionPolicy Bypass -File scada_2b\tools\Setup-LocalDB-2B.ps1 -PgBin C:\pgsql\bin -BatteryDb C:\work\battery-db -DataDir C:\work\pgdata_2b
#   이미 떠 있는 로컬 PostgreSQL(127.0.0.1, postgres 계정 · 비밀번호 없음 접속)에 넣음: -DataDir 빼고 -Port만
# 다 되면: grafana\Start-Grafana-2B.ps1 → http://127.0.0.1:3301/d/cellect-2b-main
# 여러 번 실행해도 됨: battery-db 표가 이미 있으면 건너뛰고, 2B 표 · 뷰는 다시 써도 되고, 가짜 운전은 없을 때만 넣음
param(
    [string]$PgBin = $(if ($env:PG_BIN) { $env:PG_BIN } elseif (Get-Command psql -ErrorAction SilentlyContinue) { Split-Path (Get-Command psql).Source } else { 'D:\seojung\tools\pg16\pgsql\bin' }),
    [string]$BatteryDb = $(if ($env:BATTERY_DB_REPO) { $env:BATTERY_DB_REPO } else { Join-Path (Split-Path (Split-Path (Split-Path $PSScriptRoot))) 'battery-db' }),
    [int]$Port = 5434,
    [string]$DataDir = '',
    [switch]$NoFake
)
$ErrorActionPreference = 'Stop'
$psql = Join-Path $PgBin 'psql.exe'
if (-not (Test-Path -LiteralPath $psql)) { throw "psql 없음: $psql  (-PgBin에 PostgreSQL bin 폴더를 주세요)" }
$schema = Join-Path $BatteryDb 'schema'
if (-not (Test-Path -LiteralPath (Join-Path $schema '08_event_projection.sql'))) {
    throw "battery-db 표 파일이 없음: $schema  (battery-db 저장소를 받은 폴더를 -BatteryDb로 주세요)"
}
$root = Split-Path $PSScriptRoot      # scada_2b
$env:PGCLIENTENCODING = 'UTF8'

if ($DataDir) {
    if (-not (Test-Path -LiteralPath (Join-Path $DataDir 'PG_VERSION'))) {
        Write-Host "새 DB 폴더 만들기: $DataDir"
        & (Join-Path $PgBin 'initdb.exe') -D $DataDir -U postgres -A trust -E UTF8 --locale=C | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "initdb 실패" }
    }
    & (Join-Path $PgBin 'pg_ctl.exe') -D $DataDir status | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "DB 띄우기: 127.0.0.1:$Port"
        # 따로 띄움(핸들을 물려주지 않음): 같은 창에서 띄우면 떠 있는 postgres가 이 스크립트의 출력 통로를 쥐고 있어
        # 스크립트가 끝나지 않음(12-08 시험에서 두 번 확인 — 파이프 · 파일로 돌려도 같음)
        $log = Join-Path $DataDir 'pg.log'
        $p = Start-Process -FilePath (Join-Path $PgBin 'pg_ctl.exe') -WindowStyle Hidden -PassThru `
             -ArgumentList @('-D', "`"$DataDir`"", '-o', "`"-p $Port -c listen_addresses=127.0.0.1`"", '-l', "`"$log`"", '-w', 'start')
        $p.WaitForExit()
        if ($p.ExitCode -ne 0) { throw "DB 시작 실패 — $log" }
    }
}

$env:PGOPTIONS = '-c client_min_messages=warning'   # NOTICE(…skipping 등)는 안 보이게
# psql이 stderr에 쓰는 문구를 PowerShell 5.1이 오류로 바꾸지 않게, psql 부를 때만 Continue로(성패는 종료 코드로 봄)
function Q([string]$user, [string]$db, [string]$sql) {
    $ErrorActionPreference = 'Continue'
    $out = $sql | & $psql -X -q -A -t -v ON_ERROR_STOP=1 -h 127.0.0.1 -p $Port -U $user -d $db 2>&1
    if ($LASTEXITCODE -ne 0) { throw "SQL 실패($user@$db): $out" }
    return ($out | Out-String).Trim()
}
function F([string]$user, [string]$file) {
    $ErrorActionPreference = 'Continue'
    $out = & $psql -X -q -v ON_ERROR_STOP=1 -h 127.0.0.1 -p $Port -U $user -d battery -f $file 2>&1
    if ($LASTEXITCODE -ne 0) { throw "실패: $file`n$out" }
    Write-Host "  넣음: $(Split-Path -Leaf $file)"
}

# 1) 표 주인 battery · DB battery (공용 서버와 같게 — 08 트리거 함수가 battery 권한으로 표를 읽음)
Q postgres postgres "DO `$`$BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='battery') THEN CREATE ROLE battery LOGIN; END IF; END`$`$;" | Out-Null
if (-not (Q postgres postgres "SELECT 1 FROM pg_database WHERE datname='battery'")) { Q postgres postgres "CREATE DATABASE battery OWNER battery ENCODING 'UTF8' TEMPLATE template0" | Out-Null }
Q postgres postgres "ALTER ROLE battery CREATEROLE" | Out-Null          # 04 · 11의 역할 만들기용, 끝나면 되돌림
try {
    # 2) battery-db 01~10
    if ((Q battery battery "SELECT to_regclass('public.station') IS NOT NULL") -eq 't') {
        # 01~04는 다시 넣을 수 없는 파일(있으면 오류)이라, 이미 있으면 끝(10번)까지 들어갔는지만 봄
        if ((Q battery battery "SELECT to_regprocedure('project_2a_lane_box()') IS NOT NULL OR EXISTS (SELECT 1 FROM pg_proc WHERE proname = 'project_2a_lane_box')") -ne 't') {
            throw "battery-db 표가 일부만 들어 있음(10번까지 안 감). DB 'battery'를 지우고(DROP DATABASE battery) 다시 실행하거나, 빠진 파일을 직접 넣어 주세요"
        }
        Write-Host "battery-db 표가 이미 있음 → 건너뜀"
    } else {
        Write-Host "battery-db 표 넣기 ($schema)"
        Get-ChildItem -LiteralPath $schema -Filter '*.sql' | Where-Object { $_.Name -match '^\d\d_' } | Sort-Object Name | ForEach-Object { F battery $_.FullName }
    }
    # 3) 2B 표 · 뷰(여러 번 넣어도 됨)
    Write-Host "2B 표 · 뷰 넣기"
    F battery (Join-Path $root 'schema\11_2b.sql')
    F battery (Join-Path $root 'schema\12_2b_views.sql')
} finally {
    Q postgres postgres "ALTER ROLE battery NOCREATEROLE" | Out-Null
}
# 4) Grafana 데이터 소스 계정(Start-Grafana-2B.ps1이 로컬 5434면 비밀번호 'local'을 씀. trust 접속이면 쓰이지 않음)
Q postgres battery "ALTER ROLE grafana PASSWORD 'local'" | Out-Null

# 5) 화면 개발용 가짜 운전(우리 GX 시뮬레이터 연동 시험 5회 · 52팩에서 옮긴 것)
if (-not $NoFake) {
    $n = Q battery battery "SELECT count(*) FROM sim_run WHERE line = '2B' AND purpose = 'fake'"
    if ([int]$n -gt 0) { Write-Host "가짜 운전이 이미 $n 회 있음 → 건너뜀" }
    else { Write-Host "가짜 운전 넣기"; F battery (Join-Path $root 'test\fake_2b_runs.sql') }
}
$k = Q battery battery "SELECT count(*) FROM v_2b_run_kpi"
Write-Host "끝: 127.0.0.1:$Port / battery · 2B 운전 $k 회가 화면에 보임 → grafana\Start-Grafana-2B.ps1"
