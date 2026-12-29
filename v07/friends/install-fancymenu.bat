@echo off
setlocal
cd /d "%~dp0"
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; $dir=Join-Path (Get-Location) 'WinterTown-0.7.0\mods'; if (!(Test-Path -LiteralPath $dir -PathType Container)) { throw 'Extract the complete pack first' }; $pin=(Get-Content -LiteralPath 'CLIENT_MODS.lock.json' -Raw | ConvertFrom-Json).external; $dest=Join-Path $dir $pin.filename; $stage=$dest+'.download'; if (!(Test-Path -LiteralPath $dest)) { if (Test-Path -LiteralPath $stage) { throw 'A previous download needs inspection' }; Invoke-WebRequest -UseBasicParsing -Uri $pin.url -OutFile $stage; if ((Get-FileHash -LiteralPath $stage -Algorithm SHA512).Hash -ne $pin.sha512) { throw 'FancyMenu download SHA-512 mismatch' }; [IO.File]::Move($stage,$dest) }; if ((Get-FileHash -LiteralPath $dest -Algorithm SHA512).Hash -ne $pin.sha512) { throw 'FancyMenu SHA-512 mismatch' }; Write-Host 'FancyMenu SHA-512 verified'"
exit /b %errorlevel%
