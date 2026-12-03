[CmdletBinding()]
param(
    [string]$MainProject = 'D:\ViberCoding\PDFQuickSign',
    [string]$Version = '0.2.2'
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Plugin = Join-Path $Root 'OutlookIntegration'
$Worker = Join-Path $Plugin 'worker'
$BuildAddin = Join-Path $Plugin 'build_addin'
$Python = Join-Path $MainProject '.build_venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw "找不到主專案建置 Python：$Python"
}
if (Test-Path -LiteralPath $Worker) {
    $resolved = (Resolve-Path -LiteralPath $Worker).Path
    $expected = [IO.Path]::GetFullPath((Join-Path $Root 'OutlookIntegration\worker'))
    if ($resolved -ne $expected -or -not $resolved.EndsWith('OutlookIntegration\worker')) {
        throw "拒絕清理非預期路徑：$resolved"
    }
    Remove-Item -LiteralPath $resolved -Recurse -Force
}

$sourceAddin = Join-Path $MainProject 'outlook_addin'
if (Test-Path -LiteralPath $BuildAddin) {
    $resolvedAddin = (Resolve-Path -LiteralPath $BuildAddin).Path
    $expectedAddin = [IO.Path]::GetFullPath((Join-Path $Root 'OutlookIntegration\build_addin'))
    if ($resolvedAddin -ne $expectedAddin) { throw "拒絕清理非預期路徑：$resolvedAddin" }
    Remove-Item -LiteralPath $resolvedAddin -Recurse -Force
}
Copy-Item -LiteralPath $sourceAddin -Destination $BuildAddin -Recurse
$connectPath = Join-Path $BuildAddin 'Connect.cs'
$connect = [IO.File]::ReadAllText($connectPath, [Text.Encoding]::UTF8)
$oldArgument = '--outlook-job "" + job + ""'
$newArgument = '--plugin-command outlook-integration:manage --plugin-job "" + job + ""'
if (-not $connect.Contains($oldArgument)) { throw '找不到 Outlook 啟動參數，無法建立外掛版本。' }
$connect = $connect.Replace($oldArgument, $newArgument)
[IO.File]::WriteAllText($connectPath, $connect, [Text.UTF8Encoding]::new($true))

$env:PDFQS_MAIN_ROOT = [IO.Path]::GetFullPath($MainProject)
$env:PDFQS_OUTLOOK_ADDIN_ROOT = $BuildAddin
try {
    & $Python (Join-Path $Root 'setup_outlook_plugin.py') build_exe
    if ($LASTEXITCODE -ne 0) { throw "Outlook Worker 建置失敗：$LASTEXITCODE" }
} finally {
    Remove-Item Env:PDFQS_MAIN_ROOT -ErrorAction SilentlyContinue
    Remove-Item Env:PDFQS_OUTLOOK_ADDIN_ROOT -ErrorAction SilentlyContinue
}

$Exe = Join-Path $Worker 'PDFQuickSign.OutlookPlugin.exe'
$Test = & $Exe --self-test | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $Test.ok -ne $true) {
    throw ('Outlook Worker 自我測試失敗：' + ($Test.error | Out-String))
}

& (Join-Path $Root 'Build_Plugin_Runtime.ps1') -PluginPath $Plugin
if ($LASTEXITCODE -ne 0) { throw "runtime 完整性清單建立失敗：$LASTEXITCODE" }

$PackageDirectory = Join-Path $Root 'Release_packages'
New-Item -ItemType Directory -Path $PackageDirectory -Force | Out-Null
$Zip = Join-Path $PackageDirectory ("PDFQuickSign_OutlookIntegration_$Version.zip")
if (Test-Path -LiteralPath $Zip) { Remove-Item -LiteralPath $Zip -Force }
$StageRoot = Join-Path $Root '.package_outlook'
if (Test-Path -LiteralPath $StageRoot) {
    $resolvedStage = (Resolve-Path -LiteralPath $StageRoot).Path
    $expectedStage = [IO.Path]::GetFullPath((Join-Path $Root '.package_outlook'))
    if ($resolvedStage -ne $expectedStage) { throw "拒絕清理非預期路徑：$resolvedStage" }
    Remove-Item -LiteralPath $resolvedStage -Recurse -Force
}
$StagePlugin = Join-Path $StageRoot 'OutlookIntegration'
New-Item -ItemType Directory -Path $StagePlugin -Force | Out-Null
foreach ($Name in @('plugin.json', 'plugin.py', 'runtime-integrity.sha256')) {
    Copy-Item -LiteralPath (Join-Path $Plugin $Name) -Destination (Join-Path $StagePlugin $Name)
}
Copy-Item -LiteralPath $Worker -Destination (Join-Path $StagePlugin 'worker') -Recurse
Compress-Archive -LiteralPath $StagePlugin -DestinationPath $Zip -CompressionLevel Optimal
$Hash = (Get-FileHash -LiteralPath $Zip -Algorithm SHA256).Hash
Write-Host "PACKAGE=$Zip"
Write-Host "SHA256=$Hash"
Write-Host ('SIZE_MB=' + [math]::Round((Get-Item -LiteralPath $Zip).Length / 1MB, 1))
