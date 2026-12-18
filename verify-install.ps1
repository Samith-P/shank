$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$trial = New-Item -ItemType Directory -Path (Join-Path var ("trial-" + [guid]::NewGuid().ToString('N')))
Write-Output $trial.FullName
foreach ($name in @('backend','frontend','tests','requirements.txt','setup.ps1','pytest.ini')) {
 Copy-Item -LiteralPath $name -Destination $trial.FullName -Recurse
}
New-Item -ItemType Directory -Path "$trial/data","$trial/var" | Out-Null
Copy-Item data/facts.yaml -Destination "$trial/data"
Copy-Item data/cases.yaml -Destination "$trial/data"
foreach ($file in @('cpu.zip','eng.traineddata','tokenizer.json','model_quantized.onnx','qwen.gguf')) {
 Copy-Item -LiteralPath "var/$file" -Destination "$trial/var"
}
& "$trial/setup.ps1"
Set-Location $trial.FullName
& .\.venv\Scripts\python.exe -m pytest -q
if ($LASTEXITCODE) {throw 'Clean install test failed'}
