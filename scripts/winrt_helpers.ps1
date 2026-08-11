# WinRT helpers for Mobile Hotspot API
. "$PSScriptRoot\_encoding.ps1"
[Windows.System.UserProfile.LockScreen, Windows.System.UserProfile, ContentType = WindowsRuntime] | Out-Null
Add-Type -AssemblyName System.Runtime.WindowsRuntime | Out-Null

$script:AsTaskGeneric = (
    [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object {
        $_.Name -eq 'AsTask' -and
        $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    }
)[0]

$script:AsTaskAction = (
    [System.WindowsRuntimeSystemExtensions].GetMethods() |
    Where-Object {
        $_.Name -eq 'AsTask' -and
        $_.GetParameters().Count -eq 1 -and
        -not $_.IsGenericMethod
    }
)[0]

function Await-WinRt {
    param(
        [Parameter(Mandatory = $true)]$WinRtTask,
        [Parameter(Mandatory = $true)][Type]$ResultType
    )
    $asTask = $script:AsTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    [void]$netTask.Wait(-1)
    return $netTask.Result
}

function Await-WinRtAction {
    param([Parameter(Mandatory = $true)]$WinRtAction)
    $netTask = $script:AsTaskAction.Invoke($null, @($WinRtAction))
    [void]$netTask.Wait(-1)
}

function Normalize-Guid([string]$Value) {
    if ([string]::IsNullOrWhiteSpace($Value)) { return '' }
    return $Value.Trim('{}').ToLowerInvariant()
}

function Get-ProfileByAdapterName([string]$AdapterName) {
    $nic = Get-NetAdapter -Name $AdapterName -ErrorAction Stop
    $target = Normalize-Guid $nic.InterfaceGuid.ToString()

    $profiles = [Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType = WindowsRuntime]::GetConnectionProfiles()
    foreach ($profile in $profiles) {
        if ($null -eq $profile.NetworkAdapter) { continue }
        $id = Normalize-Guid $profile.NetworkAdapter.NetworkAdapterId.ToString()
        if ($id -eq $target) {
            return $profile
        }
    }

    $internet = [Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType = WindowsRuntime]::GetInternetConnectionProfile()
    if ($null -ne $internet -and $null -ne $internet.NetworkAdapter) {
        $id = Normalize-Guid $internet.NetworkAdapter.NetworkAdapterId.ToString()
        if ($id -eq $target) {
            return $internet
        }
    }

    throw "No connection profile for adapter '$AdapterName'. Make sure it is connected to the Internet."
}
