[Setup]
AppName=Backup Tool
AppVersion=1.0
DefaultDirName={pf}\Backup Tool
DefaultGroupName=Backup Tool
OutputDir=C:\Users\CASPER\Downloads\BACKUPTOOL\Output
OutputBaseFilename=BackupTool_Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
SetupIconFile=C:\Users\CASPER\Downloads\BACKUPTOOL\icon.ico

[Files]
Source: "C:\Users\CASPER\Downloads\BACKUPTOOL\dist\BackupTool.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "C:\Users\CASPER\Downloads\BACKUPTOOL\icon.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Backup Tool"; Filename: "{app}\BackupTool.exe"; IconFilename: "{app}\icon.ico"
Name: "{commondesktop}\Backup Tool"; Filename: "{app}\BackupTool.exe"; IconFilename: "{app}\icon.ico"

[Run]
Filename: "{app}\BackupTool.exe"; Description: "Launch Backup Tool"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{app}\BackupTool.exe"
Type: files; Name: "{app}\icon.ico"
