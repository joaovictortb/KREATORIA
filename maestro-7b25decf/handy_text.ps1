Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$h = [IntPtr]1377382
$root = [System.Windows.Automation.AutomationElement]::FromHandle($h)
if ($root -eq $null) { Write-Output "NO_WINDOW"; exit }
$w = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$lines = New-Object System.Collections.Generic.List[string]
function Walk($el, $depth) {
  if ($depth -gt 16) { return }
  try {
    $ct = $el.Current.ControlType.ProgrammaticName -replace 'ControlType\.',''
    $nm = $el.Current.Name
    if ($nm -ne "" -and ($ct -in @("Button","Edit","ComboBox","RadioButton","Text","CheckBox","ListItem","Hyperlink","Image","Slider","TabItem","MenuItem","Document"))) {
      $lines.Add("$ct|$nm")
    }
  } catch {}
  try {
    $c = $w.GetFirstChild($el)
    while ($c -ne $null) { Walk $c ($depth+1); $c = $w.GetNextSibling($c) }
  } catch {}
}
Walk $root 0
$lines -join "`n"
