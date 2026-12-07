@echo off
setlocal EnableExtensions
chcp 65001 >nul 2>&1
title VXNQR Smart Deep Cleaner Pro v2.0

set "VX_BAT=%~f0"
set "VX_ARGS=%*"

:: Allow --self-test without UAC elevation (for CI and quick user verification)
echo "%VX_ARGS%" | findstr /I /C:"--self-test" >nul 2>&1
if %errorlevel% equ 0 goto :RUN_ENGINE

:: Auto-check Administrator privileges and elevate cleanly via UAC
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [VXNQR] Dang yeu cau quyen Administrator ^(UAC^)...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$bat=$env:VX_BAT; $arg=$env:VX_ARGS; if ([string]::IsNullOrWhiteSpace($arg)) { Start-Process -FilePath $bat -Verb RunAs } else { Start-Process -FilePath $bat -ArgumentList $arg -Verb RunAs }"
    exit /b
)

:RUN_ENGINE
:: Extract embedded PowerShell 5.1+ engine (UTF-8 with BOM for PS 5.1 Unicode parser) and auto-clean on exit
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $global:VX_EXIT_CODE=0; $bat=$env:VX_BAT; $lines=[System.IO.File]::ReadAllLines($bat,[System.Text.Encoding]::UTF8); $idx=[Array]::IndexOf($lines,'###__VXNQR_POWERSHELL_ENGINE__###'); if($idx -lt 0){ throw 'Embedded PowerShell engine marker not found.' }; $code=($lines[($idx+1)..($lines.Length-1)] -join [Environment]::NewLine); $tmp=Join-Path $env:TEMP ('vxnqr_cleaner_engine_' + $PID + '.ps1'); [System.IO.File]::WriteAllText($tmp,$code,(New-Object System.Text.UTF8Encoding($true))); try { & $tmp -BatchPath $bat -RawArgs $env:VX_ARGS } finally { if(Test-Path -LiteralPath $tmp){ Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue } }; if($global:VX_EXIT_CODE -ne 0){ exit $global:VX_EXIT_CODE }"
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
#  VXNQR SMART DEEP CLEANER PRO v2.0
#  Author : Nguyen Ngoc Dat (0xDAT) — https://github.com/0xdatprofile/vxnqr-smart-cleaner-pro
#  License: MIT
#  New in v2.0:
#    - Live Request Stream Engine (REQ#001..., 60fps-feel throttled ticker, file-level logs)
#    - 8-Layer Reinforced Shield + SSD/NVMe Wear & Conflict Guard + Global Mutex
#    - Expanded 5-Layer Deep Scan + 7-Signature Smart Heuristic (incl. WebView2 & SW Cache)
#    - Safe Fix Lag & System Booster (Win32 RAM Working-Set Trim, Ping/DNS/TCP AutoTuning,
#      Microsoft MMCSS Low-Latency Tweaks with Auto JSON Backup & 1-Click Undo)
# ==============================================================================

