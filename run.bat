@echo off
rem ============================================================================
rem  Menjalankan LiveNotes: server lokal + membuka browser.
rem  Selalu memakai Python dari env conda "livenotes", bukan Python sistem,
rem  karena library ASR (faster-whisper, DLL CUDA, sounddevice) hanya ada di env itu.
rem ============================================================================
setlocal
cd /d "%~dp0"

rem --- cari python.exe milik env livenotes ------------------------------------
set "PY="
if defined LIVENOTES_PYTHON set "PY=%LIVENOTES_PYTHON%"
rem lokasi yang disimpan setup.bat (laptop lain bisa memasang conda di folder berbeda)
if not defined PY if exist ".livenotes_python" set /p PY=<".livenotes_python"
if defined PY if not exist "%PY%" set "PY="
if not defined PY if exist "%USERPROFILE%\Anaconda\envs\livenotes\python.exe" set "PY=%USERPROFILE%\Anaconda\envs\livenotes\python.exe"
if not defined PY if exist "%USERPROFILE%\anaconda3\envs\livenotes\python.exe" set "PY=%USERPROFILE%\anaconda3\envs\livenotes\python.exe"
if not defined PY if exist "%USERPROFILE%\miniconda3\envs\livenotes\python.exe" set "PY=%USERPROFILE%\miniconda3\envs\livenotes\python.exe"
if not defined PY (
  echo [LiveNotes] Env conda "livenotes" tidak ditemukan.
  echo Jalankan setup.bat terlebih dahulu, atau set LIVENOTES_PYTHON ke path python.exe env itu.
  pause
  exit /b 1
)

rem --- build halaman web kalau belum ada ------------------------------------
if not exist "client\dist\index.html" (
  echo [LiveNotes] Membangun halaman web, sekali saja...
  pushd client
  call npm install --no-fund --no-audit || goto :npmfail
  call npm run build || goto :npmfail
  popd
)

echo [LiveNotes] Python: %PY%
"%PY%" -m server.main --open %*
exit /b %errorlevel%

:npmfail
popd
echo [LiveNotes] Gagal membangun halaman web. Pastikan Node.js 20+ terpasang.
pause
exit /b 1
