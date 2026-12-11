# Build a watch face with zeus-cli installed in a local work folder (Windows PowerShell).
# Works where `npm install -g` is not allowed (sandboxes, CI, locked-down machines).
#
#   powershell -ExecutionPolicy Bypass -File build.ps1 -Project <project folder> -WorkDir <work folder>
#
# Same steps as build.sh: local zeus-cli install, copy of the project, `zeus build`.
# Last line "== OK: <zab>" on success.
param(
    [Parameter(Mandatory = $true)][string]$Project,
    [Parameter(Mandatory = $true)][string]$WorkDir
)
$ErrorActionPreference = 'Stop'
$Project = (Resolve-Path $Project).Path
New-Item -ItemType Directory -Force -Path $WorkDir | Out-Null
$WorkDir = (Resolve-Path $WorkDir).Path
$Name = Split-Path $Project -Leaf
$Zeus = Join-Path $WorkDir 'zeus\node_modules\.bin\zeus.cmd'

$NodeMajor = [int](& node -p 'parseInt(process.versions.node)')
if ($NodeMajor -lt 22) { Write-Output "== zeus-cli needs Node 22 or newer (found $(& node -v))"; exit 1 }

if (-not (Test-Path $Zeus)) {
    Write-Output "== installing @zeppos/zeus-cli in $WorkDir\zeus (a few minutes)"
    # Windows PowerShell 5.1 turns every stderr line of a redirected native command into an
    # error record: with 'Stop' the first npm warning would abort the script.
    $ErrorActionPreference = 'Continue'
    & npm install --prefix (Join-Path $WorkDir 'zeus') --cache (Join-Path $WorkDir 'npmcache') --no-audit --no-fund '@zeppos/zeus-cli' *> (Join-Path $WorkDir 'zeus_install.log')
    $ErrorActionPreference = 'Stop'
    if ($LASTEXITCODE -ne 0) { Get-Content (Join-Path $WorkDir 'zeus_install.log') -Tail 20; exit 1 }
}

$Copy = Join-Path $WorkDir "build_$Name"
if (Test-Path $Copy) { Remove-Item -Recurse -Force $Copy }
New-Item -ItemType Directory -Path $Copy | Out-Null
Get-ChildItem -Force $Project | Where-Object { $_.Name -notin @('dist', 'node_modules') } |
    ForEach-Object { Copy-Item -Recurse -Force $_.FullName $Copy }

# zeus refuses appId 0 (the placeholder of new projects): for this test build only, the copy
# gets a temporary id. Publishing needs the real appId from the Zepp Console.
$AppJson = Join-Path $Copy 'app.json'
$App = Get-Content -Raw $AppJson | ConvertFrom-Json
if (-not $App.app.appId) {
    $App.app.appId = 1000001
    # UTF-8 without BOM: zeus rejects a BOM (Windows PowerShell 5 Set-Content would add one)
    [IO.File]::WriteAllText($AppJson, ($App | ConvertTo-Json -Depth 20), (New-Object Text.UTF8Encoding $false))
    Write-Output '== WARNING: appId is 0 in app.json; test build uses 1000001. Set the Zepp Console appId before publishing.'
}

Write-Output "== zeus build in $Copy"
$Log = Join-Path $WorkDir "build_$Name.log"
Push-Location $Copy
$ErrorActionPreference = 'Continue'      # see above: zeus warnings go to stderr
try { & $Zeus build *> $Log; $Status = $LASTEXITCODE } finally { Pop-Location; $ErrorActionPreference = 'Stop' }

Select-String -Path $Log -Pattern 'warn|error|fail|deprecat' | Where-Object { $_.Line -notmatch 'intermediate' } |
    ForEach-Object { $_.Line }
$Zab = Get-ChildItem (Join-Path $Copy 'dist') -Filter *.zab -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($Status -ne 0 -or -not $Zab) {
    Write-Output "== BUILD FAILED (exit $Status). Log: $Log"
    Get-Content $Log -Tail 30
    exit 1
}
Write-Output ("== OK: {0} ({1:N1} MB)" -f $Zab.FullName, ($Zab.Length / 1MB))
