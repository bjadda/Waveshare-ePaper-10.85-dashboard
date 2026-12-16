@echo off
setlocal
title Paperboard - keep this window open
pushd "%~dp0" || exit /b 1
if exist "runtime\python.exe" (
    "runtime\python.exe" -I start.py
    goto done
)
py -3 -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
    py -3 -I start.py
    goto done
)
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 (
    python -I start.py
    goto done
)
echo Install Python 3.10 or newer from https://www.python.org/downloads/windows/
echo Then reopen Start Dashboard.cmd.
pause
exit /b 1
:done
if errorlevel 1 pause
popd
