param(
    [string]$AdapterName = ''
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\winrt_helpers.ps1"

function Emit-Json($Object) {
    $Object | ConvertTo-Json -Compress -Depth 6
}

try {
    if ([string]::IsNullOrWhiteSpace($AdapterName)) {
        $profile = [Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType = WindowsRuntime]::GetInternetConnectionProfile()
    }
    else {
        $profile = Get-ProfileByAdapterName -AdapterName $AdapterName
    }

    $manager = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType = WindowsRuntime]::CreateFromConnectionProfile($profile)

    $ssid = ''
    try {
        $ssid = $manager.GetCurrentAccessPointConfiguration().Ssid
    }
    catch {
        try { $ssid = $manager.CurrentAccessPointConfiguration.Ssid } catch { $ssid = '' }
    }

    $clientList = @()
    try {
        foreach ($c in @($manager.GetTetheringClients())) {
            $hosts = @()
            try {
                foreach ($h in @($c.HostNames)) {
                    $hosts += $h.ToString()
                }
            }
            catch { }

            $clientList += [pscustomobject]@{
                mac      = $c.MacAddress
                hostnames = $hosts
            }
        }
    }
    catch {
        # GetTetheringClients may be unavailable on some builds
    }

    Emit-Json ([pscustomobject]@{
            ok       = $true
            mode     = 'mobile_hotspot'
            state    = $manager.TetheringOperationalState.ToString()
            ssid     = $ssid
            clients  = $manager.ClientCount
            devices  = $clientList
        })
}
catch {
    # Fallback: hostednetwork summary
    $legacy = & netsh wlan show hostednetwork 2>&1 | Out-String
    $state = 'Unknown'
    $clients = 0
    if ($legacy -match 'Status\s*:\s*Started' -or $legacy -match '状态\s*:\s*已启动') {
        $state = 'On'
    }
    elseif ($legacy -match 'Status\s*:\s*Not started' -or $legacy -match '状态\s*:\s*未启动') {
        $state = 'Off'
    }
    if ($legacy -match 'Number of clients\s*:\s*(\d+)' -or $legacy -match '客户端数\s*:\s*(\d+)') {
        $clients = [int]$Matches[1]
    }

    Emit-Json ([pscustomobject]@{
            ok      = $true
            mode    = 'hostednetwork'
            state   = $state
            ssid    = ''
            clients = $clients
            devices = @()
            detail  = $_.Exception.Message
        })
}
