# 2B SCADA 시안용 Grafana 실행 (이 PC 127.0.0.1:3301에서만). 2A docs/scada/Start-Grafana.ps1과 같은 방식.
#   기본: 로컬 시험 DB 127.0.0.1:5434 (D:\seojung\tools\pgdata, 비밀번호 없음)
#   팀 공용 DB로 볼 때: -PgUrl 127.0.0.1:5433 (SSH 터널을 먼저 열고, grafana 계정 비밀번호를 물으면 입력)
param(
    [string]$GrafanaHome = 'D:\seojung\tools\grafana\grafana-13.3.1',
    [string]$PgUrl = '127.0.0.1:5434',
    [int]$Port = 3301
)
$ErrorActionPreference = 'Stop'
$exe = Join-Path $GrafanaHome 'bin\grafana.exe'
if (-not (Test-Path -LiteralPath $exe)) { throw "Grafana 없음: $exe" }
$runtime = Join-Path $PSScriptRoot '.local'
New-Item -ItemType Directory -Force (Join-Path $runtime 'logs') | Out-Null
$env:GF_PATHS_DATA = $runtime
$env:GF_PATHS_LOGS = Join-Path $runtime 'logs'
$env:GF_PATHS_PLUGINS = Join-Path $runtime 'plugins'
$env:GF_PATHS_PROVISIONING = Join-Path $PSScriptRoot 'provisioning'
$env:GF_SERVER_HTTP_PORT = [string]$Port
$env:SCADA_2B_DASHBOARDS = Join-Path $PSScriptRoot 'dashboards\2b'
$env:SCADA_PG_URL = $PgUrl
if ($PgUrl -like '*:5434') { $env:SCADA_PG_PASSWORD = 'local' }
elseif (-not $env:SCADA_PG_PASSWORD) {
    $s = Read-Host '팀 DB grafana 계정 비밀번호' -AsSecureString
    $env:SCADA_PG_PASSWORD = [Net.NetworkCredential]::new('', $s).Password
}
Write-Host "2B SCADA 시안: http://127.0.0.1:$Port/d/cellect-2b-main"
& $exe server --homepath $GrafanaHome --config (Join-Path $PSScriptRoot 'grafana.ini')
