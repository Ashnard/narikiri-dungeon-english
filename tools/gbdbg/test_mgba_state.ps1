# test_mgba_state.ps1
#
# Ground-truth check: does mGBA's own frontend let the player move from a savestate?
#
# libmgba showed the JOYP register reflecting a held key while the player never moved, so either the state is locked or
# the harness differs from the real frontend. This runs the real frontend for a few seconds and captures the GAME WINDOW
# ITSELF with PrintWindow - CopyFromScreen captures whatever happens to be on top, which grabbed an unrelated window on
# the first attempt.

param(
  [string]$State = "C:\path\to\repo\build\topnd_en.ss1",
  [string]$Rom   = "C:\path\to\repo\build\topnd_en.gbc",
  [string]$Out   = "C:\path\to\repo\work\mgba_test",
  [int]$Vk       = 0x25,
  [string]$Tag   = "left"
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W32 {
  [DllImport("user32.dll")] public static extern void keybd_event(byte bVk, byte bScan, uint dwFlags, UIntPtr extra);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr wp, IntPtr lp);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

New-Item -ItemType Directory -Force -Path $Out | Out-Null
$exe = 'C:\path\to\workspace\mGBA-0.10.5-win32\mGBA.exe'
$args = @('-t', $State, '-C', 'mute=1', '-C', 'volume=0', '-C', 'showFps=0', $Rom)
$proc = Start-Process -FilePath $exe -ArgumentList $args -PassThru
Start-Sleep -Seconds 6
$proc.Refresh()
$h = $proc.MainWindowHandle
if ($h -eq [IntPtr]::Zero) { Write-Host 'no window'; $proc.Kill(); exit 1 }
[W32]::ShowWindow($h, 5) | Out-Null
[W32]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 800

function Shot([string]$path) {
  $r = New-Object W32+RECT
  [W32]::GetClientRect($h, [ref]$r) | Out-Null
  $w = $r.Right - $r.Left; $ht = $r.Bottom - $r.Top
  if ($w -le 0 -or $ht -le 0) { Write-Host "bad rect"; return }
  $bmp = New-Object System.Drawing.Bitmap($w, $ht)
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $hdc = $g.GetHdc()
  [W32]::PrintWindow($h, $hdc, 2) | Out-Null   # PW_RENDERFULLCONTENT
  $g.ReleaseHdc($hdc)
  $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
  Write-Host "shot $path ${w}x${ht}"
}

Shot (Join-Path $Out ($Tag + '_before.png'))
# keybd_event needs the window focused; posting the messages straight to the handle works even when it is not, which is
# what the previous run needed (both its captures were identical, so the key had not arrived at all).
$WM_KEYDOWN = 0x100; $WM_KEYUP = 0x101
for ($i = 0; $i -lt 60; $i++) {
  [W32]::PostMessage($h, $WM_KEYDOWN, [IntPtr]$Vk, [IntPtr]::Zero) | Out-Null
  Start-Sleep -Milliseconds 50
  if ($i -eq 20) { Shot (Join-Path $Out ($Tag + '_during1.png')) }
  if ($i -eq 40) { Shot (Join-Path $Out ($Tag + '_during2.png')) }
}
[W32]::PostMessage($h, $WM_KEYUP, [IntPtr]$Vk, [IntPtr]::Zero) | Out-Null
Start-Sleep -Milliseconds 500
Shot (Join-Path $Out ($Tag + '_after.png'))
Start-Sleep -Milliseconds 600
Shot (Join-Path $Out ($Tag + '_after2.png'))
$proc.Kill()
Write-Host 'closed'
