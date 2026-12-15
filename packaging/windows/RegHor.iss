#define MyAppName "RegHor"
#define MyAppVersion "1.5.11"
#define MyAppPublisher "GabrieleIO"
#define MyAppExeName "RegHor.exe"

[Setup]
AppId={{D286222B-9B33-4CF1-9B12-5A96E45F1383}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\RegHor
DefaultGroupName=RegHor
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
WizardStyle=modern
OutputDir=..\..\dist\windows
OutputBaseFilename=RegHor-Setup-{#MyAppVersion}-x64
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesInstallIn64BitMode=x64
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "catalan"; MessagesFile: "compiler:Languages\Catalan.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalShortcuts}"; Flags: unchecked

[Files]
Source: "..\..\build\windows\RegHor.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\build\installer-data\reghor-dades.json"; DestDir: "{userappdata}\RegHor"; DestName: "reghor-dades.json"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{autoprograms}\RegHor"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\RegHor"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchRegHor}"; Flags: postinstall nowait skipifsilent

[CustomMessages]
english.CreateDesktopIcon=Create a desktop shortcut
catalan.CreateDesktopIcon=Crea una drecera a l'escriptori
spanish.CreateDesktopIcon=Crear acceso directo en el escritorio
english.AdditionalShortcuts=Additional shortcuts:
catalan.AdditionalShortcuts=Dreceres addicionals:
spanish.AdditionalShortcuts=Accesos directos adicionales:
english.LaunchRegHor=Launch RegHor
catalan.LaunchRegHor=Inicia RegHor
spanish.LaunchRegHor=Iniciar RegHor
