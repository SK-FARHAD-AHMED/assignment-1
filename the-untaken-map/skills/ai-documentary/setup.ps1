# Pixel Lessons Documentary: one-time setup for Windows (PowerShell).
# Installs ffmpeg/Node if missing (winget), the Python and Node packages, Chromium, and the bundled fonts for your user.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
function Need($cmd, $id) { if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { Write-Host "Installing $id"; winget install --silent --accept-package-agreements --accept-source-agreements $id; $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User") } }
Need ffmpeg "Gyan.FFmpeg"
Need node "OpenJS.NodeJS.LTS"
$py = (Get-Command python -ErrorAction SilentlyContinue); if (-not $py) { Need python "Python.Python.3.12"; $py = Get-Command python }
& $py.Source -m pip install --user -r requirements.txt
npm install
npx playwright install chromium
# per-user font install (no admin needed)
$fd = Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Fonts"; New-Item -ItemType Directory -Force -Path $fd | Out-Null
Get-ChildItem fonts\*.ttf | ForEach-Object {
  $dest = Join-Path $fd $_.Name; Copy-Item $_.FullName $dest -Force
  New-ItemProperty -Path "HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts" -Name ($_.BaseName + " (TrueType)") -Value $dest -PropertyType String -Force | Out-Null
}
& $py.Source scripts\doctor.py
