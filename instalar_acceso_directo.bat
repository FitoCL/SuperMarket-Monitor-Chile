@echo off
setlocal
set "APP_DIR=%~dp0"
set "TARGET=%APP_DIR%iniciar_supermarket_monitor.bat"
set "SHORTCUT=%USERPROFILE%\Desktop\SuperMarket-Monitor.lnk"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%SHORTCUT%'); $s.TargetPath = '%TARGET%'; $s.WorkingDirectory = '%APP_DIR%'; $s.Description = 'SuperMarket-Monitor Chile'; $s.Save()"

if exist "%SHORTCUT%" (
    echo Acceso directo creado en el Escritorio: %SHORTCUT%
) else (
    echo No se pudo crear el acceso directo.
)
pause
