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
DefaultGroupName=Huisu
DisableProgramGroupPage=yes
UsePreviousAppDir=no
UsePreviousGroup=no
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
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "快捷方式："; Flags: unchecked

[Files]
Source: "..\dist\Huisu\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "bin\MicrosoftEdgeWebview2Setup.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall

[InstallDelete]
Type: files; Name: "{app}\回溯.exe"

[Icons]
Name: "{group}\Huisu"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\Huisu"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{tmp}\MicrosoftEdgeWebview2Setup.exe"; Parameters: "/silent /install"; StatusMsg: "正在准备内嵌 WebView2 运行时…"; Flags: waituntilterminated
Filename: "{app}\{#MyAppExeName}"; Description: "启动回溯"; Flags: nowait postinstall skipifsilent


[Code]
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

function ReplaceLegacyName(Value: String): String;
var
  P: Integer;
begin
  Result := Value;
  P := Pos('回溯', Result);
  while P > 0 do
  begin
    Result := Copy(Result, 1, P - 1) + 'Huisu' +
              Copy(Result, P + Length('回溯'), Length(Result));
    P := Pos('回溯', Result);
  end;
end;

function GetDefaultDir(Param: String): String;
var
  Old: String;
begin
  Old := ReadInstallLocation(HKCU);
  if Old = '' then
    Old := ReadInstallLocation(HKLM);
  if (Old <> '') and DirExists(Old) then
  begin
    Result := ReplaceLegacyName(RemoveBackslashUnlessRoot(Old));
    Log('Using previous install location: ' + Result);
    Exit;
  end;
  Result := ExpandConstant('{localappdata}\Programs\Huisu');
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
begin
  Exec(ExpandConstant('{cmd}'), '/c taskkill /F /IM "回溯.exe" /T >nul 2>&1', '',
       SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec(ExpandConstant('{cmd}'), '/c taskkill /F /IM "Huisu.exe" /T >nul 2>&1', '',
       SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(500);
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

  DelTree(ExpandConstant('{autoprograms}\回溯'), True, True, True);
  DelTree(ExpandConstant('{commonprograms}\回溯'), True, True, True);
  DeleteFile(ExpandConstant('{autodesktop}\回溯.lnk'));
  DeleteFile(ExpandConstant('{commondesktop}\回溯.lnk'));
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    CleanupLegacyInstall();
end;
