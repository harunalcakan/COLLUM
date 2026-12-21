; Wraps the PyInstaller folder dist\COLLUM into a single Setup.exe (Inno Setup 6).
#ifndef MyAppVersion
  #define MyAppVersion "1.0.0rc7"
#endif

[Setup]
AppId={{8D6B4F7A-9C2E-4A31-B5E0-4C91E7A2D310}
AppName=COLLUM
AppVersion={#MyAppVersion}
AppPublisher=COLLUM Authors
DefaultDirName={autopf}\COLLUM
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist_installer
OutputBaseFilename=COLLUM-{#MyAppVersion}-Windows-x64-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\COLLUM.exe

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"

[Files]
Source: "..\dist\COLLUM\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\COLLUM"; Filename: "{app}\COLLUM.exe"
Name: "{autodesktop}\COLLUM"; Filename: "{app}\COLLUM.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\COLLUM.exe"; Description: "{cm:LaunchProgram,COLLUM}"; Flags: nowait postinstall skipifsilent
