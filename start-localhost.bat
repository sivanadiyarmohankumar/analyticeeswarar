@echo off
REM Analyticeeswarar - start the local website on this laptop.
REM Double-click this file. Close the window (or press Ctrl+C) to stop.
cd /d "%~dp0"

set PY=
where python >nul 2>nul && set PY=python
if not defined PY where py >nul 2>nul && set PY=py
if not defined PY goto nopython

echo Recording today's identity...
%PY% tools\update_identity.py

echo.
echo   Analyticeeswarar is running at http://localhost:8000
echo   Keep this window open. Close it to stop the site.
echo.
start "" http://localhost:8000
%PY% -m http.server 8000 --bind 127.0.0.1
goto end

:nopython
echo Python was not found.
echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
pause

:end
