<#
.SYNOPSIS
    Uninstalls Network NOC Platform Windows Service

.DESCRIPTION
    Removes the scheduled task created by install_service.ps1

.PARAMETER ServiceName
    Name of the service/task to uninstall

.EXAMPLE
    .\uninstall_service.ps1 -ServiceName "NetworkNOC"

.NOTES
    Run as Administrator
#>

param(
    [string]$ServiceName = "NetworkNOC"
)

# Require Administrator
if (-NOT ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Error "This script must be run as Administrator"
    exit 1
}

Write-Host "Uninstalling Network NOC Platform Service..."

$Task = Get-ScheduledTask -TaskName $ServiceName -ErrorAction SilentlyContinue
if (-not $Task) {
    Write-Warning "Service '$ServiceName' not found"
    exit 0
}

Unregister-ScheduledTask -TaskName $ServiceName -Confirm:$false
Write-Host "Service '$ServiceName' uninstalled successfully!" -ForegroundColor Green
