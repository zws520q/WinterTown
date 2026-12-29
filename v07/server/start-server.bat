@echo off
setlocal
cd /d "%~dp0"
if not defined WT_JAVA set "WT_JAVA=java"
"%WT_JAVA%" -version 2>&1 | findstr /r /c:"version .17[.]" >nul
if errorlevel 1 (
  echo Set WT_JAVA to the Java 17 executable or add Java 17 to PATH.
  exit /b 1
)
set "WT_FORGE=forge-1.20.1-47.4.32-installer.jar"
set "WT_URL=https://maven.minecraftforge.net/net/minecraftforge/forge/1.20.1-47.4.32/%WT_FORGE%"
set "WT_HASH=7ace31fb1afec3ffb74c4c81dfc22c429aaa972035108d8809e502979958488a73e95b99028cb7c86d0cf8919bdefdba283230eee2db463b3e5e02519d46ff6b"
if not exist "libraries\net\minecraftforge\forge\1.20.1-47.4.32\win_args.txt" (
  powershell -NoProfile -Command "$ErrorActionPreference='Stop'; if (!(Test-Path -LiteralPath $env:WT_FORGE)) { Invoke-WebRequest -UseBasicParsing -Uri $env:WT_URL -OutFile $env:WT_FORGE }; if ((Get-FileHash -LiteralPath $env:WT_FORGE -Algorithm SHA512).Hash -ne $env:WT_HASH) { throw 'Forge installer SHA-512 mismatch' }"
  if errorlevel 1 exit /b 1
  "%WT_JAVA%" -jar "%WT_FORGE%" --installServer
  if errorlevel 1 exit /b 1
)
if not defined WT_XMS set "WT_XMS=2G"
if not defined WT_XMX set "WT_XMX=6G"
"%WT_JAVA%" -Xms%WT_XMS% -Xmx%WT_XMX% -XX:+UseG1GC -XX:MaxGCPauseMillis=100 -Dfile.encoding=UTF-8 @libraries/net/minecraftforge/forge/1.20.1-47.4.32/win_args.txt nogui
exit /b %errorlevel%
