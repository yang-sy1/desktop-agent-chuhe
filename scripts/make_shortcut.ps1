$desktop = [Environment]::GetFolderPath('Desktop')
$lnkPath = Join-Path $desktop 'Desktop Agent.lnk'
$exe = 'C:\Users\86188\Desktop\desktop-agent-v2\dist\DesktopAgent\DesktopAgent.exe'

$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut($lnkPath)
$Shortcut.TargetPath = $exe
$Shortcut.WorkingDirectory = Split-Path $exe
$Shortcut.IconLocation = $exe + ',0'
$Shortcut.WindowStyle = 1
$Shortcut.Description = 'Desktop Agent - your own Cursor'
$Shortcut.Save()

Write-Output ("created: " + $lnkPath + " -> " + $exe)
