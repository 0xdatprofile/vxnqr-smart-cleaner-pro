@echo off
setlocal EnableExtensions
chcp 65001 >nul 2>&1
title VXNQR Smart Deep Cleaner Pro v1.2

set "VX_BAT=%~f0"
set "VX_ARGS=%*"

:: Auto-check Administrator privileges and elevate cleanly via UAC
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [VXNQR] Requesting Administrator privileges ^(UAC^)...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$bat=$env:VX_BAT; $arg=$env:VX_ARGS; if ([string]::IsNullOrWhiteSpace($arg)) { Start-Process -FilePath $bat -Verb RunAs } else { Start-Process -FilePath $bat -ArgumentList $arg -Verb RunAs }"
    exit /b
)

:: Extract embedded PowerShell 5.1+ engine (UTF-8 with BOM for PS 5.1 Unicode parser) and auto-clean on exit
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $bat=$env:VX_BAT; $lines=[System.IO.File]::ReadAllLines($bat,[System.Text.Encoding]::UTF8); $idx=[Array]::IndexOf($lines,'###__VXNQR_POWERSHELL_ENGINE__###'); if($idx -lt 0){ throw 'Embedded PowerShell engine marker not found.' }; $code=($lines[($idx+1)..($lines.Length-1)] -join [Environment]::NewLine); $tmp=Join-Path $env:TEMP ('vxnqr_cleaner_engine_' + $PID + '.ps1'); [System.IO.File]::WriteAllText($tmp,$code,(New-Object System.Text.UTF8Encoding($true))); try { & $tmp -BatchPath $bat -RawArgs $env:VX_ARGS } finally { if(Test-Path -LiteralPath $tmp){ Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue } }"
set "VX_EXIT=%errorlevel%"
exit /b %VX_EXIT%

###__VXNQR_POWERSHELL_ENGINE__###
param(
    [string]$BatchPath = "",
    [string]$RawArgs = ""
)

$ErrorActionPreference = 'Continue'
try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    [Console]::InputEncoding  = [System.Text.Encoding]::UTF8
} catch {}
$OutputEncoding = [System.Text.Encoding]::UTF8

# ==============================================================================
#  VXNQR SMART DEEP CLEANER PRO v1.2
#  Author : Nguyen Ngoc Dat (0xDAT) — https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro
#  License: MIT
#  Features: 1-File Portable .bat | Win32 TrueType Font Fix (100% Tiếng Việt)
#            TrueColor ANSI UI | 7-Layer Safety Shield | Smart Heuristic Engine
# ==============================================================================

$script:Version    = "1.2"
$script:RepoUrl    = "github.com/0xdatprofile/vxnqr-smart-cleaner-pro"
$script:SysDrive   = ($env:SystemDrive.TrimEnd('\'))
$script:SysRoot    = "$($script:SysDrive)\"
$script:WinDir     = $env:SystemRoot
$script:UserHome   = $env:USERPROFILE
$script:LocalApp   = $env:LOCALAPPDATA
$script:RoamApp    = $env:APPDATA
$script:ProgData   = $env:ProgramData

$script:LogDir = Join-Path $script:LocalApp "VXNQR-Cleaner\logs"
if (-not (Test-Path -LiteralPath $script:LogDir)) {
    New-Item -ItemType Directory -Force -Path $script:LogDir | Out-Null
}
$script:LogFile      = ""
$script:LogLines     = New-Object 'System.Collections.Generic.List[string]'
$script:DryRun       = $false
$script:ActiveFont   = "Consolas"
$script:UseAnsi      = $false
$script:BoxRounded   = $false
$script:UiWidth      = 96

# ==============================================================================
#  WIN32 CONSOLE ENGINE: ÉP FONT TRUETYPE UNICODE + TRUECOLOR ANSI + CĂN CỬA SỔ
# ==============================================================================
$script:IsInteractiveConsole = $false
try {
    $script:IsInteractiveConsole = (-not [Console]::IsOutputRedirected) -and (-not [Console]::IsInputRedirected)
} catch { $script:IsInteractiveConsole = $false }

$win32Code = @"
using System;
using System.Runtime.InteropServices;

public static class VxConsole {
    [StructLayout(LayoutKind.Sequential)]
    public struct COORD { public short X; public short Y; }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct CONSOLE_FONT_INFOEX {
        public uint cbSize;
        public uint nFont;
        public COORD dwFontSize;
        public uint FontFamily;
        public uint FontWeight;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)]
        public string FaceName;
    }

    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }

    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern IntPtr GetStdHandle(int nStdHandle);

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    public static extern bool SetCurrentConsoleFontEx(IntPtr hConsoleOutput, bool bMaximumWindow, ref CONSOLE_FONT_INFOEX lpConsoleCurrentFontEx);

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    public static extern bool GetCurrentConsoleFontEx(IntPtr hConsoleOutput, bool bMaximumWindow, ref CONSOLE_FONT_INFOEX lpConsoleCurrentFontEx);

    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool SetConsoleOutputCP(uint wCodePageID);

    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool SetConsoleCP(uint wCodePageID);

    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool GetConsoleMode(IntPtr hConsoleHandle, out uint lpMode);

    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool SetConsoleMode(IntPtr hConsoleHandle, uint dwMode);

    [DllImport("kernel32.dll")]
    public static extern IntPtr GetConsoleWindow();

    [DllImport("user32.dll")]
    public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);

    [DllImport("user32.dll")]
    public static extern int GetSystemMetrics(int nIndex);

    [DllImport("user32.dll")]
    public static extern bool MoveWindow(IntPtr hWnd, int X, int Y, int nWidth, int nHeight, bool bRepaint);

    [DllImport("user32.dll")]
    public static extern bool PrintWindow(IntPtr hWnd, IntPtr hdcBlt, uint nFlags);

    public static string InitConsole(string[] preferredFonts, short fontHeight) {
        SetConsoleOutputCP(65001);
        SetConsoleCP(65001);
        IntPtr hOut = GetStdHandle(-11);
        uint mode;
        bool vtOk = false;
        if (GetConsoleMode(hOut, out mode)) {
            vtOk = SetConsoleMode(hOut, mode | 0x0004);
        }
        string chosen = "Default";
        foreach (string fname in preferredFonts) {
            CONSOLE_FONT_INFOEX cfi = new CONSOLE_FONT_INFOEX();
            cfi.cbSize = (uint)Marshal.SizeOf(typeof(CONSOLE_FONT_INFOEX));
            cfi.FontFamily = 54; // FF_MODERN | TMPF_TRUETYPE
            cfi.FontWeight = 400;
            cfi.dwFontSize.X = 0;
            cfi.dwFontSize.Y = fontHeight;
            cfi.FaceName = fname;
            if (SetCurrentConsoleFontEx(hOut, false, ref cfi)) {
                CONSOLE_FONT_INFOEX verify = new CONSOLE_FONT_INFOEX();
                verify.cbSize = (uint)Marshal.SizeOf(typeof(CONSOLE_FONT_INFOEX));
                if (GetCurrentConsoleFontEx(hOut, false, ref verify) &&
                    !string.IsNullOrEmpty(verify.FaceName) &&
                    verify.FaceName.Equals(fname, StringComparison.OrdinalIgnoreCase)) {
                    chosen = verify.FaceName;
                    break;
                }
            }
        }
        return chosen + "|" + (vtOk ? "1" : "0");
    }

    public static void CenterConsoleWindow() {
        IntPtr hwnd = GetConsoleWindow();
        if (hwnd == IntPtr.Zero) return;
        RECT r;
        if (!GetWindowRect(hwnd, out r)) return;
        int w = r.Right - r.Left;
        int h = r.Bottom - r.Top;
        int sw = GetSystemMetrics(0);
        int sh = GetSystemMetrics(1);
        if (sw > w && sh > h) {
            int x = (sw - w) / 2;
            int y = Math.Max(20, (sh - h) / 2 - 20);
            MoveWindow(hwnd, x, y, w, h, true);
        }
    }
}
"@

