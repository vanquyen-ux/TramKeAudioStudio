@echo off
setlocal
cd /d "%~dp0"
echo ================================================
echo  Tram Ke Audio Studio - Windows Portable Build
echo ================================================
where py >nul 2>nul
if errorlevel 1 (
  echo Khong tim thay Python. File nay chi dung de BUILD tren may phat trien.
  echo Nguoi dung cuoi se khong can Python sau khi da co ban Portable dist.
  pause
  exit /b 1
)
py -3 -m venv .venv
if errorlevel 1 goto :error
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 goto :error
pip install -r requirements.txt
if errorlevel 1 goto :error
pyinstaller --noconfirm --clean --windowed --onedir --name TramKeAudioStudio --collect-all edge_tts --collect-all imageio_ffmpeg --collect-all mutagen app.py
if errorlevel 1 goto :error
if not exist dist\TramKeAudioStudio\Output mkdir dist\TramKeAudioStudio\Output
copy README_VI.txt dist\TramKeAudioStudio\README_VI.txt >nul
if exist dist\TramKeAudioStudio_Portable.zip del dist\TramKeAudioStudio_Portable.zip
powershell -NoProfile -Command "Compress-Archive -Path 'dist\TramKeAudioStudio\*' -DestinationPath 'dist\TramKeAudioStudio_Portable.zip' -Force"
if errorlevel 1 goto :error
echo.
echo BUILD THANH CONG!
echo Thu muc chay: dist\TramKeAudioStudio\
echo File ZIP: dist\TramKeAudioStudio_Portable.zip
echo Tren may nguoi dung: giai nen ZIP va mo TramKeAudioStudio.exe
echo.
pause
exit /b 0
:error
echo.
echo BUILD THAT BAI. Hay xem thong bao loi phia tren.
pause
exit /b 1
