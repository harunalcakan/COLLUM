$ErrorActionPreference = 'Stop'
$version = '24.3.4'
$assetName = "mesa3d-$version-release-msvc.7z"
$expectedUrl = "https://github.com/pal1000/mesa-dist-win/releases/download/$version/$assetName"
$expectedHash = '7ebc711ad1896ac88ab21e142f1017f8ff035f0f342bdb72fbb5e2eb881ba363'
$root = Join-Path $env:RUNNER_TEMP "collum-mesa-$version"
New-Item -ItemType Directory -Path $root -Force | Out-Null
$archive = Join-Path $root $assetName
Invoke-WebRequest -Uri $expectedUrl -OutFile $archive
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $archive).Hash.ToLowerInvariant()
if ($hash -ne $expectedHash) { throw 'Mesa archive SHA256 mismatch' }
Write-Host 'Pinned Mesa SHA256 verified.'
Write-Host "Mesa $version SHA256: $hash"
$extract = Join-Path $root 'extracted'
New-Item -ItemType Directory -Path $extract -Force | Out-Null
$seven = Get-Command 7z.exe -ErrorAction SilentlyContinue
if ($seven) { $sevenPath = $seven.Source }
else { $sevenPath = Join-Path $env:ProgramFiles '7-Zip\7z.exe' }
if (-not (Test-Path -LiteralPath $sevenPath)) { throw '7-Zip not found' }
& $sevenPath x $archive "-o$extract" -y | Out-Host
if ($LASTEXITCODE -ne 0) { throw "7-Zip exit code $LASTEXITCODE" }
$dlls = @(Get-ChildItem -LiteralPath $extract -Recurse -File -Filter 'osmesa.dll' |
    Where-Object { $_.FullName -match '[\\/]x64[\\/]' })
if ($dlls.Count -ne 1) { throw "Expected one x64 osmesa.dll, found $($dlls.Count)" }
$dir = $dlls[0].Directory.FullName
Write-Host "OSMesa x64 directory: $dir"
$dir | Out-File -FilePath $env:GITHUB_PATH -Encoding utf8 -Append
'VTK_DEFAULT_OPENGL_WINDOW=vtkOSOpenGLRenderWindow' | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
'VTK_FORCE_MSAA=0' | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
