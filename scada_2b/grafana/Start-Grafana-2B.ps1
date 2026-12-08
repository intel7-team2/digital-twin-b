# 2B SCADA 시안용 Grafana 실행 (이 PC 127.0.0.1:3301에서만). 2A docs/scada/Start-Grafana.ps1과 같은 방식.
#   기본: 로컬 시험 DB 127.0.0.1:5434 (scada_2b/tools/Setup-LocalDB-2B.ps1로 만든 DB, grafana 계정 비밀번호 'local')
#   팀 공용 DB로 볼 때: -PgUrl 127.0.0.1:5433 (SSH 터널을 먼저 열고, grafana 계정 비밀번호를 물으면 입력)
#   다른 PC: Grafana 압축을 푼 폴더를 -GrafanaHome으로 주거나 환경 변수 GRAFANA_HOME에 넣음
#   -CheckOnly: Grafana · 플러그인 · 대시보드 폴더만 점검하고 끝냄(서버를 띄우지 않음)
param(
    [string]$GrafanaHome = $(if ($env:GRAFANA_HOME) { $env:GRAFANA_HOME } else { 'D:\seojung\tools\grafana\grafana-13.3.1' }),
    [string]$PgUrl = '127.0.0.1:5434',
    [int]$Port = 3301,
    [switch]$CheckOnly
)
$ErrorActionPreference = 'Stop'
$exe = Join-Path $GrafanaHome 'bin\grafana.exe'
if (-not (Test-Path -LiteralPath $exe)) {
    throw "Grafana 없음: $exe`n  grafana.com에서 Windows zip(13.x)을 받아 풀고 -GrafanaHome <폴더> 또는 환경 변수 GRAFANA_HOME으로 알려 주세요."
}
$runtime = Join-Path $PSScriptRoot '.local'
$plugins = Join-Path $runtime 'plugins'
New-Item -ItemType Directory -Force (Join-Path $runtime 'logs'), $plugins | Out-Null

# 트윈 3판(cellect-2b-twin3)은 Business Text 패널 플러그인을 씀. 저장소에는 넣지 않으므로(.local) 없으면 여기서 받음
$need = 'marcusolsson-dynamictext-panel'
if (-not (Test-Path -LiteralPath (Join-Path $plugins "$need\plugin.json"))) {
    if ($CheckOnly) { Write-Host "플러그인 없음: $need (그냥 실행하면 받아서 설치합니다)" }
    else {
        Write-Host "플러그인 설치: $need → $plugins (grafana.com에서 받음, 처음 한 번)"
        & $exe cli --homepath $GrafanaHome --pluginsDir $plugins plugins install $need
        if ($LASTEXITCODE -ne 0) { throw "플러그인 설치 실패($LASTEXITCODE). 인터넷이 막혀 있으면 다른 PC에서 받은 $need 폴더를 $plugins 안에 넣어 주세요." }
    }
} else { Write-Host "플러그인 있음: $need" }

$dash = Join-Path $PSScriptRoot 'dashboards\2b'
if ($CheckOnly) {
    Write-Host "Grafana: $exe"
    Write-Host ("대시보드: {0}개 ({1})" -f @(Get-ChildItem -LiteralPath $dash -Filter *.json).Count, $dash)
    Write-Host "DB: $PgUrl · 포트 $Port"
    return
}
$env:GF_PATHS_DATA = $runtime
$env:GF_PATHS_LOGS = Join-Path $runtime 'logs'
$env:GF_PATHS_PLUGINS = $plugins
$env:GF_PATHS_PROVISIONING = Join-Path $PSScriptRoot 'provisioning'
$env:GF_SERVER_HTTP_PORT = [string]$Port
$env:SCADA_2B_DASHBOARDS = $dash
$env:SCADA_PG_URL = $PgUrl
if ($PgUrl -like '*:5434') { $env:SCADA_PG_PASSWORD = 'local' }
elseif (-not $env:SCADA_PG_PASSWORD) {
    $s = Read-Host '팀 DB grafana 계정 비밀번호' -AsSecureString
    $env:SCADA_PG_PASSWORD = [Net.NetworkCredential]::new('', $s).Password
}
Write-Host "2B SCADA 시안: http://127.0.0.1:$Port/d/cellect-2b-main"
& $exe server --homepath $GrafanaHome --config (Join-Path $PSScriptRoot 'grafana.ini')
