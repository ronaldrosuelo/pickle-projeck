[Setup]
AppName=Pickle Flow
AppVersion=1.3
DefaultDirName={autopf}\Pickle Flow
DefaultGroupName=Pickle Flow
OutputDir=installer
OutputBaseFilename=PickleFlow-Setup
Compression=lzma
SolidCompression=yes
PrivilegesRequired=lowest
SetupIconFile=icon.ico
CloseApplications=force

[Files]
Source: "dist\PickleFlow\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "icon.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Pickle Flow"; Filename: "{app}\PickleFlow.exe"; IconFilename: "{app}\icon.ico"
Name: "{autodesktop}\Pickle Flow"; Filename: "{app}\PickleFlow.exe"; IconFilename: "{app}\icon.ico"

[Run]
Filename: "{app}\PickleFlow.exe"; Description: "Open Pickle Flow"; Flags: nowait postinstall skipifsilent