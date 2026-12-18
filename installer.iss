; Inno Setup script for VoiceType.
; Packages dist\VoiceType\ (built by build.ps1) into a single
; VoiceType-Setup.exe that installs the app, creates Start Menu /
; Desktop shortcuts, and optionally registers it to run at Windows
; startup. Run build_installer.ps1 instead of compiling this directly -
; it makes sure dist\VoiceType\ is built first.

#define MyAppName "VoiceType"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "VoiceType"
#define MyAppExeName "VoiceType.exe"

[Setup]
AppId={{B8C9A2E4-6F1D-4A3B-9E7C-VOICETYPE001}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=dist_installer
OutputBaseFilename=VoiceType-Setup
Compression=lzma2
SolidCompression=yes
; dist\VoiceType already contains the whisper_small model (~150MB) plus
; the app itself - no admin privileges strictly required, install to the
; user's own folder by default so no UAC prompt is needed.
PrivilegesRequired=lowest
WizardStyle=modern
SetupIconFile=voicetype\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Buat shortcut di Desktop"; GroupDescription: "Shortcut tambahan:"
Name: "startup"; Description: "Jalankan otomatis saat Windows start"; GroupDescription: "Shortcut tambahan:"

[Files]
; config.yaml holds the user's API keys and settings - never overwrite it on
; a reinstall/update, or the user has to re-enter everything (onlyifdoesntexist
; keeps whatever is already in {app} and only writes it on a fresh install).
Source: "dist\VoiceType\*"; DestDir: "{app}"; Excludes: "config.yaml"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist\VoiceType\config.yaml"; DestDir: "{app}"; Flags: onlyifdoesntexist

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: startup

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Jalankan {#MyAppName} sekarang"; Flags: nowait postinstall skipifsilent
