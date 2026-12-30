# Pixel Lessons Vox Explainer setup (Windows PowerShell)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { Write-Host "Node.js 18+ is missing. Install it from https://nodejs.org"; exit 1 }
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { Write-Host "ffmpeg is missing. Run: winget install Gyan.FFmpeg  (then open a new PowerShell)"; exit 1 }
npm install
npx playwright install chromium
Write-Host "Ready. Try: node scripts/render.mjs examples/demo/scene.json demo.jpg --contact"
