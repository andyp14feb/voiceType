; Inno Setup script for VoiceType.
; Packages dist\VoiceType\ (built by build.ps1) into a single
; VoiceType-Setup.exe that installs the app, creates Start Menu /
; Desktop shortcuts, and optionally registers it to run at Windows
; startup. Run build_installer.ps1 instead of compiling this directly -
; it makes sure dist\VoiceType\ is built first.

#define MyAppName "VoiceType"
; Z (patch) is the project's git commit count, not hand-edited - see
; voicetype/version.py. build_installer.ps1 reads the just-built
; dist\VoiceType\build_info.txt and passes the real version in via
; /DMyAppVersionOverride=X.Y.Z; this hardcoded fallback is only used if
; installer.iss is compiled directly without going through that script.
#ifdef MyAppVersionOverride
  #define MyAppVersion MyAppVersionOverride
#else
  #define MyAppVersion "1.1.0"
#endif
#define MyAppPublisher "VoiceType"
#define MyAppExeName "VoiceType.exe"
; Used as-is (with braces) in Pascal code below; must be double-braced
; ({{...}) when referenced inside [Setup] values, where a single brace
; starts a constant-name lookup.
#define MyAppId "{B8C9A2E4-6F1D-4A3B-9E7C-VOICETYPE001}"
; build_installer.ps1 also passes /DMyOutputBaseFilenameOverride=
; VoiceType-Setup_yyyymmddhhmm_<commit>, so the installer's own filename
; carries exactly when (and from which commit) it was built - this
; hardcoded fallback is only used when installer.iss is compiled directly.
#ifdef MyOutputBaseFilenameOverride
  #define MyOutputBaseFilename MyOutputBaseFilenameOverride
#else
  #define MyOutputBaseFilename "VoiceType-Setup"
#endif

[Setup]
AppId={{B8C9A2E4-6F1D-4A3B-9E7C-VOICETYPE001}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=dist_installer
OutputBaseFilename={#MyOutputBaseFilename}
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

[Code]
// Returns the DisplayVersion of whatever VoiceType is currently installed
// (per-user or per-machine), or '' if none is found.
function GetInstalledVersion(): String;
var
  Value: String;
  UninstKey: String;
begin
  Result := '';
  UninstKey := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#MyAppId}_is1';
  if RegQueryStringValue(HKCU, UninstKey, 'DisplayVersion', Value) then
    Result := Value
  else if RegQueryStringValue(HKLM, UninstKey, 'DisplayVersion', Value) then
    Result := Value;
end;

// Compares two "a.b.c" version strings: <0 if V1<V2, 0 if equal, >0 if V1>V2.
function CompareVersion(V1, V2: String): Integer;
var
  P1, P2: Integer;
  N1, N2: Integer;
  S1, S2: String;
begin
  Result := 0;
  while (V1 <> '') or (V2 <> '') do
  begin
    P1 := Pos('.', V1);
    if P1 = 0 then begin S1 := V1; V1 := ''; end
    else begin S1 := Copy(V1, 1, P1 - 1); V1 := Copy(V1, P1 + 1, Length(V1)); end;

    P2 := Pos('.', V2);
    if P2 = 0 then begin S2 := V2; V2 := ''; end
    else begin S2 := Copy(V2, 1, P2 - 1); V2 := Copy(V2, P2 + 1, Length(V2)); end;

    N1 := StrToIntDef(S1, 0);
    N2 := StrToIntDef(S2, 0);
    if N1 <> N2 then
    begin
      if N1 < N2 then Result := -1 else Result := 1;
      exit;
    end;
  end;
end;

function InitializeSetup(): Boolean;
var
  InstalledVersion: String;
  Cmp: Integer;
  Msg: String;
begin
  Result := True;
  InstalledVersion := GetInstalledVersion();
  if InstalledVersion = '' then
    exit; // fresh install, nothing to compare against

  Cmp := CompareVersion(InstalledVersion, '{#MyAppVersion}');
  if Cmp = 0 then
  begin
    Msg := 'VoiceType v{#MyAppVersion} sudah terpasang (versi sama persis).' + #13#10 +
           'Lanjutkan untuk install ulang? (config.yaml dan API key Anda tidak akan dihapus)';
    Result := MsgBox(Msg, mbConfirmation, MB_YESNO) = IDYES;
  end
  else if Cmp > 0 then
  begin
    Msg := 'Versi yang terpasang saat ini (v' + InstalledVersion + ') lebih baru dari installer ini (v{#MyAppVersion}).' + #13#10 +
           'Melanjutkan akan menurunkan (downgrade) versi VoiceType. Lanjutkan?';
    Result := MsgBox(Msg, mbConfirmation, MB_YESNO) = IDYES;
  end
  else
  begin
    Msg := 'Memperbarui VoiceType dari v' + InstalledVersion + ' ke v{#MyAppVersion}.' + #13#10 +
           'config.yaml dan API key Anda akan tetap dipertahankan.';
    MsgBox(Msg, mbInformation, MB_OK);
  end;
end;
