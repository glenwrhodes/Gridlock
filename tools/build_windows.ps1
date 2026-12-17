# Builds the Windows version of Gridlock and packs it into a zip.
#
#   pwsh tools/build_windows.ps1
#
# Needs Python with the packages in requirements.txt and PyInstaller.
# Output: dist/Gridlock-windows.zip, holding a Gridlock folder with Gridlock.exe and
# everything it needs (Python, pygame-ce and its fonts). No Python is needed to run it.
#
# Copyright (c) 2026 Tiny Moosh Games Inc.

$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)

foreach ($old in 'build', 'dist') {
    if (Test-Path $old) { Remove-Item -Recurse -Force $old }
}

# --windowed: no console window opens behind the sim.
# --collect-submodules gridlock: main.py imports the package inside functions.
python -m PyInstaller --noconfirm --clean --windowed --name Gridlock `
    --collect-submodules gridlock main.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }

if (-not (Test-Path 'dist/Gridlock/Gridlock.exe')) { throw 'PyInstaller did not produce dist/Gridlock/Gridlock.exe' }
Copy-Item README.md 'dist/Gridlock/README.md'

$zip = 'dist/Gridlock-windows.zip'
Compress-Archive -Path 'dist/Gridlock' -DestinationPath $zip
$size = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host "Built $zip ($size MB)"
