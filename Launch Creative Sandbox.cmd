@echo off
setlocal EnableExtensions

set "GAME_DIR=%~dp0"
set "GAME_EXE=%GAME_DIR%BombSquad.exe"
set "SANDBOX_ROOT=%GAME_DIR%CreativeSandbox"
set "SANDBOX_CONFIG=%SANDBOX_ROOT%\config"
set "SANDBOX_MODS=%SANDBOX_ROOT%\mods"
set "SANDBOX_CACHE=%SANDBOX_ROOT%\cache"

if not exist "%GAME_EXE%" (
  echo ERROR: BombSquad.exe was not found beside this launcher.
  pause
  exit /b 1
)

if not exist "%SANDBOX_MODS%\creative_sandbox.py" (
  echo ERROR: The Creative Sandbox plugin is missing.
  pause
  exit /b 1
)

tasklist /FI "IMAGENAME eq BombSquad.exe" /NH 2>nul | find /I "BombSquad.exe" >nul
if not errorlevel 1 (
  echo BombSquad is already running.
  echo Close it first so the normal and sandbox profiles never overlap.
  pause
  exit /b 2
)

if not exist "%SANDBOX_CONFIG%" mkdir "%SANDBOX_CONFIG%"
if not exist "%SANDBOX_MODS%" mkdir "%SANDBOX_MODS%"
if not exist "%SANDBOX_CACHE%" mkdir "%SANDBOX_CACHE%"

rem Seed or repair the isolated config so a fresh shared copy activates the
rem plugin immediately. This uses built-in Windows PowerShell, not Python.
powershell.exe -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command "$p=Join-Path $env:SANDBOX_CONFIG 'config.json';if(Test-Path -LiteralPath $p){try{$cfg=Get-Content -Raw -LiteralPath $p|ConvertFrom-Json}catch{Write-Error ('Could not read sandbox config: '+$_.Exception.Message);exit 1}}else{$cfg=[pscustomobject]@{}};if($null-eq$cfg){$cfg=[pscustomobject]@{}};$cfg|Add-Member -NotePropertyName 'Creative Sandbox Profile' -NotePropertyValue $true -Force;$cfg|Add-Member -NotePropertyName 'Auto Account State' -NotePropertyValue 'signed_out' -Force;if($null-eq$cfg.Plugins){$cfg|Add-Member -NotePropertyName 'Plugins' -NotePropertyValue ([pscustomobject]@{}) -Force};$entry=[pscustomobject]@{enabled=$true};$cfg.Plugins|Add-Member -NotePropertyName 'creative_sandbox.CreativeSandboxPlugin' -NotePropertyValue $entry -Force;$json=$cfg|ConvertTo-Json -Depth 100;[IO.File]::WriteAllText($p,$json+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))"
if errorlevel 1 (
  echo ERROR: Could not initialize the Creative Sandbox config.
  pause
  exit /b 3
)

set "BOMBSQUAD_CREATIVE_SANDBOX=1"

pushd "%GAME_DIR%"
"%GAME_EXE%" --config-dir "%SANDBOX_CONFIG%" --mods-dir "%SANDBOX_MODS%" --cache-dir "%SANDBOX_CACHE%" --dont-write-bytecode
set "GAME_EXIT=%ERRORLEVEL%"
popd

if not "%GAME_EXIT%"=="0" (
  echo.
  echo Creative Sandbox exited with code %GAME_EXIT%.
  pause
)

exit /b %GAME_EXIT%
