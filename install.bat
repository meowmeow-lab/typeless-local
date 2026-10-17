@echo off
setlocal
chcp 65001 >nul

rem ============================================================
rem KEEP THIS FILE ASCII-ONLY.
rem cmd parses a .bat using the system code page (GBK on Chinese
rem Windows) while the file itself is UTF-8. CJK bytes get mis-split
rem and swallow the newline that follows, so half a Chinese line ends
rem up executed as a command. chcp 65001 only changes output encoding,
rem not how the file is read. All Chinese messages live in install.py.
rem ============================================================
rem Probe order matters: full installs first (Anaconda / python.org),
rem PATH last. The first python.exe on PATH may be a slim editor-bundled
rem build without tkinter; installing there while start_typeless.bat
rem picks a different interpreter is exactly the "installed but will
rem not run" trap that bit us on the dev machine.
rem ============================================================

cd /d "%~dp0"

if not exist "install.py" (
  echo [X] install.py is missing.
  echo     Download the whole folder, not just this file.
  goto :fail
)

set "PYEXE="
for %%D in (
  "%USERPROFILE%\anaconda3\python.exe"
  "%USERPROFILE%\miniconda3\python.exe"
  "C:\ProgramData\anaconda3\python.exe"
  "C:\ProgramData\miniconda3\python.exe"
  "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
  "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
  "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
  "%LOCALAPPDATA%\Programs\Python\Python310\python.exe"
  "C:\Python313\python.exe"
  "C:\Python312\python.exe"
  "C:\Python311\python.exe"
  "C:\Python310\python.exe"
) do if not defined PYEXE if exist %%D set "PYEXE=%%~D"

if not defined PYEXE (
  for /f "delims=" %%P in ('where python 2^>nul') do (
    if not defined PYEXE set "PYEXE=%%P"
  )
)

if not defined PYEXE (
  echo [X] Python not found.
  echo.
  echo     Install it from https://www.python.org/downloads/
  echo     On the first page of the installer, tick "Add python.exe to PATH".
  echo     Then run this file again.
  goto :fail
)

echo Python: %PYEXE%
echo.

"%PYEXE%" install.py
set "RC=%ERRORLEVEL%"

echo.
pause
exit /b %RC%

:fail
echo.
pause
exit /b 1
