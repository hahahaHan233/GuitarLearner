@echo off
setlocal EnableExtensions
REM Launch Guitar Leaner (FastAPI + Vite) from the repo root, whether this
REM script is started from scripts\ or from the project root.

cd /d "%~dp0\.."
set "ROOT=%CD%"

echo.
echo  Guitar Leaner
echo  Project root: %ROOT%
echo.

where py >nul 2>&1
if %ERRORLEVEL%==0 (
  set "PYLAUNCH=py -3"
) else (
  where python >nul 2>&1
  if %ERRORLEVEL%==0 (
    set "PYLAUNCH=python"
  ) else (
    echo Python 3 was not found on PATH. Install Python 3 and try again.
    exit /b 1
  )
)

where node >nul 2>&1
if not %ERRORLEVEL%==0 (
  echo Node.js was not found on PATH. Install Node.js 18+ and try again.
  exit /b 1
)

if not exist "%ROOT%\backend\.venv\Scripts\python.exe" (
  echo Creating backend virtualenv...
  %PYLAUNCH% -m venv "%ROOT%\backend\.venv"
  if errorlevel 1 exit /b 1
)

echo Installing backend dependencies...
call "%ROOT%\backend\.venv\Scripts\activate.bat"
python -m pip install -r "%ROOT%\backend\requirements.txt"
if errorlevel 1 exit /b 1

if not exist "%ROOT%\frontend\node_modules\" (
  echo Installing frontend dependencies...
  pushd "%ROOT%\frontend"
  call npm install
  if errorlevel 1 (
    popd
    exit /b 1
  )
  popd
)

if not exist "%ROOT%\backend\data\" mkdir "%ROOT%\backend\data"

echo.
echo  Starting API at http://127.0.0.1:8000
echo  Starting UI  at http://127.0.0.1:5173
echo.

start "Guitar Leaner API" cmd /k "cd /d "%ROOT%\backend" && call .venv\Scripts\activate.bat && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
start "Guitar Leaner UI" cmd /k "cd /d "%ROOT%\frontend" && npm run dev -- --host 127.0.0.1 --port 5173"

echo  Open the app:     http://127.0.0.1:5173
echo  API docs:         http://127.0.0.1:8000/docs
echo  Close the two new windows to stop the servers.
echo.
endlocal
