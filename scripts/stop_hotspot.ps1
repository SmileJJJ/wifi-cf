param(
    [string]$AdapterName = ''
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\winrt_helpers.ps1"

try {
    if ([string]::IsNullOrWhiteSpace($AdapterName)) {
        $profile = [Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType = WindowsRuntime]::GetInternetConnectionProfile()
    }
    else {
        $profile = Get-ProfileByAdapterName -AdapterName $AdapterName
    }

    if ($null -eq $profile) {
        throw 'Connection profile not found.'
    }

    $manager = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType = WindowsRuntime]::CreateFromConnectionProfile($profile)
    if ($manager.TetheringOperationalState.ToString() -eq 'On') {
        $result = Await-WinRt ($manager.StopTetheringAsync()) ([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult])
        if ($result.Status.ToString() -ne 'Success') {
            throw "Stop tethering failed: Status=$($result.Status) Code=$($result.AdditionalErrorCode)"
        }
    }
    Write-Output 'OK|stopped=mobile_hotspot'
}
catch {
    & netsh wlan stop hostednetwork 2>&1 | Out-Null
    Write-Output ("OK|stopped=best_effort|detail={0}" -f $_.Exception.Message)
}
