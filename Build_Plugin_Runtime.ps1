param(
    [Parameter(Mandatory=$true)]
    [string]$PluginPath
)

$ErrorActionPreference = 'Stop'
$plugin = [IO.Path]::GetFullPath($PluginPath)
$manifestPath = Join-Path $plugin 'plugin.json'
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
    throw '找不到 plugin.json。'
}
$manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$runtime = $manifest.runtime
if ($null -eq $runtime -or $runtime.mode -eq 'host') {
    throw 'host 模式沒有私人 runtime，不需產生完整性清單。'
}
$integrityName = [string]$runtime.integrity
if (-not $integrityName -or [IO.Path]::IsPathRooted($integrityName) -or $integrityName.Contains('..')) {
    throw 'runtime.integrity 路徑無效。'
}
$files = @()
if ($runtime.mode -eq 'worker') {
    $workerPath = Join-Path $plugin ([string]$runtime.worker)
    $files += Get-ChildItem -LiteralPath (Split-Path -Parent $workerPath) -File -Recurse -Force
} elseif ($runtime.mode -eq 'bundled') {
    foreach ($relativeRoot in @($runtime.python_paths) + @($runtime.dll_paths)) {
        $runtimeRoot = [IO.Path]::GetFullPath((Join-Path $plugin ([string]$relativeRoot)))
        if (-not $runtimeRoot.StartsWith($plugin + [IO.Path]::DirectorySeparatorChar,
                [StringComparison]::OrdinalIgnoreCase)) {
            throw 'runtime 路徑超出外掛資料夾。'
        }
        $files += Get-ChildItem -LiteralPath $runtimeRoot -File -Recurse -Force
    }
} else {
    throw '不支援的 runtime.mode。'
}
$lines = foreach ($file in $files | Sort-Object FullName -Unique) {
    $full = [IO.Path]::GetFullPath($file.FullName)
    if (-not $full.StartsWith($plugin + [IO.Path]::DirectorySeparatorChar,
            [StringComparison]::OrdinalIgnoreCase)) {
        throw 'runtime 檔案超出外掛資料夾。'
    }
    $relative = $full.Substring($plugin.Length + 1).Replace('\', '/')
    $hash = (Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLowerInvariant()
    $hash + '  ' + $relative
}
if (-not $lines) { throw 'runtime 沒有可驗證檔案。' }
$destination = Join-Path $plugin $integrityName
[IO.File]::WriteAllLines($destination, $lines, [Text.UTF8Encoding]::new($false))
Write-Host ('已建立：' + $destination)
Write-Host ('檔案數：' + @($lines).Count)