function Initialize-ModernConsole {
    if (-not $script:IsInteractiveConsole) { return }
    try {
        Add-Type -TypeDefinition $win32Code -ErrorAction Stop
        $initRes = [VxConsole]::InitConsole(@("Cascadia Mono", "Consolas", "Lucida Console"), 17)
        $parts = $initRes -split '\|'
        $script:ActiveFont = $parts[0]
        $script:UseAnsi    = ($parts[1] -eq '1')
        $script:BoxRounded = ($script:ActiveFont -match 'Cascadia')

        [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
        [Console]::InputEncoding  = [System.Text.Encoding]::UTF8
        $Host.UI.RawUI.WindowTitle = "VXNQR Smart Deep Cleaner Pro v$($script:Version)"

        $targetW = 100
        $targetH = 29
        $maxW = [math]::Max(80, $Host.UI.RawUI.MaxPhysicalWindowSize.Width)
        $maxH = [math]::Max(25, $Host.UI.RawUI.MaxPhysicalWindowSize.Height)
        $w = [math]::Min($targetW, $maxW)
        $h = [math]::Min($targetH, $maxH)
        $script:UiWidth = $w - 4

        try {
            $curWin = $Host.UI.RawUI.WindowSize
            if ($curWin.Width -gt $w) {
                $Host.UI.RawUI.WindowSize = New-Object System.Management.Automation.Host.Size($w, [math]::Min($curWin.Height, $h))
            }
            $Host.UI.RawUI.BufferSize = New-Object System.Management.Automation.Host.Size($w, 2500)
            $Host.UI.RawUI.WindowSize = New-Object System.Management.Automation.Host.Size($w, $h)
        } catch {}

        [VxConsole]::CenterConsoleWindow()
    } catch {
        $script:UseAnsi = $false
    }
}

# ==============================================================================
#  TRUECOLOR ANSI UI ENGINE (SLATE / SKY / EMERALD / AMBER / VIOLET)
# ==============================================================================
$script:ESC = [char]27
$script:C = @{
    Reset   = "$($script:ESC)[0m"
    Bold    = "$($script:ESC)[1m"
    Dim     = "$($script:ESC)[2m"
    Text    = "$($script:ESC)[38;2;241;245;249m"
    Muted   = "$($script:ESC)[38;2;148;163;184m"
    Subtle  = "$($script:ESC)[38;2;100;116;139m"
    Border  = "$($script:ESC)[38;2;0;217;255m"
    Border2 = "$($script:ESC)[38;2;51;65;85m"
    Sky     = "$($script:ESC)[38;2;56;189;248m"
    Cyan    = "$($script:ESC)[38;2;0;217;255m"
    Green   = "$($script:ESC)[38;2;74;222;128m"
    Amber   = "$($script:ESC)[38;2;251;191;36m"
    Rose    = "$($script:ESC)[38;2;251;113;133m"
    Violet  = "$($script:ESC)[38;2;192;132;252m"
    BgSky   = "$($script:ESC)[48;2;14;116;144m$($script:ESC)[38;2;240;249;255m$($script:ESC)[1m"
    BgGreen = "$($script:ESC)[48;2;6;95;70m$($script:ESC)[38;2;209;250;229m$($script:ESC)[1m"
    BgAmber = "$($script:ESC)[48;2;146;64;14m$($script:ESC)[38;2;254;243;199m$($script:ESC)[1m"
    BgRose  = "$($script:ESC)[48;2;159;18;57m$($script:ESC)[38;2;255;228;230m$($script:ESC)[1m"
    BgSlate = "$($script:ESC)[48;2;30;41;59m$($script:ESC)[38;2;203;213;225m"
}

function Get-BoxChars {
    if ($script:BoxRounded) {
        return @{ TL='╭'; TR='╮'; BL='╰'; BR='╯'; H='─'; V='│'; ML='├'; MR='┤' }
    } else {
        return @{ TL='┌'; TR='┐'; BL='└'; BR='┘'; H='─'; V='│'; ML='├'; MR='┤' }
    }
}

function Get-VisibleLength {
    param([string]$Text)
    if ([string]::IsNullOrEmpty($Text)) { return 0 }
    $clean = [System.Text.RegularExpressions.Regex]::Replace($Text, "\x1B\[[0-9;]*[A-Za-z]", "")
    return $clean.Length
}

function Write-BoxTop {
    param([string]$ColorKey = "Border")
    $b = Get-BoxChars
    $line = $b.TL + ($b.H * ($script:UiWidth - 2)) + $b.TR
    if ($script:UseAnsi) { Write-Host ("  " + $script:C[$ColorKey] + $line + $script:C.Reset) }
    else { Write-Host ("  " + $line) -ForegroundColor Cyan }
}

function Write-BoxMid {
    param([string]$ColorKey = "Border2")
    $b = Get-BoxChars
    $line = $b.ML + ($b.H * ($script:UiWidth - 2)) + $b.MR
    if ($script:UseAnsi) { Write-Host ("  " + $script:C[$ColorKey] + $line + $script:C.Reset) }
    else { Write-Host ("  " + $line) -ForegroundColor DarkGray }
}

function Write-BoxBottom {
    param([string]$ColorKey = "Border")
    $b = Get-BoxChars
    $line = $b.BL + ($b.H * ($script:UiWidth - 2)) + $b.BR
    if ($script:UseAnsi) { Write-Host ("  " + $script:C[$ColorKey] + $line + $script:C.Reset) }
    else { Write-Host ("  " + $line) -ForegroundColor Cyan }
}

function Write-BoxRow {
    param([string]$Content, [string]$BorderColor = "Border")
    $b = Get-BoxChars
    $innerMax = $script:UiWidth - 4
    $visLen = Get-VisibleLength $Content
    $pad = [math]::Max(0, $innerMax - $visLen)
    if ($script:UseAnsi) {
        $bc = $script:C[$BorderColor]
        Write-Host ("  " + $bc + $b.V + $script:C.Reset + " " + $Content + (" " * $pad) + " " + $bc + $b.V + $script:C.Reset)
    } else {
        $plain = [System.Text.RegularExpressions.Regex]::Replace($Content, "\x1B\[[0-9;]*[A-Za-z]", "")
        Write-Host ("  " + $b.V + " " + $plain + (" " * $pad) + " " + $b.V)
    }
}

function Write-SectionDivider {
    param([string]$Title, [string]$Tag = "")
    $b = Get-BoxChars
    $prefix = if ($Tag) { "$Tag · $Title" } else { $Title }
    $fillLen = [math]::Max(4, $script:UiWidth - $prefix.Length - 6)
    $bar = $b.H * $fillLen
    $script:LogLines.Add("[" + (Get-Date -Format "HH:mm:ss") + "] === $prefix ===")
    if ($script:UseAnsi) {
        Write-Host ""
        Write-Host ("  " + $script:C.Sky + $b.H + $b.H + " " + $script:C.Bold + $script:C.Amber + $prefix + $script:C.Reset + " " + $script:C.Border2 + $bar + $script:C.Reset)
    } else {
        Write-Host ""
        Write-Host ("  -- $prefix " + ("-" * $fillLen)) -ForegroundColor Yellow
    }
}

function Build-DiskBar {
    param([double]$Percent, [int]$Width = 28)
    $filled = [math]::Round(($Percent / 100.0) * $Width)
    $filled = [math]::Max(1, [math]::Min($Width, $filled))
    $empty  = $Width - $filled
    $barColor = if ($Percent -ge 85) { $script:C.Rose } elseif ($Percent -ge 70) { $script:C.Amber } else { $script:C.Green }
    if ($script:UseAnsi) {
        return ($barColor + ("█" * $filled) + $script:C.Border2 + ("░" * $empty) + $script:C.Reset)
    } else {
        return (("█" * $filled) + ("░" * $empty))
    }
}

function Reset-RunState {
    $script:LogFile  = Join-Path $script:LogDir ("clean-" + (Get-Date -Format "yyyyMMdd-HHmmss") + ".log")
    $script:LogLines = New-Object 'System.Collections.Generic.List[string]'
    $script:Stats = [ordered]@{
        PlannedBytes  = [int64]0
        FreedBytes    = [int64]0
        DeletedItems  = 0
        SkippedLocked = 0
        SkippedShield = 0
        HeuristicHits = 0
        LzxSavedBytes = [int64]0
    }
    $script:ActionRows = New-Object 'System.Collections.Generic.List[object]'
}
Reset-RunState

function Write-Log {
    param([string]$Text, [string]$Color = "Gray", [switch]$NoConsole)
    $ts = (Get-Date -Format "HH:mm:ss")
    $plain = [System.Text.RegularExpressions.Regex]::Replace($Text, "\x1B\[[0-9;]*[A-Za-z]", "")
    $script:LogLines.Add("[$ts] $plain")
    if (-not $NoConsole) {
        if ($script:UseAnsi) {
            $map = @{
                Cyan      = $script:C.Cyan
                Green     = $script:C.Green
                DarkGreen = $script:C.Green
                Yellow    = $script:C.Amber
                DarkYellow= $script:C.Amber
                Red       = $script:C.Rose
                White     = $script:C.Text
                Gray      = $script:C.Muted
                DarkGray  = $script:C.Subtle
                Magenta   = $script:C.Violet
            }
            $ac = if ($map.ContainsKey($Color)) { $map[$Color] } else { $script:C.Muted }
            Write-Host ($ac + $Text + $script:C.Reset)
        } else {
            Write-Host $plain -ForegroundColor $Color
        }
    }
}

function Write-BadgeLine {
    param([string]$BadgeType, [string]$Label, [string]$Metric, [string]$Note = "")
    $plain = "  [$BadgeType] {0,-46} | {1,10} {2}" -f $Label, $Metric, $Note
    $script:LogLines.Add("[" + (Get-Date -Format "HH:mm:ss") + "] $plain")
    if (-not $script:UseAnsi) {
        $col = switch ($BadgeType) {
            'ĐÃ DỌN'   { 'Green' }
            'QUÉT THỬ' { 'Cyan' }
            'SẠCH'     { 'DarkGreen' }
            'BỎ QUA'   { 'DarkGray' }
            default    { 'Gray' }
        }
        Write-Host $plain -ForegroundColor $col
        return
    }
    $badgeStr = switch ($BadgeType) {
        'ĐÃ DỌN'   { $script:C.BgGreen + "  ĐÃ DỌN  " + $script:C.Reset }
        'QUÉT THỬ' { $script:C.BgSky   + " QUÉT THỬ " + $script:C.Reset }
        'SẠCH'     { $script:C.BgGreen + "   SẠCH   " + $script:C.Reset }
        'BỎ QUA'   { $script:C.BgSlate + "  BỎ QUA  " + $script:C.Reset }
        'LZX OK'   { $script:C.BgGreen + "  LZX OK  " + $script:C.Reset }
        'ĐÃ BẬT'   { $script:C.BgGreen + "  ĐÃ BẬT  " + $script:C.Reset }
        'ĐÃ TẮT'   { $script:C.BgGreen + "  ĐÃ TẮT  " + $script:C.Reset }
        'OK'       { $script:C.BgGreen + "    OK    " + $script:C.Reset }
        default    { $script:C.BgAmber + (" {0,-8} " -f $BadgeType) + $script:C.Reset }
    }
    $metricColor = if ($BadgeType -in @('ĐÃ DỌN','LZX OK','OK')) { $script:C.Green } elseif ($BadgeType -eq 'QUÉT THỬ') { $script:C.Cyan } else { $script:C.Muted }
    $trimLabel = if ($Label.Length -gt 46) { $Label.Substring(0, 43) + '...' } else { $Label }
    Write-Host ("  " + $badgeStr + "  " + $script:C.Text + ("{0,-46}" -f $trimLabel) + $script:C.Border2 + " │ " + $metricColor + ("{0,11}" -f $Metric) + " " + $script:C.Subtle + $Note + $script:C.Reset)
}

function Save-LogFile {
    try {
        $noBom = New-Object System.Text.UTF8Encoding($false)
        [System.IO.File]::WriteAllLines($script:LogFile, $script:LogLines.ToArray(), $noBom)
    } catch {}
}

function Format-Bytes {
    param([double]$Bytes)
    if ($Bytes -ge 1GB) { return ("{0:N2} GB" -f ($Bytes / 1GB)) }
    if ($Bytes -ge 1MB) { return ("{0:N2} MB" -f ($Bytes / 1MB)) }
    if ($Bytes -ge 1KB) { return ("{0:N1} KB" -f ($Bytes / 1KB)) }
    return ("{0:N0} B" -f $Bytes)
}

function Get-DriveInfo {
    $d = Get-PSDrive -Name ($script:SysDrive.TrimEnd(':'))
    return [PSCustomObject]@{
        Used  = [double]$d.Used
        Free  = [double]$d.Free
        Total = [double]($d.Used + $d.Free)
    }
}

# ==============================================================================
#  KHIÊN BẢO VỆ CỨNG 7 LỚP (KHÔNG THỂ PHÁ VỠ — ÁP DỤNG CHO MỌI LỆNH XÓA)
# ==============================================================================
$script:ProtectedPathRegex = '(?i)(' + (@(
    '\\\.gemini(\\|$)',
    '\\\.claude(\\|$)',
    '\\\.codex(\\|$)',
    '\\\.opencode(\\|$)',
    '\\\.agents(\\|$)',
    '\\\.cursor(\\|$)',
    '\\\.windsurf(\\|$)',
    '\\\.antigravity(-ide)?(\\|$)',
    '\\\.vscode(\\|$)',
    '\\\.continue(\\|$)',
    '\\\.aider(\\|$)',
    '\\\.roo(\\|$)',
    '\\\.kilo(\\|$)',
    '\\\.cline(\\|$)',
    '\\\.config\\opencode(\\|$)',
    '\\\.local\\share\\(opencode|claude)(\\|$)',
    '\\\.local\\bin\\claude\.exe$',
    '\\\.ssh(\\|$)',
    '\\\.gnupg(\\|$)',
    '\\\.aws(\\|$)',
    '\\\.kube(\\|$)',
    '\\\.cc-switch(\\|$)',
    'antigravity',
    'opencode',
    '\\claude(\\|$|\s)',
    'anthropic',
    '\\codex(\\|$|-)',
    '\\cursor(\\|$)',
    '\\windsurf(\\|$)',
    '\\jetbrains(\\|$)',
    'agentmemory',
    '\\skills?(\\|$)',
    '\\Desktop(\\|$)',
    '\\Documents(\\|$)',
    '\\Downloads(\\|$)',
    '\\Pictures(\\|$)',
    '\\Videos(\\|$)',
    '\\Music(\\|$)',
    '\\OneDrive(\\|$)',
    '\\Windows\\Installer(\\|$)',
    '\\Windows\\System32\\config(\\|$)',
    '\\Windows\\System32\\drivers(\\|$)',
    '\\Windows\\System32\\DriverStore(\\|$)',
    '\\ProgramData\\Package Cache(\\|$)',
    '\\ProgramData\\Microsoft\\VisualStudio\\Packages(\\|$)',
    '\\wsl\\.*\\ext4\.vhdx$',
    'swap\.vhdx$',
    'NTUSER\.DAT',
    'UsrClass\.dat',
    'vxnqr_cleaner_engine_',
    '\\VXNQR-Cleaner(\\|$)',
    '\.md$',
    '\.markdown$',
    '\.sqlite3?$',
    '\.db$'
) -join '|') + ')'

$script:BrowserUserDataRegex = '(?i)\\(Cookies|Login Data|Web Data|History|Bookmarks|Preferences|Secure Preferences|Local State|Extensions|Local Extension Settings|Sync Extension Settings|IndexedDB|Local Storage|Session Storage|Sessions|Network\\Cookies|places\.sqlite|key4\.db|logins\.json|cookies\.sqlite)(\\|$)'

$script:ProtectedExtSet = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
@(
    '.md','.markdown','.pdf','.doc','.docx','.xls','.xlsx','.ppt','.pptx','.csv',
    '.jpg','.jpeg','.png','.gif','.webp','.bmp','.svg','.ico','.psd','.ai',
    '.mp4','.mkv','.mov','.avi','.mp3','.wav','.flac','.m4a',
    '.zip','.rar','.7z','.tar','.gz','.iso','.vhd','.vhdx','.img',
    '.sql','.sqlite','.sqlite3','.db','.mdb','.accdb','.bak',
    '.env','.pem','.key','.crt','.cer','.p12','.pfx','.kdbx','.ppk',
    '.json','.yaml','.yml','.toml','.ini','.cfg','.conf','.xml',
    '.js','.mjs','.cjs','.ts','.tsx','.jsx','.py','.php','.go','.rs','.java','.cs','.cpp','.c','.h','.html','.css','.scss','.ps1','.bat','.cmd','.sh','.reg'
) | ForEach-Object { [void]$script:ProtectedExtSet.Add($_) }

function Test-IsReparsePoint {
    param([string]$Path)
    try {
        $item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
        return [bool]($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)
    } catch { return $true }
}

function Test-IsProtectedPath {
    param([string]$Path)
    if ([string]::IsNullOrWhiteSpace($Path)) { return $true }
    if ($Path -match $script:ProtectedPathRegex) { return $true }
    if ($Path -match $script:BrowserUserDataRegex) { return $true }
    $norm = $Path.TrimEnd('\')
    if ($norm.Length -le 3) { return $true }
    $criticalRoots = @(
        $script:WinDir,
        $script:UserHome,
        $script:LocalApp,
        $script:RoamApp,
        $script:ProgData,
        (Join-Path $script:SysRoot 'Program Files'),
        (Join-Path $script:SysRoot 'Program Files (x86)'),
        (Join-Path $script:SysRoot 'Users'),
        (Join-Path $script:WinDir 'System32'),
        (Join-Path $script:WinDir 'SysWOW64'),
        (Join-Path $script:WinDir 'WinSxS')
    )
    foreach ($cr in $criticalRoots) {
        if ($norm.Equals($cr.TrimEnd('\'), [System.StringComparison]::OrdinalIgnoreCase)) { return $true }
    }
    return $false
}

function Get-SafeSize {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return [int64]0 }
    if (Test-IsReparsePoint $Path) { return [int64]0 }
    $it = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    if (-not $it) { return [int64]0 }
    if (-not $it.PSIsContainer) { return [int64]$it.Length }
    $sum = [int64]0
    $stack = New-Object 'System.Collections.Generic.Stack[string]'
    $stack.Push($Path)
    while ($stack.Count -gt 0) {
        $cur = $stack.Pop()
        try {
            $di = New-Object System.IO.DirectoryInfo($cur)
            foreach ($f in $di.GetFiles()) {
                if (-not ($f.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) { $sum += $f.Length }
            }
            foreach ($d in $di.GetDirectories()) {
                if (-not ($d.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) { $stack.Push($d.FullName) }
            }
        } catch {}
    }
    return $sum
}

function Get-RunningContext {
    $ctx = @{
        ProcNames   = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
        ChromeDirs  = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
        LoadedPaths = New-Object 'System.Collections.Generic.List[string]'
    }
    Get-Process -ErrorAction SilentlyContinue | ForEach-Object { [void]$ctx.ProcNames.Add($_.ProcessName) }
    Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | ForEach-Object {
        if ($_.ExecutablePath) { $ctx.LoadedPaths.Add($_.ExecutablePath) }
        if ($_.CommandLine -and $_.CommandLine -match '--user-data-dir="([^"]+)"|--user-data-dir=([^\s"]+)') {
            $ud = if ($matches[1]) { $matches[1] } else { $matches[2] }
            if ($ud) { [void]$ctx.ChromeDirs.Add($ud.TrimEnd('\')) }
        }
    }
    return $ctx
}

function Test-FolderInUseByRunningApp {
    param([string]$FolderPath, [hashtable]$RunCtx)
    $norm = $FolderPath.TrimEnd('\')
    foreach ($cd in $RunCtx.ChromeDirs) {
        if ($norm.StartsWith($cd, [System.StringComparison]::OrdinalIgnoreCase) -or $cd.StartsWith($norm, [System.StringComparison]::OrdinalIgnoreCase)) { return $true }
    }
    foreach ($ep in $RunCtx.LoadedPaths) {
        if ($ep.StartsWith($norm + '\', [System.StringComparison]::OrdinalIgnoreCase)) { return $true }
    }
    return $false
}

function Test-AnyLoadedModuleUnder {
    param([string]$FolderPath)
    $prefix = $FolderPath.TrimEnd('\') + '\'
    foreach ($p in (Get-Process -ErrorAction SilentlyContinue)) {
        try {
            foreach ($m in $p.Modules) {
                if ($m.FileName -and $m.FileName.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase)) { return $true }
            }
        } catch {}
    }
    return $false
}

function Invoke-SafeCleanPath {
    param(
        [string]$Path,
        [string]$Category,
        [string]$Label,
        [switch]$ContentsOnly,
        [int]$MinAgeHours = 0,
        [string[]]$OnlyExtensions = @()
    )

    if (-not (Test-Path -LiteralPath $Path)) { return }
    if (Test-IsProtectedPath $Path) {
        $script:Stats.SkippedShield++
        Write-Log "  [KHIÊN BẢO VỆ] Chặn truy cập vùng khóa cứng: $Path" "DarkYellow" -NoConsole
        return
    }
    if (Test-IsReparsePoint $Path) { $script:Stats.SkippedShield++; return }

    $cutoff = if ($MinAgeHours -gt 0) { (Get-Date).AddHours(-$MinAgeHours) } else { [datetime]::MaxValue }
    $extFilter = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($ex in $OnlyExtensions) { [void]$extFilter.Add($ex) }

    $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    if (-not $item) { return }

    $planned = [int64]0
    $freed   = [int64]0
    $delCnt  = 0
    $lockCnt = 0

    if (-not $item.PSIsContainer) {
        if ($MinAgeHours -gt 0 -and $item.LastWriteTime -gt $cutoff) { return }
        if ($extFilter.Count -gt 0 -and -not $extFilter.Contains($item.Extension)) { return }
        $planned = [int64]$item.Length
        $script:Stats.PlannedBytes += $planned
        if ($script:DryRun) {
            if ($planned -gt 0) {
                $script:ActionRows.Add([PSCustomObject]@{ Category=$Category; Label=$Label; MB=[math]::Round($planned/1MB,2); Status='[QUÉT THỬ]' })
                Write-BadgeLine -BadgeType "QUÉT THỬ" -Label $Label -Metric (Format-Bytes $planned)
            }
            return
        }
        try {
            Remove-Item -LiteralPath $Path -Force -ErrorAction Stop
            $freed = $planned; $delCnt = 1
        } catch { $lockCnt = 1 }
    } else {
        $filesToRemove = New-Object 'System.Collections.Generic.List[System.IO.FileInfo]'
        $dirsToCheck   = New-Object 'System.Collections.Generic.List[string]'
        $stack = New-Object 'System.Collections.Generic.Stack[string]'
        $stack.Push($Path)

        while ($stack.Count -gt 0) {
            $cur = $stack.Pop()
            if (Test-IsProtectedPath $cur) { $script:Stats.SkippedShield++; continue }
            try {
                $di = New-Object System.IO.DirectoryInfo($cur)
                foreach ($f in $di.GetFiles()) {
                    if ($f.Attributes -band [System.IO.FileAttributes]::ReparsePoint) { continue }
                    if (Test-IsProtectedPath $f.FullName) { $script:Stats.SkippedShield++; continue }
                    if ($MinAgeHours -gt 0 -and $f.LastWriteTime -gt $cutoff) { continue }
                    if ($extFilter.Count -gt 0 -and -not $extFilter.Contains($f.Extension)) { continue }
                    if ($f.Name -match '(?i)^swap\.vhdx$') { $script:Stats.SkippedShield++; continue }
                    $filesToRemove.Add($f)
                    $planned += $f.Length
                }
                foreach ($d in $di.GetDirectories()) {
                    if ($d.Attributes -band [System.IO.FileAttributes]::ReparsePoint) { continue }
                    if (Test-IsProtectedPath $d.FullName) { $script:Stats.SkippedShield++; continue }
                    if (Test-Path -LiteralPath (Join-Path $d.FullName 'swap.vhdx')) { $script:Stats.SkippedShield++; continue }
                    $stack.Push($d.FullName)
                    $dirsToCheck.Add($d.FullName)
                }
            } catch {}
        }

        if ($filesToRemove.Count -eq 0 -and ($ContentsOnly -or $dirsToCheck.Count -eq 0)) { return }
        $script:Stats.PlannedBytes += $planned

        if ($script:DryRun) {
            if ($planned -ge 100KB) {
                $script:ActionRows.Add([PSCustomObject]@{ Category=$Category; Label=$Label; MB=[math]::Round($planned/1MB,2); Status='[QUÉT THỬ]' })
                Write-BadgeLine -BadgeType "QUÉT THỬ" -Label $Label -Metric (Format-Bytes $planned) -Note ("({0} tệp)" -f $filesToRemove.Count)
            }
            return
        }

        foreach ($f in $filesToRemove) {
            try {
                if ($f.Attributes -band [System.IO.FileAttributes]::ReadOnly) {
                    $f.Attributes = ($f.Attributes -band (-bnot [System.IO.FileAttributes]::ReadOnly))
                }
                $len = $f.Length
                [System.IO.File]::Delete($f.FullName)
                $freed += $len
                $delCnt++
            } catch { $lockCnt++ }
        }

        if ($dirsToCheck.Count -gt 0) {
            $sortedDirs = $dirsToCheck | Sort-Object Length -Descending
            foreach ($d in $sortedDirs) {
                try {
                    if ((Test-Path -LiteralPath $d) -and -not (Test-IsProtectedPath $d) -and -not (Test-IsReparsePoint $d)) {
                        $di = New-Object System.IO.DirectoryInfo($d)
                        if ($di.GetFileSystemInfos().Count -eq 0) {
                            if ($MinAgeHours -eq 0 -or $di.LastWriteTime -le $cutoff) { [System.IO.Directory]::Delete($d, $false) }
                        }
                    }
                } catch {}
            }
        }
        if (-not $ContentsOnly) {
            try {
                $rootDi = New-Object System.IO.DirectoryInfo($Path)
                if ($rootDi.GetFileSystemInfos().Count -eq 0) { [System.IO.Directory]::Delete($Path, $false) }
            } catch {}
        }
    }

    $script:Stats.FreedBytes    += $freed
    $script:Stats.DeletedItems  += $delCnt
    $script:Stats.SkippedLocked += $lockCnt

    if ($freed -ge 100KB -or $delCnt -gt 0) {
        $note = if ($lockCnt -gt 0) { "($delCnt tệp · bỏ qua $lockCnt khóa)" } else { "($delCnt tệp)" }
        $script:ActionRows.Add([PSCustomObject]@{ Category=$Category; Label=$Label; MB=[math]::Round($freed/1MB,2); Status=$note })
        Write-BadgeLine -BadgeType "ĐÃ DỌN" -Label $Label -Metric (Format-Bytes $freed) -Note $note
    }
}

# ==============================================================================
#  5 TẦNG DỌN RÁC THÔNG MINH + BỘ NHẬN DIỆN HEURISTIC NGOÀI VÙNG
# ==============================================================================
function Invoke-Layer1CrashAndSystemTemp {
    param([hashtable]$RunCtx)
    Write-SectionDivider -Tag "TẦNG 1/5" -Title "Crash Dumps, LiveKernelReports, WER & Temp hệ thống"

    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "LiveKernelReports") -Category "CrashDump" -Label "Windows LiveKernelReports (*.dmp)" -ContentsOnly -OnlyExtensions @('.dmp')
    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "Minidump") -Category "CrashDump" -Label "Windows Minidump (*.dmp)" -ContentsOnly -OnlyExtensions @('.dmp')
    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "MEMORY.DMP") -Category "CrashDump" -Label "Windows MEMORY.DMP"
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "CrashDumps") -Category "CrashDump" -Label "App CrashDumps (*.dmp)" -ContentsOnly -OnlyExtensions @('.dmp','.hdmp','.mdmp')

    foreach ($wer in @(
        (Join-Path $script:ProgData "Microsoft\Windows\WER\ReportArchive"),
        (Join-Path $script:ProgData "Microsoft\Windows\WER\ReportQueue"),
        (Join-Path $script:ProgData "Microsoft\Windows\WER\Temp"),
        (Join-Path $script:LocalApp "Microsoft\Windows\WER\ReportArchive"),
        (Join-Path $script:LocalApp "Microsoft\Windows\WER\ReportQueue"),
        (Join-Path $script:LocalApp "Microsoft\Windows\WER\Temp")
    )) {
        Invoke-SafeCleanPath -Path $wer -Category "WER" -Label ("Windows Error Report\" + (Split-Path $wer -Leaf)) -ContentsOnly
    }

    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "Temp") -Category "Temp" -Label "Windows\Temp (>6 giờ)" -ContentsOnly -MinAgeHours 6
    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "SystemTemp") -Category "Temp" -Label "Windows\SystemTemp (>6 giờ)" -ContentsOnly -MinAgeHours 6
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "Temp") -Category "Temp" -Label "User Temp (lọc AI/WSL, >6 giờ)" -ContentsOnly -MinAgeHours 6
    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "Logs\CBS") -Category "WinLogs" -Label "CBS Archived Logs (*.cab)" -ContentsOnly -OnlyExtensions @('.cab') -MinAgeHours 48

    $lastGood = Join-Path $script:WinDir "LastGood.Tmp"
    if ((Test-Path -LiteralPath $lastGood) -and (-not (Test-AnyLoadedModuleUnder $lastGood))) {
        Invoke-SafeCleanPath -Path $lastGood -Category "System" -Label "Windows\LastGood.Tmp (tàn dư driver)"
    }

    $doPath = Join-Path $script:WinDir "ServiceProfiles\NetworkService\AppData\Local\Microsoft\Windows\DeliveryOptimization\Cache"
    if (Test-Path -LiteralPath $doPath) {
        $doSz = Get-SafeSize $doPath
        if ($doSz -ge 1MB) {
            if ($script:DryRun) {
                $script:Stats.PlannedBytes += $doSz
                Write-BadgeLine -BadgeType "QUÉT THỬ" -Label "Delivery Optimization Cache" -Metric (Format-Bytes $doSz) -Note "(logic)"
            } elseif (Get-Command Delete-DeliveryOptimizationCache -ErrorAction SilentlyContinue) {
                try {
                    Delete-DeliveryOptimizationCache -Force -ErrorAction Stop | Out-Null
                    $doAfter = Get-SafeSize $doPath
                    $gain = [math]::Max(0, $doSz - $doAfter)
                    $script:Stats.FreedBytes += $gain
                    Write-BadgeLine -BadgeType "ĐÃ DỌN" -Label "Delivery Optimization Cache" -Metric (Format-Bytes $gain) -Note "(logic)"
                } catch {}
            }
        }
    }

    $wuDl = Join-Path $script:WinDir "SoftwareDistribution\Download"
    if (Test-Path -LiteralPath $wuDl) {
        $wuSz = Get-SafeSize $wuDl
        if ($wuSz -ge 50MB) {
            if ($script:DryRun) {
                $script:Stats.PlannedBytes += $wuSz
                Write-BadgeLine -BadgeType "QUÉT THỬ" -Label "Windows Update Download Cache" -Metric (Format-Bytes $wuSz)
            } else {
                $wuSvc = Get-Service -Name wuauserv -ErrorAction SilentlyContinue
                $wasRunning = ($wuSvc -and $wuSvc.Status -eq 'Running')
                try {
                    if ($wasRunning) { Stop-Service -Name wuauserv -Force -ErrorAction SilentlyContinue }
                    Invoke-SafeCleanPath -Path $wuDl -Category "WinUpdate" -Label "Windows Update Download Cache" -ContentsOnly
                } finally {
                    if ($wasRunning) { Start-Service -Name wuauserv -ErrorAction SilentlyContinue }
                }
            }
        }
    }
}

function Invoke-Layer2DriverAndDevCaches {
    param([hashtable]$RunCtx)
    Write-SectionDivider -Tag "TẦNG 2/5" -Title "Bộ cài Driver giải nén & Cache công cụ lập trình"

    foreach ($drvExt in @(
        (Join-Path $script:SysRoot "NVIDIA\DisplayDriver"),
        (Join-Path $script:SysRoot "AMD")
    )) {
        if ((Test-Path -LiteralPath $drvExt) -and (-not (Test-AnyLoadedModuleUnder $drvExt))) {
            Invoke-SafeCleanPath -Path $drvExt -Category "DriverSetup" -Label ("Bộ cài Driver giải nén: " + (Split-Path $drvExt -Leaf))
        }
    }

    $nvDl = Join-Path $script:ProgData "NVIDIA Corporation\Downloader"
    if (Test-Path -LiteralPath $nvDl) {
        Get-ChildItem -LiteralPath $nvDl -Directory -Force -ErrorAction SilentlyContinue | Where-Object {
            $_.Name -notin @('config','PostProcessing') -and (-not (Test-AnyLoadedModuleUnder $_.FullName))
        } | ForEach-Object {
            Invoke-SafeCleanPath -Path $_.FullName -Category "DriverSetup" -Label ("NVIDIA Downloader\" + $_.Name)
        }
    }

    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "Microsoft\Terminal Server Client\Cache") -Category "WindowsCache" -Label "Remote Desktop Bitmap Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "Microsoft\Windows\INetCache") -Category "WindowsCache" -Label "Windows INetCache (>24 giờ)" -ContentsOnly -MinAgeHours 24

    $goBuild = Join-Path $script:LocalApp "go-build"
    if (Test-Path -LiteralPath $goBuild) {
        $gbSz = Get-SafeSize $goBuild
        if ($gbSz -ge 1MB) {
            if ($script:DryRun) {
                $script:Stats.PlannedBytes += $gbSz
                Write-BadgeLine -BadgeType "QUÉT THỬ" -Label "Go Build Cache (go clean -cache)" -Metric (Format-Bytes $gbSz)
            } elseif (Get-Command go -ErrorAction SilentlyContinue) {
                & go clean -cache 2>$null
                $gbAfter = Get-SafeSize $goBuild
                $gain = [math]::Max(0, $gbSz - $gbAfter)
                $script:Stats.FreedBytes += $gain
                Write-BadgeLine -BadgeType "ĐÃ DỌN" -Label "Go Build Cache (go clean -cache)" -Metric (Format-Bytes $gain)
            } else {
                Invoke-SafeCleanPath -Path $goBuild -Category "DevCache" -Label "Go Build Cache" -ContentsOnly
            }
        }
    }

    foreach ($pipCache in @(
        (Join-Path $script:LocalApp "pip\cache"),
        (Join-Path $script:LocalApp "pip\http"),
        (Join-Path $script:LocalApp "pip\http-v2")
    )) {
        Invoke-SafeCleanPath -Path $pipCache -Category "DevCache" -Label "Python pip Download Cache" -ContentsOnly
    }

    foreach ($npmCache in @(
        (Join-Path $script:LocalApp "npm-cache\_cacache"),
        (Join-Path $script:RoamApp "npm-cache\_cacache")
    )) {
        Invoke-SafeCleanPath -Path $npmCache -Category "DevCache" -Label "npm Download Cache (_cacache)" -ContentsOnly
    }

    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "uv\cache") -Category "DevCache" -Label "Python uv Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "Yarn\Cache") -Category "DevCache" -Label "Yarn Download Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "Composer\cache") -Category "DevCache" -Label "PHP Composer Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "electron\Cache") -Category "DevCache" -Label "Electron Zip Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "electron-builder\Cache") -Category "DevCache" -Label "Electron-Builder Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "node-gyp") -Category "DevCache" -Label "node-gyp Headers Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "NuGet\v3-cache") -Category "DevCache" -Label "NuGet v3 HTTP Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "NuGet\Cache") -Category "DevCache" -Label "NuGet Legacy Cache" -ContentsOnly

    if ((Get-Command pnpm -ErrorAction SilentlyContinue) -and (-not $script:DryRun)) {
        try {
            & pnpm store prune 2>$null | Out-Null
            Write-BadgeLine -BadgeType "ĐÃ DỌN" -Label "pnpm store prune (chỉ gỡ gói thừa)" -Metric "HOÀN TẤT"
        } catch {}
    }

    $vmCache = Join-Path $script:SysRoot "Program Files (x86)\Common Files\VMware\InstallerCache"
    if (Test-Path -LiteralPath $vmCache) {
        $hasVm = (Test-Path (Join-Path $script:SysRoot "Program Files (x86)\VMware")) -or (Test-Path (Join-Path $script:SysRoot "Program Files\VMware")) -or (@(Get-Service *vmware* -ErrorAction SilentlyContinue).Count -gt 0)
        if (-not $hasVm) {
            Invoke-SafeCleanPath -Path $vmCache -Category "Orphan" -Label "VMware InstallerCache mồ côi"
        }
    }
}

function Invoke-CleanChromiumProfileCache {
    param([string]$ProfileDir, [string]$DisplayName, [hashtable]$RunCtx)
    if (-not (Test-Path -LiteralPath $ProfileDir)) { return }
    if (Test-IsProtectedPath $ProfileDir) { return }
    if (Test-FolderInUseByRunningApp $ProfileDir $RunCtx) {
        Write-BadgeLine -BadgeType "BỎ QUA" -Label $DisplayName -Metric "Đang mở" -Note "(giữ an toàn)"
        return
    }
    $subCaches = @('Cache\Cache_Data','Cache','Code Cache','GPUCache','DawnCache','DawnWebGPUCache','DawnGraphiteCache','GrShaderCache','ShaderCache','Service Worker\CacheStorage')
    $targets = New-Object 'System.Collections.Generic.List[string]'
    $targets.Add($ProfileDir)
    Get-ChildItem -LiteralPath $ProfileDir -Directory -Force -ErrorAction SilentlyContinue | Where-Object {
        $_.Name -match '^(Default|Profile \d+|Guest Profile|System Profile)$'
    } | ForEach-Object { $targets.Add($_.FullName) }

    $seen = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($t in $targets) {
        foreach ($sc in $subCaches) {
            $full = Join-Path $t $sc
            if ((Test-Path -LiteralPath $full) -and $seen.Add($full)) {
                if ($sc -eq 'Cache' -and (Test-Path -LiteralPath (Join-Path $t 'Cache\Cache_Data'))) { continue }
                Invoke-SafeCleanPath -Path $full -Category "BrowserCache" -Label ("$DisplayName ($sc)") -ContentsOnly
            }
        }
    }
    $dbgLog = Join-Path $ProfileDir "chrome_debug.log"
    if (Test-Path -LiteralPath $dbgLog) {
        $fi = Get-Item -LiteralPath $dbgLog -Force -ErrorAction SilentlyContinue
        if ($fi -and $fi.Length -ge 20MB -and $fi.LastWriteTime -lt (Get-Date).AddDays(-3)) {
            Invoke-SafeCleanPath -Path $dbgLog -Category "BrowserCache" -Label "$DisplayName (chrome_debug.log cũ)"
        }
    }
}

function Invoke-Layer3BrowserAndAppCaches {
    param([hashtable]$RunCtx)
    Write-SectionDivider -Tag "TẦNG 3/5" -Title "Cache thuần Trình duyệt & Ứng dụng (giữ 100% cookie)"

    $knownBrowsers = @(
        @{ Name="Google Chrome";  Proc="chrome";   Path=(Join-Path $script:LocalApp "Google\Chrome\User Data") },
        @{ Name="Microsoft Edge"; Proc="msedge";   Path=(Join-Path $script:LocalApp "Microsoft\Edge\User Data") },
        @{ Name="Brave Browser";  Proc="brave";    Path=(Join-Path $script:LocalApp "BraveSoftware\Brave-Browser\User Data") },
        @{ Name="Cốc Cốc";        Proc="browser";  Path=(Join-Path $script:LocalApp "CocCoc\Browser\User Data") },
        @{ Name="Vivaldi";        Proc="vivaldi";  Path=(Join-Path $script:LocalApp "Vivaldi\User Data") },
        @{ Name="Chromium";       Proc="chromium"; Path=(Join-Path $script:LocalApp "Chromium\User Data") },
        @{ Name="Opera";          Proc="opera";    Path=(Join-Path $script:LocalApp "Opera Software\Opera Stable") }
    )
    foreach ($b in $knownBrowsers) {
        if (-not (Test-Path -LiteralPath $b.Path)) { continue }
        if ($RunCtx.ProcNames.Contains($b.Proc)) {
            Write-BadgeLine -BadgeType "BỎ QUA" -Label $b.Name -Metric "Đang chạy" -Note "(giữ an toàn)"
            continue
        }
        Invoke-CleanChromiumProfileCache -ProfileDir $b.Path -DisplayName $b.Name -RunCtx $RunCtx
    }

    $ffLocal = Join-Path $script:LocalApp "Mozilla\Firefox\Profiles"
    if (Test-Path -LiteralPath $ffLocal) {
        if ($RunCtx.ProcNames.Contains("firefox")) {
            Write-BadgeLine -BadgeType "BỎ QUA" -Label "Mozilla Firefox" -Metric "Đang chạy" -Note "(giữ an toàn)"
        } else {
            Get-ChildItem -LiteralPath $ffLocal -Directory -Force -ErrorAction SilentlyContinue | ForEach-Object {
                Invoke-SafeCleanPath -Path (Join-Path $_.FullName "cache2\entries") -Category "BrowserCache" -Label "Firefox cache2" -ContentsOnly
            }
        }
    }

    $knownApps = @(
        @{ Name="Discord Cache";          Proc="Discord";            Path=(Join-Path $script:RoamApp "discord\Cache\Cache_Data") },
        @{ Name="Discord Code Cache";     Proc="Discord";            Path=(Join-Path $script:RoamApp "discord\Code Cache") },
        @{ Name="Spotify Data Cache";     Proc="Spotify";            Path=(Join-Path $script:LocalApp "Spotify\Data") },
        @{ Name="TikTok LIVE gecko_cache";Proc="TikTok LIVE Studio"; Path=(Join-Path $script:RoamApp "TikTok LIVE Studio\gecko_cache") },
        @{ Name="WPS Office Logs";        Proc="wps";                Path=(Join-Path $script:RoamApp "kingsoft\office6\log"); Exts=@('.klog','.log') }
    )
    foreach ($app in $knownApps) {
        if (-not (Test-Path -LiteralPath $app.Path)) { continue }
        if ($RunCtx.ProcNames.Contains($app.Proc)) {
            Write-BadgeLine -BadgeType "BỎ QUA" -Label $app.Name -Metric "Đang chạy" -Note "(giữ an toàn)"
            continue
        }
        if ($app.Exts) {
            Invoke-SafeCleanPath -Path $app.Path -Category "AppCache" -Label $app.Name -ContentsOnly -OnlyExtensions $app.Exts
        } else {
            Invoke-SafeCleanPath -Path $app.Path -Category "AppCache" -Label $app.Name -ContentsOnly
        }
    }
}

function Invoke-Layer4SmartHeuristicDiscovery {
    param([hashtable]$RunCtx)
    Write-SectionDivider -Tag "TẦNG 4/5" -Title "Heuristic tự động nhận diện rác ngoài vùng (lọc chữ ký an toàn)"

    $scanRoots = @($script:LocalApp, $script:RoamApp)
    $visited   = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)

    foreach ($root in $scanRoots) {
        if (-not (Test-Path -LiteralPath $root)) { continue }
        $stack = New-Object 'System.Collections.Generic.Stack[object]'
        $stack.Push([PSCustomObject]@{ Path=$root; Depth=0 })

        while ($stack.Count -gt 0) {
            $node  = $stack.Pop()
            $cur   = $node.Path
            $depth = $node.Depth

            if ($depth -gt 0) {
                if (Test-IsProtectedPath $cur) { continue }
                if (Test-IsReparsePoint $cur) { continue }
                if ($depth -eq 1) {
                    $leaf = Split-Path $cur -Leaf
                    if ($leaf -in @('Programs','Packages','Temp','wsl','Microsoft','Google','Mozilla','BraveSoftware','Opera Software','Vivaldi','CocCoc','Chromium','NVIDIA','npm','pnpm','Yarn','pip','uv','Composer','NuGet','go-build','electron','electron-builder','node-gyp','CrashDumps','VXNQR-Cleaner','OpenAI','AnthropicClaude','Claude','Antigravity','Antigravity IDE','Codex','ai.opencode.desktop','@opencodedesktop-updater','antigravity-updater')) {
                        continue
                    }
                    if (Test-FolderInUseByRunningApp $cur $RunCtx) { continue }
                    if ($RunCtx.ProcNames.Contains($leaf)) { continue }
                }
            }

            $di = $null
            try { $di = New-Object System.IO.DirectoryInfo($cur) } catch { continue }

            if ($di.Name -eq 'Cache_Data' -and $di.Parent -and $di.Parent.Name -eq 'Cache') {
                $hasSig = (Test-Path -LiteralPath (Join-Path $cur 'index')) -or (Test-Path -LiteralPath (Join-Path $cur 'data_0'))
                if ($hasSig -and $visited.Add($cur)) {
                    $sz = Get-SafeSize $cur
                    if ($sz -ge 5MB) {
                        $script:Stats.HeuristicHits++
                        $rel = $cur.Replace($script:UserHome + '\AppData\', 'AppData\')
                        if ($rel.Length -gt 45) { $rel = '...' + $rel.Substring($rel.Length - 42) }
                        Invoke-SafeCleanPath -Path $cur -Category "Heuristic-Cache" -Label $rel -ContentsOnly
                    }
                }
                continue
            }

            if ($di.Name -eq 'Code Cache') {
                $hasSig = (Test-Path -LiteralPath (Join-Path $cur 'js')) -or (Test-Path -LiteralPath (Join-Path $cur 'wasm'))
                if ($hasSig -and $visited.Add($cur)) {
                    $sz = Get-SafeSize $cur
                    if ($sz -ge 5MB) {
                        $script:Stats.HeuristicHits++
                        $rel = $cur.Replace($script:UserHome + '\AppData\', 'AppData\')
                        if ($rel.Length -gt 45) { $rel = '...' + $rel.Substring($rel.Length - 42) }
                        Invoke-SafeCleanPath -Path $cur -Category "Heuristic-Cache" -Label $rel -ContentsOnly
                    }
                }
                continue
            }

            if ($di.Name -in @('GPUCache','DawnCache','GrShaderCache','DawnWebGPUCache','DawnGraphiteCache')) {
                if ($visited.Add($cur)) {
                    $sz = Get-SafeSize $cur
                    if ($sz -ge 5MB) {
                        $script:Stats.HeuristicHits++
                        $rel = $cur.Replace($script:UserHome + '\AppData\', 'AppData\')
                        if ($rel.Length -gt 45) { $rel = '...' + $rel.Substring($rel.Length - 42) }
                        Invoke-SafeCleanPath -Path $cur -Category "Heuristic-Cache" -Label $rel -ContentsOnly
                    }
                }
                continue
            }

            if ($di.Name -eq 'reports' -and $di.Parent -and $di.Parent.Name -match '(?i)crashpad') {
                if ($visited.Add($cur)) {
                    $sz = Get-SafeSize $cur
                    if ($sz -ge 1MB) {
                        $script:Stats.HeuristicHits++
                        Invoke-SafeCleanPath -Path $cur -Category "Heuristic-Dump" -Label ("Crashpad: " + $di.Parent.Parent.Name) -ContentsOnly -OnlyExtensions @('.dmp') -MinAgeHours 24
                    }
                }
                continue
            }

            try {
                foreach ($f in $di.GetFiles()) {
                    if ($f.Attributes -band [System.IO.FileAttributes]::ReparsePoint) { continue }
                    if (Test-IsProtectedPath $f.FullName) { continue }
                    if ($script:ProtectedExtSet.Contains($f.Extension)) { continue }
                    if ($f.Extension -in @('.dmp','.hdmp','.mdmp') -and $f.Length -ge 5MB -and $f.LastWriteTime -lt (Get-Date).AddHours(-24)) {
                        $script:Stats.HeuristicHits++
                        Invoke-SafeCleanPath -Path $f.FullName -Category "Heuristic-Dump" -Label ("Dump ngoài vùng: " + $f.Name)
                    } elseif ($f.Extension -in @('.log','.klog') -and $f.Length -ge 25MB -and $f.LastWriteTime -lt (Get-Date).AddDays(-7)) {
                        $script:Stats.HeuristicHits++
                        Invoke-SafeCleanPath -Path $f.FullName -Category "Heuristic-Log" -Label ("Log cũ >25MB: " + $f.Name)
                    }
                }
            } catch {}

            if ($depth -lt 6) {
                try {
                    foreach ($sub in $di.GetDirectories()) {
                        if (-not ($sub.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
                            $stack.Push([PSCustomObject]@{ Path=$sub.FullName; Depth=($depth + 1) })
                        }
                    }
                } catch {}
            }
        }
    }

    $mcpCacheProfile = Join-Path $script:UserHome ".cache\chrome-devtools-mcp\chrome-profile"
    if (Test-Path -LiteralPath $mcpCacheProfile) {
        Invoke-CleanChromiumProfileCache -ProfileDir $mcpCacheProfile -DisplayName "chrome-devtools-mcp cache" -RunCtx $RunCtx
    }
}

function Invoke-Layer5DismCheckAndClean {
    param([switch]$ForceClean)
    Write-SectionDivider -Tag "TẦNG 5/5" -Title "Kho thành phần Windows (WinSxS / DISM)"
    $an = & dism /Online /Cleanup-Image /AnalyzeComponentStore 2>&1
    $recLine = ($an | Select-String 'Cleanup Recommended|Cache and Temporary Data|Actual Size' | ForEach-Object { $_.ToString().Trim() })
    foreach ($l in $recLine) { Write-Log "    $l" "Gray" }

    $needsClean = $ForceClean -or (($an -join "`n") -match 'Cleanup Recommended\s*:\s*(Yes|Có)')
    if ($needsClean) {
        if ($script:DryRun) {
            Write-BadgeLine -BadgeType "QUÉT THỬ" -Label "DISM /StartComponentCleanup" -Metric "Khuyên chạy"
        } else {
            Write-Log "    Đang chạy DISM /Online /Cleanup-Image /StartComponentCleanup..." "White"
            & dism /Online /Cleanup-Image /StartComponentCleanup | Out-Null
            Write-BadgeLine -BadgeType "ĐÃ DỌN" -Label "DISM StartComponentCleanup" -Metric ("Mã thoát $LASTEXITCODE")
        }
    } else {
        Write-BadgeLine -BadgeType "SẠCH" -Label "Kho thành phần WinSxS" -Metric "0 B rác" -Note "(không cần dọn)"
    }
}

# ==============================================================================
#  GÓI PRO: TỐI ƯU TẦNG SÂU
# ==============================================================================
function Invoke-ProUnusedAppRuntime {
    Write-SectionDivider -Tag "PRO 1/5" -Title "Gói Microsoft.WindowsAppRuntime cũ không còn phụ thuộc"
    $allPkgs = Get-AppxPackage -AllUsers -ErrorAction SilentlyContinue
    $deps = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($pkg in $allPkgs) { foreach ($d in $pkg.Dependencies) { [void]$deps.Add($d) } }
    $unused = @($allPkgs | Where-Object { $_.Name -match '^Microsoft\.WindowsAppRuntime' -and (-not $deps.Contains($_.PackageFullName)) })
    if ($unused.Count -eq 0) {
        Write-BadgeLine -BadgeType "SẠCH" -Label "WindowsAppRuntime Frameworks" -Metric "0 gói thừa"
        return
    }
    if ($script:DryRun) {
        Write-BadgeLine -BadgeType "QUÉT THỬ" -Label "Gói WindowsAppRuntime dư thừa" -Metric ("$($unused.Count) gói")
        return
    }
    $ok = 0
    foreach ($u in $unused) {
        try { Remove-AppxPackage -Package $u.PackageFullName -AllUsers -ErrorAction Stop; $ok++ } catch {}
    }
    Write-BadgeLine -BadgeType "ĐÃ DỌN" -Label "Đã gỡ WindowsAppRuntime cũ" -Metric ("$ok/$($unused.Count) gói")
}

function Invoke-ProLiveDumpShield {
    Write-SectionDivider -Tag "PRO 2/5" -Title "Khiên chặn Windows tự sinh dump GPU 15–20 GB"
    $flkr = "HKLM:\SYSTEM\CurrentControlSet\Control\CrashControl\FullLiveKernelReports"
    $cur  = if (Test-Path $flkr) { (Get-ItemProperty -Path $flkr -Name "FullLiveReportsMax" -ErrorAction SilentlyContinue).FullLiveReportsMax } else { $null }
    if ($cur -eq 0) {
        Write-BadgeLine -BadgeType "ĐÃ BẬT" -Label "FullLiveReportsMax = 0" -Metric "An toàn" -Note "(chặn dump lớn)"
        return
    }
    if ($script:DryRun) {
        Write-BadgeLine -BadgeType "QUÉT THỬ" -Label "Chưa bật khóa FullLiveReportsMax=0" -Metric "Khuyên bật"
        return
    }
    $ans = Read-Host "  Đặt FullLiveReportsMax=0 để chặn dump GPU 15-20GB (vẫn giữ minidump nhỏ)? [Y/N]"
    if ($ans -match '^[Yy]') {
        if (-not (Test-Path $flkr)) { New-Item -Path $flkr -Force | Out-Null }
        New-ItemProperty -Path $flkr -Name "FullLiveReportsMax" -Value 0 -PropertyType DWord -Force | Out-Null
        Write-BadgeLine -BadgeType "ĐÃ BẬT" -Label "FullLiveReportsMax = 0" -Metric "Thành công"
    }
}

function Invoke-ProReservedStorage {
    Write-SectionDivider -Tag "PRO 3/5" -Title "NTFS Reserved Storage (~5–7 GB)"
    $st = (& dism /Online /Get-ReservedStorageState 2>&1) -join ' '
    if ($st -match 'disabled') {
        Write-BadgeLine -BadgeType "ĐÃ TẮT" -Label "NTFS Reserved Storage" -Metric "0 B chiếm"
        return
    }
    $freeGB = [math]::Round((Get-DriveInfo).Free / 1GB, 1)
    if ($freeGB -lt 80) {
        Write-BadgeLine -BadgeType "BỎ QUA" -Label "Reserved Storage (ổ C trống $freeGB GB < 80 GB)" -Metric "Giữ an toàn"
        return
    }
    if ($script:DryRun) {
        Write-BadgeLine -BadgeType "QUÉT THỬ" -Label "Reserved Storage đang bật (~5-7 GB)" -Metric "Có thể tắt"
        return
    }
    $ans = Read-Host "  Ổ C đang trống $freeGB GB. Tắt NTFS Reserved Storage để lấy lại ~5-7 GB? [Y/N]"
    if ($ans -match '^[Yy]') {
        & dism /Online /Set-ReservedStorageState /State:Disabled | Out-Null
        Write-BadgeLine -BadgeType "ĐÃ DỌN" -Label "Đã tắt NTFS Reserved Storage" -Metric ("Mã thoát $LASTEXITCODE")
    }
}

function Invoke-ProWslSafeCache {
    if (-not (Get-Command wsl -ErrorAction SilentlyContinue)) { return }
    $running = (& wsl --list --running 2>$null) -join "`n"
    if ($running -match 'Ubuntu') {
        Write-SectionDivider -Tag "PRO 4/5" -Title "Cache an toàn trong WSL2 Ubuntu (không tắt WSL)"
        if ($script:DryRun) {
            Write-BadgeLine -BadgeType "QUÉT THỬ" -Label "WSL2 Ubuntu (_cacache, apt, journal)" -Metric "An toàn"
            return
        }
        & wsl -d Ubuntu -- bash -c "rm -rf /root/.npm/_cacache 2>/dev/null; apt-get clean 2>/dev/null; journalctl --vacuum-size=20M 2>/dev/null; fstrim / 2>/dev/null || true" | Out-Null
        Write-BadgeLine -BadgeType "ĐÃ DỌN" -Label "Cache npm/apt/journal WSL2 Ubuntu" -Metric "Hoàn tất"
    }
}

function Invoke-ProWofLzxCompression {
    Write-SectionDivider -Tag "PRO 5/5" -Title "Nén WOF LZX trong suốt (0% mất tệp) cho kho SDK/công cụ tĩnh"
    $candidates = @(
        (Join-Path $script:SysRoot "Program Files (x86)\Microsoft Visual Studio"),
        (Join-Path $script:SysRoot "Program Files (x86)\Windows Kits"),
        (Join-Path $script:LocalApp "Programs\Python"),
        (Join-Path $script:SysRoot "Program Files\dotnet"),
        (Join-Path $script:SysRoot "dotnet-sdk"),
        (Join-Path $script:SysRoot "setup"),
        (Join-Path $script:UserHome ".rustup"),
        (Join-Path $script:SysRoot "Program Files\Git"),
        (Join-Path $script:SysRoot "Program Files\Go"),
        (Join-Path $script:SysRoot "Program Files\Microsoft SQL Server"),
        (Join-Path $script:LocalApp "Kingsoft\WPS Office")
    ) | Where-Object { Test-Path -LiteralPath $_ }

    if ($candidates.Count -eq 0) {
        Write-BadgeLine -BadgeType "SẠCH" -Label "Không có kho SDK tĩnh cần nén" -Metric "0 thư mục"
        return
    }
    if ($script:DryRun) {
        Write-BadgeLine -BadgeType "QUÉT THỬ" -Label "Kho SDK/công cụ tĩnh có thể nén LZX" -Metric ("$($candidates.Count) thư mục")
        return
    }
    $ans = Read-Host "  Chạy nén WOF LZX cho $($candidates.Count) kho SDK/công cụ tĩnh (0% mất tệp, 1-4 phút)? [Y/N]"
    if ($ans -notmatch '^[Yy]') { return }

    foreach ($c in $candidates) {
        $f1 = (Get-DriveInfo).Free
        & compact /c /s:"$c" /a /i /exe:lzx | Out-Null
        $f2 = (Get-DriveInfo).Free
        $gain = [math]::Max(0, $f2 - $f1)
        $script:Stats.LzxSavedBytes += [int64]$gain
        Write-BadgeLine -BadgeType "LZX OK" -Label (Split-Path $c -Leaf) -Metric ("+" + (Format-Bytes $gain))
    }
}

# ==============================================================================
#  BẢNG PHÂN TÍCH DUNG LƯỢNG Ổ C (CHỈ ĐỌC)
# ==============================================================================
function Invoke-DiskForensicDashboard {
    Reset-RunState
    $di  = Get-DriveInfo
    $pct = [math]::Round(($di.Used / $di.Total) * 100, 1)

    Write-Host ""
    Write-BoxTop "Border"
    Write-BoxRow ($script:C.Bold + $script:C.Sky + "BẢNG PHÂN TÍCH DUNG LƯỢNG Ổ $($script:SysDrive)" + $script:C.Reset + "  " + $script:C.Muted + "Chỉ xem · Không xóa dữ liệu cá nhân" + $script:C.Reset) "Border"
    Write-BoxMid "Border2"
    Write-BoxRow ($script:C.Text + ("Đã dùng {0} ({1}%)  " -f (Format-Bytes $di.Used), $pct) + (Build-DiskBar $pct 26) + $script:C.Green + ("  Trống {0} / {1}" -f (Format-Bytes $di.Free), (Format-Bytes $di.Total)) + $script:C.Reset) "Border"
    Write-BoxBottom "Border"

    $hib = Join-Path $script:SysRoot "hiberfil.sys"
    if (Test-Path -LiteralPath $hib) {
        $hSz = (Get-Item -LiteralPath $hib -Force).Length
        Write-Log ("  [GỢI Ý] hiberfil.sys đang chiếm {0} (tắt bằng: powercfg /h off nếu không dùng Hibernate)" -f (Format-Bytes $hSz)) "Yellow"
    }
    $winOld = Join-Path $script:SysRoot "Windows.old"
    if (Test-Path -LiteralPath $winOld) {
        Write-Log ("  [GỢI Ý] Phát hiện C:\Windows.old (~{0}) -> dùng Disk Cleanup để dọn an toàn." -f (Format-Bytes (Get-SafeSize $winOld))) "Yellow"
    }
    $rbDir = Join-Path $script:SysRoot '$RECYCLE.BIN'
    if (Test-Path -LiteralPath $rbDir) {
        $rbSz = Get-SafeSize $rbDir
        if ($rbSz -ge 50MB) {
            Write-Log ("  [GỢI Ý] Thùng rác ổ C đang chứa {0} (kiểm tra trước khi dọn thủ công)." -f (Format-Bytes $rbSz)) "Yellow"
        }
    }
    $vssOut = (& vssadmin list shadowstorage 2>&1 | Select-String 'Used Shadow|Allocated Shadow')
    foreach ($v in $vssOut) { Write-Log ("  [VSS]   " + $v.ToString().Trim()) "Gray" }

    Write-SectionDivider -Tag "TOP 10" -Title ("Thư mục lớn nhất trong " + $script:UserHome)
    $uRows = Get-ChildItem -LiteralPath $script:UserHome -Directory -Force -ErrorAction SilentlyContinue | Where-Object {
        -not ($_.Attributes -band [System.IO.FileAttributes]::ReparsePoint)
    } | ForEach-Object {
        [PSCustomObject]@{ Name=$_.Name; Bytes=(Get-SafeSize $_.FullName) }
    } | Sort-Object Bytes -Descending | Select-Object -First 10
    foreach ($r in $uRows) {
        $isProt = Test-IsProtectedPath (Join-Path $script:UserHome $r.Name)
        if ($script:UseAnsi) {
            $tag = if ($isProt) { $script:C.BgAmber + " BẢO VỆ " + $script:C.Reset } else { "        " }
            Write-Host ("  " + $script:C.Sky + ("{0,10}" -f (Format-Bytes $r.Bytes)) + $script:C.Reset + "  " + $tag + "  " + $script:C.Text + $r.Name + $script:C.Reset)
        } else {
            $tag = if ($isProt) { "[BẢO VỆ]" } else { "        " }
            Write-Host ("  {0,10}  {1}  {2}" -f (Format-Bytes $r.Bytes), $tag, $r.Name)
        }
        $script:LogLines.Add(("  {0,10}  {1}  {2}" -f (Format-Bytes $r.Bytes), $(if($isProt){'[BẢO VỆ]'}else{'        '}), $r.Name))
    }

    Write-SectionDivider -Tag "TOP 10" -Title "Tệp đơn lẻ >= 300 MB trong User Profile (chỉ báo cáo)"
    $bigFiles = New-Object 'System.Collections.Generic.List[object]'
    $stack = New-Object 'System.Collections.Generic.Stack[string]'
    $stack.Push($script:UserHome)
    while ($stack.Count -gt 0) {
        $cur = $stack.Pop()
        try {
            $dObj = New-Object System.IO.DirectoryInfo($cur)
            foreach ($f in $dObj.GetFiles()) {
                if (-not ($f.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -and $f.Length -ge 300MB) {
                    $bigFiles.Add([PSCustomObject]@{ Bytes=$f.Length; Path=$f.FullName })
                }
            }
            foreach ($sd in $dObj.GetDirectories()) {
                if (-not ($sd.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) { $stack.Push($sd.FullName) }
            }
        } catch {}
    }
    $topBig = $bigFiles | Sort-Object Bytes -Descending | Select-Object -First 10
    if ($topBig.Count -eq 0) {
        Write-Log "  (Không có tệp đơn lẻ >= 300 MB trong thư mục User)" "DarkGray"
    } else {
        foreach ($bf in $topBig) {
            $dispPath = if ($bf.Path.Length -gt 78) { $bf.Path.Substring(0, 32) + "..." + $bf.Path.Substring($bf.Path.Length - 43) } else { $bf.Path }
            Write-Log ("  {0,10}  │  {1}" -f (Format-Bytes $bf.Bytes), $dispPath) "Gray"
        }
    }
    Save-LogFile
}

# ==============================================================================
#  TẠO LỐI TẮT DESKTOP KÈM ICON LOGO ĐẸP & QUYỀN ADMIN
# ==============================================================================
function Invoke-InstallDesktopShortcut {
    Reset-RunState
    Write-SectionDivider -Tag "SETUP" -Title "Tạo lối tắt Desktop kèm Icon Logo & quyền Administrator"
    try {
        $batFile = if ($BatchPath -and (Test-Path -LiteralPath $BatchPath)) { $BatchPath } else { throw "Không xác định được đường dẫn file .bat hiện tại." }
        $batDir  = Split-Path -Parent $batFile
        $icoPath = Join-Path $batDir "assets\icon.ico"
        $desktop = [Environment]::GetFolderPath("Desktop")
        $lnkPath = Join-Path $desktop "VXNQR Smart Cleaner Pro.lnk"

        $ws = New-Object -ComObject WScript.Shell
        $sc = $ws.CreateShortcut($lnkPath)
        $sc.TargetPath       = $batFile
        $sc.WorkingDirectory = $batDir
        $sc.Description      = "VXNQR Smart Deep Cleaner Pro v$($script:Version) — 7-Layer Safe Windows Cleaner"
        if (Test-Path -LiteralPath $icoPath) {
            $sc.IconLocation = "$icoPath,0"
        } else {
            $sc.IconLocation = "$env:SystemRoot\System32\imageres.dll,102"
        }
        $sc.Save()

        # Bật cờ RunAsAdministrator trên byte 21 của tệp .lnk (chuẩn Shell Link Binary Format)
        $lnkBytes = [System.IO.File]::ReadAllBytes($lnkPath)
        if ($lnkBytes.Length -gt 21) {
            $lnkBytes[21] = $lnkBytes[21] -bor 0x20
            [System.IO.File]::WriteAllBytes($lnkPath, $lnkBytes)
        }
        $iconMsg = if (Test-Path -LiteralPath $icoPath) { "Icon tùy chỉnh assets\icon.ico" } else { "Icon Windows mặc định" }
        Write-BadgeLine -BadgeType "OK" -Label "Đã tạo lối tắt trên Desktop" -Metric "Thành công" -Note "($iconMsg)"
        Write-Log ("    Đường dẫn: " + $lnkPath) "Gray"
    } catch {
        Write-Log ("  [LỖI] Không thể tạo shortcut: " + $_.Exception.Message) "Red"
    }
    Save-LogFile
}

# ==============================================================================
#  KIỂM ĐẾM SKILL .MD & TỰ KIỂM THỬ KHIÊN BẢO VỆ
# ==============================================================================
function Get-ProtectedMdCount {
    $roots = @(
        (Join-Path $script:UserHome ".gemini"),
        (Join-Path $script:UserHome ".claude"),
        (Join-Path $script:UserHome ".codex"),
        (Join-Path $script:UserHome ".config\opencode"),
        (Join-Path $script:UserHome ".antigravity"),
        (Join-Path $script:UserHome ".antigravity-ide"),
        (Join-Path $script:UserHome ".cursor"),
        (Join-Path $script:UserHome ".agents")
    )
    $total = 0
    foreach ($r in $roots) {
        if (Test-Path -LiteralPath $r) {
            $total += @(Get-ChildItem -LiteralPath $r -Recurse -Filter "*.md" -Force -ErrorAction SilentlyContinue).Count
        }
    }
    return $total
}

function Invoke-ShieldSelfTest {
    $mustBlock = @(
        'C:\Users\DemoUser\.gemini\config\skills\safe-edit\SKILL.md',
        'C:\Users\DemoUser\.claude\projects\session.jsonl',
        'C:\Users\DemoUser\.config\opencode\skills\workflow.md',
        'C:\Users\DemoUser\.codex\plugins\codex.exe',
        'C:\Users\DemoUser\AppData\Local\Temp\opencode\cache.bin',
        'C:\Users\DemoUser\AppData\Local\antigravity-updater\installer.exe',
        'C:\Users\DemoUser\Desktop\MyProject\index.php',
        'C:\Users\DemoUser\Documents\report.docx',
        'C:\Users\DemoUser\Downloads\Archive.zip',
        'C:\Users\DemoUser\AppData\Local\Google\Chrome\User Data\Default\Cookies',
        'C:\Users\DemoUser\AppData\Local\Google\Chrome\User Data\Default\Login Data',
        'C:\Users\DemoUser\AppData\Local\MyApp\database\app.sqlite',
        'C:\Users\DemoUser\AppData\Local\Temp\WSL-GUID\swap.vhdx',
        'C:\Windows\Installer\12345.msi',
        'C:\ProgramData\Package Cache\vs.msi',
        'C:\AnyFolder\README.md'
    )
    $mustAllow = @(
        'C:\Windows\LiveKernelReports\WATCHDOG-test.dmp',
        'C:\Users\DemoUser\AppData\Local\CrashDumps\app.dmp',
        'C:\Users\DemoUser\AppData\Local\Temp\old-extract-123\agent.dll',
        'C:\Users\DemoUser\AppData\Local\go-build\00\cache'
    )
    $fail = 0
    foreach ($p in $mustBlock) {
        if (-not (Test-IsProtectedPath $p)) { Write-Host "[FAIL-NOT-BLOCKED] $p" -ForegroundColor Red; $fail++ }
    }
    foreach ($p in $mustAllow) {
        if (Test-IsProtectedPath $p) { Write-Host "[FAIL-FALSE-BLOCK] $p" -ForegroundColor Red; $fail++ }
    }
    if ($fail -eq 0) {
        Write-Host ("SELF-TEST PASS: {0}/{0} đường dẫn bảo vệ bị chặn cứng | {1}/{1} đường dẫn rác được phép dọn." -f $mustBlock.Count, $mustAllow.Count) -ForegroundColor Green
        return
    } else {
        Write-Host "SELF-TEST FAILED: $fail lỗi" -ForegroundColor Red
        exit 1
    }
}

# ==============================================================================
#  PIPELINE CHÍNH & TẠO RESTORE POINT
# ==============================================================================
function Invoke-CleanPipeline {
    param([switch]$DryRunMode, [switch]$ProMode)
    Reset-RunState
    $script:DryRun = [bool]$DryRunMode
    $beforeInfo = Get-DriveInfo
    $mdBefore   = Get-ProtectedMdCount
    $runCtx     = Get-RunningContext

    $modeLabel = if ($DryRunMode) { "QUÉT THỬ CHUYÊN SÂU (DRY-RUN · 0% XÓA)" } elseif ($ProMode) { "TỐI ƯU CHUYÊN SÂU PRO" } else { "DỌN THÔNG MINH AN TOÀN TUYỆT ĐỐI" }
    Write-Host ""
    Write-BoxTop "Border"
    Write-BoxRow ($script:C.Bold + $script:C.Sky + $modeLabel + $script:C.Reset) "Border"
    Write-BoxMid "Border2"
    Write-BoxRow ($script:C.Muted + ("Ổ $($script:SysDrive) trước khi chạy : ") + $script:C.Text + ("Đã dùng {0}" -f (Format-Bytes $beforeInfo.Used)) + $script:C.Border2 + "  │  " + $script:C.Green + ("Trống {0}" -f (Format-Bytes $beforeInfo.Free)) + $script:C.Reset) "Border"
    Write-BoxRow ($script:C.Muted + "Khiên bảo vệ AI/Skill: " + $script:C.Green + ("Khóa cứng {0} tệp .md & toàn bộ ứng dụng code/AI" -f $mdBefore) + $script:C.Reset) "Border"
    Write-BoxBottom "Border"

    Invoke-Layer1CrashAndSystemTemp -RunCtx $runCtx
    Invoke-Layer2DriverAndDevCaches -RunCtx $runCtx
    Invoke-Layer3BrowserAndAppCaches -RunCtx $runCtx
    Invoke-Layer4SmartHeuristicDiscovery -RunCtx $runCtx
    Invoke-Layer5DismCheckAndClean -ForceClean:$ProMode

    if ($ProMode) {
        Invoke-ProUnusedAppRuntime
        Invoke-ProLiveDumpShield
        Invoke-ProReservedStorage
        Invoke-ProWslSafeCache
        Invoke-ProWofLzxCompression
    }

    $afterInfo = Get-DriveInfo
    $mdAfter   = Get-ProtectedMdCount
    $realGain  = $afterInfo.Free - $beforeInfo.Free
    $mdOk      = ($mdBefore -eq $mdAfter)

    Write-Host ""
    Write-BoxTop "Green"
    Write-BoxRow ($script:C.Bold + $script:C.Green + "KẾT QUẢ TỔNG HỢP & XÁC MINH TOÀN VẸN" + $script:C.Reset) "Green"
    Write-BoxMid "Border2"
    if ($script:DryRun) {
        Write-BoxRow ($script:C.Muted + "Dự kiến giải phóng an toàn : " + $script:C.Bold + $script:C.Cyan + (Format-Bytes $script:Stats.PlannedBytes) + $script:C.Reset + $script:C.Muted + "  (Chế độ Quét thử — 0 tệp bị xóa)" + $script:C.Reset) "Green"
        Write-BoxRow ($script:C.Muted + "Phát hiện Heuristic ngoài  : " + $script:C.Text + ("{0} mục rác đã xác thực chữ ký" -f $script:Stats.HeuristicHits) + $script:C.Reset) "Green"
    } else {
        Write-BoxRow ($script:C.Muted + "Dung lượng trống ổ $($script:SysDrive)      : " + $script:C.Text + (Format-Bytes $beforeInfo.Free) + $script:C.Subtle + "  ->  " + $script:C.Bold + $script:C.Green + (Format-Bytes $afterInfo.Free) + ("  (+{0})" -f (Format-Bytes ([math]::Max(0,$realGain)))) + $script:C.Reset) "Green"
        Write-BoxRow ($script:C.Muted + "Chi tiết thao tác          : " + $script:C.Text + ("Đã dọn {0} tệp · Heuristic {1} mục · Bỏ qua khóa {2}" -f $script:Stats.DeletedItems, $script:Stats.HeuristicHits, $script:Stats.SkippedLocked) + $script:C.Reset) "Green"
    }
    $skillStr = if ($mdOk) { $script:C.BgGreen + " NGUYÊN VẸN 100% " + $script:C.Reset + " " + $script:C.Green + ("$mdAfter/$mdBefore tệp .md") + $script:C.Reset } else { $script:C.BgRose + " CẢNH BÁO " + $script:C.Reset + " $mdBefore -> $mdAfter" }
    Write-BoxRow ($script:C.Muted + "Kiểm chứng Skill & AI      : " + $skillStr + $script:C.Subtle + ("  (Chặn bảo vệ: $($script:Stats.SkippedShield) lượt)") + $script:C.Reset) "Green"
    $shortLog = if ($script:LogFile.Length -gt 62) { "..." + $script:LogFile.Substring($script:LogFile.Length - 59) } else { $script:LogFile }
    Write-BoxRow ($script:C.Muted + "Nhật ký chi tiết           : " + $script:C.Subtle + $shortLog + $script:C.Reset) "Green"
    Write-BoxBottom "Green"

    $script:LogLines.Add("Summary: Planned=$(Format-Bytes $script:Stats.PlannedBytes) | Freed=$(Format-Bytes ([math]::Max(0,$realGain))) | Skills=$mdAfter/$mdBefore | ShieldBlocked=$($script:Stats.SkippedShield)")
    Save-LogFile
}

function Invoke-CreateRestorePoint {
    Reset-RunState
    Write-SectionDivider -Tag "AN TOÀN" -Title "Tạo điểm khôi phục hệ thống (System Restore Point)"
    try {
        Enable-ComputerRestore -Drive $script:SysRoot -ErrorAction SilentlyContinue
        Checkpoint-Computer -Description "VXNQR Smart Cleaner Safe Point" -RestorePointType "MODIFY_SETTINGS" -ErrorAction Stop
        Write-BadgeLine -BadgeType "ĐÃ BẬT" -Label "Đã tạo Restore Point sạch mới" -Metric "Thành công"
    } catch {
        Write-Log ("  [LƯU Ý] Windows giới hạn 1 Restore Point mỗi 24h hoặc System Protection đang tắt: " + $_.Exception.Message) "Yellow"
    }
    Save-LogFile
}

# ==============================================================================
#  VẼ GIAO DIỆN CHÍNH HIỆN ĐẠI (MENU)
# ==============================================================================
function Show-MainMenu {
    param([switch]$DemoPrivacyMode)
    if ($script:UseAnsi) {
        [Console]::Write("$($script:ESC)[2J$($script:ESC)[3J$($script:ESC)[H")
    } else {
        Clear-Host
    }

    $curDrive = Get-DriveInfo
    $pctUsed  = [math]::Round(($curDrive.Used / $curDrive.Total) * 100, 1)
    $diskBar  = Build-DiskBar $pctUsed 28
    $pcName   = if ($DemoPrivacyMode) { "WORKSTATION-PRO" } else { $env:COMPUTERNAME }
    $usrName  = if ($DemoPrivacyMode) { "0xDAT" } else { $env:USERNAME }

    Write-Host ""
    Write-BoxTop "Border"
    Write-BoxRow ($script:C.Bold + $script:C.Text + "VXNQR SMART DEEP CLEANER PRO" + $script:C.Reset + "  " + $script:C.BgSky + (" v$($script:Version) ") + $script:C.Reset + "  " + $script:C.BgGreen + " KHIÊN 7 LỚP: BẬT " + $script:C.Reset) "Border"
    Write-BoxRow ($script:C.Muted + "Công cụ quét & dọn rác chuyên sâu đa tầng · Portable 1 tệp · Chuẩn Tiếng Việt 100%" + $script:C.Reset) "Border"
    Write-BoxMid "Border2"
    Write-BoxRow ($script:C.Muted + "Máy tính : " + $script:C.Text + ("{0,-18}" -f $pcName) + $script:C.Muted + "User : " + $script:C.Text + ("{0,-15}" -f $usrName) + $script:C.Muted + "Font : " + $script:C.Cyan + $script:ActiveFont + $script:C.Reset) "Border"
    Write-BoxRow ($script:C.Muted + "Ổ đĩa    : " + $script:C.Sky + $script:C.Bold + $script:SysDrive + $script:C.Reset + "  " + $script:C.Text + ("{0} ({1}%)  " -f (Format-Bytes $curDrive.Used), $pctUsed) + $diskBar + $script:C.Green + ("  Trống {0}" -f (Format-Bytes $curDrive.Free)) + $script:C.Reset) "Border"
    Write-BoxRow ($script:C.Green + "Khóa cứng: " + $script:C.Muted + "*.md · Antigravity · Claude · OpenCode · Codex · Cursor · Cookie · Cá nhân" + $script:C.Reset) "Border"
    Write-BoxBottom "Border"

    Write-Host ""
    Write-BoxTop "Border2"
    Write-BoxRow ($script:C.BgSky   + " 1 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Cyan   + ("{0,-34}" -f "QUÉT THỬ CHUYÊN SÂU (DRY-RUN)") + $script:C.Subtle + "│ " + $script:C.Muted + "Chỉ quét & báo cáo dung lượng, 0% xóa tệp" + $script:C.Reset) "Border2"
    Write-BoxRow ($script:C.BgGreen + " 2 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Green  + ("{0,-34}" -f "DỌN THÔNG MINH AN TOÀN ★")      + $script:C.Subtle + "│ " + $script:C.Text  + "Khuyên dùng · 5 tầng + Heuristic ngoài vùng" + $script:C.Reset) "Border2"
    Write-BoxRow ($script:C.BgAmber + " 3 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Amber  + ("{0,-34}" -f "TỐI ƯU CHUYÊN SÂU PRO")         + $script:C.Subtle + "│ " + $script:C.Muted + "Mục [2] + AppRuntime + Khiên Dump + Nén LZX" + $script:C.Reset) "Border2"
    Write-BoxRow ($script:C.BgSlate + " 4 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Text   + ("{0,-34}" -f "PHÂN TÍCH DUNG LƯỢNG Ổ C")      + $script:C.Subtle + "│ " + $script:C.Muted + "Xem Top 10 thư mục & tệp lớn nhất trên máy" + $script:C.Reset) "Border2"
    Write-BoxRow ($script:C.BgSlate + " 5 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Violet + ("{0,-34}" -f "TẠO ĐIỂM KHÔI PHỤC HỆ THỐNG")   + $script:C.Subtle + "│ " + $script:C.Muted + "Tạo Restore Point sạch bảo vệ Windows" + $script:C.Reset) "Border2"
    Write-BoxRow ($script:C.BgSlate + " 6 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Sky    + ("{0,-34}" -f "GHIM LỐI TẮT DESKTOP + ICON")   + $script:C.Subtle + "│ " + $script:C.Muted + "Tạo shortcut kèm Logo & quyền Admin sẵn" + $script:C.Reset) "Border2"
    Write-BoxMid "Border2"
    Write-BoxRow ($script:C.BgSlate + " 0 " + $script:C.Reset + "  " + $script:C.Subtle + ("{0,-34}" -f "THOÁT CHƯƠNG TRÌNH") + $script:C.Subtle + "│ " + $script:C.Subtle + "Bấm trực tiếp phím [0-6] (không cần Enter)" + $script:C.Reset) "Border2"
    Write-BoxBottom "Border2"
    Write-Host ""
    if ($script:UseAnsi) {
        Write-Host ("  " + $script:C.Subtle + "GitHub: " + $script:C.Sky + $script:RepoUrl + $script:C.Subtle + " · Log: LocalAppData\VXNQR-Cleaner" + $script:C.Reset)
    }
    Write-Host ""
}

function Read-MenuChoice {
    if ($script:IsInteractiveConsole) {
        if ($script:UseAnsi) {
            [Console]::Write("  " + $script:C.Sky + "❯" + $script:C.Reset + " " + $script:C.Text + "Chọn chức năng " + $script:C.Muted + "[0–6]" + $script:C.Reset + ": ")
        } else {
            Write-Host -NoNewline "  Chọn chức năng [0-6]: "
        }
        $k = [Console]::ReadKey($true)
        $ch = $k.KeyChar.ToString()
        Write-Host $ch
        return $ch
    }
    return (Read-Host "  Chọn chức năng [0-6]").Trim()
}

function Wait-ReturnToMenu {
    Write-Host ""
    if ($script:IsInteractiveConsole) {
        if ($script:UseAnsi) {
            [Console]::Write("  " + $script:C.Muted + "Nhấn phím bất kỳ để quay lại menu chính..." + $script:C.Reset)
        } else {
            Write-Host -NoNewline "  Nhấn phím bất kỳ để quay lại menu chính..."
        }
        [void][Console]::ReadKey($true)
    } else {
        Read-Host "  Nhấn Enter để quay lại menu" | Out-Null
    }
}

# ==============================================================================
#  KHỞI ĐỘNG ENGINE & XỬ LÝ THAM SỐ
# ==============================================================================
Initialize-ModernConsole

if ($RawArgs -match '(?i)--self-test') {
    Invoke-ShieldSelfTest
    return
}
if ($RawArgs -match '(?i)--dry-run') {
    Invoke-CleanPipeline -DryRunMode
    return
}
if ($RawArgs -match '(?i)--audit') {
    Invoke-DiskForensicDashboard
    return
}
if ($RawArgs -match '(?i)--auto-safe') {
    Invoke-CleanPipeline
    return
}
if ($RawArgs -match '(?i)--install-shortcut') {
    Invoke-InstallDesktopShortcut
    return
}
if ($RawArgs -match '(?i)--demo-shot=([^\s"]+)') {
    $shotPath = $matches[1]
    Show-MainMenu -DemoPrivacyMode
    Start-Sleep -Milliseconds 500
    try {
        Add-Type -AssemblyName System.Drawing
        $hwnd = [VxConsole]::GetConsoleWindow()
        $rect = New-Object VxConsole+RECT
        [void][VxConsole]::GetWindowRect($hwnd, [ref]$rect)
        $w = [math]::Max(1, $rect.Right - $rect.Left)
        $h = [math]::Max(1, $rect.Bottom - $rect.Top)
        $bmp = New-Object System.Drawing.Bitmap($w, $h)
        $gfx = [System.Drawing.Graphics]::FromImage($bmp)
        $hdc = $gfx.GetHdc()
        [void][VxConsole]::PrintWindow($hwnd, $hdc, 2)
        $gfx.ReleaseHdc($hdc)
        $bmp.Save($shotPath, [System.Drawing.Imaging.ImageFormat]::Png)
        $gfx.Dispose(); $bmp.Dispose()
    } catch {}
    return
}

# ==============================================================================
#  VÒNG LẶP MENU TƯƠNG TÁC
# ==============================================================================
while ($true) {
    Show-MainMenu
    $choice = Read-MenuChoice
    switch ($choice) {
        '1' { Invoke-CleanPipeline -DryRunMode; Wait-ReturnToMenu }
        '2' { Invoke-CleanPipeline; Wait-ReturnToMenu }
        '3' { Invoke-CleanPipeline -ProMode; Wait-ReturnToMenu }
        '4' { Invoke-DiskForensicDashboard; Wait-ReturnToMenu }
        '5' { Invoke-CreateRestorePoint; Wait-ReturnToMenu }
        '6' { Invoke-InstallDesktopShortcut; Wait-ReturnToMenu }
        '0' {
            Write-Host ""
            Write-Log "  Cảm ơn đã sử dụng VXNQR Smart Deep Cleaner Pro! ★ $($script:RepoUrl)" "Cyan"
            Start-Sleep -Milliseconds 500
            break
        }
        default {
            Write-Log "  Phím không hợp lệ — vui lòng bấm [0–6]." "Red"
            Start-Sleep -Milliseconds 800
        }
    }
    if ($choice -eq '0') { break }
}
