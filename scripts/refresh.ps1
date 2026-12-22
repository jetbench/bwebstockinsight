<#
.SYNOPSIS
  시장 데이터를 새로 받아 단일 HTML 을 만든다. 저장소 작업 트리는 건드리지 않는다.

.DESCRIPTION
  저장소의 .venv 파이썬으로 scripts/fetch_data.py -> scripts/build.py 를 실행해
  OutDir 에 markets.json 과 index.html 을 쓴다. 템플릿·일정표는 이 스크립트가 들어 있는
  저장소의 index.template.html, config/refresh_schedule.json 을 그대로 쓴다.
  성공하면 마지막 줄에 요약 JSON 을 출력하고 종료 코드 0, 실패하면 0이 아닌 종료 코드.

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\refresh.ps1
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\refresh.ps1 -OutDir D:\bwsi\out
#>
param(
    [string]$OutDir = (Join-Path $env:LOCALAPPDATA 'bwebstockinsight\out')
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$python = Join-Path $repo '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    $python = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $python) {
        [Console]::Error.WriteLine("python 을 찾을 수 없습니다 (.venv 또는 PATH)")
        exit 2
    }
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$OutDir = (Resolve-Path $OutDir).Path
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONDONTWRITEBYTECODE = '1'   # 저장소에 __pycache__ 를 만들지 않게

& $python (Join-Path $repo 'scripts\fetch_data.py') --out-dir $OutDir
if ($LASTEXITCODE -ne 0) {
    [Console]::Error.WriteLine("fetch_data.py 실패 (종료 코드 $LASTEXITCODE)")
    exit 3
}

$dataPath = Join-Path $OutDir 'markets.json'
& $python (Join-Path $repo 'scripts\build.py') --data $dataPath --out-dir $OutDir
if ($LASTEXITCODE -ne 0) {
    [Console]::Error.WriteLine("build.py 실패 (종료 코드 $LASTEXITCODE)")
    exit 4
}

try {
    $d = Get-Content -Raw -Encoding UTF8 $dataPath | ConvertFrom-Json
    $failed = @($d.markets | Where-Object { $_.error } | ForEach-Object { $_.symbol })
    $summary = [ordered]@{
        ok          = $true
        index       = (Join-Path $OutDir 'index.html')
        generatedAt = $d.generatedAt
        markets     = [ordered]@{ ok = $d.okCount; fail = $d.failCount; failed = $failed }
        events      = @($d.calendar.events).Count
        calendarError = $d.calendar.error
        stocks      = @($d.stocks).Count
        krFlow      = [bool]($d.krFlow -and $d.krFlow.markets -and -not $d.krFlow.error)
    }
    $json = $summary | ConvertTo-Json -Compress -Depth 5
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    [Console]::Out.WriteLine($json)
    exit 0
}
catch {
    [Console]::Error.WriteLine("요약 생성 실패: $($_.Exception.Message)")
    exit 5
}
