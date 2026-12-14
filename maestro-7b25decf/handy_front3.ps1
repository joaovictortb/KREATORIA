Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W4 {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, IntPtr pid);
  [DllImport("user32.dll")] public static extern bool AttachThreadInput(uint a, uint b, bool f);
  [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, IntPtr extra);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
}
"@
$h = [IntPtr]1377382
Write-Output ("visible=" + [W4]::IsWindowVisible($h))
[void][W4]::ShowWindow($h, 9)
[void][W4]::ShowWindow($h, 5)
Start-Sleep -Milliseconds 400

# monitor layout
Add-Type -AssemblyName System.Windows.Forms
foreach ($s in [System.Windows.Forms.Screen]::AllScreens) {
  Write-Output ("SCREEN " + $s.DeviceName + " primary=" + $s.Primary + " bounds=" + $s.Bounds.ToString())
}

$ok = $false
for ($i=0; $i -lt 6; $i++) {
  [W4]::keybd_event(0x12, 0, 0, [IntPtr]::Zero)
  Start-Sleep -Milliseconds 40
  [W4]::keybd_event(0x12, 0, 2, [IntPtr]::Zero)
  $hFore = [W4]::GetForegroundWindow()
  $tidFore = [W4]::GetWindowThreadProcessId($hFore, [IntPtr]::Zero)
  $tidTgt = [W4]::GetWindowThreadProcessId($h, [IntPtr]::Zero)
  [void][W4]::AttachThreadInput($tidFore, $tidTgt, $true)
  [void][W4]::BringWindowToTop($h)
  [void][W4]::SetForegroundWindow($h)
  [void][W4]::AttachThreadInput($tidFore, $tidTgt, $false)
  Start-Sleep -Milliseconds 500
  if ([W4]::GetForegroundWindow() -eq $h) { $ok = $true; break }
}
$r = New-Object W4+RECT
[void][W4]::GetWindowRect($h, [ref]$r)
Write-Output ("FOCUS_OK=" + $ok + " RECT " + $r.Left + "," + $r.Top + " " + ($r.Right-$r.Left) + "x" + ($r.Bottom-$r.Top))
$fg = [W4]::GetForegroundWindow()
$p = 0
Write-Output ("FOREGROUND=" + $fg + " handy=" + $h)
