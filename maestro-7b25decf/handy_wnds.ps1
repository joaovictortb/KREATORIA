Add-Type @"
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class EnumW {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
  public static List<string> Find(uint targetPid) {
    List<string> res = new List<string>();
    EnumWindows(delegate(IntPtr h, IntPtr l) {
      uint pid; GetWindowThreadProcessId(h, out pid);
      if (pid == targetPid) {
        StringBuilder sb = new StringBuilder(512); GetWindowText(h, sb, 512);
        StringBuilder cn = new StringBuilder(512); GetClassName(h, cn, 512);
        RECT r; GetWindowRect(h, out r);
        res.Add(h.ToInt64() + "|vis=" + IsWindowVisible(h) + "|" + (r.Right-r.Left) + "x" + (r.Bottom-r.Top) + "@" + r.Left + "," + r.Top + "|cls=" + cn + "|title=" + sb);
      }
      return true;
    }, IntPtr.Zero);
    return res;
  }
}
"@
[EnumW]::Find(19548) | ForEach-Object { Write-Output $_ }
