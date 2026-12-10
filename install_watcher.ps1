param(
    [string]$DriveRoot = 'G:\マイドライブ\AI Development Status',
    [string]$TaskName = 'AI Development Status Inbox Watcher'
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = (python -c 'import sys; print(sys.executable)').Trim()
$Pythonw = Join-Path (Split-Path -Parent $Python) 'pythonw.exe'
if (-not (Test-Path -LiteralPath $Pythonw)) {
    $Pythonw = $Python
}
$Watcher = Join-Path $ProjectRoot 'inbox_watcher.py'
if (-not (Test-Path -LiteralPath $Watcher)) {
    throw "Watcher not found: $Watcher"
}

$Arguments = "`"$Watcher`" --drive-root `"$DriveRoot`""
$Action = New-ScheduledTaskAction `
    -Execute $Pythonw `
    -Argument $Arguments `
    -WorkingDirectory $ProjectRoot
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$Settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 1) `
    -ExecutionTimeLimit ([TimeSpan]::Zero)
$Principal = New-ScheduledTaskPrincipal `
    -UserId "$env:USERDOMAIN\$env:USERNAME" `
    -LogonType Interactive `
    -RunLevel Limited

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Settings $Settings `
    -Principal $Principal `
    -Description 'Safe non-AI Google Drive inbox watcher for AI Development Status.' `
    -Force | Out-Null

Start-ScheduledTask -TaskName $TaskName
$Task = Get-ScheduledTask -TaskName $TaskName
$Info = Get-ScheduledTaskInfo -TaskName $TaskName
[pscustomobject]@{
    TaskName = $Task.TaskName
    State = $Task.State
    LastRunTime = $Info.LastRunTime
    LastTaskResult = $Info.LastTaskResult
    Executable = $Pythonw
    DriveRoot = $DriveRoot
} | ConvertTo-Json
