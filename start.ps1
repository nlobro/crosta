# Запускайте из PowerShell: .\start.ps1
Set-Location -LiteralPath $PSScriptRoot
$pizzaPython = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pizzaPython)) {
    Write-Host 'Сначала создайте окружение: py -3.12 -m venv .venv'
    Write-Host 'Затем установите зависимости: .\.venv\Scripts\python.exe -m pip install -r requirements.txt'
    exit 1
}
& $pizzaPython -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
