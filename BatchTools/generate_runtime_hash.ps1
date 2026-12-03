# BatchTools runtime.sha256 產生腳本
# 只包含 runtime/python 目錄下的所有檔案

$baseDir = $PSScriptRoot
$runtimeDir = Join-Path $baseDir "runtime\python"
$outputFile = Join-Path $baseDir "runtime.sha256"

# 清除現有檔案
if (Test-Path $outputFile) { Remove-Item $outputFile }

# 取得所有 runtime/python 下的檔案
Get-ChildItem -Path $runtimeDir -Recurse -File | ForEach-Object {
    $relativePath = $_.FullName.Substring($baseDir.Length + 1).Replace('\', '/')
    $hash = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash.ToLower()
    "{0}  {1}" -f $hash, $relativePath | Out-File -FilePath $outputFile -Append -Encoding UTF8
}

Write-Host "已產生 runtime.sha256，共 $((Get-Content $outputFile).Count) 個檔案"
