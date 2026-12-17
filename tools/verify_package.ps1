# Proves the packed zip works on its own.
#
#   pwsh tools/verify_package.ps1 [-Zip dist/Gridlock-windows.zip]
#
# Unzips it into a new empty folder outside the repo, then runs the packaged program from
# there without a window: check mode (must exit 0), a few frames (must be real PNG files)
# and a tiny --sweep (proves the worker processes start in the packaged exe and the chart
# is written). Any failure, or a run that hangs, ends this script with a non-zero exit code.
#
# Copyright (c) 2026 Tiny Moosh Games Inc.

param([string]$Zip = 'dist/Gridlock-windows.zip')

$ErrorActionPreference = 'Stop'
$Zip = (Resolve-Path $Zip).Path
$folder = Join-Path ([IO.Path]::GetTempPath()) ("gridlock-verify-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory $folder | Out-Null
Write-Host "Unzipping $Zip into $folder"
Expand-Archive -Path $Zip -DestinationPath $folder

$exe = Join-Path $folder 'Gridlock/Gridlock.exe'
if (-not (Test-Path $exe)) { throw "The zip does not contain Gridlock/Gridlock.exe" }

function Invoke-Packaged([string[]]$Arguments, [int]$TimeoutSeconds = 300) {
    $out = Join-Path $folder 'stdout.txt'
    $err = Join-Path $folder 'stderr.txt'
    Write-Host "Running Gridlock.exe $($Arguments -join ' ')"
    $process = Start-Process -FilePath $exe -ArgumentList $Arguments -WorkingDirectory $folder `
        -PassThru -RedirectStandardOutput $out -RedirectStandardError $err
    $null = $process.Handle     # keeps the exit code readable after it ends
    if (-not $process.WaitForExit($TimeoutSeconds * 1000)) {
        $process.Kill()
        throw "Gridlock.exe was still running after $TimeoutSeconds seconds"
    }
    $output = (Get-Content $out -Raw -ErrorAction SilentlyContinue) + (Get-Content $err -Raw -ErrorAction SilentlyContinue)
    if ($output) { Write-Host $output.TrimEnd() }
    $log = Join-Path $folder 'gridlock-error.log'
    if (Test-Path $log) { Write-Host (Get-Content $log -Raw) }
    if ($process.ExitCode -ne 0) { throw "Gridlock.exe exited with code $($process.ExitCode)" }
    return "$output"
}

function Assert-Png([string]$Path) {
    $signature = [byte[]](0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A)
    $bytes = [IO.File]::ReadAllBytes($Path)
    if ($bytes.Length -lt 1000 -or (Compare-Object $bytes[0..7] $signature)) {
        throw "$Path is not a PNG image"
    }
}

# The packaged program has no console, so its printed report may or may not be captured:
# when it is, it must say OK, and when it is not, the exit code decides.
$output = Invoke-Packaged @('--check')
if ($output -and $output -notmatch 'check ok') { throw 'Check mode did not print "check ok"' }

$null = Invoke-Packaged @('--frames', 'frames', '--seconds', '0.1', '--fps', '30', '--rush-hour')
$frames = @(Get-ChildItem (Join-Path $folder 'frames') -Filter 'frame_*.png' -ErrorAction SilentlyContinue)
if ($frames.Count -ne 3) { throw "Expected 3 frames, found $($frames.Count)" }
foreach ($frame in $frames) { Assert-Png $frame.FullName }

$null = Invoke-Packaged @('--sweep', 'sweep.png', '--rush-hour', '--seeds', '2', '--warmup', '20',
                          '--measure', '40', '--total-green', '40', '--step', '10')
Assert-Png (Join-Path $folder 'sweep.png')

Remove-Item -Recurse -Force $folder
Write-Host "Package OK: check mode, 3 frames and a small sweep all ran from the unzipped copy"
