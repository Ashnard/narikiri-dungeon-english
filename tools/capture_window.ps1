"""capture_window.ps1: screenshot a single window by title, even when it is not in front.

CopyFromScreen only sees what is on top, which grabbed the user's desktop instead of the emulator. PrintWindow asks the
window to render itself into a bitmap, so it works regardless of stacking - as long as the window is not minimised.

    pwsh -File tools/capture_window.ps1 -Match mGBA -Out work/shots/mgba.png
"""
param(
    [string]$Match = "mGBA",
    [string]$Out = "work/shots/window.png"
)

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Win32Cap {
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

$proc = Get-Process | Where-Object { $_.MainWindowTitle -like "*$Match*" } | Select-Object -First 1
if (-not $proc) { Write-Host "no window matching '$Match'"; exit 1 }
Write-Host "window: $($proc.MainWindowTitle) (pid $($proc.Id))"

$h = $proc.MainWindowHandle
[Win32Cap]::ShowWindow($h, 9) | Out-Null        # SW_RESTORE
[Win32Cap]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 700

$rect = New-Object Win32Cap+RECT
[Win32Cap]::GetWindowRect($h, [ref]$rect) | Out-Null
$w = $rect.Right - $rect.Left
$hh = $rect.Bottom - $rect.Top
if ($w -le 0 -or $hh -le 0) { Write-Host "bad window rect"; exit 1 }

$bmp = New-Object System.Drawing.Bitmap $w, $hh
$gfx = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $gfx.GetHdc()
$ok = [Win32Cap]::PrintWindow($h, $hdc, 2)     # PW_RENDERFULLCONTENT
$gfx.ReleaseHdc($hdc)
$gfx.Dispose()
$bmp.Save((Join-Path (Get-Location) $Out))
$bmp.Dispose()
Write-Host "captured ${w}x${hh} -> $Out (PrintWindow=$ok)"
