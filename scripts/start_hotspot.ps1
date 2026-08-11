param(
    [Parameter(Mandatory = $true)][string]$AdapterName,
    [Parameter(Mandatory = $true)][string]$Ssid,
    [Parameter(Mandatory = $true)][string]$Password
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\winrt_helpers.ps1"

if ($Password.Length -lt 8) {
    throw 'Hotspot password must be at least 8 characters.'
}

# Disable idle auto-off / Wi-Fi sleep before starting SoftAP
try {
    & "$PSScriptRoot\stabilize_hotspot.ps1" | Out-Null
}
catch {
    Write-Warning "stabilize_hotspot skipped: $($_.Exception.Message)"
}

$svc = Get-Service -Name 'icssvc' -ErrorAction SilentlyContinue
if ($null -ne $svc -and $svc.Status -ne 'Running') {
    Start-Service -Name 'icssvc' -ErrorAction SilentlyContinue
}

$tetheringType = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType = WindowsRuntime]
$profile = Get-ProfileByAdapterName -AdapterName $AdapterName

# Capability check: static API (instance GetTetheringCapability is often unavailable in PowerShell)
try {
    $capability = $tetheringType::GetTetheringCapabilityFromConnectionProfile($profile).ToString()
    if ($capability -ne 'Enabled') {
        throw "Tethering not enabled for adapter '$AdapterName' (capability=$capability). Prefer a physical Ethernet/Wi-Fi uplink, not WARP/VPN/VMware."
    }
}
catch {
    if ($_.Exception.Message -match 'capability=') { throw }
    # Older builds may lack the static helper; continue and let StartTetheringAsync decide.
    Write-Warning "Skip capability probe: $($_.Exception.Message)"
}

$manager = $tetheringType::CreateFromConnectionProfile($profile)

$config = New-Object Windows.Networking.NetworkOperators.NetworkOperatorTetheringAccessPointConfiguration
$config.Ssid = $Ssid
$config.Passphrase = $Password

Await-WinRtAction ($manager.ConfigureAccessPointAsync($config))

$stateNow = $manager.TetheringOperationalState.ToString()
if ($stateNow -eq 'On') {
    $stop = Await-WinRt ($manager.StopTetheringAsync()) ([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult])
    if ($stop.Status.ToString() -ne 'Success') {
        Write-Warning "Stop previous hotspot: $($stop.Status) $($stop.AdditionalErrorCode)"
    }
    Start-Sleep -Seconds 1
}

$result = Await-WinRt ($manager.StartTetheringAsync()) ([Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult])
if ($result.Status.ToString() -ne 'Success') {
    throw "Start tethering failed: Status=$($result.Status) Code=$($result.AdditionalErrorCode)"
}

$state = $manager.TetheringOperationalState.ToString()
$clients = $manager.ClientCount
Write-Output ("OK|mode=mobile_hotspot|adapter={0}|ssid={1}|state={2}|clients={3}" -f $AdapterName, $Ssid, $state, $clients)
