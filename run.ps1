Set-Location $PSScriptRoot
$runtime = if (Test-Path .venv/Scripts/python.exe) {'.\.venv\Scripts\python.exe'} else {'python'}
& $runtime -m uvicorn backend.app:app --host 127.0.0.1 --port 8791 --no-access-log
