$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $root

python -m pip install -r requirements.txt pyinstaller
python packaging\write_default_data.py --output build\installer-data\reghor-dades.json
python -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name RegHor --distpath build\windows --workpath build\windows-work app.py

New-Item -ItemType Directory -Force -Path dist\windows | Out-Null
$compilerPath = (Get-Command ISCC.exe -ErrorAction SilentlyContinue).Source
if (-not $compilerPath) {
    $candidates = @(
        (Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"),
        (Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe")
    )
    $compilerPath = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $compilerPath) {
        throw "Install Inno Setup 6 or add ISCC.exe to PATH."
    }
}
& $compilerPath packaging\windows\RegHor.iss