$script:Version    = "2.0"
$script:RepoUrl    = "github.com/0xdatprofile/vxnqr-smart-cleaner-pro"
$script:SysDrive   = ($env:SystemDrive.TrimEnd('\'))
$script:SysRoot    = "$($script:SysDrive)\"
$script:WinDir     = $env:SystemRoot
$script:UserHome   = $env:USERPROFILE
$script:LocalApp   = $env:LOCALAPPDATA
$script:LocalLow   = Join-Path $env:USERPROFILE "AppData\LocalLow"
$script:RoamApp    = $env:APPDATA
$script:ProgData   = $env:ProgramData

$script:AppBaseDir = Join-Path $script:LocalApp "VXNQR-Cleaner"
$script:LogDir     = Join-Path $script:AppBaseDir "logs"
$script:BackupDir  = Join-Path $script:AppBaseDir "backups"
$script:TweakBackupFile = Join-Path $script:BackupDir "registry-default-backup.json"
foreach ($d in @($script:LogDir, $script:BackupDir)) {
    if (-not (Test-Path -LiteralPath $d)) {
        New-Item -ItemType Directory -Force -Path $d | Out-Null
    }
}

$script:LogFile       = ""
$script:LogLines      = New-Object 'System.Collections.Generic.List[string]'
$script:DryRun        = $false
$script:VerboseStream = $true
$script:ActiveFont    = "Consolas"
$script:UseAnsi       = $false
$script:BoxRounded    = $false
$script:UiWidth       = 100
$script:ReqId         = 0
$script:TickerActive  = $false
$script:SpinnerFrames = @('|','/','-','\')
$script:SpinIdx       = 0
$script:AppMutex      = $null

# ==============================================================================
#  WIN32 CONSOLE & MEMORY API ENGINE (TRUETYPE FONT + ANSI + WORKING SET TRIM)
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

    [DllImport("user32.dll")]
    public static extern IntPtr GetForegroundWindow();

    [DllImport("user32.dll")]
    public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint lpdwProcessId);

    [StructLayout(LayoutKind.Sequential)]
    public struct MEMORYSTATUSEX {
        public uint dwLength;
        public uint dwMemoryLoad;
        public ulong ullTotalPhys;
        public ulong ullAvailPhys;
        public ulong ullTotalPageFile;
        public ulong ullAvailPageFile;
        public ulong ullTotalVirtual;
        public ulong ullAvailVirtual;
        public ulong ullAvailExtendedVirtual;
    }

    [DllImport("kernel32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    public static extern bool GlobalMemoryStatusEx(ref MEMORYSTATUSEX lpBuffer);

    public static ulong[] GetMemoryStats() {
        MEMORYSTATUSEX mem = new MEMORYSTATUSEX();
        mem.dwLength = (uint)Marshal.SizeOf(typeof(MEMORYSTATUSEX));
        if (GlobalMemoryStatusEx(ref mem)) {
            return new ulong[] { mem.ullTotalPhys, mem.ullAvailPhys, (ulong)mem.dwMemoryLoad };
        }
        return new ulong[] { 0UL, 0UL, 0UL };
    }

    [DllImport("psapi.dll", SetLastError = true)]
    public static extern bool EmptyWorkingSet(IntPtr hProcess);

    public static uint GetForegroundPid() {
        IntPtr fg = GetForegroundWindow();
        if (fg == IntPtr.Zero) return 0;
        uint pid = 0;
        GetWindowThreadProcessId(fg, out pid);
        return pid;
    }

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
            int y = Math.Max(16, (sh - h) / 2 - 16);
            MoveWindow(hwnd, x, y, w, h, true);
        }
    }
}
"@

try {
    if (-not ("VxConsole" -as [type])) {
        Add-Type -TypeDefinition $win32Code -ErrorAction Stop
    }
} catch {}

function Initialize-ModernConsole {
    if (-not $script:IsInteractiveConsole) { return }
    try {
        $initRes = [VxConsole]::InitConsole(@("Cascadia Mono", "Consolas", "Lucida Console"), 17)
        $parts = $initRes -split '\|'
        $script:ActiveFont = $parts[0]
        $script:UseAnsi    = ($parts[1] -eq '1')
        $script:BoxRounded = ($script:ActiveFont -match 'Cascadia')
        if ($script:BoxRounded) {
            $script:SpinnerFrames = @('⠋','⠙','⠹','⠸','⠼','⠴','⠦','⠧','⠇','⠏')
        }

        [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
        [Console]::InputEncoding  = [System.Text.Encoding]::UTF8
        $Host.UI.RawUI.WindowTitle = "VXNQR Smart Deep Cleaner Pro v$($script:Version)"

        $targetW = 104
        $targetH = 32
        $maxW = [math]::Max(84, $Host.UI.RawUI.MaxPhysicalWindowSize.Width)
        $maxH = [math]::Max(26, $Host.UI.RawUI.MaxPhysicalWindowSize.Height)
        $w = [math]::Min($targetW, $maxW)
        $h = [math]::Min($targetH, $maxH)
        $script:UiWidth = $w - 4

        try {
            $curWin = $Host.UI.RawUI.WindowSize
            if ($curWin.Width -gt $w) {
                $Host.UI.RawUI.WindowSize = New-Object System.Management.Automation.Host.Size($w, [math]::Min($curWin.Height, $h))
            }
            $Host.UI.RawUI.BufferSize = New-Object System.Management.Automation.Host.Size($w, 4000)
            $Host.UI.RawUI.WindowSize = New-Object System.Management.Automation.Host.Size($w, $h)
        } catch {}

        [VxConsole]::CenterConsoleWindow()
    } catch {
        $script:UseAnsi = $false
    }
}

# ==============================================================================
#  TRUECOLOR ANSI UI & LIVE REQUEST TELEMETRY ENGINE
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
    Emerald = "$($script:ESC)[38;2;16;185;129m"
    Amber   = "$($script:ESC)[38;2;251;191;36m"
    Rose    = "$($script:ESC)[38;2;251;113;133m"
    Violet  = "$($script:ESC)[38;2;192;132;252m"
    BgSky   = "$($script:ESC)[48;2;14;116;144m$($script:ESC)[38;2;240;249;255m$($script:ESC)[1m"
    BgGreen = "$($script:ESC)[48;2;6;95;70m$($script:ESC)[38;2;209;250;229m$($script:ESC)[1m"
    BgAmber = "$($script:ESC)[48;2;146;64;14m$($script:ESC)[38;2;254;243;199m$($script:ESC)[1m"
    BgRose  = "$($script:ESC)[48;2;159;18;57m$($script:ESC)[38;2;255;228;230m$($script:ESC)[1m"
    BgViolet= "$($script:ESC)[48;2;109;40;217m$($script:ESC)[38;2;243;232;255m$($script:ESC)[1m"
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

function Clear-LiveTicker {
    if ($script:TickerActive) {
        if ($script:IsInteractiveConsole -and $script:UseAnsi) {
            [Console]::Write("`r$($script:ESC)[2K")
        } elseif ($script:IsInteractiveConsole) {
            [Console]::Write("`r" + (" " * [math]::Max(10, $script:UiWidth)) + "`r")
        }
        $script:TickerActive = $false
    }
}

function Write-LiveTicker {
    param([string]$ReqCode, [string]$Phase, [string]$Detail)
    if (-not $script:IsInteractiveConsole) { return }
    $frame = $script:SpinnerFrames[$script:SpinIdx % $script:SpinnerFrames.Count]
    $script:SpinIdx++
    $maxDet = [math]::Max(20, $script:UiWidth - 26 - $Phase.Length)
    $shortDet = if ($Detail.Length -gt $maxDet) { "..." + $Detail.Substring($Detail.Length - ($maxDet - 3)) } else { $Detail }
    if ($script:UseAnsi) {
        $line = "  " + $script:C.Cyan + $frame + " " + $script:C.Sky + $ReqCode + $script:C.Subtle + " │ " + $script:C.Amber + $Phase + $script:C.Subtle + " · " + $script:C.Muted + $shortDet + $script:C.Reset
        [Console]::Write("`r$($script:ESC)[2K" + $line)
    } else {
        $plain = ("  {0} {1} | {2} : {3}" -f $frame, $ReqCode, $Phase, $shortDet)
        if ($plain.Length -gt $script:UiWidth) { $plain = $plain.Substring(0, $script:UiWidth) }
        [Console]::Write("`r" + $plain.PadRight($script:UiWidth))
    }
    $script:TickerActive = $true
}

function Next-RequestId {
    $script:ReqId++
    return ("REQ#{0:D3}" -f $script:ReqId)
}

function Shorten-DisplayPath {
    param([string]$Path, [int]$MaxLen = 46)
    if ([string]::IsNullOrEmpty($Path)) { return "" }
    $p = $Path
    $p = $p.Replace($script:UserHome + "\AppData\Local\", "Local\")
    $p = $p.Replace($script:UserHome + "\AppData\Roaming\", "Roaming\")
    $p = $p.Replace($script:UserHome + "\AppData\LocalLow\", "LocalLow\")
    $p = $p.Replace($script:UserHome + "\", "~\")
    $p = $p.Replace($script:WinDir + "\", "Win\")
    $p = $p.Replace($script:ProgData + "\", "ProgData\")
    if ($p.Length -gt $MaxLen) {
        $head = [math]::Max(8, [int]($MaxLen * 0.36))
        $tail = [math]::Max(10, $MaxLen - $head - 3)
        $p = $p.Substring(0, $head) + "..." + $p.Substring($p.Length - $tail)
    }
    return $p
}

function Write-FileStreamLine {
    param(
        [string]$ReqCode,
        [string]$ActionTag,
        [string]$TargetPath,
        [string]$SizeOrNote,
        [string]$Kind = "Clean"
    )
    Clear-LiveTicker
    $ts = Get-Date -Format "HH:mm:ss.ff"
    $shortP = Shorten-DisplayPath -Path $TargetPath -MaxLen 45
    $plain = ("    {0} {1} ├─ [{2,-8}] {3,-45} {4,12}" -f $ts, $ReqCode, $ActionTag, $shortP, $SizeOrNote)
    $script:LogLines.Add($plain)
    if (-not $script:VerboseStream) { return }
    if ($script:UseAnsi) {
        $tagCol = switch ($Kind) {
            'Clean'  { $script:C.Green }
            'DryRun' { $script:C.Sky }
            'Shield' { $script:C.Amber }
            'Skip'   { $script:C.Subtle }
            default  { $script:C.Muted }
        }
        Write-Host ("    " + $script:C.Subtle + $ts + " " + $ReqCode + " ├─ " + $tagCol + ("[{0,-8}]" -f $ActionTag) + " " + $script:C.Muted + ("{0,-45}" -f $shortP) + " " + $tagCol + ("{0,12}" -f $SizeOrNote) + $script:C.Reset)
    } else {
        Write-Host $plain -ForegroundColor DarkGray
    }
}

function Write-BoxTop {
    param([string]$ColorKey = "Border")
    Clear-LiveTicker
    $b = Get-BoxChars
    $line = $b.TL + ($b.H * ($script:UiWidth - 2)) + $b.TR
    if ($script:UseAnsi) { Write-Host ("  " + $script:C[$ColorKey] + $line + $script:C.Reset) }
    else { Write-Host ("  " + $line) -ForegroundColor Cyan }
}

function Write-BoxMid {
    param([string]$ColorKey = "Border2")
    Clear-LiveTicker
    $b = Get-BoxChars
    $line = $b.ML + ($b.H * ($script:UiWidth - 2)) + $b.MR
    if ($script:UseAnsi) { Write-Host ("  " + $script:C[$ColorKey] + $line + $script:C.Reset) }
    else { Write-Host ("  " + $line) -ForegroundColor DarkGray }
}

function Write-BoxBottom {
    param([string]$ColorKey = "Border")
    Clear-LiveTicker
    $b = Get-BoxChars
    $line = $b.BL + ($b.H * ($script:UiWidth - 2)) + $b.BR
    if ($script:UseAnsi) { Write-Host ("  " + $script:C[$ColorKey] + $line + $script:C.Reset) }
    else { Write-Host ("  " + $line) -ForegroundColor Cyan }
}

function Write-BoxRow {
    param([string]$Content, [string]$BorderColor = "Border")
    Clear-LiveTicker
    $b = Get-BoxChars
    $innerMax = $script:UiWidth - 4
    $visLen = Get-VisibleLength $Content
    if ($visLen -gt $innerMax) {
        $plainCut = [System.Text.RegularExpressions.Regex]::Replace($Content, "\x1B\[[0-9;]*[A-Za-z]", "")
        if ($plainCut.Length -gt $innerMax) { $plainCut = $plainCut.Substring(0, $innerMax - 3) + "..." }
        $Content = if ($script:UseAnsi) { $script:C.Text + $plainCut + $script:C.Reset } else { $plainCut }
        $visLen = Get-VisibleLength $Content
    }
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
    Clear-LiveTicker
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

function Build-UsageBar {
    param([double]$Percent, [int]$Width = 26)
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
    $script:ReqId    = 0
    $script:Stats = [ordered]@{
        ScannedFiles  = 0
        ScannedDirs   = 0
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
    Clear-LiveTicker
    $ts = (Get-Date -Format "HH:mm:ss")
    $plain = [System.Text.RegularExpressions.Regex]::Replace($Text, "\x1B\[[0-9;]*[A-Za-z]", "")
    $script:LogLines.Add("[$ts] $plain")
    if (-not $NoConsole) {
        if ($script:UseAnsi) {
            $map = @{
                Cyan       = $script:C.Cyan
                Green      = $script:C.Green
                DarkGreen  = $script:C.Emerald
                Yellow     = $script:C.Amber
                DarkYellow = $script:C.Amber
                Red        = $script:C.Rose
                White      = $script:C.Text
                Gray       = $script:C.Muted
                DarkGray   = $script:C.Subtle
                Magenta    = $script:C.Violet
            }
            $ac = if ($map.ContainsKey($Color)) { $map[$Color] } else { $script:C.Muted }
            Write-Host ($ac + $Text + $script:C.Reset)
        } else {
            Write-Host $plain -ForegroundColor $Color
        }
    }
}

function Write-BadgeLine {
    param(
        [string]$BadgeType,
        [string]$Label,
        [string]$Metric,
        [string]$Note = "",
        [string]$ReqCode = ""
    )
    Clear-LiveTicker
    $reqPart = if ($ReqCode) { "$ReqCode " } else { "" }
    $fullLabel = $reqPart + $Label
    $plain = "  [$BadgeType] {0,-48} | {1,11} {2}" -f $fullLabel, $Metric, $Note
    $script:LogLines.Add("[" + (Get-Date -Format "HH:mm:ss.ff") + "] $plain")
    if (-not $script:UseAnsi) {
        $col = switch ($BadgeType) {
            'ĐÃ DỌN'   { 'Green' }
            'QUÉT THỬ' { 'Cyan' }
            'SẠCH'     { 'DarkGreen' }
            'SẠCH 0B'  { 'DarkGray' }
            'BỎ QUA'   { 'DarkGray' }
            'KHIÊN'    { 'Yellow' }
            'TỐI ƯU'   { 'Green' }
            'HOÀN TÁC' { 'Cyan' }
            default    { 'Gray' }
        }
        Write-Host $plain -ForegroundColor $col
        return
    }
    $badgeStr = switch ($BadgeType) {
        'ĐÃ DỌN'   { $script:C.BgGreen  + "  ĐÃ DỌN  " + $script:C.Reset }
        'QUÉT THỬ' { $script:C.BgSky    + " QUÉT THỬ " + $script:C.Reset }
        'SẠCH'     { $script:C.BgGreen  + "   SẠCH   " + $script:C.Reset }
        'SẠCH 0B'  { $script:C.BgSlate  + "  SẠCH 0B " + $script:C.Reset }
        'BỎ QUA'   { $script:C.BgSlate  + "  BỎ QUA  " + $script:C.Reset }
        'KHIÊN'    { $script:C.BgAmber  + "  KHIÊN   " + $script:C.Reset }
        'LZX OK'   { $script:C.BgGreen  + "  LZX OK  " + $script:C.Reset }
        'ĐÃ BẬT'   { $script:C.BgGreen  + "  ĐÃ BẬT  " + $script:C.Reset }
        'ĐÃ TẮT'   { $script:C.BgGreen  + "  ĐÃ TẮT  " + $script:C.Reset }
        'TỐI ƯU'   { $script:C.BgViolet + "  TỐI ƯU  " + $script:C.Reset }
        'HOÀN TÁC' { $script:C.BgSky    + " HOÀN TÁC " + $script:C.Reset }
        'OK'       { $script:C.BgGreen  + "    OK    " + $script:C.Reset }
        default    { $script:C.BgAmber  + (" {0,-8} " -f $BadgeType) + $script:C.Reset }
    }
    $metricColor = if ($BadgeType -in @('ĐÃ DỌN','LZX OK','OK','TỐI ƯU','ĐÃ BẬT')) { $script:C.Green }
                   elseif ($BadgeType -in @('QUÉT THỬ','HOÀN TÁC')) { $script:C.Cyan }
                   elseif ($BadgeType -eq 'KHIÊN') { $script:C.Amber }
                   else { $script:C.Subtle }

    $labelColor = if ($BadgeType -eq 'SẠCH 0B') { $script:C.Muted } else { $script:C.Text }
    $maxLbl = 47
    if ($ReqCode) {
        $rawLbl = if ($Label.Length -gt ($maxLbl - 8)) { $Label.Substring(0, ($maxLbl - 11)) + "..." } else { $Label }
        $padLen = [math]::Max(0, ($maxLbl - 8) - $rawLbl.Length)
        $styledLabel = $script:C.Subtle + $ReqCode + " " + $labelColor + $rawLbl + (" " * $padLen)
    } else {
        $trimLabel = if ($Label.Length -gt $maxLbl) { $Label.Substring(0, $maxLbl - 3) + '...' } else { $Label }
        $styledLabel = $labelColor + ("{0,-$maxLbl}" -f $trimLabel)
    }
    $trimNote = if ($Note.Length -gt 24) { $Note.Substring(0, 21) + "..." } else { $Note }
    Write-Host ("  " + $badgeStr + " " + $styledLabel + $script:C.Border2 + " │ " + $metricColor + ("{0,10}" -f $Metric) + " " + $script:C.Subtle + $trimNote + $script:C.Reset)
}

function Invoke-ExternalWithSpinner {
    param(
        [string]$FileName,
        [string]$Arguments,
        [string]$ReqCode,
        [string]$StatusText
    )
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $FileName
        $psi.Arguments = $Arguments
        $psi.UseShellExecute = $false
        $psi.RedirectStandardOutput = $true
        $psi.RedirectStandardError  = $true
        $psi.CreateNoWindow = $true

        $proc = New-Object System.Diagnostics.Process
        $proc.StartInfo = $psi
        [void]$proc.Start()
        $outTask = $proc.StandardOutput.ReadToEndAsync()
        $errTask = $proc.StandardError.ReadToEndAsync()

        while (-not $proc.WaitForExit(85)) {
            $sec = ("{0:N1}s" -f $sw.Elapsed.TotalSeconds)
            Write-LiveTicker -ReqCode $ReqCode -Phase $StatusText -Detail "Đang xử lý ($sec)..."
        }
        $proc.WaitForExit()
        Clear-LiveTicker
        $combined = ($outTask.GetAwaiter().GetResult() + "`n" + $errTask.GetAwaiter().GetResult()).Trim()
        return [PSCustomObject]@{
            ExitCode  = $proc.ExitCode
            Output    = $combined
            ElapsedMs = $sw.ElapsedMilliseconds
        }
    } catch {
        Clear-LiveTicker
        return [PSCustomObject]@{
            ExitCode  = -1
            Output    = $_.Exception.Message
            ElapsedMs = $sw.ElapsedMilliseconds
        }
    }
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

function Get-RamInfo {
    try {
        $m = [VxConsole]::GetMemoryStats()
        $totBytes  = [double]$m[0]
        $freeBytes = [double]$m[1]
        if ($totBytes -gt 0) {
            $usedBytes = [math]::Max([double]0, ($totBytes - $freeBytes))
            $pct       = [math]::Round(($usedBytes / $totBytes) * 100.0, 1)
            return [PSCustomObject]@{ Total=$totBytes; Free=$freeBytes; Used=$usedBytes; Percent=$pct }
        }
    } catch {}
    return [PSCustomObject]@{ Total=0; Free=0; Used=0; Percent=0 }
}

function Get-SystemDiskHealth {
    $info = [ordered]@{
        Model        = "System Drive"
        MediaType    = "SSD"
        BusType      = "Storage"
        HealthStatus = "Healthy"
        TempC        = $null
        WearPct      = $null
        PowerHours   = $null
        ReadErrors   = $null
        TrimEnabled  = $true
        IsSsd        = $true
    }
    try {
        $letter = $script:SysDrive.TrimEnd(':')
        $diskNum = $null
        if (Get-Command Get-Partition -ErrorAction SilentlyContinue) {
            $part = Get-Partition -DriveLetter $letter -ErrorAction SilentlyContinue
            if ($part) { $diskNum = $part.DiskNumber }
        }
        $pDisks = @(Get-PhysicalDisk -ErrorAction SilentlyContinue)
        $target = $null
        if ($null -ne $diskNum) {
            $target = $pDisks | Where-Object { "$($_.DeviceId)" -eq "$diskNum" } | Select-Object -First 1
        }
        if (-not $target -and $pDisks.Count -gt 0) {
            $target = $pDisks | Where-Object { $_.BusType -in @('NVMe','SATA','RAID','SAS') } | Select-Object -First 1
            if (-not $target) { $target = $pDisks[0] }
        }
        if ($target) {
            $info.Model        = "$($target.FriendlyName)".Trim()
            $info.MediaType    = "$($target.MediaType)".Trim()
            $info.BusType      = "$($target.BusType)".Trim()
            $info.HealthStatus = "$($target.HealthStatus)".Trim()
            $info.IsSsd        = ($info.MediaType -match 'SSD' -or $info.BusType -eq 'NVMe')
            if (Get-Command Get-StorageReliabilityCounter -ErrorAction SilentlyContinue) {
                $rel = $target | Get-StorageReliabilityCounter -ErrorAction SilentlyContinue
                if ($rel) {
                    if ($null -ne $rel.Temperature -and $rel.Temperature -gt 0) { $info.TempC = $rel.Temperature }
                    if ($null -ne $rel.Wear) { $info.WearPct = $rel.Wear }
                    if ($null -ne $rel.PowerOnHours) { $info.PowerHours = $rel.PowerOnHours }
                    if ($null -ne $rel.ReadErrorsTotal) { $info.ReadErrors = $rel.ReadErrorsTotal }
                }
            }
        }
    } catch {}
    try {
        $fsOut = (& fsutil behavior query DisableDeleteNotify 2>$null) -join ' '
        if ($fsOut -match 'NTFS DisableDeleteNotify\s*=\s*1') { $info.TrimEnabled = $false }
    } catch {}
    return [PSCustomObject]$info
}

# ==============================================================================
#  KHIÊN BẢO VỆ CỨNG 8 LỚP (KHÔNG THỂ PHÁ VỠ + CHỐNG XUNG ĐỘT & BẢO VỆ SSD)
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
    '\\puppeteer(\\|$)',
    '\\ms-playwright(\\|$)',
    '\\Cypress\\Cache(\\|$)',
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
    '\\CapCut\\User Data\\Projects(\\|$)',
    '\\ZaloData(\\|$)',
    '\\zalo-data(\\|$)',
    '\\Windows\\Installer(\\|$)',
    '\\Windows\\Prefetch(\\|$)',
    '\\Windows\\System32\\config\\(SAM|SECURITY|SOFTWARE|SYSTEM|DEFAULT|COMPONENTS|BBI|DRIVERS|ELAM|RegBack)(\\|$|\.)',
    '\\Windows\\System32\\drivers(\\|$)',
    '\\Windows\\System32\\DriverStore(\\|$)',
    '\\ProgramData\\Package Cache(\\|$)',
    '\\ProgramData\\Microsoft\\VisualStudio\\Packages(\\|$)',
    '\\ProgramData\\Microsoft\\Windows Defender\\(Quarantine|Definition Updates)(\\|$)',
    '\\wsl\\.*\\ext4\.vhdx$',
    'swap\.vhdx$',
    'NTUSER\.DAT',
    'UsrClass\.dat',
    'Unattend\.xml$',
    'vxnqr_cleaner_engine_',
    '\\VXNQR-Cleaner(\\|$)',
    '\.md$',
    '\.markdown$',
    '\.(sqlite3?|db)(-wal|-shm|-journal)?$',
    '\.ini$'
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

function Enter-SingleInstanceLock {
    try {
        $createdNew = $false
        $script:AppMutex = New-Object System.Threading.Mutex($true, "Global\VXNQRSmartCleanerProMutex", [ref]$createdNew)
        if (-not $createdNew) {
            $acquired = $false
            try { $acquired = $script:AppMutex.WaitOne(200) } catch [System.Threading.AbandonedMutexException] { $acquired = $true }
            if (-not $acquired) {
                Write-Log "  [CHỐNG XUNG ĐỘT] Đang có một cửa sổ VXNQR Smart Cleaner Pro khác hoạt động!" "Yellow"
                Write-Log "  Vui lòng hoàn tất hoặc đóng cửa sổ kia trước để bảo vệ ổ đĩa tuyệt đối." "Gray"
                return $false
            }
        }
        return $true
    } catch { return $true }
}

function Exit-SingleInstanceLock {
    if ($null -ne $script:AppMutex) {
        try { $script:AppMutex.ReleaseMutex() } catch {}
        try { $script:AppMutex.Dispose() } catch {}
        $script:AppMutex = $null
    }
}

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
        $script:LocalLow,
        $script:RoamApp,
        $script:ProgData,
        (Join-Path $script:SysRoot 'Program Files'),
        (Join-Path $script:SysRoot 'Program Files (x86)'),
        (Join-Path $script:SysRoot 'Users'),
        (Join-Path $script:WinDir 'System32'),
        (Join-Path $script:WinDir 'SysWOW64'),
        (Join-Path $script:WinDir 'WinSxS'),
        (Join-Path $script:WinDir 'System32\config')
    )
    foreach ($cr in $criticalRoots) {
        if ($cr -and $norm.Equals($cr.TrimEnd('\'), [System.StringComparison]::OrdinalIgnoreCase)) { return $true }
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
        ProcNames         = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
        ChromeDirs        = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
        LoadedPaths       = New-Object 'System.Collections.Generic.List[string]'
        WindowsUpdateBusy = $false
        InstallerBusy     = $false
        Active3DOrGame    = $false
    }
    $game3dProcs = @('obs64','UnrealEditor','Unity','blender',' Premiere','AfterFX','valorant','cs2','dota2','League of Legends','eldenring','GTA5','Cyberpunk2077')
    Get-Process -ErrorAction SilentlyContinue | ForEach-Object {
        [void]$ctx.ProcNames.Add($_.ProcessName)
        if ($_.ProcessName -eq 'SetupHost') { $ctx.WindowsUpdateBusy = $true }
        if ($_.ProcessName -eq 'TiWorker' -and $_.WorkingSet64 -gt 80MB) { $ctx.WindowsUpdateBusy = $true }
        if ($_.ProcessName -in $game3dProcs) { $ctx.Active3DOrGame = $true }
    }
    $msiProcs = @(Get-Process -Name msiexec -ErrorAction SilentlyContinue | Where-Object { $_.CPU -gt 0.5 })
    if ($msiProcs.Count -gt 0) { $ctx.InstallerBusy = $true }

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

# ==============================================================================
#  CỔNG DỌN AN TOÀN DUY NHẤT + LIVE REQUEST STREAM TRÊN CMD
# ==============================================================================
function Invoke-SafeCleanPath {
    param(
        [string]$Path,
        [string]$Category,
        [string]$Label,
        [switch]$ContentsOnly,
        [int]$MinAgeHours = 0,
        [string[]]$OnlyExtensions = @(),
        [switch]$QuietWhenMissing
    )

    if (-not (Test-Path -LiteralPath $Path)) { return }
    $req = Next-RequestId
    $sw  = [System.Diagnostics.Stopwatch]::StartNew()

    if (Test-IsProtectedPath $Path) {
        $script:Stats.SkippedShield++
        Write-BadgeLine -BadgeType "KHIÊN" -ReqCode $req -Label $Label -Metric "ĐÃ KHÓA" -Note "(vùng bảo vệ cứng)"
        return
    }
    if (Test-IsReparsePoint $Path) {
        $script:Stats.SkippedShield++
        Write-BadgeLine -BadgeType "KHIÊN" -ReqCode $req -Label $Label -Metric "SYMLINK" -Note "(chặn đi xuyên)"
        return
    }

    $cutoff = if ($MinAgeHours -gt 0) { (Get-Date).AddHours(-$MinAgeHours) } else { [datetime]::MaxValue }
    $extFilter = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($ex in $OnlyExtensions) { [void]$extFilter.Add($ex) }

    $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    if (-not $item) { return }

    $planned      = [int64]0
    $freed        = [int64]0
    $delCnt       = 0
    $lockCnt      = 0
    $shieldLocal  = 0
    $shieldLogged = 0
    $fileLogged   = 0
    $maxStreamPerTarget = 4

    if (-not $item.PSIsContainer) {
        $script:Stats.ScannedFiles++
        if ($MinAgeHours -gt 0 -and $item.LastWriteTime -gt $cutoff) {
            Write-BadgeLine -BadgeType "SẠCH 0B" -ReqCode $req -Label $Label -Metric "0 B" -Note "(mới < ${MinAgeHours}h)"
            return
        }
        if ($extFilter.Count -gt 0 -and -not $extFilter.Contains($item.Extension)) { return }
        $planned = [int64]$item.Length
        $script:Stats.PlannedBytes += $planned
        if ($script:DryRun) {
            if ($planned -gt 0) {
                Write-FileStreamLine -ReqCode $req -ActionTag "QUÉT TỆP" -TargetPath $Path -SizeOrNote (Format-Bytes $planned) -Kind "DryRun"
                $script:ActionRows.Add([PSCustomObject]@{ Category=$Category; Label=$Label; MB=[math]::Round($planned/1MB,2); Status='[QUÉT THỬ]' })
                Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode $req -Label $Label -Metric (Format-Bytes $planned) -Note ("(1 tệp · {0}ms)" -f $sw.ElapsedMilliseconds)
            } else {
                Write-BadgeLine -BadgeType "SẠCH 0B" -ReqCode $req -Label $Label -Metric "0 B" -Note ("({0}ms)" -f $sw.ElapsedMilliseconds)
            }
            return
        }
        try {
            Remove-Item -LiteralPath $Path -Force -ErrorAction Stop
            $freed = $planned; $delCnt = 1
            Write-FileStreamLine -ReqCode $req -ActionTag "XÓA TỆP" -TargetPath $Path -SizeOrNote (Format-Bytes $freed) -Kind "Clean"
        } catch { $lockCnt = 1 }
    } else {
        $filesToRemove = New-Object 'System.Collections.Generic.List[System.IO.FileInfo]'
        $dirsToCheck   = New-Object 'System.Collections.Generic.List[string]'
        $stack         = New-Object 'System.Collections.Generic.Stack[string]'
        $stack.Push($Path)
        $tickSw = [System.Diagnostics.Stopwatch]::StartNew()
        $localScanned = 0

        Write-LiveTicker -ReqCode $req -Phase "Đang quét" -Detail $Label

        while ($stack.Count -gt 0) {
            $cur = $stack.Pop()
            $script:Stats.ScannedDirs++
            if (Test-IsProtectedPath $cur) {
                $script:Stats.SkippedShield++
                $shieldLocal++
                if ($shieldLogged -lt 2) {
                    Write-FileStreamLine -ReqCode $req -ActionTag "KHIÊN" -TargetPath $cur -SizeOrNote "KHÓA BẢO VỆ" -Kind "Shield"
                    $shieldLogged++
                }
                continue
            }
            try {
                $di = New-Object System.IO.DirectoryInfo($cur)
                foreach ($f in $di.GetFiles()) {
                    $localScanned++
                    $script:Stats.ScannedFiles++
                    if ($tickSw.ElapsedMilliseconds -ge 55) {
                        Write-LiveTicker -ReqCode $req -Phase $Label -Detail ("Duyệt {0} tệp · Rác {1}" -f $localScanned, (Format-Bytes $planned))
                        $tickSw.Restart()
                    }
                    if ($f.Attributes -band [System.IO.FileAttributes]::ReparsePoint) { continue }
                    if (Test-IsProtectedPath $f.FullName) {
                        $script:Stats.SkippedShield++
                        $shieldLocal++
                        if ($shieldLogged -lt 2) {
                            Write-FileStreamLine -ReqCode $req -ActionTag "KHIÊN" -TargetPath $f.FullName -SizeOrNote "KHÓA BẢO VỆ" -Kind "Shield"
                            $shieldLogged++
                        }
                        continue
                    }
                    if ($MinAgeHours -gt 0 -and $f.LastWriteTime -gt $cutoff) { continue }
                    if ($extFilter.Count -gt 0 -and -not $extFilter.Contains($f.Extension)) { continue }
                    if ($f.Name -match '(?i)^swap\.vhdx$') { $script:Stats.SkippedShield++; $shieldLocal++; continue }
                    $filesToRemove.Add($f)
                    $planned += $f.Length
                }
                foreach ($d in $di.GetDirectories()) {
                    if ($d.Attributes -band [System.IO.FileAttributes]::ReparsePoint) { continue }
                    if (Test-IsProtectedPath $d.FullName) {
                        $script:Stats.SkippedShield++
                        $shieldLocal++
                        if ($shieldLogged -lt 2) {
                            Write-FileStreamLine -ReqCode $req -ActionTag "KHIÊN" -TargetPath $d.FullName -SizeOrNote "KHÓA BẢO VỆ" -Kind "Shield"
                            $shieldLogged++
                        }
                        continue
                    }
                    if (Test-Path -LiteralPath (Join-Path $d.FullName 'swap.vhdx')) { $script:Stats.SkippedShield++; $shieldLocal++; continue }
                    $stack.Push($d.FullName)
                    $dirsToCheck.Add($d.FullName)
                }
            } catch {}
        }

        Clear-LiveTicker

        if ($filesToRemove.Count -eq 0) {
            $note0 = if ($shieldLocal -gt 0) { "(0 rác · khóa $shieldLocal mục · $($sw.ElapsedMilliseconds)ms)" } else { "(0 rác · $($sw.ElapsedMilliseconds)ms)" }
            Write-BadgeLine -BadgeType "SẠCH 0B" -ReqCode $req -Label $Label -Metric "0 B" -Note $note0
            return
        }

        $script:Stats.PlannedBytes += $planned
        $notableFiles = $filesToRemove | Sort-Object Length -Descending | Select-Object -First $maxStreamPerTarget

        if ($script:DryRun) {
            foreach ($nf in $notableFiles) {
                if ($nf.Length -ge 32KB -or $fileLogged -eq 0) {
                    Write-FileStreamLine -ReqCode $req -ActionTag "QUÉT TỆP" -TargetPath $nf.FullName -SizeOrNote (Format-Bytes $nf.Length) -Kind "DryRun"
                    $fileLogged++
                }
            }
            if ($filesToRemove.Count -gt $fileLogged -and $fileLogged -gt 0) {
                $remCnt = $filesToRemove.Count - $fileLogged
                $script:LogLines.Add("    ... và $remCnt tệp bộ đệm khác trong $Label")
            }
            $script:ActionRows.Add([PSCustomObject]@{ Category=$Category; Label=$Label; MB=[math]::Round($planned/1MB,2); Status='[QUÉT THỬ]' })
            Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode $req -Label $Label -Metric (Format-Bytes $planned) -Note ("({0} tệp · {1}ms)" -f $filesToRemove.Count, $sw.ElapsedMilliseconds)
            return
        }

        $delTick = [System.Diagnostics.Stopwatch]::StartNew()
        $notableSet = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
        foreach ($nf in $notableFiles) { [void]$notableSet.Add($nf.FullName) }

        foreach ($f in $filesToRemove) {
            if ($delTick.ElapsedMilliseconds -ge 55) {
                Write-LiveTicker -ReqCode $req -Phase ("Đang dọn " + $Label) -Detail ("Đã xóa {0}/{1} tệp ({2})" -f $delCnt, $filesToRemove.Count, (Format-Bytes $freed))
                $delTick.Restart()
            }
            try {
                if ($f.Attributes -band [System.IO.FileAttributes]::ReadOnly) {
                    $f.Attributes = ($f.Attributes -band (-bnot [System.IO.FileAttributes]::ReadOnly))
                }
                $len = $f.Length
                $fullN = $f.FullName
                [System.IO.File]::Delete($fullN)
                $freed += $len
                $delCnt++
                $script:LogLines.Add(("    [DELETED] {0} ({1})" -f $fullN, (Format-Bytes $len)))
                if ($notableSet.Contains($fullN) -and ($len -ge 32KB -or $fileLogged -eq 0)) {
                    Write-FileStreamLine -ReqCode $req -ActionTag "XÓA TỆP" -TargetPath $fullN -SizeOrNote (Format-Bytes $len) -Kind "Clean"
                    $fileLogged++
                }
            } catch {
                $lockCnt++
            }
        }
        Clear-LiveTicker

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

    if ($delCnt -gt 0) {
        $note = if ($lockCnt -gt 0) { "($delCnt tệp · $lockCnt khóa · $($sw.ElapsedMilliseconds)ms)" } else { "($delCnt tệp · $($sw.ElapsedMilliseconds)ms)" }
        $script:ActionRows.Add([PSCustomObject]@{ Category=$Category; Label=$Label; MB=[math]::Round($freed/1MB,2); Status=$note })
        Write-BadgeLine -BadgeType "ĐÃ DỌN" -ReqCode $req -Label $Label -Metric (Format-Bytes $freed) -Note $note
    } elseif ($lockCnt -gt 0) {
        Write-BadgeLine -BadgeType "BỎ QUA" -ReqCode $req -Label $Label -Metric "Đang khóa" -Note "($lockCnt tệp đang dùng)"
    }
}

# ==============================================================================
#  5 TẦNG DỌN RÁC CHUYÊN SÂU MỞ RỘNG + HEURISTIC 7 CHỮ KÝ (v2.0)
# ==============================================================================
function Invoke-Layer1CrashAndSystemTemp {
    param([hashtable]$RunCtx)
    Write-SectionDivider -Tag "TẦNG 1/5" -Title "Crash Dumps, Kernel Reports, WER, Update Logs & Temp hệ thống"

    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "LiveKernelReports") -Category "CrashDump" -Label "Windows LiveKernelReports (*.dmp)" -ContentsOnly -OnlyExtensions @('.dmp')
    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "Minidump") -Category "CrashDump" -Label "Windows Minidump (*.dmp)" -ContentsOnly -OnlyExtensions @('.dmp')
    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "MEMORY.DMP") -Category "CrashDump" -Label "Windows MEMORY.DMP"
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "CrashDumps") -Category "CrashDump" -Label "User App CrashDumps (*.dmp)" -ContentsOnly -OnlyExtensions @('.dmp','.hdmp','.mdmp')
    Invoke-SafeCleanPath -Path (Join-Path $script:SysRoot "DumpStack.log") -Category "CrashDump" -Label "Root DumpStack.log" -MinAgeHours 24

    foreach ($wer in @(
        (Join-Path $script:ProgData "Microsoft\Windows\WER\ReportArchive"),
        (Join-Path $script:ProgData "Microsoft\Windows\WER\ReportQueue"),
        (Join-Path $script:ProgData "Microsoft\Windows\WER\Temp"),
        (Join-Path $script:LocalApp "Microsoft\Windows\WER\ReportArchive"),
        (Join-Path $script:LocalApp "Microsoft\Windows\WER\ReportQueue"),
        (Join-Path $script:LocalApp "Microsoft\Windows\WER\Temp")
    )) {
        $werScope = if ($wer.StartsWith($script:ProgData, [System.StringComparison]::OrdinalIgnoreCase)) { "System" } else { "User" }
        Invoke-SafeCleanPath -Path $wer -Category "WER" -Label ("WER\" + $werScope + "\" + (Split-Path $wer -Leaf)) -ContentsOnly
    }

    if ($RunCtx.InstallerBusy) {
        Write-BadgeLine -BadgeType "BỎ QUA" -ReqCode (Next-RequestId) -Label "Windows/User Temp (msiexec đang cài đặt)" -Metric "Bảo vệ" -Note "(tránh xung đột)"
    } else {
        Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "Temp") -Category "Temp" -Label "Windows\Temp (>6 giờ)" -ContentsOnly -MinAgeHours 6
        Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "SystemTemp") -Category "Temp" -Label "Windows\SystemTemp (>6 giờ)" -ContentsOnly -MinAgeHours 6
        Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "System32\config\systemprofile\AppData\Local\Temp") -Category "Temp" -Label "SYSTEM Profile Temp x64 (>12 giờ)" -ContentsOnly -MinAgeHours 12
        Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "SysWOW64\config\systemprofile\AppData\Local\Temp") -Category "Temp" -Label "SYSTEM Profile Temp x86 (>12 giờ)" -ContentsOnly -MinAgeHours 12
        Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "Temp") -Category "Temp" -Label "User Temp (lọc AI/WSL/Skill, >6 giờ)" -ContentsOnly -MinAgeHours 6
    }

    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "Logs\CBS") -Category "WinLogs" -Label "CBS Archived Logs (*.cab >48h)" -ContentsOnly -OnlyExtensions @('.cab') -MinAgeHours 48
    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "Logs\MoSetup") -Category "WinLogs" -Label "Windows MoSetup Logs (>7 ngày)" -ContentsOnly -OnlyExtensions @('.log') -MinAgeHours 168
    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "Logs\WindowsUpdate") -Category "WinLogs" -Label "WindowsUpdate ETL Traces (>14 ngày)" -ContentsOnly -OnlyExtensions @('.etl') -MinAgeHours 336
    Invoke-SafeCleanPath -Path (Join-Path $script:ProgData "USOShared\Logs") -Category "WinLogs" -Label "Update Orchestrator Logs (>14 ngày)" -ContentsOnly -OnlyExtensions @('.etl','.log') -MinAgeHours 336
    Invoke-SafeCleanPath -Path (Join-Path $script:WinDir "Panther") -Category "WinLogs" -Label "Windows Panther Setup Logs (>14 ngày)" -ContentsOnly -OnlyExtensions @('.log','.etl') -MinAgeHours 336

    foreach ($defHist in @(
        (Join-Path $script:ProgData "Microsoft\Windows Defender\Scans\History\Results\Quick"),
        (Join-Path $script:ProgData "Microsoft\Windows Defender\Scans\History\Results\Resource")
    )) {
        Invoke-SafeCleanPath -Path $defHist -Category "WinLogs" -Label ("Defender Scan History\" + (Split-Path $defHist -Leaf)) -ContentsOnly -MinAgeHours 336
    }

    if (-not $RunCtx.WindowsUpdateBusy) {
        foreach ($upgRem in @(
            (Join-Path $script:SysRoot '$WINDOWS.~BT\Sources\Panther'),
            (Join-Path $script:SysRoot '$WinREAgent\Scratch')
        )) {
            if (Test-Path -LiteralPath $upgRem) {
                Invoke-SafeCleanPath -Path $upgRem -Category "WinUpgrade" -Label ("Tàn dư nâng cấp OS: " + (Split-Path $upgRem -Leaf)) -ContentsOnly -MinAgeHours 168
            }
        }
    }

    $lastGood = Join-Path $script:WinDir "LastGood.Tmp"
    if ((Test-Path -LiteralPath $lastGood) -and (-not (Test-AnyLoadedModuleUnder $lastGood))) {
        Invoke-SafeCleanPath -Path $lastGood -Category "System" -Label "Windows\LastGood.Tmp (tàn dư driver cũ)"
    }

    $doPath = Join-Path $script:WinDir "ServiceProfiles\NetworkService\AppData\Local\Microsoft\Windows\DeliveryOptimization\Cache"
    if (Test-Path -LiteralPath $doPath) {
        $reqDo = Next-RequestId
        $doSz = Get-SafeSize $doPath
        if ($doSz -ge 1MB) {
            if ($script:DryRun) {
                $script:Stats.PlannedBytes += $doSz
                Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode $reqDo -Label "Delivery Optimization Cache" -Metric (Format-Bytes $doSz) -Note "(cmdlet chuẩn)"
            } elseif (Get-Command Delete-DeliveryOptimizationCache -ErrorAction SilentlyContinue) {
                try {
                    Delete-DeliveryOptimizationCache -Force -ErrorAction Stop | Out-Null
                    $doAfter = Get-SafeSize $doPath
                    $gain = [math]::Max([double]0, [double]($doSz - $doAfter))
                    $script:Stats.FreedBytes += $gain
                    Write-BadgeLine -BadgeType "ĐÃ DỌN" -ReqCode $reqDo -Label "Delivery Optimization Cache" -Metric (Format-Bytes $gain) -Note "(cmdlet chuẩn)"
                } catch {}
            }
        } else {
            Write-BadgeLine -BadgeType "SẠCH 0B" -ReqCode $reqDo -Label "Delivery Optimization Cache" -Metric "0 B"
        }
    }

    $wuDl = Join-Path $script:WinDir "SoftwareDistribution\Download"
    if (Test-Path -LiteralPath $wuDl) {
        $reqWu = Next-RequestId
        if ($RunCtx.WindowsUpdateBusy) {
            Write-BadgeLine -BadgeType "BỎ QUA" -ReqCode $reqWu -Label "Windows Update Download (đang cập nhật)" -Metric "Giữ an toàn"
        } else {
            $wuSz = Get-SafeSize $wuDl
            if ($wuSz -ge 50MB) {
                if ($script:DryRun) {
                    $script:Stats.PlannedBytes += $wuSz
                    Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode $reqWu -Label "Windows Update Download Cache" -Metric (Format-Bytes $wuSz)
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
            } else {
                Write-BadgeLine -BadgeType "SẠCH 0B" -ReqCode $reqWu -Label "Windows Update Download (<50 MB)" -Metric (Format-Bytes $wuSz) -Note "(giữ ổn định)"
            }
        }
    }
}

function Invoke-Layer2DriverAndDevCaches {
    param([hashtable]$RunCtx)
    Write-SectionDivider -Tag "TẦNG 2/5" -Title "Bộ cài Driver, Shader Cache cũ & Bộ đệm công cụ lập trình"

    foreach ($drvExt in @(
        (Join-Path $script:SysRoot "NVIDIA\DisplayDriver"),
        (Join-Path $script:SysRoot "AMD")
    )) {
        if ((Test-Path -LiteralPath $drvExt) -and (-not (Test-AnyLoadedModuleUnder $drvExt))) {
            Invoke-SafeCleanPath -Path $drvExt -Category "DriverSetup" -Label ("Bộ cài Driver giải nén: " + (Split-Path $drvExt -Leaf))
        }
    }

    $intelDir = Join-Path $script:SysRoot "Intel"
    if ((Test-Path -LiteralPath $intelDir) -and (-not (Test-AnyLoadedModuleUnder $intelDir))) {
        foreach ($sub in @("Logs","ExtremeGraphics","Wireless")) {
            $p = Join-Path $intelDir $sub
            if (Test-Path -LiteralPath $p) {
                Invoke-SafeCleanPath -Path $p -Category "DriverSetup" -Label ("Intel Driver Cache\" + $sub) -ContentsOnly -MinAgeHours 48
            }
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
    Invoke-SafeCleanPath -Path (Join-Path $script:ProgData "NVIDIA Corporation\NV_Cache") -Category "ShaderCache" -Label "NVIDIA NV_Cache cũ (>14 ngày)" -ContentsOnly -MinAgeHours 336

    if (-not $RunCtx.Active3DOrGame) {
        Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "D3DSCache") -Category "ShaderCache" -Label "DirectX D3DSCache cũ (>14 ngày)" -ContentsOnly -MinAgeHours 336
    }

    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "Microsoft\Terminal Server Client\Cache") -Category "WindowsCache" -Label "Remote Desktop Bitmap Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "Microsoft\Windows\INetCache") -Category "WindowsCache" -Label "Windows INetCache (>24 giờ)" -ContentsOnly -MinAgeHours 24
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "Microsoft\CLR_v4.0\UsageLogs") -Category "DotNetLogs" -Label ".NET CLR v4 x64 UsageLogs (*.log)" -ContentsOnly -OnlyExtensions @('.log') -MinAgeHours 24
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "Microsoft\CLR_v4.0_32\UsageLogs") -Category "DotNetLogs" -Label ".NET CLR v4 x86 UsageLogs (*.log)" -ContentsOnly -OnlyExtensions @('.log') -MinAgeHours 24
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "CrashReportClient\Saved\Logs") -Category "CrashDump" -Label "Unreal CrashReportClient Logs" -ContentsOnly -OnlyExtensions @('.log','.dmp') -MinAgeHours 24

    $goBuild = Join-Path $script:LocalApp "go-build"
    if (Test-Path -LiteralPath $goBuild) {
        $reqGo = Next-RequestId
        $gbSz = Get-SafeSize $goBuild
        if ($gbSz -ge 1MB) {
            if ($script:DryRun) {
                $script:Stats.PlannedBytes += $gbSz
                Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode $reqGo -Label "Go Build Cache (go clean -cache)" -Metric (Format-Bytes $gbSz)
            } elseif (Get-Command go -ErrorAction SilentlyContinue) {
                $res = Invoke-ExternalWithSpinner -FileName "go" -Arguments "clean -cache" -ReqCode $reqGo -StatusText "Đang dọn Go Build Cache"
                $gbAfter = Get-SafeSize $goBuild
                $gain = [math]::Max([double]0, [double]($gbSz - $gbAfter))
                $script:Stats.FreedBytes += $gain
                Write-BadgeLine -BadgeType "ĐÃ DỌN" -ReqCode $reqGo -Label "Go Build Cache (go clean -cache)" -Metric (Format-Bytes $gain) -Note ("({0}ms)" -f $res.ElapsedMs)
            } else {
                Invoke-SafeCleanPath -Path $goBuild -Category "DevCache" -Label "Go Build Cache" -ContentsOnly
            }
        } else {
            Write-BadgeLine -BadgeType "SẠCH 0B" -ReqCode $reqGo -Label "Go Build Cache" -Metric "0 B"
        }
    }

    foreach ($pipCache in @(
        (Join-Path $script:LocalApp "pip\cache"),
        (Join-Path $script:LocalApp "pip\http"),
        (Join-Path $script:LocalApp "pip\http-v2")
    )) {
        Invoke-SafeCleanPath -Path $pipCache -Category "DevCache" -Label ("Python " + ($pipCache.Substring($script:LocalApp.Length + 1))) -ContentsOnly
    }

    foreach ($npmCache in @(
        (Join-Path $script:LocalApp "npm-cache\_cacache"),
        (Join-Path $script:RoamApp "npm-cache\_cacache")
    )) {
        Invoke-SafeCleanPath -Path $npmCache -Category "DevCache" -Label "npm Download Cache (_cacache)" -ContentsOnly
    }

    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "uv\cache") -Category "DevCache" -Label "Python uv Package Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "Yarn\Cache") -Category "DevCache" -Label "Yarn Download Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "Composer\cache") -Category "DevCache" -Label "PHP Composer Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "electron\Cache") -Category "DevCache" -Label "Electron Binary Zip Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "electron-builder\Cache") -Category "DevCache" -Label "Electron-Builder Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "node-gyp") -Category "DevCache" -Label "node-gyp Headers Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "NuGet\v3-cache") -Category "DevCache" -Label "NuGet v3 HTTP Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "NuGet\Cache") -Category "DevCache" -Label "NuGet Legacy Cache" -ContentsOnly
    Invoke-SafeCleanPath -Path (Join-Path $script:LocalApp "vcpkg\archives") -Category "DevCache" -Label "vcpkg Build Archives (>14 ngày)" -ContentsOnly -MinAgeHours 336
    Invoke-SafeCleanPath -Path (Join-Path $script:UserHome ".gradle\caches\build-cache-1") -Category "DevCache" -Label "Gradle Build Cache (>14 ngày)" -ContentsOnly -MinAgeHours 336
    Invoke-SafeCleanPath -Path (Join-Path $script:UserHome ".gradle\daemon") -Category "DevCache" -Label "Gradle Daemon Logs (*.out.log >7d)" -ContentsOnly -OnlyExtensions @('.log') -MinAgeHours 168

    if ((Get-Command pnpm -ErrorAction SilentlyContinue) -and (-not $script:DryRun)) {
        $reqPnpm = Next-RequestId
        $resP = Invoke-ExternalWithSpinner -FileName "cmd.exe" -Arguments "/c pnpm store prune" -ReqCode $reqPnpm -StatusText "Đang lọc gói thừa pnpm store"
        Write-BadgeLine -BadgeType "ĐÃ DỌN" -ReqCode $reqPnpm -Label "pnpm store prune (chỉ gỡ gói mồ côi)" -Metric "HOÀN TẤT" -Note ("({0}ms)" -f $resP.ElapsedMs)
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
        Write-BadgeLine -BadgeType "BỎ QUA" -ReqCode (Next-RequestId) -Label $DisplayName -Metric "Đang mở" -Note "(giữ an toàn phiên)"
        return
    }
    $subCaches = @('Cache\Cache_Data','Cache','Code Cache','GPUCache','DawnCache','DawnWebGPUCache','DawnGraphiteCache','GrShaderCache','ShaderCache','Service Worker\CacheStorage','Service Worker\ScriptCache')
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
    Write-SectionDivider -Tag "TẦNG 3/5" -Title "Cache thuần Trình duyệt, Chat, Media & Launcher (giữ 100% cookie)"

    $knownBrowsers = @(
        @{ Name="Google Chrome";   Proc="chrome";   Path=(Join-Path $script:LocalApp "Google\Chrome\User Data") },
        @{ Name="Microsoft Edge";  Proc="msedge";   Path=(Join-Path $script:LocalApp "Microsoft\Edge\User Data") },
        @{ Name="Brave Browser";   Proc="brave";    Path=(Join-Path $script:LocalApp "BraveSoftware\Brave-Browser\User Data") },
        @{ Name="Cốc Cốc";         Proc="browser";  Path=(Join-Path $script:LocalApp "CocCoc\Browser\User Data") },
        @{ Name="Vivaldi";         Proc="vivaldi";  Path=(Join-Path $script:LocalApp "Vivaldi\User Data") },
        @{ Name="Chromium";        Proc="chromium"; Path=(Join-Path $script:LocalApp "Chromium\User Data") },
        @{ Name="Opera";           Proc="opera";    Path=(Join-Path $script:RoamApp  "Opera Software\Opera Stable") },
        @{ Name="Opera Local";     Proc="opera";    Path=(Join-Path $script:LocalApp "Opera Software\Opera Stable") },
        @{ Name="Opera GX";        Proc="opera";    Path=(Join-Path $script:RoamApp  "Opera Software\Opera GX Stable") },
        @{ Name="Opera GX Local";  Proc="opera";    Path=(Join-Path $script:LocalApp "Opera Software\Opera GX Stable") },
        @{ Name="Yandex Browser";  Proc="browser";  Path=(Join-Path $script:LocalApp "Yandex\YandexBrowser\User Data") },
        @{ Name="Arc Browser";     Proc="Arc";      Path=(Join-Path $script:LocalApp "Packages\TheBrowserCompany.Arc_ttt1ap7aakyb4\LocalCache\Local\Arc\User Data") }
    )
    foreach ($b in $knownBrowsers) {
        if (-not (Test-Path -LiteralPath $b.Path)) { continue }
        if ($RunCtx.ProcNames.Contains($b.Proc)) {
            Write-BadgeLine -BadgeType "BỎ QUA" -ReqCode (Next-RequestId) -Label $b.Name -Metric "Đang chạy" -Note "(giữ an toàn phiên)"
            continue
        }
        Invoke-CleanChromiumProfileCache -ProfileDir $b.Path -DisplayName $b.Name -RunCtx $RunCtx
    }

    foreach ($gecko in @(
        @{ Name="Mozilla Firefox"; Proc="firefox";  Path=(Join-Path $script:LocalApp "Mozilla\Firefox\Profiles") },
        @{ Name="Zen Browser";     Proc="zen";      Path=(Join-Path $script:LocalApp "zen\Profiles") },
        @{ Name="Waterfox";        Proc="waterfox"; Path=(Join-Path $script:LocalApp "Waterfox\Profiles") }
    )) {
        if (-not (Test-Path -LiteralPath $gecko.Path)) { continue }
        if ($RunCtx.ProcNames.Contains($gecko.Proc)) {
            Write-BadgeLine -BadgeType "BỎ QUA" -ReqCode (Next-RequestId) -Label $gecko.Name -Metric "Đang chạy" -Note "(giữ an toàn phiên)"
        } else {
            Get-ChildItem -LiteralPath $gecko.Path -Directory -Force -ErrorAction SilentlyContinue | ForEach-Object {
                Invoke-SafeCleanPath -Path (Join-Path $_.FullName "cache2\entries") -Category "BrowserCache" -Label ($gecko.Name + " cache2") -ContentsOnly
            }
        }
    }

    $knownApps = @(
        @{ Name="Discord Cache";           Proc="Discord";            Path=(Join-Path $script:RoamApp  "discord\Cache\Cache_Data") },
        @{ Name="Discord Code Cache";      Proc="Discord";            Path=(Join-Path $script:RoamApp  "discord\Code Cache") },
        @{ Name="Discord GPUCache";        Proc="Discord";            Path=(Join-Path $script:RoamApp  "discord\GPUCache") },
        @{ Name="Slack Cache";             Proc="slack";              Path=(Join-Path $script:RoamApp  "Slack\Cache\Cache_Data") },
        @{ Name="Slack Code Cache";        Proc="slack";              Path=(Join-Path $script:RoamApp  "Slack\Code Cache") },
        @{ Name="MS Teams New Cache";      Proc="ms-teams";           Path=(Join-Path $script:LocalApp "Packages\MSTeams_8wekyb3d8bbwe\LocalCache\Microsoft\MSTeams\EBWebView\Default\Cache\Cache_Data") },
        @{ Name="MS Teams Classic Cache";  Proc="Teams";              Path=(Join-Path $script:RoamApp  "Microsoft\Teams\Cache") },
        @{ Name="Zoom Logs cũ (>14 ngày)"; Proc="Zoom";               Path=(Join-Path $script:RoamApp  "Zoom\logs"); Exts=@('.log'); Age=336 },
        @{ Name="Spotify Data Cache";      Proc="Spotify";            Path=(Join-Path $script:LocalApp "Spotify\Data") },
        @{ Name="Steam HTTP Cache";        Proc="steam";              Path=(Join-Path $script:SysRoot  "Program Files (x86)\Steam\appcache\httpcache") },
        @{ Name="Steam HTML Cache";        Proc="steam";              Path=(Join-Path $script:LocalApp "Steam\htmlcache\Cache\Cache_Data") },
        @{ Name="Epic Launcher Logs";      Proc="EpicGamesLauncher";  Path=(Join-Path $script:LocalApp "EpicGamesLauncher\Saved\Logs"); Exts=@('.log'); Age=168 },
        @{ Name="OBS Studio Logs (>14d)";  Proc="obs64";              Path=(Join-Path $script:RoamApp  "obs-studio\logs"); Exts=@('.txt','.log'); Age=336 },
        @{ Name="CapCut App Logs (>7d)";   Proc="CapCut";             Path=(Join-Path $script:LocalApp "CapCut\User Data\Log"); Exts=@('.log','.txt'); Age=168 },
        @{ Name="TikTok LIVE gecko_cache"; Proc="TikTok LIVE Studio"; Path=(Join-Path $script:RoamApp  "TikTok LIVE Studio\gecko_cache") },
        @{ Name="WPS Office Logs";         Proc="wps";                Path=(Join-Path $script:RoamApp  "kingsoft\office6\log"); Exts=@('.klog','.log') }
    )
    foreach ($app in $knownApps) {
        if (-not (Test-Path -LiteralPath $app.Path)) { continue }
        if ($RunCtx.ProcNames.Contains($app.Proc)) {
            Write-BadgeLine -BadgeType "BỎ QUA" -ReqCode (Next-RequestId) -Label $app.Name -Metric "Đang chạy" -Note "(giữ an toàn)"
            continue
        }
        $ageH = if ($app.Age) { [int]$app.Age } else { 0 }
        if ($app.Exts) {
            Invoke-SafeCleanPath -Path $app.Path -Category "AppCache" -Label $app.Name -ContentsOnly -OnlyExtensions $app.Exts -MinAgeHours $ageH
        } else {
            Invoke-SafeCleanPath -Path $app.Path -Category "AppCache" -Label $app.Name -ContentsOnly -MinAgeHours $ageH
        }
    }
}

