; Inno Setup 6 Script for VXNQR Smart Cleaner Pro v5.0 Desktop Studio
#ifndef MyAppVersion
  #define MyAppVersion "5.0.0"
#endif

[Setup]
AppId={{8E9D5C4F-34B9-47AF-9D14-VXNQR500CLEAN}
AppName=VXNQR Smart Cleaner Pro
AppVersion={#MyAppVersion}
AppPublisher=Nguyen Ngoc Dat (0xDAT)
AppPublisherURL=https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro
AppSupportURL=https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro/issues
DefaultDirName={autopf}\VXNQR Smart Cleaner Pro
DefaultGroupName=VXNQR Smart Cleaner Pro
DisableProgramGroupPage=yes
PrivilegesRequired=admin
OutputDir=.
OutputBaseFilename=VXNQR-Smart-Cleaner-Pro-Setup
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\VXNQR-Smart-Cleaner-Pro.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Tạo lối tắt kèm Icon Logo trên Desktop"; GroupDescription: "Tùy chọn thêm:"

[Files]
Source: "VXNQR-Smart-Cleaner-Pro.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "VXNQR-Smart-Cleaner-Pro.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\VXNQR Smart Cleaner Pro"; Filename: "{app}\VXNQR-Smart-Cleaner-Pro.exe"
Name: "{autodesktop}\VXNQR Smart Cleaner Pro"; Filename: "{app}\VXNQR-Smart-Cleaner-Pro.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\VXNQR-Smart-Cleaner-Pro.exe"; Description: "Mở VXNQR Smart Cleaner Pro v{#MyAppVersion} ngay"; Flags: nowait postinstall skipifsilent
