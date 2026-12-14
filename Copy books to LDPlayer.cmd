@echo off
setlocal
cd /d "%~dp0"
set "ADB=..\..\work\android-sdk\platform-tools\adb.exe"
set "BOOKS=/sdcard/Documents/EnglishAdventure"
if not exist "%ADB%" goto failed
"%ADB%" -s emulator-5554 shell mkdir -p "%BOOKS%"
if errorlevel 1 goto failed
for %%F in ("..\Books\*.dat") do (
  "%ADB%" -s emulator-5554 push "%%~fF" "%BOOKS%/"
  if errorlevel 1 goto failed
)
echo Books copied. Open English Adventure Preview and tap Refresh in My library.
pause
exit /b 0
:failed
echo Could not copy books. Check LDPlayer 14 and its local ADB connection.
pause
exit /b 1
