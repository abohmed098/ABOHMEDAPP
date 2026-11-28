; ملف التثبيت (Setup) — بيتبنى تلقائياً على GitHub Actions بـ Inno Setup
#define AppName "تطبيق أبوحميد"
#define AppVer GetEnv("APP_VERSION")

[Setup]
SourceDir=..
AppId={{B6E2F1A4-5C3D-4E8B-9A7F-AB0E4ED00001}
AppName={#AppName}
AppVersion={#AppVer}
AppVerName={#AppName} {#AppVer}
AppPublisher=AboHmed Studio
AppPublisherURL=https://github.com/abohmed098/ABOHMEDAPP
DefaultDirName={autopf}\AboHmed Studio\ABOHMEDAPP
DisableProgramGroupPage=yes
DisableDirPage=no
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=dist
OutputBaseFilename=AboHmed_Setup
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\ABOHMEDAPP.exe
UninstallDisplayName={#AppName}
WizardStyle=modern
WizardImageFile=installer\wizard.bmp
WizardSmallImageFile=installer\wizard_small.bmp
Compression=lzma2/ultra
SolidCompression=yes
CloseApplications=yes
ShowLanguageDialog=no
LanguageDetectionMethod=none

[Languages]
#if FileExists(AddBackslash(SourcePath) + "Arabic.isl")
Name: "ar"; MessagesFile: "installer\Arabic.isl"
#endif
Name: "en"; MessagesFile: "compiler:Default.isl"

[Files]
Source: "dist\ABOHMEDAPP.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\ABOHMEDAPP.exe"
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\ABOHMEDAPP.exe"

[Run]
Filename: "{app}\ABOHMEDAPP.exe"; Description: "افتح {#AppName}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{cmd}"; Parameters: "/C taskkill /F /IM ABOHMED_*.exe"; Flags: runhidden; RunOnceId: "KillApps"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\apps"
Type: files; Name: "{app}\*.old"
Type: files; Name: "{userdesktop}\* - أبوحميد.lnk"
Type: files; Name: "{userdesktop}\* - أبوحميد.url"
