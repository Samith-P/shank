$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python -m venv .venv
if ($LASTEXITCODE) {throw 'Python setup failed'}
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE) {throw 'Dependency installation failed'}
New-Item -ItemType Directory -Path var -Force | Out-Null
$weights = @{
 'tokenizer.json'='D241A60D5E8F04CC1B2B3E9EF7A4921B27BF526D9F6050AB90F9267A1F9E5C66'
 'onnx/model_quantized.onnx'='6C9C6101A956D62DFB5E7190C538226C0C5BB9CB27B651234B6DF063EE7DBFE4'
}
foreach ($part in $weights.Keys) {
 $target = Join-Path var (Split-Path -Leaf $part)
 if (!(Test-Path $target)) {
  Invoke-WebRequest -UseBasicParsing "https://huggingface.co/Xenova/bge-small-en-v1.5/resolve/main/$part" -OutFile $target
 }
 if ((Get-FileHash $target).Hash -ne $weights[$part]) {throw 'Model checksum mismatch'}
}
if (!(Test-Path var/assistant.db)) {
 .\.venv\Scripts\python.exe -m backend.seed
 if ($LASTEXITCODE) {throw 'Seed failed'}
}
