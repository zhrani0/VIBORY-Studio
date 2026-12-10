; NOVA Studio installer (Inno Setup 6)
; Installs per-user (no admin needed) so the app can save filters, frames and fonts next to itself.
; Same AppId as the old "VIBORY Studio" builds -> installing over it upgrades in place
; (keeps the folder, imported filters and settings) and removes the old exe and shortcuts.

#ifndef AppVersion
  #define AppVersion "1.3"
#endif

[Setup]
AppId={{5AA80DCB-2226-4669-A8F3-625BCD281B24}
AppName=NOVA Studio
AppVersion={#AppVersion}
AppVerName=NOVA Studio {#AppVersion}
AppPublisher=NOVA Studio
DefaultDirName={localappdata}\Programs\NOVA Studio
UsePreviousAppDir=yes
DefaultGroupName=NOVA Studio
PrivilegesRequired=lowest
OutputDir=Output
OutputBaseFilename=NovaStudio-Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\NovaStudio.exe
UninstallDisplayName=NOVA Studio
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

[InstallDelete]
; leftovers of the old VIBORY Studio name
Type: files; Name: "{app}\VIBORYStudio.exe"
Type: files; Name: "{app}\avatar.png"
Type: files; Name: "{autodesktop}\VIBORY Studio.lnk"
Type: filesandordirs; Name: "{autoprograms}\VIBORY Studio"

[Files]
Source: "dist\NovaStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\NOVA Studio"; Filename: "{app}\NovaStudio.exe"
Name: "{group}\{cm:UninstallProgram,NOVA Studio}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\NOVA Studio"; Filename: "{app}\NovaStudio.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\NovaStudio.exe"; Description: "{cm:LaunchProgram,NOVA Studio}"; Flags: nowait postinstall skipifsilent
; after a one-click update from inside the app (silent install) -> open the app again
Filename: "{app}\NovaStudio.exe"; Flags: nowait; Check: WizardSilent
