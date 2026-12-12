; 回溯 0.0.2 installer (Inno Setup 6)
#define MyAppName "回溯"
#define MyAppVersion "0.0.2"
#define MyAppPublisher "回溯"
#define MyAppExeName "Huisu.exe"

[Setup]
AppId={{374DCA54-AA22-4FC3-AE8A-F8E2B6B28648}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={code:GetDefaultDir}
DefaultGroupName=回溯
DisableProgramGroupPage=yes
UsePreviousAppDir=no
AppendDefaultDirName=yes
UsePreviousGroup=no
UsePreviousTasks=no
DisableDirPage=no
PrivilegesRequired=lowest
OutputDir=..\release
OutputBaseFilename=huisu-0.0.2-win64-setup
SetupIconFile=..\web\favicon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
VersionInfoVersion=0.0.2.0
VersionInfoDescription=回溯 0.0.2
VersionInfoProductName=回溯

[Languages]
Name: "chinesesimp"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "添加快捷方式"; GroupDescription: "快捷方式："

[Files]
Source: "..\dist\Huisu\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "bin\MicrosoftEdgeWebview2Setup.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall

[InstallDelete]
Type: files; Name: "{app}\回溯.exe"
Type: filesandordirs; Name: "{autoprograms}\Huisu"
Type: files; Name: "{autoprograms}\Huisu.lnk"
Type: filesandordirs; Name: "{autoprograms}\回溯"
Type: files; Name: "{autodesktop}\Huisu.lnk"

[Icons]
Name: "{autoprograms}\回溯"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\回溯"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{tmp}\MicrosoftEdgeWebview2Setup.exe"; Parameters: "/silent /install"; StatusMsg: "正在准备内嵌 WebView2 运行时…"; Flags: waituntilterminated
Filename: "{app}\{#MyAppExeName}"; Description: "启动回溯"; Flags: nowait postinstall skipifsilent


[Code]
function GetCurrentProcessId: DWORD; external 'GetCurrentProcessId@kernel32.dll stdcall';

const
  LegacyUninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{374DCA54-AA22-4FC3-AE8A-F8E2B6B28648}_is1';

var
  OldAppDir: String;

function ReadInstallLocation(RootKey: Integer): String;
var
  Value: String;
begin
  Result := '';
  if RegQueryStringValue(RootKey, LegacyUninstallKey, 'InstallLocation', Value) then
    Result := Value;
end;

function GetDefaultDir(Param: String): String;
var
  Old: String;
  OldDefault: String;
  NewDefault: String;
begin
  NewDefault := ExpandConstant('{localappdata}\Programs\Huisu');
  OldDefault := ExpandConstant('{localappdata}\Programs\回溯');
  Old := ReadInstallLocation(HKCU);
  if Old = '' then
    Old := ReadInstallLocation(HKLM);
  if (Old <> '') and DirExists(Old) then
  begin
    Old := RemoveBackslashUnlessRoot(Old);
    if CompareText(Old, OldDefault) = 0 then
    begin
      Log('Mapped legacy default install location to: ' + NewDefault);
      Result := NewDefault;
    end
    else
    begin
      Log('Using previous custom install location: ' + Old);
      Result := Old;
    end;
    Exit;
  end;
  Result := NewDefault;
end;

function InitializeSetup(): Boolean;
begin
  OldAppDir := ReadInstallLocation(HKCU);
  if OldAppDir = '' then
    OldAppDir := ReadInstallLocation(HKLM);
  if OldAppDir <> '' then
    Log('Detected previous install: ' + OldAppDir);
  Result := True;
end;

procedure StopLegacyProcesses();
var
  ResultCode: Integer;
  CurrentPid: String;
begin
  CurrentPid := IntToStr(GetCurrentProcessId());
  // Never kill the setup/uninstaller itself or its process tree: if Setup was
  // launched from the app, /T would terminate this installer as a descendant.
  Exec(ExpandConstant('{cmd}'),
       '/c taskkill /F /FI "IMAGENAME eq 回溯.exe" /FI "PID ne ' + CurrentPid + '" >nul 2>&1', '',
       SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec(ExpandConstant('{cmd}'),
       '/c taskkill /F /FI "IMAGENAME eq Huisu.exe" /FI "PID ne ' + CurrentPid + '" >nul 2>&1', '',
       SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(800);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  // Also covers an in-place upgrade where the old app is still running.
  StopLegacyProcesses();
  Result := '';
end;

procedure CleanupLegacyInstall();
var
  OldPath: String;
  NewPath: String;
begin
  if OldAppDir = '' then
    Exit;
  OldPath := RemoveBackslashUnlessRoot(OldAppDir);
  NewPath := RemoveBackslashUnlessRoot(ExpandConstant('{app}'));
  if CompareText(OldPath, NewPath) = 0 then
    Exit;
  if not (FileExists(OldPath + '\回溯.exe') or FileExists(OldPath + '\Huisu.exe')) then
    Exit;
  if Pos(UpperCase(AddBackslash(NewPath)), UpperCase(AddBackslash(OldPath))) = 1 then
    Exit;
  if Pos(UpperCase(AddBackslash(OldPath)), UpperCase(AddBackslash(NewPath))) = 1 then
    Exit;

  Log('Removing legacy install at: ' + OldPath);
  StopLegacyProcesses();
  if DelTree(OldPath, True, True, True) then
    Log('Legacy install removed')
  else
    Log('Legacy install could not be fully removed');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    CleanupLegacyInstall();
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  // Close a running app before the uninstaller tries to delete its files.
  if CurUninstallStep = usUninstall then
  begin
    StopLegacyProcesses();
    Sleep(300);
  end;
end;
