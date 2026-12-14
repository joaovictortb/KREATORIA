$ErrorActionPreference = "Continue"
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class WinApi {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

$procs = Get-Process handy -ErrorAction SilentlyContinue
if (-not $procs) { Write-Output "NO_HANDY_PROCESS"; exit }
foreach ($p in $procs) {
  Write-Output ("PROC pid=" + $p.Id + " title='" + $p.MainWindowTitle + "' handle=" + $p.MainWindowHandle)
}

$target = $procs | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
if (-not $target) {
  # try enumerating all top-level windows of the process
  Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class Enum2 {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  public static List<string> Find(uint targetPid) {
    List<string> res = new List<string>();
    EnumWindows(delegate(IntPtr h, IntPtr l) {
      uint pid; GetWindowThreadProcessId(h, out pid);
      if (pid == targetPid) {
        StringBuilder sb = new StringBuilder(512); GetWindowText(h, sb, 512);
        res.Add(h.ToInt64() + "|" + IsWindowVisible(h) + "|" + sb.ToString());
      }
      return true;
    }, IntPtr.Zero);
    return res;
  }
}
"@
  Add-Type -AssemblyName System.Windows.Forms
  $myPid = $procs[0].Id
  [Enum2]::Find($myPid) | ForEach-Object { Write-Output ("WND " + $_) }
  exit
}

$h = $target.MainWindowHandle
Write-Output ("TARGET_HANDLE=" + $h)
if ([WinApi]::IsIconic($h)) { [void][WinApi]::ShowWindow($h, 9) } else { [void][WinApi]::ShowWindow($h, 5) }
[void][WinApi]::BringWindowToTop($h)
$ok = [WinApi]::SetForegroundWindow($h)
Write-Output ("SETFOREGROUND=" + $ok)
Start-Sleep -Milliseconds 800

# minimize other windows? no. Report foreground
$fg = [WinApi]::GetForegroundWindow()
$fgPid = 0
[void][WinApi]::GetWindowThreadProcessId($fg, [ref]$fgPid)
$fgName = (Get-Process -Id $fgPid -ErrorAction SilentlyContinue).ProcessName
Write-Output ("FOREGROUND handle=" + $fg + " pid=" + $fgPid + " name=" + $fgName)

$r = New-Object WinApi+RECT
[void][WinApi]::GetWindowRect($h, [ref]$r)
Write-Output ("RECT left=" + $r.Left + " top=" + $r.Top + " right=" + $r.Right + " bottom=" + $r.Bottom)

# Now dump UI Automation tree
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::FromHandle($h)
if (-not $root) { Write-Output "UIA_ROOT_NULL"; exit }
Write-Output ("UIA root name='" + $root.Current.Name + "' class='" + $root.Current.ClassName + "' type=" + $root.Current.ControlType.ProgrammaticName)

$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
function Dump($el, $depth) {
  if ($depth -gt 14) { return }
  $pad = ("  " * $depth)
  try {
    $c = $el.Current
    $aid = ""
    try { $aid = $c.AutomationId } catch {}
    Write-Output ($pad + "- " + $c.ControlType.ProgrammaticName.Replace("ControlType.","") + " | name='" + $c.Name + "' | id='" + $aid + "' | class='" + $c.ClassName + "' | enabled=" + $c.IsEnabled + " | offscreen=" + $c.IsOffscreen)
  } catch { Write-Output ($pad + "- <error>"); return }
  $child = $walker.GetFirstChild($el)
  $n = 0
  while ($child -and $n -lt 200) {
    Dump $child ($depth + 1)
    $child = $walker.GetNextSibling($child)
    $n++
  }
}
Dump $root 0
