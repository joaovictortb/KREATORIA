Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W2 {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT r);
  [DllImport("kernel32.dll")] public static extern uint GetCurrentThreadId();
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

$h = [IntPtr]1377382
Write-Output ("isIconic=" + [W2]::IsIconic($h))
[void][W2]::ShowWindow($h, 9)   # SW_RESTORE
Start-Sleep -Milliseconds 400
[void][W2]::BringWindowToTop($h)
$fg = [W2]::GetForegroundWindow()
$fgPid = 0; [void][W2]::GetWindowThreadProcessId($fg, [ref]$fgPid)
$curTid = [W2]::GetCurrentThreadId()
$fgTid = [W2]::GetWindowThreadProcessId($fg, [ref]$fgPid)
[void][W2]::AttachThreadInput($curTid, $fgTid, $true)
$ok = [W2]::SetForegroundWindow($h)
[void][W2]::AttachThreadInput($curTid, $fgTid, $false)
Write-Output ("SetForeground=" + $ok)
Start-Sleep -Milliseconds 900

$r = New-Object W2+RECT
[void][W2]::GetWindowRect($h, [ref]$r)
Write-Output ("RECT " + $r.Left + "," + $r.Top + " " + ($r.Right-$r.Left) + "x" + ($r.Bottom-$r.Top))

$fg2 = [W2]::GetForegroundWindow()
$p2 = 0; [void][W2]::GetWindowThreadProcessId($fg2, [ref]$p2)
Write-Output ("FOREGROUND pid=" + $p2 + " name=" + (Get-Process -Id $p2 -ErrorAction SilentlyContinue).ProcessName + " handle=" + $fg2)

Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::FromHandle($h)
if (-not $root) { Write-Output "UIA_ROOT_NULL"; exit }
Write-Output ("UIA root name='" + $root.Current.Name + "' class='" + $root.Current.ClassName + "'")

$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
function Dump($el, $depth) {
  if ($depth -gt 16) { return }
  $pad = ("  " * $depth)
  try {
    $c = $el.Current
    $aid = ""
    try { $aid = $c.AutomationId } catch {}
    Write-Output ($pad + "- " + $c.ControlType.ProgrammaticName.Replace("ControlType.","") + " | '" + $c.Name + "' | id='" + $aid + "' | cls='" + $c.ClassName + "' | en=" + $c.IsEnabled)
  } catch { Write-Output ($pad + "- <err>"); return }
  $child = $walker.GetFirstChild($el)
  $n = 0
  while ($child -and $n -lt 250) {
    Dump $child ($depth + 1)
    $child = $walker.GetNextSibling($child)
    $n++
  }
}
Dump $root 0
