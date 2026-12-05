$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$out = Join-Path $env:USERPROFILE "COLLUM_windows_evidence_$stamp"
New-Item -ItemType Directory -Path $out -Force | Out-Null
$venv = Join-Path $env:LOCALAPPDATA "COLLUM\validation-rc7"
$py = Join-Path $venv "Scripts\python.exe"
$results = @()
function Run-Step($name, $exe, $arguments) {
    $log = Join-Path $out "$name.log"
    Write-Host "Running $name ..."
    $oldPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $exe @arguments 2>&1 | ForEach-Object { $_.ToString() } | Tee-Object -FilePath $log | Out-Host
        $code = $LASTEXITCODE
    } finally { $ErrorActionPreference = $oldPreference }
    $script:results += [pscustomobject]@{step=$name;exit_code=$code}
    return $code
}
try {
    if (!(Test-Path $py)) {
        $r = Run-Step "venv" "py" @("-3.12", "-m", "venv", $venv)
        if ($r -ne 0) { throw "Python 3.12 with Tk and the py launcher is required." }
    }
    $r = Run-Step "install" $py @("-m", "pip", "install", "-r", "requirements-validation.txt")
    if ($r -ne 0) { throw "Dependency installation failed; see log." }
    $r = Run-Step "environment" $py @("-m","pip","freeze")
    $hashes = Get-ChildItem -Recurse -File -Filter *.py | Sort-Object FullName | ForEach-Object { [pscustomobject]@{path=$_.FullName.Substring($PSScriptRoot.Length+1).Replace('\','/');sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLower()} }
    $hashes | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 (Join-Path $out "source_hashes.json")
    $r = Run-Step "regression" $py @("run_validation_native.py")
    if (Test-Path "local_validation") { Copy-Item "local_validation" $out -Recurse -Force }
    $r = Run-Step "grs_independent" $py @("validation/graphsene_independent.py","--out",(Join-Path $out "grs_independent"),"--require-spglib")
    $r = Run-Step "grs_export" $py @("validation/graphsene_export_audit.py","--out",(Join-Path $out "grs_export"))
    $r = Run-Step "native_smoke" $py @("validation/native_smoke.py","--out",(Join-Path $out "native_evidence"))
} catch {
    $_.ToString() | Set-Content -Encoding UTF8 (Join-Path $out "error.txt")
    Write-Warning $_.ToString()
} finally {
    ConvertTo-Json -InputObject @($results) -Depth 4 | Set-Content -Encoding UTF8 (Join-Path $out "status.json")
    Compress-Archive -Path "$out\*" -DestinationPath "$out.zip" -Force
    Write-Host "Evidence: $out.zip"
}
if ((Test-Path (Join-Path $out "error.txt")) -or @($results | Where-Object {$_.exit_code -ne 0}).Count -gt 0) { exit 1 }
