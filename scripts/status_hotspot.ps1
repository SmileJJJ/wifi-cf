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

    $manager = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType = WindowsRuntime]::CreateFromConnectionProfile($profile)
    $cfg = $manager.GetCurrentAccessPointConfiguration()
    Write-Output ("OK|state={0}|ssid={1}|clients={2}" -f $manager.TetheringOperationalState, $cfg.Ssid, $manager.ClientCount)
}
catch {
    $legacy = & netsh wlan show hostednetwork 2>&1 | Out-String
    Write-Output ("WARN|mobile_hotspot_unavailable|legacy=`n{0}" -f $legacy)
}
