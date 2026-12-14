$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    throw "Create the project virtual environment first: $Python"
}
$Action = New-ScheduledTaskAction -Execute $Python -Argument "manage.py send_reminders --days 30,7,1,0" -WorkingDirectory $ProjectRoot
$Trigger = New-ScheduledTaskTrigger -Daily -At 9:00AM
$Principal = New-ScheduledTaskPrincipal -UserId ([System.Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType InteractiveToken -RunLevel Limited
Register-ScheduledTask -TaskName "Insurance Management Reminders" -Action $Action -Trigger $Trigger -Principal $Principal -Description "Send policy premium and renewal reminders from the Insurance Management System." -Force | Out-Null
Write-Host "Daily reminders scheduled for 9:00 AM while you are signed in."
