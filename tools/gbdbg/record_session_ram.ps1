# record_session_ram.ps1
#
# Record a live session with BOTH screenshots and RAM.
#
# The libmgba runner cannot reproduce gameplay (verified: real mGBA walks from the same savestate, the library build does
# not), so diagnosis has to happen in the real frontend. Screenshots alone show the symptom but not the cause, so this also
# triggers mGBA's own quick-save (Shift+F1..F9, cycling), which writes .ssN files that carry full WRAM. Those are then
# readable by tools/gbdbg/extract_state.py + diff_wram.py.
#
# The window is muted and closed when the recording ends.

param(
  [string]$State = "C:\path\to\repo\build\topnd_en.ss1",
  [string]$Rom   = "C:\path\to\repo\build\topnd_en.gbc",
  [string]$Out   = "C:\path\to\repo\work\session2",
  [int]$Seconds  = 60,
  [int]$SaveEvery = 2,
  [switch]$NoState
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W32s {
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

New-Item -ItemType Directory -Force -Path $Out | Out-Null
Get-ChildItem -Path $Out -Filter 'cap_*.png' -ErrorAction SilentlyContinue | Remove-Item -Force

$exe = 'C:\path\to\workspace\mGBA-0.10.5-win32\mGBA.exe'
# An empty -State means "boot from the cartridge", which is what a vanilla run needs: the English savestate cannot be
# loaded into the Japan dump.
$args = @()
if (-not $NoState) { $args += @('-t', $State) }
$args += @('-C', 'mute=1', '-C', 'volume=0', '-C', 'showFps=0', $Rom)
$proc = Start-Process -FilePath $exe -ArgumentList $args -PassThru
Start-Sleep -Seconds 5
$proc.Refresh()
$h = $proc.MainWindowHandle
if ($h -eq [IntPtr]::Zero) { Write-Host 'no window'; $proc.Kill(); exit 1 }
[W32s]::ShowWindow($h, 5) | Out-Null
[W32s]::SetForegroundWindow($h) | Out-Null

function Shot([string]$path) {
  $r = New-Object W32s+RECT
  [W32s]::GetClientRect($h, [ref]$r) | Out-Null
  $w = $r.Right - $r.Left; $ht = $r.Bottom - $r.Top
  if ($w -le 0 -or $ht -le 0) { return }
  $bmp = New-Object System.Drawing.Bitmap($w, $ht)
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $hdc = $g.GetHdc()
  [W32s]::PrintWindow($h, $hdc, 2) | Out-Null
  $g.ReleaseHdc($hdc)
  $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
  $g.Dispose(); $bmp.Dispose()
}

function SaveSlot([int]$slot) {
  # Shift+F<slot> = mGBA quick-save to that slot (.ssN beside the ROM)
  $vk = 0x6F + $slot          # F1 = 0x70
  [W32s]::keybd_event(0x10, 0, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 60
  [W32s]::keybd_event([byte]$vk, 0, 0, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 60
  [W32s]::keybd_event([byte]$vk, 0, 2, [UIntPtr]::Zero)
  Start-Sleep -Milliseconds 60
  [W32s]::keybd_event(0x10, 0, 2, [UIntPtr]::Zero)
}

$log = Join-Path $Out 'log.txt'
Set-Content -Path $log -Value "second`tslot"
Write-Host "RECORDING ${Seconds}s with RAM snapshots - play now"
$slot = 1
for ($t = 0; $t -lt $Seconds; $t++) {
  Shot (Join-Path $Out ("cap_{0:D3}.png" -f $t))
  if ($t % $SaveEvery -eq 0) {
    SaveSlot $slot
    Add-Content -Path $log -Value ("{0}`t{1}" -f $t, $slot)
    Write-Host ("t={0}s  saved slot {1}  shot cap_{2:D3}.png" -f $t, $slot, $t)
    $slot = $slot + 1
    if ($slot -gt 9) { $slot = 1 }
  }
  Start-Sleep -Seconds 1
}
$proc.Kill()
Write-Host "done; states in $([IO.Path]::GetDirectoryName($Rom)) as topnd_en.ss1..ss9"
