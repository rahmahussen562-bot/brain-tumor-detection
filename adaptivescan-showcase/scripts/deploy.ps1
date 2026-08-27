# ---------------------------------------------------------------------------
# AdaptiveScan showcase — one-time publish, and every update after it. (Windows)
#
#   .\scripts\deploy.ps1
#   .\scripts\deploy.ps1 "Add demo videos"
#
# The first push is followed by a one-time Vercel import (see DEPLOYMENT_GUIDE.md).
# Every push after that redeploys to the SAME production URL automatically.
# ---------------------------------------------------------------------------
param([string]$Message = "Update AdaptiveScan showcase site")

$ErrorActionPreference = "Stop"
$RepoUrl = "https://github.com/rahmahussen562-bot/brain-tumor-detection.git"
$SubDir  = "adaptivescan-showcase"
$Branch  = "main"

$here = Split-Path -Parent $PSScriptRoot
Set-Location $here

Write-Host "-> Building"
npm install --silent
npm run build

Write-Host "-> Preparing the repository checkout"
$work = Join-Path ([System.IO.Path]::GetTempPath()) ([System.Guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $work | Out-Null
try {
  git clone --depth 1 --branch $Branch $RepoUrl "$work\repo"

  Write-Host "-> Copying the site into $SubDir\"
  $dest = "$work\repo\$SubDir"
  if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
  New-Item -ItemType Directory -Path $dest | Out-Null
  robocopy $here $dest /E /XD node_modules dist qa artifact .git __pycache__ | Out-Null

  Set-Location "$work\repo"
  git add $SubDir
  if ((git status --porcelain).Length -eq 0) {
    Write-Host "-> Nothing changed. Done."
    return
  }
  git commit -m $Message
  git push origin $Branch

  Write-Host ""
  Write-Host "OK  Pushed to $RepoUrl ($Branch)"
  Write-Host "    If the Vercel project is connected, it is redeploying now to the same production URL."
  Write-Host "    If this is the first push, import the repo at vercel.com with Root Directory: $SubDir"
} finally {
  Set-Location $here
  Remove-Item -Recurse -Force $work -ErrorAction SilentlyContinue
}
