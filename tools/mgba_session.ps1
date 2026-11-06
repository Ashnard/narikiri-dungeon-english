# mgba_session.ps1: start mGBA silently, load the Lua debugger, and get the windows out of the way.
#
# Scripting is a GUI feature in mGBA - there is no --script flag - so the only way to start the bridge is to drive the
# Scripting window. That is fine, but it must not land in front of the user and it must not make noise. This script:
#   1. launches mGBA with audio muted and the FPS overlay off (-C mute=1 -C volume=0 -C showFps=0),
#   2. opens Tools > Scripting if it is not already open,
#   3. types `dofile("...")` into the Scripting prompt line (the prompt executes Lua directly; the editor pane is
#      read-only through UI Automation, the prompt line is not),
#   4. clicks Run, waits for the script to log that it connected,
#   5. hides the Scripting window and minimises/hides the game window and removes it from the taskbar.
#
# The Lua side connects OUT to the Python listener, so Python must already be listening on the port before this runs.
#
#   powershell -ExecutionPolicy Bypass -File tools/mgba_session.ps1 -Port 45454 [-Rom path]

param(
    [int]$Port = 45454,
    [string]$Rom = "",
    [string]$Lua = "",
    [switch]$KeepVisible
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not $Rom) { $Rom = Join-Path $root "build\topnd_en.gbc" }
if (-not $Lua) { $Lua = Join-Path $root "tools\hooks\vwfdbg.lua" }
if (-not (Test-Path $Rom)) { throw "rom not found: $Rom" }
if (-not (Test-Path $Lua)) { throw "lua not found: $Lua" }

Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Windows.Forms
Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices;
public class Win {
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr h, int idx);
  [DllImport("user32.dll")] public static extern int SetWindowLong(IntPtr h, int idx, int val);
  public const int SW_HIDE = 0;
  public const int SW_MINIMIZE = 6;
}
"@

$exe = Join-Path (Split-Path -Parent $root) "mGBA-0.10.5-win32\mGBA.exe"
if (-not (Test-Path $exe)) {
    $exe = "C:\Program Files\mGBA\mGBA.exe"
}
Write-Host "launching $exe"
$proc = Start-Process -FilePath $exe -ArgumentList @(
    "`"$Rom`"", "-C", "mute=1", "-C", "volume=0", "-C", "showFps=0", "-C", "muteOnFocusLost=1"
) -PassThru
Start-Sleep -Seconds 8

function Get-ScriptingWindow {
    $rootEl = [System.Windows.Automation.AutomationElement]::RootElement
    $cond = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ClassNameProperty, 'QGBA::ScriptingView')
    return $rootEl.FindFirst([System.Windows.Automation.TreeScope]::Children, $cond)
}

$scriptWin = Get-ScriptingWindow
if (-not $scriptWin) {
    # Open Tools > Scripting through UI Automation.
    $rootEl = [System.Windows.Automation.AutomationElement]::RootElement
    $cond = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ProcessIdProperty, [int]$proc.Id)
    $win = $rootEl.FindFirst([System.Windows.Automation.TreeScope]::Children, $cond)
    $menuCond = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
        [System.Windows.Automation.ControlType]::MenuItem)
    $tools = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants, $menuCond) |
        Where-Object { $_.Current.Name -eq 'Tools' } | Select-Object -First 1
    $tools.GetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern).Expand()
    Start-Sleep -Milliseconds 900
    $item = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants, $menuCond) |
        Where-Object { $_.Current.Name -like 'Scripting*' } | Select-Object -First 1
    $item.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
    Start-Sleep -Seconds 2
    $scriptWin = Get-ScriptingWindow
}
if (-not $scriptWin) { throw "could not open the Scripting window" }

$luaPath = ($Lua -replace '\\', '/')
$cmd = 'dofile("' + $luaPath + '")'
$lineEdit = $scriptWin.FindAll(
    [System.Windows.Automation.TreeScope]::Descendants,
    (New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ClassNameProperty, 'QLineEdit')))[0]
$lineEdit.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($cmd)
Start-Sleep -Milliseconds 400
$run = $scriptWin.FindAll(
    [System.Windows.Automation.TreeScope]::Descendants,
    (New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::NameProperty, 'Run')))[0]
$run.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
Start-Sleep -Seconds 3

$log = $scriptWin.FindAll(
    [System.Windows.Automation.TreeScope]::Descendants,
    (New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ClassNameProperty, 'QGBA::LogWidget')))[0]
$text = $log.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).Current.Value
if ($text -notmatch 'vwfdbg:') {
    Write-Host "--- scripting log ---"
    Write-Host $text
    throw "the script did not report in; see the log above"
}

if (-not $KeepVisible) {
    $game = Get-Process -Id $proc.Id
    foreach ($h in @($game.MainWindowHandle, $scriptWin.Current.NativeWindowHandle)) {
        if ($h -and $h -ne 0) {
            # SW_HIDE, and drop the taskbar button so it cannot steal the foreground
            [Win]::ShowWindow([IntPtr]$h, [Win]::SW_HIDE) | Out-Null
        }
    }
    Write-Host "windows hidden"
}

Write-Host "READY pid=$($proc.Id)"
