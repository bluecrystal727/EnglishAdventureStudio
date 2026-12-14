param([string]$PythonPath)
$ErrorActionPreference = 'Stop'
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$python = if ($PythonPath) { (Resolve-Path -LiteralPath $PythonPath).Path }
          elseif ($env:VIRTUAL_ENV) { Join-Path $env:VIRTUAL_ENV 'Scripts\python.exe' }
          elseif (Get-Command python.exe -ErrorAction SilentlyContinue) { (Get-Command python.exe).Source }
          else { Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' }
$build = Join-Path $root 'work\studio-packaging'
$tools = Join-Path $build 'tools'
if (-not (Test-Path (Join-Path $tools 'PyInstaller'))) {
    & $python -m pip install --target $tools --only-binary=:all: 'pyinstaller==6.22.3'
    if ($LASTEXITCODE) { throw 'Unable to provision PyInstaller' }
}
$previous = $env:PYTHONPATH
$cache = $env:PYINSTALLER_CONFIG_DIR
try {
    $env:PYTHONPATH = "$tools;$(Join-Path $root 'work\voice-deps')"
    $env:PYINSTALLER_CONFIG_DIR = Join-Path $build 'cache'
    & $python -m PyInstaller --noconfirm --distpath $PSScriptRoot --workpath (Join-Path $build 'build') (Join-Path $PSScriptRoot 'Studio.spec')
    if ($LASTEXITCODE) { throw 'Studio build failed' }
    $program = Join-Path $PSScriptRoot 'EnglishAdventureStudio.exe'
    $test = Start-Process -FilePath $program -ArgumentList '--self-test' -WindowStyle Hidden -Wait -PassThru
    $log = Join-Path ([IO.Path]::GetTempPath()) 'EnglishAdventureStudio-check.txt'
    if (Test-Path -LiteralPath $log) { Get-Content -LiteralPath $log }
    if ($test.ExitCode -ne 0) { throw "Packaged self-test failed with exit code $($test.ExitCode)" }
    Get-Item -LiteralPath $program | Select-Object Name, Length
} finally {
    $env:PYTHONPATH = $previous
    $env:PYINSTALLER_CONFIG_DIR = $cache
}
