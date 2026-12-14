Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W3 {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, IntPtr pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, IntPtr extra);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
$h = [IntPtr]1377382
[void][W3]::ShowWindow($h, 9)
Start-Sleep -Milliseconds 300

# alt key trick to unlock foreground
[W3]::keybd_event(0x12, 0, 0, [IntPtr]::Zero)
Start-Sleep -Milliseconds 60
[W3]::keybd_event(0x12, 0, 2, [IntPtr]::Zero)

$hFore = [W3]::GetForegroundWindow()
$tidFore = [W3]::GetWindowThreadProcessId($hFore, [IntPtr]::Zero)
$tidTgt = [W3]::GetWindowThreadProcessId($h, [IntPtr]::Zero)
Write-Output ("tidFore=" + $tidFore + " tidTarget=" + $tidTgt)
[void][W3]::AttachThreadInput($tidFore, $tidTgt, $true)
[void][W3]::BringWindowToTop($h)
$ok = [W3]::SetForegroundWindow($h)
[void][W3]::AttachThreadInput($tidFore, $tidTgt, $false)
Write-Output ("SetForeground=" + $ok)
Start-Sleep -Milliseconds 700

# also make sure it is not behind: topmost then normal
[void][W3]::SetWindowPos($h, [IntPtr](-1), 0,0,0,0, 0x0001 -bor 0x0002 -bor 0x0010)
Start-Sleep -Milliseconds 250
[void][W3]::SetWindowPos($h, [IntPtr](-2), 0,0,0,0, 0x0001 -bor 0x0002 -bor 0x0010)
Start-Sleep -Milliseconds 300

$fg2 = [W3]::GetForegroundWindow()
$p2 = [W3]::GetWindowThreadProcessId($fg2, [IntPtr]::Zero)
$r = New-Object W3+RECT
[void][W3]::GetWindowRect($h, [ref]$r)
Write-Output ("FOREGROUND handle=" + $fg2 + " (handy=" + $h + ")")
Write-Output ("RECT " + $r.Left + "," + $r.Top + " " + ($r.Right-$r.Left) + "x" + ($r.Bottom-$r.Top))

$target = [System.Windows.Automation.AutomationElement]::FromHandle($h)
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$target = [System.Windows.Automation.AutomationElement]::FromHandle($h)
$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
function Dump($el, $depth) {
  if ($depth -gt 16) { return }
  $pad = ("  " * $depth)
  try { $c = $el.Current
    Write-Output ($pad + "- " + $c.ControlType.ProgrammaticName.Replace("ControlType.","") + " | '" + $c.Name + "' | cls='" + $c.ClassName + "' | en=" + $c.IsEnabled)
  } catch { return }
  $child = $walker.GetFirstChild($el); $n = 0
  while ($child -and $n -lt 250) { Dump $child ($depth+1); $child = $walker.GetNextSibling($child); $n++ }
}
Dump $target 0