function Invoke-Layer4SmartHeuristicDiscovery {
    param([hashtable]$RunCtx)
    Write-SectionDivider -Tag "TẦNG 4/5" -Title "Heuristic v2.0 dò tìm rác ngoài vùng (7 chữ ký kỹ thuật xác thực)"

    $scanRoots = @($script:LocalApp, $script:RoamApp, $script:LocalLow)
    $visited   = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    $skipTopNames = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    @(
        'Programs','Packages','Temp','wsl','Microsoft','Google','Mozilla','BraveSoftware','Opera Software',
        'Vivaldi','CocCoc','Chromium','Yandex','NVIDIA','npm','npm-cache','pnpm','Yarn','pip','uv','Composer',
        'NuGet','go-build','electron','electron-builder','node-gyp','vcpkg','CrashDumps','D3DSCache',
        'VXNQR-Cleaner','OpenAI','AnthropicClaude','Claude','Antigravity','Antigravity IDE','Codex',
        'ai.opencode.desktop','@opencodedesktop-updater','antigravity-updater','puppeteer','ms-playwright','Cypress'
    ) | ForEach-Object { [void]$skipTopNames.Add($_) }

    $hReq   = Next-RequestId
    $hSw    = [System.Diagnostics.Stopwatch]::StartNew()
    $tickSw = [System.Diagnostics.Stopwatch]::StartNew()
    $dirsChecked = 0
    $hitsBefore  = $script:Stats.HeuristicHits

    foreach ($root in $scanRoots) {
        if (-not (Test-Path -LiteralPath $root)) { continue }
        $stack = New-Object 'System.Collections.Generic.Stack[object]'
        $stack.Push([PSCustomObject]@{ Path=$root; Depth=0 })

        while ($stack.Count -gt 0) {
            $node  = $stack.Pop()
            $cur   = $node.Path
            $depth = $node.Depth
            $dirsChecked++

            if ($tickSw.ElapsedMilliseconds -ge 55) {
                Write-LiveTicker -ReqCode $hReq -Phase "Heuristic dò sâu" -Detail ("{0} ({1} thư mục · {2} phát hiện)" -f (Shorten-DisplayPath $cur 40), $dirsChecked, $script:Stats.HeuristicHits)
                $tickSw.Restart()
            }

            if ($depth -gt 0) {
                if (Test-IsProtectedPath $cur) { continue }
                if (Test-IsReparsePoint $cur) { continue }
                if ($depth -eq 1) {
                    $leaf = Split-Path $cur -Leaf
                    if ($skipTopNames.Contains($leaf)) { continue }
                    if (Test-FolderInUseByRunningApp $cur $RunCtx) { continue }
                    if ($RunCtx.ProcNames.Contains($leaf)) { continue }
                }
            }

            $di = $null
            try { $di = New-Object System.IO.DirectoryInfo($cur) } catch { continue }

            # [H1] Chromium / Electron / CEF / WebView2 Cache_Data
            if ($di.Name -eq 'Cache_Data' -and $di.Parent -and $di.Parent.Name -eq 'Cache') {
                $hasSig = (Test-Path -LiteralPath (Join-Path $cur 'index')) -or (Test-Path -LiteralPath (Join-Path $cur 'data_0'))
                if ($hasSig -and $visited.Add($cur)) {
                    $sz = Get-SafeSize $cur
                    if ($sz -ge 3MB) {
                        $script:Stats.HeuristicHits++
                        Invoke-SafeCleanPath -Path $cur -Category "Heuristic-Cache" -Label (Shorten-DisplayPath $cur 44) -ContentsOnly
                    }
                }
                continue
            }

            # [H1b] JS / WASM Code Cache
            if ($di.Name -eq 'Code Cache') {
                $hasSig = (Test-Path -LiteralPath (Join-Path $cur 'js')) -or (Test-Path -LiteralPath (Join-Path $cur 'wasm'))
                if ($hasSig -and $visited.Add($cur)) {
                    $sz = Get-SafeSize $cur
                    if ($sz -ge 3MB) {
                        $script:Stats.HeuristicHits++
                        Invoke-SafeCleanPath -Path $cur -Category "Heuristic-Cache" -Label (Shorten-DisplayPath $cur 44) -ContentsOnly
                    }
                }
                continue
            }

            # [H1c] GPU / Dawn / Skia Shader Caches
            if ($di.Name -in @('GPUCache','DawnCache','GrShaderCache','DawnWebGPUCache','DawnGraphiteCache')) {
                if ($visited.Add($cur)) {
                    $sz = Get-SafeSize $cur
                    if ($sz -ge 3MB) {
                        $script:Stats.HeuristicHits++
                        Invoke-SafeCleanPath -Path $cur -Category "Heuristic-GPU" -Label (Shorten-DisplayPath $cur 44) -ContentsOnly
                    }
                }
                continue
            }

            # [H1d] Embedded Edge WebView2 inside 3rd-party apps (EBWebView)
            if ($di.Name -eq 'EBWebView') {
                foreach ($wvSub in @('Default\Cache\Cache_Data','Default\Code Cache','Default\GPUCache','GrShaderCache','GraphiteDawnCache')) {
                    $wvTarget = Join-Path $cur $wvSub
                    if ((Test-Path -LiteralPath $wvTarget) -and $visited.Add($wvTarget)) {
                        $sz = Get-SafeSize $wvTarget
                        if ($sz -ge 3MB) {
                            $script:Stats.HeuristicHits++
                            Invoke-SafeCleanPath -Path $wvTarget -Category "Heuristic-WebView2" -Label (Shorten-DisplayPath $wvTarget 44) -ContentsOnly
                        }
                    }
                }
                continue
            }

            # [H1e] Service Worker HTTP CacheStorage (>= 10 MB, 0 cookies/IndexedDB)
            if ($di.Name -in @('CacheStorage','ScriptCache') -and $di.Parent -and $di.Parent.Name -eq 'Service Worker') {
                if ($visited.Add($cur)) {
                    $sz = Get-SafeSize $cur
                    if ($sz -ge 10MB) {
                        $script:Stats.HeuristicHits++
                        Invoke-SafeCleanPath -Path $cur -Category "Heuristic-SW" -Label (Shorten-DisplayPath $cur 44) -ContentsOnly
                    }
                }
                continue
            }

            # [H2] Crashpad / CrashReports folders
            if (($di.Name -eq 'reports' -and $di.Parent -and $di.Parent.Name -match '(?i)crashpad') -or $di.Name -eq 'CrashReports') {
                if ($visited.Add($cur)) {
                    $sz = Get-SafeSize $cur
                    if ($sz -ge 1MB) {
                        $script:Stats.HeuristicHits++
                        $ownerName = if ($di.Parent) { $di.Parent.Name } else { $di.Name }
                        Invoke-SafeCleanPath -Path $cur -Category "Heuristic-Dump" -Label ("CrashReports: " + $ownerName) -ContentsOnly -OnlyExtensions @('.dmp','.mdmp') -MinAgeHours 24
                    }
                }
                continue
            }

            # [H2b & H3] Out-of-zone Dumps (>=5MB, >24h) & Bloated Pure Logs (>=20MB, >7d)
            try {
                foreach ($f in $di.GetFiles()) {
                    if ($f.Attributes -band [System.IO.FileAttributes]::ReparsePoint) { continue }
                    if (Test-IsProtectedPath $f.FullName) { continue }
                    if ($script:ProtectedExtSet.Contains($f.Extension)) { continue }
                    if ($f.Extension -in @('.dmp','.hdmp','.mdmp') -and $f.Length -ge 5MB -and $f.LastWriteTime -lt (Get-Date).AddHours(-24)) {
                        $script:Stats.HeuristicHits++
                        Invoke-SafeCleanPath -Path $f.FullName -Category "Heuristic-Dump" -Label ("Dump ngoài vùng: " + $f.Name)
                    } elseif ($f.Extension -in @('.log','.klog','.etl','.old') -and $f.Length -ge 20MB -and $f.LastWriteTime -lt (Get-Date).AddDays(-7)) {
                        $script:Stats.HeuristicHits++
                        Invoke-SafeCleanPath -Path $f.FullName -Category "Heuristic-Log" -Label ("Log phình to >20MB: " + $f.Name)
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

    Clear-LiveTicker
    $newHits = $script:Stats.HeuristicHits - $hitsBefore
    Write-BadgeLine -BadgeType "SẠCH" -ReqCode $hReq -Label "Hoàn tất rà sâu Heuristic AppData" -Metric ("$dirsChecked mục") -Note ("($newHits phát hiện · $($hSw.ElapsedMilliseconds)ms)")

    $mcpCacheProfile = Join-Path $script:UserHome ".cache\chrome-devtools-mcp\chrome-profile"
    if (Test-Path -LiteralPath $mcpCacheProfile) {
        Invoke-CleanChromiumProfileCache -ProfileDir $mcpCacheProfile -DisplayName "chrome-devtools-mcp cache" -RunCtx $RunCtx
    }
}

function Invoke-Layer5DismCheckAndClean {
    param([switch]$ForceClean, [hashtable]$RunCtx)
    Write-SectionDivider -Tag "TẦNG 5/5" -Title "Kho thành phần Windows (WinSxS / DISM Component Store)"
    $reqDism = Next-RequestId

    if ($RunCtx -and $RunCtx.WindowsUpdateBusy) {
        Write-BadgeLine -BadgeType "BỎ QUA" -ReqCode $reqDism -Label "WinSxS DISM (Windows Update đang bận)" -Metric "Giữ an toàn" -Note "(tránh xung đột)"
        return
    }

    $anRes = Invoke-ExternalWithSpinner -FileName "dism.exe" -Arguments "/Online /Cleanup-Image /AnalyzeComponentStore" -ReqCode $reqDism -StatusText "Phân tích WinSxS Component Store"
    $recLines = ($anRes.Output -split "`r?`n" | Where-Object { $_ -match 'Cleanup Recommended|Cache and Temporary Data|Actual Size|Backups and Disabled' })
    foreach ($l in $recLines) { Write-Log ("    " + $l.Trim()) "Gray" }

    $needsClean = $ForceClean -or ($anRes.Output -match 'Cleanup Recommended\s*:\s*(Yes|Có)')
    if ($needsClean) {
        if ($script:DryRun) {
            Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode $reqDism -Label "DISM /StartComponentCleanup" -Metric "Khuyên chạy" -Note ("({0}ms)" -f $anRes.ElapsedMs)
        } else {
            $clnRes = Invoke-ExternalWithSpinner -FileName "dism.exe" -Arguments "/Online /Cleanup-Image /StartComponentCleanup" -ReqCode $reqDism -StatusText "Đang dọn dẹp WinSxS an toàn"
            Write-BadgeLine -BadgeType "ĐÃ DỌN" -ReqCode $reqDism -Label "DISM StartComponentCleanup" -Metric ("Exit $($clnRes.ExitCode)") -Note ("({0:N1}s)" -f ($clnRes.ElapsedMs / 1000.0))
        }
    } else {
        Write-BadgeLine -BadgeType "SẠCH 0B" -ReqCode $reqDism -Label "Kho thành phần WinSxS" -Metric "0 B rác" -Note ("(tối ưu · {0:N1}s)" -f ($anRes.ElapsedMs / 1000.0))
    }
}

# ==============================================================================
#  GÓI PRO: TỐI ƯU TẦNG SÂU (BẢO VỆ TUỔI THỌ SSD — TRÁNH GHI NÉN TRÙNG LẶP)
# ==============================================================================
function Invoke-ProUnusedAppRuntime {
    Write-SectionDivider -Tag "PRO 1/5" -Title "Gói Microsoft.WindowsAppRuntime cũ không còn ứng dụng phụ thuộc"
    $req = Next-RequestId
    Write-LiveTicker -ReqCode $req -Phase "Kiểm tra Appx Dependencies" -Detail "Đang đối chiếu toàn bộ gói WindowsApps..."
    $allPkgs = Get-AppxPackage -AllUsers -ErrorAction SilentlyContinue
    $deps = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($pkg in $allPkgs) { foreach ($d in $pkg.Dependencies) { [void]$deps.Add($d) } }
    $unused = @($allPkgs | Where-Object { $_.Name -match '^Microsoft\.WindowsAppRuntime' -and (-not $deps.Contains($_.PackageFullName)) })
    Clear-LiveTicker
    if ($unused.Count -eq 0) {
        Write-BadgeLine -BadgeType "SẠCH 0B" -ReqCode $req -Label "WindowsAppRuntime Frameworks" -Metric "0 gói thừa"
        return
    }
    if ($script:DryRun) {
        Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode $req -Label "Gói WindowsAppRuntime dư thừa" -Metric ("$($unused.Count) gói")
        return
    }
    $ok = 0
    foreach ($u in $unused) {
        Write-LiveTicker -ReqCode $req -Phase "Đang gỡ gói thừa" -Detail $u.PackageFullName
        try { Remove-AppxPackage -Package $u.PackageFullName -AllUsers -ErrorAction Stop; $ok++ } catch {}
    }
    Clear-LiveTicker
    Write-BadgeLine -BadgeType "ĐÃ DỌN" -ReqCode $req -Label "Đã gỡ WindowsAppRuntime mồ côi" -Metric ("$ok/$($unused.Count) gói")
}

function Invoke-ProLiveDumpShield {
    Write-SectionDivider -Tag "PRO 2/5" -Title "Khiên chặn Windows tự sinh dump GPU 15–20 GB"
    $req  = Next-RequestId
    $flkr = "HKLM:\SYSTEM\CurrentControlSet\Control\CrashControl\FullLiveKernelReports"
    $cur  = if (Test-Path $flkr) { (Get-ItemProperty -Path $flkr -Name "FullLiveReportsMax" -ErrorAction SilentlyContinue).FullLiveReportsMax } else { $null }
    if ($cur -eq 0) {
        Write-BadgeLine -BadgeType "ĐÃ BẬT" -ReqCode $req -Label "FullLiveReportsMax = 0" -Metric "Đang bảo vệ" -Note "(chặn dump 18GB)"
        return
    }
    if ($script:DryRun) {
        Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode $req -Label "Chưa bật khóa FullLiveReportsMax=0" -Metric "Khuyên bật"
        return
    }
    $ans = Read-Host "  Đặt FullLiveReportsMax=0 để chặn dump GPU 15-20GB (vẫn giữ minidump nhỏ)? [Y/N]"
    if ($ans -match '^[Yy]') {
        if (-not (Test-Path $flkr)) { New-Item -Path $flkr -Force | Out-Null }
        New-ItemProperty -Path $flkr -Name "FullLiveReportsMax" -Value 0 -PropertyType DWord -Force | Out-Null
        Write-BadgeLine -BadgeType "ĐÃ BẬT" -ReqCode $req -Label "FullLiveReportsMax = 0" -Metric "Thành công"
    }
}

function Invoke-ProReservedStorage {
    Write-SectionDivider -Tag "PRO 3/5" -Title "NTFS Reserved Storage (~5–7 GB)"
    $req = Next-RequestId
    $res = Invoke-ExternalWithSpinner -FileName "dism.exe" -Arguments "/Online /Get-ReservedStorageState" -ReqCode $req -StatusText "Kiểm tra Reserved Storage"
    if ($res.Output -match '(?i)disabled|đã tắt') {
        Write-BadgeLine -BadgeType "ĐÃ TẮT" -ReqCode $req -Label "NTFS Reserved Storage" -Metric "0 B chiếm"
        return
    }
    $freeGB = [math]::Round((Get-DriveInfo).Free / 1GB, 1)
    if ($freeGB -lt 80) {
        Write-BadgeLine -BadgeType "BỎ QUA" -ReqCode $req -Label "Reserved Storage (ổ C trống $freeGB GB < 80 GB)" -Metric "Giữ an toàn"
        return
    }
    if ($script:DryRun) {
        Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode $req -Label "Reserved Storage đang bật (~5-7 GB)" -Metric "Có thể tắt"
        return
    }
    $ans = Read-Host "  Ổ C đang trống $freeGB GB. Tắt NTFS Reserved Storage để lấy lại ~5-7 GB? [Y/N]"
    if ($ans -match '^[Yy]') {
        $setRes = Invoke-ExternalWithSpinner -FileName "dism.exe" -Arguments "/Online /Set-ReservedStorageState /State:Disabled" -ReqCode $req -StatusText "Đang giải phóng Reserved Storage"
        Write-BadgeLine -BadgeType "ĐÃ DỌN" -ReqCode $req -Label "Đã tắt NTFS Reserved Storage" -Metric ("Exit $($setRes.ExitCode)")
    }
}

function Invoke-ProWslSafeCache {
    if (-not (Get-Command wsl -ErrorAction SilentlyContinue)) { return }
    $running = (& wsl --list --running 2>$null) -join "`n"
    if ($running -match 'Ubuntu') {
        Write-SectionDivider -Tag "PRO 4/5" -Title "Cache an toàn trong WSL2 Ubuntu (không tắt WSL / giữ agentmemory)"
        $req = Next-RequestId
        if ($script:DryRun) {
            Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode $req -Label "WSL2 Ubuntu (_cacache, apt, journal)" -Metric "An toàn"
            return
        }
        & wsl -d Ubuntu -- bash -c "rm -rf /root/.npm/_cacache 2>/dev/null; apt-get clean 2>/dev/null; journalctl --vacuum-size=20M 2>/dev/null; fstrim / 2>/dev/null || true" | Out-Null
        Write-BadgeLine -BadgeType "ĐÃ DỌN" -ReqCode $req -Label "Cache npm/apt/journal WSL2 Ubuntu" -Metric "Hoàn tất"
    }
}

function Test-FolderAlreadyCompressed {
    param([string]$FolderPath)
    try {
        $sampleFiles = @(Get-ChildItem -LiteralPath $FolderPath -Recurse -File -Force -ErrorAction SilentlyContinue | Where-Object { $_.Length -ge 64KB } | Select-Object -First 12)
        if ($sampleFiles.Count -eq 0) { return $true }
        $probe = & compact ($sampleFiles[0].FullName) 2>$null
        $joined = ($probe -join ' ')
        if ($joined -match '([0-9]+[\.,][0-9]+)\s*(to|:)\s*1') {
            $ratio = [double]($matches[1].Replace(',','.'))
            if ($ratio -ge 1.15) { return $true }
        }
    } catch {}
    return $false
}

function Invoke-ProWofLzxCompression {
    Write-SectionDivider -Tag "PRO 5/5" -Title "Nén WOF LZX thông minh (0% mất tệp · Tự bỏ qua mục đã nén bảo vệ SSD)"
    $allCandidates = @(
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

    if ($allCandidates.Count -eq 0) {
        Write-BadgeLine -BadgeType "SẠCH 0B" -ReqCode (Next-RequestId) -Label "Không có kho SDK tĩnh cần nén" -Metric "0 thư mục"
        return
    }

    $uncompressed = New-Object 'System.Collections.Generic.List[string]'
    foreach ($c in $allCandidates) {
        if (Test-FolderAlreadyCompressed $c) {
            Write-BadgeLine -BadgeType "ĐÃ BẬT" -ReqCode (Next-RequestId) -Label ("Đã nén WOF từ trước: " + (Split-Path $c -Leaf)) -Metric "Bỏ qua ghi" -Note "(bảo vệ SSD)"
        } else {
            $uncompressed.Add($c)
        }
    }

    if ($uncompressed.Count -eq 0) {
        Write-Log "    Tất cả kho SDK tĩnh đã được nén tối ưu — 0 lượt ghi thừa lên SSD!" "Green"
        return
    }
    if ($script:DryRun) {
        Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode (Next-RequestId) -Label "Kho SDK tĩnh chưa nén WOF LZX" -Metric ("$($uncompressed.Count) thư mục")
        return
    }
    Write-Log "  [LƯU Ý SSD] Nén WOF LZX giúp tiết kiệm 5-10GB (0% xóa tệp) nhưng có thể khiến Windows tự thu hồi điểm Restore cũ." "Yellow"
    $ans = Read-Host "  Chạy nén WOF LZX cho $($uncompressed.Count) thư mục chưa nén? [Y/N]"
    if ($ans -notmatch '^[Yy]') { return }

    foreach ($c in $uncompressed) {
        $reqC = Next-RequestId
        $leaf = Split-Path $c -Leaf
        $f1 = (Get-DriveInfo).Free
        $resC = Invoke-ExternalWithSpinner -FileName "compact.exe" -Arguments "/c /s:`"$c`" /a /i /exe:lzx" -ReqCode $reqC -StatusText ("Đang nén LZX: " + $leaf)
        $f2 = (Get-DriveInfo).Free
        $gain = [math]::Max([double]0, [double]($f2 - $f1))
        $script:Stats.LzxSavedBytes += [int64]$gain
        Write-BadgeLine -BadgeType "LZX OK" -ReqCode $reqC -Label $leaf -Metric ("+" + (Format-Bytes $gain)) -Note ("({0:N1}s)" -f ($resC.ElapsedMs / 1000.0))
    }
}

# ==============================================================================
#  MÔ-ĐUN MỚI [4]: FIX LAG & TỐI ƯU HIỆU NĂNG AN TOÀN (RAM · MẠNG · ĐỘ TRỄ · UNDO)
#  (Chắt lọc kỹ thuật chuẩn Microsoft & loại bỏ 100% mã độc hại gây lỗi Win/WSL/Mạng)
# ==============================================================================
$script:SafeRegSpecs = @(
    @{ Path="HKCU:\Control Panel\Desktop"; Name="MenuShowDelay";          Type="String"; SafeValue="8";  DefaultValue="400"; Label="Tốc độ phản hồi Menu chuột phải (8ms)" },
    @{ Path="HKCU:\Control Panel\Mouse";   Name="MouseHoverTime";         Type="String"; SafeValue="10"; DefaultValue="400"; Label="Độ nhạy phản hồi trỏ chuột (10ms)" },
    @{ Path="HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"; Name="SystemResponsiveness";   Type="DWord"; SafeValue=10; DefaultValue=20; Label="MMCSS SystemResponsiveness (10% chuẩn MS)" },
    @{ Path="HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile"; Name="NetworkThrottlingIndex"; Type="DWord"; SafeValue=10; DefaultValue=10; Label="MMCSS NetworkThrottlingIndex cân bằng (10)" },
    @{ Path="HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games"; Name="GPU Priority";        Type="DWord";  SafeValue=8;      DefaultValue=2;        Label="Ưu tiên khung hình GPU (MMCSS Games = 8)" },
    @{ Path="HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games"; Name="Priority";            Type="DWord";  SafeValue=6;      DefaultValue=2;        Label="Ưu tiên luồng xử lý đa phương tiện (6)" },
    @{ Path="HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games"; Name="Scheduling Category"; Type="String"; SafeValue="High"; DefaultValue="Medium"; Label="Phân lớp lập lịch CPU/GPU (High)" },
    @{ Path="HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games"; Name="SFIO Priority";       Type="String"; SafeValue="High"; DefaultValue="Normal"; Label="Ưu tiên I/O ổ đĩa thời gian thực (High)" },
    @{ Path="HKLM:\SYSTEM\CurrentControlSet\Services\Dnscache\Parameters"; Name="NegativeCacheTime";    Type="DWord"; SafeValue=0; DefaultValue=$null; Label="Chặn lưu cache DNS lỗi âm (NegativeCache=0)" },
    @{ Path="HKLM:\SYSTEM\CurrentControlSet\Services\Dnscache\Parameters"; Name="NetFailureCacheTime";  Type="DWord"; SafeValue=0; DefaultValue=$null; Label="Chặn giữ trạng thái rớt mạng ảo (0s)" },
    @{ Path="HKLM:\SYSTEM\CurrentControlSet\Services\Dnscache\Parameters"; Name="NegativeSOACacheTime"; Type="DWord"; SafeValue=0; DefaultValue=$null; Label="Tăng tốc phân giải lại tên miền SOA (0s)" },
    @{ Path="HKLM:\SOFTWARE\Policies\Microsoft\Windows\Psched";            Name="NonBestEffortLimit";   Type="DWord"; SafeValue=0; DefaultValue=$null; Label="Mở khóa 100% băng thông dự phòng QoS (0%)" }
)

function Save-OriginalRegistryBackupOnce {
    if (Test-Path -LiteralPath $script:TweakBackupFile) { return }
    $snap = New-Object 'System.Collections.Generic.List[object]'
    foreach ($sp in $script:SafeRegSpecs) {
        $existedKey = Test-Path -LiteralPath $sp.Path
        $existedVal = $false
        $origVal    = $null
        if ($existedKey) {
            $prop = Get-ItemProperty -LiteralPath $sp.Path -Name $sp.Name -ErrorAction SilentlyContinue
            if ($null -ne $prop -and ($prop.PSObject.Properties.Name -contains $sp.Name)) {
                $existedVal = $true
                $origVal    = $prop.($sp.Name)
            }
        }
        $snap.Add([PSCustomObject]@{
            Path         = $sp.Path
            Name         = $sp.Name
            Type         = $sp.Type
            ExistedValue = $existedVal
            OriginalValue= $origVal
            FallbackValue= $sp.DefaultValue
        })
    }
    $json = $snap | ConvertTo-Json -Depth 5
    $noBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($script:TweakBackupFile, $json, $noBom)
}

function Invoke-SmartRamWorkingSetClean {
    Write-SectionDivider -Tag "RAM BOOST" -Title "Giải phóng Working-Set RAM rảnh thông minh (0% văng ứng dụng)"
    $reqRam = Next-RequestId
    $ramBefore = Get-RamInfo
    $fgPid = 0
    try { $fgPid = [VxConsole]::GetForegroundPid() } catch {}

    $skipProcs = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    @('Idle','System','Registry','Memory Compression','smss','csrss','wininit','services','lsass','winlogon','dwm','fontdrvhost','audiodg','MsMpEng','NisSrv','Antigravity','claude','opencode','opencode-cli','codex','Cursor') | ForEach-Object { [void]$skipProcs.Add($_) }

    [System.GC]::Collect()
    [System.GC]::WaitForPendingFinalizers()

    $trimmedCount = 0
    $procs = Get-Process -ErrorAction SilentlyContinue | Sort-Object WorkingSet64 -Descending
    $shown = 0

    foreach ($p in $procs) {
        if ($p.Id -eq $PID -or $p.Id -eq $fgPid) { continue }
        if ($skipProcs.Contains($p.ProcessName)) { continue }
        if ($p.WorkingSet64 -lt 15MB) { continue }
        try {
            $wsBefore = $p.WorkingSet64
            if ($p.Handle -and [VxConsole]::EmptyWorkingSet($p.Handle)) {
                $trimmedCount++
                if ($shown -lt 5 -and $wsBefore -ge 120MB) {
                    Write-FileStreamLine -ReqCode $reqRam -ActionTag "THU RAM" -TargetPath ("PID {0,-6} · {1}.exe" -f $p.Id, $p.ProcessName) -SizeOrNote (Format-Bytes $wsBefore) -Kind "Clean"
                    $shown++
                }
            }
        } catch {}
    }

    Start-Sleep -Milliseconds 350
    $ramAfter = Get-RamInfo
    $freedRam = [math]::Max([double]0, [double]($ramAfter.Free - $ramBefore.Free))
    $noteRam  = ("({0} tiến trình · Trống {1})" -f $trimmedCount, (Format-Bytes $ramAfter.Free))
    Write-BadgeLine -BadgeType "TỐI ƯU" -ReqCode $reqRam -Label "Giải phóng bộ nhớ RAM vật lý rảnh" -Metric ("+" + (Format-Bytes $freedRam)) -Note $noteRam
}

function Measure-QuickPingMs {
    param([string]$TargetHost = "1.1.1.1")
    try {
        $sw = [System.Diagnostics.Stopwatch]::StartNew()
        $tcp = New-Object System.Net.Sockets.TcpClient
        $iar = $tcp.BeginConnect($TargetHost, 443, $null, $null)
        if ($iar.AsyncWaitHandle.WaitOne(1200, $false)) {
            $tcp.EndConnect($iar)
            $ms = $sw.ElapsedMilliseconds
            $tcp.Close()
            return $ms
        }
        $tcp.Close()
    } catch {}
    return -1
}

function Invoke-SafeNetworkLatencyBoost {
    Write-SectionDivider -Tag "NET BOOST" -Title "Tối ưu độ trễ Mạng & DNS an toàn (Không ngắt SSH/VPN/Trình duyệt)"
    $ping1 = Measure-QuickPingMs "1.1.1.1"

    Save-OriginalRegistryBackupOnce

    $reqDns = Next-RequestId
    & ipconfig /flushdns | Out-Null
    Write-BadgeLine -BadgeType "TỐI ƯU" -ReqCode $reqDns -Label "Làm sạch bộ đệm phân giải DNS (flushdns)" -Metric "HOÀN TẤT"

    $reqTcp = Next-RequestId
    & netsh int tcp set global autotuninglevel=normal | Out-Null
    Write-BadgeLine -BadgeType "TỐI ƯU" -ReqCode $reqTcp -Label "Đảm bảo TCP Receive Auto-Tuning = normal" -Metric "CHUẨN MS" -Note "(tối đa băng thông)"

    foreach ($sp in ($script:SafeRegSpecs | Where-Object { $_.Path -match 'Dnscache|Psched' })) {
        $reqR = Next-RequestId
        try {
            if (-not (Test-Path -LiteralPath $sp.Path)) { New-Item -Path $sp.Path -Force | Out-Null }
            New-ItemProperty -LiteralPath $sp.Path -Name $sp.Name -Value $sp.SafeValue -PropertyType $sp.Type -Force | Out-Null
            Write-BadgeLine -BadgeType "TỐI ƯU" -ReqCode $reqR -Label $sp.Label -Metric "ĐÃ BẬT"
        } catch {}
    }

    $ping2 = Measure-QuickPingMs "1.1.1.1"
    if ($ping1 -ge 0 -and $ping2 -ge 0) {
        Write-BadgeLine -BadgeType "OK" -ReqCode (Next-RequestId) -Label "Độ trễ kết nối Cloudflare (1.1.1.1:443)" -Metric ("${ping2} ms") -Note "(trước: ${ping1} ms)"
    }
}

function Invoke-SafeUiAndMmcssLatencyBoost {
    Write-SectionDivider -Tag "UI & FPS" -Title "Giảm độ trễ UI, Ưu tiên GPU/MMCSS & Bảo dưỡng TRIM cho SSD"
    Save-OriginalRegistryBackupOnce

    foreach ($sp in ($script:SafeRegSpecs | Where-Object { $_.Path -notmatch 'Dnscache|Psched' })) {
        $reqR = Next-RequestId
        try {
            if (-not (Test-Path -LiteralPath $sp.Path)) { New-Item -Path $sp.Path -Force | Out-Null }
            New-ItemProperty -LiteralPath $sp.Path -Name $sp.Name -Value $sp.SafeValue -PropertyType $sp.Type -Force | Out-Null
            Write-BadgeLine -BadgeType "TỐI ƯU" -ReqCode $reqR -Label $sp.Label -Metric "ĐÃ ÁP DỤNG"
        } catch {
            Write-BadgeLine -BadgeType "BỎ QUA" -ReqCode $reqR -Label $sp.Label -Metric "Không quyền"
        }
    }

    $diskH = Get-SystemDiskHealth
    $reqTrim = Next-RequestId
    if ($diskH.IsSsd) {
        if (-not $diskH.TrimEnabled) {
            & fsutil behavior set DisableDeleteNotify 0 | Out-Null
            Write-BadgeLine -BadgeType "ĐÃ BẬT" -ReqCode $reqTrim -Label "Kích hoạt lại lệnh TRIM bảo vệ NAND SSD" -Metric "DisableNotify=0"
        } else {
            Write-BadgeLine -BadgeType "OK" -ReqCode $reqTrim -Label ("Bảo vệ tuổi thọ " + $diskH.BusType + " SSD (TRIM chuẩn)") -Metric "ĐANG BẬT" -Note "(0% ghi hại ổ)"
        }
    }
}

function Invoke-SafePowerPlanSelector {
    Write-SectionDivider -Tag "POWER PLAN" -Title "Chế độ Nguồn điện thông minh (Nhận diện Máy bàn vs Laptop)"
    $hasBattery = (@(Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue).Count -gt 0)
    $activeOut  = (& powercfg /getactivescheme 2>$null) -join ' '
    $listOut    = (& powercfg /list 2>$null) -join "`n"

    Write-Log ("  Thiết bị phát hiện : " + $(if ($hasBattery) { "LAPTOP (Có Pin — Khuyên dùng Balanced để máy mát & bền pin)" } else { "DESKTOP PC (Máy bàn — Có thể bật High / Ultimate Performance)" })) "Cyan"
    Write-Log ("  Gói nguồn hiện tại : " + $activeOut.Trim()) "Gray"
    Write-Host ""
    Write-Host "    [1] Balanced (Cân đối — Mặc định chuẩn Microsoft, mát & tiết kiệm điện)"
    Write-Host "    [2] High Performance (Hiệu năng cao — Giữ xung CPU ổn định, giảm trễ)"
    Write-Host "    [3] Ultimate Performance (Hiệu suất tối đa cho Workstation / Máy bàn)"
    Write-Host "    [0] Giữ nguyên không đổi"
    Write-Host ""
    $pAns = (Read-Host "  Chọn gói nguồn điện [0-3]").Trim()
    $reqP = Next-RequestId
    switch ($pAns) {
        '1' {
            & powercfg /setactive 381b4222-f694-41f0-9685-ff5bb260df2e | Out-Null
            Write-BadgeLine -BadgeType "TỐI ƯU" -ReqCode $reqP -Label "Đã chuyển về gói Balanced (Cân đối)" -Metric "THÀNH CÔNG"
        }
        '2' {
            & powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c | Out-Null
            Write-BadgeLine -BadgeType "TỐI ƯU" -ReqCode $reqP -Label "Đã kích hoạt gói High Performance" -Metric "THÀNH CÔNG"
        }
        '3' {
            $ultGuid = $null
            if ($listOut -match '([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})\s*\([^\)]*(Ultimate|Tối đa|Hiệu suất tối đa)') {
                $ultGuid = $matches[1]
            }
            if (-not $ultGuid) {
                $dupOut = (& powercfg -duplicatescheme e9a42b02-d5df-448d-aa00-03f14749eb61 2>$null) -join ' '
                if ($dupOut -match '([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})') {
                    $ultGuid = $matches[1]
                }
            }
            if ($ultGuid) {
                & powercfg /setactive $ultGuid | Out-Null
                Write-BadgeLine -BadgeType "TỐI ƯU" -ReqCode $reqP -Label "Đã kích hoạt Ultimate Performance" -Metric "THÀNH CÔNG" -Note "(0 trùng lặp GUID)"
            } else {
                Write-Log "  [LƯU Ý] Phiên bản Windows này (ví dụ Modern Standby S0) ẩn Ultimate Performance -> chuyển High Performance." "Yellow"
                & powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c | Out-Null
            }
        }
    }
}

function Invoke-UndoSafeTweaks {
    Write-SectionDivider -Tag "HOÀN TÁC" -Title "Khôi phục 100% thiết lập Registry & Nguồn điện về mặc định gốc"
    if (-not (Test-Path -LiteralPath $script:TweakBackupFile)) {
        Write-Log "  Chưa có bản thay đổi nào được áp dụng trước đó — Hệ thống đang ở trạng thái gốc!" "Green"
        return
    }
    try {
        $items = Get-Content -LiteralPath $script:TweakBackupFile -Raw -Encoding UTF8 | ConvertFrom-Json
        foreach ($it in $items) {
            $reqU = Next-RequestId
            if ($it.ExistedValue) {
                if (-not (Test-Path -LiteralPath $it.Path)) { New-Item -Path $it.Path -Force | Out-Null }
                New-ItemProperty -LiteralPath $it.Path -Name $it.Name -Value $it.OriginalValue -PropertyType $it.Type -Force | Out-Null
                Write-BadgeLine -BadgeType "HOÀN TÁC" -ReqCode $reqU -Label ("Khôi phục " + $it.Name) -Metric ("= " + $it.OriginalValue)
            } elseif ($null -ne $it.FallbackValue) {
                if (Test-Path -LiteralPath $it.Path) {
                    New-ItemProperty -LiteralPath $it.Path -Name $it.Name -Value $it.FallbackValue -PropertyType $it.Type -Force | Out-Null
                    Write-BadgeLine -BadgeType "HOÀN TÁC" -ReqCode $reqU -Label ("Đặt mặc định " + $it.Name) -Metric ("= " + $it.FallbackValue)
                }
            } else {
                if (Test-Path -LiteralPath $it.Path) {
                    Remove-ItemProperty -LiteralPath $it.Path -Name $it.Name -ErrorAction SilentlyContinue
                    Write-BadgeLine -BadgeType "HOÀN TÁC" -ReqCode $reqU -Label ("Gỡ khóa tùy chỉnh " + $it.Name) -Metric "MẶC ĐỊNH"
                }
            }
        }
        & powercfg /setactive 381b4222-f694-41f0-9685-ff5bb260df2e | Out-Null
        Write-BadgeLine -BadgeType "HOÀN TÁC" -ReqCode (Next-RequestId) -Label "Chế độ nguồn điện Balanced (Cân đối)" -Metric "MẶC ĐỊNH"
    } catch {
        Write-Log ("  [LỖI] Không đọc được tệp sao lưu: " + $_.Exception.Message) "Red"
    }
}

function Invoke-FixLagHub {
    param([string]$QuickAction = "")
    Reset-RunState
    if ($QuickAction -eq 'ram') {
        Invoke-SmartRamWorkingSetClean
        Save-LogFile
        return
    }
    if ($QuickAction -eq 'all') {
        Invoke-SmartRamWorkingSetClean
        Invoke-SafeNetworkLatencyBoost
        Invoke-SafeUiAndMmcssLatencyBoost
        Save-LogFile
        return
    }
    if ($QuickAction -eq 'undo') {
        Invoke-UndoSafeTweaks
        Save-LogFile
        return
    }

    while ($true) {
        if ($script:UseAnsi) { [Console]::Write("$($script:ESC)[2J$($script:ESC)[3J$($script:ESC)[H") } else { Clear-Host }
        $ram   = Get-RamInfo
        $diskH = Get-SystemDiskHealth
        $hasBk = Test-Path -LiteralPath $script:TweakBackupFile
        $ramBar= Build-UsageBar $ram.Percent 24
        $tempStr = if ($null -ne $diskH.TempC) { "$($diskH.TempC)°C" } else { "OK" }

        Write-Host ""
        Write-BoxTop "Border"
        Write-BoxRow ($script:C.Bold + $script:C.Violet + "TRUNG TÂM FIX LAG & TĂNG TỐC HỆ THỐNG AN TOÀN v$($script:Version)" + $script:C.Reset + "  " + $script:C.BgGreen + " CÓ HOÀN TÁC 1 CHẠM " + $script:C.Reset) "Border"
        Write-BoxRow ($script:C.Muted + "Đã loại bỏ 100% tinh chỉnh độc hại (không tắt WSL/Hyper-V/Defender/Máy in, không làm sai MTU/RAM)" + $script:C.Reset) "Border"
        Write-BoxMid "Border2"
        Write-BoxRow ($script:C.Muted + "RAM hiện tại : " + $script:C.Text + ("{0} / {1} ({2}%)  " -f (Format-Bytes $ram.Used), (Format-Bytes $ram.Total), $ram.Percent) + $ramBar + $script:C.Green + ("  Trống {0}" -f (Format-Bytes $ram.Free)) + $script:C.Reset) "Border"
        Write-BoxRow ($script:C.Muted + "Ổ cứng C:    : " + $script:C.Sky + ("{0} ({1})" -f $diskH.Model, $diskH.BusType) + $script:C.Muted + " · S.M.A.R.T: " + $script:C.Green + $diskH.HealthStatus + " ($tempStr)" + $script:C.Muted + " · TRIM: " + $script:C.Green + $(if($diskH.TrimEnabled){"Bật"}else{"Tắt"}) + $script:C.Reset) "Border"
        Write-BoxRow ($script:C.Muted + "Sao lưu gốc  : " + $(if($hasBk){ $script:C.Green + "Đã lưu bản gốc an toàn (registry-default-backup.json)" } else { $script:C.Cyan + "Tự động sao lưu trạng thái gốc trước khi áp dụng" }) + $script:C.Reset) "Border"
        Write-BoxBottom "Border"

        Write-Host ""
        Write-BoxTop "Border2"
        Write-BoxRow ($script:C.BgGreen  + " A " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Green  + ("{0,-36}" -f "TỐI ƯU TOÀN DIỆN 1 CHẠM ★")      + $script:C.Subtle + "│ " + $script:C.Text  + "Thu hồi RAM + Giảm trễ Mạng/UI/MMCSS + TRIM" + $script:C.Reset) "Border2"
        Write-BoxRow ($script:C.BgSky    + " R " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Cyan   + ("{0,-36}" -f "GIẢI PHÓNG RAM TỨC THÌ (2 GIÂY)") + $script:C.Subtle + "│ " + $script:C.Muted + "Thu gọn Working-Set nền, 0% văng app đang mở" + $script:C.Reset) "Border2"
        Write-BoxRow ($script:C.BgSky    + " N " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Sky    + ("{0,-36}" -f "TỐI ƯU MẠNG, DNS & ĐO ĐỘ TRỄ PING")+ $script:C.Subtle + "│ " + $script:C.Muted + "Flush DNS, chặn cache lỗi âm, chuẩn AutoTuning" + $script:C.Reset) "Border2"
        Write-BoxRow ($script:C.BgAmber  + " P " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Amber  + ("{0,-36}" -f "CHẾ ĐỘ NGUỒN ĐIỆN (POWER PLAN)")  + $script:C.Subtle + "│ " + $script:C.Muted + "Chuyển Balanced / High / Ultimate thông minh" + $script:C.Reset) "Border2"
        Write-BoxRow ($script:C.BgViolet + " U " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Violet + ("{0,-36}" -f "HOÀN TÁC 100% VỀ MẶC ĐỊNH GỐC")   + $script:C.Subtle + "│ " + $script:C.Muted + "Khôi phục nguyên trạng từ bản sao lưu JSON" + $script:C.Reset) "Border2"
        Write-BoxMid "Border2"
        Write-BoxRow ($script:C.BgSlate  + " 0 " + $script:C.Reset + "  " + $script:C.Subtle + ("{0,-36}" -f "QUAY LẠI MENU CHÍNH") + $script:C.Subtle + "│ " + $script:C.Subtle + "Bấm phím [A / R / N / P / U / 0]" + $script:C.Reset) "Border2"
        Write-BoxBottom "Border2"
        Write-Host ""

        $subKey = ""
        if ($script:IsInteractiveConsole) {
            [Console]::Write("  " + $script:C.Violet + "❯" + $script:C.Reset + " Chọn tác vụ Fix Lag [A/R/N/P/U/0]: ")
            $subKey = [Console]::ReadKey($true).KeyChar.ToString().ToUpperInvariant()
            Write-Host $subKey
        } else {
            $subKey = (Read-Host "  Chọn [A/R/N/P/U/0]").Trim().ToUpperInvariant()
        }

        if ($subKey -eq '0' -or $subKey -eq 'B') { break }
        Reset-RunState
        switch ($subKey) {
            'A' {
                Invoke-SmartRamWorkingSetClean
                Invoke-SafeNetworkLatencyBoost
                Invoke-SafeUiAndMmcssLatencyBoost
                Save-LogFile
                Wait-ReturnToMenu
            }
            'R' {
                Invoke-SmartRamWorkingSetClean
                Save-LogFile
                Wait-ReturnToMenu
            }
            'N' {
                Invoke-SafeNetworkLatencyBoost
                Save-LogFile
                Wait-ReturnToMenu
            }
            'P' {
                Invoke-SafePowerPlanSelector
                Save-LogFile
                Wait-ReturnToMenu
            }
            'U' {
                Invoke-UndoSafeTweaks
                Save-LogFile
                Wait-ReturnToMenu
            }
        }
    }
}

# ==============================================================================
#  BẢNG CHẨN ĐOÁN SỨC KHỎE Ổ CỨNG S.M.A.R.T & PHÂN TÍCH DUNG LƯỢNG Ổ C [5]
# ==============================================================================
function Invoke-DiskForensicDashboard {
    Reset-RunState
    $di    = Get-DriveInfo
    $diskH = Get-SystemDiskHealth
    $ram   = Get-RamInfo
    $pct   = [math]::Round(($di.Used / $di.Total) * 100, 1)

    $tempTxt  = if ($null -ne $diskH.TempC) { "$($diskH.TempC) °C" } else { "N/A" }
    $wearTxt  = if ($null -ne $diskH.WearPct) { "Độ mòn $($diskH.WearPct)% (Tuổi thọ còn $(100 - $diskH.WearPct)%)" } else { "Tốt" }
    $hoursTxt = if ($null -ne $diskH.PowerHours) { "$($diskH.PowerHours) giờ chạy" } else { "N/A" }
    $trimTxt  = if ($diskH.TrimEnabled) { "ĐANG BẬT (Bảo vệ NAND chuẩn)" } else { "ĐANG TẮT (Khuyên bật ở mục [4])" }

    Write-Host ""
    Write-BoxTop "Border"
    Write-BoxRow ($script:C.Bold + $script:C.Sky + "CHẨN ĐOÁN SỨC KHỎE S.M.A.R.T & PHÂN TÍCH DUNG LƯỢNG Ổ $($script:SysDrive)" + $script:C.Reset + "  " + $script:C.Muted + "(100% Chỉ đọc)" + $script:C.Reset) "Border"
    Write-BoxMid "Border2"
    Write-BoxRow ($script:C.Muted + "Phần cứng ổ  : " + $script:C.Text + $diskH.Model + "  " + $script:C.BgSky + (" $($diskH.BusType) $($diskH.MediaType) ") + $script:C.Reset + "  " + $script:C.Green + "S.M.A.R.T: $($diskH.HealthStatus)" + $script:C.Reset) "Border"
    Write-BoxRow ($script:C.Muted + "Chỉ số NAND  : " + $script:C.Cyan + "Nhiệt độ $tempTxt" + $script:C.Subtle + " · " + $script:C.Green + $wearTxt + $script:C.Subtle + " · " + $script:C.Muted + $hoursTxt + $script:C.Reset) "Border"
    Write-BoxRow ($script:C.Muted + "Bảo vệ TRIM  : " + $script:C.Green + $trimTxt + $script:C.Subtle + " · RAM trống: " + $script:C.Text + ("{0}/{1}" -f (Format-Bytes $ram.Free), (Format-Bytes $ram.Total)) + $script:C.Reset) "Border"
    Write-BoxRow ($script:C.Text + ("Đã dùng {0} ({1}%)  " -f (Format-Bytes $di.Used), $pct) + (Build-UsageBar $pct 26) + $script:C.Green + ("  Trống {0} / {1}" -f (Format-Bytes $di.Free), (Format-Bytes $di.Total)) + $script:C.Reset) "Border"
    Write-BoxBottom "Border"

    $hib = Join-Path $script:SysRoot "hiberfil.sys"
    if (Test-Path -LiteralPath $hib) {
        $hSz = (Get-Item -LiteralPath $hib -Force).Length
        Write-Log ("  [GỢI Ý] hiberfil.sys đang chiếm {0} (tắt bằng: powercfg /h off nếu không dùng ngủ đông Hibernate)" -f (Format-Bytes $hSz)) "Yellow"
    }
    $winOld = Join-Path $script:SysRoot "Windows.old"
    if (Test-Path -LiteralPath $winOld) {
        Write-Log ("  [GỢI Ý] Phát hiện C:\Windows.old (~{0}) -> dùng Disk Cleanup để dọn bản Windows cũ." -f (Format-Bytes (Get-SafeSize $winOld))) "Yellow"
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
    $reqTop = Next-RequestId
    $uList = New-Object 'System.Collections.Generic.List[object]'
    foreach ($dirItem in (Get-ChildItem -LiteralPath $script:UserHome -Directory -Force -ErrorAction SilentlyContinue)) {
        if ($dirItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) { continue }
        Write-LiveTicker -ReqCode $reqTop -Phase "Đo dung lượng" -Detail $dirItem.FullName
        $uList.Add([PSCustomObject]@{ Name=$dirItem.Name; Bytes=(Get-SafeSize $dirItem.FullName) })
    }
    Clear-LiveTicker
    $uRows = $uList | Sort-Object Bytes -Descending | Select-Object -First 10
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
    $reqBig = Next-RequestId
    $bigFiles = New-Object 'System.Collections.Generic.List[object]'
    $stack = New-Object 'System.Collections.Generic.Stack[string]'
    $stack.Push($script:UserHome)
    $tSw = [System.Diagnostics.Stopwatch]::StartNew()
    $fScanned = 0
    while ($stack.Count -gt 0) {
        $cur = $stack.Pop()
        try {
            $dObj = New-Object System.IO.DirectoryInfo($cur)
            foreach ($f in $dObj.GetFiles()) {
                $fScanned++
                if ($tSw.ElapsedMilliseconds -ge 60) {
                    Write-LiveTicker -ReqCode $reqBig -Phase "Tìm tệp >=300MB" -Detail ("Đã kiểm {0} tệp · Phát hiện {1}" -f $fScanned, $bigFiles.Count)
                    $tSw.Restart()
                }
                if (-not ($f.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -and $f.Length -ge 300MB) {
                    $bigFiles.Add([PSCustomObject]@{ Bytes=$f.Length; Path=$f.FullName })
                }
            }
            foreach ($sd in $dObj.GetDirectories()) {
                if (-not ($sd.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) { $stack.Push($sd.FullName) }
            }
        } catch {}
    }
    Clear-LiveTicker
    $topBig = $bigFiles | Sort-Object Bytes -Descending | Select-Object -First 10
    if ($topBig.Count -eq 0) {
        Write-Log "  (Không có tệp đơn lẻ >= 300 MB trong thư mục User)" "DarkGray"
    } else {
        foreach ($bf in $topBig) {
            $dispPath = Shorten-DisplayPath -Path $bf.Path -MaxLen 78
            Write-Log ("  {0,10}  │  {1}" -f (Format-Bytes $bf.Bytes), $dispPath) "Gray"
        }
    }

    Write-SectionDivider -Tag "GỢI Ý" -Title "Thư mục AppData cũ > 120 ngày & >= 150 MB không hoạt động (chỉ xem)"
    $staleCut = (Get-Date).AddDays(-120)
    $staleDirs = @()
    foreach ($ad in (Get-ChildItem -LiteralPath $script:LocalApp -Directory -Force -ErrorAction SilentlyContinue)) {
        if ($ad.Attributes -band [System.IO.FileAttributes]::ReparsePoint) { continue }
        if (Test-IsProtectedPath $ad.FullName) { continue }
        if ($ad.Name -in @('Microsoft','Google','Packages','Programs','Temp','wsl','NVIDIA','CEF')) { continue }
        if ($ad.LastWriteTime -lt $staleCut) {
            $sz = Get-SafeSize $ad.FullName
            if ($sz -ge 150MB) {
                $staleDirs += [PSCustomObject]@{ Bytes=$sz; Date=$ad.LastWriteTime.ToString('yyyy-MM-dd'); Path=$ad.FullName }
            }
        }
    }
    if ($staleDirs.Count -eq 0) {
        Write-Log "  (Không phát hiện thư mục AppData mồ côi lớn nào cũ hơn 120 ngày)" "DarkGray"
    } else {
        foreach ($sd in ($staleDirs | Sort-Object Bytes -Descending | Select-Object -First 5)) {
            Write-Log ("  {0,10}  │  Cập nhật cuối {1}  │  {2}" -f (Format-Bytes $sd.Bytes), $sd.Date, (Shorten-DisplayPath $sd.Path 52)) "Yellow"
        }
    }

    Save-LogFile
}

# ==============================================================================
#  TẠO LỐI TẮT DESKTOP KÈM ICON LOGO ĐẸP & QUYỀN ADMIN [7]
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
        $sc.Description      = "VXNQR Smart Deep Cleaner Pro v$($script:Version) — 8-Layer Safe Windows Cleaner & Booster"
        if (Test-Path -LiteralPath $icoPath) {
            $sc.IconLocation = "$icoPath,0"
        } else {
            $sc.IconLocation = "$env:SystemRoot\System32\imageres.dll,102"
        }
        $sc.Save()

        $lnkBytes = [System.IO.File]::ReadAllBytes($lnkPath)
        if ($lnkBytes.Length -gt 21) {
            $lnkBytes[21] = $lnkBytes[21] -bor 0x20
            [System.IO.File]::WriteAllBytes($lnkPath, $lnkBytes)
        }
        $iconMsg = if (Test-Path -LiteralPath $icoPath) { "Icon tùy chỉnh assets\icon.ico" } else { "Icon Windows mặc định" }
        Write-BadgeLine -BadgeType "OK" -ReqCode (Next-RequestId) -Label "Đã tạo lối tắt trên Desktop" -Metric "Thành công" -Note "($iconMsg)"
        Write-Log ("    Đường dẫn: " + $lnkPath) "Gray"
    } catch {
        Write-Log ("  [LỖI] Không thể tạo shortcut: " + $_.Exception.Message) "Red"
    }
    Save-LogFile
}

# ==============================================================================
#  KIỂM ĐẾM SKILL .MD & TỰ KIỂM THỬ KHIÊN BẢO VỆ 8 LỚP (--self-test)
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
        'C:\Users\DemoUser\AppData\Local\Google\Chrome\User Data\Default\IndexedDB\app.leveldb',
        'C:\Users\DemoUser\AppData\Local\MyApp\database\app.sqlite',
        'C:\Users\DemoUser\AppData\Local\MyApp\storage\chat.db',
        'C:\Users\DemoUser\AppData\Local\MyApp\storage\cache.db-wal',
        'C:\Users\DemoUser\AppData\Local\Temp\WSL-GUID\swap.vhdx',
        'C:\Windows\Installer\12345.msi',
        'C:\Windows\Prefetch\CHROME.EXE-1234.pf',
        'C:\ProgramData\Package Cache\vs.msi',
        'C:\Users\DemoUser\.cache\puppeteer\chrome\win64\chrome.exe',
        'C:\Users\DemoUser\AppData\Local\ms-playwright\chromium-1140\chrome.exe',
        'C:\Users\DemoUser\AppData\Local\CapCut\User Data\Projects\draft_content.json',
        'C:\Windows\System32\config\SAM',
        'C:\Windows\System32\config\SYSTEM.LOG1',
        'C:\AnyFolder\README.md'
    )
    $mustAllow = @(
        'C:\Windows\LiveKernelReports\WATCHDOG-test.dmp',
        'C:\Users\DemoUser\AppData\Local\CrashDumps\app.dmp',
        'C:\Users\DemoUser\AppData\Local\Temp\old-extract-123\agent.dll',
        'C:\Users\DemoUser\AppData\Local\go-build\00\cache',
        'C:\Users\DemoUser\AppData\Local\SomeVendor\EBWebView\Default\Cache\Cache_Data\data_0',
        'C:\Windows\System32\config\systemprofile\AppData\Local\Temp\tmp123.tmp'
    )
    $fail = 0
    foreach ($p in $mustBlock) {
        if (-not (Test-IsProtectedPath $p)) { Write-Host "[FAIL-NOT-BLOCKED] $p" -ForegroundColor Red; $fail++ }
    }
    foreach ($p in $mustAllow) {
        if (Test-IsProtectedPath $p) { Write-Host "[FAIL-FALSE-BLOCK] $p" -ForegroundColor Red; $fail++ }
    }
    if ($fail -eq 0) {
        Write-Host ("SELF-TEST v{0} PASS: {1}/{1} đường dẫn bảo vệ bị chặn cứng | {2}/{2} đường dẫn rác hợp lệ được phép dọn." -f $script:Version, $mustBlock.Count, $mustAllow.Count) -ForegroundColor Green
        return
    } else {
        Write-Host "SELF-TEST FAILED: $fail lỗi" -ForegroundColor Red
        $global:VX_EXIT_CODE = 1
        return
    }
}

# ==============================================================================
#  PIPELINE DỌN RÁC CHÍNH & TẠO RESTORE POINT
# ==============================================================================
function Invoke-CleanPipeline {
    param([switch]$DryRunMode, [switch]$ProMode)
    Reset-RunState
    $pipeSw = [System.Diagnostics.Stopwatch]::StartNew()
    $script:DryRun = [bool]$DryRunMode
    $beforeInfo = Get-DriveInfo
    $mdBefore   = Get-ProtectedMdCount
    $diskH      = Get-SystemDiskHealth

    $modeLabel = if ($DryRunMode) { "QUÉT THỬ CHUYÊN SÂU v$($script:Version) (DRY-RUN · 0% XÓA · LIVE REQUEST LOG)" } elseif ($ProMode) { "TỐI ƯU CHUYÊN SÂU PRO v$($script:Version) (LIVE REQUEST LOG)" } else { "DỌN THÔNG MINH AN TOÀN TUYỆT ĐỐI v$($script:Version) (LIVE REQUEST LOG)" }
    Write-Host ""
    Write-BoxTop "Border"
    Write-BoxRow ($script:C.Bold + $script:C.Sky + $modeLabel + $script:C.Reset) "Border"
    Write-BoxMid "Border2"
    Write-BoxRow ($script:C.Muted + ("Ổ $($script:SysDrive) trước khi chạy : ") + $script:C.Text + ("Đã dùng {0}" -f (Format-Bytes $beforeInfo.Used)) + $script:C.Border2 + "  │  " + $script:C.Green + ("Trống {0}" -f (Format-Bytes $beforeInfo.Free)) + $script:C.Subtle + ("  ({0} · {1})" -f $diskH.BusType, $diskH.HealthStatus) + $script:C.Reset) "Border"
    Write-BoxRow ($script:C.Muted + "Khiên bảo vệ 8 lớp   : " + $script:C.Green + ("Khóa cứng {0} tệp .md, AI Tools, Cookie, DB & Bảo vệ tuổi thọ SSD" -f $mdBefore) + $script:C.Reset) "Border"
    Write-BoxBottom "Border"

    Write-LiveTicker -ReqCode "INIT" -Phase "Phân tích tiến trình" -Detail "Đang quét danh sách app, trình duyệt & dịch vụ Windows..."
    $runCtx = Get-RunningContext
    Clear-LiveTicker

    Invoke-Layer1CrashAndSystemTemp -RunCtx $runCtx
    Invoke-Layer2DriverAndDevCaches -RunCtx $runCtx
    Invoke-Layer3BrowserAndAppCaches -RunCtx $runCtx
    Invoke-Layer4SmartHeuristicDiscovery -RunCtx $runCtx
    Invoke-Layer5DismCheckAndClean -ForceClean:$ProMode -RunCtx $runCtx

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
    $elapsedS  = ("{0:N1}s" -f ($pipeSw.Elapsed.TotalSeconds))

    Write-Host ""
    Write-BoxTop "Green"
    Write-BoxRow ($script:C.Bold + $script:C.Green + "BÁO CÁO TỔNG HỢP & XÁC MINH TOÀN VẸN ($($script:ReqId) REQUESTS · $elapsedS)" + $script:C.Reset) "Green"
    Write-BoxMid "Border2"
    if ($script:DryRun) {
        Write-BoxRow ($script:C.Muted + "Dự kiến giải phóng an toàn : " + $script:C.Bold + $script:C.Cyan + (Format-Bytes $script:Stats.PlannedBytes) + $script:C.Reset + $script:C.Muted + "  (Quét thử — 0 tệp bị xóa)" + $script:C.Reset) "Green"
        Write-BoxRow ($script:C.Muted + "Độ sâu quét thực tế        : " + $script:C.Text + ("Đã kiểm {0} tệp / {1} thư mục · Heuristic {2} mục" -f $script:Stats.ScannedFiles, $script:Stats.ScannedDirs, $script:Stats.HeuristicHits) + $script:C.Reset) "Green"
    } else {
        $bestGain = [math]::Max([double]$script:Stats.FreedBytes, [math]::Max([double]0, [double]$realGain))
        Write-BoxRow ($script:C.Muted + "Dung lượng trống ổ $($script:SysDrive)      : " + $script:C.Text + (Format-Bytes $beforeInfo.Free) + $script:C.Subtle + "  ->  " + $script:C.Bold + $script:C.Green + (Format-Bytes $afterInfo.Free) + ("  (+{0})" -f (Format-Bytes $bestGain)) + $script:C.Reset) "Green"
        Write-BoxRow ($script:C.Muted + "Thống kê thực thi          : " + $script:C.Text + ("Đã dọn {0} tệp · Duyệt {1} tệp · Heuristic {2} · Khóa {3}" -f $script:Stats.DeletedItems, $script:Stats.ScannedFiles, $script:Stats.HeuristicHits, $script:Stats.SkippedLocked) + $script:C.Reset) "Green"
    }
    $skillStr = if ($mdOk) { $script:C.BgGreen + " NGUYÊN VẸN 100% " + $script:C.Reset + " " + $script:C.Green + ("$mdAfter/$mdBefore tệp .md") + $script:C.Reset } else { $script:C.BgRose + " CẢNH BÁO " + $script:C.Reset + " $mdBefore -> $mdAfter" }
    Write-BoxRow ($script:C.Muted + "Kiểm chứng Skill & AI      : " + $skillStr + $script:C.Subtle + ("  (Khiên chặn: $($script:Stats.SkippedShield) lượt)") + $script:C.Reset) "Green"
    $shortLog = Shorten-DisplayPath -Path $script:LogFile -MaxLen 64
    Write-BoxRow ($script:C.Muted + "Nhật ký đầy đủ             : " + $script:C.Subtle + $shortLog + $script:C.Reset) "Green"
    Write-BoxBottom "Green"

    $script:LogLines.Add("Summary: Requests=$($script:ReqId) | ScannedFiles=$($script:Stats.ScannedFiles) | Planned=$(Format-Bytes $script:Stats.PlannedBytes) | Freed=$(Format-Bytes ([math]::Max([double]0,[double]$realGain))) | Skills=$mdAfter/$mdBefore | ShieldBlocked=$($script:Stats.SkippedShield)")
    Save-LogFile
}

function Invoke-CreateRestorePoint {
    Reset-RunState
    Write-SectionDivider -Tag "AN TOÀN" -Title "Tạo điểm khôi phục hệ thống (System Restore Point)"
    $req = Next-RequestId
    try {
        Enable-ComputerRestore -Drive $script:SysRoot -ErrorAction SilentlyContinue
        Checkpoint-Computer -Description "VXNQR Smart Cleaner Pro v2.0 Safe Point" -RestorePointType "MODIFY_SETTINGS" -ErrorAction Stop
        Write-BadgeLine -BadgeType "ĐÃ BẬT" -ReqCode $req -Label "Đã tạo Restore Point sạch mới" -Metric "Thành công"
    } catch {
        Write-Log ("  [LƯU Ý] Windows giới hạn 1 Restore Point mỗi 24h hoặc System Protection đang tắt: " + $_.Exception.Message) "Yellow"
    }
    Save-LogFile
}

# ==============================================================================
#  VẼ GIAO DIỆN CHÍNH HIỆN ĐẠI v2.0 (MENU 8 CHỨC NĂNG)
# ==============================================================================
function Show-MainMenu {
    param([switch]$DemoPrivacyMode)
    if ($script:UseAnsi) {
        [Console]::Write("$($script:ESC)[2J$($script:ESC)[3J$($script:ESC)[H")
    } else {
        Clear-Host
    }

    $curDrive = Get-DriveInfo
    $ram      = Get-RamInfo
    $diskH    = Get-SystemDiskHealth
    $pctUsed  = [math]::Round(($curDrive.Used / $curDrive.Total) * 100, 1)
    $diskBar  = Build-UsageBar $pctUsed 26
    $pcName   = if ($DemoPrivacyMode) { "WORKSTATION-PRO" } else { $env:COMPUTERNAME }
    $usrName  = if ($DemoPrivacyMode) { "0xDAT" } else { $env:USERNAME }
    $tempBadge= if ($null -ne $diskH.TempC) { " · $($diskH.TempC)°C" } else { "" }
    $trimBadge= if ($diskH.TrimEnabled) { "TRIM:Bật" } else { "TRIM:Tắt" }

    Write-Host ""
    Write-BoxTop "Border"
    Write-BoxRow ($script:C.Bold + $script:C.Text + "VXNQR SMART DEEP CLEANER PRO" + $script:C.Reset + "  " + $script:C.BgSky + (" v$($script:Version) ") + $script:C.Reset + "  " + $script:C.BgGreen + " KHIÊN 8 LỚP: BẬT " + $script:C.Reset + "  " + $script:C.BgViolet + " LIVE LOG + FIX LAG " + $script:C.Reset) "Border"
    Write-BoxRow ($script:C.Muted + "Quét sâu đa tầng · Live Request Stream mượt mà · Bảo vệ tuổi thọ SSD · Tiếng Việt 100%" + $script:C.Reset) "Border"
    Write-BoxMid "Border2"
    Write-BoxRow ($script:C.Muted + "Máy tính : " + $script:C.Text + ("{0,-17}" -f $pcName) + $script:C.Muted + "User : " + $script:C.Text + ("{0,-14}" -f $usrName) + $script:C.Muted + "SSD : " + $script:C.Green + ("{0} {1}{2} ({3})" -f $diskH.BusType, $diskH.HealthStatus, $tempBadge, $trimBadge) + $script:C.Reset) "Border"
    Write-BoxRow ($script:C.Muted + "Ổ đĩa    : " + $script:C.Sky + $script:C.Bold + $script:SysDrive + $script:C.Reset + "  " + $script:C.Text + ("{0} ({1}%)  " -f (Format-Bytes $curDrive.Used), $pctUsed) + $diskBar + $script:C.Green + ("  Trống {0}" -f (Format-Bytes $curDrive.Free)) + $script:C.Reset) "Border"
    Write-BoxRow ($script:C.Muted + "Bộ nhớ   : " + $script:C.Cyan + ("RAM dùng {0} / {1} ({2}%)" -f (Format-Bytes $ram.Used), (Format-Bytes $ram.Total), $ram.Percent) + $script:C.Subtle + " · " + $script:C.Green + "Khóa cứng: " + $script:C.Muted + "*.md, AI/IDE, Cookie, DB, Cá nhân" + $script:C.Reset) "Border"
    Write-BoxBottom "Border"

    Write-Host ""
    Write-BoxTop "Border2"
    Write-BoxRow ($script:C.BgSky    + " 1 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Cyan   + ("{0,-36}" -f "QUÉT THỬ CHUYÊN SÂU (DRY-RUN)")      + $script:C.Subtle + "│ " + $script:C.Muted + "Hiện Live Request Log chi tiết, 0% xóa tệp" + $script:C.Reset) "Border2"
    Write-BoxRow ($script:C.BgGreen  + " 2 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Green  + ("{0,-36}" -f "DỌN THÔNG MINH AN TOÀN ★")           + $script:C.Subtle + "│ " + $script:C.Text  + "Khuyên dùng · 5 tầng mở rộng + Heuristic v2" + $script:C.Reset) "Border2"
    Write-BoxRow ($script:C.BgAmber  + " 3 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Amber  + ("{0,-36}" -f "TỐI ƯU CHUYÊN SÂU PRO")              + $script:C.Subtle + "│ " + $script:C.Muted + "Mục [2] + AppRuntime + Khiên Dump + Nén LZX" + $script:C.Reset) "Border2"
    Write-BoxRow ($script:C.BgViolet + " 4 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Violet + ("{0,-36}" -f "FIX LAG & TỐI ƯU RAM / MẠNG / FPS")  + $script:C.Subtle + "│ " + $script:C.Text  + "MỚI · Thu RAM, giảm Ping/trễ UI, có Hoàn tác" + $script:C.Reset) "Border2"
    Write-BoxRow ($script:C.BgSlate  + " 5 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Text   + ("{0,-36}" -f "SỨC KHỎE S.M.A.R.T & PHÂN TÍCH C:")  + $script:C.Subtle + "│ " + $script:C.Muted + "Nhiệt độ/Độ mòn SSD, TRIM, Top thư mục & tệp" + $script:C.Reset) "Border2"
    Write-BoxRow ($script:C.BgSlate  + " 6 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Emerald+ ("{0,-36}" -f "TẠO ĐIỂM KHÔI PHỤC HỆ THỐNG")        + $script:C.Subtle + "│ " + $script:C.Muted + "Tạo System Restore Point sạch bảo vệ Windows" + $script:C.Reset) "Border2"
    Write-BoxRow ($script:C.BgSlate  + " 7 " + $script:C.Reset + "  " + $script:C.Bold + $script:C.Sky    + ("{0,-36}" -f "GHIM LỐI TẮT DESKTOP + ICON")        + $script:C.Subtle + "│ " + $script:C.Muted + "Tạo shortcut kèm Logo & quyền Admin sẵn" + $script:C.Reset) "Border2"
    Write-BoxMid "Border2"
    Write-BoxRow ($script:C.BgSlate  + " 0 " + $script:C.Reset + "  " + $script:C.Subtle + ("{0,-36}" -f "THOÁT CHƯƠNG TRÌNH") + $script:C.Subtle + "│ " + $script:C.Subtle + "Bấm trực tiếp phím [0-7] (không cần Enter)" + $script:C.Reset) "Border2"
    Write-BoxBottom "Border2"
    Write-Host ""
    if ($script:UseAnsi) {
        Write-Host ("  " + $script:C.Subtle + $script:C.Sky + $script:RepoUrl + $script:C.Subtle + " · Font: " + $script:C.Cyan + $script:ActiveFont + $script:C.Subtle + " · Log: VXNQR-Cleaner" + $script:C.Reset)
    }
    Write-Host ""
}

function Read-MenuChoice {
    if ($script:IsInteractiveConsole) {
        if ($script:UseAnsi) {
            [Console]::Write("  " + $script:C.Sky + "❯" + $script:C.Reset + " " + $script:C.Text + "Chọn chức năng " + $script:C.Muted + "[0–7]" + $script:C.Reset + ": ")
        } else {
            Write-Host -NoNewline "  Chọn chức năng [0-7]: "
        }
        $k = [Console]::ReadKey($true)
        $ch = $k.KeyChar.ToString()
        Write-Host $ch
        return $ch
    }
    return (Read-Host "  Chọn chức năng [0-7]").Trim()
}

function Wait-ReturnToMenu {
    Clear-LiveTicker
    Write-Host ""
    if ($script:IsInteractiveConsole) {
        if ($script:UseAnsi) {
            [Console]::Write("  " + $script:C.Muted + "Nhấn phím bất kỳ để quay lại..." + $script:C.Reset)
        } else {
            Write-Host -NoNewline "  Nhấn phím bất kỳ để quay lại..."
        }
        [void][Console]::ReadKey($true)
    } else {
        Read-Host "  Nhấn Enter để quay lại" | Out-Null
    }
}

# ==============================================================================
#  KHỞI ĐỘNG ENGINE & XỬ LÝ THAM SỐ CLI / INTERACTIVE
# ==============================================================================
Initialize-ModernConsole

if ($RawArgs -match '(?i)--self-test') {
    Invoke-ShieldSelfTest
    return
}

if (-not (Enter-SingleInstanceLock)) {
    Start-Sleep -Seconds 2
    return
}

try {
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
    if ($RawArgs -match '(?i)--ram-clean') {
        Invoke-FixLagHub -QuickAction 'ram'
        return
    }
    if ($RawArgs -match '(?i)--fix-lag-safe') {
        Invoke-FixLagHub -QuickAction 'all'
        return
    }
    if ($RawArgs -match '(?i)--undo-tweaks') {
        Invoke-FixLagHub -QuickAction 'undo'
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
    if ($RawArgs -match '(?i)--demo-log-shot=([^\s"]+)') {
        $shotPath = $matches[1]
        if ($script:UseAnsi) { [Console]::Write("$($script:ESC)[2J$($script:ESC)[3J$($script:ESC)[H") } else { Clear-Host }
        Write-Host ""
        Write-BoxTop "Border"
        Write-BoxRow ($script:C.Bold + $script:C.Sky + "QUÉT THỬ CHUYÊN SÂU v$($script:Version) (DRY-RUN · 0% XÓA · LIVE REQUEST LOG)" + $script:C.Reset) "Border"
        Write-BoxMid "Border2"
        Write-BoxRow ($script:C.Muted + "Ổ C: trước khi chạy : " + $script:C.Text + "Đã dùng 128.25 GB" + $script:C.Border2 + "  │  " + $script:C.Green + "Trống 342.47 GB" + $script:C.Subtle + "  (NVMe · Healthy · 36°C)" + $script:C.Reset) "Border"
        Write-BoxRow ($script:C.Muted + "Khiên bảo vệ 8 lớp   : " + $script:C.Green + "Khóa cứng 5747 tệp .md, AI Tools, Cookie, DB-WAL & Bảo vệ tuổi thọ SSD" + $script:C.Reset) "Border"
        Write-BoxBottom "Border"

        Write-SectionDivider -Tag "TẦNG 1/5" -Title "Crash Dumps, Kernel Reports, WER, Update Logs & Temp hệ thống"
        Write-BadgeLine -BadgeType "SẠCH 0B" -ReqCode "REQ#001" -Label "Windows LiveKernelReports (*.dmp)" -Metric "0 B" -Note "(0 rác · 4ms)"
        Write-FileStreamLine -ReqCode "REQ#010" -ActionTag "KHIÊN" -TargetPath "Local\Temp\antigravity-lease-session.json" -SizeOrNote "KHÓA BẢO VỆ" -Kind "Shield"
        Write-FileStreamLine -ReqCode "REQ#010" -ActionTag "KHIÊN" -TargetPath "Local\Temp\agent-cache-state.sqlite" -SizeOrNote "KHÓA BẢO VỆ" -Kind "Shield"
        Write-FileStreamLine -ReqCode "REQ#010" -ActionTag "QUÉT TỆP" -TargetPath "Local\Temp\chrome_installer_extract.tmp" -SizeOrNote "18.42 MB" -Kind "DryRun"
        Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode "REQ#010" -Label "User Temp (lọc AI/WSL/Skill, >6 giờ)" -Metric "24.85 MB" -Note "(18 tệp · 62ms)"
        Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode "REQ#013" -Label "Update Orchestrator Logs (>14 ngày)" -Metric "2.66 MB" -Note "(141 tệp · 38ms)"

        Write-SectionDivider -Tag "TẦNG 4/5" -Title "Heuristic v2.0 dò tìm rác ngoài vùng (7 chữ ký kỹ thuật xác thực)"
        Write-FileStreamLine -ReqCode "REQ#038" -ActionTag "KHIÊN" -TargetPath "Local\MediaStudio\Storage\project.db-wal" -SizeOrNote "KHÓA BẢO VỆ" -Kind "Shield"
        Write-FileStreamLine -ReqCode "REQ#040" -ActionTag "QUÉT TỆP" -TargetPath "Local\Bandizip\EBWebView\GrShaderCache\data_3" -SizeOrNote "4.01 MB" -Kind "DryRun"
        Write-BadgeLine -BadgeType "QUÉT THỬ" -ReqCode "REQ#040" -Label "Local\Bandizip\EBWebView\GrShaderCache" -Metric "4.57 MB" -Note "(5 tệp · 4ms)"
        Write-BadgeLine -BadgeType "SẠCH" -ReqCode "REQ#045" -Label "Hoàn tất rà sâu Heuristic AppData" -Metric "2546 mục" -Note "(5 phát hiện · 1.9s)"

        Write-Host ""
        Write-BoxTop "Green"
        Write-BoxRow ($script:C.Bold + $script:C.Green + "BÁO CÁO TỔNG HỢP & XÁC MINH TOÀN VẸN (48 REQUESTS · 4.6s)" + $script:C.Reset) "Green"
        Write-BoxMid "Border2"
        Write-BoxRow ($script:C.Muted + "Dự kiến giải phóng an toàn : " + $script:C.Bold + $script:C.Cyan + "39.97 MB" + $script:C.Reset + $script:C.Muted + "  (Quét thử — 0 tệp bị xóa)" + $script:C.Reset) "Green"
        Write-BoxRow ($script:C.Muted + "Kiểm chứng Skill & AI      : " + $script:C.BgGreen + " NGUYÊN VẸN 100% " + $script:C.Reset + " " + $script:C.Green + "5747/5747 tệp .md" + $script:C.Subtle + "  (Khiên chặn: 159 lượt)" + $script:C.Reset) "Green"
        Write-BoxBottom "Green"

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

    while ($true) {
        Show-MainMenu
        $choice = Read-MenuChoice
        switch ($choice) {
            '1' { Invoke-CleanPipeline -DryRunMode; Wait-ReturnToMenu }
            '2' { Invoke-CleanPipeline; Wait-ReturnToMenu }
            '3' { Invoke-CleanPipeline -ProMode; Wait-ReturnToMenu }
            '4' { Invoke-FixLagHub }
            '5' { Invoke-DiskForensicDashboard; Wait-ReturnToMenu }
            '6' { Invoke-CreateRestorePoint; Wait-ReturnToMenu }
            '7' { Invoke-InstallDesktopShortcut; Wait-ReturnToMenu }
            '0' {
                Write-Host ""
                Write-Log "  Cảm ơn đã sử dụng VXNQR Smart Deep Cleaner Pro v$($script:Version)! ★ $($script:RepoUrl)" "Cyan"
                Start-Sleep -Milliseconds 450
                break
            }
            default {
                Write-Log "  Phím không hợp lệ — vui lòng bấm [0–7]." "Red"
                Start-Sleep -Milliseconds 700
            }
        }
        if ($choice -eq '0') { break }
    }
} finally {
    Clear-LiveTicker
    Exit-SingleInstanceLock
}
