# record_session.ps1
#
# Record a live session: the user plays in real mGBA while this captures the game window once a second.
#
# Why this and not the library runner: the libmgba build does not reproduce movement that the real frontend shows on the
# same savestate, so gameplay-dependent diagnosis has to happen in the real emulator. PrintWindow is used rather than
# CopyFromScreen because the latter grabs whatever window happens to be on top.
#
# The window is muted and closed automatically when the recording ends.

param(
  [string]$State = "C:\path\to\repo\build\topnd_en.ss1",
  [string]$Rom   = "C:\path\to\repo\build\topnd_en.gbc",
  [string]$Out   = "C:\path\to\repo\work\session1",
  [int]$Seconds  = 60,
  [int]$Interval = 1
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W32r {
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

New-Item -ItemType Directory -Force -Path $Out | Out-Null
Get-ChildItem -Path $Out -Filter 'cap_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force

$exe = 'C:\path\to\workspace\mGBA-0.10.5-win32\mGBA.exe'
$args = @('-t', $State, '-C', 'mute=1', '-C', 'volume=0', '-C', 'showFps=0', $Rom)
$proc = Start-Process -FilePath $exe -ArgumentList $args -PassThru
Start-Sleep -Seconds 5
$proc.Refresh()
$h = $proc.MainWindowHandle
if ($h -eq [IntPtr]::Zero) { Write-Host 'no window'; $proc.Kill(); exit 1 }
[W32r]::ShowWindow($h, 5) | Out-Null
[W32r]::SetForegroundWindow($h) | Out-Null

function Shot([string]$path) {
  $r = New-Object W32r+RECT
  [W32r]::GetClientRect($h, [ref]$r) | Out-Null
  $w = $r.Right - $r.Left; $ht = $r.Bottom - $r.Top
  if ($w -le 0 -or $ht -le 0) { return }
  $bmp = New-Object System.Drawing.Bitmap($w, $ht)
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $hdc = $g.GetHdc()
  [W32r]::PrintWindow($h, $hdc, 2) | Out-Null
  $g.ReleaseHdc($hdc)
  $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
}

Write-Host "RECORDING for $Seconds s - play now (window is muted)"
$steps = [int]($Seconds / $Interval)
for ($i = 0; $i -lt $steps; $i++) {
  Shot (Join-Path $Out ("cap_{0:D3}.png" -f $i))
  Write-Host ("captured {0}/{1}" -f ($i + 1), $steps)
  Start-Sleep -Seconds $Interval
}
$proc.Kill()
Write-Host "done; $steps frames in $Out"
