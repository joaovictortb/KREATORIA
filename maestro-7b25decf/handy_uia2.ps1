Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W6 {
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
}
"@
$h = [IntPtr]1377382
[void][W6]::ShowWindow($h, 9)
# raise without taking focus: HWND_TOPMOST(-1) then NOTOPMOST(-2), no size/move/activate
[void][W6]::SetWindowPos($h, [IntPtr](-1), 0,0,0,0, 0x0001 -bor 0x0002 -bor 0x0010)
Start-Sleep -Milliseconds 300
[void][W6]::SetWindowPos($h, [IntPtr](-2), 0,0,0,0, 0x0001 -bor 0x0002 -bor 0x0010)

$root = [System.Windows.Automation.AutomationElement]::FromHandle($h)
$out = New-Object System.Collections.Generic.List[string]
function Walk($el, $depth) {
  if ($depth -gt 14) { return }
  try {
    $ct = $el.Current.ControlType.ProgrammaticName -replace 'ControlType\.',''
    $nm = $el.Current.Name
    $id = $el.Current.AutomationId
    $cls = $el.Current.ClassName
    $off = $el.Current.IsOffscreen
    $pats = ""
    try {
      $supported = $el.GetSupportedPatterns() | ForEach-Object { $_.ProgrammaticName -replace 'PatternIdentifiers\.','' -replace 'Pattern$','' }
      $pats = ($supported -join ",")
    } catch {}
    if ($nm -ne "" -or $ct -in @("Button","Edit","ComboBox","RadioButton","Text","CheckBox","ListItem","Hyperlink","Slider")) {
      $out.Add(("  " * $depth) + "$ct | '$nm' | id='$id' | cls='$cls' | off=$off | pats=$pats")
    }
  } catch {}
  try {
    $w = [System.Windows.Automation.TreeWalker]::ControlViewWalker
    $c = $w.GetFirstChild($el)
    while ($c -ne $null) {
      Walk $c ($depth + 1)
      $c = $w.GetNextSibling($c)
    }
  } catch {}
}
Walk $root 0
$out | Set-Content -Encoding UTF8 "uia_dump.txt"
Write-Output ("lines=" + $out.Count)
