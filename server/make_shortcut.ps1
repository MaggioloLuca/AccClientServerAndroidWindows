# Creates "ACC Dashboard Server.lnk" (with the app icon) next to this script.
# Pin it to the taskbar/Start or copy it to the Desktop. Run: powershell -File make_shortcut.ps1
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$sh = New-Object -ComObject WScript.Shell
$lnk = $sh.CreateShortcut((Join-Path $here "ACC Dashboard Server.lnk"))
$lnk.TargetPath = Join-Path $here "run_server.bat"
$lnk.WorkingDirectory = $here
$lnk.IconLocation = (Join-Path $here "icon.ico") + ",0"
$lnk.Description = "ACC Dashboard Server"
$lnk.Save()
Write-Output "Created: $($lnk.FullName)"
