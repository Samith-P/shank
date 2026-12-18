$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
python -m venv .venv
if ($LASTEXITCODE) {throw 'Python setup failed'}
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE) {throw 'Dependency installation failed'}
New-Item -ItemType Directory -Path var -Force | Out-Null
$weights = @{
 'tokenizer.json'='D241A60D5E8F04CC1B2B3E9EF7A4921B27BF526D9F6050AB90F9267A1F9E5C66'
 'eng.traineddata'='7D4322BD2A7749724879683FC3912CB542F19906C83BCC1A52132556427170B2'
 'cpu.zip'='73E00267E852E666A6FCE2C3FB7A2603DD1934A37259F3F45C2C1B6983FA605A'
 'qwen.gguf'='74A4DA8C9FDBCD15BD1F6D01D621410D31C6FC00986F5EB687824E7B93D7A9DB'
 'onnx/model_quantized.onnx'='6C9C6101A956D62DFB5E7190C538226C0C5BB9CB27B651234B6DF063EE7DBFE4'
}
foreach ($part in $weights.Keys) {
 $target = Join-Path var (Split-Path -Leaf $part)
 if (!(Test-Path $target)) {
  $url = switch ($part) {
   'eng.traineddata' {'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata'}
   'qwen.gguf' {'https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf'}
   'cpu.zip' {'https://github.com/ggml-org/llama.cpp/releases/download/b6500/llama-b6500-bin-win-cpu-x64.zip'}
   default {"https://huggingface.co/Xenova/bge-small-en-v1.5/resolve/main/$part"}
  }
  curl.exe -fsSL $url -o $target
  if ($LASTEXITCODE) {throw 'Download failed'}
 }
 if ((Get-FileHash $target).Hash -ne $weights[$part]) {throw 'Model checksum mismatch'}
}
if (!(Test-Path var/cpu/llama-cli.exe)) {Expand-Archive -LiteralPath var/cpu.zip -DestinationPath var/cpu}
if (!(Test-Path var/assistant.db)) {
 .\.venv\Scripts\python.exe -m backend.seed
 if ($LASTEXITCODE) {throw 'Seed failed'}
}
