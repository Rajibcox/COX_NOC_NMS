<#
.SYNOPSIS
    Installs Network NOC Platform as a Windows Service using Task Scheduler

.DESCRIPTION
    Creates a scheduled task that runs the NOC platform at Windows startup
    and ensures it restarts on failure.

.PARAMETER ProjectPath
    Path to the NOC platform project directory

.PARAMETER PythonPath
    Path to Python executable (optional, auto-detected)

.EXAMPLE
    .\install_service.ps1 -ProjectPath "D:\NOC_Platform"

.NOTES
    Run as Administrator
#>

param(
    [Parameter(Mandatory=$true)]
    [string]$ProjectPath,
    
    [string]$PythonPath = "",
    
    [string]$ServiceName = "NetworkNOC",
    
    [string]$Description = "Network NOC Platform - Starts automatically at Windows startup"
)

# Require Administrator
if (-NOT ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Error "This script must be run as Administrator"
    exit 1
}

# Resolve project path
$ProjectPath = Resolve-Path $ProjectPath
if (-not (Test-Path $ProjectPath)) {
    Write-Error "Project path not found: $ProjectPath"
    exit 1
}

# Determine Python path
if (-not $PythonPath) {
    $PythonPath = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $PythonPath) {
        Write-Error "Python not found in PATH"
        exit 1
    }
}

Write-Host "Installing Network NOC Platform as Windows Service..."
Write-Host "Project Path: $ProjectPath"
Write-Host "Python Path: $PythonPath"
Write-Host "Service Name: $ServiceName"

# Check if start_noc.py exists
$StartScript = Join-Path $ProjectPath "scripts\start_noc.py"
if (-not (Test-Path $StartScript)) {
    Write-Error "start_noc.py not found at $StartScript"
    exit 1
}

# Create the scheduled task action
$Action = New-ScheduledTaskAction `
    -Execute $PythonPath `
    -Argument "-m uvicorn main:app --host 127.0.0.1 --port 8000" `
    -WorkingDirectory $ProjectPath

# Create trigger - at startup
$Trigger = New-ScheduledTaskTrigger -AtStartup

# Create settings
$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -RunOnlyIfNetworkAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Hours 24) `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 5)

# Register the task
try {
    Register-ScheduledTask `
        -TaskName $ServiceName `
        -Action $Action `
        -Trigger $Trigger `
        -Settings $Settings `
        -Description $Description `
        -Force
    
    Write-Host "Service installed successfully!" -ForegroundColor Green
    Write-Host ""
    Write-Host "To start the service now: Start-ScheduledTask -TaskName '$ServiceName'"
    Write-Host "To check status: Get-ScheduledTask -TaskName '$ServiceName'"
    Write-Host ""
    Write-Host "The service will start automatically at Windows startup."
} catch {
    Write-Error "Failed to install service: $_"
    exit 1
}
