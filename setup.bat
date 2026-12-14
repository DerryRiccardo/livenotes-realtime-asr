@echo off
rem ============================================================================
rem  Setup LiveNotes untuk laptop baru (sekali saja). Setelah ini pakai run.bat.
rem
rem  Langkah:
rem    1. cari conda (Anaconda / Miniconda)
rem    2. buat env conda "livenotes" (Python 3.11) kalau belum ada
rem       -> env dibuat di folder conda, BUKAN di folder project (project ada di OneDrive)
rem    3. install library Python dari requirements.txt
rem       -> paket DLL CUDA (nvidia-*) hanya dipasang kalau ada GPU NVIDIA
rem    4. build halaman web (React) dengan npm
rem    5. cek instalasi dan unduh model ASR default (satu-satunya langkah yang butuh internet
rem       selain instalasi; transkripsi sendiri berjalan lokal)
rem
rem  Lokasi python.exe env disimpan di file .livenotes_python supaya run.bat memakainya.
rem ============================================================================
setlocal
cd /d "%~dp0"
set "ENV_NAME=livenotes"

rem --- 1. cari conda -----------------------------------------------------------
set "CONDA="
if defined CONDA_EXE set "CONDA=%CONDA_EXE%"
for %%D in ("%USERPROFILE%\Anaconda" "%USERPROFILE%\anaconda3" "%USERPROFILE%\miniconda3" "%ProgramData%\anaconda3" "%ProgramData%\miniconda3") do (
  if not defined CONDA if exist "%%~D\condabin\conda.bat" set "CONDA=%%~D\condabin\conda.bat"
)
if not defined CONDA (
  echo [Setup] Conda tidak ditemukan. Install Miniconda atau Anaconda dulu:
  echo         https://docs.conda.io/en/latest/miniconda.html
  echo         Atau jalankan setup.bat dari Anaconda Prompt.
  goto :fail
)
echo [Setup] Conda: %CONDA%

rem --- 2. buat env kalau belum ada ------------------------------------------------
call :find_python
if not defined PY (
  echo [Setup] Membuat env conda "%ENV_NAME%" dengan Python 3.11...
  call "%CONDA%" create -n %ENV_NAME% python=3.11 -y || goto :fail
  call :find_python
)
if not defined PY (
  echo [Setup] Env "%ENV_NAME%" tidak ditemukan setelah dibuat.
  goto :fail
)
echo [Setup] Python env: %PY%

rem --- 3. install library Python ------------------------------------------------
where nvidia-smi >nul 2>nul
if errorlevel 1 (
  echo [Setup] GPU NVIDIA tidak terdeteksi: paket CUDA dilewati, model akan berjalan di CPU.
  findstr /v /i "nvidia-" requirements.txt > "%TEMP%\livenotes_req_cpu.txt"
  "%PY%" -m pip install -r "%TEMP%\livenotes_req_cpu.txt" || goto :fail
) else (
  echo [Setup] GPU NVIDIA terdeteksi: memasang library termasuk DLL CUDA...
  "%PY%" -m pip install -r requirements.txt || goto :fail
)

rem --- 4. build halaman web --------------------------------------------------------
where npm >nul 2>nul
if errorlevel 1 (
  echo [Setup] npm tidak ditemukan. Install Node.js versi 20 atau lebih baru: https://nodejs.org
  goto :fail
)
echo [Setup] Membangun halaman web...
pushd client
call npm install --no-fund --no-audit || (popd & goto :fail)
call npm run build || (popd & goto :fail)
popd

rem --- 5. cek instalasi + unduh model ---------------------------------------------
"%PY%" scripts\cek_setup.py || goto :fail

rem simpan lokasi python untuk run.bat
> ".livenotes_python" echo %PY%

echo.
echo [Setup] Selesai. Jalankan run.bat untuk membuka LiveNotes.
pause
exit /b 0

rem ----------------------------------------------------------------------------
rem  Cari python.exe env: di folder envs milik instalasi conda, atau di %USERPROFILE%\.conda
rem ----------------------------------------------------------------------------
:find_python
set "PY="
for /f "delims=" %%B in ('call "%CONDA%" info --base 2^>nul') do set "CONDA_BASE=%%B"
if defined CONDA_BASE if exist "%CONDA_BASE%\envs\%ENV_NAME%\python.exe" set "PY=%CONDA_BASE%\envs\%ENV_NAME%\python.exe"
if not defined PY if exist "%USERPROFILE%\.conda\envs\%ENV_NAME%\python.exe" set "PY=%USERPROFILE%\.conda\envs\%ENV_NAME%\python.exe"
exit /b 0

:fail
echo.
echo [Setup] Setup gagal. Baca pesan error di atas, perbaiki, lalu jalankan setup.bat lagi.
pause
exit /b 1
