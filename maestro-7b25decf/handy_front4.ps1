Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W5 {
  [DllImport("user32.dll")] public static extern void SwitchToThisWindow(IntPtr h, bool alt);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
}
"@
$h = [IntPtr]1377382
[W5]::SwitchToThisWindow($h, $true)
Start-Sleep -Milliseconds 600
$fg1 = [W5]::GetForegroundWindow()
Write-Output ("after SwitchToThisWindow: fg=" + $fg1 + " ok=" + ($fg1 -eq $h))
if ($fg1 -ne $h) {
  try {
    Add-Type -AssemblyName Microsoft.VisualBasic
    [Microsoft.VisualBasic.Interaction]::AppActivate(19548) | Out-Null
    Start-Sleep -Milliseconds 600
    $fg2 = [W5]::GetForegroundWindow()
    Write-Output ("after AppActivate: fg=" + $fg2 + " ok=" + ($fg2 -eq $h))
  } catch { Write-Output ("AppActivate failed: " + $_.Exception.Message) }
}
