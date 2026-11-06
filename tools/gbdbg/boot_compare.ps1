# boot_compare.ps1
#
# Run real mGBA from boot for a fixed wall-clock time and screenshot, so the same point can be compared against the
# libmgba runner's frame-by-frame output. If the two diverge, the runner is emulating differently (timing or model), not
# merely mishandling input.

param(
  [string]$Rom = "C:\path\to\repo\build\topnd_en.gbc",
  [string]$Out = "C:\path\to\repo\work\mgba_test",
  [int]$Seconds = 5
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W32b {
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$exe = 'C:\path\to\workspace\mGBA-0.10.5-win32\mGBA.exe'
$proc = Start-Process -FilePath $exe -ArgumentList @('-C','mute=1','-C','volume=0','-C','showFps=0',$Rom) -PassThru
Start-Sleep -Seconds $Seconds
$proc.Refresh()
$h = $proc.MainWindowHandle
if ($h -eq [IntPtr]::Zero) { Write-Host 'no window'; $proc.Kill(); exit 1 }
$r = New-Object W32b+RECT
[W32b]::GetClientRect($h, [ref]$r) | Out-Null
$bmp = New-Object System.Drawing.Bitmap(($r.Right - $r.Left), ($r.Bottom - $r.Top))
$g = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $g.GetHdc()
[W32b]::PrintWindow($h, $hdc, 2) | Out-Null
$g.ReleaseHdc($hdc)
$bmp.Save((Join-Path $Out ("boot_" + $Seconds + "s.png")), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
$proc.Kill()
Write-Host "saved boot after $Seconds s"
