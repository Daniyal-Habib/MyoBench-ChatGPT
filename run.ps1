# Native Windows bootstrap. All setup and launch logic is shared with run.sh.
$ErrorActionPreference = "Stop"
$launcher = Join-Path $PSScriptRoot "scripts\run.py"
$localUv = Join-Path $PSScriptRoot ".tools\Scripts\uv.exe"
if (Get-Command py.exe -ErrorAction SilentlyContinue) {
    & py.exe -3 $launcher @args
} elseif (Test-Path -LiteralPath $localUv) {
    & $localUv run --no-project --python 3.12 $launcher @args
} elseif (Get-Command uv.exe -ErrorAction SilentlyContinue) {
    & uv.exe run --no-project --python 3.12 $launcher @args
} elseif (Get-Command python.exe -ErrorAction SilentlyContinue) {
    & python.exe $launcher @args
} else {
    throw "Install Python 3.11-3.13 or uv to run MyoBench."
}
exit $LASTEXITCODE
