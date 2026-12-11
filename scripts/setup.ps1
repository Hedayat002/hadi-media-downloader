$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
Get-Command ffmpeg, ffprobe | Out-Null
python -m venv .venv
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
npm ci --prefix frontend
exit $LASTEXITCODE
