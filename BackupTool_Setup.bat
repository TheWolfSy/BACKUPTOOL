@echo off
chcp 65001 >nul
echo ====================================
echo    Backup Tool - Installer
echo ====================================
echo.

:: Check for administrator privileges
net session >nul 2>&1
if %errorLevel% == 0 (
    echo Running as Administrator...
) else (
    echo Requesting Administrator privileges...
    powershell -Command "Start-Process '%~dpnx0' -Verb RunAs"
    exit /b
)

:: Set variables
set "INSTALL_DIR=%ProgramFiles%\Backup Tool"
set "SOURCE_DIR=%~dp0"
set "EXE_SOURCE=%SOURCE_DIR%dist\BackupTool.exe"
set "ICON_SOURCE=%SOURCE_DIR%icon.ico"
set "REQUIREMENTS_FILE=%SOURCE_DIR%requirements.txt"

:: ====================================
:: STEP 1: Check and Install Python
:: ====================================
echo ====================================
echo Checking Python installation...
echo ====================================

python --version >nul 2>&1
if %errorlevel% == 0 (
    echo Python is already installed.
    python --version
    goto InstallRequirements
)

echo Python not found. Downloading Python 3.12.4...
powershell -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.4/python-3.12.4-amd64.exe' -OutFile 'python_installer.exe' -UseBasicParsing"

if exist "python_installer.exe" (
    echo Installing Python system-wide (this may take a few minutes)...
    python_installer.exe /quiet InstallAllUsers=1 PrependPath=1 Include_test=0
    timeout /t 45 /nobreak >nul
    del python_installer.exe
    echo Python installation completed.
) else (
    echo Failed to download Python installer.
    echo You can still use the EXE file without Python.
    goto InstallApplication
)

:: Update PATH for current session
set "PATH=%PATH%;C:\Program Files\Python312;C:\Program Files\Python312\Scripts"

:InstallRequirements
:: ====================================
:: STEP 2: Install Python Requirements System-wide
:: ====================================
echo ====================================
echo Installing Python Requirements...
echo ====================================

:: Upgrade pip first
echo Upgrading pip...
pip install --upgrade pip

:: Install requirements from requirements.txt if exists, otherwise install manually
if exist "%REQUIREMENTS_FILE%" (
    echo Installing requirements from requirements.txt...
    pip install --no-cache-dir -r "%REQUIREMENTS_FILE%"
) else (
    echo requirements.txt not found. Installing default requirements...
    pip install --no-cache-dir PyQt6 watchdog schedule pywin32 Pillow
)

:: Verify installation
echo Verifying requirements...
python -c "import PyQt6; import watchdog; import schedule; import win32api; import PIL; print('All requirements installed successfully')" 2>nul
if %errorlevel% == 0 (
    echo Requirements verified successfully.
) else (
    echo Warning: Some requirements may not be installed correctly.
    echo You can still use the EXE file without Python.
)

:: ====================================
:: STEP 3: Install Application
:: ====================================
:InstallApplication
echo ====================================
echo Installing Backup Tool Application...
echo ====================================

:: Create installation directory
echo Creating installation directory: %INSTALL_DIR%
if not exist "%INSTALL_DIR%" (
    mkdir "%INSTALL_DIR%" 2>nul
    if exist "%INSTALL_DIR%" (
        echo Directory created successfully.
    ) else (
        echo Failed to create directory.
        pause
        exit /b 1
    )
) else (
    echo Directory already exists.
)

:: Copy EXE to installation directory
echo Copying BackupTool.exe to installation directory...
if exist "%EXE_SOURCE%" (
    copy /Y "%EXE_SOURCE%" "%INSTALL_DIR%\BackupTool.exe" >nul
    if exist "%INSTALL_DIR%\BackupTool.exe" (
        echo BackupTool.exe copied successfully.
    ) else (
        echo Failed to copy BackupTool.exe.
        pause
        exit /b 1
    )
) else (
    echo Error: BackupTool.exe not found at %EXE_SOURCE%
    pause
    exit /b 1
)

:: Copy icon if exists
if exist "%ICON_SOURCE%" (
    copy /Y "%ICON_SOURCE%" "%INSTALL_DIR%\icon.ico" >nul
    echo Icon copied successfully.
) else (
    echo Warning: icon.ico not found, continuing without icon.
)

:: ====================================
:: STEP 4: Create Shortcuts with Icon
:: ====================================
echo Creating desktop shortcut with icon...
(
echo Set WshShell = WScript.CreateObject("WScript.Shell"^)
echo DesktopPath = WshShell.SpecialFolders("Desktop"^)
echo Set Shortcut = WshShell.CreateShortcut(DesktopPath ^& "\Backup Tool.lnk"^)
echo Shortcut.TargetPath = "%INSTALL_DIR%\BackupTool.exe"
echo Shortcut.WorkingDirectory = "%INSTALL_DIR%"
echo If "%INSTALL_DIR%\icon.ico" ^<^> "" Then
echo Shortcut.IconLocation = "%INSTALL_DIR%\icon.ico"
echo End If
echo Shortcut.Save
) > temp.vbs
cscript //nologo temp.vbs
del temp.vbs

if exist "%USERPROFILE%\Desktop\Backup Tool.lnk" (
    echo Desktop shortcut created successfully.
) else (
    echo Warning: Failed to create desktop shortcut.
)

:: Create Start Menu shortcut
echo Creating Start Menu shortcut...
set "START_MENU=%ProgramData%\Microsoft\Windows\Start Menu\Programs\Backup Tool"
if not exist "%START_MENU%" (
    mkdir "%START_MENU%" 2>nul
)
(
echo Set WshShell = WScript.CreateObject("WScript.Shell"^)
echo Set Shortcut = WshShell.CreateShortcut("%START_MENU%\Backup Tool.lnk"^)
echo Shortcut.TargetPath = "%INSTALL_DIR%\BackupTool.exe"
echo Shortcut.WorkingDirectory = "%INSTALL_DIR%"
echo If "%INSTALL_DIR%\icon.ico" ^<^> "" Then
echo Shortcut.IconLocation = "%INSTALL_DIR%\icon.ico"
echo End If
echo Shortcut.Save
) > temp.vbs
cscript //nologo temp.vbs
del temp.vbs

:: ====================================
:: STEP 5: Create Uninstaller
:: ====================================
echo Creating uninstaller...
(
echo @echo off
echo echo Uninstalling Backup Tool...
echo taskkill /F /IM BackupTool.exe 2^>nul
echo timeout /t 2 /nobreak ^>nul
echo del /F /Q "%USERPROFILE%\Desktop\Backup Tool.lnk" 2^>nul
echo rmdir /S /Q "%START_MENU%" 2^>nul
echo rmdir /S /Q "%INSTALL_DIR%" 2^>nul
echo echo Uninstallation complete.
echo pause
) > "%INSTALL_DIR%\Uninstall.bat"

:: ====================================
:: STEP 6: Installation Complete
:: ====================================
echo.
echo ====================================
echo    Installation Complete!
echo ====================================
echo.
echo Backup Tool has been installed to:
echo %INSTALL_DIR%
echo.
echo Features installed:
echo - BackupTool.exe (Main application)
echo - Python requirements (PyQt6, watchdog, schedule, pywin32, Pillow)
echo.
echo Shortcuts created:
echo - Desktop: Backup Tool.lnk (with icon)
echo - Start Menu: Backup Tool folder (with icon)
echo.
echo To uninstall, run:
echo %INSTALL_DIR%\Uninstall.bat
echo.
pause
