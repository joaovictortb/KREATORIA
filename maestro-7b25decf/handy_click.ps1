Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$h = [IntPtr]1377382
$root = [System.Windows.Automation.AutomationElement]::FromHandle($h)
$w = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$targets = New-Object System.Collections.Generic.List[object]
function Walk($el, $depth) {
  if ($depth -gt 16) { return }
  try {
    $ct = $el.Current.ControlType.ProgrammaticName
    $nm = $el.Current.Name
    if ($ct -eq 'ControlType.Button' -and $nm -ne "") { $targets.Add($el) }
  } catch {}
  try { $c = $w.GetFirstChild($el); while ($c -ne $null) { Walk $c ($depth+1); $c = $w.GetNextSibling($c) } } catch {}
}
Walk $root 0
Write-Output "BUTTONS:"
foreach ($b in $targets) { Write-Output ("  - " + $b.Current.Name) }
$want = $args[0]
if ($want -and $want -ne "") {
  $found = $null
  foreach ($b in $targets) { if ($b.Current.Name -like ("*" + $want + "*")) { $found = $b; break } }
  if ($found -eq $null) { Write-Output "NOT_FOUND: $want" }
  else {
    $p = $null
    if ($found.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$p)) {
      $p.Invoke()
      Write-Output ("INVOKED: " + $found.Current.Name)
    } else { Write-Output ("NO_INVOKE: " + $found.Current.Name) }
  }
}
