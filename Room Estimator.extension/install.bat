@echo off
echo Installing Room Area and Tile Estimator for pyRevit...
echo.

if not exist "%APPDATA%\pyRevit" (
    echo pyRevit was not found on this computer.
    echo Please install pyRevit, open Revit once, then run this file again.
    echo.
    pause
    exit /b
)

set "DEST=%APPDATA%\pyRevit\Extensions"
if not exist "%DEST%" mkdir "%DEST%"

xcopy "%~dp0SmartRoomEstimator.extension" "%DEST%\SmartRoomEstimator.extension" /E /I /Y /Q
if errorlevel 1 (
    echo.
    echo Copy failed. Did you unzip the download first?
    pause
    exit /b
)

xcopy "%~dp0TileEstimation.extension" "%DEST%\TileEstimation.extension" /E /I /Y /Q
if errorlevel 1 (
    echo.
    echo Copy failed. Did you unzip the download first?
    pause
    exit /b
)

echo.
echo Done. Open Revit and click Reload on the pyRevit tab.
echo.
pause
