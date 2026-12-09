; VIBORY Studio installer (Inno Setup 6)
; Installs per-user (no admin needed) so the app can save filters, frames and fonts next to itself.

#ifndef AppVersion
  #define AppVersion "5.0"
#endif

[Setup]
AppId={{5AA80DCB-2226-4669-A8F3-625BCD281B24}
AppName=VIBORY Studio
AppVersion={#AppVersion}
AppPublisher=VIBORY
DefaultDirName={localappdata}\Programs\VIBORY Studio
DefaultGroupName=VIBORY Studio
PrivilegesRequired=lowest
OutputDir=Output
OutputBaseFilename=VIBORYStudio-Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\VIBORYStudio.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes
CloseApplications=yes
RestartApplications=no
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\VIBORYStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\VIBORY Studio"; Filename: "{app}\VIBORYStudio.exe"
Name: "{group}\{cm:UninstallProgram,VIBORY Studio}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\VIBORY Studio"; Filename: "{app}\VIBORYStudio.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\VIBORYStudio.exe"; Description: "{cm:LaunchProgram,VIBORY Studio}"; Flags: nowait postinstall skipifsilent
; after a one-click update from inside the app (silent install) -> open the app again
Filename: "{app}\VIBORYStudio.exe"; Flags: nowait; Check: WizardSilent
